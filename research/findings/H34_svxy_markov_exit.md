# H34_svxy_markov_exit · SVXY premium with an exit when a Markov model says the VIX is switching to high volatility

Run 2026-12-24T15:00:54+00:00 UTC · status **rejected** (DSR 0.14 < 0.95; OOS Sharpe <= 0; bootstrap p 0.514 > 0.05; placebo p 0.983 > 0.05)

Hypothesis: Pau's follow-up to H33. A two-state Gaussian hidden Markov model (calm / high volatility) on the daily VIX
(log level and log change), fitted by Baum-Welch on VIX since 1990 and re-estimated every January on data up to
the previous December only, gives each day the filtered probability that tomorrow is in the high-volatility state
(filtered state x transition matrix). Strategy: SVXY with H33's volatility target (35 % a year, weight capped at 1),
flat when that probability is above a fixed level, in two arms also flat when VIX >= VIX3M. Net of costs it has a
positive out-of-sample Sharpe (benchmark zero) and thinner tails (worst day, worst week, 1 % CVaR, max drawdown)
than H33's rule.

Why someone pays for it: Volatility regimes are persistent and switch abruptly (Hamilton 1989; Guidolin and Timmermann 2007); a regime
model can flag the switch earlier than the VIX-curve inversion, which only fires once futures are already priced
for stress. Same payer as H33 (crash-insurance buyers). The 35 % target is taken from H33's best configuration, which
was chosen after seeing H33: the DSR counts those trials.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.008425 |
| Return / vol (ann.) | -0.001729 / 0.20518 |
| Max drawdown | -0.509003 |
| Newey-West t | -0.02403 |
| DSR (4 trials) | 0.1407 |
| PBO | 0.253 |
| Subperiod Sharpes | [0.182867, -0.862922, 0.112335] |
| Bootstrap p | 0.514486 |
| Placebo p | 0.983389 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `mk50_curve`. Configs tried this run: 4.

Raw (absolute) results and tails, full sample:

- mk50: return 2.2%/yr, Sharpe 0.08, max DD -61%, worst day -18.4%, worst week -20.9%, CVaR 1 % -8.9%, skew -2.1, time in 60%; Feb 2018 -25%, Mar 2020 -13%, Aug 2024 -13%, Apr 2025 0%
- mk50_curve: return 4.1%/yr, Sharpe 0.16, max DD -53%, worst day -16.0%, worst week -20.9%, CVaR 1 % -8.4%, skew -1.9, time in 59%; Feb 2018 -9%, Mar 2020 -13%, Aug 2024 -13%, Apr 2025 0%
- mk30: return 0.4%/yr, Sharpe 0.01, max DD -66%, worst day -18.4%, worst week -20.9%, CVaR 1 % -8.9%, skew -2.3, time in 58%; Feb 2018 -25%, Mar 2020 -13%, Aug 2024 -15%, Apr 2025 0%
- mk30_curve: return 2.5%/yr, Sharpe 0.10, max DD -59%, worst day -16.0%, worst week -20.9%, CVaR 1 % -8.4%, skew -2.0, time in 57%; Feb 2018 -9%, Mar 2020 -13%, Aug 2024 -15%, Apr 2025 0%
- H33 tv35 + curve: return 19.6%/yr, Sharpe 0.61, max DD -39%, worst day -16.0%, worst week -20.9%, CVaR 1 % -9.5%, skew -1.5, time in 93%; Feb 2018 -8%, Mar 2020 -13%, Aug 2024 -9%, Apr 2025 1%
- SVXY held: return 29.9%/yr, Sharpe 0.55, max DD -95%, worst day -83.0%, worst week -89.7%, CVaR 1 % -16.8%, skew -4.7, time in 100%; Feb 2018 -90%, Mar 2020 -55%, Aug 2024 -8%, Apr 2025 -17%

Markov model: P(high tomorrow) > 0.5 on 40% of days; before the 20 worst SVXY days it was above 0.5 on 11 and above 0.3 on 11. Fitted VIX levels by state (calm, high) in 2026: [14.0, 24.1]; transition matrix [[0.9858, 0.0142], [0.0152, 0.9848]].

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.