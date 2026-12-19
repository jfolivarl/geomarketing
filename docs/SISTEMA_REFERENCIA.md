# Sistema de referencia y coordenadas

## 1. Datos de entrada

| Fuente | Sistema de referencia |
|---|---|
| Ayuntamiento de Zaragoza (secciones, manzanas, juntas, renta) | ETRS89 / UTM huso 30N — **EPSG:25830** (metros) |
| OpenStreetMap, CartoCiudad, Aragón Open Data geocodificado | WGS84 / ETRS89 geográficas — EPSG:4326 / EPSG:4258 (grados) |

A la escala de una ciudad, ETRS89 y WGS84 se consideran coincidentes (diferencia inferior a 1 m).

## 2. De EPSG:25830 a grados

`geomk.geometria.utm30_a_lonlat` aplica la inversa de la proyección transversa de Mercator sobre el elipsoide GRS80 (a = 6 378 137 m, 1/f = 298,257222101, k₀ = 0,9996, meridiano central −3°, falso este 500 000 m).

Las pruebas (`tests/test_geometria.py`) comprueban que:

- en el meridiano central (E = 500 000 m) la longitud es exactamente −3°;
- tres puntos de Zaragoza pasados a UTM con la fórmula directa (Snyder, 1987) y devueltos a grados con el código del flujo vuelven a su sitio con un error menor de 1 cm.

## 3. Coordenadas locales en metros

El flujo (`src/geomk`) y la web (`modelo.js`) trabajan en un plano local en metros con origen en el centro de Zaragoza:

$$x = (\lambda - \lambda_0)\,k_x \qquad y = (\varphi - \varphi_0)\,k_y$$

con λ₀ = −0,885°, φ₀ = 41,648°, kₓ = 83 300 m/grado y k_y = 111 000 m/grado (`config/parametros.yaml` y `modelo.js`, que deben coincidir).

Es una proyección equirrectangular local: conserva bien las distancias cerca del origen y es la que usan la rejilla de teselas, las distancias de Huff y la cobertura.

### Error de escala medido

Metros reales por grado sobre GRS80, comparados con los factores fijos:

| Latitud | m por grado de longitud (real) | Error de kₓ = 83 300 | m por grado de latitud (real) | Error de k_y = 111 000 |
|---|---|---|---|---|
| 41,60° (sur de la ciudad) | 83 367,6 | −0,08 % | — | — |
| 41,648° (origen) | 83 305,8 | −0,007 % | 111 066,5 | −0,06 % |
| 41,70° (norte de la ciudad) | 83 238,8 | +0,07 % | — | — |

Fórmulas: m/grado de longitud = (π/180)·a·cos φ / √(1 − e² sin² φ); m/grado de latitud = (π/180)·a(1 − e²) / (1 − e² sin² φ)^{3/2}.

**Efecto en los resultados:** como máximo unos 3 m en un recorrido de 4 km y menos de 0,4 m en el lado de una tesela (450 m). Es despreciable frente a la precisión de la geocodificación (decenas de metros) y no se corrige, para no cambiar los resultados publicados.

## 4. Teselas

Rejilla hexagonal de lado R = 450 m (`config/parametros.yaml`) en el plano local, con coordenadas axiales (q, r). Centro de la tesela: x = R·√3·(q + r/2), y = 1,5·R·r. Superficie: (3√3/2)·R² ≈ 0,526 km².

## Referencias

Snyder, J. P. (1987). *Map projections: A working manual* (U.S. Geological Survey Professional Paper 1395). U.S. Government Printing Office. https://doi.org/10.3133/pp1395
