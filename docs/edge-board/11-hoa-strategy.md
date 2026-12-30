# Edge board · 11 · What the House of Arbitrage library says about edge, audited (24 Dec 2026)

Thinking only: no data touched, no trial spent. Sources: the HoA Guides (Foundations, Futures & Indices, Stocks, Commodities,
Evaluating a Strategy, Risk for Small Accounts), Strategy Taxonomy, Backtesting Methodology, Regime Detection, Orderflow,
Adverse Selection, Bibliography. Priors are guesses. Not investment advice.

## 1. The library's taxonomy of edge
**First principles, its version:** retail loses the speed, information and model games for good. What is left is
*structural*: small size (niches funds cannot use), no mandate (being flat is allowed), freedom of horizon, specialisation, and discipline.
The order of work is: survive first, then cut costs, then look for edge. A realistic edge is +0.1 to +0.3 R per trade after costs.
**For US futures and indices it names:** (a) intraday trading conditioned on dealer-gamma regime; (b) session structure (opening range, overnight
drift); (c) disciplined trend and mean reversion; (d) drift after macro releases; (e) commodity curve and carry, seasonality, spreads.
Elsewhere it names reversal at 1 to 5 days with a VIX > 20 filter, pairs, the variance risk premium, event-driven trades and regime-aware sizing.

## 2. Each family against our 24 rejections
| Library family | Ours | Verdict |
|---|---|---|
| GEX-conditioned intraday | H4, H22 | **Library half wrong.** The range claim holds (H4, rank corr −0.52). The direction claim fails net of costs on SPY (H22 −0.39). Barbon-Buraschi, the paper it cites, shows a volatility effect, not a direction effect. |
| Session / overnight drift | none | **Untested.** It needs opens, and the brief excludes them (H22 lesson). |
| Time-series trend | H7, H18 | **Right, but not for us.** It cuts risk rather than adding return: OOS excess 0.37 against the library's 1.0 to 1.5. |
| Cross-sectional momentum | H8, H19 | **Wrong at ETF level** (−0.23). Crypto (0.45) has too short a history. |
| Short-term mean reversion | H17 only (PM) | **Untested on indices.** The PM "reversal" was the bid-ask spread, which the market maker earns. |
| Macro-event drift | H3 (rates, USD) | **Wrong for rates and FX** (no drift after the close). **Untested for equities.** |
| Commodity carry / positioning | H5, H6 | **Right, but too weak** (0.23, 0.18). |
| FX carry | H9 | **Wrong for us** (0.00). |
| VRP / short vol | none | **Untested.** It is a risk premium with a crash tail, not alpha. |
| Pairs / stat arb | none | **Untested.** The library itself says classical pairs have been arbitraged away. |
| Event-driven (M&A, spinoffs) | none | **Untested. Supports our Spanish OPA line** (`6-sintesis.md`). |
| Market making | H13, H17 show the MM wins | **Right, but HFT-only.** |

## 3. Audit
**Folklore and survivorship (bias check).**
* Every Sharpe table is gross and from the publication period: Lehmann reversal 1.5 to 2.5, TSMOM 1.2 (1985-2009), premium selling 1.0 to 1.5.
  It never applies a haircut for decay after publication. McLean-Pontiff measure about −26 % out of sample and −58 % after publication.
  The library's own pairs line and our H7 agree with that decay.
* "Trend and mean reversion both work on index futures with documented samples" comes with no citation, and our tests contradict it.
* **The library contradicts itself.** Its "realistic" example (+0.15 R, 1 % risk, 15 trades a month ≈ 27 %/yr, monthly σ ≈ 3.9 %)
  implies a Sharpe of about 2. A few lines later it calls a Sharpe near 1 "a career".
* "50+ trades" is too few. At 0.15 R per trade, t ≈ 1.06. Reaching t = 2 needs about 180 trades, and more once DSR is applied.
* "Discipline is relative edge" is a story. Discipline reduces losses; it takes nothing from a counterparty.
* Charm as the cause of the overnight drift is an explanation offered after the fact. The drift itself is documented (Boyarchenko-Larsen-Whelan).

**Where it matches or is weaker than our gate.** It shares walk-forward, a single-use holdout, DSR, PBO, net costs and a pre-committed kill rule.
It is weaker in four ways: a 20 % holdout with no family FDR, no placebo, the 50-trade sample, and **no exposure-matched benchmark**.
Without that benchmark, its "flat in bear regimes" advice would pass on lower volatility alone (our H18 trap).

