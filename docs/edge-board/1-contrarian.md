# Edge board · 1 · The contrarian seat: edge that is not a directional Sharpe

24 Dec 2026 · Not investment advice.

## Thesis
The gate asks one question of every idea: does it predict the *sign* of the next return better than exposure-matched buy and hold?
Our own record says that is the one question we cannot win. What we *can* predict, and know is true, is **size**
(GEX → S&P range, rank corr −0.52; liquidation imbalance → 1 h BTC move, t −15) and **who is forced to trade**.
Edge for one person lives in pricing variance, sizing risk and supplying liquidity. It does not live in calling direction.

## Who pays and why it persists
* **Variance buyers pay insurers.** Hedgers, structured-product desks and retail lottery buyers overpay for options. This is the
  variance risk premium, one of the best-documented premia. It persists because it pays for crash risk that most balance sheets cannot carry.
  The open question is not whether it exists but **whether the market prices *conditional* range as well as we can**. Implied vol reacts to
  realised vol. Dealer gamma is a positioning fact, and implied vol may not fully reflect it. In our data the lowest-GEX quintile has a next-day
  S&P high–low range of about 1.9 % against about 0.8 % in the top two quintiles (full-sample buckets, descriptive only, n ≈ 790 each).
  DIX is also related to the next day's range (Spearman 0.21) and has never been used.
* **Takers pay makers.** H17 shows it directly: Polymarket's 12 h reversals are 1.2–1.9 c gross against a 2 c round trip.
  *We lost because we were the taker; the maker earned it.* Prediction-market makers are paid a spread plus liquidity rewards.
  They are also paid for taking adverse-selection risk that funds will not take at that size. **Capacity is tiny, and that is the
  only moat a single person has.**
* **Risk timing pays the owner, not a counterparty.** H7 and H18 cut volatility and drawdown without adding timing skill. For someone
  who already holds risk, a better vol forecast is worth money through position sizing (vol-managed exposure, fewer forced sales in
  drawdowns). Scoring that against exposure-matched buy and hold measures the wrong thing.

## What data we have / need
* **Have:** SqueezeMetrics GEX + DIX daily since 2011. S&P OHLC since 1970 (realised range and HAR-style features). Binance BTC 1 h
  with taker buy volume (`tbqv`, unused) and OI. PM 12 h last-trade prices, which are useless for maker work (see H13).
* **Need, all free:** FRED `VIXCLS` (VIX since 1990, curl works). Cboe VIX1D / VIX9D history (Cboe answers 403 to the engine, so it is
  a manual download on the PC). For direction 2, **Polymarket L2 order-book snapshots and our own fills**. No history can replace these,
  so the live recorder has to start collecting books now.
* **Will never have:** option-chain history with bid/ask (paid). So any option P&L test has to use VIX/VIX1D as the implied price,
  with a stated haircut for the spread.

## Top 2 research directions

### D1 · Conditional variance: does GEX/DIX know something VIX does not?
*Pre-registrable hypothesis:* the next-day S&P log range is forecast out of sample (expanding window, 2011–2025, holdout 2026). The
benchmark is HAR (1/5/22-day realised range) plus VIX/VIX1D. Adding GEX z and DIX lowers QLIKE loss by ≥ 3 % with DM p < 0.05 after
Bonferroni over at most 4 specifications. **Only if that passes**, a second stage is tested: whether the implied-minus-forecast variance
spread predicts the sign of the variance risk premium (VIX² − realised next 21 d). Stage 2 is tested as one fixed rule, with no grid.
*Expected size vs costs:* the unconditional VRP is about 2–4 vol points a year. A conditional tilt might add a fraction of that. Retail SPX/SPY
option spreads are about 1–3 % of premium on short-dated ATM options, so only a **weekly-or-slower, defined-risk** expression survives costs.
0DTE does not.
*Kill criterion:* if GEX+DIX do not beat HAR+VIX on QLIKE out of sample, D1 dies before any P&L is computed. That is a forecasting test
and costs no trading trials. The forecast would still be worth showing in the terminal as a "range today" line, graded like TRIANGLE.

### D2 · Be the liquidity provider on Polymarket macro buckets
*Pre-registrable hypothesis:* resting limit orders at the best bid/ask (never crossing) in macro/Fed buckets more than 48 h before
resolution, cancelled 24 h before the release, have a **positive fill-weighted 12 h mark-out** (mid 12 h after the fill minus the fill
price, signed) net of fees, and a positive one including liquidity rewards. The test runs on recorded books and paper fills that assume
we join the back of the queue.
*Expected size vs costs:* H17 implies about 1–2 c of reversal per round trip. A maker collects it rather than paying 2 c. The realistic
P&L is tens to low hundreds of euros a month at a few thousand euros of inventory. This is **small but real**, and nobody large competes for it.
*Kill criterion:* after 3 months of recorded books (about 200 fills simulated), mean 1 h or 12 h mark-out ≤ 0, or a fill rate too low
to matter (< 10 fills a week). Also stop if Polymarket is not legally usable from the owner's jurisdiction. Check that first.

## Biggest risk of my own proposal
**D1 is short volatility with a story attached.** Its Sharpe looks excellent until Feb 2018 or Mar 2020. Fifteen years of GEX contain about
three real vol crashes, so no test can prove the tail is survivable. Any expression must be defined-risk and sized to the
worst-case loss, not the Sharpe. SqueezeMetrics GEX is also a third-party model whose method can change. **D2's risk is adverse selection
that paper fills cannot see.** The fills you actually get are the ones you did not want: just before news, against informed traders. Queue
position is not observable in snapshots. So D2 must go live tiny before it is trusted, and its record goes in the signal register.

## What the board should STOP doing
1. **Stop testing directional variants of public signals.** 221 trials have spent the DSR budget. Every new trend, carry or momentum
   variant makes the next real finding harder to pass.
2. **Stop scoring risk tools by excess Sharpe vs exposure-matched buy and hold.** Score vol forecasts with QLIKE against HAR and VIX, and
   sizing overlays by drawdown and vol-of-vol at equal mean. Pre-register which loss applies *before* running anything.
3. **Stop mining the near misses** (H2, H7, H19 and the other near misses). Combining rejected signals after seeing their results is
   selection, not diversification. If an ensemble is ever tested, it is equal-weight, untuned, and declared in advance.
4. **Stop trying to beat signals that are captured intraday by faster players** (H21 at 4 bp vs 14 bp). Treat them as risk and range information
   for the terminal, not as trades.
5. **Stop backtesting execution on last-trade prices** (H13). Microstructure ideas wait for recorded books.
