# H44_pm_nyc_weather_nbm · Polymarket NYC daily high temperature buckets: NOAA's NBM forecast beats the price more than a day ahead; trade the gap (2026 data only)

Run 2026-12-25T09:32:20+00:00 UTC · status **rejected** (DSR 0.07 < 0.95; PBO 0.57 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.964 > 0.05)

Hypothesis: In Polymarket's «highest temperature in NYC on <date>» bucket markets (LaGuardia), take each 12-hour price point
(price AT its timestamp) more than 24 hours before 20:00 UTC of that date, and the latest NBM station forecast for
KLGA (TXN, daytime max) whose text was out (cycle + 2 h) by then. Model: Normal(TXN - 0.35 F, sigma by lead:
2.75 F to 36 h, 2.9 F to 48 h, 3.1 F to 72 h, 3.3 F beyond) integrated over the bucket +-0.5 F. Exclude p = 0.5
exactly, the market's first price point and a price unchanged since the previous point. Bet when |model - p| >
theta on the model's side at price + half-spread + fee; one bet per market (first qualifying snapshot); price paid
0.02-0.98. TESTED ONLY ON EVENTS ENDING AFTER 10 Dec 2025 (pm_wx_nyc26_*), downloaded after this file was committed.

Why someone pays for it: Discovery, 2025 events (317): the market beats NBM within 24 h (Brier 0.094 vs 0.106 Jan-Jul) but not
beyond (0.119 vs 0.112 at 24-48 h); logit of outcome on logit(p) and logit(model) - logit(p): 0.54 (SE 0.10) and
0.63 (SE 0.19). Lead > 24 h, 1 c half-spread + fee: theta 0.08 +10.7 c (SE 1.5) Jan-Jul, +2.7 c (SE 1.5)
Aug-Dec; theta 0.12 +13.4 c (1.9) and +7.1 c (2.2). Decaying: the market got better through 2025. Mostly the «No»
side (named bucket overpriced), as in H41-H43. Bias and sigmas were fitted on all of 2025.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -2.621982 |
| Return / vol (ann.) | -0.773491 / 0.295003 |
| Max drawdown | -0.356313 |
| Newey-West t | -1.583144 |
| DSR (2 trials) | 0.071777 |
| PBO | 0.571429 |
| Subperiod Sharpes | [-1.279142, -3.327932, -6.748836] |
| Bootstrap p | 0.964036 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-08-18 00:00:00; best config on it: `theta0.12`. Configs tried this run: 2.

Test data: 3577 markets, 6491 filtered snapshots (lead > 24 h), 10 Dec 2025 → 16 Dec 2026. Brier: market 0.0629, model 0.0754.

| Config | Bets | Events | Won | Net c/share (1.5 c) | SE | Net c (3 c stress) | Yes / No c |
|---|---|---|---|---|---|---|---|
| `theta0.08` | 1026 | 307 | 0.447 | -2.75 | 1.00 | -4.25 | -4.6 / -1.6 |
| `theta0.12` | 678 | 271 | 0.448 | -1.77 | 1.28 | -3.27 | -4.7 / -0.3 |

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.