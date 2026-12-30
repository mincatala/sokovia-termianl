# Level up · ORG (terminal-organizer)

## One idea: every number has one home, one status and one age

**What it is.** A single registry of what the terminal shows, `HOME` (in the page, next to `EVID`): one row per reading a trader looks at (series, KPI, model, rule), with `home` (the one view/section where it lives), `src` (engine doc or file), `need` (which `live/*` doc it requires), `ev` (tested / descriptive / refuted / untested, from `EVID`), `asof` and `stale` limits. Every panel renders the reading through one helper (`homeCell(key)`): value + age + evidence dot, or the one standard empty state naming the missing source. Anywhere else the same key appears only as a link «→ home». `nav_check` gets a new section: it fails if a key is rendered as a value in two places, if a refuted key reaches Today / alerts / morning note / SOKO, or if a tab has no reading with data in the public copy.

**Why it lifts the whole terminal.** A professional reads a screen for trust before content: is it current, where is it from, has it been tested, where do I look for it. Today those answers are spread over `EVID`, `emptyState`, `setMode`, `tdEngLine`, `brQ` and hand-made links and every council finds the same bugs again (recession in 4 places, Taylor twice, 22 empty routes, refuted rules counted on Today). The registry turns those into one rule the build checks, so duplicates and silent fallbacks stop coming back.

**What it replaces or removes.** The ad-hoc duplicates (B3, B5, B8, B9, B10 become registry rows); per-view empty blocks; the planned `SECNEED` map; repeated readings in Macro cards, NETWORK and Monitor. No new screen.

**Effort.** M-L: registry and helper S; migrating readings by view over 3-4 releases (Today, Brain, Macro first).

**How we know it worked.** `nav_check` reports duplicate values = 0 and refuted keys on Today = 0; QA sweep empty routes on the public copy from 22 to under 5; the next council finds no «shown twice» item; «where is X» has one answer.

It adds no signals, only provenance.
