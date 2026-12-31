# Edge board · 6 · Thinkers' synthesis and the amended focus (24 Dec 2026)

Four thinking-only members (`5-thinker-*.md`: first principles, pre-mortem, base rates, red team) read the board's
focus (`4-enfoque.md`). No data was touched and no trial was spent. Verdict: **amend, don't replace.** Not investment advice.

## What the thinkers found
1. **We asked the wrong question.** "Which public signal has a stand-alone directional Sharpe?" can only find
   information or processing edges, and those are exactly where a single retail researcher is weakest (scores 0-1 of 5).
   Pau's real advantages are different: no benchmark, no redemptions, no career risk, tiny capacity, patience, and
   Spanish/EU market access and tax residency.
2. **"Nothing passed" says little about small edges.** At a true Sharpe of 0.3-0.5 the gate catches a real edge only
   5-15 % of the time, so 23 rejections are close to 50/50 between "no edge" and "the gate could not see it".
   They do rule out big ones: a public slow idea worth Sharpe ≥ 1 is now under 2 %. Nobody has measured the gate's power.
3. **"Predict size, not sign" is a utility, not an edge.** VIX already prices volatility, HAR + VIX is hard to beat,
   vol-managed books often fail out of sample, and in Spain each de-risking sale of an ETF is taxable. Expected value
   about +0.1 Sharpe; it names no loser.
4. **Biases still active:** sunk cost (the terminal decides which questions get asked), a story written after the
   results ("size not sign"), unaudited survivorship (today's 235 HL perps and 46 ETFs: H19 most affected), and
   confusing risk premia (H7, H18, funding carry) with skill.
5. **Most likely failure (pre-mortem, guesses):** attention drifts back to terminal screens (45 %); A passes but is
   worth ~0.1 Sharpe and becomes a screen (35 %); recorder data has gaps or is never read (30 %).
6. **Priors for a usable net result within 18 months (guesses):** A ~20 % (3 % as alpha), D ~12 % after access,
   B ~3 %, E ~2 %, C ~2 %. About 40 % for at least one usable result, about 5 % for true alpha.

## The amended focus
0. **A stop date.** If nothing is promoted by **30 June 2027**, alpha research ends and the terminal's job is risk
   and forecasting, not alpha. Review the pre-mortem's warning signs on **31 March 2027**; two or more fired → stop and rethink.
1. **Measure the gate before fixing it (0 trials).** Simulate strategies with a known Sharpe (0, 0.3, 0.5, 1.0) at
   our sample lengths and costs and record how often each passes. Then the three code fixes (variants keep the
   parent id, single pre-registered rule skips PBO but must pass holdout/forward, void runs leave the variance),
   capped at one week. Thresholds unchanged. Every hypothesis file gets `payer` and `euro_value_if_true`.
2. **New line, where Pau has an advantage: structural Spanish/EU niches** (first principles). Three pre-registrable questions, data built by hand from CNMV filings, BME notices and index press releases:
   * Spanish tender offers (OPAs) and small merger arbitrage, 2005-2025: excess over the 12-month Letras yield ≥ 3 pp net, worst losses shown next to the mean.
   * Index deletions (IBEX 35, IBEX Medium Cap, STOXX 600): 60-day return vs the sector after the effective date, larger in the least liquid third.
   * Scrip-dividend and rights-issue rights on BME: does the right's price stray from its theoretical value by more than the spread?
   These are too small for funds, which is what protects them. Kill each if the first pre-registered test fails.
3. **A, demoted to one test behind a paper check.** First compute, on paper, the QLIKE gain a vol-targeted UCITS
   book needs to beat its own rebalancing cost and tax. If above 10 %, cancel A without a trial. Otherwise one
   config: kill if QLIKE gain < 3 %, DM p > 0.05, or the book gains < 0.05 Sharpe without cutting max drawdown > 10 %.
4. **The owner's own judgement, frozen.** A log of Pau's calls (about 5 a week, before the event), scored by Brier
   against Polymarket or consensus. Kill if after 60 resolved calls the skill is ≤ 0 or its 90 % interval includes 0.
5. **Recorder additions only if under a day of engine work** (HL L2 book + trades, `impactPxs`/`premium`, weekly
   ForexFactory consensus), with a weekly integrity check. This keeps B and E alive at no trial cost.
6. **D (funding carry)** only if access and tax from Spain are answered by **28 February 2027**; else dropped.
   **C (Polymarket MM)** dropped. **H19/H2** become kill switches after a survivorship audit, not confirmations.
7. **House rule:** no new screens that depend on research until something passes; at least 60 % of hours on research.

## Effort for the next 3 months (base-rates thinker, adjusted for the new line)
Gate power + fixes 10 % · Spanish/EU structural niches 30 % · A (paper check, then one test) 25 % · recorder 10 % ·
judgement log 5 % · D (only after the legal answer) 10 % · reading and the March review 10 %.

## Owner questions
1. Approve the gate work in step 1 (power simulation, then the three fixes, thresholds unchanged)?
2. Start the Spanish structural line (step 2)? It needs hand-built datasets and a Spanish broker that reaches BME rights and OPAs.
3. Do you want the frozen judgement log (step 4)? It only works if you write the calls yourself.
4. Can you legally use Hyperliquid perps from Spain, and how is funding taxed? (gates D and B)
