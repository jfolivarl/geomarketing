"""Distancias por calles (Dijkstra multi-origen) en un grafo de juguete con distancias conocidas."""
import networkx as nx

from geomk.config import LON0, LAT0, KX, KY
from geomk.red import distancias_red


def nodo(x, y):
    """Coordenadas locales (m) → nodo (lon, lat), como los nodos de la red de OpenStreetMap."""
    return (LON0 + x / KX, LAT0 + y / KY)


def test_camino_mas_corto():
    #  A(0,0) ─1000─ B(1000,0) ─1000─ C(1000,1000);  atajo A–C de 5000 m (calle con rodeo)
    A, B, C = nodo(0, 0), nodo(1000, 0), nodo(1000, 1000)
    G = nx.Graph()
    G.add_edge(A, B, w=1000.0); G.add_edge(B, C, w=1000.0); G.add_edge(A, C, w=5000.0)
    d = distancias_red(G, [{'x': 0, 'y': 0}], [(1000, 1000), (1000, 0), (0, 0)])
    assert d == [2000, 1000, 0]


def test_suma_el_tramo_hasta_la_calle():
    """Un destino a 30 m del nodo más cercano suma esos 30 m al recorrido."""
    A, B = nodo(0, 0), nodo(1000, 0)
    G = nx.Graph(); G.add_edge(A, B, w=1000.0)
    d = distancias_red(G, [{'x': 0, 'y': 30}], [(1000, 0)])
    assert d == [1030]


def test_tope():
    """Más allá del tope, la distancia se queda en el tope."""
    A, B = nodo(0, 0), nodo(3000, 0)
    G = nx.Graph(); G.add_edge(A, B, w=3000.0)
    assert distancias_red(G, [{'x': 0, 'y': 0}], [(3000, 0)], tope=2000) == [2000]
