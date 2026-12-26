# HB11_us_etf_dip_reversal · Short-term dip reversal in US equity ETFs (2-day RSI below a threshold, price above its 200-day average)

Run 2026-12-25T21:35:38+00:00 UTC · status **rejected** (DSR 0.58 < 0.95; PBO 0.31 > 0.3; bootstrap p 0.078 > 0.05)

Hypothesis: In 12 liquid US equity ETFs (SPY, QQQ, IWM and the nine SPDR sectors), buying at the next open after the
close of a day whose 2-day RSI is below a threshold while the close is above its 200-day average, and selling at the
next open after the exit condition, earns more per day held than holding the ETF, net of 3 bp per trade. Book: 1/12 of
capital per ETF slot. Benchmark: minus the average past exposure x each ETF's open-to-open return (exposure-matched).

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.310929 |
| Return / vol (ann.) | 0.013552 / 0.043584 |
| Max drawdown | -0.122421 |
| Newey-West t | 1.484524 |
| DSR (4 trials) | 0.57839 |
| PBO | 0.309 |
| Subperiod Sharpes | [0.48379, -0.092072, 0.630305] |
| Bootstrap p | 0.077922 |
| Placebo p | 0.006645 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `rsi10_rsi70`. Configs tried this run: 4.

Signal at the close, trade at the next open (adjusted open = open x adj close / close).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.