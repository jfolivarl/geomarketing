# Artículo

`geomarketing.qmd` es la versión académica del estudio, escrita en [Quarto](https://quarto.org/). GitHub la convierte en HTML y PDF con el flujo `.github/workflows/articulo.yml` y guarda el resultado en `salida/`:

- HTML: <https://jfolivarl.github.io/geomarketing/paper/salida/geomarketing.html>
- PDF: <https://jfolivarl.github.io/geomarketing/paper/salida/geomarketing.pdf>

Para generarlo en local: `quarto render paper/geomarketing.qmd`. Las figuras salen de `docs/figuras/` (scripts en `analisis/`).

| Archivo | Contenido |
|---|---|
| `geomarketing.qmd` | Texto del artículo |
| `referencias.bib` | Referencias en BibTeX |
| `apa.csl` | Estilo de citas APA 7.ª edición, del proyecto Citation Style Language (licencia CC BY-SA 3.0) |
| `salida/` | HTML y PDF generados (no se editan a mano) |
