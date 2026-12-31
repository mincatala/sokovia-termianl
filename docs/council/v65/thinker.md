# Council v65 · THK · thinker (usefulness and truth)

Looked at 54 in-scope routes on the public copy (port 8764, 1600×900, Playwright, 0 console errors) and read `rulesEval`, `fcGrade`/`consScore`, `tdPrints`, `emptyState`, `setMode`, `tdEngine`, `akToday`, `edge.json`, `research/findings`. Not investment advice.

## Summary
1. **The terminal says more than its research shows, in 4 places.** 4 of the 10 «divergence» rules repeat claims the gate rejected (HB41, HB40, H24, HB34/HB43). Two of those 4 are the «2 active divergences» shown on Today, NETWORK and in SOKO's context. When `fchist` is missing, core PCE, claims and retail show **A**, although v62 graded them C against the consensus. EDGE (`edge.json`, 25 Dec 08:39) reports 46 hypotheses, 341 trials and «nothing has passed». The registry actually holds 110 hypotheses and 686 trial lines, and HB13 passed (not promoted).
2. **The question Pau asks first (what is coming, and how big can it move) has no good answer.** The calendar has no CPI, payrolls or FOMC in the next 28 days, but it does list Nigeria's election. All 9 TRIANGLE cards say «date not in this week's calendar». v57 idea 2 (expected move) and the FOMC dates are still open.
3. **Failures are hard to see.** 23 of 54 routes are empty on the public copy (FX 5/5, Commodities 4/5, Machines 6/8, Brain 4/6). `emptyState` (27 calls) never reads `S.status`, so a source that returns 403 shows «Waiting for the engine…» forever. Source state lives only in memory, and 9 source names are in Spanish.

## Proposals

**THK-1 · The divergences carry their evidence** (S, low risk)
- What changes: give each rule in `rulesEval` an `EVID` key (`rule/be-pce`, `rule/credit`, `rule/tp`, `rule/oil-be`, …).
- The 4 rules with rejected findings (rule 1 → HB41, rule 3 → HB40, rule 9 → H24, rule 10 → HB34/HB43) lose their predictive «why» sentence (for example «Credit tends to lead equities», «the kind of rate rise that hurts equities most»). They stay in NETWORK › Now as a data line with a × badge.
- Those 4 rules also drop out of the Today KPI, the Alerts card, `tdCopy` and `akToday().divergences`.
- Rewrite the Sahm line «has not failed since 1970». It triggered in 2024 with no recession.
- Add one line to `AK_SYS`: «Quote the research status (EVID) of any rule you cite.»
- Why: the only alert-like items on Today right now (HY percentile 93 with VIX 17; 5y breakeven 2.16 vs core PCE 3.26) are exactly the rejected ones.
- Removes: the predictive sentences.

**THK-2 · Grades never fall back silently** (S, low)
- `fcGrade`: for the models in `CONS_K`, when `consScore` is null, show the static grade from `fcpit.json` (C, 26 Dec) or «— · needs fchist», never the naive A.
- The Fed policy row is graded against «no change» (A). Against the market's own 2-year it is not better: `pRaw` 0.24, so it should be B.
- The «MARKET VS SOKOVIA +1.6 moves» tile is the Kim-Wright 2-year premium (0.42 pp) by construction. Label it «term premium», not a disagreement.
- Why: TRIANGLE's headline tile and 5 cards claim a skill that the research measured as absent.

**THK-3 · EDGE shows the real state of the research** (S-M, low)
- `python -m src.pipeline report` reads both gates (sokoresearch `research/registry/trials.ndjson` + `findings/*.json`, and the EdgeLab ledger).
- `edgeGate` shows `edge.json.at` and turns amber when any findings file is newer. `nav_check` fails in that case.
- Correct HB13's status to «passed gate · not promoted (lost money raw in 2026)», and HB46's to «passed on a data artefact».
- Fix the `EVID['edge/ledger']` note («All … rejected» is false).
- Add one «Forward tests running» row with its dates: HB49 FOMC 2026-27, HB20 Mar/Sep 2027, scanner T1/T2 31 Mar 2027.
- Why: EDGE is the honesty screen, and it is now the stalest one.

**THK-4 · Source health that persists and reaches the empty states** (M, low; v57 idea 3, still open)
- Engine: `status()` also keeps `{state, msg, lastOk, lastErr}` per source → `live/health` (small doc, added to `DOCX` and `build_snap.py`).
- Page: `emptyState(what, need, src)` names the failing source and since when, e.g. «Cboe answers 403 since 18 Dec». `#mode`'s tooltip and `tdEngLine` list failing sources.
- Translate the 9 Spanish source names (Mercado, Sectores, Tesoro y Fed, Calendario económico, Bloques HL, IA local, ETF apalancados, Nasdaq resultados, Polymarket cadena).
- Why: Pau cannot tell «engine off» from «source broken».
- Removes: the generic «Waiting for the engine…».

**THK-5 · Official release and FOMC schedule** (M, medium: engine work; **feature #1**)
- The engine reads the BLS and BEA release schedules and a static FOMC list. `research-hist/fomc_scheduled.csv` already holds 2026-27, and federalreserve.gov is blocked only from the container.
- Items merge into `ecal` with `src:'off'`. The FF consensus attaches when that week arrives.
- These items feed Calendar, Today › Next 72 h, the TRIANGLE card dates (`triCard`), the F3 chip (`calFc`, today limited to FF) and HB49's forward test.
- Why: the decision before a trade is «which print, when, what is priced». Today the terminal cannot answer «when» beyond Friday.
- Removes: the «date not in this week's calendar» line on every card.

**THK-6 · Expected move instead of 1-year σ** (M-L, medium; **feature #2**; v57 idea 2, still open; no new screen)
- Today › «2 · Biggest moves»: z = move ÷ expected σ from HAR(1,5,22) plus VIX/MOVE/OVX (the `oilXR` method) for about 12 assets.
- Add a column «tomorrow ±1σ», widened by the shrunk F3 ratio on CPI, payrolls and FOMC days (THK-5).
- Freeze it at the close and score it: show the 68 % hit chip, and hide the band when it falls outside 62-74 % (the same rule as `cmdty/oil/xr`).
- No GEX factor, because H23 found it adds nothing.
- Why: size, not sign, is the only kind of claim that has survived (F3, H23, `oilXR`). It answers «how big can this get», a question about position size and stops.
- Removes: the 1-year-σ z. Later, `oilXR` becomes a client of the same code.

**THK-7 · Today's counts tell the truth** (S, low)
- `tdPrints`: «new» counts only prints whose release time falls inside the window. Today it reports 132 «new data prints» on a first open, from a 7-day-old copy.
- `rowStats`: rank level series (`t` ≠ yoy, e.g. Nominal GDP +8.6σ, federal debt +2.6σ) on the change in their growth rate, not the change in level. Trend makes level z-scores lead the table.
- The KPI and the morning note follow the same rule.
- Why: card 1 is the first thing Pau reads every morning, and its top rows are artefacts.
