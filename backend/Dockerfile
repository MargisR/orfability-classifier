FROM python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -m -u 1000 app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir --no-deps --target /opt/runtime56 scikit-learn==1.10.0 xgboost==3.5.0
ENV ORF_RUNTIME_110=/opt/runtime56
COPY --chown=app:app engine.py app.py jobs.py config.json ./
COPY --chown=app:app frontend/ /app/frontend/
# Models live on the Fly volume mounted at /data (see fly.toml [mounts]), never in the image.
ENV ORF_MODELS=/data/weights ORF_STATIC=/app/frontend
USER app
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1
EXPOSE 7860
CMD ["gunicorn","--bind","0.0.0.0:7860","--workers","1","--threads","8","--timeout","600","app:application"]
