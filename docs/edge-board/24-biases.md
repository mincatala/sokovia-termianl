# Edge board · 24 · Red team: biases, cost model, kill criteria (24 Dec 2026)

Role: red team, brief items 3 and 4. Using inversion: how would we make a small-market Polymarket study look good
and still be false? Each trap below comes with the design choice that removes it. Prior (a guess, outside view):
about a 5 % chance that a net, fillable, annualised edge survives in $1-10k markets. H13 and H17 both looked
real until the spread was counted.

## Ten ways to fool ourselves, and the fix for each

1. **Look-ahead through lifetime volume.** "Markets with under $10k volume" picks markets that stayed small, and a
   market stays small because nothing happened in it. *Fix:* bucket only by data known at the decision: volume to
   date from trades before the decision timestamp, days since listing, number of 12-hour steps with a price change.
   Lifetime volume is never used as a filter or a feature. Add a unit test that fails if any feature has a
   timestamp after the decision.
2. **Stale last-trade prices.** In a dead market the 12-hour "price" can be a trade from days ago. It is not a
   quote, and it drifts toward the true outcome only once someone trades. *Fix:* a price counts only if a trade
   happened in the 24 h before the decision. Report the share of stale steps per bucket. Run the study twice, with
   stale steps excluded and with them included, and accept only effects that hold in the excluded run.
3. **The spread we cannot see.** A last trade sits at the bid or at the ask, so calibration measured on it is off by
   half a spread in a direction we do not know (this is how H13 passed and H17's reversal appeared). *Fix:* use
   the cost model below. Score calibration against a band (price ± assumed half-spread), not a point. Before any
   promotion, record live CLOB books for 4-8 weeks on the same bucket and check the assumed spreads against them.
4. **Cancelled, 50/50 and disputed resolutions.** Dropping them flatters the result, and so does scoring them at
   the final price. *Fix:* keep every market. A 50/50 pays 0.5. A UMA-disputed market is scored at its final
   resolution, and in a second run it counts as a loss for our side. Report how many markets fall in each case.
5. **Survivorship in the Gamma API.** Delisted, archived or test markets may be missing, and they are likely the
   messy ones. *Fix:* compare market counts with an independent source (on-chain CTF condition IDs, or Dune) by
   month. If more than 5 % is missing in a cell, report that cell as unreliable.
6. **Dependence inside events.** Buckets of a neg-risk event, or the 30 "will X win" markets of one tournament, are
   one bet, not 30. *Fix:* treat the event as the unit. Use clustered standard errors and block bootstrap by event
   (and by series and week for correlated events), and count effective N = number of events.
7. **Regime change.** 2020-22 (few users), the 2024 election boom, 2025-26 (US re-entry, market makers, fees) are
   different markets. *Fix:* split discovery before 2025-07 and confirmation after. Report each year. If an effect
   lives only before 2024, it is gone.
8. **Fees added later.** A backtest before the fees started is not a market we can trade today. *Fix:* apply
   today's taker schedule for each category to every past trade (conservative). If a category's schedule is
   unknown, apply the highest known one.
9. **Capital lock-up.** A 6-cent edge on a market that resolves in 9 months is about 8 % a year before costs, with
   that capital unusable meanwhile. *Fix:* report return per dollar-day locked, annualised, net, and compare it
   with T-bills. Per-bet edge is shown only next to it.
10. **Capacity.** At $1-10k lifetime volume, a $500 order is the market. *Fix:* cap fills (see below) and report
    expected dollars per year at those caps. A result can be "true but not tradable", and that counts as rejected.

## Conservative cost model (assumptions to check against live books, not measured)

Taker half-spread, in cents per side, by volume to date at the decision:

| Volume to date | p in 0.20-0.80 | p in 0.08-0.20 or 0.80-0.92 | p < 0.08 or > 0.92 |
|---|---|---|---|
| < $1k | excluded | excluded | excluded |
| $1k-10k | 4 | 3 | excluded (tick and stale risk) |
| $10k-100k | 2 | 1.5 | 1 |
| > $100k | 1 | 1 | 0.5 |

The > $100k row matches the macro books seen live in H13: best asks sum to 1.025-1.114. Other rules:

* **Stale step:** if the last trade is older than 24 h, the step is excluded from the main run. In the robustness
  run it is allowed, with 2 extra cents per side.
* **Fees:** the category's taker fee (`feeType`, schedule of the form rate × p(1−p) per share), on entry and on
  any exit before resolution. No fee on redemption.
* **Fill cap:** the smaller of $100 and 2 % of the volume traded in the 7 days before the decision. If the cap is
  under $10, there is no trade.
* **Resolution haircut:** 1 % of stake per bet for dispute and delay risk, plus the lock-up cost at the T-bill rate.
* **Robustness:** everything is re-run at 2× spread.

## Kill criteria, fixed before any data is read

Stage 1 (calibration, no strategy):
* A cell (category × volume-to-date × price band) needs at least 300 independent events.
* Its calibration gap must exceed the round-trip cost (8 c mid-price in the $1-10k row), with the 95 % CI
  clustered by event, in both discovery and confirmation.
* The gap must survive the stale-excluded run.
* Every cell tested is counted as a trial (family over H10-H17 plus this one, BH-FDR).
* If no cell passes, stop. No strategy gets built.

Stage 2 (gate):
* OOS net Sharpe > 0, DSR ≥ 0.95 counting all Polymarket trials, PBO < 0.3, block-bootstrap p < 0.05, positive
  holdout, and positive at 2× spread.
* Annualised net return per dollar locked must be at least T-bill + 3 points.
* Expected profit at the fill caps must be at least $1,000 a year (a threshold guess, chosen in advance).
* No single category, event or month may supply more than 40 % of the profit.

Live (before the terminal):
* Freeze the decisions in `signals.ndjson` for 3 months.
* If live book spreads are more than 1.5× the table, or live fills reach less than half the capped size, kill.

Not investment advice.
