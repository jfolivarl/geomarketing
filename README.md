# Geomarketing

Estudios de localización y mercado con datos abiertos y análisis espacial. Cada estudio es una ficha con su visor cartográfico, su memoria, su metodología y sus conclusiones.

**Web:** https://jfolivarl.github.io/geomarketing/

## Estudios

| Estudio | Estado | Pregunta que responde |
|---|---|---|
| Agencias de viajes en Zaragoza | Completo | Dónde abrir, dónde anunciarse y qué vender en cada barrio |

## Qué hace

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

## Teselas hexagonales

Los datos se reúnen en una rejilla de hexágonos de 450 m de lado (unos 0,53 km²). Todas las teselas son iguales y comparables, y cada una tiene seis vecinas a la misma distancia, lo que da cálculos de vecindad y distancia más fiables que con secciones censales de tamaños muy distintos.

## Archivos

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
| `tests/` · `paper/` | Pruebas y artículo (referencias en `paper/referencias.bib`) |
| `borradores/visor-peluqueria.html` | Borrador de otro sector (peluquería infantil), fuera del estudio y sin enlace |
| `requirements.txt` · `requirements-dev.txt` | Dependencias del flujo con versiones fijas; herramientas de pruebas y estilo |
| `pyproject.toml` | Configuración del paquete, de pytest y de ruff |
| `Dockerfile` | Entorno reproducible para ejecutar el flujo y las pruebas |
| `.github/workflows/datos.yml` | Tarea automática mensual de GitHub Actions |
| `.github/workflows/ci.yml` | Comprobaciones en cada cambio: ruff, pytest, CITATION.cff y Docker |
| `LICENSE` · `LICENSE-DATA.md` · `CITATION.cff` · `.zenodo.json` · `CHANGELOG.md` | Licencias, cita, metadatos de Zenodo y registro de cambios |

Los archivos de la web están en la raíz para que sus direcciones públicas no cambien.

Para añadir un sector nuevo basta con escribir su ficha en `modelo.js` (clientes, demanda, competencia, radio y productos) y copiar `borradores/visor-peluqueria.html` a la raíz, quitando `../` de sus rutas y cambiando el nombre del sector.

## Datos reales: cómo se construyen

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

## Documentación técnica

- [Metodología](docs/METODOLOGIA.md): fórmulas de cada paso, supuestos con su origen, sensibilidad, incertidumbre, validación indirecta, limitaciones y referencias.
- [Hallazgos metodológicos](docs/HALLAZGOS.md): conclusiones sobre el método, fase a fase.
- [Diccionario de datos](docs/DATA.md): fuentes, fechas, cobertura y cada campo de `datos.js`.
- [Sistema de referencia](docs/SISTEMA_REFERENCIA.md).

**Robustez del resultado.** Con un área de influencia de 10 minutos a pie (800 m), Oliver - Valdefierro es la mejor ubicación en las 1.000 combinaciones de supuestos simuladas. La elección sí cambia si se define otra área de influencia (ver [Metodología, apartados 11 y 12](docs/METODOLOGIA.md#11-análisis-de-sensibilidad)).

## Reproducibilidad

- **Versiones fijas:** `requirements.txt` fija la versión exacta de cada librería (Python 3.12).
- **Registro de cada ejecución:** `data/processed/manifest.json` guarda la fecha, el commit, las versiones, la huella SHA-256 de los parámetros, de `marcas.csv` y de `datos.js`, y el estado de cada fuente.
- **Docker:** `docker build -t geomarketing .` y después `docker run --rm -v "$PWD:/app" geomarketing` (flujo) o `docker run --rm geomarketing pytest` (pruebas).
- **Pruebas:** `pip install -r requirements-dev.txt` y `pytest`. Comprueban Huff y Gi* sobre el `modelo.js` real (necesitan Node.js), el reparto dasimétrico, Dijkstra y la geometría. GitHub las ejecuta en cada cambio junto con `ruff check .`.
- **Coordenadas:** datos de entrada en EPSG:25830, cálculos en un plano local en metros; detalle y error de escala en [docs/SISTEMA_REFERENCIA.md](docs/SISTEMA_REFERENCIA.md).

## Limitaciones conocidas

- La probabilidad de viajar es una media nacional por edad e ingresos; el tramo de 3.500 € o más al mes es un supuesto.
- La renta oficial llega con unos dos años de retraso.
- Los cortes de pelo al año por niño son supuestos orientativos.
- El modelo de Huff usa un atractivo fijo por tipo de local; se puede calibrar con datos de ventas.

## Transparencia sobre el uso de IA

Parte del código y de la redacción se desarrolló con asistencia de herramientas de inteligencia artificial. El planteamiento del estudio, la elección de modelos y fuentes, los supuestos, la revisión de resultados y la validación son del autor, que asume la responsabilidad de todo el contenido.

## Licencias y atribuciones

- **Código:** [MIT](LICENSE).
- **`datos.js`:** [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), porque incluye datos derivados de OpenStreetMap.
- **Textos, memoria, figuras y mapas:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).

Atribuciones obligatorias: © colaboradores de OpenStreetMap (ODbL) · CartoCiudad y PNOA CC BY 4.0 ign.es · Instituto Nacional de Estadística (INE) · Ayuntamiento de Zaragoza · Gobierno de Aragón (Aragón Open Data). El detalle está en [LICENSE-DATA.md](LICENSE-DATA.md).

## Autor

Juan Felipe Olivar Londoño · Consultor territorial · [jfolivarl.github.io](https://jfolivarl.github.io)
