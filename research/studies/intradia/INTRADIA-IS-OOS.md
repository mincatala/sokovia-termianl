# Laboratorio intradía (notebook Sokovia_Intradia): IS, OOS y prueba larga · 31 dic 2026
Not investment advice.

## 1. El notebook tal cual (Yahoo 1h, IS 2025 / OOS 2026)
Se reproduce exactamente: 66 reglas + 3 Noise, elegidas con el Sharpe neto de 2025.
| Regla | IS 2025 Sharpe | OOS 2026 Sharpe | OOS ops | OOS pb/op |
|---|---|---|---|---|
| QQQ 10:30 retroceso seguir | 2,21 | 1,90 | 31 | +21,1 |
| QQQ 12:30 volumen seguir | 1,87 | 1,45 | 61 | +14,7 |
| 3.º-6.º del ranking | 1,7-1,8 | −0,8 a +0,6 | | |
- Solo 23 de 66 reglas ganan en 2026 (mediana OOS Sharpe −0,28). Top 5 de 2025: Sharpe medio 0,58 en 2026; top 20: −0,12.
- Las dos líderes sí aguantan, pero t ≈ 1,9 y 1,4 con un año, elegidas entre 66 y con una segunda pasada que corrigió los volúmenes cero después de ver 2026. No es OOS limpio.

## 2. Prueba larga, nunca vista: 2011-2024 con tus barras de 1 minuto (data 67)
Barras horarias reconstruidas desde 1 minuto (09:30-10:30 … 15:30-16:00 NY), 3.693 sesiones comunes QQQ/SPY/IWM, mismas reglas, mismo sentido (seguir/invertir) fijado en 2025, 2 pb ida y vuelta. Control: en 2025 mis datos ordenan las reglas igual que Yahoo (correlación de rangos 0,97).
| Regla (congelada en 2025) | 2011-24 ops | pb/op | Acierto | PF | Sharpe | t |
|---|---|---|---|---|---|---|
| QQQ 10:30 retroceso seguir | 496 | +5,9 | 52 % | 1,25 | 0,44 | 1,6 |
| QQQ 12:30 volumen seguir | 874 | −0,6 | 52 % | 0,98 | −0,05 | −0,2 |
| SPY 12:30 retroceso seguir | 630 | −2,3 | 44 % | 0,88 | −0,28 | −1,0 |
| QQQ 14:30 zigzag seguir | 1.052 | −2,9 | 46 % | 0,83 | −0,47 | −1,7 |
| QQQ Noise1h | | +2,9 | | | 0,65 | 2,4 |
| SPY Noise1h | | +1,8 | | | 0,47 | 1,8 |
- Correlación entre el ranking de 2025 y el de 2011-2024: **−0,01**. Solo 17 de 66 reglas ganan en 2011-2024 (mediana Sharpe −0,17). Top 5 de 2025: Sharpe medio −0,11.
- QQQ 10:30 retroceso: positivo en 11 de 14 años, pero con 6 pb pasa a t 0,5.
- QQQ Noise1h (la regla de bandas de ruido, conocida en la literatura): t 2,4 con 2 pb, pero con 6 pb Sharpe −0,26. Vive de los costes.

## Conclusión
El ranking de 2025 no predice nada fuera de 2025-2026. La única regla con algo de vida (QQQ 10:30 retroceso) tiene t 1,6 en 14 años, elegida entre 66: no pasa una corrección por búsqueda múltiple y desaparece con 6 pb. Como mucho, candidata congelada para seguir en vivo, sin capital.
Código: `intra_oos_1min.py` (se ejecuta en tu PC; los datos de 1 minuto no salen de allí).
