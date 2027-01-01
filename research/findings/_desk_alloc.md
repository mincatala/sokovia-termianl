# Desk · portfolio construction, 14 ETFs (PyPortfolioOpt + Riskfolio-Lib)

Run 2027-01-01 · SPY, IWM, EFA, EEM, TLT, IEF, SHY, LQD, HYG, TIP, GLD, VNQ, DBC, UUP · Yahoo adjusted closes · 2008 on · monthly rebalance on the first session's close with 252 sessions of history, weights drift in between, 2 bp per unit traded · long only, 35 % cap for min variance and CVaR. Daily returns in findings/_desk_alloc_returns.csv (`desk tear` any column).

| Method | Return/yr | Vol | Sharpe | Max DD | Turnover/month | 2022 | Covid (20 Feb-23 Mar 2020) | vs 1/N: DSR | boot p |
|---|---|---|---|---|---|---|---|---|---|
| 1/N | 5.2% | 9.1% | 0.60 | -28.5% | 0% | -11.8% | -16.2% | nan | nan |
| inverse vol | 2.9% | 4.0% | 0.74 | -11.8% | 3% | -8.3% | -7.4% | 0.00 | 0.984 |
| min variance (LW) | 2.5% | 2.4% | 1.06 | -4.6% | 6% | -2.3% | -2.6% | 0.00 | 0.950 |
| HRP | 1.7% | 1.6% | 1.03 | -5.4% | 5% | -3.9% | -0.3% | 0.00 | 0.977 |
| risk parity (Riskfolio) | 3.4% | 3.5% | 0.97 | -9.1% | 4% | -5.3% | -6.3% | 0.01 | 0.930 |
| min CVaR (Riskfolio) | 2.0% | 2.6% | 0.80 | -5.5% | 15% | -2.4% | -2.5% | 0.00 | 0.968 |

Read: these are risk tools, not edge. A method «beats» 1/N only if the Sharpe of its daily excess over 1/N clears the DSR bar (0.70, over the 5 alternatives) and the bootstrap p < 0.05. Lower vol with the same Sharpe is what risk-based weights are expected to give. The terminal's Brain › RISK keeps the user's own portfolio; nothing here changes it.

Not investment advice.
