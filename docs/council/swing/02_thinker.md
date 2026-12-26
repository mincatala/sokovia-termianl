# Swing council · 02 · Thinker

Thinking only: no data touched, no trial spent. [G] = guess, [L] = literature from memory, not re-checked. Not investment advice.

## Thesis
The holding period is not the edge. Swing trading removes Pau's worst handicap, which is speed, but it adds no edge by itself. Any edge has to come from **who is forced to trade at that horizon**. For one person with a five- or six-figure account, that means single US stocks too small for institutions, traded around events. The 111 rejections tested almost none of this. Test it in one place for one year, with a stop date. Whether it can pay a living is a capital question, and no backtest answers it.

## 1. First principles: who pays a swing trader
Over 2-20 days, four groups pay:
* **(a) Behavioural:** investors who under-react to news, i.e. the drift after earnings (PEAD).
* **(b) Structural, capacity:** funds that cannot build a position in a $1bn stock in one day, so the price moves over days.
* **(c) Structural, mandate:** index funds and other mandates that must sell index deletions, spin-offs and December tax losers whatever the price.
* **(d) Risk bearing:** whoever pays to shed gap risk and momentum-crash risk. That is a premium, not skill.

Nobody faster takes (b) or (c) because the dollars are too small for a fund. That smallness is why they fit one person.

| Class | Pau 0-5 [G] | Why |
|---|---|---|
| Information | 0 | No private data |
| Processing | 2 | Python and Claude agents can read filings of small caps no analyst covers |
| Behavioural | 2 | No boss, no benchmark, a pre-registration habit. It only counts if he is less biased than the payer, and retail is usually the payer |
| Structural constraint | **3** | Best class: no mandate, no capacity limit below ~€1m, can hold what funds must sell. PRIIPs blocks US ETFs, not single stocks |
| Risk bearing | 2 | Can carry gap risk, but that earns a premium, not alpha |
| Cost/speed | 1 | Cheap broker, slowest player. Swing makes this matter less; it does not make it an advantage |
| Liquidity provision | 1 | Professionals win at quoting (H17, HB1). Absorbing forced selling over several days is (c) |

**What a living needs.** €30k net at about 21 % Spanish savings tax [approx.] is about €38k gross.

| Net return a year | Capital needed |
|---|---|
| 10 % | ~€380k |
| 20 % (exceptional) | ~€190k |
| 76 % | €50k |

At a Sharpe of 1, about one year in six loses money; at 0.5, one in three. Capital and a cash buffer decide whether it is a living before the edge does.

## 2. Inversion: how to make sure we never find a swing edge (✓ = we already do it)
1. ✓ Look only where the biggest players look: SPY, TLT, BTC, macro releases. That is most of the 111.
2. ✓ Use signals everyone has: moving averages, RSI, VIX, COT, the yield curve.
3. ✓ Keep so many fronts open that none gets depth: ten open PRs, three oil books, Polymarket, the consensus rounds.
4. ✓ (partly) Spend the trial budget on variants until the DSR cannot be passed. HB8, HB49, H28 and HB12 failed on the DSR alone (0.88 to 0.949).
5. ✓ Never trade forward, so there are no real fills or costs: the signal register is empty.
6. ✓ Build tools before a method. The terminal is a macro tool at v62. Its Charts show Hyperliquid only, and it has no stock scanner and no earnings calendar.
7. ✗ Judge a discretionary method from memory. Not done yet, and it must not start.

## 3. Pre-mortem: it is 2028 and "swing for a living" failed
| Reason [G] | P | Early warning |
|---|---|---|
| Capital too small for the income target, so he oversizes or uses leverage, then blows up or quits | 35 % | Needs > 25 %/yr; risk per trade > 1 %; perps used for size |
| No edge: public setups with expectancy ≈ 0, hidden for a while by a hot streak | 30 % | Interval for mean R still includes 0 after 100 trades; top 5 trades > half the profit |
| Market drift mistaken for skill: a long-only book in a 2027 rally, then a bear market | 15 % | Returns track the Russell; expectancy ≈ 0 after removing the index move (beta-adjusted) |
| Scattered effort: the journal never reaches 150 trades | 15 % | < 30 trades by 31 Mar 2027; new screens still shipping |
| Needing the income breaks the rules | 5 % | Plans edited after entry; stops moved |

