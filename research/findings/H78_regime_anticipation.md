# H78 · Anticipating regime changes from other assets (31 Dec 2026)

Pau: are there clues in some assets before the regime changes? Clues fixed before looking (3-month changes of copper/gold, HYG/IEF, XLY/XLP, KRE/SPY, SMH/SPY, dollar; curve 10y−3m level and change; VIX) against the control = SPY distance to its own 10-month SMA. Expanding-window logistic regression with labels lagged by their horizon, out of sample 2008-2026. Script `/mnt/project-files/oil-sesion/flujos/h78.py`.

```
== E1 risk-on -> defensive in 3m: base rate 0.20, n 243; out-of-sample AUC 2008-2026 (0.5 = coin)
  copper/gold            AUC 0.54 · 2008-16 0.64 · 2017-26 0.45
  HYG/IEF                AUC 0.42 · 2008-16 0.47 · 2017-26 0.41
  XLY/XLP                AUC 0.57 · 2008-16 0.47 · 2017-26 0.61
  KRE/SPY                AUC 0.35 · 2008-16 0.13 · 2017-26 0.38
  SMH/SPY                AUC 0.56 · 2008-16 0.46 · 2017-26 0.60
  curve level            AUC 0.43 · 2008-16 0.46 · 2017-26 0.40
  curve 3m chg           AUC 0.43 · 2008-16 0.30 · 2017-26 0.41
  dollar                 AUC 0.47 · 2008-16 0.18 · 2017-26 0.57
  VIX                    AUC 0.54 · 2008-16 0.52 · 2017-26 0.51
  SPY vs SMA (control)   AUC 0.68 · 2008-16 0.71 · 2017-26 0.69
  ALL clues              AUC 0.54 · 2008-16 0.65 · 2017-26 0.50
  ALL clues + control    AUC 0.61 · 2008-16 0.75 · 2017-26 0.59
== E2 defensive -> risk-on in 3m: base rate 0.57, n 56; out-of-sample AUC 2008-2026 (0.5 = coin)
  copper/gold            AUC 0.36 · 2008-16 nan · 2017-26 0.36
  HYG/IEF                AUC 0.42 · 2008-16 nan · 2017-26 0.42
  XLY/XLP                AUC 0.61 · 2008-16 nan · 2017-26 0.61
  KRE/SPY                AUC 0.39 · 2008-16 nan · 2017-26 0.39
  SMH/SPY                AUC 0.23 · 2008-16 nan · 2017-26 0.23
  curve level            AUC 0.62 · 2008-16 nan · 2017-26 0.62
  curve 3m chg           AUC 0.45 · 2008-16 nan · 2017-26 0.45
  dollar                 AUC 0.56 · 2008-16 nan · 2017-26 0.56
  VIX                    AUC 0.47 · 2008-16 nan · 2017-26 0.47
  SPY vs SMA (control)   AUC 0.72 · 2008-16 nan · 2017-26 0.72
  ALL clues              AUC 0.69 · 2008-16 nan · 2017-26 0.69
  ALL clues + control    AUC 0.69 · 2008-16 nan · 2017-26 0.69
== E3 Fed cuts start in 6m: base rate 0.10, n 260; out-of-sample AUC 2008-2026 (0.5 = coin)
  copper/gold            AUC 0.38 · 2008-16 0.56 · 2017-26 0.44
  HYG/IEF                AUC 0.43 · 2008-16 nan · 2017-26 0.47
  XLY/XLP                AUC 0.51 · 2008-16 0.88 · 2017-26 0.51
  KRE/SPY                AUC 0.20 · 2008-16 nan · 2017-26 0.31
  SMH/SPY                AUC 0.33 · 2008-16 0.70 · 2017-26 0.33
  curve level            AUC 0.78 · 2008-16 0.36 · 2017-26 0.74
  curve 3m chg           AUC 0.41 · 2008-16 0.76 · 2017-26 0.40
  dollar                 AUC 0.21 · 2008-16 0.27 · 2017-26 0.27
  VIX                    AUC 0.35 · 2008-16 0.80 · 2017-26 0.32
  SPY vs SMA (control)   AUC 0.26 · 2008-16 0.18 · 2017-26 0.33
  ALL clues              AUC 0.59 · 2008-16 nan · 2017-26 0.55
  ALL clues + control    AUC 0.57 · 2008-16 nan · 2017-26 0.53
== trade 2008-2026 (monthly, before costs; switches are rare)
  SPY                                       11.2%/yr · Sharpe 0.77 · maxDD -46%
  SMA 10m filter (control)                   9.2%/yr · Sharpe 0.83 · maxDD -27%
  early exit: SMA or P(defensive)>0.5        9.2%/yr · Sharpe 0.83 · maxDD -27%
  months switched early: 5
  today (2026-12-31): P(risk-on -> defensive in 3m) = 0.39; P(cuts start in 6m) = 0.01; SPY below SMA
```

Verdict: **rejected**. No clue beats the regime variable itself (AUC 0.68-0.72); several are below 0.5 or flip between halves. Curve level for the start of Fed cuts has AUC 0.78 overall but 0.36 in 2008-16 (only 3-4 cutting cycles). Early exit adds nothing to the SMA filter.
