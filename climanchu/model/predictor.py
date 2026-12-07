"""Carga de pesos y predicción: de pronóstico GFS (27 km) a mapas de 3 km."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from .exp08 import DirectGFSConvNeXtUNet
from .features import Statics, add_thermo, build_win_ctx

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[2] / "models"


class Exp08Member:
    """Una semilla entrenada de exp08 lista para predecir en CPU."""

    def __init__(self, weights_path: Path, statics: Statics) -> None:
        ck = torch.load(weights_path, map_location="cpu", weights_only=False)
        self.stats = ck["stats"]
        self.net = DirectGFSConvNeXtUNet(statics)
        self.net.load_state_dict(ck["state_dict"], strict=True)
        self.net.eval()

    @torch.no_grad()
    def predict(self, W, C, base, hours, batch_size: int = 64) -> np.ndarray:
        st = self.stats
        out = []
        for s in range(0, len(W), batch_size):
            xb = torch.tensor((W[s : s + batch_size] - st["mu_x"]) / st["sd_x"], dtype=torch.float32)
            cb = torch.tensor((C[s : s + batch_size] - st["mu_c"]) / st["sd_c"], dtype=torch.float32)
            bb = torch.tensor(base[s : s + batch_size], dtype=torch.float32)
            hb = torch.tensor(hours[s : s + batch_size], dtype=torch.float32)
            p = bb + torch.tensor(st["bias_pix"]) + self.net(xb, cb, hb) * torch.tensor(st["res_sd"])
            out.append(p.numpy())
        return np.concatenate(out, axis=0)


class Climanchu:
    """Modelo de downscaling GFS 27 km -> 3 km (promedio de las semillas de exp08).

    Uso:
        m = Climanchu()
        Y = m.predict(X_gfs, times)   # Y: (H, 70, 35, 4) = RH %, T K, U m/s, V m/s
    """

    def __init__(self, models_dir: Path | str = DEFAULT_MODELS_DIR) -> None:
        models_dir = Path(models_dir)
        self.statics = Statics(np.load(models_dir / "static.npz"))
        paths = sorted(models_dir.glob("direct_gfs_s*.pt"))
        if not paths:
            raise FileNotFoundError(f"No hay pesos direct_gfs_s*.pt en {models_dir}")
        self.members = [Exp08Member(p, self.statics) for p in paths]

    @property
    def wrf_lats(self) -> np.ndarray:
        return self.statics.wlat

    @property
    def wrf_lons(self) -> np.ndarray:
        return self.statics.wlon

    @property
    def dem(self) -> np.ndarray:
        return self.statics.dem

    def predict(self, X: np.ndarray, times, target_times=None) -> np.ndarray:
        """X: (H,17,13,4) GFS horario consecutivo; times: 'YYYYMMDDHH' (UTC).

        target_times: subconjunto de `times` a predecir (por defecto, todas).
        Devuelve (len(target), 70, 35, 4) con la humedad recortada a [0, 100].
        """
        X = np.asarray(X, dtype=np.float32)
        times = np.asarray(times).astype(str)
        if X.ndim != 4 or X.shape[1:] != (17, 13, 4):
            raise ValueError(f"X debe tener forma (H,17,13,4); recibí {X.shape}")
        if len(times) != len(X):
            raise ValueError("times y X deben tener la misma longitud")

        W, C = build_win_ctx(add_thermo(X), times)
        base = self.statics.interp_gfs_base(X)
        hours = np.array([int(t[-2:]) for t in times], dtype=np.int64)

        if target_times is not None:
            idx = np.array([int(np.where(times == str(t))[0][0]) for t in target_times])
            W, C, base, hours = W[idx], C[idx], base[idx], hours[idx]

        preds = np.mean([m.predict(W, C, base, hours) for m in self.members], axis=0)
        preds[..., 0] = np.clip(preds[..., 0], 0.0, 100.0)
        return preds.astype(np.float32)
