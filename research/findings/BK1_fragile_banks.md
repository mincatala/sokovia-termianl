# BK1 · Weak balance sheet, stock not punished (30 Dec 2026) · REJECTED

Pre-registration: `research/checks/banks/PREREGISTRO.md` (written before results). Code: `research/checks/banks/fragile.py`.
Data: the FDIC bank score of Sectors › BANKS (zip «Monitor bancario», 2006-2026), asset-weighted per listed group
(the engine's `BK_TICK` mapping), known at quarter end + 60 days; Yahoo adjusted closes of the 316 groups listed today
(survivorship: SVB, First Republic, Signature… are missing, which works against finding the effect). 79 quarters,
242 groups a quarter on average. Outcome: next 63 sessions minus KRE.

| Test | All | 2006-16 | 2017-26 | Placebo p |
|---|---|---|---|---|
| B1 rank IC score → outcome | −0.031 (t −1.69) | −0.038 (t −1.49) | −0.024 (t −0.89) | 0.002 |
| B2 weak fifth, 3-month return above median, minus rest | −0.9 % (t −1.45) | −1.1 % | −0.7 % | 0.05 |
| B3 strong fifth, 3-month return below median, minus rest | +0.9 % (t 1.83) | +1.0 % | +0.9 % | 0.10 |
| B4 interaction score × past return | +0.06 (wrong sign) | +0.13 | −0.02 | 0.99 |

Weakest fifth minus strongest fifth: −0.8 % a quarter, negative in 59 % of quarters; the big gaps are 2008-10 and Q4 2022.
None reaches p < 0.05 in both halves, nothing survives Bonferroni ×4, and a 30 bp round trip eats most of B2/B3.
Verdict: the direction is right (weaker balance, slightly worse stock) but there is no tradable edge, and «weak balance,
stock holding up» is no worse than other weak banks. The terminal shows the two presets as lists to read, marked refuted.
