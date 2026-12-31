# M25 Volatility Expansion Breakout · 31 dic 2026
Scripts `m25a.py` (auditoría), `m25b.py` (trayectorias y estrategia). ES/NQ/RTY con SPY/QQQ/IWM como proxy (OHLC ajustado), costes tipo futuros. Not investment advice.

**Limitaciones:** no hay histórico gratuito de contratos individuales ES/NQ/RTY ni datos intradía. Uso ETF (precio continuo, sin roll ni carry; en operaciones de ≤10 sesiones la diferencia es pequeña). Ejecución conservadora: entrada en max(apertura, nivel); si el mismo día se toca el stop, se asume stop; si una barra toca los dos lados del canal, no se opera (no ocurrió ninguna vez).

## Fase 1 · Auditoría de M22: el poder predictivo es real
Objetivo: varianza realizada de las 10 sesiones siguientes (nivel absoluto). Modelos expansivos, reestimados cada 21 sesiones, purgados. Evaluación 2011-2026 sin solapes (cada 10 sesiones).
| R² log OOS (2011-2026) | ES | NQ | RTY |
|---|---|---|---|
| Persistencia RV20 | 0,22 | 0,27 | 0,23 |
| EWMA | 0,27 | 0,30 | 0,30 |
| HAR | 0,25 | 0,32 | 0,26 |
| **HAR + IV** | **0,44** | **0,48** | **0,46** |
| Solo IV | 0,43 | 0,47 | 0,46 |
QLIKE: HAR+IV es el mejor en los tres y en las dos mitades. Diebold-Mariano HAR+IV vs HAR: t −3,9 (ES), −4,1 (NQ), −5,0 (RTY); en 2019-2026 se debilita (t −1,5, −1,7, −2,1).
Relativa (ln RV_a/RV_b futura, sin solapes): NQ/ES R² 0,26 vs 0,15 del HAR · RTY/ES 0,22 vs 0,10 · NQ/RTY 0,29 vs 0,19.
No es un artefacto del denominador común: el nivel absoluto también mejora, y frente a HAR/EWMA. **Componente predictivo válido para volatilidad.**

## Fase 2 · ¿La expansión prevista se vuelve movimiento direccional?
Quintil de expansión prevista = percentil expansivo de ln(previsión HAR+IV / RV20). Siguientes 10 sesiones, en múltiplos del ATR14:
| ES | Q1 | Q3 | Q5 |
|---|---|---|---|
| Rango máx-mín / ATR | 2,93 | 3,82 | 4,50 |
| Retorno absoluto / ATR | 1,54 | 1,92 | 2,29 |
| Efficiency Ratio 10 d | 0,35 | 0,32 | 0,33 |
| Cruces del precio inicial | 1,29 | 1,39 | 1,35 |
| Rupturas falsas (vuelven al canal en ≤3 sesiones) | 67 % | 58 % | 66 % |
Igual en NQ y RTY (`m25_trayectorias.csv`). **La expansión se materializa (rango +50 %), pero no es más direccional**: la eficiencia no sube y dos de cada tres rupturas fallan en todos los quintiles.

## Fase 3 · Donchian 10, stop 1,5 ATR, trailing 2 ATR, máx. 10 sesiones, 0,25 % de riesgo, 1 pb por lado (2011-2026)
| | Ret. anual | Sharpe | MaxDD | Op./año | Expectativa R | Profit factor | % ganadoras |
|---|---|---|---|---|---|---|---|
| A Sin filtro | −1,9 % | −0,49 | −33 % | 89 | −0,09 | 0,83 | 38 % |
| B RV5/RV20 > 1 | −1,4 % | −0,44 | −23 % | 55 | −0,10 | 0,81 | 36 % |
| C HAR > mediana | −2,1 % | −0,62 | −36 % | 68 | −0,13 | 0,77 | 35 % |
| D HAR+IV > mediana | −2,2 % | −0,67 | −36 % | 57 | −0,15 | 0,72 | 34 % |
Principal D vs C: ΔR −0,03 (t −0,56), bootstrap P(Sharpe D ≤ C) 0,67. Holm 1,0 en los cuatro contrastes.
Emparejado dentro de las rupturas sin filtro: las que aprueban C y D a la vez rinden −0,17 R; las que no aprueba ninguno, −0,03 R. Filtrar por expansión prevista empeora.
Fase 5: negativo en 2011-2018 y 2019-2026, con 3 y 5 pb, y quitando cualquier crisis (Sharpe entre −0,5 y −0,8).

## Decisión
- La IV predice la volatilidad (R² 0,44-0,48 frente a 0,25 del HAR): sirve para **dimensionar riesgo**, no para elegir dirección.
- M25 rechazada según su propia regla: predecir la volatilidad no mejora el breakout; lo empeora. Las rupturas diarias de los índices revierten más que persisten, y más cuando se espera más volatilidad.
