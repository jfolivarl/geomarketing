# Registro de cambios

Todos los cambios relevantes del proyecto se anotan aquí.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/). Antes de la versión 1.0.0 no hubo versiones numeradas; el historial anterior se resume por fechas.

## [Sin publicar]

### Cambiado
- Nueva paleta de los mapas y gráficos, en tonos naturales y apagados (azules fríos, verde azulado, grises helados, musgo y tierra) y con transparencia en las teselas; categorías comprobadas para daltonismo. La ubicación recomendada y todos los resultados no cambian.
- El mapa de la portada usa las paletas «Verdes nebulosos» y «Moderno y urbano»: verdes grisáceos para la demanda, amarillo sol para las zonas de más demanda, río azul acero y rótulos en carbón y hueso.

## [1.0.0] - 2026-12-19

Primera versión publicada del estudio de agencias de viajes en Zaragoza. El DOI de Zenodo queda pendiente (ver [docs/PENDIENTES.md](docs/PENDIENTES.md)).

### Añadido
- Licencia MIT para el código (`LICENSE`).
- Licencias de datos y textos con atribuciones obligatorias (`LICENSE-DATA.md`): `datos.js` bajo ODbL 1.0 y textos y figuras bajo CC BY 4.0.
- Metadatos de cita (`CITATION.cff`) y de Zenodo (`.zenodo.json`).
- Este registro de cambios.
- Carpetas `data/`, `docs/`, `tests/` y `paper/`.
- Versiones fijas de las dependencias (`requirements.txt`) y herramientas de desarrollo (`requirements-dev.txt`).
- `Dockerfile` para ejecutar el flujo y las pruebas.
- Registro de cada ejecución en `data/processed/manifest.json`.
- Quince pruebas con pytest: Huff, Gi*, reparto dasimétrico, Dijkstra, geometría y direcciones.
- Comprobaciones automáticas en GitHub Actions: ruff, pytest, CITATION.cff y Docker.
- `docs/SISTEMA_REFERENCIA.md` con el error de escala medido de las coordenadas locales.
- `docs/DATA.md`: diccionario de datos.
- `docs/HALLAZGOS.md`: hallazgos metodológicos de cada fase.
- `docs/METODOLOGIA.md`: fórmulas, supuestos, sensibilidad, incertidumbre, validación indirecta, limitaciones y referencias en APA 7; `paper/referencias.bib`.
- `analisis/`: análisis de sensibilidad (tornado en `docs/figuras/tornado.svg`), Monte Carlo y validación indirecta, ejecutando el mismo modelo que la web.
- Artículo en Quarto (`paper/geomarketing.qmd`) con salida HTML y PDF generada por GitHub Actions; estilo de citas APA 7.
- Mapa estático de resultados (`docs/figuras/ubicaciones.svg`) con norte, escala, leyenda, fuentes y sistema de referencia.
- Resumen ejecutivo al principio de las conclusiones y enlaces a la metodología técnica, los hallazgos y el artículo.
- Página «Sobre el autor» (`autor.html`).
- Estilos de impresión para la portada, las hojas y el visor.
- Accesibilidad: enlace para saltar al contenido, descripciones de página, mapa con nombre y contraste AA en los botones.
- `modelo.js` y `productos.js` aceptan supuestos alternativos (`window.SUPUESTOS`) solo para el análisis; la web no cambia.
- Nota de transparencia sobre el uso de herramientas de IA en el README.
- `.gitignore` para Python, macOS y editores.

### Corregido
- La portada calcula la cuota de mercado y las pérdidas de la competencia sobre facturación potencial, como el visor: la cuota de la ubicación 1 pasa del 1,1 % al 1,0 %.
- Los textos de la ficha de competencia y del mapa conceptual ya dicen que las distancias se miden por calles desde cada tesela.
- Al añadir la web a la pantalla de inicio del móvil sale el logotipo de Geomarketing en lugar del de la web personal.

### Cambiado
- Referencias comprobadas: DOI de Getis y Ord (1992), nota del INE del Atlas de Renta 2022 y tabla 25815 de la Encuesta de Turismo de Residentes.
- El flujo de datos se divide en el paquete `src/geomk`, con los parámetros en `config/parametros.yaml`; `pipeline.py` queda como lanzador. Los resultados no cambian.
- `marcas.csv` pasa a `data/manual/`.
- El flujo mensual guarda también `data/processed/manifest.json`.
- README reorganizado: resultado, enlaces y cómo citar al principio.
- La atribución del visor indica el sistema de referencia de los cálculos.
- La portada muestra un único aviso de datos: reales con su fecha o de demostración, nunca los dos.
- La portada explica que la unidad de análisis son teselas hexagonales de 450 m de lado, con la sección censal como origen de los datos.
- Las fuentes de la portada se separan en oficiales, colaborativa (OpenStreetMap) y comerciales.
- El visor de peluquería infantil pasa a `borradores/`, fuera del estudio.

### Eliminado
- Archivos compilados de Python (`__pycache__`).

## Historial anterior

### 2026-12-18
- La portada se centra solo en el estudio de agencias de viajes.

### 2026-12-11
- El autor enlaza con el portfolio.

### 2026-12-10
- Flujo mensual de datos reales con GitHub Actions (INE, Ayuntamiento de Zaragoza, Aragón Open Data, IGN CartoCiudad y OpenStreetMap), con reintentos y reutilización de los datos anteriores si una fuente falla.
- Cuatro mapas base (azul oscuro, callejero, IGN y satélite) y ortofoto en la conclusión.
- Oficinas físicas de las grandes cadenas como competencia (`marcas.csv`), geocodificadas y filtradas al término municipal.
- Productos turísticos con umbral de poder adquisitivo, afinidad por tesela, tiempo en transporte público y modelo de Huff por producto.
- «¿Dónde abrir?» elige por facturación potencial de todos los productos.

### 2026-12-09
- Primera versión: estudio de geomarketing con visor y memoria.

[Sin publicar]: https://github.com/jfolivarl/geomarketing/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/jfolivarl/geomarketing/releases/tag/v1.0.0
