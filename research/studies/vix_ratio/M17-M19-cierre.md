# Auditoría M17, M18 UVC y M19 · cierre de la familia VIX · 31 dic 2026
M12 congelado (H10). Script `m18.py`, gráfico `m17-m19.png`, registro de pruebas `m17_m19_registro_pruebas.csv`. SPY 2008-2026, ejecución en la apertura siguiente, exceso sobre letras.

## Fase 1 · Auditoría M17
HAR propio para cada horizonte (varianza media de las próximas 5/10/20 sesiones, expansivo, purgado h). Monte Carlo: 300 trayectorias por fecha con residuos estandarizados (EWMA, reescalados a varianza 1) remuestreados del pasado, ventana de cada fondo recalculada y tope del 150 % aplicado en cada trayectoria. Directa: regresión expansiva del cambio real sobre exposición actual y RV diaria/semanal/mensual (purgada). Evaluación semanal 2010-2026 frente al cambio real de exposición de los 20 fondos.

| h | Método | Sesgo pp | MAE | RMSE | Corr | Dirección | R² OOS vs cero |
|---|---|---|---|---|---|---|---|
| 10 | 1 Original | −8,2 | 13,9 | 17,0 | 0,35 | 49 % | −15 % |
| 10 | 2 Monte Carlo | −4,9 | 12,6 | 15,7 | 0,36 | 55 % | +3 % |
| 10 | 3 Directa | −1,0 | 11,8 | 15,4 | 0,24 | 55 % | +6 % |
| 10 | 4 Cero | 0,1 | 11,8 | 15,9 | – | – | 0 |
| 20 | 2 Monte Carlo | −10,4 | 19,1 | 23,2 | 0,42 | 56 % | −4 % |
| 20 | 3 Directa | −1,7 | 16,8 | 21,4 | 0,35 | 60 % | +12 % |
(5 d y resto en `m17_auditoria.csv`.)
- Jensen + tope explican unos 3 de los 8 pp de sesgo a 10 d; el resto es que el HAR sobreestima la varianza futura en estos regímenes.
- La previsión directa sí mejora a "cambio cero" (R² +6 % a 10 d, +12 % a 20 d): se puede prever algo la exposición.
- **Pero no predice retornos en el sentido de la hipótesis**: SPY 10 d ~ demanda directa + controles, días de estrés (semanal, N 276): β −0,60 % por 1 σ, t −3,4. Todos los días: t −2,2. Signo contrario. **M17 cerrado.**

## Fase 2 · M18 Unexpected Volatility Compression
ΔlnVIX 3 d ~ R SPY 3 d + |R| + VIX(t−3) + RV20(t−3), expansivo (reestimado cada 21 sesiones, solo y conocidos hasta t−1). R² fuera de muestra 0,55. UVC = −residuo / σ de residuos de las 252 sesiones previas. corr(UVC, ΔVIX 3 d) −0,69.
Contraste principal predefinido: SPY 10 d en estrés (VIX/VIX3M > 1 en alguna de las 20 sesiones previas), UVC continuo + base (momentum 20 d, caída 60 d, RV20, VIX, VIX/VIX3M, rebote 10 d).
- β −0,09 % por 1 σ, t NW −0,46, t por episodio −0,59 (45 episodios), bootstrap P(β≤0) 0,59, walk-forward R² incremental −0,5 %.
- Quintiles: Q1 +0,05 · Q2 +0,89 · Q3 +1,03 · Q4 +0,25 · Q5 +0,93 %. Sin pauta.
- Exclusión de cada crisis (2008-09, 2010, 2011, 2015-16, 2018, 2020, 2022, 2025): t entre −0,8 y +0,3.
- VIF: UVC 4,8 en la base; 1,9 si se añade ΔVIX 3 d. Con ΔVIX 3 d, UVC no aporta (t 0,03).
- 18 contrastes secundarios (SPY/QQQ/IWM × 5/10/20 × con y sin ΔVIX 3 d): mejor p 0,07, Holm 1,0 en todos.
**M18 no aporta información incremental. Familia VIX cerrada.**

## Fase 3 · M19 de dónde sale el retorno (10 d desde el cierre de la señal)
| | N | Noche antes de ejecutar | Noches en tenencia | Intradía en tenencia | Total | No ejecutable |
|---|---|---|---|---|---|---|
| M12 | 16 | 0,17 | 1,44 | 0,42 | 2,03 | 8 % |
| UVC quintil alto (indep.) | 109 | 0,11 | 0,26 | 0,29 | 0,65 | 16 % |
| Días de estrés | 1.647 | 0,04 | 0,39 | 0,31 | 0,75 | 6 % |
| Cualquier día | 5.222 | 0,03 | 0,30 | 0,14 | 0,47 | 7 % |
En M12 solo el 8 % ocurre antes de poder ejecutar, y el 71 % llega en las noches posteriores: hay que mantener la posición de un día para otro, no operar solo en sesión. Sin datos intradía no se puede medir la concentración al cierre.

## Decisión
- M17: la exposición se puede prever algo, pero no predice retornos al alza → cerrado.
- M18: sin información incremental sobre los controles → familia VIX cerrada; no se crean variantes nuevas.
- M12 / H10 sigue congelado en validación prospectiva desde el 4 ene 2027.
Not investment advice.
