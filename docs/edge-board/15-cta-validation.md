# Edge board · 15 · Step 0: do our CTA models track real CTAs? (24 Dec 2026)

No trial spent: this checks the models, not a strategy. Code `research/sokoresearch/flows.py`, script `tools/validate_flows.py`
(DBMF from Yahoo, CFTC Traders in Financial Futures for E-mini S&P 500, code 13874A). Universe: 16 ETFs in four
classes (equities, bonds, commodities, FX), equal risk per class, 10 % vol target, positions decided at t and held over t+1.

| Check (fixed before running) | Threshold | Nomura (terminal) | BofA-style MA |
|---|---|---|---|
| Daily returns vs DBMF, Jun 2019-Dec 2026 (1,901 days) | ≥ 0.5 | **0.54** ✓ | **0.62** ✓ |
| Weekly returns vs DBMF | (info) | 0.62 | 0.66 |
| S&P position vs CFTC leveraged-funds net / OI, 2010+ (887 weeks) | ≥ 0.3 | 0.08 ✗ | 0.07 ✗ |
| Same, 4-week changes | (info) | -0.31 | -0.20 |
| *Added after the CFTC check failed:* 63-day DBMF equity beta vs model equity weight | (none fixed) | 0.70 | 0.70 |

Reading:
* Both models **track a real CTA replicator well** (DBMF itself replicates the SG CTA Index); the BofA-style one tracks it better.
* Both **fail the CFTC check as written.** The likely reason: leveraged funds in S&P futures are dominated by the
  cash-futures basis trade (short futures against long stock), not by trend followers, so their net position is
  not a CTA proxy. The supplementary check (DBMF's own equity beta) agrees with the models at 0.70, but it was added
  after seeing the failure, so it is reported, not used to pass.
* Strict reading of the rule fixed in `14-papers-sintesis.md`: the family is dropped. Owner decides.
