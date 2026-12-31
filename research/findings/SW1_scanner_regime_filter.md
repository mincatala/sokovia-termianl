# SW1_scanner_regime_filter · Stock scanner: keep only the signals that fit the terminal's regime (index tape and the macro sector score)

Run 2026-12-26T16:53:01+00:00 UTC · status **rejected** (DSR 0.56 < 0.95; PBO 0.46 > 0.3; bootstrap p 0.080 > 0.05; placebo p 0.402 > 0.05)

Hypothesis: Among the stock scanner's long signals (52-week-high breakout with RS >= 80, earnings/news gap >= 4 % on
>= 3x volume, tight base in the Minervini trend template) and its short signal (52-week-low breakdown with RS <= 20),
the ones that fit the regime earn more over the next 10 sessions (next open -> close 10 sessions later) than all
signals of the same setups. Fit = the index tape allows the side (long: SPY above its 200-day; short: below) and,
in the macro configs, the stock's sector has a terminal sector score >= 0 for longs (<= 0 for shorts). The sector
score is the Sectors screen's (sectScore) without valuation, rebuilt point in time: cycle phase (CFNAI-MA3 3-month
change x core CPI 6-month vs 12-month, lagged 2 months, a change needs 2 months in a row) and Fed stance (fed funds
6-month change, lagged 1 month), each scored by clip(t/2.5) of the sector's past monthly excess return over SPY in that
state (expanding window, Newey-West t, >= 12 months), plus the 3-month relative-momentum rank of the sector ETF.
Book: one cohort a day, equal weight over the day's signals (short side negated), held 10 sessions, the book is the
average of the open cohorts. PnL = fit book - all-signal book (the filter's value; a day with no fit signal holds cash).

Why someone pays for it: Pau's request (26 Dec): fewer, regime-fit candidates. Rationale from the literature, not from our data:
breakouts and momentum fail in bear markets and after rebounds (Daniel and Moskowitz 2016 momentum crashes; the
Kullamaegi / O'Neil practice of trading only with the index above its averages), and sector momentum persists
(Moskowitz and Grinblatt 1999). The payer is the same as the setups' (late trend followers, under-reaction to news);
the filter only avoids the states where that premium historically reverses.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.336222 |
| Return / vol (ann.) | 0.034684 / 0.103157 |
| Max drawdown | -0.288168 |
| Newey-West t | 1.281931 |
| DSR (4 trials) | 0.555077 |
| PBO | 0.4635 |
| Subperiod Sharpes | [0.225985, -0.309525, 1.011465] |
| Bootstrap p | 0.07992 |
| Placebo p | 0.401993 |
| Holdout | — |

Research sample ends 2025-12-24 21:00:00; best config on it: `T200K_sector`. Configs tried this run: 4.

Universe: S&P 500 members on each date with Yahoo prices (688 of 1,055 tickers since 2004; delisted names missing, so survivorship flatters long setups). Kullamaegi tape as in the engine: 10-day above 20-day, both rising on the day. Sector score = Sectors screen without valuation, point in time; macro data are revised vintages. PnL = fit book minus all-signal book, both net of 25 bp a side. Signals per setup over the whole sample (count, mean 10-session excess vs the universe in %): {"brk": {"n": 68256, "ex10": -0.10143536366357139}, "ep": {"n": 2704, "ex10": -0.010381352337983681}, "vcp": {"n": 46566, "ex10": -0.05535301401609567}, "bd": {"n": 27165, "ex10": -0.12355607093790143}}.

Fit vs not fit, mean 10-session excess in % by half:

| cfg | setup | half | fit_n | fit_ex | out_n | out_ex |
|---|---|---|---|---|---|---|
| T200_none | brk | 2005-15 | 24229 | -0.04 | 2510 | -0.20 |
| T200_none | brk | 2016-26 | 38158 | -0.05 | 3312 | -1.08 |
| T200_none | ep | 2005-15 | 876 | 0.21 | 249 | 1.11 |
| T200_none | ep | 2016-26 | 1284 | -0.06 | 292 | -1.41 |
| T200_none | vcp | 2005-15 | 16776 | 0.21 | 1714 | 0.39 |
| T200_none | vcp | 2016-26 | 25764 | -0.14 | 2244 | -1.42 |
| T200_none | bd | 2005-15 | 6156 | -0.78 | 4009 | 0.35 |
| T200_none | bd | 2016-26 | 6713 | 0.04 | 10198 | -0.03 |
| T200_sector | brk | 2005-15 | 17523 | -0.07 | 9216 | -0.04 |
| T200_sector | brk | 2016-26 | 27793 | -0.07 | 13677 | -0.25 |
| T200_sector | ep | 2005-15 | 583 | 0.35 | 542 | 0.47 |
| T200_sector | ep | 2016-26 | 840 | 0.21 | 736 | -0.91 |
| T200_sector | vcp | 2005-15 | 11198 | 0.16 | 7292 | 0.33 |
| T200_sector | vcp | 2016-26 | 17404 | -0.19 | 10604 | -0.33 |
| T200_sector | bd | 2005-15 | 3757 | -1.10 | 6408 | 0.12 |
| T200_sector | bd | 2016-26 | 4148 | -0.32 | 12763 | 0.10 |
| T200K_none | brk | 2005-15 | 16045 | 0.01 | 10694 | -0.16 |
| T200K_none | brk | 2016-26 | 26655 | 0.11 | 14815 | -0.57 |
| T200K_none | ep | 2005-15 | 490 | 0.32 | 635 | 0.47 |
| T200K_none | ep | 2016-26 | 720 | -0.21 | 856 | -0.39 |
| T200K_none | vcp | 2005-15 | 10592 | 0.24 | 7898 | 0.21 |
| T200K_none | vcp | 2016-26 | 15910 | -0.14 | 12098 | -0.38 |
| T200K_none | bd | 2005-15 | 5906 | -0.80 | 4259 | 0.32 |
| T200K_none | bd | 2016-26 | 6485 | 0.04 | 10426 | -0.02 |
| T200K_sector | brk | 2005-15 | 11719 | 0.01 | 15020 | -0.11 |
| T200K_sector | brk | 2016-26 | 19646 | 0.09 | 21824 | -0.33 |
| T200K_sector | ep | 2005-15 | 325 | 0.38 | 800 | 0.42 |
| T200K_sector | ep | 2016-26 | 490 | 0.07 | 1086 | -0.48 |
| T200K_sector | vcp | 2005-15 | 7064 | 0.22 | 11426 | 0.23 |
| T200K_sector | vcp | 2016-26 | 10762 | -0.17 | 17246 | -0.29 |
| T200K_sector | bd | 2005-15 | 3630 | -1.11 | 6535 | 0.10 |
| T200K_sector | bd | 2016-26 | 4011 | -0.32 | 12900 | 0.10 |

Reading: the placebo (regime states shifted in time) earns the same as the real filter, so the gain is from dropping signals, mostly shorts in rising markets, not from timing. Breakouts did look better in a risk-on tape in both halves (2016-26: +0.11 vs -0.57 points over 10 sessions), but the family as a whole fails. The sector score adds nothing over the tape. The terminal keeps the filter only as an opt-in view with this result beside it.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.