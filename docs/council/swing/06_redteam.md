# Swing council · 06 · Red team (26 Dec 2026)

Thinking only: no data, no code, no trial. [G] = guess, [A] = approximation. Not investment advice.

## 1. Strongest objections

**O1. The likeliest failure has no control.** The draft puts oversizing at 35 % and then writes no rule against it. Fix: playbook v1 caps risk at ≤ 0.5 % of the account per trade and open heat at ≤ 3 %, with no leverage, perps or options for size. Every breach is logged as a rule break. More than 5 breaks in any 50 trades stops the journal, and the count restarts at v2. Before trade 1 Pau writes down his real capital and income need. If that needs > 20 %/yr, 2027 is about skill, not a living, whatever the journal shows.

**O2. The pass/kill numbers reject the very edge being tested.** The setups being copied win 25-35 % of trades, with big winners. Take +0.3 R a trade, σ ≈ 2 R, 150 trades: the expected max drawdown is ≈ 15-20 R [A, random walk with drift], so a 15 R kill is close to a coin flip on a *real* edge. At 30 % wins, five 9 R winners (45 R) equal the whole net profit, so "top 5 < 50 % of total R" fails a textbook edge almost every time. Fix in §3.

**O3. The terminal plan scans the wrong universe and rebuilds tools that are already sold.** Change 3 covers 150-200 Yahoo large caps and ETFs. The research universe is ~1,400 names at $1-10 bn. Fix: in Q1 build only change 1 (cleanup) and change 2 (journal). The daily candidate list and the mechanical shadow come from the research pipeline on the vendor file, with T1/T2 rules. Changes 3-5 wait for a pass.

**O4. The research is still over-built, and nobody knows its power.** T3 (RSI(2) pullback) is short-term reversal, a liquidity premium that costs already ate in ETFs (HB11, H30, HB36). In $1-10 bn names at 2× costs it will likely fail [G] and spend 4 trials. Spin-offs need data we do not have. Nobody has checked whether a real excess Sharpe of 0.4-0.6 can clear a DSR over ~700 trials [G: power may be < 30 %]. Fix:
- Drop T3.
- T4 = index deletions only, and optional.
- T2 matches 8-K Item 2.02 by filing date (the gap day or the day before), so no timestamp parsing.
- Whatever is unfinished on 31 Mar is dropped, not extended.
- Before buying data, hide an edge of known Sharpe in synthetic T1-shaped data and run it through the gate. If it passes < 30 % of the time at Sharpe 0.5, Pau decides before touching data whether the stock family counts only its own trials, with "last new family before 2028" in writing.

**O5. The draft lost the link between tests and journal.** The thinker had "D1 decides whether D3 continues". The draft runs the two separately and leaves the journal waiting on terminal work. Fix: the journal setups are the discretionary twins of T1/T2: same universe and triggers, and the eye only picks among the candidates. Start within 14 days with TradingView/IBKR charts and the existing MY FORECASTS chain. If T1 and T2 both fail in both halves on 31 Mar, the journal's final verdict moves forward to 30 Sep 2027.

## 2. Tensions

- **Universe:** keep $1-10 bn as the universe the decision rests on, but define it by point-in-time cap rank (≈ ranks 600-2,000 today [G]) so that 2003 and 2025 hold the same kind of stock. Costs 25 bp a side; decide at 1×, and the result must stay > 0 at 2×. The top 500 and $300 m-1 bn are reported slices that never decide.
- **Build vs buy:** buy charts and scans for 2027 (TradingView or IBKR, ≤ $40/month). Build only what nobody sells: the hash-chained plan, R scoring and the shadow comparison.
- **Gate vs journal:** two standards, both set in advance. T1/T2/T4 go through the full gate. The journal follows the forward rule. It is registered as one id with its hash, so it is counted but not judged on the DSR. The shadow can be rebuilt afterwards from the frozen rules on vendor bars. If the shadow passes and the journal does not, the mechanical rule goes to the signal register, so that outcome is not a failure. Only real fills test execution. If Pau trades, the cleaner design is a small fixed €/R with the whole loss budget written down in advance.

## 3. Stop date and journal rule

**Keep:**
- the 31 Mar / 30 Sep / 31 Dec 2027 dates, and no income given up before a pass plus six months with real money;
- kill at mean R ≤ 0 after 100 trades. A real +0.3 R edge is wrongly killed about 7 % of the time, a no-edge book half the time;
- pass at t ≥ 2 on ≥ 150 trades. That needs about +0.33 R at σ 2, the edge size the copied traders claim.

**Change:**
- A 15 R drawdown means pause and audit the rule breaks, not kill. 30 R is the hard stop, set as a loss budget: a no-edge book's expected max drawdown over 150 trades is ≈ 31 R [A], so the mean-R and t rules do the judging.
- Top-5 rule → "the 5 best trades < 40 % of gross winning R".
- Fewer than 100 trades by 31 Dec 2027 counts as a fail for the living question (100 × 0.3 R × 0.5 % ≈ 15 %/yr gross). No extension.

## 4. Next 14 days

**Do:** freeze and hash playbook v1 with its registration: setups as T1/T2 twins, universe, risk and heat caps, the §3 rules, the loss budget and the capital arithmetic. Then log the first frozen plans with tools that already exist. Backtests can be compressed; forward trades cannot. Every week without a frozen plan pushes the verdict back a week.

**Stop today:** new terminal features and any work outside the stock family. That includes making the macro models "adapt and predict better" (three rounds, none beats the consensus) and new oil-bot variants.

## 5. Vote

**Approve with changes:**
1. The O1 size and rule-break limits.
2. The §3 numbers.
3. Q1 terminal work = changes 1-2 only, with candidates and the shadow from the research pipeline.
4. Drop T3, narrow T4, match 8-K by date, hard 31 Mar.
5. A gate power check before buying data.

Vendor data stays out of the public repo, and the vendor must run where the research runs (Norgate's API may need Windows [to check]).

Not investment advice.
