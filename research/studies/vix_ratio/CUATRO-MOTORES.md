# Cuatro motores M0–M8, recuperación y VRP · 31 dic 2026

SPY 2009-01-02 a 2026-12-30. Señal al cierre t, ejecución en la apertura t+1 (la noche se lleva con el peso anterior).
Dividendos incluidos (Yahoo ajustado). Efectivo a letras 3m (DTB3). Por encima de 100 %: financiación a letras + 0,5 %. 3 pb por unidad cambiada.
Umbrales fijados antes de mirar resultados (los del plan); no se ha optimizado nada.

## Motores (1 = riesgo)
- A Volatilidad: VIX/VIX3M <0,95 → 1 · 0,95–1 → 0,66 · 1–1,10 → 0,33 · >1,10 → 0.
- B Tendencia: media de SPY>SMA200, SMA50>SMA200, SMA200 sube en 20 sesiones.
- C Crédito: **BAA10Y** (Moody's BAA − 10 años). FRED solo sirve BAMLH0A0HYM2 desde dic 2023 (ICE recortó el histórico). Δ20d >0,15 → 0 · >0,05 → 0,5 · resto 1.
- D Amplitud: media de RSP/SPY y IWM/SPY por encima de su media de 100 días. (% de componentes >SMA200 no: falta el universo histórico.)

## Modelos
| | CAGR | Vol | Sharpe | Sortino | MaxDD | Calmar | Cambios/año | Alfa NW (p) | Sharpe 09-17 / 18-26 |
|---|---|---|---|---|---|---|---|---|---|
| M0 Buy & Hold | 14,3 | 17,8 | 0,76 | 0,94 | −34,0 | 0,42 | 0 | – | 0,93 / 0,62 |
| M1 SMA200 | 9,0 | 12,1 | 0,66 | 0,75 | −24,3 | 0,37 | 5 | 1,8 (0,41) | 0,80 / 0,53 |
| M2 VIX/VIX3M p70 | 9,2 | 11,7 | 0,69 | 0,76 | −25,2 | 0,37 | 26 | 2,3 (0,28) | 0,73 / 0,65 |
| M3 p70 al 50 % | 12,0 | 13,5 | 0,80 | 1,03 | −25,6 | 0,47 | 26 | 1,1 (0,28) | 0,90 / 0,70 |
| M4 Histéresis | 10,4 | 13,9 | 0,68 | 0,84 | −24,7 | 0,42 | 5 | 0,6 (0,76) | 0,94 / 0,45 |
| M5 Vol + tendencia | 10,1 | 12,5 | 0,72 | 0,89 | −18,7 | 0,54 | 9 | 1,1 (0,56) | 0,87 / 0,58 |
| M6 Cuatro motores | 9,8 | 10,8 | 0,78 | 0,99 | −21,0 | 0,46 | 28 | 1,5 (0,33) | 0,94 / 0,62 |
| M7 M6 + recuperación | 10,3 | 10,8 | 0,83 | 1,05 | −21,0 | 0,49 | 26 | 1,9 (0,20) | 0,93 / 0,73 |
| M8 M7 + hasta 150 % | 10,6 | 12,2 | 0,77 | 0,95 | −17,4 | 0,61 | 43 | 2,4 (0,20) | 0,89 / 0,65 |

SPY a igual volatilidad (sin señal): igual que M8 → CAGR 10,5 %, Sharpe 0,76, DD −24 %. Igual que M6/M7 → CAGR 9,5 %, DD −22 %.
Bootstrap por bloques (20 d, 2000): P(Sharpe ≤ M0) = M7 0,35 · M3 0,29 · M6 0,50 · M8 0,52.
Objetivos del plan (SPY+2-4 pts, Sharpe >0,95, Calmar >0,8, alfa p<0,05, <20 cambios): **ninguno se cumple**. Lo único real: menos caída máxima (M8 −17 % vs −24 % del SPY a igual vol).

## Estudio de eventos (entrada apertura t+1, eventos separados ≥20 sesiones, 2008-2026)
| Evento | N | 5d media | 20d media | 20d P(sube) | 60d media | 60d P(sube) |
|---|---|---|---|---|---|---|
| Ratio supera 1 | 68 | 0,19 | 1,20 | 64 | 2,43 | 70 |
| Ratio supera 1,10 | 18 | **2,12** | 0,92 | 67 | 2,73 | 59 |
| Vuelve bajo 1 | 65 | 0,89 | 1,38 | 73 | 2,61 | 71 |
| Vuelve bajo 0,95 | 61 | 0,39 | 0,95 | 72 | 2,87 | 68 |
| Bajo 1 + crédito mejora | 23 | 1,08 | 1,44 | 78 | **5,00** | 83 |
| Bajo 1 + crédito empeora | 50 | 0,67 | 0,69 | 69 | 0,94 | 65 |
| Cualquier día | 4779 | 0,21 | 0,92 | 66 | 2,91 | 74 |
Peores caídas y p10 en `eventos.csv`.

## VRP (HAR-RV)
Varianza realizada a 21 días prevista con HAR (diaria, semanal, mensual de retornos²), reestimada cada 21 sesiones solo con datos conocidos. Correlación con la realizada 0,44. VRP = (VIX/100)² − previsión; "alta" = sobre su mediana histórica hasta esa fecha.

| Ratio | VRP | Días | SPY 20d media | P(sube) |
|---|---|---|---|---|
| Alto >1,00 | baja | 117 | **4,36** | 75 |
| Alto >1,00 | alta | 251 | 2,31 | 67 |
| Medio | alta | 834 | 1,65 | 71 |
| Bajo <0,90 | alta | 688 | 0,88 | 68 |
| Bajo <0,90 | baja | 1882 | 0,74 | 66 |
Base 1,15. La celda que el plan quería reducir (ratio alto + VRP baja) es la mejor: lo contrario de la hipótesis (pocos episodios).
Estrategia de la tabla tal cual (125 / 100 / 50 %): Sharpe 0,75 vs 0,76, alfa 0,05 (p 0,95). Nada.

Not investment advice. Nada de esto ha pasado el gate de research.
