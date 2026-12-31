# Swing council · brief (26 Dec 2026)

Owner's request (Pau, Spanish, verbatim): "bueno la idea es que veas como lo ha hecho otra gente al final yo lo que veo es que
dedicarme al swing trading es la mejor opcion y donde mas edge hay por eso estoy construyendo el terminal asi que haz una
valoracion de todo habla con la junta que hagan un analisis exhaustivo y reconducir el rumbo porq ahora hay muchos frentes abiertos"

In English: see how other people have done it; Pau thinks swing trading is his best option and where most edge is, which is
why he is building the terminal; assess everything, have the board run an exhaustive analysis, and set a new course because
there are too many open fronts. Earlier the same day he said he wants to make a living from the markets as a retail trader.

## Who Pau is (facts we have; do not invent more)
- Retail, Spain resident (Europe/Madrid), Windows PC, trades through Interactive Brokers (recent backtests used IBKR costs
  and a 50,000 EUR account; his real capital is not stated). EU retail rules (PRIIPs/KID) block US-domiciled ETFs; US stocks,
  futures, options, UCITS ETFs, Hyperliquid perps and Polymarket are reachable.
- Builds the Sokovia terminal (`index.html` + engine `collector.mjs`, see CLAUDE.md for the full feature list v37-v62) and a
  research stack (`research/`, gate in `docs/RESEARCH.md`; EdgeLab in `research/edgelab/`). Writes a newsletter (Sokovia).
- Standing rules: only validated signals go into the terminal; register before testing; never change thresholds or add
  variants after seeing a result; no investment recommendations (scenarios with levels only); "don't add screens for the
  sake of it".

## What has happened (read before writing)
- `docs/RESEARCH.md` §7: ~137 rows, 111 rejected, 1 quarantine (E3 Polymarket favourite-longshot), HB46 passed on a data
  artifact, nothing promoted. Families: crypto (H1-H21, HB7, HB10, HLW1-2), macro / rates / FOMC (H3, H24, HB12-HB60),
  vol ETPs (H27, H32-H40), ETFs and factors (H7-H9, H29-H31, HB11, HB61), thin futures (HB62), Polymarket (H10-H17, H42-H48,
  E3), oil (H41, v61 session rules), release consensus (research/checks/consensus: 3 rounds, nothing beats it), intraday
  ETF deviations (closes below the spread).
- `docs/edge-board/` (rounds 0-24), `docs/council/` (v47, oil v56, v57, v60).
- Swing-horizon work already done: HB7 on-chain BTC/ETH swing (most consistent crypto lead, rejected), HB8/HB10 crypto trend
  and GBM swing (OOS 1.4 = plain 30-day trend), HB11 US ETF dip reversal, H7 multi-asset trend (OOS 0.37, boot p 0.065),
  H8 momentum/low-vol screener on country/sector ETFs, H33/H35/H40 SVXY premium with exits, HB49 FOMC window in bonds
  (rejected on DSR only; PDF reports in project files swing-backtest/), month-end Treasury extension.
- The terminal today (docs/STRUCTURE.md): TODAY (what changed, map, calendar), MACRO (7 screens), MARKETS (Machines,
  Bonds, FX, Sectors, Commodities incl. the OIL MODEL · PAPER bot), PROBABILITIES (Polymarket), ANALYSIS (Brain: network,
  triangle, regime, cross-asset/systematic positioning, risk, moves; Edge: gate, ledger, model honesty, my forecasts;
  Backtest; Charts = Hyperliquid only), SETTINGS.

## Open fronts (threads in the project, newest first)
Oil entries and Sentinel (oil bot v1.2/v3 paper, three books) · this thread (Hyperliquid wallets, BTC intraday, ETF intraday,
bonds month-end/FOMC, consensus rounds, v62) · daily snapshot task · Polymarket winning wallets (H42-H48) · Nomura-style
positioning (v58) · Claude changes panel · "take the terminal to another level" (v57) · niche Polymarket edge · terminal
change proposals · where to focus edge search (edge board) · crypto edge (H18-H21b) · Polymarket × macro forecasts (H10,
review ready) · Charts + liquidation heatmap (v51, review ready) · Brain redesign · backfill on the PC · new edge hypotheses ·
Commodities & FX institutional (blocked, waiting for Pau) · agents council v47 · and older terminal threads.
Open PRs: 28 (v51 Charts), 29 (H10), 30 (crypto H18-21b), 31 (edge board), 32 (H27/H28), 33 (v53 oil), 34 (v58-60),
35 (H42-48 Polymarket), 36 (this thread, v62 + research), 37 (oil bot v1.2/v3).

## Output
Each member writes one file in `docs/council/swing/` (named in its own task), in English, at most ~1,500 words, plain words,
numbers where we have them, guesses labelled as guesses. No code changes, no backtests, no gate runs. Not investment advice.
