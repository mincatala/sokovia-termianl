# H33_svxy_premium_managed · Harvest the volatility premium in SVXY with volatility targeting and a VIX-curve exit

Run 2026-12-24T14:55:11+00:00 UTC · status **rejected** (DSR 0.52 < 0.95; PBO 0.31 > 0.3; bootstrap p 0.145 > 0.05; placebo p 0.987 > 0.05)

Hypothesis: Pau's question: knowing the premium is real (H27: VIX above next-month realised vol 86 % of days), can a
strategy in SVXY itself make money with survivable risk? Rule: hold SVXY (the real instrument: -1x short-term VIX
futures until Feb 2018, -0.5x after) with weight = target volatility / SVXY's trailing 21-day realised volatility,
capped at 1 (no leverage), and in one arm flat whenever VIX >= VIX3M (curve inverted, the break detector). Decided
at the close, held from the next close. Net of costs it has a positive out-of-sample Sharpe in absolute terms
(benchmark zero), with a drawdown far smaller than holding SVXY.

Why someone pays for it: The premium is paid by buyers of crash insurance (VIX futures and index puts trade above expected realised vol;
Carr and Wu 2009; Simon and Campasano 2014 on VIX futures roll). It is a risk premium, not skill: it is paid
because it crashes. Sizing by recent volatility and leaving when the curve inverts cut exposure before most
crashes, at the cost of missing some rebounds. Judged in absolute terms because the question is whether the
strategy is worth running, not whether it times better than always-short (H27 said no).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.379473 |
| Return / vol (ann.) | 0.119021 / 0.313647 |
| Max drawdown | -0.599373 |
| Newey-West t | 1.051787 |
| DSR (4 trials) | 0.521191 |
| PBO | 0.306 |
| Subperiod Sharpes | [-0.203169, 0.605921, 0.910903] |
| Bootstrap p | 0.144855 |
| Placebo p | 0.986711 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `tv35_term`. Configs tried this run: 4.

Raw (absolute) results, full sample:

- tv20_none: return 10.5%/yr, vol 23%, Sharpe 0.45, max DD -49%, Feb 2018 -26%, Mar 2020 -25%, Aug 2024 -10%, Apr 2025 -7%, worst year -39% (2018), avg weight 0.57
- tv20_term: return 10.7%/yr, vol 22%, Sharpe 0.49, max DD -33%, Feb 2018 -5%, Mar 2020 -7%, Aug 2024 -5%, Apr 2025 1%, worst year -22% (2018), avg weight 0.54
- tv35_none: return 19.1%/yr, vol 35%, Sharpe 0.54, max DD -64%, Feb 2018 -43%, Mar 2020 -40%, Aug 2024 -17%, Apr 2025 -13%, worst year -55% (2018), avg weight 0.81
- tv35_term: return 19.6%/yr, vol 32%, Sharpe 0.61, max DD -39%, Feb 2018 -8%, Mar 2020 -13%, Aug 2024 -9%, Apr 2025 1%, worst year -29% (2018), avg weight 0.76
- hold_SVXY: return 29.9%/yr, vol 55%, Sharpe 0.55, max DD -95%, Feb 2018 -90%, Mar 2020 -55%, Aug 2024 -8%, Apr 2025 -17%, worst year -92% (2018), avg weight 1.00

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.