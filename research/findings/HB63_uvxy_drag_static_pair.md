# HB63_uvxy_drag_static_pair · Leveraged VIX ETP drag: short UVXY, long L x VIXY, held without daily rebalancing

Run 2026-12-26T10:59:52+00:00 UTC · status **rejected** (DSR 0.41 < 0.95; bootstrap p 0.147 > 0.05)

Hypothesis: UVXY resets every day to L times the daily move of the same S&P VIX short-term futures index that VIXY tracks
1x (L = 2 until 27 Feb 2018, 1.5 since). A holder of UVXY for more than a day pays the drag (L^2 - L)/2 x the sum of daily
variances. Short 1 $ of UVXY and long L $ of VIXY, rebalanced every h trading days, is flat on the first-order move and
keeps the drag minus the convexity it pays on the h-day move; that is positive exactly when the index mean-reverts within
h days (variance ratio < 1), which is a property of the product's index, not a bet on volatility rising or falling.
Scan of 26 Dec 2026 (research/checks/vol_etp_scan/drag.py, 2026 not looked at), disclosed: the variance ratio of VIXY was
0.83/0.77/0.92 (5/10/21 days) in 2011-18 and 0.89/0.70/0.94 in 2019-25; gross Sharpe of the pair before borrow
h5 0.62/0.77, h10 0.95/1.04, h21 0.62/0.05 (worst month -66 % in 2019-25). All three horizons stay in the grid.

Why someone pays for it: Retail holders of UVXY (a lottery-like long-vol product held for days or weeks) pay the drag. The trade
needs a short of UVXY: the borrow fee is the limit to arbitrage and is charged in full. Institutions with mandates do not
hold or lend these ETPs much and the capacity is small.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.227549 |
| Return / vol (ann.) | 0.053255 / 0.234039 |
| Max drawdown | -0.448578 |
| Newey-West t | 0.965991 |
| DSR (3 trials) | 0.412106 |
| PBO | 0.1125 |
| Subperiod Sharpes | [0.264582, 0.390974, 0.234773] |
| Bootstrap p | 0.146853 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2025-12-24 21:00:00; best config on it: `h10`. Configs tried this run: 3.

Short 1 $ UVXY / long L $ VIXY, static between rebalances. Full-sample annualised Sharpe gross {'h5': np.float64(0.51), 'h10': np.float64(0.6), 'h21': np.float64(0.24)}; at 2x borrow and costs {'h5': np.float64(-0.24), 'h10': np.float64(-0.03), 'h21': np.float64(-0.12)}.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.