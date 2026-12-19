# Entorno reproducible del flujo de datos y de las pruebas.
#   docker build -t geomarketing .
#   docker run --rm -v "$PWD:/app" geomarketing            # ejecuta el flujo y actualiza datos.js
#   docker run --rm geomarketing pytest                    # ejecuta las pruebas
FROM python:3.12-slim-bookworm

# Node.js solo para probar modelo.js y productos.js (el código que usa la web)
RUN apt-get update \
 && apt-get install -y --no-install-recommends nodejs \
 && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN pip install -r requirements-dev.txt

COPY . .
CMD ["python", "pipeline.py"]
