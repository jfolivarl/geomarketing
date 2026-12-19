# Metodología

Documento técnico del estudio de geomarketing para decidir dónde abrir una agencia de viajes en Zaragoza. Describe cada paso tal como está programado: el flujo de datos en `src/geomk` (Python) y el modelo en `modelo.js` y `productos.js` (JavaScript, el mismo código que ejecuta la web). Los datos se describen en [DATA.md](DATA.md) y las coordenadas en [SISTEMA_REFERENCIA.md](SISTEMA_REFERENCIA.md).

**Pregunta del estudio.** ¿En qué zona de Zaragoza tendría más facturación potencial una agencia de viajes física nueva, dada la competencia actual?

**Resumen del método.** La población del padrón se reparte en teselas hexagonales (1). En cada tesela se estima cuántos viajes de cada producto se compran (2–4) y cuánto facturan en agencia física (5). Se eligen las tres ubicaciones que cubren más facturación aún no atendida (6) y se estima la cuota de mercado de la primera (7). Gi* y k-means describen el territorio, pero no intervienen en la elección (8–9).

---

## 1. Teselas y reparto dasimétrico

La ciudad se cubre con hexágonos de lado $R = 450$ m (superficie $\tfrac{3\sqrt3}{2}R^2 \approx 0{,}53$ km²). Los hexágonos dan seis vecinos a la misma distancia y menos efecto de borde que una rejilla cuadrada (Birch et al., 2007).

Los datos del padrón llegan por sección censal. Para pasarlos a teselas se usa un reparto dasimétrico (Mennis, 2003) con la población de cada manzana como variable auxiliar. Cada sección $j$, con población $P_j$, se reparte entre sus puntos $k$ (centroides de manzana) en proporción a su peso $w_k$:

$$P_k = P_j \, \frac{w_k}{\sum_{k' \in j} w_{k'}}$$

Si una sección no tiene manzanas, sus puntos son una rejilla de 75 m dentro del polígono, todos con el mismo peso. La población de una tesela $c$ es la suma de los puntos que caen en ella:

$$P_c = \sum_{k \in c} P_k$$

Por construcción, cada sección conserva su población (comprobado en `tests/test_dasimetria.py`). Las demás variables del padrón (edades, hogares, población extranjera) se reparten con los mismos pesos. La renta por persona de la tesela es la media de la renta de sus secciones ponderada por población. Se descartan las teselas con menos de 20 habitantes.

## 2. Demanda de viajes por tesela

El número de viajeros de una tesela combina su estructura de edad con la probabilidad de viajar por edad y por ingresos del hogar:

$$V_c = P_c \cdot \underbrace{\left(0{,}788\,p_{1} + 0{,}729\,p_{2} + 0{,}533\,p_{65} + 0{,}729\,p_{0}\right)}_{\text{probabilidad de viajar por edad}} \cdot \underbrace{\frac{g\!\left(\tfrac{\text{renta}_c \cdot hh_c}{12}\right)}{0{,}707}}_{\text{corrección por ingresos}}$$

donde $p_0, p_1, p_2, p_{65}$ son las proporciones de menores de 16, de 16 a 34, de 35 a 64 y de 65 o más, y $g(\cdot)$ es la probabilidad de viajar según el ingreso mensual del hogar: 0,415 por debajo de 1.000 €; 0,568 hasta 1.500 €; 0,707 hasta 2.500 €; 0,836 hasta 3.500 €; y 0,88 por encima. Los coeficientes proceden de la Encuesta de Turismo de Residentes del INE (media nacional); el último tramo es un supuesto (ver tabla de supuestos).

## 3. Productos y poder adquisitivo

La demanda se divide en seis productos $i$: gran viaje, crucero, Disney y parques, viaje étnico, solo vuelo y billetes, y escapadas. Cada producto tiene un peso base $b_i$ y una afinidad con el perfil de la tesela.

**Poder adquisitivo.** Un producto caro no se compra un poco más con cada euro de renta: se puede pagar o no. Dentro de cada tesela se supone una renta log-normal con dispersión $\sigma = 0{,}55$ y media igual a la renta de la tesela. La parte de la población que supera el umbral $U_i$ del producto es:

