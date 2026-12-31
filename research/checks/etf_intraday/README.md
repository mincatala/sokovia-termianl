# Intraday ETF deviation vs drivers (26 Dec 2026)

Question: the next-session reversal of an ETF's residual against its drivers died after 2015 on daily data
(`../etf_resid/`). Does the gap close inside the day instead, and is that tradable?

Data: Pau's purchased 1-minute OHLCV ("data 67" on his PC, read only, **not in the repo**), 2010 to 2026-01-20,
cut to 5-minute closes in New York regular hours (`build.py`, run on his PC's VM). 2026 left out.

Model (`intraday.py`): 5-minute returns within the day (no overnight). Drivers SPY, IWM−SPY, TLT, USO, GLD. Betas by OLS on
the previous 20 trading days (known before the day). Signal: residual summed over the last L bars over its sd × √L.
Trade against it when |z| > k, entered at the close of the bar after the signal bar, held H bars, hedged with the same betas.
Grid fixed beforehand: L ∈ {30, 60 min}, H ∈ {30, 60 min}, k ∈ {2, 3}; targets XLE, XLF, XLK, ARKK, VIXY.
Halves 2010-17 and 2018-25. t = Newey-West (lag 5) on the daily mean P&L.

Costs (`robust.py`, `grid.py`): taker round trip, 1 cent spread + 2 × 0.0035 $/share (IBKR tiered) over the price, per leg;
hedge legs per |β| dollar. Unhedged variant pays the ETF leg only.

## Result: the gap closes, but it is worth less than the spread

Gross hedged bp per trade (L 30 / H 30 / k 2, t in brackets), then taker cost:

| ETF | 2010-17 | 2018-25 | cost |
|---|---|---|---|
| XLE | +1.8 (7.2) | +1.6 (4.9) | 5.3 |
| XLF | +0.8 (3.3) | +1.1 (3.6) | 10.3 / 5.9 |
| XLK | −0.2 (1.7) | +0.4 (5.1) | 6.0 / 2.3 |
| ARKK | (123 trades) | −1.9 (0.9) | 4.6 |
| VIXY | −4.8 (−2.2) | −3.9 (0.8) | 13.1 / 11.6 |

- XLE reverts in all 8 configs in both halves (gross +1.6 to +4.8 bp, t 2.0-7.2), 14 of 16 years positive (L 30 / H 30 / k 2,
  entry two bars late). XLF reverts in both halves (+0.7 to +3.3 bp), XLK only since 2018 (+0.4 to +1.2). VIXY continues at 30 minutes; ARKK is mixed.
- Net of taker costs, **every hedged config in every ETF is negative in both halves** (XLE −0.6 to −3.6 bp, XLF −3 to −9.5).
- Unhedged XLE (ETF leg only, cost ≈ 2.5 bp): 7 of 8 configs positive in 2010-17 and 5 of 8 in 2018-25, best L 60 / H 30 / k 3 at +4.0 and
  +2.6 bp (t 2.4 / 2.2). It is a pick among 80 cells, t 2.4 on 1,656 trades with 55 bp sd per trade, it decays with a later
  entry (+3.2 → +2.4 → +1.4 bp for skip 1/2/3 bars, `unh_check.py`), and 1.9 of its bp come from the drivers drifting the
  same way, not from the gap closing. A forward check at 3 bp needs about 1,200 new trades (≈ 12 years). Not registered.
- Reading: the closing is the liquidity provider's income (ETF market makers and arbitrageurs, with rebates and queue
  priority). A retail taker pays it back in the spread. A passive (limit order) version can't be tested with trades-only data.
