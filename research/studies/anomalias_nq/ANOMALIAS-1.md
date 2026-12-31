# Búsqueda de anomalías 1 · NQ 24 h (2015–jul 2025) · 31 dic 2026
Registro previo: PREREG.md. Diseño 2015–2021, validación 2022–jul 2025, coste 1,8 pb (Hyperliquid). Ventanas de roll excluidas.

## Qué hace el paper de Zarattini et al. que yo no hacía
1. **Mecanismo antes que datos.** Parte de un desequilibrio de oferta y demanda, con la cobertura de gamma de los dealers como motor, y construye la señal para medirlo. Mis H1–H9 de v50 eran mayoritariamente "¿predice X el retorno a N días?".
2. **Normalizar por la hora del día.** La banda compara el movimiento de hoy con el de la misma hora en los 14 días previos. Una ruptura a las 10:00 no vale lo mismo que a las 15:00.
3. **La salida pesa más que la entrada.** Con stop en la banda contraria: Sharpe 0,61. Con trailing stop en el VWAP: 1,24. Yo medía retornos a horizonte fijo, sin gestión de la operación.
4. **Tamaño por volatilidad con tope de apalancamiento** (objetivo 2 %, σ 14 días, tope 4x): convierte 9,7 % en 19,6 % anual con un Sharpe parecido.
5. **Diagnosticar casos de fallo** (20 ene 2022) y añadir una pieza cada vez, mostrando qué aporta.
6. **Cuidado con los subconjuntos:** el propio paper avisa de que los patrones (NR4, día de la semana) son minería de datos.

## Resultados (Sharpe neto 2015–21 / 2022–25)
| | Hipótesis | 15–21 | 22–25 | Veredicto |
|---|---|---|---|---|
| H1 | Última media hora con momentum (Gao et al.) | −0,42 | −1,25 | Rechazada. Bruto +0,33 pb/día: momentum en años volátiles (2018, 2020, 2022), reversión en 2023–25 |
| H2 | Deriva nocturna 16:00→9:30 | 0,79 | −0,10 | Rechazada. Bruto 1,14 → 0,20: se ha apagado |
| H3 | Zona de ruido en la sesión europea 3:00–9:30 | −1,91 | −1,19 | Rechazada: movimientos demasiado pequeños para el coste |
| H4 | Corregir gaps > 1σ (9:31–10:00) | 0,38 | −0,65 | Rechazada |
| H5 | Proxy de gamma del paper (RSI5 > 70 → medio tamaño) | +0,12 | −0,16 | Rechazada en NQ (ΔSR) |
| H6 | Tamaño del paper (2 % / σ14, tope 4x) | −0,06 | +0,03 | Indiferente en Sharpe; sube el rendimiento y el riesgo |
| H7 | Cambio de mes | 0,48 | −0,01 | Rechazada |
| H8 | Rebalanceo de fin de mes (contrario 15:00–16:00) | −7,0 pb | −5,7 pb | Rechazada. El signo contrario (momentum) es pista a posteriori, t 1,6 |
| H9 | Vencimiento mensual: la Zona de ruido rinde menos | 3,0 vs 8,9 pb | 10,1 vs 9,1 pb | Rechazada |
Afirmaciones del paper comprobadas en NQ: NR4 mejora solo en 2022–25 (7,5 frente a 4,1 pb); el día de la semana no es estable (lunes +6,1 → −3,4 pb); k = 1,5 empeora (0,83 en 22–25, frente a 1,23 con k = 1).

## Conclusión
Ninguna de las 9 sobrevive. Lo que se repite: los efectos intradía de momentum aparecen cuando la volatilidad es alta y desaparecen o se invierten cuando es baja (H1, la Zona de ruido y el VIX en el paper). La próxima ronda debería partir de flujos con calendario conocido (CPI y empleo a las 8:30, FOMC, rebalanceo de ETF apalancados con su tamaño estimado, vencimientos 0DTE) y diseñar la salida, no solo la entrada.
Not investment advice.
