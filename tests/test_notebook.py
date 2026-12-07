"""Guardas livianas del notebook reproducible (no entrena: eso exige GPU y la data oficial)."""
import ast
import json
from pathlib import Path

NB = Path(__file__).resolve().parents[1] / "train" / "submission_notebook.ipynb"


def _celdas():
    nb = json.loads(NB.read_text(encoding="utf-8"))
    return nb, ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def test_el_notebook_es_json_valido_y_su_codigo_compila():
    nb, codigo = _celdas()
    assert nb["nbformat"] == 4 and len(codigo) >= 4
    for i, c in enumerate(codigo):
        ast.parse(c, filename=f"celda {i}")


def test_el_notebook_usa_solo_la_data_oficial_y_guarda_los_artefactos():
    _, codigo = _celdas()
    t = "\n".join(codigo)
    for archivo in ("train.npz", "test.npz", "static.npz", "sample_submission.csv"):
        assert archivo in t
    for salida in ("models/direct_gfs_s", "models/static.npz", "submission.csv", "state_dict"):
        assert salida in t
    assert "SEEDS" in t and "QUICK" in t and "1337" in t


def test_el_notebook_no_incluye_claves_ni_rutas_absolutas_de_otra_maquina():
    _, codigo = _celdas()
    t = "\n".join(codigo).lower()
    for malo in ("c:\\users", "api_key", "kgat_", "/home/user"):
        assert malo not in t
