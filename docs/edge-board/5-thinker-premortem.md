# Edge board · 5 · Thinker 2: inversion, pre-mortem, bias check

24 Dec 2026. Thinking only: no data touched, no trials spent. Probabilities are guesses. Not investment advice.

## 1. Inversion: how to guarantee we never find edge

| Way to guarantee failure | Do we do it? |
|---|---|
| Use only free public data that every fund already has | **Yes.** 22 of 23 hypotheses use public backfills. The recorder (23 Dec) is the first exception. |
| Use daily bars, where public information has already been priced | **Mostly.** Only H17, H21 and H21b go below a day, and they show the money is made inside the day. |
| Test textbook ideas (trend, carry, momentum, COT) | **Yes:** H5-H9, H18-H20. |
| Never name who loses to us | **Yes, until the board.** No TOML has a "payer" field. |
| Build screens before there is any edge | **Yes.** The terminal reached v44 before the research database existed (v45). |
| Count the terminal as progress on edge | **Partly.** A Bloomberg-style screen feels like being a pro. It says nothing about P&L. |
| Sunk cost: keep looking for edge "in the terminal's data" because we built it | **Yes.** The owner's own framing is "with the terminal's data". |
| Run many variants so the DSR budget eats any real signal | **Yes:** 210 configs, and H5 alone has 27. |
| Compete on speed from a home PC | Not yet. Recorder-based ideas (B, E) would do exactly this. |
| Never trade, so execution costs stay a guess | **Yes.** Every cost is assumed. |
| Use a gate no realistic retail edge can pass | **Unknown.** Nobody has measured this. See §3. |

Seven of the eleven are fully true. The recommended focus fixes three of them: it names the payer, it starts recording data, and it stops sweeping variants. It does not fix public data at daily frequency, the screen-building habit, or the unknown power of the gate.

## 2. Pre-mortem: it is Dec 2027 and the focus failed

These causes are not mutually exclusive, so the probabilities do not sum to 100.

1. **Attention drift into terminal work (45 %).** Engine fixes, themes and QA sweeps feel productive, so they push the research out. After 23 rejections the owner tires and the work stops.
   *Early warning:* in Jan-Mar, `index.html` and `collector.mjs` commits outnumber `research/` commits, or 4 weeks pass with no registered test.
2. **A passes but is worthless, or becomes a screen (35 %).** QLIKE improves by 3-5 %, and the risk-sizing rule then adds about +0.1 Sharpe (we predicted that ourselves). A Brain "vol forecast" tab ships and gets counted as success.
   *Early warning:* no euro value or kill criterion is written into the A TOML before the run. The gain sits in 2020 and other vol crashes. Someone proposes a screen before stage 2.
3. **The recorder data is unusable when we need it (30 %).** The PC is off on key days, the schema changes silently, and the files are never compacted or read. In 2028 we find 60 % coverage with gaps in exactly the cascade days.
   *Early warning:* uptime below 95 % in January, no weekly integrity report, nobody has opened the L2 parquet by March.
4. **"Fix the gate" turns into "loosen the gate" (20 %).** A single pre-registered rule gets chosen after we have already looked at the data, passes the PBO exemption, and then dies in the forward register.
   *Early warning:* any threshold change, or a rule written after a whole-sample look. More than 4 new ids a quarter. Gate edits made in the same week as a test.
5. **D is blocked or blows up (25 %).** Either access or tax rules out Hyperliquid for Pau, or funding falls to cash level once the trade is crowded, or a venue or ADL event takes a year's carry in a day.
   *Early warning:* no access answer by end of February. HL's average funding over 3 months is below cash plus costs. Another 10 Oct 2025-style liquidation day happens.

Root cause under all five: **there is still no measured payer.** A is risk management, D is a premium, and B and E are bets on speed.

## 3. Bias audit of the programme

* **Sunk cost:** strong. The terminal shapes which questions get asked (dashboards of public data). The question "what data would we need that we don't have?" came only at hypothesis 23.
* **Narrative fallacy:** moderate. "True but not tradable → predict size" is a neat story written after the results. It may be right, but it was not pre-registered, so A must be judged on its own test, not on how well the story reads.
* **Confirmation:** keeping H2, H7 and H19 as "monitors" looks humble but holds on to near misses. Their kill criteria must be dated and binding.
* **Survivorship:** probably present, never checked. The HL universe (235 perps, top-30 for H19) and the 46 ETF tickers are today's survivors. Polymarket data covers listed markets only. This inflates momentum results like H19 in particular.
* **True but not tradable:** a known trap, and A walks straight into it on purpose. That is acceptable only if A's goal is stated as risk control, not return.
* **Risk premia confused with skill:** H7, H18 and D earn premia or cut risk. A premium is fine to hold, but it is not edge and should not be graded as edge.
* **Over-skepticism (the opposite bias):** plausible. DSR over 210 trials, PBO, 2 of 3 subperiods, bootstrap p ≤ 0.05, placebo p ≤ 0.05, holdout and BH-FDR together may mean that a *true* Sharpe 0.5 strategy on 3.5-14 years almost never passes. On 3.5 years, SR 0.5 has t ≈ 0.9. If so, 23 rejections tell us about the gate's power, not about the ideas. We don't know which it is, and that is the biggest gap in the programme.

## 4. Changes to the focus

1. **Before any fix to F, measure the gate's power on synthetic data.** Simulate strategies with known true Sharpe (0, 0.3, 0.5, 1.0) at our sample lengths and costs, and record how often each passes. Synthetic data costs no trials. If true SR 0.5 passes less than 20 % of the time, the right move is longer data or forward registers, not more ideas.
2. **Freeze the F edits blind:** write them down, commit them, and log them in the registry before the next test. Thresholds stay as they are.
3. **Add `payer` and `euro_value_if_true` fields to every TOML.** If the most A could be worth is under about €X a year (Pau sets X), cap A at one run.
4. **Give the recorder a service level:** a weekly integrity line (uptime, gaps, bytes), automatic compaction, and a go/no-go review on 31 Mar 2027.
5. **Set a time budget:** at least 60 % of hours on research until something is promoted. No new screens that depend on research before then (this already matches the CLAUDE.md rule).
6. **D deadline:** if there is no access or tax answer by 28 Feb 2027, drop D. Write the maximum acceptable stress loss into the TOML.
7. **Run a survivorship audit** of the HL and ETF universes before H19 is used even as a monitor.
8. **Hold a 3-month pre-mortem review (Mar 2027)** against the five warning signs above. Two or more firing means stop and rethink, not push on.