## 4. Outside view and Bayesian update
**Outside view.** Prior that a single retail swing trader nets ≥ €30k a year after tax for three years: **about 1-2 %** [G]. Anchors: active households trail the market by about 6 points a year (Barber-Odean); 97 % of persistent day traders lose money (Chague et al.) [L]. Honest testing removes the usual way retail loses (self-deception, overtrading), so I multiply by 2-3: **3-5 % by end 2028** [G]. Most of the value is in stopping early and cheaply.

**Bayesian reading of 111 rejections.** At a Sharpe of 0.3-0.5 the gate catches a real edge only 5-15 % of the time (board 5), so each rejection barely moves a small-edge prior (likelihood ratio about 0.93). What the rejections do show:
* Big edges (Sharpe ≥ 1) in public, liquid, slow data are now under 2 % likely.
* Gross effects exist, but costs take them (H30, HB62, intraday ETFs).
* The consensus and Polymarket forecast better than we do.

They say nothing about single stocks, which were never tested. The near misses cluster in **forced flows over 1-5 days**: month-end, the FOMC window, the Nikkei dividend. The logic of looking for a forced payer works; the liquid instruments are just efficient.

**Breadth is power.** One instrument gives about 25 independent swing bets a year, so seeing a Sharpe of 0.5 takes (2/0.5)² = 16 years. A stock event study has thousands of events, so it is where the gate can see a small edge. A pass is still not income: the one pass, HB13, lost about €1,134 in 2026.

**What would move me:**
* D1 passes in both halves: about 10 %.
* A 150-trade journal with t ≥ 2 that beats its mechanical shadow (§9): about 20 %, still limited by capital.
* D1 and D2 both fail: about 1 %, and the stop comes early.

## 5. Steelman, then red team
**Steelman.** Over 5-20 days, a 10-20 bp round trip is small against a 4-8 % move. The cost problem that killed H30, HB1 and HB62 shrinks about 10×. Drifts caused by capacity limits live at exactly this horizon: PEAD runs about 60 days (Bernard-Thomas [L]). One decision a day after the 22:00 Madrid close fits a life. The public swing traders Pau wants to copy (e.g. Minervini, Kullamägi) share one core, and it is momentum plus earnings drift, both documented and both with a payer:
* strong relative strength;
* a fresh catalyst gap;
* small fixed risk per trade;
* few winners, but big ones.

**Red team.**
* "Most edge is in swing" is the retail-education story, and those traders survived out of a huge crowd.
* PEAD has largely left large caps. It survives in small caps, where costs and data mining are worst (Hou-Xue-Zhang; Martineau 2022 [L]).
* Our ETF swing tests failed: H7, H8, HB11, HB28, HB31-33.
* Gaps are the whole tail risk.

**Verdict:** swing is a fine horizon to stand on. Any edge comes from *what* is traded.

## 6. Second-order effects
* At Pau's size nobody reacts to his trades. Others erode the edge: anomalies lose about half after they are published [L].
* Putting the method in the newsletter would speed that up and turn it into a recommendation.
* Spain defers losses on shares bought back within two months [approx.]. That hurts a trader who keeps re-entering the same names.
* Success brings two dangers: leverage, and quitting income too early.

