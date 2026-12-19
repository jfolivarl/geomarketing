"""Red de calles de OpenStreetMap y distancias por Dijkstra multi-origen."""
import math

import numpy as np

from .config import CFG
from .fuentes import overpass
from .geometria import a_local
from .registro import log, aviso, fuente


def red_calles(bbox):
    s, w, n, e = bbox
    q = f"""[out:json][timeout:400][maxsize:1073741824];
way["highway"]["highway"!~"motorway|motorway_link|trunk|trunk_link|construction|proposed|raceway|bus_guideway|platform"]["access"!~"private|no"]["foot"!="no"]({s},{w},{n},{e});
out geom;"""
    try:
        js = overpass(q)
    except Exception:
        aviso('Sin red de calles: las distancias se calculan en línea recta.')
        fuente('Red de calles (OpenStreetMap)', 'error', 'distancias en línea recta')
        return None
    import networkx as nx
    G = nx.Graph()
    for el in js.get('elements', []):
        g = el.get('geometry') or []
        pts = [(round(p['lon'], 7), round(p['lat'], 7)) for p in g]
        for (lo1, la1), (lo2, la2) in zip(pts, pts[1:]):
            x1, y1 = a_local(lo1, la1); x2, y2 = a_local(lo2, la2)
            G.add_edge((lo1, la1), (lo2, la2), w=float(math.hypot(x2 - x1, y2 - y1)))
    if G.number_of_nodes() < 100:
        aviso('Red de calles incompleta: distancias en línea recta.')
        return None
    # Solo el componente conexo mayor
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    fuente('Red de calles (OpenStreetMap)', 'ok', f'{G.number_of_nodes()} nodos')
    log(f'red de calles: {G.number_of_nodes()} nodos')
    return G


def distancias_red(G, destinos, origenes, tope=CFG['red']['tope_m']):
    """Distancia por calles desde cada origen al destino más cercano (multi-fuente Dijkstra)."""
    import networkx as nx
    nodos = list(G.nodes)
    nx_, ny_ = a_local([n[0] for n in nodos], [n[1] for n in nodos])
    celda = float(CFG['red']['celda_m'])
    rej = {}
    for i, (a, b) in enumerate(zip(nx_, ny_)):
        rej.setdefault((int(a // celda), int(b // celda)), []).append(i)

    def cercano(x, y):
        cx, cy = int(x // celda), int(y // celda)
        for rad in range(0, 8):
            cand = [i for dx in range(-rad, rad + 1) for dy in range(-rad, rad + 1) for i in rej.get((cx + dx, cy + dy), [])]
            if cand:
                d = [(nx_[i] - x) ** 2 + (ny_[i] - y) ** 2 for i in cand]
                k = int(np.argmin(d))
                return nodos[cand[k]], math.sqrt(d[k])
        return None, None

    fuentes = {}
    for p in destinos:
        n, d0 = cercano(p['x'], p['y'])
        if n is not None:
            fuentes[n] = min(fuentes.get(n, 1e9), d0)
    if not fuentes:
        return None
    # Arista virtual para incluir el tramo hasta el portal
    H = G.copy(); H.add_node('_src')
    for n, d0 in fuentes.items():
        H.add_edge('_src', n, w=d0)
    dist = nx.single_source_dijkstra_path_length(H, '_src', cutoff=tope, weight='w')
    out = []
    for (x, y) in origenes:
        n, d0 = cercano(x, y)
        out.append(round(dist.get(n, tope) + (d0 or 0)) if n is not None else None)
    return out
