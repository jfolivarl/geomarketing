"""Parámetros del flujo, leídos de config/parametros.yaml."""
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]          # raíz del repositorio
CFG = yaml.safe_load((RAIZ / 'config' / 'parametros.yaml').read_text(encoding='utf-8'))

SALIDA = RAIZ / CFG['rutas']['salida']               # datos.js, que lee la web
MARCAS = RAIZ / CFG['rutas']['marcas']               # oficinas de cadenas, mantenidas a mano
UA = {'User-Agent': CFG['user_agent']}
LON0, LAT0, KX, KY = (CFG['origen'][k] for k in ('lon0', 'lat0', 'kx', 'ky'))   # mismo origen que modelo.js
R = CFG['tesela']['lado_m']                          # lado de la tesela (m)
URL = CFG['urls']
