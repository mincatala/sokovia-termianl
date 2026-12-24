# Edge board · 21 · Red team: biases in a volatility traffic light (24 Dec 2026)

Role: red team (brief items 4 and 5). Tools used: inversion, falsifiability, bias check, outside view. Not investment advice.

**Prior (outside view, a guess):** maybe 5 % that a three-state vol light beats plain VIX-based sizing out of sample, net of costs. 23 rejections, 12 of them short-vol (H27-H38), point at the ideas, not at the gate. The curve-inversion placebo (p 0.047) is the only clue worth keeping.

## 1. Omitted variables (things that drive both the state and the next return)
| Confounder | Why it fools us | Control or design | Test that catches it |
|---|---|---|---|
| Market trend (SPY drawdown, 200-day MA, last 21-day return) | VIX is mostly a function of recent SPY falls (the leverage effect), so "high vol" may just mean "falling market" | Add SPY trend and realised vol (HAR) as regressors | State coefficient shrinks by more than half → the light is trend, not vol |
| Rates (real 10y, 2y changes) | Drive gold and, as in 2022, equity vol together | DFII10 change, 2y change | Gold's amber coefficient stable with and without these |
| Dollar (UUP, broad dollar) | Moves gold and risk appetite together | Dollar return as a regressor | Same stability check |
| Gold's 2024-26 rally | Gold rose in every state; "amber → gold" can be pure drift | Gold's return in amber **minus** its unconditional return; equal-exposure gold benchmark | Drop 2024-26; the gap must keep its sign |
| SVXY leverage cut, 27 Feb 2018 (−1x to −0.5x) | Pooling joins two products with different premium and tail | Divide returns by leverage, or use a synthetic −1x series built from VIXY daily returns | Add a post-2018 dummy and its interaction with the state; it must be insignificant |
| ETP fees and roll decay | Long-VIX roll losses (VIXY −50 %/yr) turn positive when the curve inverts. That is known in advance from the curve and priced: carry, not a forecast | Split the ETP return into spot-VIX change plus roll; put the VIX/VIX3M slope in as its own regressor | The state adds nothing once the slope is in → it is carry |
| Heteroskedasticity | Lower variance in green makes the Sharpe look better without any change in the mean | Regress return/variance, not only return | See kill criteria |

## 2. Look-ahead
* **16:15 vs 16:00.** ^VIX and ^VIX3M close 15 minutes after SVXY. A signal from today's index close traded at today's SVXY close uses information you did not have. (The user's script does exactly this.) Design: signal at t, trade at the t+1 close (or open). Test: compare lag 0 with lag 1. If more than a third of the edge disappears, it was look-ahead.
* **Full-sample quantiles.** A 60/37/2.65 split taken from the whole sample uses future data. Use expanding percentiles only.
* **Revised or fitted inputs.** CFNAI and HMM states fitted on the full sample are revised or smoothed. Use first prints and filtered (not smoothed) probabilities.
* **Stops in a daily backtest** (like the user's −7 % cap) assume fills that never happened.

## 3. Survivorship
* XIV (−1x) ended on 6 Feb 2018 at −96 %. SVXY survived and then changed its product. Old VXX and VXZ notes matured in 2019 and are missing from our data, so VXZ starts in 2018.
* The vendor shows the video that worked. Thousands of vol "systems" that failed are never shown.
* Design: run on a synthetic −1x series from VIXY (2011+) with an XIV-style stop-out at −80 %, and score the stop-out as −100 %. A rule that would have killed XIV fails.

## 4. Threshold fitting
"2.65 %" is too exact to be a prior. It is a cut that catches known crashes. Design: fix the cuts before seeing data, from economic anchors: VIX/VIX3M = 1, and the expanding 60th/97th percentile of VIX. Test: a sensitivity map (±10 percentile points on every cut) should fall off smoothly. Placebo: block-shuffled state labels that keep the same persistence and share of days; require p ≤ 0.05.

## 5. Data snooping
The light descends from H27-H38, the user's re-entry rule and the video. Register it under the **parent id** (gate fix 1a), with at most 4 configs, DSR counted over all 221+ trials, and BH-FDR across the short-vol family. Do not show any whole-sample table before the holdout.

## 6. Few crashes
Since 2011, VIX above about 40 happened in roughly 6-7 independent episodes: Aug 2011, Aug 2015, Feb 2018, Mar 2020, Aug 2024, Apr 2025, plus the Brexit gap (counting rule is a guess). Only 4 fall in VXZ's span. Red days (2.65 % ≈ 100 days) are about 6 effective observations, so no significance is possible. Test: leave-one-crisis-out. If any single episode carries more than 50 % of the excess return, or removing one flips its sign, it is an anecdote. Run subperiods discovery ≤ 2018, confirmation 2019+; signs must match.

## 7. Overnight gaps
The worst SVXY losses were gaps (−84 %, −22 %, −21 %), and 12 of the 20 worst days were jumps from calm, which is green-light territory. Test: the worst close-to-open move and the worst 1-day loss **in the green state**, with any stop filled at the next open. If green's worst day is about the same as unconditional SVXY's, the light does not protect the tail. Then max drawdown is a fact about luck in the sample, not about the rule.

## Kill criteria (fixed now): any one means "sizing, not predictability"
1. Next-day or next-week SVXY return (leverage-normalised, HAC t) in amber/red is not significantly below green, or return per unit of variance is equal across states.
2. Out of sample, the light does not beat VIX vol-targeting (H33-style) at the same average exposure and volatility by bootstrap p ≤ 0.05.
3. The state coefficient falls by more than 50 % once SPY trend and realised vol are added, or loses significance once the VIX/VIX3M slope is added.
4. The gold leg's excess over unconditional gold is insignificant after rates and dollar, or changes sign without 2024-26.
5. The VXZ leg's sign flips under leave-one-crisis-out.
6. Signs differ between ≤ 2018 and 2019+, or lag 1 removes more than a third of the edge.
7. Block-shuffled placebo p > 0.05.
