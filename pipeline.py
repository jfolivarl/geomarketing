#!/usr/bin/env python3
"""
Flujo de datos reales del estudio de geomarketing (Zaragoza).

Descarga las fuentes oficiales, las reúne en teselas hexagonales de 450 m y
escribe «datos.js», que el visor y la memoria leen. Lo ejecuta GitHub Actions
una vez al mes (o a mano). El código está en src/geomk y los parámetros en
config/parametros.yaml.

Uso: python pipeline.py

Autor: Juan Felipe Olivar Londoño
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from geomk.construir import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main())
