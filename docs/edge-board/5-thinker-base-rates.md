# Edge board · 5 · Thinker 3: outside view, base rates, Bayesian updating

Thinking only: no data touched, no trial spent. **[L]** = from the literature (what I remember, not checked again here). **[G]** = my guess. Not investment advice.

## 1. Base rates (outside view)
| Reference class | Base rate | Source |
|---|---|---|
| Published equity anomalies after publication | Returns fall ~26 % out of sample and ~58 % after publication | [L] McLean & Pontiff 2016 |
| Published factors that survive a t > 3 hurdle | A large share of 316 factors are probably false at t ≈ 2 | [L] Harvey, Liu & Zhu 2016 |
| Anomalies that replicate | ~65 % of 452 fail at t > 1.96, ~82 % at t > 2.78 | [L] Hou, Xue & Zhang 2020 |
| Backtest Sharpe as a predictor of live Sharpe | R² < 0.025 across 888 strategies | [L] Wiecki et al. 2016 (Quantopian) |
| Taiwanese day traders who are profitable year after year, net | < 1 % | [L] Barber, Lee, Liu & Odean |
| Brazilian day traders who kept at it 300+ days | 97 % lost money; ~1 % earned more than the minimum wage | [L] Chague, De-Losso & Giovannetti 2019 |
| Active funds beating their benchmark over 10-15 years | ~10-15 % | [L] SPIVA |
| CTA / quant funds with real alpha after fees over 10 years | ~20-30 %, with index Sharpe ~0.3-0.5 | [G], roughly in line with [L] |
| Vol-managed portfolios beating out of sample | Mostly fail once costs and real-time weights are used | [L] Moreira & Muir 2017; Cederburg et al. 2020 |
| Beating HAR at forecasting volatility | Hard; gains are usually a few % of QLIKE | [L] Liu, Patton & Sheppard 2015 |
| Gamma hedging moving prices inside the day | Known and published | [L] Baltussen, Da, Lammers & Martens 2021 |

**Prior for one retail researcher** with public, slow data: **5-10 %** per idea for a real edge, and **~1-2 %** for one that is net of costs and stays big enough to pass a strict gate [G]. Edges on speed or liquidity provision are lower still against professionals (**≤ 5 %**). Risk premia are the exception: they are *likely* to exist (**60-80 %**) but they are pay for bearing risk, not skill.

## 2. Bayesian reading of the 23 rejections
Inputs:
* Prior that an idea has a true net Sharpe of about 0.3-0.5: π ≈ 0.10.
* The gate's power at that size, from the statistician's table (9-14 OOS years, N = 8): **~5-15 %**.
* False-pass rate of the gate: ≤ 0.05.

Each rejection has a likelihood ratio of about 0.9 / 0.97 ≈ **0.93**. The posterior per idea goes from 0.10 to **≈ 0.094**.

The 23 tests share families and data, so they count as about 8-10 independent tests. With that, the chance that at least one idea holds a *small* edge moves only from ~0.6 to ~0.55.

**For edges of Sharpe ~0.3-0.5, "nothing passes" tells us almost nothing.** The posterior is roughly 50/50 between (a) the ideas had no edge and (b) the gate could not see one. At our sample sizes the two cannot be told apart.

It is informative about **large** edges. At Sharpe ≥ 1 the power is 50-80 %, so each likelihood ratio is 0.2-0.5, and a public slow idea worth Sharpe ≥ 1 is now **< 2 %**.

Shrinking the near misses toward zero (prior sd 0.2): H7's 0.37 becomes about **0.13**, and H2's 0.55 becomes about **0.15**. Both are real-looking but economically empty.

The more informative evidence is not the rejections but the **direct comparisons with large N**:
* Polymarket was better calibrated than our forecasts (H10).
* The reversals in H17 and H21 were the spread.

Those findings carry strong likelihood ratios against "we forecast better than the market".

