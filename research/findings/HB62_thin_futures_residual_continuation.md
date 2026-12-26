# HB62_thin_futures_residual_continuation · Thin futures continue their own idiosyncratic move in the next session (partial adjustment where institutions cannot trade)

Run 2026-12-26T10:48:46+00:00 UTC · status **rejected** (DSR 0.49 < 0.95; PBO 0.64 > 0.3; bootstrap p 0.188 > 0.05)

Hypothesis: In futures markets too small for institutional capital (oats, rough rice, orange juice, Class III milk,
feeder cattle), a large hedger's order (a miller, an exporter, a juice processor, a feedlot) cannot be filled in one day
without moving the price, so it is worked over several sessions (Kyle 1985 order splitting; Amihud-Mendelson 1987 partial
adjustment). The part of today's move that the liquid related markets do not explain (the residual against corn, wheat,
soybeans, live cattle, softs and the real) is therefore partly the start of a flow that continues tomorrow. In liquid
markets the same residual is absorbed at once. Theory comes first (House of Arbitrage: Price Discovery, Liquidity &
Transaction Costs, 'fish where the institutional boats cannot'); the factor scan of 26 Dec 2026
(research/checks/r2_thin/scan.py, 2001-2025, 2026 not looked at) is disclosed: the residual's next-session continuation
was positive in both halves in oats, rice (second half only), orange juice, feeder cattle and lean hogs, about zero in
the liquid grains and in milk, and it survived an entry at the session's average price, so it is not an opening-print
artefact. The overnight gap carries the stale-price catch-up to the factors, which is not tradable and is not used.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.217139 |
| Return / vol (ann.) | 0.007836 / 0.036088 |
| Max drawdown | -0.106029 |
| Newey-West t | 0.86092 |
| DSR (3 trials) | 0.485752 |
| PBO | 0.6405 |
| Subperiod Sharpes | [0.418324, 0.074952, 0.20054] |
| Bootstrap p | 0.187812 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-24 21:00:00; best config on it: `k2.0`. Configs tried this run: 3.

Thin futures ['ZO=F', 'ZR=F', 'OJ=F', 'DC=F', 'GF=F']: residual vs liquid factors, next session open->settle. Full-sample Sharpe at 2x costs {'k1.0': -0.1, 'k1.5': -0.07, 'k2.0': -0.04}. Net bp per trade by market {'k1.0': {'ZO=F': 11.4, 'ZR=F': -0.2, 'OJ=F': 9.7, 'DC=F': -23.2, 'GF=F': 0.0}, 'k1.5': {'ZO=F': 11.6, 'ZR=F': 10.4, 'OJ=F': -1.8, 'DC=F': -20.8, 'GF=F': -2.0}, 'k2.0': {'ZO=F': 22.0, 'ZR=F': 15.3, 'OJ=F': -2.6, 'DC=F': -20.1, 'GF=F': -4.2}}.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.