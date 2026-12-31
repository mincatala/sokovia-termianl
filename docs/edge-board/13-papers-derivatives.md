# Edge board · 13 · What the sell-side derivatives desks actually run (24 Dec 2026)

Read-only pass over nine papers in the shared Drive "Papers" folder (nothing written there). Thinking only: no data touched, no trial spent. Not investment advice.

**Read:** BofA *Global Equity Volatility Insights: Lessons from 2026 to remember for 2027* (14 Dec) · BofA *Global Equity Derivatives & Strategy Outlook 2027: Attention is all you have* (25 Nov) · BofA *GEVI: BTDD = buy the dispersion dip* (22 Sep) · BofA *Quantamental Insights: Macro risks, micro opportunities* (8 Dec) · JPM *US Equity Derivatives Strategy: Buying the Calm Before the Ballot* (28 Sep) · JPM *Delta-One Flows & Positioning* (19 Oct) · GS *Eq Positioning and Key Levels* (26 Oct) · GS *Prime HFs Update: broad-based de-grossing* (23 Oct) · UBS CIO *Structured strategies to navigate volatility in 2027* (19 Nov). I read all the text. Charts reached me only as scrambled axis labels, so I left out every number I could not read in the body text.

## 1 · Overall picture
* **Almost nothing here is a systematic rule with stats.** Most of it is discretionary trade ideas (call spreads, dual digitals, vol-swap dispersion baskets). They are marked to their own trade log, and most entries say "Trade expired" at zero.
* **"BTDD" is not buy-the-dip.** It means *buy the dispersion dip*: long single-stock vol against short index vol after single-stock vol dropped about 5 points from its June peak. It needs implied vols for single stocks.
* **The only stats disclosed come from in-sample, gross backtests.** All but one carry no costs; the exception is BofA's China CSI-vs-A50 trade, which assumes 2 vol points of bid/offer. The papers show:
  * SkeU + grind-lower + short TY puts: **+100 bp a year on SPTR, Sharpe +16 %, 5 % CVaR −22 %, 2012–2026**. The weights (41/41/8) come from a CVaR minimisation over that same sample.
  * Micron strangles weighted by BRI: Jan 2025 to Nov 2026, one stock.
  * "Bubble-watch" themes: about 3× as likely to reach BRI 0.8 within 3 months. The universe is 54 themes picked *today* for "high attention potential", so it is survivorship by design.
* **BofA itself says flows are "icing on the cake, not the cake".** Its Outlook's own view: levered ETFs, CTAs, QIS and gamma "are often short-lived". That fits our H4/H22 result: gamma sets how big moves are, not which way they go.
* **Proprietary inputs:**
  * the BRI formula: four moments (returns, vol, momentum, fragility), weights not disclosed;
  * the GS prime-book leverage and flows, and the GS CTA pivots;
  * the JPM futures net flows, signed bid/ask trade by trade;
  * the JPM vol-target model;
  * the BofA financing spread;
  * single-stock vol surfaces and autocallable issuance (SPi).
* **Publication timing:** every number in these papers is a snapshot of the week. None comes with a point-in-time history we could check.

## 2 · Strategies, one by one

