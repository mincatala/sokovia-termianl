# Anomalías 2 · Cómo se descubren (31 dic 2026)
## Cómo llegaron a la Zona de ruido
No partieron de una regla. Partieron de una pregunta sobre la forma de los datos: ¿qué pasa después de un movimiento, según lo grande que sea comparado con lo normal a esa misma hora?
1. Normalizar el movimiento por su tamaño habitual (la hora del día y 14 días).
2. Mirar la esperanza condicionada por tramos de tamaño, no una correlación lineal. El efecto vive en las colas.
3. Buscar a quien paga: los dealers cortos en gamma compran cuando sube y venden cuando baja.
4. Solo entonces una regla, y diseñar la salida.

## Mapa 1: correlaciones entre tramos de 30 min (78 pares, NQ 2015–2025)
22 pares mantienen el signo en 2015–18, 2019–25 y 2023–25. Dos patrones:
- El gap nocturno se corrige en la primera media hora (IC −18 / −6 / −12 %).
- El acumulado del día predice la tarde con volatilidad alta (+6 a +10 %) y se invierte con volatilidad baja (−6 a −11 %). Es la misma huella que la Zona de ruido.
Convertidos en reglas simples dan 1–2 pb brutos: correlación sí, beneficio no, porque el día medio no tiene nada.

## Mapa 2: esperanza por tamaño del movimiento (z = movimiento / media de |movimiento| 60 días)
Lo que se repite en los dos periodos: **gaps bajistas extremos (z ≤ −3) rebotan en la primera media hora.**
| | n | media 9:30–10:00 | mediana | aciertos |
|---|---|---|---|---|
| NQ 2015–18 | 25 | +43 pb | | |
| NQ 2019–25 | 41 | +24 pb | | |
| NQ total | 66 | | +22 pb | 62 % |
| QQQ 2014–24 (fuente independiente) | 65 | +42 pb | +26 pb | 65 % |
Tras las 10:00 no sigue nada (−0,4 y −3 pb). El coste (1,8 pb) es irrelevante frente a +20–40 pb.
Pagador probable: ventas forzadas de la noche (stops y margin calls) y creadores de mercado que abren con el libro vacío y cobran por la liquidez.
**Cuidado:** salió de mirar 27 casillas, son unos 6 casos al año y 2020 pesa mucho. Es una pista, no un hallazgo: falta registrarla y probarla en datos que no se hayan mirado (2026 en Hyperliquid, otros índices).
Not investment advice.
