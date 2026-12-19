# Licencias de los datos, textos y resultados

Este repositorio combina tres tipos de contenido con licencias distintas.

| Contenido | Archivos | Licencia |
|---|---|---|
| Código | `*.html`, `*.css`, `*.js` (salvo `datos.js`), `*.py`, flujos de GitHub Actions | [MIT](LICENSE) |
| Base de datos derivada | `datos.js` | [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| Textos, memoria, figuras y mapas | Contenido de la web, `README.md` y documentación | [Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.es) |
| Lista de oficinas de cadenas | `data/manual/marcas.csv` | CC BY 4.0 (recopilación propia de direcciones) |

## Por qué `datos.js` es ODbL

`datos.js` mezcla datos oficiales con datos derivados de OpenStreetMap: negocios, paradas de bus y tranvía, el río y las distancias calculadas sobre la red de calles. La licencia de OpenStreetMap obliga a que una base de datos derivada que se pone a disposición del público siga bajo ODbL. Por eso todo `datos.js` se publica bajo ODbL 1.0.

Los mapas, figuras y textos que se generan a partir de esos datos son «obras producidas» en el sentido de la ODbL. Pueden llevar otra licencia (aquí CC BY 4.0), siempre que mantengan la atribución a OpenStreetMap.

## Atribuciones obligatorias

Cualquier reutilización de `datos.js`, de la web o de sus mapas debe mantener estas atribuciones:

| Fuente | Datos usados | Licencia | Atribución |
|---|---|---|---|
| OpenStreetMap | Negocios, red de calles, paradas de bus y tranvía, río | ODbL 1.0 | «© colaboradores de OpenStreetMap», con enlace a <https://www.openstreetmap.org/copyright> |
| Instituto Geográfico Nacional (IGN) · CartoCiudad | Geocodificación de direcciones; mapas de fondo IGN y PNOA en el visor | CC BY 4.0 (Orden FOM/2807/2015) | «CartoCiudad CC BY 4.0 ign.es» y «PNOA CC BY 4.0 ign.es» |
| Instituto Nacional de Estadística (INE) | Atlas de Distribución de Renta de los Hogares; Encuesta de Turismo de Residentes (parámetros) | CC BY 4.0 | «Fuente: Instituto Nacional de Estadística (INE)» |
| Ayuntamiento de Zaragoza · IDEZar | Secciones censales e indicadores del padrón, población por manzana, juntas municipales | Condiciones generales de reutilización del Ayuntamiento (Ley 37/2007) [VERIFICAR licencia concreta de cada conjunto en el catálogo] | «Origen de los datos: Ayuntamiento de Zaragoza» |
| Gobierno de Aragón · Aragón Open Data | Registro de agencias de viajes | CC BY 4.0 | «Origen de los datos: Gobierno de Aragón · Aragón Open Data» |
| Esri | Mapas de fondo «Azul oscuro» y parte del «Satélite» (solo visualización, no se descargan datos) | Condiciones de uso de Esri | «© Esri» y proveedores que muestra el visor |

## Directorios comerciales

Las direcciones de oficinas de cadenas de `data/manual/marcas.csv` se han recopilado a mano a partir de Tiendeo, Páginas Amarillas y bodas.net, más dos posiciones por conocimiento local. Solo se reutilizan hechos (marca y dirección), no textos ni imágenes de esos sitios. La columna `fuente` indica el origen de cada fila.
