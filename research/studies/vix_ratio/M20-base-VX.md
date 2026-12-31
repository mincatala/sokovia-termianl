# Volatility Research Lab · datos disponibles y M20 VIX Futures Basis · 31 dic 2026
Script `m20.py` (+ `m20b.py`). Not investment advice.

## Datos gratuitos comprobados
| Línea | Datos | Desde |
|---|---|---|
| M20 | Futuros VX, liquidación diaria por contrato (Cboe CFE: archivo 2004-2013 y ficheros por vencimiento 2013+) | 2006 (2004-05 incompleto) |
| M21 | VIX9D (2011), VIX (1990), VIX3M (2007), VIX6M (2008), VIX1Y (2007), VIX1D (may-2022), VVIX (2006) | según índice |
| M22 | COR1M y COR3M (correlación implícita Cboe, 2006), DSPX (dispersión, jun-2014) | 2006 / 2014 |
| M23 | MOVE (Yahoo), VXN, RVX, OVX, GVZ, EVZ (FRED), VXTLT (Cboe, 2004). VSTOXX no es gratuito | 2004-2011 |
| M24 | todo lo anterior + BAA10Y, SKEW | 2006-2011 |

## M20 · resultados
Panel 2006-01 → 2026-12 (5.281 días): front con ≥1 día hábil a vencimiento, segundo contrato, constante a 30 días. Precios anteriores al 26-mar-2007 divididos por 10 (cambio de escala del contrato). Liquidación final = SOQ del contrato.

### A · ¿La base predice el futuro o el VIX? (de hoy al vencimiento, ≥5 días hábiles, NW 22)
Si el futuro fuera la expectativa insesgada del VIX: β(ΔFuturo) = 0 y β(ΔVIX) = 1.
| Muestra | N | β ΔFuturo | t | β ΔVIX | Prima media F − SOQ |
|---|---|---|---|---|---|
| 2006-2011 (periodo del paper) | 1.223 | −0,86 | −2,19 | 0,14 | 0,48 pts |
| 2012-2026 (después del paper) | 3.041 | −0,21 | −0,53 | 0,79 | 0,90 pts |
| 2006-2026 | 4.264 | −0,53 | −1,74 | 0,47 | 0,78 pts |
Replica Simon-Campasano en su periodo; **después de 2012 la base predice sobre todo el VIX**, no el retorno del futuro.

### B · Prima estimada = F − E[VIX_T] (AR(1) expansivo sobre log VIX por horizonte)
MAE frente a la SOQ: modelo 2,95 · futuro 3,11 · VIX actual 3,07 pts.
ΔFuturo ~ prima estimada: 2006-2011 β −1,36 (t −2,5) · 2012-2026 β −0,78 (t −1,5). Se debilita igual que la base.

### C · Estrategias sobre el front (1× nocional, exceso sobre el colateral, medio tick por lado)
| | Sharpe | 06-11 | 12-26 | MaxDD 1× | Peor día | Al 10 % del nocional: CAGR / DD |
|---|---|---|---|---|---|---|
| Corto VX siempre (VRP pura) | 0,49 | 0,33 | 0,55 | −99,7 % | −113 % | 4,0 % / −18,6 % |
| Simon-Campasano (roll ±0,10/día) | 0,21 | 0,89 | −0,03 | −99,2 % | −31 % | 1,1 % / −30,0 % |
| Corto solo en contango | 0,58 | 0,72 | 0,54 | −83 % | −48 % | 3,5 % / −13,9 % |
| Corto si prima estimada > mediana | 0,42 | 0,47 | 0,39 | −70 % | −31 % | 2,1 % / −9,4 % |
Corto siempre en las colas: oct-2008 −80 %, ago-2011 −61 %, feb-2018 −112 %, mar-2020 −82 %, ago-2024 −44 %, abr-2025 −54 %.
2012-2026, bootstrap por bloques: P(Sharpe SC ≤ corto siempre) 0,96; P(contango ≤ siempre) 0,55.

## Lectura
- La prima de los futuros VX existe (≈0,8 pts sobre la liquidación) y venderla tiene Sharpe ≈0,5, pero es una **prima por asumir colas**: a 1× se pierde todo al menos una vez (feb-2018). Es justo el riesgo que temías: no es una ineficiencia.
- La regla del paper funciona en 2006-2011 y desaparece después (Sharpe −0,03): decaimiento tras la publicación.
- Filtrar por base o prima estimada no mejora de forma demostrable a la VRP simple después de 2012; solo recorta la caída al bajar la exposición.
