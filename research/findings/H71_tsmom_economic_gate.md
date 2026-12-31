# H71 · 12 m TSMOM on 39 HL markets, active only when each asset's economic driver is favourable — rejected as a portfolio

31 Dec 2026, Pau. `/mnt/project-files/oil-sesion/momentum40/h71*`. Drivers from live market data (z of 63/126-day changes, past
only): growth (copper/gold, 10y-3m) for equities, energy, copper; real rates (TIP) and dollar for gold/metals; -(growth+inflation)
for bonds; dollar for crypto; VIX for FX (inverse for JPY). Per market the separation is real: with L 63 the TSMOM P&L is +15.5 bp
per day per unit risk when the driver agrees vs -3.0 when it does not (2002-18), and +14.9 vs -2.6 in 2019-26 (seen after the
portfolio test). Caveat: copper's and bonds' drivers include their own price. As a portfolio it does not help: research Calmar
base 0.25, flat-if-unfavourable L63 0.35, half-size L63 0.36 (selected); holdout 2019-26 Calmar 0.41 vs base 0.55, Sharpe 0.54 vs
0.64. Gating concentrates the book in fewer, more correlated positions, and the vol target levers them up. 4 trials.
