"""Preprocesamiento del modelo (idéntico al del notebook de entrenamiento exp08).

Convenciones de grilla (ver docs/):
  - GFS  X: (H, 17, 13, 4)  fila 0 = NORTE, col 0 = OESTE   (RH %, T K, U m/s, V m/s)
  - WRF  Y: (H, 70, 35, 4)  fila 0 = SUR,   col 0 = OESTE
"""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import torch
import torch.nn.functional as F

OFFSETS = [-6, -3, -2, -1, 0, 1, 2, 3, 6]
IDX_T0 = OFFSETS.index(0)
IDX_TM3 = OFFSETS.index(-3)
IDX_TP3 = OFFSETS.index(3)
VARS = ["RH", "T", "U", "V"]


def add_thermo(X: np.ndarray) -> np.ndarray:
    """(…,4) -> (…,8): añade presión de vapor, punto de rocío, T-Td y rapidez del viento."""
    rh = np.clip(X[..., 0], 1.0, 100.0)
    tc = X[..., 1] - 273.15
    u, v = X[..., 2], X[..., 3]
    es = 6.112 * np.exp((17.67 * tc) / (tc + 243.5))
    vp = np.clip((rh / 100.0) * es, 1e-4, None)
    ln_r = np.log(vp / 6.112)
    td = (243.5 * ln_r) / (17.67 - ln_r)
    wspd = np.sqrt(u**2 + v**2 + 1e-6)
    extra = np.stack([vp, td, tc - td, wspd], axis=-1).astype(np.float32)
    return np.concatenate([X, extra], axis=-1)


def build_win_ctx(X_ext: np.ndarray, times: np.ndarray):
    """Ventanas temporales (±6 h) y contexto (16 canales) para cada hora de `times`.

    Para 00 UTC no se mezclan horas del día anterior (WRF se reinicia a esa hora).
    Si falta una hora de la ventana se usa la más cercana disponible.
    """
    dts = [datetime.strptime(str(s), "%Y%m%d%H") for s in times]
    pos = {dt: i for i, dt in enumerate(dts)}
    N, H, W, C = X_ext.shape
    win = np.empty((N, len(OFFSETS), H, W, C), dtype=np.float32)
    x00 = np.empty((N, H, W, 4), dtype=np.float32)
    rm24 = np.empty((N, H, W, 4), dtype=np.float32)
    rs24 = np.empty((N, H, W, 4), dtype=np.float32)

    for i, dt in enumerate(dts):
        is00 = dt.hour == 0
        for j, off in enumerate(OFFSETS):
            if is00 and off < 0:
                idx = i
            else:
                idx = pos.get(dt + timedelta(hours=off), None)
                if idx is None:
                    step = -1 if off < 0 else 1
                    for d in range(abs(off) - 1, -1, -1):
                        idx = pos.get(dt + timedelta(hours=step * d), None)
                        if idx is not None:
                            break
            win[i, j] = X_ext[idx if idx is not None else i]

        dt0 = dt.replace(hour=0)
        i0 = pos.get(dt0, None)
        if i0 is None:
            for k in range(1, 24):
                i0 = pos.get(dt0 + timedelta(hours=k), None)
                if i0 is not None:
                    break
        x00[i] = X_ext[i0 if i0 is not None else i, :, :, :4]

        i24 = [pos[dt - timedelta(hours=k)] for k in range(25) if (dt - timedelta(hours=k)) in pos]
        if len(i24) >= 3:
            sub = X_ext[i24, :, :, :4]
            rm24[i] = sub.mean(0, dtype=np.float64)
            rs24[i] = sub.std(0, dtype=np.float64)
        else:
            rm24[i] = X_ext[i, :, :, :4]
            rs24[i] = 0.0

    ctx = np.concatenate([x00, X_ext[:, :, :, :4] - x00, rm24, rs24], axis=-1).astype(np.float32)
    return win, ctx


class Statics:
    """Mapas estáticos (relieve y coordenadas) derivados de static.npz."""

    def __init__(self, static_npz) -> None:
        dem = static_npz["dem"].astype(np.float32)
        glat = static_npz["gfs_lats"].astype(np.float32)
        glon = static_npz["gfs_lons"].astype(np.float32)
        wlat = static_npz["wrf_lats"].astype(np.float32)
        wlon = static_npz["wrf_lons"].astype(np.float32)
        self.dem, self.glat, self.glon, self.wlat, self.wlon = dem, glat, glon, wlat, wlon

        LAT, LON = np.meshgrid(wlat, wlon, indexing="ij")
        gy = (LAT - glat[0]) / (glat[-1] - glat[0]) * 2.0 - 1.0
        gx = (LON - glon[0]) / (glon[-1] - glon[0]) * 2.0 - 1.0
        self.grid = torch.tensor(np.stack([gx, gy], -1)[None], dtype=torch.float32)

        dz_dy, dz_dx = np.gradient(dem)
        d2z_dy2, _ = np.gradient(dz_dy)
        _, d2z_dx2 = np.gradient(dz_dx)
        laplacian = d2z_dx2 + d2z_dy2
        slope = np.sqrt(dz_dx**2 + dz_dy**2)
        aspect_sin = np.sin(np.arctan2(dz_dy, dz_dx + 1e-6))
        aspect_cos = np.cos(np.arctan2(dz_dy, dz_dx + 1e-6))

        dem_t = torch.tensor(dem, dtype=torch.float32)[None, None]
        tpis = []
        for k in [3, 7, 15]:
            pad = k // 2
            smooth = F.avg_pool2d(F.pad(dem_t, (pad, pad, pad, pad), mode="replicate"), kernel_size=k, stride=1)
            tpis.append((dem_t - smooth)[0, 0].numpy())

        def norm(a):
            return ((a - a.mean(dtype=np.float64)) / (a.std(dtype=np.float64) + 1e-6)).astype(np.float32)

        static_ch = np.stack(
            [
                norm(dem), norm(dz_dx), norm(dz_dy), norm(slope), norm(laplacian),
                aspect_sin.astype(np.float32), aspect_cos.astype(np.float32),
                norm(tpis[0]), norm(tpis[1]), norm(tpis[2]),
                norm(LAT), norm(LON),
            ],
            axis=0,
        )
        GLAT, GLON = np.meshgrid(glat, glon, indexing="ij")
        gfs_coords = np.stack([norm(GLAT), norm(GLON)], axis=0)

        self.static_wrf = torch.tensor(static_ch[None], dtype=torch.float32)
        self.dz_dx = torch.tensor(norm(dz_dx)[None, None], dtype=torch.float32)
        self.dz_dy = torch.tensor(norm(dz_dy)[None, None], dtype=torch.float32)
        self.gfs_coords = torch.tensor(gfs_coords[None], dtype=torch.float32)

    def interp_gfs_base(self, X_nhwc: np.ndarray) -> np.ndarray:
        """Interpola (RH,T,U,V) de la grilla GFS 17x13 a la grilla WRF 70x35 (base física)."""
        N = len(X_nhwc)
        out = np.empty((N, 70, 35, 4), dtype=np.float32)
        with torch.no_grad():
            for s in range(0, N, 256):
                t = torch.tensor(X_nhwc[s : s + 256], dtype=torch.float32).permute(0, 3, 1, 2)
                up = F.grid_sample(t, self.grid.expand(len(t), -1, -1, -1), mode="bilinear", align_corners=True)
                out[s : s + 256] = up.permute(0, 2, 3, 1).numpy()
        return out
