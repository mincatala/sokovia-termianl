# Edge board · 7 · Thinker · US forced flows (first principles)

Thinking only: no data touched, no trial spent. Not investment advice. Numbers marked *guess* are guesses.

## 0. The question (first principles)
In US markets and macro, a retail researcher cannot win on information or speed. What is left is a **structural
constraint**: someone who must trade **on a known date, whatever the price**, because a mandate, rule, benchmark
or calendar tells them to. That buyer pays a small concession every time. Our job is to stand on the other side
of that trade, and to check that faster players have not already taken it.
Execution from Spain: US ETFs are mostly blocked (no PRIIPs KID), so the practical tools are **CME micro futures**
(MES, MNQ, 2/10-year micro yields, ZT/ZF/ZN) through a broker like IBKR, and UCITS ETFs as a slower second choice.

## 1. The calendar of forced traders (Pau score 0-5)
| Flow | Who pays | Why they accept it | Known? decay | Data we have / free | Pau |
|---|---|---|---|---|---|
| **Treasury auction concession** (yields rise before auctions, fall back after; bigger when the auction is larger or dealers hold more) | Treasury (sells at a fixed size on a fixed date) and dealers who must bid | "regular and predictable" issuance is policy; dealers must take it | Lou-Yan-Zhang 2013; partly arbitraged by relative-value funds | `fred_daily` DGS2/5/10/30; auction dates, sizes and tails free from fiscaldata.treasury.gov (1979+) | **3** |
| **Month-end pension rebalancing** (after a big equity month, 60/40 funds sell stocks and buy bonds in the last days) | pensions, target-date funds, balanced funds | rule-based rebalancing bands in their policy | Harvey et al. 2024-25; bank desks publish estimates every quarter-end, so it is front-run | `yahoo_daily` ^GSPC/SPY/TLT/IEF, `fred_daily` | **4** |
| **Month-end cash demand / index duration extension** (Treasury indices lengthen at month-end; institutions raise cash) | index-tracking bond funds; institutions with payouts | tracking error to the benchmark; payment dates | Etula et al. 2020; well known | same as above | **3** |
| Pre-FOMC drift (S&P up in the 24 h before the statement) | unclear: risk premium for event risk, not a forced loser | — | Lucca-Moench 2015; reported weaker after 2015 | `yahoo_daily`, FOMC dates public | **2** |
| Vol-control / risk-parity deleveraging after vol spikes | rule-based funds that cut exposure when realised vol rises | target-vol mandate | widely tracked; close to H4 (rejected) and trend (H7) | `squeeze_gex`, VIX from FRED | **2** |
| Russell June reconstitution / S&P adds | index funds trading at the close | zero tracking error to the index | S&P effect fell from ~7 % to ~1 %; Russell heavily arbitraged | member lists not free | **2** |
| Buyback blackout windows | companies stop buying ~4 weeks before earnings | SEC/insider rules | popular sell-side story, weak evidence | no data | **1** |
| TGA / RRP / reserves, tax dates (15 Apr, quarterly estimates), QRA | no named loser; macro liquidity | — | public, slow, directional: same class as H2 | `fred_weekly` | **1** |
| MBS convexity hedging | mortgage servicers receiving duration when rates fall | hedging rule | known; needs MBS duration data | none free | **1** |
| Payroll-day mechanics | — | — | covered by H3 and A | — | **1** |
| Treasury buybacks (2024+) | — | — | tiny, off-the-run, no retail access | — | **0** |

## 2. Red team (inversion, bias check)
How would we guarantee failure? (a) Test the published effect on the full sample: the pre-publication years carry
it, and after publication anomalies lose about half on average (McLean-Pontiff, base rate). (b) Ignore front-running:
if desks trade the month-end flow early, the profit moves to days -5..-2 and the "last day" rule is empty.
(c) Sweep windows and auction maturities until one works: that spends the DSR budget.
(d) Call a risk premium skill: pre-FOMC drift and auction concessions may be pay for carrying event risk.
So every question below fixes **one window and one rule in advance** and is **scored only on the post-publication years**.

Prior (outside view, *guess*): a known US calendar effect still worth Sharpe ≥ 0.3 net after publication, for a
retail account: **~15 %** each. Better than a new slow directional signal (~3-5 %), because there is a named payer.

Second-order: if it works, it is already known, so the risk is not that it stops but that it is **smaller than
the cost**. At micro-future size Pau moves nothing; capacity is not the issue, decay is.

## 3. The three best, pre-registrable (do not test yet)

### 1. Month-end rebalancing after big equity months (score 4)
* **Payer:** balanced and pension funds that rebalance to fixed weights on a calendar.
* **Euro value if true (*guess*):** 10-20 bp per signal month, ~5 signals a year, on €100k notional in futures → **€500-1,000 a year**.
* **Question:** In months when the S&P 500's month-to-date return minus the 10-year Treasury's is in the top or bottom
  20 % of its trailing 10-year history (known on day -6), does a stocks-minus-bonds position against that move,
  from the close of trading day -5 to the month's last close, earn a mean return > 0 net of 2 bp, over **2015-2026 only**?
* **Kill:** mean ≤ 0, or bootstrap p > 0.05, or the effect is only in quarter-ends with < 30 events.

### 2. Treasury auction concession (score 3)
* **Payer:** the Treasury and the dealers who must absorb fixed-size supply on a fixed date.
* **Euro value if true (*guess*):** 2-4 bp of yield × duration ~8 on 10/30-year auctions, ~24 a year, on €50k notional → **€300-1,500 a year**.
* **Question:** Using fiscaldata auction dates, does the 10-year yield (DGS10) rise from the close 5 trading days before
  each 10-year and 30-year auction to the auction-day close, and fall over the 2 days after, with a mean round trip
  > 1 bp net of cost, over **2014-2026**, and larger when the auction size is above its 12-month median?
* **Kill:** mean pre-auction rise ≤ 0.5 bp, or no size gradient, or the post-auction reversal is ≤ 0.

### 3. Month-end Treasury cash/extension flow (score 3)
* **Payer:** bond index trackers and institutions needing month-end cash.
* **Euro value if true (*guess*):** a few bp a month on ZN micro size → **€200-600 a year**.
* **Question:** Over **2010-2026**, is the 10-year yield change from day -3 to the last day of the month lower
  than on other 3-day windows (one-sided test, p ≤ 0.05), net of 1 bp?
* **Kill:** difference ≥ 0 or p > 0.05; or it holds only before 2015.

## 4. Verdict
These are the only US ideas on the list with a **named forced payer and a known date**, and they fit the board's
"single pre-registered rule" fix. They are also small and well known: honest value is hundreds of euros a year,
not a living. Data needed: one free download (fiscaldata auctions); the rest is already in `research-hist/`.
Run at most these three, one config each, then stop. Not investment advice.
