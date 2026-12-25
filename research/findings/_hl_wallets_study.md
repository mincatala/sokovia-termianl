# Who wins on Hyperliquid, and can it be copied? (25 Dec 2026)

Same method as the Polymarket study (`_wallets_study.md` on its branch): take the public leaderboard, download what
the winners actually did, sort them into styles, find where the money comes from, and test the copyable rules
out of sample at traded prices. Public data only (leaderboard at `stats-data.hyperliquid.xyz`, `portfolio` and
`userFillsByTime` from the info API). No addresses are stored in the repository; the data live in
`SOKO_DB/hist/hl_wallets` (and the project's `research-hist/hl_wallets/`). Not investment advice.

## Sample
- Leaderboard: 48,904 wallets; 26,301 with all-time volume > $20 M ("active").
- Weekly PnL and account-value history (`portfolio`, perps, up to ~100 weeks) for 2,764 wallets: the 356 current
  leaders (top 300 all-time PnL + top 150 last month) and 2,400 active wallets drawn at random (not on PnL).
- Fills (last 10,000 per wallet, the API's limit): 2.24 M fills for 268 leaders that trade, 3.98 M for 500 of the
  random wallets. 1 h candles (210 days, 210 markets) and 5 min candles (17 days, 136 markets); only bar **opens**
  are used as prices: the first trade of each bar, never a mid.

## Base rates
- 38 % of active wallets are up all-time; the top 1 % of them take 58 % of all positive PnL.
- In the random sample the median wallet is down in every style except market makers.

## Styles (rules on each wallet's own fills)
| Style | Rule | Leaders | Leaders' all-time PnL | Random sample | Random median all-time PnL |
|---|---|---|---|---|---|
| Market maker | ≥ 75 % maker, ≥ 300 fills/day | 33 | $1.49 B | 14 | + $0.01 M |
| Fast taker | ≥ 1,000 fills/day, < 50 % maker | 47 | $1.88 B | 19 | − $0.20 M |
| HF mixed | ≥ 300 fills/day, other | 37 | $0.90 B | 49 | − $0.04 M |
| Intraday discretionary | < 300 fills/day, median hold < 24 h | 50 | $0.86 B | 359 | − $0.02 M |
| Swing / directional | median hold ≥ 24 h | 66 | $1.64 B | 47 | − $0.05 M |

The leaders are spread across styles; the crowd is mostly intraday takers (72 % of the random sample, 8 % maker,
3.6 bp of fees per dollar traded).

## Does winning persist? (random sample, weekly portfolio history, 2024-2026)
Rank wallets (account ≥ $10 k, active) on past PnL, look at the next period. Spearman of ranks, averaged over
non-overlapping formation dates:

| Ranked on | 4 w → next 4 w | 12 w → next 4 w | 12 w → next 12 w | 26 w → next 13 w |
|---|---|---|---|---|
| Return on account | 0.03 | 0.00 | −0.05 | −0.03 |
| Dollars | 0.06 (t 1.7) | 0.02 | −0.04 | −0.10 |
| Weekly Sharpe | 0.05 (t 1.6) | 0.01 | −0.05 | −0.01 |

The top decile on past return is up the next month only ~50 % of the time. Among the current leaders (a biased
group, selected on the outcome) ranks barely persist either. Past PnL is close to useless for picking whom to copy.

## Where the leaders' money comes from (markouts of their fills, 5 min opens)
| Style · side | Fills | Edge at +5 min | Edge at +1 h | What a copier 5 min late gets |
|---|---|---|---|---|
| Fast taker · taker | 61,662 | +5.3 bp | +5.8 bp | +0.5 bp (pays ~7.5 bp) |
| Market maker · maker | 97,886 | −0.5 bp | −4.5 bp | adverse selection: the spread is the edge |
| Market maker · taker (hedges) | 7,641 | +6.8 bp | +46 bp | few, large |
| HF mixed · taker | 33,254 | +0.3 bp | −6.0 bp | negative |

8 of 9 fast takers have a positive 5-minute markout. Their edge is spent within minutes, the same lesson as
Polymarket (edge gone a second later). Market makers earn the spread and rebates and lose on the move. Neither can be copied.
Swing traders' big positions move little between the hour after a fill and a day later (copy PnL hardly changes with
1, 6 or 24 h delay), so their positions *could* be copied. The question is whether picking them works.

## Tested through the gate (`docs/RESEARCH.md`)
| Id | Rule | OOS Sharpe | DSR | PBO | Boot p | Placebo p | Verdict |
|---|---|---|---|---|---|---|---|
| HLW1 | Copy the top N (or fade the bottom N) of the random sample on 4/12-week PnL, weekly, 1-24 h late, BTC-beta hedged, 108 configs | 1.01 | 0.02 | 0.26 | 0.19 | 0.21 | rejected |
| HLW2 | Fade (or follow) the crowd's net positioning across perps, dollar neutral, daily | −0.44 | 0.05 | 0.24 | 0.58 | 0.79 | rejected |

- HLW1: the walk-forward kept choosing "top 5 on 4-week return or Sharpe, copied". It made money, but only ~3
  months are out of sample (fills and hourly candles reach back ~210 days). Copying wallets picked on *another
  week's* ranking (the placebo) makes almost as much, so the gain is from holding what active traders hold in this
  period, not from picking the winners.
- Diagnostic only: on the 356 current leaders (a universe chosen on the outcome) the same grid showed raw Sharpe 2-3
  for both copying and fading in a falling market (BTC −32 % over the window). That is survivorship and beta, which is
  why the test uses the random sample and a BTC hedge.
- HLW2: the crowd's positioning carries no signal either way.

## What is built
- `research/sokoresearch/hlcopy.py`: positions rebuilt from fills (`positions`, `pos_at`, which cannot see a fill
  at the same instant), weekly selection from portfolio history (`score_table`), copier exposure with delay and
  leverage cap (`copy_exposure`), returns at bar opens with fees, slippage and funding (`exposure_returns`), BTC beta
  hedge from past days only (`beta_hedge`). This is the system: it would run live by polling `portfolio`
  and `userFillsByTime`, but nothing goes live or into the terminal until a rule passes the gate.
- `research/sokoresearch/hlexp.py`: HLW1 and HLW2 (`python -m sokoresearch test HLW1_copy_wallets`).
- `research/checks/hl_wallets_*.py`: download and the descriptive steps of this study.

## Next
1. Re-run HLW1 on the same random sample (same registered grid) once 6 more months of fills exist. Only new data can
   tell; the placebo says the current gain is not selection. The fills must be stored as they arrive (the API keeps
   only the last 10,000 per wallet), so a weekly download should be scheduled on the PC first.
2. Fast-taker and market-making edges exist but live in seconds to minutes and need a co-located bot and the order
   book. That is a different project (execution, not signals), so they stay out of scope.
