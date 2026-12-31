# Registro previo · Banda de ruido adaptativa (31 dic 2026, 19:15) · NQ 2015–jul 2025, coste 1,8 pb, largos 2x y cortos 1x
V0 Banda del paper: media de |cierre del tramo / apertura − 1| a esa hora en 14 días.
V1 Ruido de hoy: banda × (camino recorrido hoy hasta ese tramo / su media de 14 días a esa hora), limitado a [0,5; 2].
V1b Igual con raíz cuadrada del ratio.
V2 Ruido esperado por opciones: banda × (VIX de ayer / su media de 20 días), limitado a [0,5; 2].
Comparación: Sharpe 2015–21 y 2022–25, y bootstrap de la diferencia con V0.
