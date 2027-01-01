# FX2_fx_brain · FX brain: one composite G10 currency score (carry, rate repricing, trend, value, positioning) traded as crosses with stop and target

Run 2026-12-31T12:11:18+00:00 UTC · status **rejected** (DSR 0.02 < 0.7; PBO 0.33 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.651 > 0.05)

Hypothesis: Each currency of USD, EUR, GBP, JPY, CHF, CAD, AUD, NOK and SEK gets a cross-sectional rank on five
features known at day t: policy rate (carry), 20-session change of its 2-year yield (repricing), 126-session
return of its equal-weighted index over volatility (trend), BIS real effective rate against its own 10-year mean,
negative (value, published 75 days after the month starts), and CFTC non-commercial net / open interest z over
3 years, negative (positioning, at its release time; USD, NOK, SEK have none). The composite is the mean of the
selected ranks. Every 5 sessions, long the top currency against the bottom one at the next H.10 fix, with a
stop and a target in units of the cross's 20-session volatility and a 20-session time limit, up to 4 trades open,
each sized to the same risk. Net of costs and carry it earns a positive return out of sample.
Configurations: composites ALL5 / RATES (carry+repricing) / MACRO (carry+repricing+value) / NOCOT (all but
positioning) × exits stop 1σ target 1.5σ / stop 1σ target 2σ / time only.

Why someone pays for it: Pau, 31 Dec 2026: «un brain a forex que recomani operacions amb target … abans hauríem de fer un
backtest». The single features were rejected one by one (H9 carry, FX1 repricing, H6 CFTC contrarian, H7 trend);
the multi-factor literature (Asness-Moskowitz-Pedersen 2013 value and momentum everywhere; Menkhoff et al. 2012;
Kroencke-Schindler-Schrimpf 2014 currency style) says their combination diversifies, because value and momentum
are negatively correlated and carry crashes are partly offset by value. Payers: hedgers and reserve managers who
trade for non-return reasons, and crowded carry that unwinds.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.109951 |
| Return / vol (ann.) | -0.011955 / 0.108731 |
| Max drawdown | -0.504302 |
| Newey-West t | -0.41929 |
| DSR (12 trials) | 0.016954 |
| PBO | 0.329 |
| Subperiod Sharpes | [-0.688324, -0.063721, 0.476066] |
| Bootstrap p | 0.651349 |
| Placebo p | 0.036545 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `RATES_time`. Configs tried this run: 12.

9 currencies; weekly top-vs-bottom cross, ≤ 4 open, 10% annual risk overall, stop/target in 20-session σ of the cross, 20-session limit, 3.0 bp a side, policy-rate carry. Features: policy rate, Δ20 2y, 126d index trend/σ, −BIS REER vs 10y mean (+75 d), −CFTC NC net/OI z 3y (release time).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.