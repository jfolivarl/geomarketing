# Pruebas

Se ejecutan con `pytest` desde la raíz del repositorio (`pip install -r requirements-dev.txt`).
Las pruebas de `modelo.js` necesitan Node.js: cargan el mismo archivo que usa la web.

| Archivo | Qué comprueba |
|---|---|
| `test_huff.py` | Huff: las probabilidades de cada tesela suman 1, no hay negativas y toda la demanda se reparte; la agencia más cercana capta más |
| `test_getis_ord.py` | Gi*: un foco sintético sale como punto caliente al 99 % y lejos no hay patrón; una rejilla uniforme no da puntos calientes |
| `test_dasimetria.py` | Reparto dasimétrico: se conserva la población total y la de cada sección, con manzanas o con rejilla fina |
| `test_red.py` | Dijkstra en un grafo de juguete: camino más corto, tramo hasta la calle y tope de distancia |
| `test_geometria.py` | EPSG:25830 → grados (meridiano central y vuelta con una fórmula directa independiente, error < 1 cm) y asignación de puntos a teselas |
| `test_agencias.py` | Limpieza de direcciones antes de geocodificar |