$$\pi_i(c) = \Pr(Y > U_i) = \tfrac12\left[1 - \operatorname{erf}\!\left(\frac{\ln(U_i/m_c)}{\sigma\sqrt2}\right)\right], \qquad m_c = y_c \, e^{-\sigma^2/2}$$

con $y_c$ la renta por persona (gran viaje, crucero y escapada) o del hogar (Disney). Los productos sin umbral tienen $\pi_i = 1$.

**Afinidad.** Con las variables de la tesela estandarizadas y recortadas a ±2,5 ($z_v$, ponderadas por población), la puntuación del producto es:

$$s_i(c) = b_i \cdot \frac{\pi_i(c)}{\bar\pi_i} \cdot \exp\!\Big(a \sum_v w_{iv}\, z_v(c)\Big), \qquad a = 0{,}75$$

donde $\bar\pi_i$ es la media de la ciudad y $w_{iv}$ son los pesos de cada producto (tabla de supuestos). La mezcla de producto y los viajeros de cada producto son:

$$m_i(c) = \frac{s_i(c)}{\sum_{i'} s_{i'}(c)}, \qquad D_i(c) = m_i(c)\, V_c$$

## 4. Tiempo de viaje

El tiempo desde una tesela a un local, a distancia $d$, es el menor entre ir andando y en bus o tranvía:

$$t(c, d) = \min\!\left(\frac{1{,}3\,d}{80},\; \frac{d^{\text{parada}}_c}{80} + 6 + \frac{1{,}2\,d}{250} + \frac{d^{\text{parada}}_\text{local}}{80}\right) \quad \text{(minutos)}$$

con 80 m/min a pie, 250 m/min en transporte público, 6 min de espera y factores de rodeo 1,3 y 1,2. Este tiempo se usa en la captación por producto (Huff por producto, apartado 7), no en la elección de ubicaciones.

## 5. Facturación potencial en agencia física

Cada producto tiene un gasto medio por viajero $T_i$ y una parte $o_i$ que se compra por internet. La facturación potencial en agencia física de una tesela es:

$$F(c) = \sum_i D_i(c)\, T_i\, (1 - o_i)$$

Es el criterio de «¿Dónde abrir?»: abarca todo el espectro de viajes, desde billetes baratos y frecuentes hasta grandes viajes caros y poco frecuentes. En la última ejecución, la facturación potencial de la ciudad es de unos 275 M€ al año.

## 6. Elección de ubicaciones: máxima cobertura

Se usa el problema de máxima cobertura (MCLP; Church y ReVelle, 1974) resuelto con un algoritmo voraz:

1. Una tesela está **cubierta** si tiene una agencia a menos de $r = 800$ m por calles (unos 10 minutos a pie). Esa distancia la calcula el flujo de datos con el algoritmo de Dijkstra (1959) sobre la red de calles de OpenStreetMap, desde todas las agencias a la vez.
2. Para cada tesela candidata $j$, se suma la facturación de las teselas no cubiertas a menos de $r$ en línea recta: $G_j = \sum_{c\,\notin\,\text{cubiertas},\ d(j,c) \le r} F(c)$.
3. Se elige la candidata con mayor $G_j$, sus teselas pasan a cubiertas y se repite hasta tener $k = 3$ ubicaciones.

El voraz da una buena solución, pero no garantiza el óptimo conjunto de las tres.

## 7. Cuota de mercado: modelo de Huff

La probabilidad de que la demanda de la tesela $c$ vaya a la agencia $j$ sigue el modelo de Huff (1964):

$$P_{cj} = \frac{A_j\, d_{cj}^{-\beta}}{\sum_{k} A_k\, d_{ck}^{-\beta}}, \qquad \beta = 2,\quad d_{cj} \ge 150 \text{ m}$$

con atractivo $A_j = 1$ para todas las agencias y $d$ en kilómetros. La cuota de la ubicación 1 es la parte de la facturación de la ciudad que capta cuando se añade a las agencias existentes: $\sum_c P_{c,\text{nueva}} F(c) / \sum_c F(c)$. Las probabilidades de cada tesela suman 1 (`tests/test_huff.py`).