## 7. Falsifiability: three directions, kill criteria fixed now
| | D1 Earnings-gap drift | D2 Forced selling | D3 Frozen-plan journal |
|---|---|---|---|
| Payer | Under-reaction, and funds that need days to build positions | Index funds and mandates that must sell deletions, spin-offs, December tax losers | As D1, plus the momentum premium. Also tests whether Pau's eye adds value |
| € if true [G] | +0.1-0.2 R per trade, 100-150 trades a year at 0.5 % risk → 5-15 %/yr, €2.5-7.5k on €50k | 30-80 events a year at +1-2 % each → €1-4k on €50k | As D1 |
| Question (≤ 4 configs, registered first) | US stocks $300m-$10bn, point in time, delisted names included. After an earnings gap ≥ k % on ≥ 2× volume, does holding from the next open for 20 days beat the index (beta-adjusted) by more than cost + 50 bp, in both 2005-14 and 2015-24? | Same universe: S&P 400/600 and Russell deletions, and spin-offs. Buy the close of the effective day and hold 20 days. Does it beat cost in both halves? | ≤ 3 setups, plan frozen before each trade (§9) |
| Kill | Excess ≤ cost in either half, or all of the profit is below $300m | Same | §9 |
| Answer by | 31 Mar 2027. Needs survivorship-free data with earnings dates, ~€300-700/yr [G] | 31 Mar 2027 | ~150 trades, by 31 Dec 2027 |

D1 decides whether D3 continues: with no drift in the universe, the D3 setups have no payer.

## 8. Stop doing
* **No new hypotheses** in macro, rates, FX, crypto majors, vol ETPs, ETFs, Polymarket or oil.
* **Re-tests already registered run as calendar items only**, with no new work: HB49/HB50 on the 2027 FOMC meetings, HB20 in March and September, HB47 in July, HB8/H19/H28 on 2027 data.
* **Oil bot:** freeze the code. The three paper books keep logging until 30 Jun 2027, then they are archived. No Sentinel, no AIS, no new variants.
* **Closed:** Polymarket (H42-48, niche, E3), Hyperliquid wallets, BTC intraday, the consensus rounds (settled), Nomura positioning, Commodities & FX, the EdgeLab neural nets.
* **Terminal:** feature freeze. Merge or close PRs 28-37 within two weeks. The only additions allowed are an earnings calendar, a scanner and the journal, routed through terminal-organizer. Use IBKR for stock charts.

## 9. Testing a discretionary process honestly
1. **Playbook:** up to 3 setups written in words with example charts, plus the universe, the risk per trade, entry, stop, exit and maximum hold. Frozen; any change starts a new version with its count reset.
2. **Before each entry**, hash-chain the plan (reuse the `signals`/`scn` chain): ticker, setup, trigger, stop, exit, size, time. Also log every scanner candidate he passes on, with the reason.
3. **Mechanical shadow:** a paper book takes the same setups on every candidate. Journal minus shadow is what the eye is worth. If that is about zero, the method is mechanical and goes to the gate as a backtest.
4. **Score:** R net of IBKR costs plus one tick of slippage, beta-adjusted.
5. **Sample:** the spread of R is about 1.5-2 [G], so finding +0.3 R at t = 2 takes about 140-200 trades. Interim looks at 50 and 100 trades.
6. **Kill:** mean R ≤ 0 at 100 trades, or a drawdown worse than 15 R.
7. **Pass at ≥ 150 trades:** one-sided t ≥ 2; positive in both halves; beta-adjusted mean > 0; top 5 trades < 50 % of total R; journal ≥ shadow. Then six months with small real money before any decision about income.

**Over-skepticism check.** The current gate cannot pass a method like this. Its DSR counts every trial in the registry, and PBO needs several configs to compare. This forward rule is honest because data that arrives after the setups are frozen cannot be mined. D1 and D2 keep the full gate: thousands of events can clear the global DSR if the effect is real.

## 10. Bias check
* **Sunk cost:** the macro terminal changes no swing decision unless it is shown to.
* **Narrative:** "swing is where most edge is".
* **Survivorship:** the famous traders are the ones who lasted.
* **Premium confused with skill:** long-only drift.

## 11. Stop date
* **31 Mar 2027:** D1 and D2 answered.
* **30 Sep 2027:** journal interim, ≥ 100 trades.
* **31 Dec 2027:** if nothing has passed, **stop the search for a trading living**. From then on, markets are for investing, and the terminal and newsletter are the product.

No income source is given up before a pass plus six months with real money.

Not investment advice.
