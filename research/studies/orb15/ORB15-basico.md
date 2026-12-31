# ORB-15 + SMA20 básico, reconstruido desde cero · 31 dic 2026
Datos: tus barras de 1 minuto («data 67», solo lectura, en tu PC). SPY desde 2011 y QQQ desde mar-2011 hasta el 20-ene-2026. Código en `orb/` (`orb.py`, `an.py`, `an2.py`); se ejecutó en tu PC y los datos no salen de allí. Not investment advice.

## Reglas (versión básica, sin los 7 filtros ELITE)
- Rango 09:30-09:44 NY. Desde las 09:45, el primer cierre de 1 minuto fuera del rango; si va a favor de la SMA20 diaria (20 cierres anteriores) se opera, si no, ese día no se opera.
- Entrada: apertura del minuto siguiente + 0,02 $ de slippage. Stop: el extremo opuesto del rango. Si un minuto toca stop y objetivo a la vez, cuenta stop.
- Salida A: stop o cierre a las 15:30. Salida B: stop, 1,5R o 15:30. 1 operación al día. Comisión 0,04 $/acción ida y vuelta, slippage 0,02 $ por lado.

## Resultado
| Salida A (stop o 15:30) | N | Win % | PF | Ganancia/pérdida media | Exp R | t |
|---|---|---|---|---|---|---|
| 2020-2026 SPY | 815 | 39,6 | 0,99 | 1,51 | +0,03 | 0,6 |
| 2020-2026 QQQ | 826 | 43,6 | 1,10 | 1,42 | +0,06 | 1,3 |
| **2020-2026 SPY+QQQ** | 1.641 | 41,6 | **1,05** | 1,47 | +0,04 | 1,3 |
| 2011-2019 SPY | 1.260 | 32,7 | 0,64 | 1,31 | −0,26 | −6,8 |
| 2011-2019 QQQ | 1.193 | 37,4 | 0,75 | 1,25 | −0,19 | −5,2 |
| **2011-2019 SPY+QQQ** | 2.453 | 35,0 | **0,68** | 1,27 | −0,22 | −8,5 |
Con objetivo 1,5R: 2020-2026 PF 1,04 (Win 46 %), 2011-2019 PF 0,68.
Por año (Exp R neta): negativo todos los años de 2011 a 2021; positivo 2022 (+0,08), 2024 (+0,12), 2025 (+0,14).

## La incoherencia que viste
Tienes razón: 37,8 % de aciertos con PF 1,55 exige una ganancia media 2,55 veces la pérdida media, imposible con objetivo 1,5R. Y 806 operaciones en 2020-2026 no caben en "solo lunes". La versión básica da ~800 operaciones por activo en 2020-2026 (815 SPY, 826 QQQ), así que esa cifra encaja con un solo activo de la versión básica, pero **en mis datos y con estos costes su PF es 0,99-1,10, no 1,55**. La ratio ganancia/pérdida media que obtengo es 1,4-1,5, no 2,55. O ese backtest tenía otra regla de salida (sin stop en el extremo, o entrada al cierre del minuto de ruptura) o tenía algún error. Sin su código no puedo saberlo.

## Por qué 2011-2019 pierde tanto
Bruto (sin costes): 2011-19 −0,04 R, 2020-26 +0,10 R. El coste (0,08 $/acción) equivale a 0,18 R en 2011-19 (riesgo medio 0,57 $/acción) y a 0,05 R en 2020-26 (1,93 $). Casi toda la diferencia entre periodos son costes frente a rangos más estrechos.

## ¿Qué distingue las rupturas que siguen? (exploratorio)
Por quintiles, comparando los dos periodos: rango del ORB / ATR14, volumen relativo de los 15 primeros minutos, tamaño del gap, ruptura a favor o en contra del gap, hora de entrada. **Ninguna variable ordena el resultado de la misma forma en 2011-2019 y en 2020-2026.** El único patrón consistente es el coste en R: cuanto menor el riesgo por acción, peor.

## Conclusión
El ORB-15 básico en SPY/QQQ es, en el mejor periodo, un empate después de costes (PF 1,05, t 1,3), y en los nueve años anteriores pierde con claridad. No hay base para añadir filtros: con siete filtros sobre ~800 operaciones el riesgo de sobreajuste es muy alto.
Nota: en «data 67» también hay cadenas de opciones EOD 2020-2026 de SPY, QQQ, AAPL, MSFT y NVDA. Sirven para retomar el skew (M31) más adelante si quieres, aunque sean pocos activos.