| # | Strategy (paper) | Rule as disclosed | Evidence shown | Data needed | Free daily replication? |
|---|---|---|---|---|---|
| a | **SkeU tail hedge** (Outlook, Lessons) | Each month, 3-month SPX put ratio, −25-delta / +5-delta, delta-hedged; 5-delta leg skew-adjusted and sized for zero premium | Chart 2008–2026 only; YTD −0.5 % | SPX option surface | **No** (skew and deep-OTM wings can't be rebuilt from VIX) |
| b | **Grind-lower hedge** (Outlook, Lessons) | Long 1-week 40-delta SPX put, short 3× 1-week 10-delta puts, delta-hedged at the close | Works in Q4 '18, '22, '26; "punitive long-run cost" | Weekly SPX options | **No** |
| c | **Short TY put VRP as funding** (Outlook, Lessons) | Sell 1-month 20-delta TY puts, delta-hedged daily, vol-scaled | Positive carry 2012–2026, hurt in 2022 | TY options | **No** |
| d | **Dispersion / BTDD** (BTDD, JPM US Eq Deriv) | Vega-neutral long single-stock vol vs short SPX vol when the entry falls back; JPM backtests "realized spread at current entry" | Charts only | Implied vols of single stocks | **No**. Realised dispersion of sector ETFs is a description, not a trade |
| e | **BRI-weighted long vol** (Lessons, Outlook) | Overweight long-vol positions when BRI > 0.8 and above its 21-day average; underweight when BRI > 0.8 and below it | MU only, 2025–26, no costs | BRI (proprietary) + options | **No** (the formula is hidden; a price clone would be our own invention) |
| f | **Fragility count** (Outlook, Exh. 65) | Event = \|1-day return / trailing 21-day vol\| > 3; count events across stocks | Descriptive: tech near record | Daily closes | **Yes**: 46 ETFs, close to close |
| g | **Boom → bust size** (Outlook, Lessons) | Max draw-up minus max drawdown in the year before a peak predicts the drawdown after it | About 10–15 peaks in 100 years | Index closes | Data yes, **statistics no** (n too small) |
| h | **Month/quarter-end rebalancing** (JPM US Eq Deriv) | Fixed-weight portfolios sell the month-to-date winner (stocks or bonds) into month end; monthly rebalancers matter more than quarterly ones; "~100 bp equity underperformance vs bonds" | Model claim, no stats | SPY, IEF/TLT closes | **Yes** (= shortlist #5) |
| i | **Option-expiry momentum reverses into month end** (JPM US Eq Deriv) | Momentum in OpEx week reverts after expiry | Stated, no stats | SPY closes + calendar | **Yes** (close to board-12 #2) |
| j | **CTA signal** (JPM Delta-One, disclosed exactly) | 7 signals (1/3/6/12-month momentum; 50/100/200-day MA), each −1/0/+1; net score; "1w chg" = the score if prices stay flat | Positioning estimate, no PnL | Futures or SPY closes | **Yes**. As a return source it is H7 (rejected); only the *flip event* is new |
| k | **Vol-target de-levering** (JPM US Eq Deriv) | Exposure ∝ target / realised vol; percentile of model exposure | None | SPY closes | **Yes** (= shortlist #3) |
| l | **Levered/inverse ETF rebalancing** (Outlook, Delta-One, Lessons) | Rebalance at the close = AUM·L(L−1)·r, always with the day's move; on its largest move days the NDX need, scaled by volume, is 5× the SPX one | 5 up and 5 down days, 3 years | Daily AUM of TQQQ/SQQQ/SSO/UPRO… | **Partly**: Yahoo has no shares outstanding, and the effect sits in the last 30 minutes |
| m | **Prime-book de-grossing** (GS Prime, GS Positioning) | No rule. Descriptive: net leverage at the 3rd percentile of 1 year with gross at the 79th; 7 of 8 sessions de-grossed; long sales 3.4 : 1 | None | GS prime book | **No**. The free cousin (CFTC TFF leveraged funds) is H6, rejected |
| n | **Buyback blackout** (GS Positioning) | Share of the S&P in an open window (blackout lifts ~2 days after earnings); 84 % of execution is 10b5-1 | None | Earnings dates | Weak calendar proxy only |
| o | **Put-write, collars, reverse convertibles** (UBS, Lessons §11) | Retail payoffs; income products now > 50 % of ELN issuance, ~$250 bn in income ETFs → steady supply of long-dated vega | None | Cboe PUT/BXM/CLL indices | **One free download, if Cboe answers** (the engine already gets 403s from Cboe) |
| p | **QIS conditioning** (Quantamental) | FX carry has betas to S&P and US yields; commodity congestion, carry and curve momentum are macro-insensitive | Information ratios over several windows | QIS indices | Out of scope (FX carry = H9, rejected) |

Not in any of the nine papers: rules for 0DTE, OpEx gamma pin levels, VIX-term-structure sizing. GS shows "gamma at spot" as a chart only, with no rule.

## 3 · Pre-registrable hypotheses
They all trade close to close on SPY/ETF closes, with costs of 2 bp a side, and none uses a cash-index open. Each has one config, a placebo and a kill rule. Gate as in `docs/RESEARCH.md`. **Priors are guesses.**

**H23 · Month-end rebalance, JPM version.** *Merge with shortlist #5 to save a trial.*
* Signal: on business day −4 of each month, gap = month-to-date return of SPY − month-to-date return of IEF (both ~60/40 rebalancers).
* If |gap| is above its trailing 36-month 80th percentile, trade against it: short the winner, long the loser, beta-matched by trailing 60-day vol, from the close of day −4 to the close of the last day.
* Period 2007+. Placebo: the same rule at mid-month.
* **Kill:** OOS net Sharpe < 0.2, wrong sign in 2 of 3 subperiods, or fewer than 60 trades. Prior 12–15 %.

**H24 · Fragility breadth → realised vol** (forecast, not a trade).
* F = number of the 46 ETFs with |r / σ21| > 3 over the last 5 days.
* Test whether adding F to HAR + VIX lowers the QLIKE of SPY's 5-day forward realised variance (Diebold-Mariano, expanding window, 2011+).
* It belongs in the board-12 #1 forecast model; it costs no trading trial.
* **Kill:** DM p > 0.05 or a sign flip across halves. Prior 25 %.

**H25 · CTA flip shock.**
* Event: the JPM 7-signal score on SPY falls by ≥ 3 points within 5 days and ends at ≤ 0 (forced trend selling).
* Trade: long SPY for 10 days from the next close; the mechanism is overshoot then reversal, as in H4/H22.
* Placebo: the same price path without crossing an MA.
* **Kill:** OOS net Sharpe < 0.2, or fewer than 40 events since 1999. Prior 8 %. Merge with the board-12 #3 VIX-gated reversal if the events overlap more than 50 %.

**H26 · Put-write premium, gated** (only if Cboe PUT/SPXTR history downloads).
* Hold PUT instead of SPY in months when VIX/VXV < 0.95 (contango), SPY otherwise.
* Benchmark: holding PUT all the time, at the same vol.
* **Kill:** no improvement in Sharpe and CVaR vs always-PUT, OOS 2008+. Prior 10 %. Overlaps board-12 #5: run only one of the two.

**Not proposed:** SkeU, grind-lower, dispersion, BRI, prime book, levered-ETF flow. Each needs option surfaces, intraday data or proprietary data. A synthetic rebuild (Black-Scholes on VIX, a home-made BRI) would test our own model, not the desks' strategy.

## 4 · Critical notes
* **Survivorship:**
  * BofA's theme universe and its "8 major bubbles" are picked with hindsight;
  * JPM's dispersion baskets are "optimized for carry, entry level and policy sensitivity" on today's names.
* **Overfitting:**
  * the overlay weights (41/41/8) are fitted on the same 2012–2026 sample that is then reported;
  * the rule is a 5 % CVaR minimisation under a 3 % tracking-error cap.
* **Gross returns:** the desks quote mid prices ("theoretical mids") and no costs. For delta-hedged weekly options, crossing the bid/offer alone could erase a 1 %-a-year edge.
* **Publication bias:** the trade logs show the ideas still running. Of the expired ones, most closed at zero and few are discussed.
* **Bottom line:** what the desks really monetise is clients' demand for hedges and income (vega supply from autocallables and income ETFs) and their own flow data. Neither is free. Our only open door is the forced, calendar-driven flows (h, k, j) and forecasts of volatility (f), which are close to the board-10/12 shortlist already. No new edge class shows up here.
