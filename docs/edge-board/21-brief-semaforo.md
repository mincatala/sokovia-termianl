# Edge board · 21 · Brief: a volatility traffic light (24 Dec 2026)

Pau: «replicar un semáforo de estos, no la misma estrategia; que la junta determine todo el sentido económico;
desarrollar un modelo de álgebra lineal para ver si encontramos significancia y sentido a nuestro output:
regresiones, output y validación sin sesgos ni variables omitidas». The board thinks; the researcher tests.

## The video (Volatility Trading Strategies, «How to Trade Volatility like a Pro», WZ9yQO08ATc, 6 min, a sales pitch)
* Three volatility ranges, each with one asset: **low/mid vol → SVXY** (short VIX futures, ~60 % of days),
  **elevated / ambiguous → gold** (~37 %), **extreme high vol, market crashing → VXZ** (long mid-term VIX futures,
  ~2.65 % of days). Switching a couple of times a month.
* Claims: SVXY held 12.9 %/yr, max DD −72 % (their sample); SVXY only in the best 60 % of stable days ≈ 14 %/yr,
  max DD −31.8 %; adding VXZ in crashes «triples the S&P»; adding gold «four times the S&P».
* The signals are «proprietary volatility metrics». No out-of-sample evidence, no costs shown, a decade of
  live record claimed. Treat every number as marketing until reproduced.

## What we already know on our data (research/findings, docs/RESEARCH.md §7)
* VRP is real: VIX > next-21-day realised vol on 86 % of days, +4.1 pts (H27). VIX and a HAR forecast realised
  variance (F1, valid). CPI/payroll days carry 2-3x 2y variance (F3). SPY/IEF correlation persists (F2).
* Short-vol strategies tested today, all rejected by the gate: H27 timing, H33 vol target + exit when VIX ≥ VIX3M
  (OOS 0.38; full sample 19.6 %/yr, DD −39 %), H34 2-state Markov on VIX (gives up the premium), H35 SVXY+IEF+GLD
  inverse vol (OOS 0.29; DD −16 % at ~5 %/yr), H36 SVXY+VIXM (OOS 0.41), H37 VIX − HAR gap (long into Feb 2018),
  H38 OTM VIX calls (model prices; hedge ~10 % of a crash). Placebo on the curve exit: p 0.047 (the inversion
  carries information).
* Tail facts: the biggest SVXY losses were overnight gaps (6 Feb 2018 −84 %, Aug 2024 −21 %, Brexit −22 %); 8 of
  the 20 worst days had the curve already inverted at the prior close, 12 were jumps from calm.
* Long-vol ETPs held: VIXY −50 %/yr, VIXM −18 %/yr, UVXY −79 %/yr, VXZ −3.6 %/yr (2018+). VIXM +22 % Feb 2018,
  +132 % Mar 2020.
* A user's re-entry rule (buy SVXY when VIX3M/VIX crosses back above 1, VIX ≤ 35, 5 days): 5-6 %/yr in sample,
  in the market ~8 % of the time, daily DD −35 %. Not gated.

## Data (point in time; Yahoo closes known 21:00 UTC; VIX index closes 16:15 ET, SVXY 16:00 ET)
SVXY 2011+, VIXY/VIXM 2011+, UVXY 2011+, VXX/VXZ 2018+ (old notes not available), SVIX 2022+, ^VIX 1990+,
^VIX3M 2006+, ^VIX6M 2008+, ^VIX9D 2011+, ^VVIX 2007+, SPY 1993+, GLD 2004+, IEF/TLT/SHY 2002+, HYG 2007+,
UUP 2007+, FRED daily rates and dollar, SqueezeMetrics GEX/DIX 2011+, CFTC COT (VIX futures not in our pull),
ALFRED macro first prints, release calendar from ALFRED (CPI, payrolls). SVXY was −1x until 27 Feb 2018 and
−0.5x after: use returns, and remember the regime change in leverage.

## Ask (one file each, `docs/edge-board/21-<role>.md`)
1. Economic sense: who pays each leg (SVXY in calm, gold in the middle, long VIX in crashes)? Why would a state
   variable predict the **sign or size of next-period returns** of each asset, not just its volatility?
2. State variables: which point-in-time measures should define the light (levels, changes, term structure,
   VVIX, realised vs implied, credit, trend)? Few, pre-specified, with a reason each.
3. The linear model Pau asked for: write the exact regressions (dependent variable, regressors, horizon,
   overlapping-sample handling, HAC lags, interactions by state, discovery to 2018 / confirmation 2019+), the
   tests of significance, and how to show economic sense (signs that must hold, magnitudes worth trading).
4. Biases to kill: omitted variables (what could drive both the state and the return: market trend, rates,
   the 2018 leverage change, ETF fees/decay), look-ahead (16:00 vs 16:15), survivorship (XIV died, VXZ relaunched),
   selection of thresholds (the video's 60/37/2.65 % split is fitted), data snooping across our H27-H38 trials.
5. Kill criteria: what result would tell us the light is just «hold less SVXY when vol is high» (sizing, which
   we already have) rather than return predictability?
Keep each file under ~700 words. No code, no backtests.
