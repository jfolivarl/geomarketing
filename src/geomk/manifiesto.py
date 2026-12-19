"""Registro de cada ejecución (data/processed/manifest.json): qué código, qué parámetros y qué fuentes produjeron datos.js."""
import datetime as dt, hashlib, json, os, platform, subprocess
from importlib import metadata

from .config import CFG, MARCAS, RAIZ, SALIDA

MANIFIESTO = RAIZ / 'data' / 'processed' / 'manifest.json'
PAQUETES = ('requests', 'numpy', 'networkx', 'PyYAML')


def sha256(ruta):
    """Huella SHA-256 de un archivo, o None si no existe."""
    try:
        return hashlib.sha256(ruta.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


def commit():
    """Commit del código: el de GitHub Actions o el del repositorio local."""
    if os.environ.get('GITHUB_SHA'):
        return os.environ['GITHUB_SHA']
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def version(p):
    try:
        return metadata.version(p)
    except metadata.PackageNotFoundError:
        return None


def escribe(datos, fuentes, avisos, ruta=MANIFIESTO):
    """Escribe el manifiesto de la ejecución que acaba de generar datos.js."""
    m = {
        'generado': datos['meta']['generado'],
        'escrito': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
        'commit': commit(),
        'entorno': {'python': platform.python_version(), 'sistema': platform.platform(),
                    'paquetes': {p: version(p) for p in PAQUETES}},
        'parametros': {'archivo': 'config/parametros.yaml', 'sha256': sha256(RAIZ / 'config' / 'parametros.yaml'),
                       'lado_tesela_m': CFG['tesela']['lado_m']},
        'entradas_manuales': {str(MARCAS.relative_to(RAIZ)): sha256(MARCAS)},
        'fuentes': fuentes,
        'avisos': avisos,
        'salida': {'archivo': str(SALIDA.relative_to(RAIZ)), 'sha256': sha256(SALIDA),
                   'teselas': len(datos['teselas']),
                   'negocios': {k: len(v) for k, v in datos['comp'].items()},
                   'distancias': datos['meta']['distancias']},
    }
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return m