**What it has that we lack, and how it changes testing:**
1. **A cost-stress line.** Report the net Sharpe again at 2× costs, and costs ×2 to 3 when VIX > 30. This decides daily-turnover ideas.
2. **Stress replay in every finding.** Report P&L in 2008, Aug 2011, Aug 2015, Feb 2018, Mar 2020 and 2022, reusing the 9 episodes from Brain › RISK.
   For any idea that buys stress, a pass only means "no blow-up yet".
3. **Regime-conditional reporting.** Report Sharpe by VIX tercile and HMM state, pre-registered and reported only, so it adds no forking paths.
   The library's claims are regime claims, and an average Sharpe hides them.
4. **A tail suite.** Add CVaR 95, Calmar, skew, and a bootstrap distribution of max drawdown at the intended size, next to the Sharpe.
5. **An execution rule.** With daily closes only, the signal at close t trades at close t+1. No same-close fills. Futures rolls on a fixed calendar.
None of these changes a threshold. Items 1, 2 and 4 are reporting. Item 5 removes optimism.

## 4. Six untested ideas the library supports (closes only, one config, fixed in TOML first)
Expression: CME micros (MES, MCL). Benchmark for timing ideas: exposure-matched hold. Common kill rule, on top of the gate: OOS net < 0.2,
wrong sign in 2 of 3 subperiods, < 30 independent episodes, or loss > 2× the hold in the worst stress episode.

**I1 · Reversal on the index, VIX-gated.** *Source:* Mean Reversion (1-5 d reversal; "trade only when VIX > 20"); Informed vs Uninformed
(forced liquidation overshoots). *Mechanism:* liquidity provision to price-insensitive sellers (vol targeters, margin calls).
*Config:* if SPY's 5-day return < 0 and VIX close > 20, long the next 5 days; else flat. 1990+. *Prior:* 12 %.
*Kill:* the rule above, or no gain over the same rule without the VIX gate. **Merge with `10-shortlist.md` #3 under one id.**

**I2 · VIX curve backwardation.** *Source:* Volatility Arbitrage (VIX is normally in contango; inversion = insurance panic).
*Mechanism:* hedgers overpay at peak fear, and the holder of equity risk is paid when that fear fades. *Config:* VIXCLS > VXVCLS at the close →
long SPY for 10 days. 2008+, one free FRED download. *Prior:* 10 %. *Kill:* < 30 separate episodes, or the 2008 episode alone carries the result.

**I3 · Level of the variance premium.** *Source:* Vol Arb (VRP 2-5 %, "largest in equity indices"). *Mechanism:* risk bearing (a premium, not skill).
*Config:* long SPY for 21 days when VIX² − RV21² is above its expanding median, else cash. *Prior:* 8 %. *Kill:* rule above.
Same family as I1 and I2 (BH-FDR together).

**I4 · Crack-spread mean reversion.** *Source:* Commodities guide (intercommodity spreads, crack spread). *Mechanism:* hedging pressure
from refiners and marketers; refinery runs pull the margin back. *Config:* 3-2-1 crack from eia_futures C1 (WTI, RBOB, HO), 2006-2024.
z against the trailing 252 days after removing the calendar-month mean; enter at |z| > 2, exit at 0, stop at 4, 60-day cap. *Prior:* 8 %.
*Kill:* gross edge < 2× the cost of four legs.

**I5 · Small-cap vs large-cap spread (RTY/ES).** *Source:* Stat Arb (z-score pairs rule). *Mechanism:* temporary relative flow
(Russell reconstitution, rebalancing). *Config:* log(IWM) − β·log(SPY), β from the trailing 252 days; same 2/0/4 rule. *Prior:* 5 %
(the library itself says pairs are arbitraged away; the spread is probably not cointegrated). *Kill:* rule above.

**I6 · Equity drift after CPI and NFP.** *Source:* Futures guide ("trade the post-announcement drift, not the first minute").
*Mechanism:* claimed slow repricing. *Config:* the sign of SPY's close-to-close move on the release day → hold SPY in that direction for 5 days.
Registered as a **child of H3** (keeps its id). *Prior:* 4 %, because H3 found no drift in rates or FX. *Kill:* rule above.

(Regime-aware sizing with a 2-state HMM on SPY is the library's seventh idea. It is a risk tool and belongs to line A, not here.)

## 5. Outside view and second-order effects
These are published, slow ideas, so the base rate is low. P(at least one of the six passes) ≈ 1 − Π(1 − p) ≈ 39 %,
but I1, I2 and I3 are strongly correlated and all three are "buy stress" (crash beta). A realistic figure is about 25 %, part of which would be false passes.
If one works, it is a premium for providing liquidity in panics, so it will crash with the market in the next 2008.
Its size has to be set by the stress replay, not by the Sharpe. The cap of 4 new ids per quarter holds, so take **I1 (merged with #3) · I2 · I4** first.
