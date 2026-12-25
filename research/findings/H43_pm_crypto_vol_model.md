# H43_pm_crypto_vol_model · Polymarket crypto strike and range markets: a zero-drift lognormal model on Binance realised vol beats the price; trade the gap (2026 data only)

Run 2026-12-25T09:12:23+00:00 UTC · status **passed**

Hypothesis: In Polymarket's daily/weekly crypto price markets (BTC, ETH, SOL, XRP; series *-multi-strikes-weekly and
*-neg-risk-weekly: «above K», «between A and B», «less/greater than K» at noon ET from the Binance 1-minute candle),
the price is less informative than a zero-drift lognormal probability from the Binance spot close known at the
price's own timestamp and realised hourly vol (the average of the probabilities with 7-day and 30-day vol).
Snapshot = each 12-hour price point (the price AT its timestamp, checked against 1-minute data on 25 Dec 2026), with
12 to 96 hours to resolution, excluding p = 0.5 exactly, the market's first price point and a price unchanged since
the previous point. Bet: when |model - p| > theta, buy the side the model favours at its price + half-spread + fee,
hold to resolution; one bet per market (its first qualifying snapshot); price paid between 0.02 and 0.98.
TESTED ONLY ON EVENTS RESOLVING AFTER 10 Dec 2025 (pm_crypto26_*), downloaded after this file was committed.

Why someone pays for it: Discovery on every pm_universe crypto market of Feb-Dec 2025 (10,518 markets, 110k snapshots): Brier market
0.0936 / model 0.0921 (Feb-Sep) and 0.0903 / 0.0889 (Oct-Dec); logit of outcome on logit(p) and logit(model) -
logit(p): 0.85 (SE 0.11) and 0.55 (SE 0.09). One bet per market, filters above, 1 c half-spread + fee: theta 0.05
+6.2 c (SE 2.7) and +6.5 c (SE 1.8) per share; theta 0.08 +13.5 c (4.9) and +13.0 c (3.2). The gain is mostly on
the «No» side (the model says the named outcome is less likely than priced), as in H41/H42. The discovery look was
wide (thresholds, staleness filters, horizons, a first run with a 12-hour look-ahead in the spot that was found and
fixed), which is why only 2026 data can confirm it.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 9.834821 |
| Return / vol (ann.) | 8.536426 / 0.86798 |
| Max drawdown | -0.276401 |
| Newey-West t | 3.745215 |
| DSR (2 trials) | 0.999985 |
| PBO | 0.0 |
| Subperiod Sharpes | [3.697782, 8.55847, 19.944685] |
| Bootstrap p | 0.001998 |
| Placebo p | — |
| Holdout | {'sharpe_ann': 13.135276, 'T': 178, 'from': '2026-06-04 00:00:00'} |

Research sample ends 2026-06-04 00:00:00; best config on it: `theta0.08`. Configs tried this run: 2.

Test data: 30293 markets resolving after 10 Dec 2025, 176608 filtered snapshots, 08 Dec 2025 → 01 Dec 2026. Brier on filtered snapshots: market 0.0563, model 0.0518.

| Config | Bets | Events | Won | Net c/share (1 c) | SE (event-clustered) | Net c (2 c stress) | Yes / No side c |
|---|---|---|---|---|---|---|---|
| `theta0.05` | 8231 | 1276 | 0.680 | +13.64 | 0.60 | +12.64 | +5.3 / +17.7 |
| `theta0.08` | 5742 | 1033 | 0.754 | +19.68 | 0.66 | +18.68 | +11.2 / +22.4 |

One bet per market (first qualifying snapshot); positions resolve 12-96 h after the snapshot day, so daily returns overlap a little. Fee 0.07 q(1-q) on every bet.

**Read before believing it (checks run after the gate, same 2026 data):**
- The gain comes from markets just listed. By hours since the market's first price: 0-12 h +26 c a share, 12-24 h +19 c, 24-48 h +12 c, over 48 h +3.9 c. By hours to resolution: 12-24 h −1.1 c, 24-48 h +7 c, 48-72 h +19 c, 72-96 h +26 c.
- By asset: BTC +1.1 c, ETH +12 c, SOL +27 c, XRP +23 c (SOL and XRP books are the thinnest).
- The market's own mid moves 15 c toward the model in the next 12 hours (68 % of bets), so the gap is in the tape. The history has no order books, though: whether a new listing's mid could actually be bought or sold in size is **unknown**. That is the main doubt.
- Every month of 2026 is positive except January (−0.8 c).
- Live books on 25 Dec 2026 (244 open markets, 12-96 h out): median spread 1 c BTC, 2 c ETH/SOL, 2.3 c XRP. 17 markets had a model gap over 8 c with the best ask available. That is a forward register, not a result: `python -m sokoresearch pm43 freeze|score` (`db/pm43_live.ndjson`).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.