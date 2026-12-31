# Noise Area: origen, riesgo de desaparición y mejoras probadas (31 dic 2026)

## Origen
Zarattini, Aziz & Barbon (2024), «Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)», Swiss Finance Institute RP 24-97 (SSRN, mayo 2024). Concretum Group lo difundió. Estrategia pública desde 2024.
Literatura de decaimiento: McLean & Pontiff (2016, J. Finance): las anomalías publicadas rinden ~26 % menos fuera de muestra y ~58 % menos tras publicarse.

## Mejoras probadas sobre NQ (2x, CFD 2 pt ida y vuelta). Diseño 2015–2023, control 2024–jul 2025
| Variante | Sharpe 15–23 | Sharpe 24–25 | Caída máx. 15–23 |
|---|---|---|---|
| Base (largo, salida VWAP) | 0,83 | 0,83 | −11,9 % |
| Largo + corto mismo peso | 0,87 | 0,89 | −30,1 % |
| Largo + corto a medio peso (riesgo igualado) | 0,94 | 0,94 | −17,9 % |
| Stop = máx(banda, VWAP) | 0,66 | 0,85 | −13,6 % |
| Una entrada al día | 0,72 | 0,15 | −13,3 % |
| Filtro tendencia (media 50) | 0,39 | 1,13 | −13,2 % |
| k = 1,2 (banda más ancha) | 0,83 | 0,86 | −8,6 % |

Cortos solos: Sharpe 0,45, correlación −0,01 con los largos, ganan en 2018, 2020 y 2022 (+33,9 %, +13,1 %, +12,2 % a 2x) y pierden en 2016 (−15,7 %).

## Otros mercados (ETF de 1 minuto 2010–ene 2026 como sustituto del CFD, coste 1–3 pb)
Sharpe neto largos 2010–23 / 2024–26: QQQ 1,03 / 0,30 · SPY 0,70 / 0,27 · DIA −0,06 / 0,12 · IWM −0,44 / −0,61 · GLD −0,08 / −0,33 · TLT −0,01 / −0,90 · USO 0,02 / −0,78 · XLE −0,22 / −1,59.
Diversificar no sirve: el efecto sólo existe en el Nasdaq-100 (y algo en S&P 500).
QQQ largo desde el 25 jul 2025 (después de los datos de NQ): Sharpe −0,28, −0,4 %. 2025 completo: 0,0 %.

Scripts: research/studies/noise_area_paper/mejoras/ (var.py en el contenedor, mk.py y an_mk.py en el PC). Not investment advice.
