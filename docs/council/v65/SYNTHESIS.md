# Junta v65 · síntesis (30 dic 2026)

Cinco miembros (organizador, diseño, UX, pensador e investigador de edge) revisaron la terminal v64 en vivo (54-63 rutas, Playwright, copia pública) fuera de Charts, el snapshot y el escáner. 0 errores de consola; el problema no es técnico, es lo que algunas pantallas **afirman**.

## Lo que encontró
- Today y NETWORK cuentan «2 divergencias activas» con reglas que la investigación rechazó (HB41, HB40; también H24 y HB34/43). La línea de Sahm «no ha fallado desde 1970» es falsa tras 2024.
- Sin `fchist`, `fcGrade` cae en silencio a la nota contra el naive: la copia pública enseña 5 «A» (core PCE, claims, retail…) que contra el consenso son C (v62).
- Calendar no tiene CPI, payrolls ni FOMC en los próximos 107 días (ForexFactory solo da la semana): las 9 tarjetas de TRIANGLE dicen «date not in this week's calendar».
- EDGE (`edge.json`, 25 dic) dice 46 hipótesis y 341 trials; hay ~110 y 686. HB13 pasó el gate y no se promovió; HB46 pasó por un artefacto.
- 22-27 rutas vacías en la copia pública, y `emptyState` nunca dice qué fuente falla (un 403 se ve como «Waiting for the engine…» para siempre).
- Today tarjeta 1: «132 new prints» y PIB nominal a +8,6σ (serie en nivel).
- Duplicados: recesión en 4 sitios, Taylor rule dos veces, 4 modelos de Macro repiten Bonds, Swing scanner en Monitor repite Markets 24/7.
- Diseño: 12 temas, 999 de 1.046 `!important` en los temas alternativos, 16 fuentes descargadas siempre, 394 de 534 textos < 11 px en Macro › Cycle, ámbar en 27-43 elementos por pantalla.

## Votación (5 votos × 15 = 75; línea ≥ 45, sin vetos)
| # | Propuesta | Puntos |
|---|-----------|--------|
| B3 | Divergencias con su evidencia; las rechazadas fuera de Today, Alerts, nota y SOKO; Sahm corregido | 74 |
| B2 | Ninguna nota sin su referencia (sin caída silenciosa al naive; Fed B vs 2y) | 72 |
| B6 | Today tarjeta 1 dice la verdad (solo lo publicado en la ventana; ~25 titulares) | 67 |
| B1 | Calendario oficial de publicaciones + FOMC 2027 en Calendar, Today y TRIANGLE | 63 |
| B5 | Salud de fuentes persistente; el estado vacío dice qué falla | 61 |
| B8 | Recesión: una sola casa | 58 |
| B12 | TRIANGLE: consenso primero donde el modelo es C (**necesita tu OK**) | 54 |
| B19 | Etiquetas de Today (los «→ Triangle» llevan a NETWORK) | 54 |
| B4 | EDGE con el estado real de la investigación | 53 |
| B16 | Ámbar = solo activo; rojo = baja/alerta | 53 |
| B9 · B18 · B21 | Quitar modelos duplicados de Macro · un formato de fecha · Polymarket cerrados al final | 50 |
| B7 · B10 · B14 · B20 | Rango esperado en Today (solo congelado y puntuado) · un panel de mercados en Monitor · mínimo 11 px · comandos de trader | 47 |
| B22 | SOKO avisa que necesita el motor | 45 |
Bajo la línea: B11 (Calendar absorbe Backtest, menú 5 grupos) 44, B17 40, B15 densidad 39, B13 tres temas 38, B23 38.

## Cómo subir el nivel de la app entera
Cuatro de cinco miembros llegaron por separado a la misma idea: **cada número lleva su recibo.** Un registro único (generado por el motor y la investigación) y un solo renderizador: valor, fuente, hora, estado de evidencia (probado / descriptivo / rechazado), referencia y nota. Sin recibo no se muestra; algo rechazado puede salir como dato pero nunca como «por qué»; un `check` en el build falla si no se cumple. Sustituye EVID a mano, las caídas de `fcGrade`, `edge.json` hecho a mano, los `emptyState` genéricos y los duplicados (cada lectura tiene una casa; fuera de ella, solo un enlace). Sin pantallas nuevas. Esfuerzo L en 3 fases: B2+B3 → B5+duplicados → congelar y puntuar (B7).
El quinto (diseño): **un sistema de diseño obligatorio** (tokens, 10 componentes, `qa_sweep` bloquea hex sueltos, < 11 px, contraste < 4.5, más de un acento), que deja 3 temas de 12 que eliges tú.

Not investment advice.
