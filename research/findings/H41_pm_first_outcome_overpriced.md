# H41 · Polymarket first outcome priced 0.15-0.70 one day before closing (fresh sample)

Registered before the fresh sample was downloaded (`hypotheses/H41_pm_first_outcome_overpriced.toml`). Sample: 12,000
new ordinary markets from `pm_universe` (none from stage 1); 8,096 with prices, 4,110 snapshots in range, 3,405 events.
Not investment advice.

| price at close − 1 day | n | events | mean price | won | gap (c) | one-sided p |
|---|---|---|---|---|---|---|
| **0.15-0.70 pooled** | 4,110 | 3,405 | 0.418 | 0.375 | **−4.3** | 3e-8 |
| 0.15-0.30 | 1,057 | 966 | 0.232 | 0.230 | −0.2 | 0.43 |
| 0.30-0.50 | 1,532 | 1,346 | 0.422 | 0.363 | −5.9 | 1e-5 |
| 0.50-0.70 | 1,521 | 1,346 | 0.544 | 0.489 | −5.5 | 2e-5 |

Discovery-era markets −4.5 c, confirmation-era −4.2 c. Snapshots with a price change in the last 72 hours −3.6 c;
stale ones −11.0 c (a stale last trade is not a tradable price).

**Verdict by the registered rule:** relationship **valid** (gap < 0, p < 0.05; the 0.15-0.30 sub-bin is −0.2 c, i.e.
negative but flat). **Not a tradable candidate** under the registered 8 c round-trip threshold.

**Live order books (24 Dec 2026, 357 open ordinary markets closing within 3 days, first outcome 0.15-0.70):** median
bid-ask spread 3 c (p75 9 c, mean 8 c); markets under $10k volume: median spread 3 c, median depth within 2 c of the
best bid ≈ $480. Holding to resolution crosses the spread once, so the realistic entry cost is about half the spread
(~1.5 c median) plus any category fee, not 8 c. That cost model was not the registered one: a stage-2 strategy has to
be registered with it and checked forward on live books before anything is believed.