## 3. Priors by direction (usable edge net of costs within 18 months)
| Dir. | P(statistical pass) | P(usable net of cost, 18 m) | What it pays | Hours | Rough EV |
|---|---|---|---|---|---|
| **A** vol forecasting → sizing | 40-50 % | **~20 %** (as alpha ~3 %) | +0.05-0.15 Sharpe or a 15-30 % smaller drawdown; also a better Risk screen | ~80 | Highest per hour, and also useful if it fails |
| **D** funding / basis carry | 85 % (sample positive) | **~25 %** × legal access (~50 % [G]) → **~12 %** | 5-10 %/y on the capital put in, with a crash put attached | ~30 | Medium; risk premium, not skill |
| **B** maker after liquidations | 10 % | **~3 %** (test not before 2027-28) | Possibly large on a small book | 200+ | Low; option value only |
| **E** forward freezes | — | **~2 %** (confirmation takes 9-45 y; 2y follow-through ~5 % [L], since prices adjust within minutes per Fleming & Remolona 1999) | Kill switches | ~5 | Fine per hour because it is cheap |
| **C** Polymarket market making | 15-20 % economically (H17 shows the spread is earned) | **~2 %** after legality (~10 % [G]) | Small, with a legal tail | ~100 | Negative once the legal risk is counted |
| **F** fix the process | 95 % | n/a | Makes every later test honest | ~15 | Prerequisite |

Combined: P(at least one usable result in 18 months) ≈ **40 %**, but it is mostly risk reduction or a premium. P(true alpha) ≈ **5 %** [G].

## 4. Evidence that should move each prior most
* **A.**
  * Research-window DM p < 0.01 with a QLIKE gain ≥ 5 %, *and* a vol-target rule cutting max drawdown ≥ 25 % at equal mean exposure → up to **~50 %**.
  * HAR + VIX already captures it (GEX adds < 1 %) → down to **~5 %**.
  * Baltussen et al. means the GEX effect is known: expect its *incremental* value to be small.
* **D.**
  * Pau confirms legal access from Spain at a regulated EU venue → roughly **×2** (to ~25 %).
  * A tail loss in 2022 or on 10 Oct 2025 bigger than one year of carry → **halve** it.
  * Funding trending down since the spot ETFs → −30 %.
* **B.**
  * 30 days of L2 data showing a conservative mark-out (queue position simulated) ≥ +2 bp after maker fees → **~15 %**.
  * Professionals (the HLP vault or others) re-quoting within one tick in < 100 ms → **~1 %**.
* **E.**
  * The first 50 register events show 2y follow-through with t > 2 → **~8 %**. Otherwise nothing moves.
* **C.**
  * The legal answer dominates: "no" → **0**; "yes" → **~15 %**.

## 5. Bias check
* **Sunk cost:** the terminal exists, so there is a pull to find alpha *inside* it.
* **Narrative fallacy:** "true but not tradable" may simply mean "not tradable".
* **Premium vs skill:** D's Sharpe is a crash put.
* **Survivorship:** the literature base rates already include the winners. Ours are lower.

## 6. Allocation for the next 3 months
| Share | Work |
|---|---|
| **10 %** | F: gate fixes, then frozen |
| **45 %** | A: one pre-registered QLIKE/DM test, then one fixed sizing rule |
| **15 %** | Recorder additions: L2, trades, ctx fields, consensus archive (keeps B and E alive at no trial cost) |
| **15 %** | D: one config, *only after* the legal answer; if "no", this time moves to A |
| **5 %** | E: freeze H19 and H2 as kill switches, and pre-register the 2y test |
| **0 %** | C |
| **10 %** | Reserve: reading the literature before each test, and a pre-mortem |

**Kill rule for the quarter:** if A fails its own pre-registered bar, do not open new directional ideas. Accept that, for this setup, the terminal's value is **risk measurement and forecasting**, not alpha.
