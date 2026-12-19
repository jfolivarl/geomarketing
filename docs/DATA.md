# Diccionario de datos

`datos.js` es el único archivo de datos que lee la web. Lo genera el flujo (`pipeline.py` → `src/geomk`) una vez al mes y define `window.DATOS`, un objeto JSON. Licencia: ODbL 1.0 (ver [LICENSE-DATA.md](../LICENSE-DATA.md)).

Coordenadas `x`, `y`: metros en el plano local descrito en [SISTEMA_REFERENCIA.md](SISTEMA_REFERENCIA.md) (origen −0,885°, 41,648°).

Cifras de la ejecución del 10 de diciembre de 2026.

## 1. Fuentes

| Fuente | Organismo | Conjunto | Fecha de los datos | Cobertura en la última ejecución |
|---|---|---|---|---|
| Secciones censales e indicadores del padrón | Ayuntamiento de Zaragoza (IDEZar) | `cusec_sociobasic` (WFS) | 2025 | 502 secciones |
| Renta por sección | INE, Atlas de Distribución de Renta de los Hogares (publicado por el Ayuntamiento) | `CUSEC_RENTA22_PERSONAHOGAR_24` | 2022 | 501 secciones |
| Población por manzana | Ayuntamiento de Zaragoza | `MZN_SUPMEDIAVIV_24` | 2024 | 2.783 manzanas |
| Juntas municipales | Ayuntamiento de Zaragoza | `DSTMUN_SUPMEDIAVIV_24` | 2024 | 29 juntas |
| Agencias registradas | Gobierno de Aragón, Aragón Open Data | Registro de agencias de viajes (CKAN) | Consulta mensual | 71 de 77 en Zaragoza geocodificadas |
| Oficinas de cadenas | Recopilación propia (`data/manual/marcas.csv`) | — | Revisión manual | 28 de 28 geocodificadas |
| Negocios | OpenStreetMap (Overpass) | `shop=travel_agency`, `shop=hairdresser`, `amenity=dentist` | Consulta mensual | 48 agencias |
| Red de calles | OpenStreetMap | Vías transitables a pie (sin autopistas, autovías ni vías privadas) | Consulta mensual | 380.102 nodos |
| Paradas | OpenStreetMap | Bus y tranvía | Consulta mensual | 1.145 de bus y 50 de tranvía |
| Geocodificación | IGN, CartoCiudad | Geocodificador | Consulta mensual | — |

Las fechas de cada ejecución, el estado de cada fuente y sus avisos quedan en `datos.js` (`meta.fuentes`, `meta.avisos`) y en `data/processed/manifest.json`.

## 2. Estructura de `datos.js`

| Clave | Tipo | Contenido |
|---|---|---|
| `meta` | objeto | Metadatos de la ejecución (tabla 3) |
| `R` | número | Lado de la tesela hexagonal (m): 450 |
| `teselas` | lista | Una entrada por tesela con población (tabla 4); 198 en la última ejecución |
| `zonas` | lista | Juntas municipales con teselas: `name`, `cx`, `cy` (centro ponderado por población) |
| `comp` | objeto | Negocios por sector (`agencias`, `peluqueria`, `dentista`), tabla 5 |
| `dist` | objeto | Por sector, distancia por calles (m) desde cada tesela al negocio más cercano, en el orden de `teselas` |
| `rio` | lista | Trazado del Ebro como listas de puntos `[x, y]` (solo para el mapa) |

## 3. `meta`

| Campo | Contenido |
|---|---|
| `generado` | Fecha de la ejecución (AAAA-MM-DD, UTC) |
| `fuentes` | Lista de `{nombre, estado, detalle}`; `estado` es `ok` o un aviso |
| `avisos` | Incidencias de la ejecución (fuentes caídas, datos reutilizados) |
| `origen` | `[λ₀, φ₀, kₓ, k_y]` del plano local |
| `tesela_m` | Lado de la tesela (m) |
| `distancias` | `calles` si se calcularon por la red de OpenStreetMap; `linea_recta` si la red no respondió |

## 4. `teselas`

| Campo | Unidad | Definición | Origen |
|---|---|---|---|
| `id` | — | Número de tesela (1…n) | Flujo |
| `q`, `r` | — | Coordenadas axiales del hexágono | Flujo |
| `x`, `y` | m | Centro de la tesela | Flujo |
| `pop` | habitantes | Población repartida desde las secciones (reparto dasimétrico) | Padrón por sección |
| `p0` | proporción | Menores de 16 años | Padrón (`psmn16`) |
| `p1` | proporción | 16 a 34 años, aproximado como 15–39 × 19/25 | Padrón (`ps15a39`) |
| `p65` | proporción | 65 años o más | Padrón (`ps65yms`) |
| `p2` | proporción | Resto (35 a 64 años): 1 − p0 − p1 − p65 | Derivado |
| `renta` | €/persona y año | Renta neta media por persona, media ponderada por población | INE, ADRH 2022 |
| `hh` | personas | Personas por hogar | Padrón (`hg`, `ps_hg`) |
| `k012` | proporción | Niños de 0 a 12 años: 0–4 + 5–9 + 3/6 de 10–15 | Padrón (`psmn5`, `ps5a9`, `psmn16`) |
| `ext` | proporción | Población extranjera (solo si la sección la publica) | Padrón o ADRH |
| `z` | índice | Junta municipal (posición en `zonas`) | Juntas |
| `dps` | m | Distancia en línea recta a la parada de bus o tranvía más cercana | OpenStreetMap |

Solo se conservan teselas con 20 habitantes o más (`config/parametros.yaml`).

## 5. `comp` (negocios)

| Campo | Contenido |
|---|---|
| `x`, `y` | Posición (m) |
| `name` | Nombre (máximo 60 caracteres) |
| `tipo` | `agencia`, `infantil`, `general` o `dentista` |
| `src` | Origen: `marca` (oficinas de cadenas), `aragon` (registro autonómico), `osm` (OpenStreetMap) o `anterior` (reutilizado de la ejecución previa) |
| `dps` | Distancia a la parada más cercana (m), solo agencias |

Las agencias de varias fuentes se fusionan: dos registros a menos de 60 m, o de la misma cadena a menos de 250 m, cuentan como uno. En la última ejecución quedaron 107 agencias: 57 del registro de Aragón, 27 de cadenas y 23 solo de OpenStreetMap.

## 6. Archivos de entrada mantenidos a mano

`data/manual/marcas.csv` (separador `;`): `marca`, `direccion`, `cp`, `fuente`, y `lon`, `lat` opcionales para fijar a mano una posición. Las oficinas físicas de las grandes cadenas no siempre figuran en el registro autonómico con su dirección comercial, por eso se recogen aparte.
