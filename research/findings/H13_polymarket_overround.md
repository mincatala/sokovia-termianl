# H13_polymarket_overround · The buckets of a Polymarket release market do not add up to 100 %

Run 2026-12-24T11:11:22+00:00 UTC · status **rejected** (holdout Sharpe nan <= 0)

Hypothesis: The Yes prices of a complete set of buckets must sum to 1. If at the decision they sum to less than 1 minus
costs, buying every Yes pays $1 for less; if they sum to more than 1 plus costs, buying every No pays n - 1 for less.
Tested with the last traded 12-hour price, which is not an executable quote, so a pass would still need order-book
checks.

Why someone pays for it: Separate order books per bucket (before neg-risk conversion) can drift apart; arbitrageurs may be absent in small markets.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 1.845163 |
| Return / vol (ann.) | 0.009056 / 0.004908 |
| Max drawdown | 0.0 |
| Newey-West t | 2.39066 |
| DSR (2 trials) | 0.999873 |
| PBO | 0.0 |
| Subperiod Sharpes | [2.108484, 1.734392, 2.732711] |
| Bootstrap p | 0.003996 |
| Placebo p | — |
| Holdout | {'sharpe_ann': None, 'T': 12, 'from': '2026-06-13 00:00:00'} |

Research sample ends 2026-06-13 00:00:00; best config on it: `cost0.01`. Configs tried this run: 2.

Sum of bucket prices per event at the decision: median 1.014, 10th-90th percentile 0.783-1.084.

$200 simulated over the whole sample (research + holdout):

| Config | Bets | Hit | Final $ | Max DD |
|---|---|---|---|---|
| `cost0.01` | 21 | 100% | 204 | 0% |
| `cost0.02` | 5 | 100% | 202 | 0% |

The table covers the holdout too, so the holdout is spent once read. No placebo for these rules (they have no signal series to shift); the other checks apply. Prices are the last traded 12-hour price, not an executable quote.

Live order-book check (24 Dec 2026, CLOB /book on the six open December events): the best Yes asks sum to 1.025-1.114 and the best No asks to n - 1 + 0.03..0.12, so there is no executable arbitrage. The research-stage pass comes from last traded prices sitting at the bid or the ask, i.e. the spread, not from a mispricing; the holdout (12 release days) is too short for the gate to score. Verdict: rejected.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.