# M22 · volatilidad relativa Nasdaq / S&P 500 / Russell 2000 · 31 dic 2026
Script `m22.py`. Ejecución con ETF como proxy de NQ/ES/RTY (QQQ, SPY, IWM), desde la apertura siguiente. Not investment advice.

## Diseño (fijado antes)
Dislocación = ln[(IV_a/IV_b) / (RV20_a/RV20_b)] con VXN, VIX, RVX. Objetivo: retorno relativo beta-neutral (β de 252 días conocido) a 10 y 20 sesiones. Controles: momentum relativo 63 d, ratio de vol realizada, nivel del VIX. Newey-West, mitades, Holm sobre 6 contrastes. 2006-2026.

## Resultado
| Par | h | t dislocación sola | β con controles (% por 1σ) | t NW | t 06-15 / 16-26 | ¿Predice vol relativa futura? t |
|---|---|---|---|---|---|---|
| QQQ − β·SPY | 10 | 1,66 | −0,08 | −0,95 | −1,4 / −0,3 | 9,9 |
| QQQ − β·SPY | 20 | 1,51 | −0,18 | −1,11 | −1,9 / −0,2 | 8,1 |
| IWM − β·SPY | 10 | −0,10 | −0,13 | −0,92 | −0,7 / −1,0 | 10,4 |
| IWM − β·SPY | 20 | 0,03 | −0,17 | −0,67 | −0,7 / −0,7 | 9,9 |
| QQQ − β·IWM | 10 | 1,65 | +0,08 | 0,51 | −0,2 / −0,2 | 9,1 |
| QQQ − β·IWM | 20 | 1,19 | +0,12 | 0,47 | −0,8 / 0,1 | 8,5 |
Holm: 1,0 en los seis. Lo poco que aparece sin controles lo explica el momentum relativo.
**La dislocación predice muy bien la volatilidad relativa futura (t 8-10), pero no qué índice lo hará mejor.**

## Estrategia walk-forward 2011-2026 (regresión expansiva purgada, signo → long a / short β·b, revisión semanal, 1 pb por pata y lado)
| Par | CAGR | Vol | Sharpe | MaxDD | P(Sharpe ≤ 0) | 11-18 / 19-26 |
|---|---|---|---|---|---|---|
| QQQ/SPY | 0,0 % | 7,6 % | 0,04 | −32 % | 0,43 | −0,16 / 0,21 |
| IWM/SPY | −2,9 % | 10,5 % | −0,22 | −64 % | 0,84 | −0,68 / 0,06 |
| QQQ/IWM | 4,4 % | 12,9 % | 0,40 | −40 % | 0,06 | −0,07 / 0,70 |
| Los tres | 0,8 % | 7,5 % | 0,14 | −31 % | 0,31 | −0,48 / 0,48 |
QQQ/IWM solo funciona en 2019-2026, el periodo en que las tecnológicas ganaron a las pequeñas de forma persistente; no es la señal de volatilidad.

## Lectura
El mercado de opciones sabe qué índice será más volátil, no cuál subirá más. Coherente con M20 (la base predice el VIX, no el retorno). Rechazada.
