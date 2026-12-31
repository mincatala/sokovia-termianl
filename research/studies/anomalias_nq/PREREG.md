# Hipótesis registradas antes de mirar resultados (31 dic 2026, 18:45 Madrid)
Datos: NQ continuo 1 min (24 h, 2015–jul 2025), hora de Nueva York. Se excluyen ventanas de roll (8 días antes hasta el vencimiento trimestral).
Diseño 2015–2021 · validación 2022–jul 2025. Coste 1,8 pb por operación completa (Hyperliquid XYZ100). Sin optimizar parámetros: se fijan aquí.
Criterio de supervivencia: Sharpe neto > 0 en ambos periodos, t Newey-West de la validación > 0 y p de la muestra completa significativo tras Holm (familia de 7).

H1 Última media hora (Gao, Han, Li y Zhou 2018; cobertura de ETF apalancados y gamma): posición = signo(cierre ayer → 15:30), de 15:30 a 15:59.
H2 Deriva nocturna (Lou, Polk y Skouras 2019): largo de 16:00 a 9:30 cada día.
H3 Zona de ruido en la sesión europea: mismo motor (14 sesiones, k = 1, VWAP, revisiones cada 30 min) con apertura 3:00 y cierre 9:29.
H4 Gap excesivo se corrige: si |gap 16:00→9:30| > 1 σ (60 días), posición contra el gap de 9:31 a 10:00.
H5 Proxy de gamma del paper (RSI 5 días): la Zona de ruido rinde menos tras RSI alto. Regla: medio tamaño si RSI5 > 70.
H6 Tamaño del paper: objetivo 2 % / σ 14 días con tope 4x frente a min(1, 1 % / σ 20) con tope 1x.
H7 Cambio de mes (Ogden 1990; flujos de nóminas y pensiones): largo de cierre a cierre el último día y los 3 primeros de cada mes.

## Añadidas a las 19:00 (antes de mirarlas)
H8 Rebalanceo de fin de mes (fondos de pensiones): el último día del mes, posición contraria al rendimiento del NQ en el mes, de 15:00 a 15:59.
H9 Vencimientos mensuales (tercer viernes, dealers largos en gamma): la Zona de ruido rinde menos ese día que el resto.