**Huff por producto.** Para el detalle de cada producto, la web usa una variante con el tiempo del apartado 4, un decaimiento exponencial con la «paciencia» $\tau_i$ de cada producto y una opción de no ir a ninguna agencia física:

$$P_{cj}^{(i)} = \frac{e^{-t_{cj}/\tau_i}}{\sum_k e^{-t_{ck}/\tau_i} + e^{-1{,}5}}$$

aplicada solo a la parte que no se compra por internet, $(1 - o_i)$.

## 8. Puntos calientes: Getis-Ord Gi*

Para describir dónde se agrupa la demanda se calcula $G_i^*$ (Getis y Ord, 1992; Ord y Getis, 1995) con pesos binarios: vecinas a menos de 1.000 m, incluida la propia tesela.

$$G_i^* = \frac{\sum_j w_{ij} x_j - \bar x \sum_j w_{ij}}{s\,\sqrt{\dfrac{n \sum_j w_{ij}^2 - \left(\sum_j w_{ij}\right)^2}{n-1}}}$$

Valores por encima de 1,65, 1,96 y 2,58 son puntos calientes al 90, 95 y 99 %. No se corrige por comparaciones múltiples.

## 9. Perfiles de barrio: k-means

Las teselas se agrupan en cinco perfiles con k-means sobre $p_0$, $p_1$, $p_{65}$, renta y personas por hogar, estandarizadas y ponderadas por población. Los centros iniciales se eligen como en k-means++ (Arthur y Vassilvitskii, 2007), empezando por la tesela más poblada y con semilla fija, y se hacen 60 iteraciones. El nombre de cada perfil sale de su rasgo más marcado.

---

## 10. Supuestos

Todo valor que no sale directamente de un dato publicado es un supuesto. Origen: **ETR** = Encuesta de Turismo de Residentes del INE; **autor** = supuesto razonado del autor, sin fuente publicada, pendiente de calibrar con ventas reales; **técnico** = decisión de método.

### Productos (`productos.js`)

| Producto | Gasto medio por viajero $T_i$ | Parte online $o_i$ | Peso base $b_i$ | Umbral de renta $U_i$ | Paciencia $\tau_i$ | Afinidad $w_{iv}$ | Origen |
|---|---|---|---|---|---|---|---|
| Gran viaje | 6.000 € | 0,20 | 0,03 | 25.000 €/persona | 10 min | 35–64: +0,15 · 65+: +0,10 · extranjeros: −0,10 | autor |
| Crucero | 2.500 € | 0,25 | 0,05 | 19.000 €/persona | 10 min | 65+: +0,55 · 35–64: +0,20 · 16–34: −0,35 | autor |
| Disney y parques | 1.200 € | 0,30 | 0,04 | 40.000 €/hogar | 8 min | niños 0–12: +0,85 · personas por hogar: +0,20 | autor |
| Viaje étnico | 900 € | 0,35 | 0,10 | — | 8 min | extranjeros: +1,10 · renta: −0,20 | autor |
| Solo vuelo y billetes | 200 € | 0,55 | 0,43 | — | 4 min | 16–34: +0,50 · extranjeros: +0,40 · renta: +0,10 | autor |
| Escapadas y alojamiento | 300 € | 0,45 | 0,35 | 13.000 €/persona | 5 min | 35–64: +0,30 · 16–34: +0,20 · niños 0–12: +0,10 | autor |

### Resto del modelo

