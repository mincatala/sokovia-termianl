# FX1_rate_repricing · G10 rate repricing ahead of FX: trade the cross when the 2-year spread moved and the currency has not

Run 2026-12-31T09:46:49+00:00 UTC · status **rejected** (DSR 0.15 < 0.7; PBO 0.51 > 0.3; bootstrap p 0.192 > 0.05; placebo p 0.073 > 0.05)

Hypothesis: For every cross of USD, EUR, GBP, JPY, CHF, CAD, AUD, NOK and SEK (36 pairs; NZD has no free daily
rates), when the 2-year government (GBP: SONIA OIS) yield spread A−B has changed by at least a threshold over
20 sessions and the cross has moved less than its trailing 1-year beta to that spread implies, holding A/B in the
direction of the spread change earns a positive return net of costs and carry over the next 5-60 sessions,
out of sample. Configurations: threshold 10 / 25 / 50 bp, holding 5 / 20 / 60 sessions, with or without the
under-reaction filter (without it, it is plain rate momentum on the cross).

Why someone pays for it: Pau, 31 Dec 2026 (FX Repricing Engine, study H1): rates markets reprice central banks first and
spot FX catches up as real money and corporates adjust hedges (slow-moving capital; Engel 2016 on the
interest-rate / exchange-rate puzzle; delayed overshooting, Eichenbaum-Evans 1995). The payer would be hedgers and
slow allocators who rebalance on the spot move, not the rate move.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.200317 |
| Return / vol (ann.) | 0.002399 / 0.011974 |
| Max drawdown | -0.040254 |
| Newey-West t | 0.83144 |
| DSR (18 trials) | 0.147467 |
| PBO | 0.509 |
| Subperiod Sharpes | [0.452108, -0.314663, 0.385861] |
| Bootstrap p | 0.191808 |
| Placebo p | 0.07309 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `thr50_h5_under`. Configs tried this run: 18.

36 crosses of USD, EUR, GBP, JPY, CHF, CAD, AUD, NOK, SEK; 2-year govt yields (GBP SONIA OIS 2y from 2009, AUD from 2013, NOK from 2019); H.10 noon fix, trade t+1, 2 bp a side, policy-rate carry daily. Positions sum to 1 across pairs.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.