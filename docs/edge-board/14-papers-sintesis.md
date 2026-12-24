# Edge board · 14 · What professional desks do, and what we can replicate (24 Dec 2026)

Three readers went through 26 sell-side papers in the shared Drive folder "Papers" (read only; nothing in Drive was
changed): `13-papers-flows.md` (CTA, vol control, risk parity), `13-papers-derivatives.md` (vol, positioning,
structured), `13-papers-macro.md` (rates, credit, term premium, trade ideas). Not investment advice.

## What the desks actually earn from
* **Client flow and hedging demand** (they sell hedges, income structures, dispersion), **their own flow data**
  (prime book, futures flows, CBOE participant volume) and **risk premia with discipline**. None of it is free.
* **Their public timing rules are weak:** Citi's closed trade ideas won 13 of 28; BofA's best hedge mix
  (+100 bp/y, 2012-26) is fitted in sample, at mid prices, without costs; JPM's disclosed 7-signal CTA score is our H7.
  BofA itself calls CTAs, levered ETFs and gamma "icing on the cake", which matches our H4/H22.

## What is replicable from free daily data, with a check before any trial
BofA discloses its **systematic-flow models** in enough detail to rebuild them from closes:
* **CTA:** mean of ±1 scores of near vs far moving averages (1m vs 3m, 10m…), size = trend / vol, equal risk per asset class, 12 variants (3 windows × 4 stops), re-entry on 5-10 day highs/lows, AUM ~$300bn.
* **Risk parity:** SPX, 10y Treasury futures, GSCI, monthly, 3-month vol and correlation, 10/12/15 % targets, 1.5-3× caps.
* **Vol control:** exposure = target vol / realised vol (S&P Daily Risk Control), AUM $200-300bn.
* **Validation step 0 (no trial):** our rebuilt CTA must track DBMF daily returns (corr ≥ 0.5) and CFTC leveraged-funds S&P net (corr ≥ 0.3). If not, the whole family is dropped.

Once validated, this is the "desk model" we can run every day, and it gives four testable claims:

| # | Claim (source) | One-config test | Prior (guess) |
|---|---|---|---|
| F1 | **Vol-control selling is violent but short-lived** (UBS): ⅓ sold the same day, ⅔ the next | when modelled vol-control selling is in its top decile, SPY over days 2-5 vs days 0-1; placebo = same-size drops without modelled selling | 12 % |
| F2 | **Buying when a crash day drops out of the 1-month vol window** (Nomura) | long SPY 3 days from the day a ≥ 3σ day leaves the 21-day window | 10 % |
| F3 | **Many CTA stop-outs at once mean bigger moves** (BofA "4 of 12") | forecast test: adds to HAR + VIX for next-week range (QLIKE, DM); no trading trial | 25 % |
| F4 | **Month-end rebalance** (JPM; = shortlist #5) | SPY vs IEF month-to-date gap, fade from day -5 to month end | 15 % |
| — | **Fragility breadth** (BofA: days with |r| > 3 × 21-day vol across our 46 ETFs) | input to the same vol forecast as F3 | 20 % |

Not replicable for us: dealer gamma from CBOE participant data, prime-book de-grossing, levered-ETF close
rebalancing (needs daily ETF assets and the last minutes of the session), skew/dispersion and put-write without option data.
The macro papers' best framework (Morgan Stanley: a yield rise hurts stocks only when term premium drives it) is
free daily (DFII10, T10YIE, THREEFYTP10) and becomes one test: 10y up > 2σ and at least half term premium → 50/50 SPY/SHY 20 days.

## Can we "scale it with guarantees"?
No strategy comes with a guarantee; the gate is the only guarantee we have. What we *can* guarantee is the
process: models rebuilt from disclosed formulas, validated against public proxies before any trial, one config
each, close to close, 2× cost stress and stress replay in every finding. Capacity is not the problem at our size;
decay is: the flow effects are known to every desk, so a pass is scored on 2018+ alone.

## Recommended order
1. Build the BofA-style CTA / risk-parity / vol-control model and run step 0 (no trial).
2. If it validates: F3 + fragility as one forecast test (no trading trial), then F1, F2, F4 as one trade family.
3. The Morgan Stanley term-premium test after downloading the three free FRED series.
