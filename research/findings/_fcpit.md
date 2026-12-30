# TRIANGLE scored on first prints (25 Dec 2026)

Pau: «the data should be compared with what actually came out, not with the revised value, and the naive guess is arbitrary». `research/sokoresearch/fcpit.py` (`python -m sokoresearch fcpit`) rebuilds four release models of `collector.mjs` point in time, using `polymacro.pit_forecasts`:
- inputs are the ALFRED vintages and weekly series public 24 h before the release;
- the model is re-estimated at every release;
- the target is the **first print**.

Benchmarks, weakest to strongest: the last print, a **simple rule** (12-month average of m/m for CPI and core, 3-month average for payrolls, unchanged for the unemployment rate) and **Polymarket's implied consensus** (the mean of one multi-bucket event, 24 h before, late 2024 onwards). Grades: A = beats the rule with a Diebold-Mariano p < 0.05 after Bonferroni ×4. No trial is spent: this checks the models, it is not a strategy.

| Model | Releases | Miss: Sokovia / rule / last print | DM p vs rule (adj.) | Grade (was, on revised data) | vs consensus: n, miss Sokovia / consensus | Calls the surprise |
|---|---|---|---|---|---|---|
| Headline CPI m/m | 124 (2015+) | 0.19 / 0.26 / 0.31 pp | 0.005 (0.020) | **A** (A) | 20: 0.15 / **0.12** | 35 % of 20 |
| Core CPI m/m | 230 (2006+) | 0.10 / **0.10** / 0.12 pp | 0.61 (1.0) | **C** (B) | 6: 0.07 / 0.06 | 1 of 6 |
| Payrolls | 92 (2017+) | 130 / 139 / 153 K | 0.24 (0.98) | **B** (A) | 24: 96 / **83** K | 50 % of 24 |
| Unemployment rate | 233 (2006+) | 0.15 / 0.17 / 0.17 pp | 0.025 (0.099) | **B** (A) | 21: 0.10 / **0.09** | 52 % of 21 |

Reading:
- **There is something predictable against simple rules,** clearly for headline CPI (gasoline is known before the release) and weakly for payrolls and unemployment (claims, ADP). Core CPI is not more predictable than its own 12-month average.
- **None beats the consensus,** and Sokovia's gap to the consensus does not call the direction of the surprise (35-52 %, a coin or worse). This agrees with H10: the market is better calibrated. The release models are a reference for what the data alone say, not an edge on release days.
- Revisions matter for payrolls: over the recent releases where both values exist, the same forecasts miss the first print by 115 K and today's revised value by 135 K.
- Caveats:
  - Claims and pre-2022 ADP are today's vintage.
  - The consensus is Polymarket's, not the economists' survey (no free history), and covers only 6-24 releases.
  - Rounding: first prints are computed from index levels.

The page loads `fcpit.json` (Brain › TRIANGLE and RECORD; the grades of these four models come from it). Rebuild it after new releases with `python -m sokoresearch fcpit`. Not investment advice.
