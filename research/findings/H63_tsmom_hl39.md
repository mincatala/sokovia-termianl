# H63 · Time-series momentum on 39 markets listed on Hyperliquid — main test rejected, 12-month variant close

31 Dec 2026, Pau. `/mnt/project-files/oil-sesion/momentum40/`. Yahoo history of each HL perp's underlying (9 commodities,
13 equity indices/ETFs, 3 FX, 4 rates, 10 crypto), 2001-2026. Sign of past 1/3/6/12-month return or their blend, equal risk
(1/60 d vol), book scaled to 10 % vol at each rebalance, monthly or weekly, 9 bp per unit turnover, HL funding not modelled.
Main (pre-specified) = blend monthly: research 2001-18 Sharpe 0.32 (halves 0.52 / 0.12), DSR 0.25 over 10 trials, holdout
2019-26 0.27 -> rejected. Always-long same book 0.22. 12-month monthly (the Moskowitz-Ooi-Pedersen spec): research 0.57
(halves 0.67 / 0.48), DSR 0.65 (just under 0.70), holdout 0.62 (looked at after the main failed: not clean), 6.5 %/yr,
max DD -24 %, corr with S&P -0.07, +1.8 %/month in the worst 10 % S&P months. Short lookbacks (1 m, 3 m weekly) lose.
Fix during the run: the book's vol scale was first re-set daily (34x/yr turnover); now fixed between rebalances.
Next: pre-register 12 m monthly as its own hypothesis and score it forward from Jan 2027; add HL funding.
