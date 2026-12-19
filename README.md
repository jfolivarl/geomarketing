# Geomarketing · ¿Dónde abrir una agencia de viajes en Zaragoza?

[![Comprobaciones](https://github.com/jfolivarl/geomarketing/actions/workflows/ci.yml/badge.svg)](https://github.com/jfolivarl/geomarketing/actions/workflows/ci.yml)
[![Datos reales](https://github.com/jfolivarl/geomarketing/actions/workflows/datos.yml/badge.svg)](https://github.com/jfolivarl/geomarketing/actions/workflows/datos.yml)
[![Código: MIT](https://img.shields.io/badge/c%C3%B3digo-MIT-1DA0AB)](LICENSE)
[![Datos: ODbL](https://img.shields.io/badge/datos-ODbL%201.0-1DA0AB)](LICENSE-DATA.md)

Estudio de geomarketing con datos abiertos que ordena los barrios de Zaragoza por su potencial para una agencia de viajes física. Reparte el padrón en teselas hexagonales de 450 m, estima la facturación potencial de seis productos turísticos y elige ubicaciones con un modelo de máxima cobertura y el modelo de Huff. Los datos se actualizan solos cada mes.

## Resultado

- **Dónde abrir:** con un área de influencia de 10 minutos a pie, la mejor ubicación está en **Oliver - Valdefierro**, que cubre unos 9,8 M€ anuales de facturación potencial sin agencia cerca; le siguen Actur - Rey Fernando y Miralbueno.
- **Robustez:** la recomendación es sólida en los supuestos de demanda (primera en las 1.000 simulaciones), pero depende de cómo se defina el área de influencia.
- **Validación indirecta:** las agencias que ya existen están en teselas con más facturación potencial por habitante de la que daría el azar.

Cifras de la ejecución de diciembre de 2026; la web se recalcula con cada actualización de datos.

## Enlaces

| | |
|---|---|
| **Web y visor** | https://jfolivarl.github.io/geomarketing/ |
| **Artículo** | [PDF](https://jfolivarl.github.io/geomarketing/paper/salida/geomarketing.pdf) · [HTML](https://jfolivarl.github.io/geomarketing/paper/salida/geomarketing.html) |
| **Metodología técnica** | [docs/METODOLOGIA.md](docs/METODOLOGIA.md) |
| **Hallazgos metodológicos** | [docs/HALLAZGOS.md](docs/HALLAZGOS.md) |
| **Diccionario de datos** | [docs/DATA.md](docs/DATA.md) |
| **Pendientes** | [docs/PENDIENTES.md](docs/PENDIENTES.md) |
| **Autor** | [Sobre el autor](https://jfolivarl.github.io/geomarketing/autor.html) |

## Cómo citar

> Olivar Londoño, J. F. (2026). *Geomarketing: estudio y visor para decidir dónde abrir una agencia de viajes en Zaragoza* (Versión 1.0.0) [Software]. https://github.com/jfolivarl/geomarketing

Los metadatos están en [CITATION.cff](CITATION.cff); GitHub muestra el botón «Cite this repository».

## Qué incluye el visor

- **¿Dónde abrir?** Ubicación recomendada y dos alternativas, con su cuota de mercado prevista.
- **Población, renta y perfiles de barrio** (segmentación geodemográfica con k-means).
- **Demanda estimada** por tesela y por segmento de cliente.
- **Puntos calientes** de demanda (Getis-Ord Gi*).
- **Competencia y cobertura**: distancia al local más cercano.
- **Mejores ubicaciones** con el modelo de máxima cobertura (Church y ReVelle).
- **Simulador de apertura** con el modelo gravitacional de Huff: cuota y canibalización.
- **Zonas para campañas**: ranking copiable por zona (equivalente a código postal).
- **Geocodificador** de direcciones con CartoCiudad (IGN).
- **Productos**: mezcla de producto por tesela (gran viaje, cruceros, Disney y parques, viaje étnico, solo vuelo y billetes, solo alojamiento y escapadas) según edad, niños, población extranjera y poder adquisitivo (parte de la población que supera el umbral de renta de cada producto: 25.000 € por persona para gran viaje, 19.000 € para cruceros, 40.000 € por hogar para Disney); cercanía en tiempo a pie o en bus y tranvía, con un alcance distinto por producto; modelo de Huff por producto con la compra online como alternativa. Los pesos son supuestos (ver `productos.js`) que se pueden calibrar con ventas reales.
- **Mapas base**: azul oscuro, callejero (OpenStreetMap), mapa del IGN y satélite (ortofoto PNOA). La conclusión se abre sobre la ortofoto, a unos 3 km, con los límites y nombres de zona.

## Cómo se construyen los datos

El flujo (`pipeline.py`, con el código en `src/geomk`) se ejecuta en GitHub Actions el día 3 de cada mes (y a mano desde la pestaña **Actions → Datos reales → Run workflow**):

1. **Descarga** las fuentes oficiales (tabla inferior).
2. **Reparto dasimétrico**: la población de cada sección censal se reparte entre sus manzanas según los residentes de cada una, y las manzanas se agrupan en teselas hexagonales de 450 m de lado. Así no se asigna población a parques, polígonos o al río.
3. **Zonas**: cada tesela toma el nombre de su junta municipal.
4. **Competencia**: agencias del registro de Aragón (geocodificadas con CartoCiudad) y de OpenStreetMap, sin duplicados; peluquerías (generales e infantiles) y dentistas de OpenStreetMap.
5. **Distancias por calles** desde cada tesela al local más cercano, sobre la red peatonal de OpenStreetMap (Dijkstra multi-origen).
6. **Publica** `datos.js`. El visor y la memoria lo leen y dejan de usar la rejilla de demostración.

Si una fuente falla, el flujo sigue con las demás y lo anota; si falla la población, conserva los datos anteriores. El resultado de cada ejecución aparece como tabla en la pestaña Actions.

| Fuente | Organismo | Uso |
|---|---|---|
| Secciones censales e indicadores del padrón (`cusec_sociobasic`) | Ayuntamiento de Zaragoza (IDEZar) | Población por edades y hogares |
| Población por manzana | Ayuntamiento de Zaragoza | Reparto dasimétrico |
| Renta por sección censal | INE, Atlas de Distribución de Renta (vía Ayuntamiento) | Renta por persona |
| Juntas municipales | Ayuntamiento de Zaragoza | Nombres de zona |
| Agencias de viaje registradas | Gobierno de Aragón (Aragón Open Data) | Competencia |
| CartoCiudad | Instituto Geográfico Nacional | Geocodificación |
| Paradas de bus y tranvía | OpenStreetMap | Tiempo en transporte público |
| Oficinas de cadenas (`data/manual/marcas.csv`) | Webs de las marcas y directorios (Tiendeo, Páginas Amarillas) | Competencia: El Corte Inglés, Halcón, B the travel brand, Carrefour… |
| Negocios, río Ebro y calles | OpenStreetMap (Overpass) | Competencia, cartografía y distancias |
| Encuesta de Turismo de Residentes | INE | Probabilidad de viajar por edad e ingresos |

Para ejecutarlo en local: `pip install -r requirements.txt` y `python pipeline.py`. Los parámetros se cambian en `config/parametros.yaml`.

## Reproducibilidad

- **Versiones fijas:** `requirements.txt` fija la versión exacta de cada librería (Python 3.12).
- **Registro de cada ejecución:** `data/processed/manifest.json` guarda la fecha, el commit, las versiones, la huella SHA-256 de los parámetros, de `marcas.csv` y de `datos.js`, y el estado de cada fuente.
- **Docker:** `docker build -t geomarketing .` y después `docker run --rm -v "$PWD:/app" geomarketing` (flujo) o `docker run --rm geomarketing pytest` (pruebas).
- **Pruebas:** `pip install -r requirements-dev.txt` y `pytest`. Comprueban Huff y Gi* sobre el `modelo.js` real (necesitan Node.js), el reparto dasimétrico, Dijkstra y la geometría. GitHub las ejecuta en cada cambio junto con `ruff check .`.
- **Coordenadas:** datos de entrada en EPSG:25830, cálculos en un plano local en metros; detalle y error de escala en [docs/SISTEMA_REFERENCIA.md](docs/SISTEMA_REFERENCIA.md).

## Estructura del repositorio

| Ruta | Qué es |
|---|---|
| `index.html` | Inicio con las fichas; memoria, metodología y conclusiones |
| `visor.html` | Visor del estudio de agencias de viajes |
| `visor.js` · `visor.css` | Visor compartido por todos los sectores |
| `modelo.js` | Motor de cálculo (Huff, Gi*, máxima cobertura) y fichas de cada sector |
| `productos.js` | Productos turísticos: ticket, umbral de poder adquisitivo y alcance |
| `datos.js` | Datos reales generados por el flujo (no se edita a mano) |
| `logo.png` | Logotipo |
| `apple-touch-icon.png` · `icono-192.png` · `icono-512.png` · `manifest.webmanifest` | Icono y nombre al añadir la web a la pantalla de inicio del móvil |
| `pipeline.py` | Lanzador del flujo de datos reales |
| `src/geomk/` | Código del flujo: fuentes, geometría, agencias, red de calles y construcción de `datos.js` |
| `config/parametros.yaml` | Parámetros del flujo: origen de coordenadas, lado de la tesela, fuentes y umbrales |
| `data/manual/marcas.csv` | Oficinas físicas de las grandes cadenas, mantenidas a mano |
| `data/raw/` · `data/processed/manifest.json` | Descargas (fuera del repositorio) y registro de la última ejecución |
| `docs/` | Documentación técnica: metodología, diccionario de datos y sistema de referencia |
| `analisis/` | Sensibilidad, Monte Carlo y validación indirecta del modelo |
| `tests/` | Pruebas automáticas (pytest) |
| `paper/` | Artículo en Quarto, referencias y artículo generado en `salida/` |
| `autor.html` | Página «Sobre el autor» |
| `borradores/visor-peluqueria.html` | Borrador de otro sector (peluquería infantil), fuera del estudio y sin enlace |
| `requirements.txt` · `requirements-dev.txt` | Dependencias del flujo con versiones fijas; herramientas de pruebas y estilo |
| `pyproject.toml` | Configuración del paquete, de pytest y de ruff |
| `Dockerfile` | Entorno reproducible para ejecutar el flujo y las pruebas |
| `.github/workflows/datos.yml` | Tarea automática mensual de GitHub Actions |
| `.github/workflows/ci.yml` | Comprobaciones en cada cambio: ruff, pytest, CITATION.cff y Docker |
| `.github/workflows/articulo.yml` | Genera el artículo en HTML y PDF |
| `LICENSE` · `LICENSE-DATA.md` · `CITATION.cff` · `.zenodo.json` · `CHANGELOG.md` | Licencias, cita, metadatos de Zenodo y registro de cambios |

Los archivos de la web están en la raíz para que sus direcciones públicas no cambien.

Para añadir un sector nuevo basta con escribir su ficha en `modelo.js` (clientes, demanda, competencia, radio y productos) y copiar `borradores/visor-peluqueria.html` a la raíz, quitando `../` de sus rutas y cambiando el nombre del sector.

## Limitaciones

Sin datos de ventas, las cifras en euros son orientativas y los supuestos de cada producto están sin calibrar; la probabilidad de viajar es una media nacional; la renta es de 2022; todas las agencias pesan igual; y el resultado depende del área de influencia. La lista completa está en la [metodología](docs/METODOLOGIA.md#14-limitaciones).

## Transparencia sobre el uso de IA

Parte del código y de la redacción se desarrolló con asistencia de herramientas de inteligencia artificial. El planteamiento del estudio, la elección de modelos y fuentes, los supuestos, la revisión de resultados y la validación son del autor, que asume la responsabilidad de todo el contenido.

## Licencias y atribuciones

- **Código:** [MIT](LICENSE).
- **`datos.js`:** [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), porque incluye datos derivados de OpenStreetMap.
- **Textos, memoria, figuras y mapas:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).

Atribuciones obligatorias: © colaboradores de OpenStreetMap (ODbL) · CartoCiudad y PNOA CC BY 4.0 ign.es · Instituto Nacional de Estadística (INE) · Ayuntamiento de Zaragoza · Gobierno de Aragón (Aragón Open Data). El detalle está en [LICENSE-DATA.md](LICENSE-DATA.md).

## Autor

[Juan Felipe Olivar Londoño](https://jfolivarl.github.io/geomarketing/autor.html) · Consultor territorial · [jfolivarl.github.io](https://jfolivarl.github.io)
