# H27_vrp_adaptive · Sell S&P volatility only when a re-estimated model says the VIX overprices next month's realised vol

Run 2026-12-24T14:07:53+00:00 UTC · status **rejected** (DSR 0.08 < 0.95; PBO 0.87 > 0.3; bootstrap p 0.305 > 0.05; placebo p 0.199 > 0.05)

Hypothesis: The VIX overstates the S&P 500's realised volatility over the next 21 trading days on average (the variance
risk premium). A regression of that future realised vol on today's VIX and last month's realised vol gives an
expected premium, VIX minus forecast. Holding a short-VIX-futures position only on days when the expected premium is
above a fixed threshold, with the model re-estimated as new data arrive (expanding or rolling window) and, in one
arm, flat whenever the VIX curve inverts (VIX >= VIX3M, a break detector), beats holding the same short-vol
position all the time at the same average exposure, net of costs, out of sample. A model fitted once on 1990-2010
and never changed is the control: the claim is that adapting the model is what keeps the edge.

Why someone pays for it: Source: Roman Paolucci (Quant Guild), "How to Quant Trade in 3 Minutes" (YouTube, 2026). He regresses realised on
implied vol, finds implied overstated, harvests it by shorting vol, then shows a structural break wiping out a
fixed model and argues the trader's job is to re-specify and re-parameterise. Payer of the premium itself: hedgers
buying crash insurance (Carr and Wu 2009; Bollerslev, Tauchen and Zhou 2009). Payer of the timing: nobody obvious,
which is why it is tested against always-short, so only the timing and the adaptation are credited.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.103226 |
| Return / vol (ann.) | 0.027306 / 0.264528 |
| Max drawdown | -0.41046 |
| Newey-West t | 0.383998 |
| DSR (12 trials) | 0.081048 |
| PBO | 0.8735 |
| Subperiod Sharpes | [-0.13883, 0.038139, 0.241224] |
| Bootstrap p | 0.304695 |
| Placebo p | 0.199336 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `fixed_term_thr0`. Configs tried this run: 12.

**The video's facts on our data (S&P 500, 9291 days since 1990).** VIX above the next 21 days' realised vol 86% of days, by 4.1 vol points on average (median 4.7). Regression realised = -1.67 + 0.88 x VIX. Short 1-month variance swap at VIX (non-overlapping months): 2.68 vol points a month, Sharpe 1.17, wins 84%; worst months {'2020-03-05': -88.9, '2008-08-28': -58.2, '2008-09-29': -52.5, '2011-07-29': -33.8, '2020-02-04': -30.8, '2015-08-03': -26.1}. Gap by 5 years [mean, share > 0, n]: {1990: [5.46, 0.94, 1265], 1995: [5.43, 0.91, 1263], 2000: [4.17, 0.82, 1256], 2005: [2.54, 0.81, 1259], 2010: [4.22, 0.86, 1258], 2015: [3.14, 0.82, 1258], 2020: [3.68, 0.84, 1258], 2025: [3.6, 0.84, 474]}. Regression [a, b] by 4 years: {'1990-1993': [1.19, 0.6], '1994-1997': [0.91, 0.66], '1998-2001': [5.2, 0.58], '2002-2005': [-2.57, 0.93], '2006-2009': [-1.94, 0.98], '2010-2013': [0.22, 0.76], '2014-2017': [0.25, 0.74], '2018-2021': [0.76, 0.79], '2022-2025': [-0.69, 0.87]}.

**Always short vol (SVXY-equivalent, 2011+), net:** Sharpe 0.54, return 39.4%, vol 73.6%, max drawdown -98%. Cboe PutWrite ^PUT vs SPY since 1996: beta 0.63, annual alpha 2.0% (t 1.2).

Average time in the trade by config: {'fixed_none_thr0': 0.99, 'fixed_none_thr2': 0.95, 'fixed_term_thr0': 0.93, 'fixed_term_thr2': 0.89, 'expanding_none_thr0': 1.0, 'expanding_none_thr2': 0.97, 'expanding_term_thr0': 0.93, 'expanding_term_thr2': 0.91, 'rolling_none_thr0': 0.97, 'rolling_none_thr2': 0.86, 'rolling_term_thr0': 0.9, 'rolling_term_thr2': 0.8}. Results above are the excess over always-short at the same past average exposure (timing and adaptation only).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.