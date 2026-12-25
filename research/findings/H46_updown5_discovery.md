# H46 (discovery only, not registered): Polymarket «Up or Down» 5-minute crypto markets

Verdict: **stopped at discovery.** The prices that trade in these markets already contain everything our data can
see, and the takers know more than we do (Chainlink's live value). As taker the P&L flips sign between periods, and
as maker it loses in both. No hypothesis was registered and December 2026 was not looked at. Not investment advice.

## Data
- `pm_updown5` (backfill `pm_updown`): every closed 5-minute market of BTC, ETH, SOL and XRP, 18 Dec 2025 → 25 Dec
  2026 (404,213), with outcome, volume, resolution source, Chainlink price to beat and final price (event metadata,
  from Feb-Apr 2026) and the taker fee schedule.
- `binance_1s/` (backfill `binance_spot_1s`): Binance 1-second closes, volume and taker-buy volume, Dec 2025 → Dec 2026.
- `pm_ud_s2_trades`: full trade tape of 2,200 random markets of 8 Aug → 30 Nov 2026 (1,500 ETH, 700 BTC; 1.48 million
  trades, $19 million).

## Rules changed during 2026
- Resolution: a Chainlink spot print until 6 Aug 2026; from 7 Aug a **60-second TWAP** stream. The next window's price to
  beat is the previous window's final value (99.85 %).
- Taker fee per share = rate × (p(1-p))^exponent: none until Jan, 0.25 / exponent 2 in Feb-Mar (1.6 c at 50 c),
  0.01 / 1 from April (0.25 c), BTC 0.05 / 1 in Dec 2026 (1.25 c). Makers pay nothing and get 20 % of the fee back.
- So each regime has to be studied on its own; only the TWAP era (Aug-Nov) was tested on trades.

## Stage 1, outcomes only (400,000 windows)
- Consecutive windows reverse: P(up | previous down) − P(up | previous up) is positive in most months of the spot era
  (ETH +1.3 to +5.0 points every month Dec-Jul; BTC +0.5 to +5.3 except March), weaker in the TWAP era. Consistent with
  noise in the shared boundary print.
- TWAP era: the Binance 60 s TWAP reproduces Chainlink's final value (correlation 0.999, 0.8 bp residual, same sign
  98.1 %); the Chainlink/Binance basis (≈ −5 bp, USDT) moves about 0.7 bp from one window to the next.
- At the open, spot vs price to beat is informative (Brier 0.242 vs 0.25) but overconfident (logistic slope 0.72-0.76).

## Trade tape, TWAP era (discovery 8 Aug-15 Oct, confirmation 16 Oct-30 Nov)
Fair value at each trade: final 60 s TWAP vs price to beat from Binance closes known 1 s before the trade, with the
observed part of the final average when fewer than 60 s are left, the basis from the previous hour and its noise.

| Brier (each market weighs the same) | previous traded price | fair value | blend |
|---|---|---|---|
| fit disc → score conf | 0.1333 | 0.1361 | **0.1324** |
| fit conf → score disc | 0.1439 | 0.1514 | **0.1436** |

The market beats the fair value, by far in the last 30 s (τ ≤ 10 s: 0.04 vs 0.22), because traders see Chainlink's
live value and we only see Binance plus a basis that is 0.7-1 bp noisy, which decides knife-edge windows.

Taker at later real asks (delay 1, 3 or 10 s, ≤ signal ask + 1 c, $20, one signal per market per 30 s, fee from each
market's schedule): discovery −1.1 to −3.1 c a share, confirmation +0.1 to +2.8 c, for every threshold and delay.

Maker (quote ± m, filled only when a real trade crosses our price, 20 % rebate): −0.2 to −4.1 c in both periods
(se 0.2-0.9 c), with the blend, the last price or the fair value as the centre. Takers are informed.

At the open, the average price of the first 20 s already contains the previous window (outcome, move, Chainlink vs
Binance disagreement): none adds anything (t ≤ 0.9).

## What would change this
A live Chainlink feed (paid data streams) and low latency, i.e. competing with the bots on their own terms; that is
infrastructure, not a model. The spot-era reversal is gone with the TWAP.

Scripts: `research/checks/h46_*.py`; module `sokoresearch/polyupdown.py`.

## Follow-up: what the winning takers do (same sample, wallets from data-api v2 `proxy_wallet`)
Each data-api trade record is one taker fill (one record per transaction), so this sees takers only; makers are not
visible. 50,029 wallets, 1.48 million trades, $20.1 million.

- Takers as a whole lose 0.78 % of what they trade (makers win). Occasional wallets (< 100 markets in the sample) lose
  2.3 %; active ones make +0.4 %; 49 wallets with ≥ 300 markets are positive in both periods (+$83k on $2.8 million).
  Persistence is weak overall (Spearman of ROI between periods −0.003) but the top decile of Aug-Oct makes 4.0 % in
  Oct-Nov vs 1.7 % for the rest.
- The 15 best: 96 % of their trades are buys, 65 % between 60 and 240 s into the window, few at extreme prices
  (11 % below 0.10 or above 0.90, vs 23 % for occasional wallets), ROI 3.4 %.
- They react to the spot: in the 3 s before their trade Binance moved in their direction by 0.99 one-second sigmas on
  average (occasional wallets 0.13), with little continuation afterwards (0.19 in the next 3 s). They lift asks that
  are stale after a spot move.
- Speed is the edge: their buys net +1.34 c a share at their own price; the next ask of the same outcome revealed 1 s
  later or more nets −0.46 c (−0.47 to −0.51 c at 2-20 s). Trade timestamps are Polygon block times (≈ 2 s), so the
  advantage lives inside one block.

So «knowing more» here means a live Chainlink view (free on Polymarket's RTDS websocket) plus sub-second reaction to
Binance/Coinbase. Whether a Windows PC in Madrid can be fast enough can only be measured live (record RTDS, Binance and
the Polymarket book with local timestamps); there is no free history for it. Scripts `research/checks/h46_wallets_w*.py`.
No wallet addresses are stored in the repository.
