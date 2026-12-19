"""Geometría: EPSG:25830 → grados y asignación de puntos a teselas hexagonales."""
import math

import numpy as np

from geomk.config import R
from geomk.geometria import utm30_a_lonlat, hex_de, centro_hex

A, F, K0 = 6378137.0, 1 / 298.257222101, 0.9996      # GRS80, UTM


def utm_directa(lon, lat, lon0=-3.0):
    """Transversa de Mercator directa (Snyder, 1987, ec. 8-9 y 8-10), independiente de la inversa que se prueba."""
    e2 = F * (2 - F); ep2 = e2 / (1 - e2)
    p, l = math.radians(lat), math.radians(lon - lon0)
    n = A / math.sqrt(1 - e2 * math.sin(p) ** 2); t = math.tan(p) ** 2; c = ep2 * math.cos(p) ** 2; a = l * math.cos(p)
    m = A * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * p - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * p)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * p) - (35 * e2 ** 3 / 3072) * math.sin(6 * p))
    x = K0 * n * (a + (1 - t + c) * a ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * a ** 5 / 120)
    y = K0 * (m + n * math.tan(p) * (a * a / 2 + (5 - t + 9 * c + 4 * c * c) * a ** 4 / 24 + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * a ** 6 / 720))
    return 500000 + x, y


def test_meridiano_central():
    """En el meridiano central del huso 30 (E = 500 000 m) la longitud es exactamente −3°."""
    lon, lat = utm30_a_lonlat(np.array([500000.0, 500000.0]), np.array([0.0, 4611000.0]))
    assert np.allclose(lon, -3.0, atol=1e-9)
    assert abs(lat[0]) < 1e-9


def test_ida_y_vuelta_en_zaragoza():
    """Puntos de Zaragoza: grados → UTM (fórmula directa) → grados (código del flujo) con error menor de 1 cm."""
    for lon, lat in [(-0.8773, 41.6563), (-0.9500, 41.6000), (-0.8000, 41.7200)]:
        e, n = utm_directa(lon, lat)
        lo, la = utm30_a_lonlat(np.array([e]), np.array([n]))
        err_m = math.hypot((lo[0] - lon) * 83300, (la[0] - lat) * 111000)
        assert err_m < 0.01, err_m


def test_punto_en_su_tesela():
    """El centro de cada tesela pertenece a esa tesela, y un punto a menos de la apotema también."""
    apotema = R * math.sqrt(3) / 2
    for q in range(-4, 5):
        for r in range(-4, 5):
            cx, cy = centro_hex(q, r)
            assert hex_de(cx, cy) == (q, r)
            for ang in range(0, 360, 30):
                d = apotema * 0.95
                assert hex_de(cx + d * math.cos(math.radians(ang)), cy + d * math.sin(math.radians(ang))) == (q, r)
