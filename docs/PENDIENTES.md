# Pendientes

Lo que queda por hacer después de la versión 1.0.0, ordenado por importancia. Cada punto dice quién lo hace y qué cambia al hacerlo.

## Para el autor

| # | Pendiente | Qué hay que hacer | Qué cambia |
|---|---|---|---|
| 1 | **DOI en Zenodo** | Crear cuenta en zenodo.org entrando con GitHub; menú del perfil → GitHub → *Sync now* → activar `jfolivarl/geomarketing`. Después, publicar una versión nueva (1.0.1). | El estudio tiene un identificador permanente para citarlo. `.zenodo.json` ya está preparado. |
| 2 | **ORCID** | Darse de alta en orcid.org y pasar el número (0000-0000-0000-0000). | Se añade a `CITATION.cff`, `.zenodo.json` y la página del autor. Conviene hacerlo antes del punto 1. |
| 3 | **Ramas antiguas** | En GitHub, pestaña *Branches*, borrar las ramas ya fusionadas (agencias-marcas, ajustes-datos, conclusion-limpia, datos-reales, mapas-base, mapas-base-4, poder-adquisitivo, productos y las de cada fase). | Repositorio más limpio. No afecta a la web. |

## Para mejorar el estudio

| # | Pendiente | Por qué | Dónde |
|---|---|---|---|
| 4 | **Fijar el área de influencia con datos de clientes** | Es lo que más pesa en la recomendación: con 800 m la ubicación 1 es firme; con otra distancia, cambia. | [Hallazgos 1–3](HALLAZGOS.md) · [Metodología §12](METODOLOGIA.md#12-incertidumbre) |
| 5 | **Calibrar los supuestos de producto** | Gastos medios, partes online, pesos y afinidades son supuestos del autor; las cifras en euros son orientativas. | [Metodología §10](METODOLOGIA.md#10-supuestos) |
| 6 | **Repetir el análisis de sensibilidad con cada cambio importante de datos** | La robustez se midió con los datos de diciembre de 2026. | `python analisis/sensibilidad.py` y `python analisis/figuras.py` |
| 7 | **Verificar las referencias marcadas [VERIFICAR]** | Año y valores de la tabla 25815 de la Encuesta de Turismo de Residentes (probabilidad de viajar por ingresos) y la tabla por edad; volumen y páginas de Mennis (2003); licencia concreta de los conjuntos de IDEZar. Ya comprobados: DOI de Getis y Ord (1992) y nota del INE del Atlas de Renta 2022. | [Metodología](METODOLOGIA.md) · [referencias.bib](../paper/referencias.bib) · [LICENSE-DATA.md](../LICENSE-DATA.md) |
| 8 | **Atractivo distinto por agencia** | Todas las agencias pesan igual en Huff; una gran cadena atrae más que un local pequeño. | [Metodología §14](METODOLOGIA.md#14-limitaciones) |
| 9 | **Isócronas por calles y transporte público** | El área del local nuevo y Huff usan línea recta; la competencia ya usa calles. | [Metodología §14](METODOLOGIA.md#14-limitaciones) |
| 10 | **Renta de 2024** | El INE publicó en octubre de 2026 el Atlas de Distribución de Renta con datos de 2024; el estudio usa los de 2022 que publica el Ayuntamiento. Actualizarla cambia los resultados: hay que enseñar el antes y el después. | [DATA.md](DATA.md) · `src/geomk/fuentes.py` |
