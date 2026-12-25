# H45 (discovery only, not registered): crypto strike markets on the real trade tape

Verdict: **stopped at discovery.** A more complex model (adaptive volatility, fat tails, blend with the market price,
and gradient boosting with order flow) scored only at prices that really traded has no edge that holds in both halves
of 2025. No hypothesis was registered, so 2026 trades were never downloaded or looked at. Not investment advice.

## Data
- `pm_crypto_trades`: full trade tape of the 9,575 crypto strike / range markets of 2025 (data-api v2
  `trades?condition_id=`, 2.9 million trades). Backfill `pm_trades`.
- `binance_spot_1m`: Binance 1-minute closes for BTC, ETH, SOL and XRP, Dec 2024 to 25 Dec 2026. Backfill `binance_spot_1m`.
- Every trade 6-168 h before resolution is a candidate (2.0 million). A taker buy of outcome X at p reveals an ask p on X;
  a taker sell of X at p reveals an ask 1-p on the other outcome (complementary orders are matched).

## Model (`sokoresearch/polytape.py`)
- HAR forecast of hourly variance from 1-minute returns (last 1, 24 and 168 hours), fitted per horizon on data before
  10 Dec 2025. Standardised returns have std 0.98-1.03, so the variance forecast is calibrated.
- Empirical distribution of standardised returns instead of a normal: |z| > 3 happens 1.0-1.8 % of the time (normal 0.27 %).
- Logistic blend: y ~ logit(model) + logit(previous traded price) + logit(model) x (tau < 24 h).
- Gradient boosting (LightGBM, monotone in model and price) adding spot momentum over 5/30/120 min, the market's own price
  change, trade count and signed flow over the last hour, age and volatility level.

Halves: A = markets resolved before the median trade time (Feb-Aug 2025), B = trades after it (Aug-Dec 2025).
Each model is fitted on one half and scored on the other.

## Results
Brier (each market weighs the same):

| | previous traded price | blend | boosting |
|---|---|---|---|
| fit A → score B | 0.0539 | **0.0530** | 0.0536 |
| fit B → score A | 0.0885 | **0.0868** | 0.0881 |

The blend is 1.6-1.9 % better than the market's last price in both directions; boosting adds nothing (95 % of its
gain is the model and the price).

Taker, buy at later real asks 60 s to 30 min after the signal, at most signal ask + 1 c, $10 a fill, one entry per
market per hour, fee 0.07 q(1-q):

| Edge threshold | fit A → B (net c/share, fills) | fit B → A |
|---|---|---|
| blend 0.03 | +2.80 (5,077) | −1.61 (13,462) |
| blend 0.04 | +2.59 (3,434) | −1.31 (9,566) |
| boosting 0.05 | +3.48 (4,981) | −0.79 (15,421) |
| boosting 0.08 | +3.23 (2,472) | +1.04 (8,791) |

Maker, quote the model ± m and count a fill only when a real trade crosses our price (no fee):

| m | blend, fit A → B | blend, fit B → A | price only, A → B | price only, B → A |
|---|---|---|---|---|
| 0.02 | +0.52 c | −2.05 c | −0.28 c | +0.29 c |
| 0.03 | +1.37 c | −1.94 c | +0.12 c | +0.39 c |
| 0.05 | +2.20 c | −1.15 c | −0.19 c | −1.12 c |

The B profit is one month: maker m 0.03 makes +18.9k $ in Nov 2025 (BTC fell from 110k to 85k) and loses in Oct and
Dec; in A it loses in 8 of 9 months. Market-clustered standard errors are 1.2-2.7 c, as large as the effects.

## Why stop here
- Only a relationship that holds in discovery and confirmation becomes a hypothesis (`docs/RESEARCH.md` §0). This one
  changes sign between halves for taker and maker alike.
- The blend's better Brier is real but worth about 1-2 c, the same as the fee plus the price drift in the 60 s after a
  signal. Fills at the touch (copying the taker who traded) are no better than delayed fills in A.
- Together with H43 (void): mispricings on Polymarket crypto strike markets sit on quotes nobody trades; prices that
  trade are about as well calibrated as a good volatility model.

## What would change this
An implied-volatility input (Deribit DVOL or option surfaces), which is what professional makers quote from, needs a
host this environment does not allow, and would likely bring the model closer to the market rather than away from it.

Scripts: `research/checks/h45_disc.py`, `h45_disc2.py`, `h45_feat.py`, `h45_gbm.py`, `h45_maker.py`.
