# HB49 FOMC window: pre-registered forward validation (written 26 Dec 2026, before any look at 2026 windows)

Research result: OOS Sharpe 0.54 (30y, window A = days t-1, t, t+1), subperiods 0.52 / 0.21 / 0.92, PBO 0.15,
boot p 0.010, placebo passed; rejected only on DSR 0.93 < 0.95 (trial count). The 2026 holdout was not opened.

Frozen rule: long 30-year duration (ZB/UB futures or a long-Treasury ETF) from the close two trading days before each
scheduled FOMC announcement to the close of the trading day after it (3 trading days); flat otherwise. Same for 10y as a
secondary line.

One-shot test, evaluated once on the 16 scheduled meetings of 2026 and 2027 together (2026 stays sealed until then):
- pass if the sum of 30y yield changes over the 16 windows is below 0 AND the mean daily yield change in windows is below
  the mean on all other days of 2026-2027;
- reject otherwise. No other variant, threshold or window is added. Evaluated after the December 2027 meeting.

Not investment advice.

## Addendum, same day, still before any look at 2026

Exploratory decomposition 1990-2025 (not evidence; chosen after seeing the research data):
- Shape per meeting (bp): 10y yield +0.27 on t-2, then -0.58 (t-1), -0.98 (t), -0.53 (t+1); +0.91 on t+3 (partial give-back).
- It is real yields: 10y -1.97 bp per window, of which DFII10 -2.29 and breakeven +0.32 (2003-2025).
- The S&P 500 rises in the same windows (+30.7 bp per window: +12 on t-1, +24 on t), the known pre-FOMC drift.
- Hit rate 58 % (10y down); 66 % in cutting cycles, 54 % in hiking cycles. Volatility scaling does not help (0.41).
- Raw Sharpe 1990-2025 (no benchmark, 1 bp cost): 30y 0.53, 10y 0.48, 5y 0.44, S&P 0.39;
  10y + S&P at equal risk in the window 0.63 (0.79 / 0.50 by half); ZF month-end 0.82; ZF month-end + (10y + S&P) at equal risk 0.98 (0.96 / 1.00), max drawdown -5.7 %.

Secondary lines frozen for the same one-shot 2026-2027 test (reported, not used to pass the primary rule):
1. 10y + S&P 500 at equal risk (trailing 252-day vol, known) in window A.
2. Portfolio: ZF month-end (last 3 trading days, 5y) + line 1, at equal risk.

## HB50 short side (added 26 Dec 2026, before any look at 2026)

Frozen rule: short 10-year duration from the close of day 2 to the close of day 4 after each scheduled meeting (day 0 =
meeting day). Same one-shot test on the 16 meetings of 2026-2027: pass if the sum of 10y yield changes on days 3-4 is above
0 and the mean daily change on those days is above the mean on all other days. Research: OOS 0.39, rejected on DSR 0.78 only.

## FOMC cycle book (added 26 Dec 2026, before any look at 2026)

Secondary line 3, frozen for the same one-shot test: long 10-year duration on days t-1, t, t+1 and short on days t+3, t+4
(the HB49 and HB50 rules together, no new parameters). 1990-2025 at 1x 10-year duration, 1 bp cost: Sharpe 0.57, 1.8 %/yr,
positive in all five eras (0.55 / 0.25 / 0.52 / 0.42 / 1.33). Reported, not used to pass the primary rule. Not validated:
both legs failed the DSR on their own.

## 2026 opened early (26 Dec 2026, owner's decision)

Pau chose to open the 8 scheduled meetings of 2026 now for the validation report, instead of waiting for the end of 2027.
Rules applied exactly as frozen above (primary HB49 rule, HB50 short rule, secondary lines 1-3). From now on the clean
one-shot test rests only on the 8 meetings of 2027, with the same pass conditions scaled to 8 meetings. 2026 results are
reported in research/checks/fomc_cycle_pdf and in the PDF, and cannot be used again as unseen data.

## 2027 calendar (26 Dec 2026, before any 2027 data exists)

The Fed's 12 Nov 2026 release sets 8 meetings for 2027: Jan 26-27, Mar 16-17, Apr 27-28, Jun 8-9, Jul 27-28, Sep 14-15,
Oct 26-27 and Nov 16-17. The October meeting is dedicated to strategy and has no usual policy announcement, so it is left
out. The one-shot test therefore rests on 7 meetings (decision days Jan 27, Mar 17, Apr 28, Jun 9, Jul 28, Sep 15,
Nov 17), with the same pass conditions. Dates added to research-hist/fomc_scheduled.csv.
