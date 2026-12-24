# Edge board · 10 · US/macro shortlist from 52 ideas (24 Dec 2026)

Three brainstorms (`9-ideas-mechanism.md` 18 ideas, `9-ideas-data.md` 17, `9-ideas-analogy.md` 17), deduplicated
and filtered: backtestable now with data we hold (or one free download), not already tested (H1-H21b), one fixed
config each, a named forced trader or constraint. Priors are guesses. Not investment advice.

| # | Idea | Who is forced / why | Data | One config | Prior |
|---|---|---|---|---|---|
| 1 | **Turn of month in the S&P** | payroll and 401(k) money buys on fixed days | yahoo ^GSPC/SPY | long days -2…+3, flat otherwise, vs exposure-matched hold | 12-15 % |
| 2 | **GEX decides the day after an opening gap** | dealers hedge against the move when long gamma, with it when short | squeeze_gex + yahoo open/close | fade the gap open→close if GEX high, follow if low | 12 % |
| 3 | **Vol-target funds forced to sell** | after a realised-vol jump they must cut, then re-buy | yahoo ^GSPC | buy 3 days after the worst days when 20d vol jumped; placebo = same rule on plain 1-day extremes | 10 % |
| 4 | **WTI index-roll front-running** | commodity index funds roll on fixed days (5th-9th business day) | eia_futures C1/C2 (to 2024) | short C1 / long C2 on the days before the roll window, 2011-2024 | 15 % |
| 5 | **Month-end pension rebalancing** | 60/40 funds must sell the winner, buy the loser | yahoo SPY/TLT | after an extreme stocks-vs-bonds month, fade it from day -5 to month end, 2015+ | 15 % |
| 6 | **FOMC-cycle even weeks** | Fed news risk paid in weeks 0/2/4/6 | yahoo + FOMC dates | long in even weeks, flat in odd, 2019+ | 10 % |
| 7 | **Year-end tax-loss selling in small caps** | taxable holders must realise losses before 31 Dec | yahoo IWM/SPY | long IWM / short SPY 15 Dec → 5 Jan | 8 % |
| 8 | **Treasury auction concession** | dealers must absorb new supply | fred_daily DGS10 + fiscaldata (free) | 10y yield up 5 days before 10y/30y auctions, down after | 15 % |
| 9 | **Size the S&P by predicted range (GEX)** | uses the one true H4 fact | squeeze_gex + yahoo | size = target / GEX-predicted range vs plain vol target, drawdown judged | 25 % (as risk, not alpha) |
| 10 | **DIX after its 2017 publication** | dark-pool buying by short sellers' counterparties | squeeze_gex DIX | long ES 20 days when DIX high, 2018+ | 8 % |
| 11 | **Bond hedge only when inflation is low** | stock-bond correlation flips with inflation | alfred core CPI + yahoo | stocks + Treasuries if core CPI < 3 %, else stocks + cash; drawdown judged | 15 % (risk) |
| 12 | **Post-FOMC 20-day 2y drift** | slow repricing of the Fed path | fred_daily DGS2 + FOMC dates | follow the day's move for 20 days (child of H3) | 5 % |
| D | **Closing-line value** (diagnostic, not a trade) | does Polymarket move toward our call before the release? | pm_* + H10 forecasts | share of calls the price moves toward | speeds up any judgement test |

## Recommended first batch (one family, one config each, written into TOML before touching data)
**1 turn of month · 2 GEX gap · 3 vol-target selling · 4 WTI roll · 5 month-end rebalancing.**
Kill for each: OOS net Sharpe < 0.2, wrong sign in 2 of 3 subperiods, effect only before its publication year, or < 30 events. No variants.
Then 6-12 only if the gate fixes (`6-sintesis.md` step 1) are in. Expression: CME micro futures.
