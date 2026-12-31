# Salida por ratio VIX/VIX3M (percentil 70) · prueba rápida 31 dic 2026

Datos: FRED VIXCLS, VXVCLS (VIX3M), DTB3; SPY ajustado (Yahoo). 2009-01 a 2026-12-30.
Reglas: ratio = VIX/VIX3M al cierre; percentil del día frente a los 252 días previos.
Fuera (a letras del Tesoro) si percentil > 70, dentro si ≤ 70. Señal al cierre t, se ejecuta al cierre t+1. Coste 2 pb por cambio.

| 2009-2026 | CAGR | Vol | Sharpe | Max DD | En mercado | Cambios |
|---|---|---|---|---|---|---|
| Comprar y mantener | 14.4 % | 17.8 % | 0.76 | −33.7 % | 100 % | 0 |
| Media 200 días | 10.0 % | 12.0 % | 0.73 | −20.7 % | 83 % | 47 |
| VIX/VIX3M p70 | 9.3 % | 11.6 % | 0.70 | −25.1 % | 70 % | 232 |
| p70 salida / p63 entrada | 8.4 % | 11.4 % | 0.64 | −26.7 % | 68 % | 189 |
| Ratio suavizado 5 días | 8.9 % | 11.7 % | 0.66 | −24.8 % | 70 % | 101 |
| Cualquiera de las dos fuera | 6.6 % | 9.3 % | 0.58 | −15.0 % | 63 % | 216 |

Episodios (retorno del tramo): covid +7.8 % vs −7.7 % B&H; feb 2018 −0.6 % vs −4.4 %; abr 2025 +0.1 % vs −3.0 %;
pero 2022 −12.3 % (lento, el ratio no avisa) y oct-dic 2026 −8.2 % vs −4.0 % (latigazos: 13 cambios).

Sensibilidad (ventana 63-504 × umbral 50-95): ningún valor bate el Sharpe de comprar y mantener de forma estable;
los mejores son los que casi nunca salen (umbral 95).

Conclusión: recorta volatilidad y caídas rápidas igual que la media de 200, pero no añade rentabilidad por riesgo. Sin pasar por el gate. Not investment advice.
