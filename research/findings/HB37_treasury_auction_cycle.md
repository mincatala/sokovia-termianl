# HB37_treasury_auction_cycle · Treasury auction cycle: yields rise into 10y and 30y auctions and fall after, as dealers absorb and then distribute new supply

Run 2026-12-26T09:05:30+00:00 UTC · status **rejected** (DSR 0.49 < 0.95; PBO 0.68 > 0.3; bootstrap p 0.128 > 0.05)

Hypothesis: Primary dealers must bid at every Treasury auction and investors have limited risk-bearing capacity, so the
market cheapens in the days before a large auction to make room for the new supply and richens after it as the supply
is distributed (Lou, Yan and Zhang 2013, RFS). Short duration in the 5 days before a 10y or 30y auction and long in the
3 days after earns a positive return. Mandatory mechanism: dealers' obligation to absorb supply on a fixed calendar.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.223905 |
| Return / vol (ann.) | 0.004169 / 0.018618 |
| Max drawdown | -0.065749 |
| Newey-West t | 1.188976 |
| DSR (4 trials) | 0.493673 |
| PBO | 0.6835 |
| Subperiod Sharpes | [0.823676, -0.307977, 0.012217] |
| Bootstrap p | 0.127872 |
| Placebo p | 0.006645 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `30_ls`. Configs tried this run: 4.

FRED CMT yields, r = -D dy; 10y/30y auction dates from TreasuryDirect.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.