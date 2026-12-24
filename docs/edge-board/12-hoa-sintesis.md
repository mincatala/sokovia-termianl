# Edge board · 12 · What the House of Arbitrage library adds (24 Dec 2026)

Three thinking-only members read the two libraries the owner uploaded (`11-hoa-options.md`, `11-hoa-macro.md`,
`11-hoa-strategy.md`). No data touched, no trial spent. Not investment advice.

## The library against our results
* **Agrees with us:** retail has no speed or information edge, only structural ones (small size, no mandate, horizon).
  Dealer gamma sets the *size* of moves (our H4). Prices move on the surprise, not the level (H3). Fed funds futures are the best Fed gauge (H15).
* **Our gate says it is wrong for us:** GEX predicts *direction* (H4, H22), drift after releases over days (H3),
  curve inversion → recession beats the base rate (v49), trend/carry as stand-alone returns (H5-H9, H18).
* **Weaker than our process:** its Sharpe tables are gross, from the publication period, with no decay haircut; a
  50-trade sample (t ≈ 1); no placebo or exposure-matched benchmark. **Stronger than ours in four places we should copy:**
  cost stress at 2×, a stress replay in every finding, regime-conditional reports, and drawdown/CVaR metrics.
* It contradicts itself on charm before OpEx (buy vs sell); the arithmetic says dealers buy. It says nothing on DIX and its dark-pool note argues against "dark-pool buying is bullish".

## Best ideas grounded in the library (one config each, close to close only, never a cash-index open)
| # | Idea | Library source | Prior (guess) | Kind |
|---|---|---|---|---|
| 1 | **HAR + VIX + GEX (residualised on VIX) forecasts SPY variance better than HAR + VIX** (QLIKE, DM) | Aggregate Exposures, Realized Vol | 30 % | forecast, no trading trial |
| 2 | **Wider moves in the 5 sessions after monthly OpEx**, more when GEX was high before it | Pin Risk & Expiration, Charm | 35 % fact / 10 % useful | calendar term for #1 |
| 3 | **VIX-gated 5-day reversal:** long SPY 5 days when its 5-day return < 0 and VIX > 20 (merged with shortlist #3, vol-target selling) | Strategy Taxonomy, Profitability in Futures | 12 % | trade (crash beta) |
| 4 | **VIX curve backwardation:** VIX above VIX3M → long SPY 10 days, 2008+ | Guide to Volatility | 10 % | trade (crash beta) |
| 5 | **Variance premium sold only when GEX is high** vs an unconditional seller (VIX² − realised) | Variance Swaps, GEX guide | 15 % | risk premium |
| 6 | **Funding stress (SOFR − IORB ex month-ends) and 4-state curve regime** as inputs to #1 | Repo, Yield Curve | 15 % each | forecast inputs |
| 7 | **Crack-spread mean reversion** (3-2-1 on EIA C1, seasonally adjusted, 2006-2024) | Profitability in Commodities | 8 % | trade |
| 8 | **Claims spike → defensive over cyclical sectors 60 days** | Business Cycles, Calendar Playbook | 5 % | trade |

Checks for all: SqueezeMetrics published ~2017, so GEX/DIX before that is a vendor backcast and every test must hold on 2018+ alone;
3 and 4 are correlated "buy the stress" bets, so book them in one family and size any pass from the stress replay.
Data to fetch (free, FRED): VIXCLS, VXVCLS (VIX3M), SOFR, IORB, DTB3.

## Recommended next step
**#1 + #2 + #6 as one forecasting test** (no trading trials; it is the board's main line, now with the library's
mechanisms), then **#3 + #4 as one trade family**. Add the library's 2× cost stress and stress replay to every finding.