| Supuesto | Valor | Dónde | Origen |
|---|---|---|---|
| Probabilidad de viajar por edad (16–34, 35–64, 65+, <16) | 0,788 · 0,729 · 0,533 · 0,729 | `modelo.js`, `segs.todos` | ETR, media nacional [VERIFICAR tabla y año de la ETR de origen] |
| Probabilidad de viajar por ingreso mensual del hogar | 0,415 · 0,568 · 0,707 · 0,836 · 0,88 | `modelo.js`, `pInc` | ETR, tabla 25815 (personas viajeras por ingresos del hogar), con los mismos tramos de ingresos [VERIFICAR año y valores]; el tramo de 3.500 € o más es un supuesto del autor |
| Dispersión de la renta dentro de la tesela $\sigma$ | 0,55 | `productos.js` | autor |
| Intensidad de la afinidad $a$ | 0,75 | `productos.js` | autor |
| Opción de no ir a ninguna agencia | $e^{-1{,}5}$ | `productos.js` | autor |
| Velocidad a pie y rodeo | 80 m/min · 1,3 | `productos.js` | autor |
| Transporte público: velocidad, espera y rodeo | 250 m/min · 6 min · 1,2 | `productos.js` | autor |
| Distancia a parada si no hay dato | 350 m (tesela) · 250 m (agencia) | `productos.js` | autor |
| Radio de cobertura $r$ | 800 m (≈ 10 min a pie) | `modelo.js`, `radio` | técnico |
| Número de ubicaciones $k$ | 3 | `modelo.js` | técnico |
| Exponente de Huff $\beta$ · distancia mínima | 2 · 150 m | `modelo.js` | técnico (valor habitual en la literatura, sin calibrar) |
| Atractivo de las agencias $A_j$ | 1 (todas iguales) | `modelo.js` | autor |
| Vecindad de Gi* | 1.000 m, pesos binarios | `modelo.js` | técnico |
| Perfiles de k-means | 5 · 60 iteraciones · semilla 7 | `modelo.js` | técnico |
| Lado de la tesela | 450 m | `config/parametros.yaml` | técnico |
| Población mínima por tesela | 20 habitantes | `config/parametros.yaml` | técnico |
| Rejilla en secciones sin manzanas | 75 m | `config/parametros.yaml` | técnico |
| 16–34 años a partir de 15–39 | × 19/25 | `src/geomk/construir.py` | técnico (reparto uniforme por edad) |
| Renta si una sección no la tiene | mediana de la ciudad (13.500 € si no hay ninguna) | `config/parametros.yaml` | técnico |
| Fusión de agencias duplicadas | 60 m · 250 m si es la misma cadena | `config/parametros.yaml` | técnico |

---

## 11. Análisis de sensibilidad

**Cómo se hace.** `analisis/sensibilidad.py` ejecuta el mismo `modelo.js` y `productos.js` que la web, con Node.js y los datos reales. Mueve cada supuesto un 20 % hacia abajo y hacia arriba, uno cada vez (análisis local; Saltelli et al., 2008), y mide dos cosas: la facturación que cubre la ubicación 1 y si cambian las tres ubicaciones. Se analizan 26 supuestos: el radio de cobertura, β, σ, la intensidad de la afinidad y, para cada producto, el gasto medio, la parte online, el peso base y el umbral de renta. La paciencia $\tau_i$, la opción de no ir y el tiempo de viaje no entran, porque no intervienen en la elección de ubicaciones (apartado 6).

**Situación de partida.** Ubicación 1 en Oliver - Valdefierro (tesela 67), con 9,83 M€/año de facturación potencial cubierta; después Actur - Rey Fernando y Miralbueno.

![Tornado: variación de la facturación cubierta por la ubicación 1](figuras/tornado.svg)

**Resultados.**

- **El radio de cobertura domina.** Con 640 m (−20 %) la facturación cubierta cae un 44 % y la ubicación 1 pasa a Actur - Rey Fernando; con 960 m (+20 %) cae un 22 % y pasa a El Rabal. El radio decide dos cosas a la vez: qué teselas cuentan como ya atendidas por la competencia y qué área cubre el local nuevo.
- **Ningún supuesto de demanda cambia la ubicación 1.** Los que más mueven la facturación cubierta son el gasto del gran viaje (±7,3 %), su peso base (±6,2 %), el peso base de las escapadas (+5,8 / −5,0 %) y el gasto del crucero (±5,6 %). Ninguno pasa del ±8 %.
- **El orden de las ubicaciones 2 y 3 sí es sensible.** Cambia con la intensidad de la afinidad, σ, los umbrales de renta de escapada y gran viaje, y el gasto del viaje étnico.
- **β no afecta a la elección.** Solo cambia la cuota de mercado estimada (apartado 7).

## 12. Incertidumbre

