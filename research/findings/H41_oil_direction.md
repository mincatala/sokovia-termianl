# H41_oil_direction · WTI day direction (open to close) from crack spread, dollar, momentum and Cushing stocks

Run 2026-12-24T17:10:21+00:00 UTC · status **rejected** (DSR 0.14 < 0.95; PBO 0.75 > 0.3; bootstrap p 0.353 > 0.05; placebo p 0.209 > 0.05)

Hypothesis: A classifier fed with what is known before the CME open (yesterday's change in the 3:2:1 crack spread,
yesterday's change in the dollar index, yesterday's WTI return and the latest weekly change in Cushing crude stocks)
predicts whether the front WTI future closes above its open. Trading only the high-conviction days (probability above
a threshold long, below one minus it short), open to close, earns money net of costs out of sample. Proposed by Pau
(LightGBM, TimeSeriesSplit, threshold 0.60); a logistic regression is run as the simple benchmark.

Why someone pays for it: Refiners' margins pull crude demand (a wider crack means refiners bid for barrels), the dollar moves the
price of a dollar-priced commodity, and Cushing is the delivery point of the contract: a draw there tightens the
front. Who pays: hedgers and slower traders who move the price during the day on news the model already has.
Satellite tank shadows and AIS tanker draught (also in the proposal) try to see Cushing and exports before the EIA:
they have no free history, so the EIA figure itself stands in for them here. Hyperliquid xyz:CL funding exists only
since 6 Jan 2026 (under the 365-day holdout), so it cannot be tested yet.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.118048 |
| Return / vol (ann.) | 0.028231 / 0.239147 |
| Max drawdown | -0.622451 |
| Newey-West t | 0.397931 |
| DSR (8 trials) | 0.143706 |
| PBO | 0.75 |
| Subperiod Sharpes | [0.419398, -0.056135, 0.16693] |
| Bootstrap p | 0.352647 |
| Placebo p | 0.209302 |
| Holdout | — |

Research sample ends 2025-12-23 22:00:00; best config on it: `mkt_cush_lgbm_thr0.55`. Configs tried this run: 8.

Sample 2004-06-01 to 2026-12-23, 5673 days; green days 51.4%. Hit = share of signal days whose open-to-close move had the predicted sign (Pau's «winrate»). mkt/lgbm: AUC 0.499 · mkt_lgbm_thr0.55: 2226 signal days, hit 50.3% · mkt_lgbm_thr0.60: 768 signal days, hit 51.6% · mkt/logit: AUC 0.498 · mkt_logit_thr0.55: 258 signal days, hit 50.8% · mkt_logit_thr0.60: 45 signal days, hit 51.1% · mkt_cush/lgbm: AUC 0.507 · mkt_cush_lgbm_thr0.55: 2278 signal days, hit 51.5% · mkt_cush_lgbm_thr0.60: 795 signal days, hit 51.4% · mkt_cush/logit: AUC 0.502 · mkt_cush_logit_thr0.55: 319 signal days, hit 49.2% · mkt_cush_logit_thr0.60: 45 signal days, hit 48.9%

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.