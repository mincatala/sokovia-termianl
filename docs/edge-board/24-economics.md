# Edge board · 24 · Economics: who pays in niche Polymarket markets (first principles + steelman)

Not investment advice. Thinking only, no data touched. Numbers marked *guess* are guesses.

## 1. Who pays, and why it would survive

**First principles.** An edge needs a loser who keeps losing on purpose or under a constraint. In macro buckets (H10-H17) the marginal bettor was informed and the market was calibrated. In a $1-10k market the marginal bettor is different:
* **Fans and tribes** (sports, esports, crypto "will X hit Y", celebrity, non-US politics). They are buying entertainment or showing loyalty. This is a **behavioural** loser.
* **Hope bettors on "Yes needs something to happen"** markets that run for months. A ticket at 0.08 is a cheap lottery ticket. Overbetting on *action* and the longshot bias are the same mistake.
* **Hedgers** are almost absent in niche markets. Nobody hedges a real exposure with a $3k esports market.

**Which mispricing should be largest:** Yes priced too high in long-dated, low-activity markets where Yes needs an event, mostly at prices 0.03-0.30.

**Why nobody fixes it (structural constraints, not stupidity):**
1. **Fading costs a lot of capital.** To fade Yes at 0.10 you buy No at 0.90: you lock up 90 cents to earn 10. Buying the lottery ticket costs 10 cents.
2. **Lock-up.** USDC sits idle until resolution. At ~4-5 %/yr opportunity cost (*guess*), a No held for 6 months must pay about 2.5 cents just to break even.
3. **Resolution risk.** UMA disputes, vague wording, end dates that get moved. Whoever holds the near-certain side bears a small tail of being wrongly resolved.
4. **Capacity.** At $50-500 per price level, a fund or a serious bot cannot cover its fixed costs. This is the only real "institutions cannot enter" argument.

**Steelman.** A small, steady return for holding the boring side of hope markets, bounded by capacity. Classic racetrack economics, with nobody large enough to care.

**Red team.**
* (a) Points 1-3 describe a **premium for capital, lock-up and resolution risk, not skill.** If the gap only equals the carry, there is nothing to take.
* (b) The spread we cannot see probably equals the gap. H17 showed that the maker gets paid, not the taker.
* (c) Survivorship: the Gamma API lists markets that were listed and resolved. Deleted or voided ones are missing.
* (d) Base rate: niche prediction-market anomalies that survive costs for one retail researcher. Prior that a calibration gap exists: ~25 % (*guess*). Prior that it is tradable net of spread, fees and lock-up: ~3-5 % (*guess*).
* (e) Board 4 parked Polymarket as likely unlicensed gambling for a Spanish resident. A true finding may not be usable.

## 2. Relationships to measure (stage 1, at most 5)

**Common construction.**
* **Decision point:** the 12:00 UTC price, τ ∈ {1, 7, 30} days before the end date announced at listing. If that date was later moved, flag the market and keep it in a separate group.
* **Outcome:** resolved Yes/No. Markets resolved 50/50 or voided are counted and reported apart, never dropped silently.
* **Staleness:** a price with no change in the prior 48 h is flagged and also reported apart.
* **Estimate:** won minus price by price bucket, and a calibration slope (logit outcome on logit price). Standard errors clustered by event.
* **Split:** discovery up to Jun 2025, confirmation after.
* **Allowed fields:** only fields known at the decision time. Lifetime volume is never used.

**R1 · Status-quo side.**
* Each question is tagged *action-Yes* ("will … by", "announce", "reach", "hit", "before") or *status-quo-Yes* ("remain", "still", "stay", "no change"). The keyword list is frozen before any outcome is read; ambiguous questions are excluded.
* Expected: won minus price < 0 for action-Yes at 0.03-0.40, and ≈ 0 for status-quo-Yes.

**R2 · Activity known at the time.**
* Activity to date = number of 12-hour buckets with a price change since listing, plus days since listing. Split into terciles within each year.
* Expected: lower calibration slope (< 1) and larger mean |won minus price| in the lowest tercile.

**R3 · Lock-up.**
* For the side priced ≥ 0.70, compute the annualised realised return of buying it, by τ bucket (1-7, 8-30, 31-90, 90+ days).
* Expected: positive, and roughly flat when annualised (it is carry). It counts as **edge only if it exceeds the T-bill rate + 3 %/yr**. Equal to carry means a risk premium: kill.

**R4 · Category with an outside fair value (crypto price thresholds).**
* For "will BTC/ETH hit or be above K by T" markets, compute a barrier or digital probability from spot and 30-day realised vol at the decision point. Use the Deribit volatility index instead if free history exists.
* Category comes from a slug/series mapping frozen in advance.
* Expected: price minus model > 0 for upside strikes (tribal optimism), ≤ 0 for downside strikes.

**R5 · Neg-risk fields.**
* In neg-risk events with ≥ 6 outcomes, use one observation per event: the sum of Yes prices below 0.05 versus whether any of those outcomes won. Compare with paired single binaries at the same prices.
* Expected: the tails are overpriced in many-outcome fields (sum > hit rate), and not in binaries.

**Kill criterion (fixed now).**
* The line closes if no relationship shows a gap of ≥ 4 cents per share (≥ 3 %/yr above T-bills for R3) with clustered p < 0.05 **in both** discovery and confirmation.
* The 4 cents is an assumed half-spread of 2-3 cents plus the taker fee (0.05 × p(1−p)).
* Passing still does not make a strategy. It only earns a live-book check of executable depth, because 12-hour last trades are not prices you can trade at.

**Pre-mortem (it failed in a year because):**
1. The gap was exactly the carry plus the spread.
2. Stale last trades created a fake calibration error.
3. It was true but not tradable or legal from Spain.
