# Geomarketing

Estudios de localización y mercado con datos abiertos y análisis espacial. Cada estudio es una ficha con su visor cartográfico, su memoria, su metodología y sus conclusiones.

**Web:** https://jfolivarl.github.io/geomarketing/

## Estudios

| Estudio | Estado | Pregunta que responde |
|---|---|---|
| Agencias de viajes en Zaragoza | Completo (datos de demostración) | Dónde abrir, dónde anunciarse y qué vender en cada barrio |
| Peluquería infantil | Ejemplo | Dónde abrir una peluquería para niños |
| Clínicas dentales | En preparación | Dónde hay población mayor con renta y pocas clínicas |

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

## Teselas hexagonales

Los datos se reúnen en una rejilla de hexágonos de 450 m de lado (unos 0,53 km²). Todas las teselas son iguales y comparables, y cada una tiene seis vecinas a la misma distancia, lo que da cálculos de vecindad y distancia más fiables que con secciones censales de tamaños muy distintos.

## Archivos

| Archivo | Qué es |
|---|---|
| `index.html` | Inicio con las fichas; memoria, metodología y conclusiones |
| `visor.html` | Visor del estudio de agencias de viajes |
| `visor-peluqueria.html` | Visor del ejemplo de peluquería infantil |
| `visor.js` · `visor.css` | Visor compartido por todos los sectores |
| `modelo.js` | Motor de cálculo y fichas de configuración de cada sector |
| `logo.png` | Logotipo |

Para añadir un sector nuevo basta con escribir su ficha en `modelo.js` (clientes, demanda, competencia, radio y productos) y copiar `visor-peluqueria.html` cambiando el nombre del sector.

## Fuentes de datos (versión con datos reales)

- INE: Atlas de Distribución de Renta de los Hogares, Encuesta de Turismo de Residentes y cartografía de secciones censales.
- Ayuntamiento de Zaragoza: indicadores sociodemográficos por sección censal.
- Gobierno de Aragón (Aragón Open Data): agencias de viaje registradas.
- Instituto Geográfico Nacional: CartoCiudad (direcciones y códigos postales).
- Dirección General del Catastro: viviendas por edificio.
- OpenStreetMap: negocios y red de calles.

## Estado

Esta versión funciona con **datos de demostración** (una rejilla sintética sobre Zaragoza). El siguiente paso es un flujo automático con GitHub Actions que descargue las fuentes oficiales cada mes, las reúna en las teselas y publique `datos/teselas.json` para el visor.

## Autor

Juan Felipe Olivar Londoño · Consultor territorial · [jfolivarl.github.io](https://jfolivarl.github.io)
