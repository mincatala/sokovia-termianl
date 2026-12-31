# Edge board · 19 · The relationship family, fixed before any test (24 Dec 2026, 14:40 UTC)

From the four notes in `18-*.md` (risk, conditional, flows, stats). Seven candidates, merged where two lenses
proposed the same thing. Dropped before testing: dollar → BTC (contaminated by the scan, forward test only),
CFTC crowding tails (prior 0.15), yield level → stock-bond correlation (covered by F6 with a better X),
credit → drawdown logit (prior 0.12), claims threshold (no events in confirmation).

| Id | X (known at decision) | Y | Sampling | Model vs naive (skill) | Sign | Prior |
|---|---|---|---|---|---|---|
| F1 control | log VIX² (Friday close) added to log-HAR (SPY r² 1, 5, 22 days) | SPY realised variance next 5 days | weekly, 1993+ | QLIKE, log-HAR + VIX vs log-HAR | + | 0.93 |
| F2 | SPY/IEF daily-return correlation, last 126 days | same correlation, next 20 days | every 20 days, no overlap, 2002+ | MSE, expanding OLS vs expanding mean | + | 0.80 |
| F3 | first-print day of CPI or payrolls (ALFRED, public in advance) | (ΔDGS2)² that day | daily, 1999+ | QLIKE, trailing 60-day mean × expanding release multiplier vs trailing 60-day mean | + | 0.80 |
| F4 | ln(VIX / its 252-day median) | average pairwise correlation of the 9 sector SPDRs, next 21 days (Fisher z) | every 21 days, no overlap, 1999+ | MSE, z(c21) + z(c126) + X vs without X | + | 0.45 |
| F5 | SPY minus IEF log return, last month-end to the close 4 sessions before month-end | SPY minus IEF over the last 3 sessions of the month | monthly, 2002+ | MSE, expanding OLS vs zero | − | 0.18 |
| F6 | CPI y/y (FRED CPIAUCSL, month m−1 at the end of month m) | correlation of daily ^GSPC returns with −ΔDGS10, next 126 days | month end, 1971+ (overlapping, HAC lag 6) | MSE, trailing 252-day correlation + X vs trailing correlation alone | − (high inflation: correlation of stocks with bond returns falls, they sell off together) | 0.35 |
| F7 | business days 1-5 of the month (index roll window) | change in (C2 − C1) / C2 over days 1-5 minus the month's average 5-day change, pooled WTI, heating oil, gasoline, natural gas | monthly, 1991-2024 (EIA stopped) | mean > 0, Newey-West t | + | 0.18 |

Notes. F6 uses seasonally adjusted CPI because FRED's not-seasonally-adjusted series did not answer from the
container (seasonal revisions are small for a y/y rate); the sign here is written for the correlation of
stocks with **bond returns** (−ΔDGS10), which is negative when they fall together.

## Rule (fixed now)
* Discovery: start to 2018-12-31. Confirmation: 2019-01-01 to the latest data. Models re-estimated on what was
  known at each point (labels known only after their window ends).
* Skill = loss of the naive minus loss of the model (> 0 is good); p = one-sided Diebold-Mariano with
  Newey-West errors (lag = overlap + 4). F7: one-sided Newey-West t of the mean difference.
* **Valid** = expected sign, skill > 0 and p ≤ 0.10 in discovery; skill > 0 in confirmation; and the
  confirmation p passes Benjamini-Hochberg at q = 0.10 over these 7.
* Reported, not decisive: the result with the worst 13 weeks (or 3 months) of each half removed.
* Usefulness is judged after: a valid relationship becomes a registered strategy only if it changes a decision.

Not investment advice.
