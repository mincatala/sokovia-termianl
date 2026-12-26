# Edge board · 18 · Brief: find at least one valid relationship (24 Dec 2026)

Pau: «data first, find relationships, then build strategies» (`docs/RESEARCH.md` §0). Now: find **at least one
relationship that is valid**, using only data we already hold. The board thinks; the researcher tests.

## What "valid" means here (fixed before any test)
A relationship X → Y is valid if, with X known point in time and Y measured after it:
* same sign and out-of-sample skill (re-estimated model beats its naive benchmark) in **discovery (to 2018)** and
  in **confirmation (2019-2026)**, and
* it survives Benjamini-Hochberg at q = 0.10 over **every candidate this board submits** (so fewer, sharper
  candidates have more power), and
* it has a mechanism (who loses, or which constraint or risk makes it so).
Y does not have to be a return. A valid relationship about **risk** (volatility, correlation, drawdown, tail,
spread) counts; turning it into a strategy is the next step.

## What the first scan showed (`research/findings/_explore_scan.md`)
Linear, univariate, weekly: 23 targets (SPY QQQ IWM EFA EEM TLT IEF HYG LQD GLD SLV USO DBC UUP FXE FXY VNQ XLE
XLF XLK XLU BTC short-vol) × 26 features (VIX level, VIX - realised, VIX/VIX3M, VVIX, SPX 52w momentum, HYG/IEF
13w, dollar 13w, 2s10s, Δ10y 4w, Δ2y 13w, claims 4w/26w, Δfed funds 13w, GEX, DIX, CFTC net/OI for ES UST10 GOLD
WTI EUR JPY, stablecoin 4w growth, BTC MVRV, own momentum 4/13/52w, own vol 13w, distance from 52w high) × 1/4/13
weeks = 1,783 pairs. 3 pass BH on discovery, **0 hold in confirmation**; 18 consistent at |t| ≥ 2 (≈12 by chance).
Best lead: dollar 13w → BTC 13w (IC −0.41 / −0.38 / −0.29 last 3y), H28 rejected by DSR only (0.94).
Also known: VIX predicts realised vol (H23: HAR + VIX baseline); VRP is real (H27: VIX > next-month RV 86 % of
days) but not timeable; GEX predicts the day's range (H4, rank corr −0.52); trend/carry/momentum all rejected.
What the scan could not see: non-linear or threshold effects, regime-conditional effects (interactions), risk
targets, cross-sectional (relative) targets, event-time studies, daily horizons, monthly macro releases.

## Data we hold (point in time, `tk` = known time)
Yahoo daily OHLC + adjusted: ^GSPC 1970+, 46 ETFs (SPY 1993+, sectors 1998+, countries 1996+, bonds 2002+,
GLD SLV USO DBC UUP FXE FXY VNQ HYG LQD TIP), GC=F. Vol: ^VIX 1990+, ^VIX3M 2006+, ^VIX9D 2011+, ^VVIX 2007+,
SVXY 2011+, VXX 2018+, Cboe PutWrite ^PUT 1996+. FRED daily: DGS10 1962+, DGS2 1976+, broad dollar 2006+, FX
(CAD JPY CHF AUD EUR GBP). FRED weekly: ICSA, CCSA 1967+, DFF, gasoline, ADP. ALFRED first prints: payrolls,
core CPI, unemployment 1999+, CPI, food CPI 2008+. CFTC legacy COT 10 markets 1986+. EIA NYMEX contracts 1-4 for
WTI, Brent?, gas, products 1983-2024. SqueezeMetrics GEX and DIX 2011+. Coin Metrics BTC/ETH price, MVRV 2010+.
DefiLlama stablecoin supply 2018+. Hyperliquid daily candles and funding (all perps, 2023+). Binance BTC 1h with
funding and OI 2020+. Polymarket macro and Fed bucket prices. OECD 3-month rates (7 currencies). Kim-Wright
term premium (THREEFYTP10), VIXCLS csv.

## Ask
3-5 candidates each, written so they can be registered without change: X (exact construction), Y (exact),
horizon, sample, the skill measure and its naive benchmark, the sign expected, the mechanism, your prior
(guess) that it is valid by the definition above, and the kill criterion. Prefer few and strong. Say which
candidate you would bet on if only one could be tested. No investment recommendations.
