# H30_factor_residual_reversal · Fade the part of an ETF's move that stocks, bonds, dollar, credit, gold and commodities do not explain

Run 2026-12-24T14:47:03+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.999 > 0.05)

Hypothesis: Each ETF's daily return is explained by six tradable factors (SPY, IEF, UUP, GLD, DBC, HYG), betas from a
rolling 252-day regression known the day before. The rest is the residual: the move the factors do not explain.
When an ETF's residual over the last L days is large (z-score beyond a fixed entry level against its own 60-day
residual volatility), it tends to come back: holding the ETF against its residual, hedged with the factor betas,
for one day at a time, earns money net of costs out of sample. Benchmark zero (market and factor neutral).

Why someone pays for it: This is the video's step 3 applied to the attribution: the factor model is the expectation, the residual is the
gap between price and expectation, and mean reversion trades it. Payer: liquidity demanders who move one ETF
(creation/redemption flows, country or sector rebalancing, stale NAV arbitrage) and pay the providers who absorb
it (Avellaneda and Lee 2010, statistical arbitrage on ETF residuals; Lehmann 1990 short-term reversal).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.908418 |
| Return / vol (ann.) | -0.090783 / 0.099935 |
| Max drawdown | -0.652192 |
| Newey-West t | -3.20853 |
| DSR (4 trials) | 2.6e-05 |
| PBO | 0.174 |
| Subperiod Sharpes | [-1.46836, -0.633258, -0.893187] |
| Bootstrap p | 0.999001 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `L10_z1.5`. Configs tried this run: 4.

Gross vs cost per year by config: L5_z1.0: gross 5.0%, cost 14.8%; L5_z1.5: gross 5.0%, cost 17.0%; L10_z1.0: gross 4.6%, cost 11.4%; L10_z1.5: gross 5.0%, cost 13.6%. Universe 39 ETFs, factors SPY, IEF, UUP, GLD, DBC, HYG, betas 252 days, residual vol 60 days.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.