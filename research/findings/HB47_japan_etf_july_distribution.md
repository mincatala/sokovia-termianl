# HB47_japan_etf_july_distribution · Japanese ETF July distribution selling: the Nikkei 225 weakens into the ETFs' 8 and 10 July accounting dates

Run 2026-12-26T09:22:59+00:00 UTC · status **rejected** (DSR 0.22 < 0.95; bootstrap p 0.415 > 0.05; placebo p 0.060 > 0.05)

Hypothesis: The large Japanese index ETFs (NEXT FUNDS 1321, Nikko 1330 on 8 July; TOPIX ETFs 1306 and 1305 on 10 July) must
pay out a year of dividends in cash, so around their accounting dates they sell stocks and futures: about 1.2 trillion yen
over the two days in 2024 (Matsui). The selling is forced, dated and large against the day's volume, and is pre-sold by
hedge funds in the days before. Being short the Nikkei 225 in the days before the selling earns a positive return. The
ETFs became this large with the Bank of Japan's ETF buying from December 2010, so the sample starts in 2011.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.091384 |
| Return / vol (ann.) | 0.001854 / 0.020285 |
| Max drawdown | -0.045602 |
| Newey-West t | 0.269083 |
| DSR (4 trials) | 0.217183 |
| PBO | 0.2315 |
| Subperiod Sharpes | [0.278414, -0.245769, 0.249876] |
| Bootstrap p | 0.414585 |
| Placebo p | 0.059801 |
| Holdout | — |

Research sample ends 2025-12-26 03:00:00; best config on it: `k5_D1`. Configs tried this run: 4.

Yahoo ^N225; short into the Japanese ETFs' 8/10 July accounting dates.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.