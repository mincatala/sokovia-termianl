# EdgeLab report

Ledger: 28 lines, chain intact.

| Run | Family | Model | Verdict | OOS Sharpe | DSR | PBO | Shuffled | Cost ×2 | Trials |
|---|---|---|---|---|---|---|---|---|---|
| E1 BTC daily · trend/vol/liquidity TCN | edgelab-btc | nn | **REJECT** | -0.21 | 0.11 | 0.64 | -0.57 | -0.42 | 5 |
| E2 SPY daily · TCN on price/volume | edgelab-spy | nn | **REJECT** | 0.58 | 0.84 | 0.10 | 0.59 | 0.51 | 5 |
| E3 Polymarket · mispricing 48h before close | edgelab-polymarket | logit | **QUARANTINE** | 2.18 | 0.73 | 0.31 | -0.54 | 1.72 | 8 |
| E3b Polymarket · same model, fresh sample (confirmation) | edgelab-polymarket | logit | **QUARANTINE** | 1.49 | 0.27 | 0.19 | -1.52 | 0.91 | 12 |

## E1 BTC daily · trend/vol/liquidity TCN — REJECT

Thesis: Crypto perp flows are pro-cyclical: leveraged trend followers and liquidations extend moves, funding pays the side that absorbs crowding. Payers: late trend chasers and liquidated longs/shorts. Expect returns to depend on vol-scaled momentum conditioned on volatility regime and funding.

Variants (OOS Sharpe): logit +0.12, nn -0.21, ridge -0.25, rule_mom -0.30, rule_rev -0.47

- OOS Sharpe -0.21 < 0.5
- Sharpe at 2× costs -0.42 < 0.25
- DSR 0.11 < 0.95 over 5 trials
- PBO 0.64 > 0.3
- bootstrap p 0.668 > 0.05
- block-permutation p 0.592 > 0.05

## E2 SPY daily · TCN on price/volume — REJECT

Thesis: Equity index returns carry a small, regime-dependent premium: vol-control and risk-parity funds de-lever after vol spikes (short-term reversal pays liquidity providers), CTAs extend medium-term trends. Payers: forced de-leveraging and rebalancing flows.

Variants (OOS Sharpe): logit +0.65, nn +0.58, ridge +0.38, rule_mom +0.15, rule_rev -0.18

- shuffled-label control still earns Sharpe 0.59: leakage or data artefact
- DSR 0.84 < 0.95 over 5 trials
- block-permutation p 0.813 > 0.05

## E3 Polymarket · mispricing 48h before close — QUARANTINE

Thesis: Retail-heavy prediction markets may misprice by price level (favourite-longshot bias), category and liquidity. Payers: bettors who overpay for long shots or for their own side. 48 hours before close the price is still tradable and the outcome not yet known.

Variants (OOS Sharpe): fl +1.82, logit +2.18, market +0.00, ridge +1.44

- DSR 0.73 < 0.95 over 8 trials
- PBO 0.31 > 0.3
- bootstrap p 0.073 > 0.05
- block-permutation p 0.073 > 0.05
- SPA p 0.098 > 0.05 against all variants tried
- positive in 33% of subperiods

## E3b Polymarket · same model, fresh sample (confirmation) — QUARANTINE

Thesis: Retail-heavy prediction markets may misprice by price level (favourite-longshot bias), category and liquidity. Payers: bettors who overpay for long shots or for their own side. 48 hours before close the price is still tradable and the outcome not yet known.

Variants (OOS Sharpe): fl +2.67, logit +1.49, market +0.00, ridge +1.34

- DSR 0.27 < 0.95 over 12 trials
- bootstrap p 0.105 > 0.05
- block-permutation p 0.105 > 0.05
- SPA p 0.087 > 0.05 against all variants tried
