# HC5_cta_book · The terminal's CTA as a full book: 16 ETFs in four classes, with and without the crash-macro filter on equities

Run 2026-12-30T17:33:13+00:00 UTC · status **rejected** (DSR 0.75 < 0.95; PBO 0.97 > 0.3; bootstrap p 0.108 > 0.05; placebo p 0.199 > 0.05)

Hypothesis: Same signal as HC4 on the 16-ETF universe validated in edge board 15 (equities SPY QQQ IWM EFA EWJ EEM, bonds
IEF TLT SHY, commodities GLD SLV USO DBC, FX UUP FXE FXY), each sized to 10 % vol, equal risk per class
(flows.book). Arms: pure; macro (equity shorts only while the backdrop is fragile, as HC3). It beats the same
assets held long at the same risk, scaled by the book's own past average net exposure, net of costs, out of sample.

Why someone pays for it: Diversified time-series momentum (Moskowitz, Ooi and Pedersen 2012; Hurst, Ooi and Pedersen 2017). This is
the model that tracks DBMF. Prior ~10 %: H7 (same idea, other signal) was the closest failure (OOS 0.37).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.328777 |
| Return / vol (ann.) | 0.021701 / 0.066006 |
| Max drawdown | -0.184429 |
| Newey-West t | 1.231914 |
| DSR (2 trials) | 0.74954 |
| PBO | 0.97 |
| Subperiod Sharpes | [0.563072, 0.062398, 0.350449] |
| Bootstrap p | 0.107892 |
| Placebo p | 0.199336 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `macro`. Configs tried this run: 2.

Raw net, full sample: pure: CAGR 3.8%, Sharpe 0.63, vol 6%, max DD -12% (2008 +18%, 2020 +7%, 2022 +19%); macro: CAGR 3.8%, Sharpe 0.65, vol 6%, max DD -11% (2008 +18%, 2020 +7%, 2022 +16%); long-only same-risk book: CAGR 7.7%, Sharpe 0.90, vol 9%, max DD -24% (2008 +2%, 2020 -10%, 2022 -20%).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.