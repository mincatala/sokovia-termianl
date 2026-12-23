# Council round 1 · terminal-organizer

Audit of `index.html` (v46, 931 KB) against `docs/STRUCTURE.md` plan, from code + Playwright on localhost:8765 (30 hashes visited, 0 console errors).

## Plan status
| Step | State | Evidence |
|---|---|---|
| 1 Dead navigation | PARTIAL | F-bar fixed (`T BONDS`, no `R LAB`), `TOP/NEWS` → monitor. Still broken: `ECO` defined twice in `CMDS0`, the second (`cal`) wins, so ECO opens Calendar, not macro/eco; `LAB/REG/REGRESION/OLS` → `lab` (not in `VIEWS`, lands on Monitor); `DISPA` → `flow/disp` (no such tab); `VTAG.lab`; search entry "LAB REGRESSIONS…" still listed |
| 2 Orphans | NOT DONE | `v-top`, `v-scan`, `v-empr` still in HTML (~14 KB), in `route` map, in `SECT` (`scan`, `empr`) and in the digit-key map (`empr`); `flowRenderOld` (l.1379), `regRender`/`labGo` + `#lab-old` (l.1819–1883), `if(0)` blocks (l.1004, 3885, 3887) |
| 3 Repeated macro cells | PARTIAL | `cot` gone from liq. Still in `MXSEC`: fed `curva` + `subast`, fisc `tfn` + `subast` (auctions shown 3×: macro/fed, macro/fisc, bonds/supply; payroll taxes 2×). `SUBASTAS/AUC` → `macro/fisc`; search "Treasury auctions" → macro/fisc |
| 4 Brain reshaped | NOT DONE | `SECT.brain` has 7 tabs incl. `scan` and `mods`; side label "Brain (scanner)"; `#br-go` → `brain/scan`; h2/lead still describe only the scanner |
| 5 Regime · 6 Cross-asset · 7 Risk | DONE | tabs present; `#fx/corr` → `brain/xasset` redirect works; `heat/roll/#rp` removed |
| 8 Menu limits | NOT DONE | MACRO 9 entries (limit 7); PROBABILITIES group has 1 entry; 6 groups |
| 9 Settings | PARTIAL | one modal, but theme lives in `thm3` (and `thm`, `thm2` read at boot) apart from `uip`; the same panel has three names: "Look ›" (toasts/comments), "Settings › Colours" (THEME toast), "Theme, font and colours" (side menu) |
| 10 Wallets | DONE | no `walRender/wfol`; engine only keeps Polymarket wallets (prob/ball) |
| 11 Cmdty & FX | DONE | `SECT.cmdty` 4 tabs, `SECT.fx` 5, mnemonics present |

Other broken navigation found:
- F-bar shows `M MACHINES` and `T BONDS`, but `M` and `T` are not commands (D, B, G are). Letter labels promise something that does nothing.
- Dead (filtered) commands that silently do nothing: `N, NOTICIAS, SCAN, ESC, BLOQ, EMPR, EQS, FOCO, ERN, SEC, INS, CN`.
- Search index lists `SECT.scan` and `SECT.empr` tabs (SCANNER, BLOCKS, FOCUS, EARNINGS, SEC 8-K, INSIDERS, NEWS): each lands on Monitor.
- Documented but missing: `NOWC, NOWCAST, TRI` → `brain/tri` (STRUCTURE (d)); `brain/tri`, `brain/moves` have no mnemonic at all. `EA/EURO/ECB` from (d) also absent.
- OPEX shows twice: Calendar filter "OPEX EXPIRIES" (`cat:'venc'`) and Machines › FLOW CALENDAR (`flowCal`, 60-day flow table).

## Proposals (ranked)

**ORG-1 · Every key and command lands where it says** (step 1 finish) — S, risk low
- `CMDS0`: delete the second `ECO:'cal'`. In the `Object.assign`: `LAB/OLS` → `brain/xasset`, `REG/REGRESION` → `brain/regime`, `DISPA` → `sect/disp`, `SUBASTAS/AUC` → `bonds/supply`; add `M:'flow'`, `T:'bonds'`, `TRI/TRIANGLE/NOWC/NOWCAST` → `brain/tri`, `MOVES` → `brain/moves`, `N/NOTICIAS` → `monitor`, `SCAN/ESC` → `brain/moves` (after ORG-3), `EMPR/EQS` → `monitor`.
- `VTAG`: drop `lab`. `searchIndex()`: drop the `lab` screen row; iterate `SECT` only for keys in `VIEWS`.
- `route()`: explicit redirects `#lab` → `#brain/xasset`, `#top|#scan|#empr` → `#monitor` (today they fall through by accident).
- User: ECO opens the macro summary again; no command or search hit lands on the wrong screen.

