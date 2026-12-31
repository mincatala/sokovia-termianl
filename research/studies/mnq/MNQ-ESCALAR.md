# MNQ (V3 sobre futuros Nasdaq-100): réplica y cómo escalar · 31 dic 2026
Not investment advice. Escenarios históricos simulados; no es una recomendación de bróker ni de tamaño.

## Réplica
`motor.py` sobre `NQ.csv` reproduce `resultados.csv` del zip con diferencia máxima 0,0: todas las cifras coinciden.

## Resultados (50.000 $, 3,72 $ por contrato ida y vuelta)
| Objetivo | 2019-23 anual / Sharpe / DD | 2024-jul 25 anual / Sharpe / DD |
|---|---|---|
| 1x | 4,1 % / 1,49 / −2,0 % | 2,6 % / 1,09 / −1,6 % |
| 2x | 10,5 % / 1,55 / −4,7 % | 5,8 % / 0,83 / −5,2 % |
| 3x | 17,4 % / 1,58 / −7,8 % | 11,5 % / 0,92 / −9,5 % |
- 2024-25 sin el 9 de abril de 2025 (un solo día, +7.262 $ a 2x): Sharpe 0,44 y +2,2 %/año. IC 95 % del Sharpe 2024+: −0,72 a 1,98, incluye el cero.
- Mi prueba independiente con QQQ de 1 minuto (otra fuente) da lo mismo: Sharpe 1,16 en 2014-23 y 0,30 en 2024-ene 2026 con 1 pb.
- 2025 a 1x: −0,8 %.

## Capital mínimo (tabla del propio motor, 2x)
5.000 $: 0 operaciones (no llega a 1 contrato). 10.000 $: 61 de 548. 25.000 $: 519. 50.000 $: todas. Con 1.000 $ no se puede ejecutar.

## Cómo escalar (proceso, no recomendación)
1. Demo: 3-6 meses de señales en tiempo real comparadas con el motor (misma hora, mismo precio ±1 tick).
2. 1 MNQ fijo solo si la cuenta cubre la peor caída intradía con holgura. A 1x eso pide unos 40.000-50.000 $ de nominal; con menos capital, 1 contrato ya es apalancamiento implícito > 1x.
3. Subir de objetivo (1x → 2x) solo tras ~100 operaciones reales con Sharpe y deslizamiento cerca del simulado. Con Sharpe 0,4-0,8 fuera de muestra, medio Kelly queda en torno a 1x; 3-4x solo se justifica con Sharpe ~1,5 de 2019-23, que no se ha repetido.
4. Regla de parada fijada antes: por ejemplo, DD real > 1,5 veces el peor simulado al nivel elegido.

## Brókeres con MNQ (información, sin recomendación)
Coste por contrato ida y vuelta de la simulación: 3,72 $ (eToro 1,36 $/lado + 1 tick). Interactive Brokers, NinjaTrader y Tradovate ofrecen MNQ con comisiones de orden similar y cuenta demo. Revisa margen intradía, comisión total con tasas CME, datos en tiempo real y disponibilidad para residentes en España antes de elegir.
