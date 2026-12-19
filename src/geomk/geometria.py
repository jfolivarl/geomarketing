"""Geometría: EPSG:25830 → grados → metros locales, polígonos y rejilla de teselas hexagonales."""
import math

import numpy as np

from .config import LON0, LAT0, KX, KY, R


def utm30_a_lonlat(E, N):
    """ETRS89 / UTM huso 30N (EPSG:25830) → longitud y latitud (GRS80)."""
    a, f, k0 = 6378137.0, 1 / 298.257222101, 0.9996
    e2 = f * (2 - f); ep2 = e2 / (1 - e2)
    x = np.asarray(E, float) - 500000.0; y = np.asarray(N, float)
    M = y / k0
    mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * np.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * np.sin(4 * mu)
          + (151 * e1 ** 3 / 96) * np.sin(6 * mu) + (1097 * e1 ** 4 / 512) * np.sin(8 * mu))
    C1 = ep2 * np.cos(p1) ** 2; T1 = np.tan(p1) ** 2
    N1 = a / np.sqrt(1 - e2 * np.sin(p1) ** 2); R1 = a * (1 - e2) / (1 - e2 * np.sin(p1) ** 2) ** 1.5
    D = x / (N1 * k0)
    lat = p1 - (N1 * np.tan(p1) / R1) * (D ** 2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * ep2) * D ** 4 / 24
                                         + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * ep2 - 3 * C1 ** 2) * D ** 6 / 720)
    lon = (D - (1 + 2 * T1 + C1) * D ** 3 / 6 + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * ep2 + 24 * T1 ** 2) * D ** 5 / 120) / np.cos(p1)
    return np.degrees(lon) - 3.0, np.degrees(lat)


def a_local(lon, lat):
    return (np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY


def anillos_locales(geom):
    """Geometría GeoJSON (Polygon o MultiPolygon, en grados o en UTM) → lista de polígonos, cada uno lista de anillos (n×2, metros locales)."""
    if not geom:
        return []
    polis = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates'] if geom['type'] == 'MultiPolygon' else []
    out = []
    for poli in polis:
        anillos = []
        for ring in poli:
            a = np.asarray(ring, float)[:, :2]
            if abs(a[0, 0]) > 1000:  # coordenadas en metros UTM
                lon, lat = utm30_a_lonlat(a[:, 0], a[:, 1])
            else:
                lon, lat = a[:, 0], a[:, 1]
            x, y = a_local(lon, lat)
            anillos.append(np.column_stack([x, y]))
        if anillos:
            out.append(anillos)
    return out


def area_centroide(ring):
    x, y = ring[:, 0], ring[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    c = x * y1 - x1 * y
    A = c.sum() / 2
    if abs(A) < 1e-9:
        return 0.0, float(x.mean()), float(y.mean())
    return abs(A), float(((x + x1) * c).sum() / (6 * A)), float(((y + y1) * c).sum() / (6 * A))


def centroide(polis):
    mejor = max(((area_centroide(p[0]), p) for p in polis), key=lambda t: t[0][0], default=None)
    return (mejor[0][1], mejor[0][2]) if mejor else (None, None)


def dentro(px, py, polis):
    """Puntos (vectores) dentro de un polígono con huecos (par-impar)."""
    px = np.asarray(px, float); py = np.asarray(py, float); res = np.zeros(px.shape, bool)
    for anillos in polis:
        ins = np.zeros(px.shape, bool)
        for ring in anillos:
            x, y = ring[:, 0], ring[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1)
            for i in range(len(x)):
                cruza = ((y[i] > py) != (y1[i] > py)) & (px < (x1[i] - x[i]) * (py - y[i]) / ((y1[i] - y[i]) or 1e-12) + x[i])
                ins ^= cruza
        res |= ins
    return res


class IndicePoligonos:
    """Localiza en qué polígono cae cada punto, con filtro previo por caja."""
    def __init__(self, polis_lista):
        self.p = polis_lista
        self.bb = np.array([[min(r[:, 0].min() for a in p for r in a), min(r[:, 1].min() for a in p for r in a),
                             max(r[:, 0].max() for a in p for r in a), max(r[:, 1].max() for a in p for r in a)] if p else [0, 0, -1, -1]
                            for p in polis_lista])

    def buscar(self, px, py):
        px = np.asarray(px, float); py = np.asarray(py, float); res = np.full(px.shape, -1)
        for j, p in enumerate(self.p):
            b = self.bb[j]
            m = (res < 0) & (px >= b[0]) & (px <= b[2]) & (py >= b[1]) & (py <= b[3])
            if m.any():
                idx = np.where(m)[0]
                ok = dentro(px[idx], py[idx], p)
                res[idx[ok]] = j
        return res


def hex_de(x, y):
    q = (math.sqrt(3) / 3 * x - y / 3) / R; r = (2 / 3 * y) / R
    xc, zc = q, r; yc = -xc - zc
    rx, ry, rz = round(xc), round(yc), round(zc)
    dx, dy, dz = abs(rx - xc), abs(ry - yc), abs(rz - zc)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return int(rx), int(rz)


def centro_hex(q, r):
    return R * math.sqrt(3) * (q + r / 2), R * 1.5 * r
