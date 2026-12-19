"""Reparto dasimétrico: la población de cada sección censal se conserva al pasarla a teselas."""
import numpy as np
import pytest

from geomk import construir as cons
from geomk.registro import AVISOS, FUENTES


def cuadrado(x, y, lado):
    return [[np.array([[x, y], [x + lado, y], [x + lado, y + lado], [x, y + lado], [x, y]], float)]]


def seccion(cusec, x, y, lado, pop):
    return {'cusec': cusec, 'polis': cuadrado(x, y, lado), 'pop': pop, 'hg': pop / 2.5, 'ps_hg': 2.5,
            'mn16': pop * .15, 'p65': pop * .2, 'p15a39': pop * .3, 'mn5': pop * .05, 'p5a9': pop * .05, 'ext': None}


@pytest.fixture
def entrada(monkeypatch):
    """Tres secciones: dos con manzanas (reparto por manzana) y una sin ellas (rejilla fina)."""
    secs = [seccion('5029701001', 0, 0, 1500, 4000), seccion('5029701002', 1500, 0, 1500, 2500),
            seccion('5029701003', 0, 1500, 3000, 6000)]
    rng = np.random.default_rng(1)
    mzs = [(float(x), float(y), float(w)) for x, y, w in zip(rng.uniform(50, 2950, 120), rng.uniform(50, 1450, 120), rng.uniform(5, 300, 120))]
    for nombre, valor in {
        'secciones': lambda: secs, 'renta': lambda: {}, 'manzanas': lambda: mzs, 'juntas': lambda: [],
        'osm': lambda bbox: {'agencias': [], 'peluqueria': [], 'dentista': []}, 'rio': lambda bbox: [],
        'agencias_marcas': lambda: [], 'agencias_aragon': lambda: [], 'red_calles': lambda bbox: None,
        'paradas': lambda bbox: None, 'a_parada': lambda xs, ys: None, 'anteriores': lambda: {},
    }.items():
        monkeypatch.setattr(cons, nombre, valor)
    monkeypatch.setitem(cons.CFG['reparto'], 'pob_min_tesela', 0)   # sin descartar teselas pequeñas
    AVISOS.clear(); FUENTES.clear()
    return secs, mzs


def test_conserva_la_poblacion_total(entrada):
    secs, _ = entrada
    d = cons.construir()
    total = sum(s['pop'] for s in secs)
    # cada tesela redondea su población a la unidad: el error máximo es medio habitante por tesela
    assert abs(sum(t['pop'] for t in d['teselas']) - total) <= 0.5 * len(d['teselas'])


def test_conserva_la_poblacion_de_cada_seccion(entrada, monkeypatch):
    """Cada sección por separado, con o sin manzanas: sus teselas suman su población."""
    secs, mzs = entrada
    for s in secs:
        monkeypatch.setattr(cons, 'secciones', lambda s=s: [s])
        AVISOS.clear(); FUENTES.clear()
        d = cons.construir()
        assert abs(sum(t['pop'] for t in d['teselas']) - s['pop']) <= 0.5 * len(d['teselas']), s['cusec']


def test_seccion_sin_manzanas_usa_rejilla(entrada):
    secs, _ = entrada
    d = cons.construir()
    arriba = [t for t in d['teselas'] if t['y'] > 1700]             # teselas dentro de la sección sin manzanas
    assert arriba and sum(t['pop'] for t in arriba) > 0.8 * secs[2]['pop']
