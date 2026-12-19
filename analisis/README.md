# Análisis

Comprobaciones del modelo que no forman parte de la web. Ejecutan el **mismo** `modelo.js` y `productos.js` que la web, con Node.js, sobre `datos.js`.

| Archivo | Qué hace |
|---|---|
| `ejecutar_modelo.js` | Ejecuta el modelo con una lista de escenarios de supuestos (`window.SUPUESTOS`) |
| `figuras.py` | Mapa estático de resultados con norte, escala, leyenda, fuentes y sistema de referencia (`docs/figuras/ubicaciones.svg`) |
| `sensibilidad.py` | Sensibilidad (±20 %, un supuesto cada vez), Monte Carlo (1.000 combinaciones, con el radio fijo y variable) y validación indirecta |
| `resultados.json` | Resultados de la última ejecución |

Uso: `python analisis/sensibilidad.py` (necesita Node.js y numpy; tarda unos dos minutos). La figura sale en `docs/figuras/tornado.svg`. La interpretación está en [docs/METODOLOGIA.md](../docs/METODOLOGIA.md).
