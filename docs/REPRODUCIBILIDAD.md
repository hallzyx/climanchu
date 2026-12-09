# Reproducibilidad

Qué se puede reproducir de Climanchu, cómo, y qué no. Volver al [README](../README.md) · [Índice](INDICE.md).

## Resumen

| Elemento | ¿Reproducible? | Cómo |
|---|---|---|
| Pruebas automáticas | Sí | `python3 -m pytest -q` |
| Predicción de la app con los pesos incluidos | Sí, sin internet | `python3 -m climanchu.forecast --demo` |
| Entrenamiento del modelo exp08 (5 semillas) | Sí, con GPU y la data oficial; puntaje cercano, **no** pesos idénticos bit a bit | [`train/submission_notebook.ipynb`](../train/submission_notebook.ipynb) |
| Ensamblado de 12 modelos (mejor envío público, 0,51466) | **No** en un solo cuaderno | Usa piezas de otros integrantes del equipo (otros experimentos y regresiones de kernel locales) |
| Puntajes de validación (0,4807 y 0,5059) | Parcial: 0,4807 sale del cuaderno; 0,5059 no | `REPORTE_PRODUCTO.md` §1 |

## Entorno

- Python 3.13 (probado con 3.13.18), Linux.
- Dependencias fijas en [`requirements.txt`](../requirements.txt): `numpy==2.5.3`, `torch==2.15.0` (CPU), `streamlit==1.68.0`,
  `reportlab==5.0.1`, `mcp==2.3.0`, `pytest==9.1.1`, entre otras.
- PyTorch CPU: `pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0`.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0
pip install -r requirements.txt
```

## Pruebas

```bash
python3 -m pytest -q          # 429 pruebas del producto + tests/test_docs.py; ≈1,5 min en CPU de 4 hilos
```

Qué cubren: orientación de grillas GFS/WRF, conversión del viento, caché del GFS, predicción, reglas de exposición, priorización,
recursos y faltantes, informe PDF, páginas de la app, mapa 3D, servidor MCP, autenticación y OAuth, cuaderno (estructura, sin rutas ni
claves de otra máquina), sistema de diseño, y los enlaces y diagramas de esta documentación (`tests/test_docs.py`).

## Cuaderno de entrenamiento (`train/submission_notebook.ipynb`)

Reproduce **exp08**, el modelo que carga la app.

| Parámetro | Modo completo | Modo rápido (`QUICK=1`) |
|---|---|---|
| Semillas | 42, 123, 777, 1337, 2026 | 42 |
| Épocas de validación | 40 | 2 |
| Épocas finales | entre 20 y 30, según la validación | 1 |
| Datos | todo `train.npz` | 64 muestras |
| Uso | Pesos reales y `submission.csv` | Solo comprobar que corre de punta a punta (pesos inútiles) |

- **Datos**: `train.npz`, `test.npz`, `static.npz` y `sample_submission.csv` de la competencia. Se buscan en `/kaggle/input/`, `data/`
  o `../data/`. No están en el repositorio.
- **Hardware**: Kaggle con GPU T4 (*Settings → Accelerator → GPU T4 → Run All*). En CPU corre, pero muy lento.
- **Semillas**: fijas (`torch.manual_seed`, `np.random.seed`). El entrenamiento en GPU usa precisión mixta y operaciones no
  deterministas: una nueva corrida da un puntaje de validación muy cercano, **no** los mismos pesos.
- **Salidas**: `models/direct_gfs_s{semilla}.pt` (`state_dict` + estadísticas de normalización), `val_preds_exp08.npy`,
  `test_preds_exp08.npy` y `submission.csv`.
- **Estado**: el cuaderno del repositorio **no tiene salidas guardadas**. [pendiente: ejecutarlo completo en GPU y guardar las salidas]

## Pesos incluidos (`models/`)

| Archivo | Contenido |
|---|---|
| `direct_gfs_s42.pt`, `_s123`, `_s777`, `_s1337`, `_s2026` | Pesos de las 5 semillas de la corrida original del equipo (≈10 MB cada uno) |
| `static.npz` | Relieve y coordenadas de las grillas |
| `demo_gfs.npz` | Muestra GFS real del reto (120 horas, julio de 2024) para el modo Demostración |

## Cómo verificar las cifras clave

| Cifra | Cómo verificarla |
|---|---|
| 2 562 140 parámetros | Cargar `Climanchu()` y sumar `p.numel()` de la red de una semilla (`climanchu/model/predictor.py`) |
| ≈6 s para 48 h en CPU | `python3 -m climanchu.forecast --demo` imprime el tiempo (5,8 s el 9 dic. 2026, 4 hilos) |
| ±0,8 °C y ±5,4 km/h | `SIGMA_T_C` y `SIGMA_VIENTO_KMH` en `climanchu/domain/exposure.py` |
| 98 frazadas faltantes en la demo | `tests/test_recursos_ui.py` (`requerido == 258`, `neto == 160`, `faltante == 98`) |
| 4 de 6 comunidades cambian de nivel frente al global | Herramienta MCP `prioridad_de_revision` (campo `cambia_nivel_vs_global`) o la página Ruta de ayuda |
| 0,4807 / 0,5059 / 0,51466 | `REPORTE_PRODUCTO.md` §1 (validación interna y tablero público de Kaggle); no se recalculan en las pruebas |
| Paridad CPU/GPU (≈0,003 K, ≈0,005 m/s) | `REPORTE_PRODUCTO.md` §1; requiere las predicciones del entrenamiento, que no están en el repositorio |
