# Lista de entrega · cierre martes 8 dic 2026, 23:59 (hora de Lima)

Estado según lo verificado hasta el 8 dic, mediodía. «Pendiente» = falta una acción tuya o una decisión.

## 1. Dos envíos finales a Kaggle (`hackathon-ia-pucp-2026`)
- Ya subidos (público): ensamblado de 12 modelos **0,51466** (id 59408079), de 11 modelos 0,51351, de 9 modelos 0,51300, de 7 modelos 0,51174.
- **Pendiente: elegir los 2 finales en la web** (Submissions → casilla de cada envío). La CLI de Kaggle no puede marcar los finales.
- Recomendación: A = el de 12 modelos (mejor público). B = uno que cubra el riesgo de sobreajuste al 30 % público: el de 9 modelos (0,51300, menos piezas) o el de 11 (0,51351). Decisión del equipo.
- Ojo: el tablero público usa ~30 % de los datos de prueba; el resultado final se calcula con el resto.

## 2. Repositorio público de GitHub (`hallzyx/climanchu`)
- Es público y `main` está al día.
- Contiene: cuaderno `train/submission_notebook.ipynb`, pesos en `models/`, reporte (`REPORTE_PRODUCTO.md`), README, tests (317+).
- **Pendiente:** ejecutar el cuaderno completo en GPU y guardar sus salidas (Kaggle Notebooks con T4, gratis; o Vast.ai, con costo). Hoy el cuaderno está en modo rápido y sin salidas guardadas.
- **Límite que debes decir con honestidad:** el cuaderno reproduce solo `exp08` (el modelo que carga la app). El ensamblado de 12 modelos usa piezas de otros integrantes que no se reproducen en un solo cuaderno.
- **Pendiente (decisión tuya):** el repo no tiene archivo `LICENSE`. Si lo quieres abierto, añade uno (p. ej. MIT).
- **Pendiente:** que el equipo confirme las fuentes humanitarias citadas en `REPORTE_PRODUCTO.md` (INDECI, EDAN).

## 3. Producto ejecutable o desplegado
- Dokploy: app en `https://climanchu.arroz.dev` y MCP en `/mcp` (Traefik con etiquetas del compose).
- **Pendiente:** *Redeploy* con la última versión de `main`; abrir cada página; abrir `/.well-known/oauth-authorization-server` (debe dar JSON); probar la conexión real desde Claude.
- Alternativa para el jurado si el despliegue falla: `docker compose up` o `streamlit run app/app.py` (instrucciones en el README).

## 4. Video (máx. 5 min)
- Guion y preparación: `docs/archivo/GUION_VIDEO.md`.
- **Pendiente:** grabar, subir (enlace no listado o público) y comprobar el enlace en incógnito.

## 5. Formulario oficial de entregables
- **Pendiente:** completar con: enlace del repo, enlace del video, enlace del producto, y los 2 envíos de Kaggle. Hazlo **antes de las 22:00** por si hay problemas con el enlace o el formulario.

## Orden sugerido para hoy
1. (30 min) Redeploy y revisar la app y el conector.
2. (20 min) Elegir los 2 finales en Kaggle.
3. (60–90 min) Cuaderno en GPU con salidas, y commit.
4. (60 min) Grabar el video (con 2–3 tomas) y subirlo.
5. (20 min) Formulario con todos los enlaces. Margen de seguridad hasta las 23:59.
