# Edge thinking, 26 Dec 2026 (before any new data look)

Thesis: our edge can only come from structural constraints (mandates, benchmarks, tax, accounting dates) that force big players to trade at known times, harvested with cheap futures at small size. We have no information, speed or processing advantage. Not investment advice.

## Tools
1. First principles, comparative advantage (0-5): information 0, processing 1, behavioural 1, structural constraint 4 (no benchmark, no quarter-end reporting, patient), risk bearing 3 (can hold 3-day event risk), cost/speed 1, liquidity provision 2 (small size). Loser must be a mandated trader: index trackers, hedgers on fixed dates, tax sellers, issuers paying concessions.
2. Inversion: guaranteed failure = scan many calendar days, add variants after results, ML on 300 points, look at the holdout. We did scan calendar days (H25, scans 25-26 Dec) and ML (HB10, HB19); stop.
3. Pre-mortem for a new calendar edge (12 months on, failed): already arbitraged (40 %), small effect swamped by costs/news (30 %), multiple testing artefact (20 %), regime change in the flow (10 %). Early signs: first 3 trades below the mean, effect moving earlier in the window.
4. Outside view: a single researcher finding a new structural edge that survives a strict gate: prior ~5-10 %. Our record (~45 hypotheses, 1 pass, 2 near misses) matches it.
5. Bayesian update: with ~12 events a year and Sharpe ~0.5, a 1-year holdout has power ~25 %; a rejection on the holdout (HB15) is weak evidence against; a pass would be weak evidence for. Small edges cannot be confirmed fast.
6. Steelman: month-end extension is a real mandated flow; other mandated flows with dates exist (index rebalances, dividend reinvestment, hedge resets, commodity rolls). Red team: the big ones are known since the 1990s-2010s and arbitraged to near costs; what remains is what we found (month-end Treasuries), and its 2026 was bad.
7. Second-order: if month-end Treasuries keep working, more front-running moves the move to days -5/-6; watch that, it is the kill sign.
8. Falsifiability: see directions.
9. Bias check: sunk cost (wanting a second strategy after 45 tries), narrative after results (2026 "just bad luck"), over-skepticism (can a 12-event holdout ever pass? only with Sharpe > ~1).

## Directions (at most 3)
1. Validate what we have: ZF month-end paper/real in 2027 with 1 contract. Payer: index trackers. Value if true ~1,400 EUR/yr per ZF. Question: is 2027 net P&L > 0 and is the day -1 share of the move still > 50 %? Kill: 2027 < 0 and 2026 < 0 (two years) or the move shifts to days -6..-4. Time: 12 months.
2. HB15 FX month-end hedge reset, re-test unchanged on 2027 data only. Payer: hedged foreign holders of US equities at the WM fix. Value if true small (Sharpe 0.75 at ~2 % vol). Question: holdout 2027 Sharpe > 0 with the registered rule. Kill: <= 0. Time: 12 months.
3. Japan dividend reinvestment (Nikkei 225, end of March and September): passive funds buy futures on the last cum-dividend day to reinvest dividends they accrue. Payer: index funds with a fixed date and size. Value if true: ~2 events/yr, small. Question: does the Nikkei beat its average on the last cum-dividend day and give it back on the ex day, in 2000-2012 and 2013-2025? Kill: either half with the wrong sign. Time: 1 day. Low power (about 50 events).

## Stop doing
Calendar-day scans, ML filters on monthly samples, variants of rejected ideas, looking at 2026 before registering.

## Stop date for the search: 9 Jan 2027.