`analisis/sensibilidad.py` hace dos simulaciones de Monte Carlo de 1.000 combinaciones cada una (semilla 2026). En cada combinación, cada supuesto se multiplica por un valor al azar entre 0,8 y 1,2, de forma independiente.

| | Radio fijo en 800 m | Radio también variable (640–960 m) |
|---|---|---|
| Ubicación 1 en Oliver - Valdefierro | **100 %** de las combinaciones (siempre la tesela 67) | 22 % (tesela 67: 7 %) |
| Otras ubicaciones 1 | — | Actur - Rey Fernando 37 % · Torrero - la Paz 28 % · El Rabal 13 % |
| Facturación cubierta por la ubicación 1 (P5 – P50 – P95) | 8,48 – 9,86 – 11,39 M€/año | 4,51 – 6,89 – 9,53 M€/año |
| Cuota de mercado de la ubicación 1 (P5 – P50 – P95) | 0,93 – 1,01 – 1,09 % | 1,02 – 1,49 – 1,92 % |
| Entre las tres primeras, con radio fijo | Oliver - Valdefierro 100 % · Actur - Rey Fernando 73 % · Miralbueno 67 % · Sur 33 % · El Rabal 19 % | |

**Lectura.** Con la definición de cobertura fijada (10 minutos a pie), la recomendación es robusta frente a la incertidumbre de todos los supuestos de demanda: Oliver - Valdefierro sale primera en las 1.000 combinaciones, con una facturación cubierta de entre 8,5 y 11,4 M€/año en el 90 % de ellas. La recomendación **depende de cómo se defina el área de influencia** del local: si se acepta otra distancia, la ubicación cambia. Esa distancia debería fijarse con datos reales de procedencia de los clientes (por ejemplo, códigos postales de las ventas) antes de tomar una decisión de inversión.

Los rangos de ±20 % son una convención para comparar supuestos entre sí; no son intervalos de confianza estimados a partir de datos.

## 13. Validación indirecta

No hay datos de ventas de agencias por local, así que el modelo no se puede validar contra la facturación real. Se hacen dos comprobaciones indirectas.

**Población.** La suma de las teselas es de 728.956 habitantes. Es la población del padrón municipal por sección que publica el Ayuntamiento, y el reparto la conserva por construcción (apartado 1). Es del mismo orden que los 727.475 empadronados que el Ayuntamiento comunicó en octubre de 2025. La cifra oficial del INE es más baja (el Ayuntamiento cita 686.986 habitantes en 2024), porque el INE depura empadronamientos duplicados; el estudio usa el padrón municipal, que es el que se publica por sección.

**Ubicación de las agencias existentes.** Si el modelo describe bien la demanda, las agencias que ya existen deberían estar donde el modelo ve más facturación, porque el mercado ya ha elegido esas ubicaciones. De las 198 teselas, 44 tienen al menos una de las 107 agencias a menos de 450 m de su centro.

| Comparación | Teselas con agencia | Referencia | p (10.000 permutaciones) |
|---|---|---|---|
| Facturación potencial media | 4,20 M€ | 1,39 M€ (todas las teselas) | < 0,001 |
| Facturación potencial por habitante | 423 € | 387 € (teselas al azar elegidas en proporción a su población) | 0,018 |

Las agencias están en teselas con tres veces más facturación potencial que la media. La primera comparación está muy influida por la población: las agencias están donde vive más gente. La segunda controla ese efecto y la diferencia sigue siendo significativa, aunque menor (+9 %): las agencias están, además, en barrios con más gasto por habitante según el modelo. Es coherente con el modelo, pero no lo valida: las agencias también se concentran en el centro por el paso de gente y el comercio, que el modelo no tiene en cuenta.

---

## 14. Limitaciones

