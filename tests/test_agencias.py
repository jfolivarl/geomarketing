"""Limpieza de direcciones antes de geocodificar."""
from geomk.agencias import limpia_direccion


def test_quita_parentesis_y_local():
    assert limpia_direccion('C/ Santander, 36 (Pasaje Roma), bajos') == 'Calle Santander 36'


def test_numero_tras_coma():
    assert limpia_direccion('Avda. Gómez Laguna, 25, local 3').startswith('Avenida Gómez Laguna 25')
