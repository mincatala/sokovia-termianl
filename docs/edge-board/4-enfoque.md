# Edge board · 4 · Recommended focus (24 Dec 2026)

Synthesis of `1-*.md` (positions) and `3-votes.md` (cross-examination, tally A 74 · F 73 · D 62 · B 51 · E 47 · C 36). Not investment advice.

## The one-line answer
**Stop trying to predict the sign of returns from public slow data. Predict the *size* of moves (risk), fix the gate so honest single-rule tests are possible, and start recording the data that does not exist yet.**

## Why
* 23 hypotheses, 210 configuration trials: every directional public signal failed. The ones that were *true* (GEX → range, release days → 2y variance, liquidation imbalance → 1 h direction) are about **size or very short horizons**, not tradable direction at our cost.
* The money we saw went to **liquidity providers** (H17 bounce, H21 reversal) and **risk premia holders** (funding 14 %/y on HL), never to the forecaster.
* The gate is right to be strict, but it has three defects that make some honest tests impossible or let variants escape (code-checked in `3-votes.md` §1).

## The plan, in order
1. **Fix the process (F), owner decision.** (a) Variants keep the parent id, so the DSR counts them (closes H21→H21b). (b) A single pre-registered rule skips PBO (undefined) but must pass holdout + forward register. (c) Void runs keep their trial count but leave the variance. (d) No whole-sample tables in notes before the holdout. (e) At most 4 new ids per quarter, at most 4 configs each, fixed in the TOML before data is touched. Thresholds do not change.
2. **Main line: predict size, not sign (A).** One registered forecasting test, scored by QLIKE with Diebold-Mariano against HAR + VIX (VIX from FRED, free): does adding GEX z, DIX, the release/FOMC calendar and the HMM regime cut out-of-sample loss by ≥ 3 %? Power comes in months, not decades, and it spends no trading trials. Only if it passes: one fixed risk-sizing rule for a UCITS or futures book, judged on drawdown and Sharpe at equal mean exposure. The variance-premium trade (short vol) stays deferred until a defined-risk version is costed. Honest expectation: useful for risk, small as return (~+0.1 Sharpe).
3. **Record now what cannot be backfilled (engine work, cheap).** Hyperliquid L2 book (top 20, 1 s) and trades for BTC/ETH/SOL; `impactPxs`, `oraclePx`, `premium` in the 5-min `ctx`; weekly ForexFactory consensus archive; optionally Polymarket books. 10-30 MB a day. This keeps B (maker after liquidations) and E (2y intraday follow-through) alive for a 2027-28 test without spending a trial today.
4. **One honest test of D (funding/basis carry)** on `hl_funding_all`, one config, vs cash, with the 2022 and 10 Oct 2025 stresses written next to the Sharpe. Only after Pau checks access and tax (Hyperliquid unregulated for EU; Binance EEA derivatives uncertain). It is a crash put: a pass means "no blow-up yet".
5. **Monitors, not directions.** H19 and H2 go to the signal register as kill switches (confirming them would take 9-45 years at their observed Sharpe).
6. **Parked:** Polymarket market making (C), likely unlicensed gambling for a Spanish resident.

## Stop doing
* Directional variants of public daily signals; parameter sweeps; new ids for variants.
* Treating near misses (H2, H7, H19) as evidence, or combining them after seeing them.
* Intraday taker ideas with assumed slippage; backtests on last-trade prices.
* Testing our forecasts *against* markets (H3, H10-H16): the market already knows.

## Owner questions (Pau)
1. Approve the gate fixes in step 1? (changes `gate.py`, not thresholds)
2. Can you legally and practically use Hyperliquid perps (and Binance derivatives) from Spain? This gates D and B.
3. Approve the recorder additions in step 3? (engine change, new `COLLECTOR_SHA`)
