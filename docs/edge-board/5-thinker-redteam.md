# Edge board · 5 · Thinker 4: steelman, red team, falsifiability

24 Dec 2026. Thinking only: no data queried, no trials. Not investment advice.

## 1. Steelman (toolkit 6)
After 210 honest trials, the one thing our data reliably knows is **how big tomorrow's move will be**, not which way it goes
(GEX → range, rank corr −0.52; release days carry 2.4× the 2y variance). Risk forecasts have thousands of loss observations,
so a test settles in weeks without spending the DSR budget on Sharpe hunts. Better risk forecasts are worth money to anyone who
already holds risk: fewer forced sales, smaller drawdowns, steadier exposure. That benefit needs no counterparty to keep losing.
Fixing the gate first stops us fooling ourselves. Recording books now buys the only data nobody else is giving us for free.
On this view the plan is the one honest path left: keep the gate strict, change the question, and invest in time rather than trials.

## 2. Red team
**a. "Predict size" is mostly a commodity.** VIX *is* the market's 30-day size forecast, and HAR + VIX is the benchmark
practitioners use because it is hard to beat. GEX is free and widely watched, and SqueezeMetrics publishes it so that people
will use it. The −0.52 is a full-sample correlation. Net of yesterday's range it falls to −0.26, and net of VIX it is unknown, which is the
only number that matters. Vol-managed portfolios look good in-sample and often fail out of sample once you include costs and
realistic rebalancing (Cederburg et al. 2020). The board already concedes the payoff is about +0.1 Sharpe, below what 14 OOS years
can detect. A Spanish UCITS book adds rebalancing costs and, for ETFs, a taxable sale at each de-risking (only *fondos* get
tax-free switching). **First principles (toolkit 1): A names no loser.** It is a utility improvement for the holder, not edge.
That is fine, but it should be called that and priced in euros before anyone runs it.

**b. Infrastructure as avoidance (toolkit 9, sunk cost).** Three of the six steps are engineering: gate patches, a new recorder,
an engine SHA. Two directions (B, E) are deferred to 2027-28. No step says when the *programme* stops. Inversion (toolkit 2): the
surest way to fail is to keep building until the absence of edge stops being visible. The plan does that. It defers the
reckoning by 18 months and calls the delay "investing in time".

**c. Biased board.** All five seats were trading seats asked "where is the edge?". No seat could answer "nowhere, for us". With a
prior of perhaps **3-5 %** (a guess) that one retail researcher finds net tradable edge in free public data, 23 rejections by a
correctly strict gate are what we would expect if that prior is true. They lower the odds for the next public-data idea, not raise them.

**d. Pre-mortem, Dec 2027.** (1) A passes on QLIKE and loses after costs and tax, so it never changes a portfolio. (2) The recorder runs,
but the PC was off on half the release minutes and the book data is too thin to test B or E. (3) Owner time went into the engine
and the newsletter suffered.

**Alternatives the board never weighed, treated fairly:**
| Alternative | Strongest case | What proves it wrong |
|---|---|---|
| **Terminal/research as product** (the Sokovia newsletter) | The edge is distribution and synthesis, not trading. The terminal's real output is legible macro reading, and the gate log is rare honesty. | Readers do not grow or engage more when terminal-based content appears, compared with the owner's baseline posts. Claude may not post or create accounts, so the owner measures this himself. |
| **Discretionary judgement + frozen log** | Humans with good tools sometimes beat consensus on a few calls. The signal register already freezes forecasts with a hash chain. | After about 60 resolved probabilistic calls, the Brier score is no better than PM or consensus (H10/H11 suggest it will not be). |
| **Personal-finance edge** (costs, taxes, allocation) | It is certain, compounding and has no counterparty. Fees, FX spreads, tax drag and idle cash often cost 0.5-1.5 %/y, which beats a +0.1 Sharpe. | An audit finds the saving that can be identified is below 0.3 %/y. |
| **Harvest known premia cheaply (UCITS)** | H7/H18 cut drawdowns, and trend plus equity and term premia are paid for bearing risk. Cheap access, not skill, is the goal. | Nothing in research can prove it wrong, because it is an allocation choice, not edge. The risk is mistaking a premium for skill. It belongs to the owner's allocation, not the gate. |

Honest read: the last two probably beat A in euros per hour. The first is the owner's call.

## 3. Three falsifiable questions (toolkit 8), with kill criteria fixed now
1. **Is A worth running at all?** *Before any data:* compute on paper the break-even QLIKE gain at which a vol-targeted UCITS book
   beats its own rebalancing cost and tax. If break-even is above 10 %, A is cancelled without a trial. Otherwise run one config:
   HAR + VIX (full span) vs HAR + VIX + GEX z + DIX + calendar + regime.
   **Kill:** QLIKE gain < 3 %, *or* DM p > 0.05, *or* in the converted book the Sharpe gain is < 0.05 and max drawdown is not more than 10 % lower at equal mean exposure.
   **Time:** 1 day of thinking for the pre-check, 2-4 weeks for the test.
2. **Is the owner's terminal-aided judgement better than the market?** Freeze about 5 probabilistic calls a week (release buckets, FOMC, recession,
   S&P range) in the signal register before the event, scored by Brier against PM or consensus at the same timestamp.
   **Kill:** after 60 resolved calls, Brier skill ≤ 0 or its 90 % CI includes 0. Then stop every discretionary-edge claim. No money and no
   legal exposure. **Time:** 3-4 months.
3. **Does the programme have a stopping rule?** Fix it now: by **30 June 2027**, if no hypothesis has been promoted and Q1 failed, end alpha research.
   The terminal stays as a decision aid and a product. The recorder stays only if it costs under 1 hour a month to maintain.
   **Kill:** that date and condition, written into `RESEARCH.md` before any new test. **Time:** 6 months, decided by calendar, not by data.

## 4. Verdict: **amend**
* Keep **F**, but cap it at one week of work, and only (a) one id per family and (b) the single-rule PBO exemption.
* Demote **A** from "main line" to "one test behind a money pre-check" (Q1). Report its answer in euros, not Sharpe.
* Add **Q3's stop date** as step 0. Allow recorder additions only if they take under 1 day of engine work and have a fixed review date.
* Change the programme goal from "find alpha" to **"improve the owner's outcomes"**. Add Q2 (frozen judgement log) and an
  owner-run cost and tax audit. Frame the audit as measurement only, not advice. The newsletter question stays with the owner.
* Leave **D** behind the legal question, as the board says. Fund no new directional ideas.
