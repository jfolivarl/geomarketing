"""Utilidades comunes de las pruebas: acceso al paquete geomk y ejecución de modelo.js con Node.js."""
import json, shutil, subprocess, sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'src'))

_CARGADOR = r"""
const fs = require('fs'), vm = require('vm');
const ctx = vm.createContext({window: {SECTOR: 'agencias'}, console, Math, JSON});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx, {filename: 'modelo.js'});
const salida = vm.runInContext(process.argv[2], ctx);
process.stdout.write(JSON.stringify(salida));
"""


@pytest.fixture(scope='session')
def modelo_js():
    """Ejecuta código JavaScript después de cargar modelo.js (el mismo archivo que usa la web) y devuelve su resultado."""
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js no está instalado')

    def ejecutar(codigo):
        r = subprocess.run([node, '-e', _CARGADOR, str(RAIZ / 'modelo.js'), codigo],
                           capture_output=True, text=True, timeout=120, check=True)
        return json.loads(r.stdout)
    return ejecutar
