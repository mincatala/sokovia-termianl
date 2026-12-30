# v65 · Level up · UX inspector

## One big idea: a provenance contract for every number

**What it is.** Every value the terminal shows (print, forecast, grade, z-score, probability) goes through one renderer fed `{v, unit, src, asof, bench, status}`. It shows the same things everywhere: unit, date, source badge, age colour, and for a grade, the benchmark it was earned against. Click a number, or press `i`, and one small inspector opens with the source, time known, last update, benchmark and, if the value is missing, the reason (needs engine / free key / not in public copy). A number without `src` and `asof` does not render. The contract's empty state renders in its place.

**Why it lifts the whole terminal.** This council's worst findings are numbers that claim more than they know. Five A grades have no consensus check. The calendar looks complete but holds 0 US releases. Today counts rejected rules. «Last session» sits over rates that are 5 days old. 27 routes show ad-hoc dashes. A trader asks of every number «from where, as of when, against what?»; established terminals answer it the same way everywhere, Sokovia does not. One contract turns B2, B3, B5, B6 and B18 into one rule and keeps new screens from repeating these faults.

**What it replaces.** The per-screen `emptyState` variants, the scattered age chips and badges, the «How valid» lines that repeat source text, and the duplicate date formatters (`perFmt` becomes the only one). No new screen. Brain gains a guard: no grade without its benchmark.

**Effort.** L in total, in steps that each ship on their own: renderer and inspector (S-M), then Today, TRIANGLE and NETWORK (M), then the other views one at a time, each checked with `qa_sweep`.

**How we know it worked.** A new `qa_sweep` check counts numeric text outside the contract, with 0 as the target on migrated routes. Also 0 grades without a benchmark label, 0 bare dashes on `.nodata` routes, and after a week, Pau confirms his morning routine raised no «where is this from?» question.

«Not investment advice» stays. Charts, snapshot automation and the scanner are untouched.
