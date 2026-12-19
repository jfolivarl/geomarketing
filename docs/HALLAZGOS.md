# Hallazgos metodológicos

Conclusiones sobre el propio método que han salido al revisar el estudio, fase a fase. Cada una enlaza a la comprobación que la respalda. Forman parte de la metodología: dicen hasta dónde se puede fiar uno de los resultados y qué decide la recomendación.

## Resultado y robustez

1. **La recomendación es sólida en los supuestos de demanda, pero depende de cómo se defina el área de influencia.** Con un área de 10 minutos a pie (800 m), Oliver - Valdefierro es la mejor ubicación en las 1.000 combinaciones simuladas de supuestos de demanda. Si el radio se mueve entre 640 y 960 m, solo lo es en el 22 %. → [Metodología §11–12](METODOLOGIA.md#11-análisis-de-sensibilidad)
2. **El radio de cobertura decide dos cosas a la vez**: qué barrios cuentan como ya atendidos por la competencia y qué área cubre el local nuevo. Por eso pesa más que cualquier otro supuesto. → [Metodología §11](METODOLOGIA.md#11-análisis-de-sensibilidad)
3. **El área de influencia debería fijarse con datos reales de clientes** (por ejemplo, los códigos postales de las ventas) antes de una decisión de inversión. → [Metodología §12](METODOLOGIA.md#12-incertidumbre)
4. **Ningún supuesto de demanda cambia la primera ubicación por sí solo.** Los que más mueven la facturación cubierta (gasto y peso del gran viaje, peso de las escapadas, gasto del crucero) no pasan del ±8 %. → [Metodología §11](METODOLOGIA.md#11-análisis-de-sensibilidad)
5. **La primera ubicación es firme; el orden de la segunda y la tercera, no.** Cambia con la intensidad de la afinidad, la dispersión de la renta y algunos umbrales de renta. → [Metodología §11](METODOLOGIA.md#11-análisis-de-sensibilidad)
6. **β de Huff no interviene en la elección**, solo en la cuota de mercado estimada. → [Metodología §11](METODOLOGIA.md#11-análisis-de-sensibilidad)
7. **Los rangos de ±20 % sirven para comparar supuestos entre sí; no son intervalos de confianza** estimados con datos. → [Metodología §12](METODOLOGIA.md#12-incertidumbre)
8. **Las cifras en euros son orientativas.** El modelo ordena zonas por potencial; sin datos de ventas, no es una previsión de facturación. → [Metodología §14](METODOLOGIA.md#14-limitaciones)

## Validación

9. **Las agencias que ya existen están donde el modelo ve más demanda**: en teselas con el triple de facturación potencial que la media y, descontado el efecto de la población, un 9 % por encima del azar (p = 0,018). Es coherente con el modelo, pero no lo valida, porque las agencias también buscan el paso de gente y el comercio. → [Metodología §13](METODOLOGIA.md#13-validación-indirecta)
10. **La población del estudio es la del padrón municipal**, que cuadra con la que publica el Ayuntamiento; la cifra oficial del INE es más baja porque depura empadronamientos duplicados. → [Metodología §13](METODOLOGIA.md#13-validación-indirecta)
11. **Gi* y los perfiles de k-means describen el territorio, pero no deciden la ubicación.** → [Metodología §8–9](METODOLOGIA.md#8-puntos-calientes-getis-ord-gi)

17. **Una ubicación propuesta puede estar en una tesela ya atendida.** La máxima cobertura elige la tesela por la facturación sin agencia que cubre a su alrededor, no por la suya propia; Miralbueno (ubicación 3) está en una tesela que ya tiene agencia cerca. → [figura de ubicaciones](figuras/ubicaciones.svg)
18. **La robustez se midió con los datos de diciembre de 2026.** La web se recalcula cada mes; el análisis de sensibilidad hay que repetirlo cuando cambien los datos (`python analisis/sensibilidad.py`). → [analisis/](../analisis)
19. **La cuota de mercado se mide sobre la misma base que elige la ubicación: la facturación potencial.** La portada la calculaba sobre viajeros (1,1 %) y el visor sobre facturación (1,0 %); desde diciembre de 2026 las dos usan facturación. → `index.html`, `visor.js`

## Datos y coordenadas

12. **El error de escala de las coordenadas locales es despreciable**: como máximo un 0,08 %, unos 3 m en 4 km y menos de medio metro en el lado de una tesela, muy por debajo de la precisión de la geocodificación. No se corrige para no cambiar los resultados. → [Sistema de referencia](SISTEMA_REFERENCIA.md#error-de-escala-medido)
13. **El reparto dasimétrico conserva la población de cada sección** por construcción, con o sin manzanas. → [`tests/test_dasimetria.py`](../tests/test_dasimetria.py)
14. **La base de datos que lee la web (`datos.js`) tiene que publicarse bajo ODbL**, porque incluye datos derivados de OpenStreetMap; textos y figuras pueden ir bajo CC BY 4.0. → [LICENSE-DATA.md](../LICENSE-DATA.md)

## Código y reproducibilidad

15. **Reorganizar el código no cambió ningún resultado**: con las mismas respuestas de todas las fuentes, el `datos.js` anterior y el nuevo salen idénticos byte a byte, también con OpenStreetMap caído. → [CHANGELOG](../CHANGELOG.md)
16. **Las pruebas ejecutan el mismo `modelo.js` que la web**, no una copia, y fallan si se altera Huff, Gi* o el reparto. → [`tests/`](../tests)
