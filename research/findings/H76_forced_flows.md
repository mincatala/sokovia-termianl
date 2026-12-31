# H76 · Forced buyers and sellers in Treasuries (31 Dec 2026)

Pau: follow the agents who are forced to buy or sell (Jha, «Interest Rate Markets»: supply and demand in rates). Family fixed before looking; scripts and output in `/mnt/project-files/oil-sesion/flujos/` (h76.py, h76b.py).

Data: SHY / IEF / TLT / SPY adjusted closes (Yahoo, no futures roll) 2002-08 → 2026-12; Note/Bond auction dates from fiscaldata (`auctions_query`). Signals are calendar-known in advance (auctions announced about a week before, month ends fixed). Costs 2 bp per unit turnover (4 bp SPY−TLT).

| Leg | Who is forced | Rule | Sharpe all | 2002-13 | 2014-26 | 2023-26 |
|---|---|---|---|---|---|---|
| F1 auctions | dealers absorb new supply (Lou, Yan & Zhang 2013) | short IEF/TLT t−4..t−1, long t+1..t+4 by tenor, month-end days excluded | 0.74 | 0.56 | 0.88 | 0.61 |
| F2 month-end | index funds extend duration | long IEF+TLT last 2 business days | 0.89 | 1.33 | 0.43 | 0.76 |
| F3 rebalancing | balanced funds / pensions rebalance | −sign(MTD SPY−TLT at day −5) × (SPY−TLT) last 5 days | 0.49 | 0.41 | 0.58 | 0.28 |
| F3 placebo | same rule mid-month | | −0.03 | | | |
| Combined, equal risk | | | 1.22 | 1.37 | 1.09 | 0.97 |

- 24 of 25 years positive; legs uncorrelated (|ρ| ≤ 0.01); correlation with TLT 0.20. At 10 % vol: 12.2 %/yr, max DD −19.8 %.
- BH-FDR q 0.10: 11 of 15 event tests pass (h76_resultado.txt).
- DSR: 0.75 against this family (N 40), 0.08 against all 403 registry trials. Not a gate pass.
- Strongest argument: the effects were published on pre-2009 data and still hold after 2014 (out of sample from the papers). Month-end has weakened.
- No untouched holdout (2023-26 was seen in the same run). Next: frozen forward record from 1 Jan 2027, then ZN/ZB futures with real roll and execution at the 15:00 ET bond close.

Verdict: **candidate** (descriptive, strong prior, not promoted). Nothing added to the terminal.
