# Climanchu · imagen de producción (Streamlit + modelo en CPU)
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# 1) Dependencias (capa cacheable). PyTorch en su versión CPU: la de PyPI arrastra CUDA (varios GB).
COPY requirements.txt .
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 \
 && pip install -r requirements.txt

# 2) Código, pesos y configuración
COPY climanchu ./climanchu
COPY app ./app
COPY models ./models
COPY .streamlit ./.streamlit

# 3) Usuario sin privilegios; /app debe ser escribible (caché del GFS: gfs_cache.npz)
RUN useradd --create-home --uid 10001 climanchu \
 && mkdir -p /data && chown -R climanchu:climanchu /app /data
USER climanchu

# Puerto interno. Traefik enruta hacia él: NO se publica en el host.
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=4).read()==b'ok' else 1)"

CMD ["streamlit", "run", "app/app.py", \
     "--server.address=0.0.0.0", "--server.port=8501", \
     "--server.headless=true", "--browser.gatherUsageStats=false"]