1. **Sin datos de ventas.** Gastos medios, partes online, pesos base y afinidades son supuestos del autor sin calibrar. El modelo ordena zonas por potencial; las cifras en euros son orientativas, no una previsión de ventas.
2. **El área de influencia decide el resultado.** La ubicación recomendada depende del radio de cobertura (apartado 12), que no se ha estimado con datos de clientes.
3. **Fechas distintas.** El padrón es de 2025, la renta de 2022 (última del Atlas de Distribución de Renta por sección) y las manzanas y juntas de 2024. Los barrios que han cambiado mucho desde 2022 pueden tener la renta desfasada.
4. **Probabilidad de viajar con media nacional.** Los coeficientes de la ETR son de toda España, no de Zaragoza.
5. **Competencia incompleta y sin tamaño.** OpenStreetMap no recoge todas las agencias; el registro autonómico no distingue oficinas abiertas al público de sedes sin atención presencial, y algunas direcciones no se pudieron geocodificar (6 de 77). Todas las agencias tienen el mismo atractivo, sea una gran cadena o un local pequeño. La venta online solo entra como una parte fija por producto.
6. **Algoritmo voraz.** La máxima cobertura se resuelve paso a paso; no se garantiza el mejor trío posible.
7. **Distancias mezcladas.** La cobertura de la competencia usa distancia por calles, pero el área del local nuevo y Huff usan línea recta entre centros de tesela.
8. **Escala de análisis (MAUP).** Los resultados dependen del tamaño y de la posición de la rejilla (450 m); otra rejilla podría mover la ubicación una tesela.
9. **Población residente, no flotante.** No se tiene en cuenta dónde trabaja o compra la gente, ni el paso de peatones por la calle comercial, que en una agencia física pesa mucho.
10. **Gi* sin corrección por comparaciones múltiples.** Con 198 teselas, algunos puntos calientes al 90 % pueden ser casuales.

## Referencias

Arthur, D., y Vassilvitskii, S. (2007). k-means++: The advantages of careful seeding. En *Proceedings of the Eighteenth Annual ACM-SIAM Symposium on Discrete Algorithms* (pp. 1027–1035). Society for Industrial and Applied Mathematics.

Birch, C. P. D., Oom, S. P., y Beecham, J. A. (2007). Rectangular and hexagonal grids used for observation, experiment and simulation in ecology. *Ecological Modelling, 206*(3), 347–359. https://doi.org/10.1016/j.ecolmodel.2007.03.041

Church, R., y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association, 32*(1), 101–118. https://doi.org/10.1007/BF01942293

Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik, 1*, 269–271. https://doi.org/10.1007/BF01386390

Getis, A., y Ord, J. K. (1992). The analysis of spatial association by use of distance statistics. *Geographical Analysis, 24*(3), 189–206. https://doi.org/10.1111/j.1538-4632.1992.tb00261.x

Huff, D. L. (1964). Defining and estimating a trading area. *Journal of Marketing, 28*(3), 34–38. https://doi.org/10.2307/1249154

Instituto Nacional de Estadística. (2024, 29 de octubre). *Atlas de Distribución de Renta de los Hogares. Año 2022* [Nota de prensa]. https://www.ine.es/dyngs/Prensa/es/ADRH2022.htm

Instituto Nacional de Estadística. (s. f.). *Personas viajeras por ingresos del hogar, según destino y duración del viaje* (Tabla 25815) [Conjunto de datos]. Encuesta de Turismo de Residentes. https://www.ine.es/jaxiT3/Tabla.htm?t=25815 [VERIFICAR año y valores; falta la tabla por edad]

Mennis, J. (2003). Generating surface models of population using dasymetric mapping. *The Professional Geographer, 55*(1), 31–42. https://doi.org/10.1111/0033-0124.10042 [VERIFICAR volumen y páginas]

Ord, J. K., y Getis, A. (1995). Local spatial autocorrelation statistics: Distributional issues and an application. *Geographical Analysis, 27*, 286–306. https://doi.org/10.1111/j.1538-4632.1995.tb00912.x

Saltelli, A., Ratto, M., Andres, T., Campolongo, F., Cariboni, J., Gatelli, D., Saisana, M., y Tarantola, S. (2008). *Global sensitivity analysis: The primer*. John Wiley & Sons.

Snyder, J. P. (1987). *Map projections: A working manual* (U.S. Geological Survey Professional Paper 1395). U.S. Government Printing Office. https://doi.org/10.3133/pp1395

La versión BibTeX está en [`paper/referencias.bib`](../paper/referencias.bib).