**ORG-2 · Each table once in Macro** (step 3 finish) — S, risk low
- `MXSEC`: remove fed `curva`, fed `subast`, fisc `subast`, fisc `tfn`. One-line link in each place (`→ Bonds › Curve`, `→ Bonds › Supply`, `→ Jobs · real-time payrolls`).
- `searchIndex()` "Treasury auctions" → `bonds/supply`. `cellList` must ignore unknown keys still saved in `mxlay`.
- User: Fed screen shows dots + Taylor only; auctions live in Bonds › Supply.

**ORG-3 · Brain = models & risk, 5 tabs** (step 4) — M, risk medium
- `SECT.brain` = tri · regime · xasset · risk · moves. Move `runScan` output (`factorModel`, `backgroundForces`, `anomalies`) into the `moves` block; `#br-go` → `#brain/moves`. Drop `mods` (macro `mod` cells already show the same `MLX2.modulos`; `cerebro` models go to macro/fed `mod`, search already sends them there).
- `route()`: `brain/scan` → `brain/moves`, `brain/mods` → `macro/fed`.
- Side label "Brain · models & risk"; rewrite Brain h2/lead (today it describes only the scanner).
- User: five clear tabs; the word "scanner" means only the HL swing scanner on Monitor.

**ORG-4 · Menu within limits** (step 8) — M, risk medium
- `SCR`: Thermometer becomes cell `term` of `eco` (render `termPage` into it); Housing becomes cell `hous` of `grow` (keep its strip ids in the grow table). `route`/`mxRoute`: `#macro/term` → `#macro/eco` + scroll to `ms-term`, `#macro/hous` → `#macro/grow` + `ms-hous`; `TERM`, `HOUS` follow. Digit keys 1–7 follow `SCRK` automatically. Monitor `p-mac` header "· F2" → link to `macro/eco`.
- `SIDE`: PROBABILITIES entry moves into MARKETS (6 entries); `GTAG`/`VTAG.prob` → MARKETS. Result: 5 groups, max 7 entries.
- Check saved `mxlay` per-screen layouts for `term`/`hous` and the EA "US only" notes for those screens.
- User: shorter macro menu (7), one fewer group, nothing lost.

**ORG-5 · Delete orphans** (step 2) — M, risk medium (shared renderers)
- Remove `v-top`, `v-scan`, `v-empr` markup, their `route` map entries (`top/scan/empr`), `SECT.scan`, `SECT.empr`, the `empr` digit map, the `CMDS` filter regex.
- Before cutting, confirm Monitor `p-top` (news), `p-scan`, `p-emp` do not write into `#nw/#ncat`, scan or empr tables; keep shared functions, delete only page wrappers (`scanPage`, `emprPage` if unused).
- Remove `flowRenderOld`, `regRender`/`labGo`/`#lab-old` CSS (keep `adf()`/Engle-Granger if `xaCalc` uses them), the three `if(0)` blocks.
- User: nothing visible; ~40–50 KB lighter page.

**ORG-6 · One settings home, one name** (step 9) — S, risk low
- Boot: read `thm3||thm2||thm` once into `uip.thm`, then delete the three keys; `applyUI` writes only `uip`.
- Name the panel "Look" everywhere: side entry "Look (theme, size, colours)", THEME toast "more in Settings › Look". THEME button stays as the quick cycle. SRC keeps sources + engine keys only.
- User: theme survives reloads from one key; one name for one panel.

**ORG-7 · Flow dates into Calendar** — S/M, risk low
- Calendar gets a filter chip "FLOW" fed by `flowEvents(60)` (rebalances, vol-control, VIX expiry…) next to "OPEX EXPIRIES"; remove `flow/cal` tab (Machines 8 → 7 tabs); `OPEX` → `cal`, `#flow/cal` → `#cal`.
- User: one calendar for every date; OPEX no longer listed twice.

**ORG-8 · Navigation lint so it stays fixed** — S, risk none
- `tools/nav_check.js` (static, like `charts_smoke.js`): every `CMDS` target is a `VIEWS` view + existing `SECT`/`SCRK` key; no duplicate keys in `CMDS0`; every F-bar label letter is a command; every `SECT` tab has a side entry; groups ≤ 6, entries ≤ 7; `searchIndex` has no hash outside `VIEWS`. Add to the CLAUDE.md checks.
- User: nothing; prevents the next ECO/LAB-style regression.

Order to apply: ORG-1, ORG-2, ORG-8 (cheap, lock it in), ORG-3, ORG-5, ORG-4, ORG-6, ORG-7. Each keeps old hashes/mnemonics redirected and the three nav layers in step; then `node --check` + local server on Today, Macro, Brain, Charts.
