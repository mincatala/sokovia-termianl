# QQQ Noise Area (notebook QQQ_eToro): réplica, fuera de muestra, futuros y 1.000 $ · 31 dic 2026
Not investment advice. Información general, no es una recomendación de bróker ni de operativa.

## De qué va
Momentum intradía de «zona de ruido» (Zarattini, Aziz y Barbon, 2024). Cada media hora, de 10:00 a 15:30, se compara el precio con una banda: apertura (o cierre previo) ± la media del movimiento absoluto desde la apertura hasta esa misma hora en las 14 sesiones anteriores. Si el precio sale por arriba de la banda y está sobre el VWAP, se compra. La versión que mejor sale (solo largos, «hasta VWAP») mantiene la posición hasta que el precio toca el VWAP y cierra todo a las 15:59. El tamaño es min(1, 1 % / volatilidad diaria de 20 días), es decir, exposición de 1x como máximo (0,86x de media). Unas 84 operaciones al año.

## Réplica
- El notebook se reproduce exacto (conciliación 1e-13). 2014-23, solo largos, 2 pb: +3,6 %/año, Sharpe 0,95, DD −5 %. Con CFD de eToro (15 pb por lado): −86 %.
- Mi réplica independiente con tus barras de 1 minuto da lo mismo en 2014-23: +3,5 %/año, Sharpe 0,95.

## Fuera de muestra (tus datos de 1 minuto)
| Periodo | 1 pb | 2 pb | 4 pb |
|---|---|---|---|
| 2012-13 (antes) | Sharpe 0,33 | 0,09 | −0,39 |
| 2014-23 (muestra del notebook) | 1,16 | 0,95 | 0,53 |
| 2024-ene 2026 (después) | 0,30 | 0,13 | −0,21 |
Por año con 2 pb: 2024 +1,9 %, 2025 −0,8 %. La curva lleva plana desde mediados de 2023, justo cuando se publicó el paper.

## Apalancar con futuros (MNQ)
El apalancamiento multiplica rentabilidad y drawdown por igual: el Sharpe no cambia. Con 1 pb (coste realista en micro futuros):
| Apalancamiento | 2014-23 | 2024-ene 26 |
|---|---|---|
| 1x | +4,3 %/año, DD −3,4 % | +1,2 %/año, DD −3,8 % |
| 3x | +13,1 %/año, DD −10,2 % | +3,1 %/año, DD −11,1 % |
| 5x | +22,0 %/año, DD −17,0 % | +4,3 %/año, DD −18,1 % |
Peor día a 1x: −1,6 %. A 5x sería −8 %.

## Con 1.000 $
- MNQ = 2 $ × Nasdaq-100 (~25.000) ≈ 50.000 $ de nominal por contrato. Con 1.000 $, un contrato es ~50x: el peor día histórico se llevaría ~80 % de la cuenta. Para 1 MNQ a 1x hacen falta ~50.000 $; a 3x, ~17.000 $.
- Un residente en la UE no puede comprar QQQ como minorista (PRIIPs, sin KID). Los ETF UCITS del Nasdaq cotizan en Europa en horario europeo, y en la sesión de EE. UU. solo en plataformas con horquillas más amplias.
- Los CFD (eToro) destruyen la estrategia: −86 % en la simulación del propio notebook.
- Con este capital, lo razonable es seguirla en una cuenta demo o de simulación (IBKR, NinjaTrader y otros brókeres de futuros las ofrecen) y registrar las señales.
