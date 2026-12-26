# Swing council · 05 · Synthesis (draft for the red team, 26 Dec 2026)

Inputs: 01 scout (60 sources), 02 thinker, 03 researcher (audit of 107 registered hypotheses), 04 organizer.
Not investment advice.

## What all four agree on
1. **Swing is a good horizon, not an edge.** Costs shrink about 10× against 4-8 % moves and one decision a day after the
   US close fits a life. The edge has to come from *what* is traded and *who is forced to trade* at that horizon.
2. **Swing edge for retail is a single-stock problem.** Every checkable swing record is US growth/momentum stocks
   (breakouts, news and earnings gaps, small stops, 0.25-1 % risk, 25-50 % win rate). The academic effects behind them
   (momentum, 52-week high, drift after earnings and news) survive at about half their size and live in small and mid caps
   with little coverage, where fund capacity is small and costs are high.
3. **We never looked there.** Of 107 registered hypotheses, 44 are swing horizon and **not one is a single stock**; the 10
   swing equity tests used ETFs or indices, mostly US-domiciled ones Pau cannot buy (PRIIPs). 19 of 44 went to rates/FX
   calendar windows. The rejections rule out big edges in liquid, public, slow data; they say little about small edges
   (the gate catches a Sharpe 0.3-0.5 edge 5-15 % of the time on one instrument). A stock cross-section has the breadth
   (hundreds or thousands of events) to see a small edge in weeks, not decades.
4. **A living is a capital question first.** €30k net ≈ €38k gross after the savings tax; that needs ~€190k at 20 %/yr or
   ~€380k at 10 %/yr. On €50k it would take 76 %/yr. Likeliest failure (thinker, guess 35 %): oversizing to hit an income.
5. **Too many fronts.** We already do six of the seven ways to never find a swing edge (look where the big players look,
   signals everyone has, ten open PRs and three oil books, trials spent on variants, no forward trading, tools before a
   method). The terminal is a macro tool: no stock data (the engine keeps adjusted closes for 63 symbols, no OHLCV), no
   scanner, no earnings calendar in the loop, Charts is Hyperliquid only.

## The new course (draft)
**Research: one front, single US stocks, answers by 31 Mar 2027.**
- Step 0 (hours, no trial): Ken French CRSP portfolios (free, survivorship-free), 2000-12 vs 2013-25: momentum by size,
  short-term reversal, industry momentum. If the mid/large legs are ≤ 0 in the second half, drop the related tests
  before buying data.
- Data: one survivorship-free US stock file with delisted names and index membership (Norgate ~$630/yr, or Sharadar /
  EODHD; to check), EDGAR 8-K Item 2.02 timestamps for earnings (free).
- Up to four registered tests, 4 configs each, costs for an IBKR Spain account reported at 2×, research 2003-2025,
  holdout 2026 sealed, placebo random entries, benchmark = universe at the same exposure:
  T1 relative-strength / 52-week-high breakout with an index regime switch; T2 earnings-gap continuation (with
  non-earnings gaps as placebo); T3 pullback in uptrending stocks; T4 forced selling (index deletions, spin-offs).
- Calendar items only (no new work): HB8, HB12, HB49/HB50 forward on 2027 data; HB13 stays in the signal register.
- Freeze: new hypotheses in macro, rates, FX, crypto, vol ETPs, ETFs, Polymarket, oil; EdgeLab; release forecasting.

**Forward: the frozen-plan journal, ~150 trades by 31 Dec 2027.** Up to 3 written setups; each plan (entry, stop, target,
size, setup tag) hash-chained before the trade; a mechanical shadow book takes every candidate (what the eye adds);
scored in R net of costs, beta-adjusted. Kill at mean R ≤ 0 after 100 trades or a 15 R drawdown. Pass at ≥ 150 trades
with t ≥ 2, both halves positive, top 5 trades < 50 % of total R, journal ≥ shadow; then six months of small real money.

**Terminal: feature freeze except five swing changes** (organizer, no new view): 1 remove/move (Monitor whales and
thermometer, SYSTEMATIC → Machines TREND CTA, FLOW CALENDAR → Calendar, Polymarket into MARKETS, Sectors THEORY out);
2 MY TRADES & FORECASTS in Edge › mine (journal, size helper, R scoring, weekly review; never public); 3 daily OHLCV for a
fixed universe in the engine; 4 SCAN tab in Sectors (descriptive label); 5 Charts with Yahoo daily/weekly candles and a
long/short position tool that pre-fills the frozen plan.

**Fronts:** oil bot code frozen, its three paper books run untouched to 30 Jun 2027 then archived; Polymarket, wallets,
crypto intraday, consensus rounds, Nomura, edge board closed; the PC backfill narrowed to the stock universe; Commodities
& FX finished after one PC check. **PRs:** consolidate the stack (PR 36 already contains 28-31, 33, 34, 37) into `main`
with a merge commit once Pau approves; fix the H41 id clash (oil vs Polymarket) before archiving 32 and 35; then one
open terminal PR at a time cut from `main`.

**Stop date.** 31 Mar 2027: stock tests answered. 30 Sep 2027: journal interim (≥ 100 trades). 31 Dec 2027: if nothing has
passed, stop the search for a trading living; markets become investing and the terminal and newsletter the product. No
income source is given up before a pass plus six months with real money.

## Tensions to resolve
- **Universe.** The researcher proposes the top 500 US stocks (cheap to trade); the scout and thinker point out that PEAD
  is gone in large caps and momentum is ~0 in the largest stocks, so the edge, if any, sits in $300m-$10bn names where
  costs are 20-50 bp a side. Draft: main universe $1-10bn with $10m+ daily dollar volume, large caps as a control
  (not a separate trial).
- **What the terminal should not become.** Tools like MarketSurge, Deepvue or TC2000 cost $25-150 a month; rebuilding
  them is effort that does not find edge. Draft: build only what the journal and the four tests need; use IBKR /
  TradingView for intraday charts of stocks.
- **The gate vs a discretionary method.** The gate's global DSR cannot pass a forward journal; the forward rule above is
  the honest test for discretion, the gate stays for T1-T4.
