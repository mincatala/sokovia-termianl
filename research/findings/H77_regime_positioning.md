# H77 · Regimes that force positioning (31 Dec 2026)

Pau: hiking → short bonds, cutting → long; curve turns → stress; defensive regime → low beta wins, risk-on → high beta. Monthly, signal known at month end, held next month, 2003-2026 (ETFs, ^IRX, ^TNX, ^VIX). Script and output in `/mnt/project-files/oil-sesion/flujos/h77.py`.

```
== R1 Fed cycle (6m change in 3m bill): position in duration, excess over cash
  IEF hiking months (state)                            n  77 ·  -1.4%/yr (t -0.54) · Sharpe -0.21 · 03-13 +0.22 · 14-26 -0.39
  IEF cutting months (state)                           n  54 ·  +4.7%/yr (t +1.21) · Sharpe +0.57 · 03-13 +0.57 · 14-26 +0.59
  IEF neutral                                          n 156 ·  +2.1%/yr (t +1.26) · Sharpe +0.35 · 03-13 +0.73 · 14-26 -0.07
  IEF trade: short when hiking, long when cutting      n 131 ·  +2.7%/yr (t +1.25) · Sharpe +0.38 · 03-13 +0.27 · 14-26 +0.46
  IEF control: always long                             n 287 ·  +1.7%/yr (t +1.23) · Sharpe +0.25 · 03-13 +0.59 · 14-26 -0.06
  TLT hiking months (state)                            n  77 ·  -1.9%/yr (t -0.38) · Sharpe -0.15 · 03-13 +0.59 · 14-26 -0.42
  TLT cutting months (state)                           n  54 ·  +4.8%/yr (t +0.58) · Sharpe +0.27 · 03-13 +0.18 · 14-26 +0.40
  TLT neutral                                          n 156 ·  +3.2%/yr (t +0.94) · Sharpe +0.26 · 03-13 +0.48 · 14-26 +0.02
  TLT trade: short when hiking, long when cutting      n 131 ·  +3.1%/yr (t +0.69) · Sharpe +0.21 · 03-13 -0.07 · 14-26 +0.41
  TLT control: always long                             n 287 ·  +2.2%/yr (t +0.78) · Sharpe +0.16 · 03-13 +0.40 · 14-26 -0.05
== R2 curve state (10y - 3m), next-month returns
  state inverted: 47 months
     SPY - cash | inverted                             n  42 · +14.3%/yr (t +1.95) · Sharpe +1.04 · 03-13 +2.99 · 14-26 +0.85
     HYG - IEF | inverted                              n  34 ·  +3.3%/yr (t +0.56) · Sharpe +0.33 · 03-13 +nan · 14-26 +0.17
     IEF - cash | inverted                             n  42 ·  -0.5%/yr (t -0.13) · Sharpe -0.07 · 03-13 +0.22 · 14-26 -0.12
  state re-steepening: 37 months
     SPY - cash | re-steepening                        n  24 · +10.5%/yr (t +0.96) · Sharpe +0.68 · 03-13 -1.56 · 14-26 +2.15
     HYG - IEF | re-steepening                         n  24 ·  -4.1%/yr (t -0.55) · Sharpe -0.39 · 03-13 -1.55 · 14-26 +0.80
     IEF - cash | re-steepening                        n  24 ·  +4.7%/yr (t +1.19) · Sharpe +0.84 · 03-13 +0.78 · 14-26 +0.86
  state normal: 258 months
     SPY - cash | normal                               n 221 ·  +9.3%/yr (t +2.75) · Sharpe +0.64 · 03-13 +0.65 · 14-26 +0.62
     HYG - IEF | normal                                n 178 ·  +2.4%/yr (t +0.76) · Sharpe +0.20 · 03-13 +0.16 · 14-26 +0.31
     IEF - cash | normal                               n 221 ·  +1.7%/yr (t +1.14) · Sharpe +0.27 · 03-13 +0.60 · 14-26 -0.15
  trade: SPY, switch to IEF in re-steepening           n 287 · +11.4%/yr (t +4.01) · Sharpe +0.82 · 03-13 +0.82 · 14-26 +0.82
  control: SPY                                         n 287 · +11.8%/yr (t +4.02) · Sharpe +0.82 · 03-13 +0.67 · 14-26 +0.95
== R3 beta regime: defensive (XLP XLU XLV) minus high beta (XLK XLY XLF XLI XLB), next month
  defensive minus high beta | defensive regime         n  82 ·  -3.4%/yr (t -0.53) · Sharpe -0.20 · 03-13 +0.10 · 14-26 -0.56
  defensive minus high beta | risk-on regime           n 151 ·  -1.8%/yr (t -0.66) · Sharpe -0.19 · 03-13 -0.19 · 14-26 -0.18
  defensive minus high beta | middle                   n  54 ·  +0.1%/yr (t +0.02) · Sharpe +0.01 · 03-13 +0.17 · 14-26 -0.05
  trade: long favoured basket, short the other         n 233 ·  -0.0%/yr (t -0.01) · Sharpe -0.00 · 03-13 +0.14 · 14-26 -0.16
  placebo (shuffled labels): p = 0.444
  long only: favoured basket (else SPY)                n 287 · +11.1%/yr (t +4.26) · Sharpe +0.87 · 03-13 +0.89 · 14-26 +0.85
  control: equal-weight 8 sectors                      n 287 · +11.6%/yr (t +4.09) · Sharpe +0.84 · 03-13 +0.73 · 14-26 +0.94
  max DD: long only -36% · EW8 -50% · SPY -51%
  today: R1 state -1 (3m bill 6m change +0.57) · R2 normal (spread +0.75) · R3 1
```

Verdict: **rejected**. R1 has the right sign (bonds +4.7 %/yr in cutting months, −1.4 % hiking) but t 1.25 and Sharpe 0.38. R2 switching to IEF on re-steepening = SPY. R3 regime labels earn nothing (placebo p 0.44); long-only favoured basket only cuts drawdown (−36 % vs −50 %) at the same return. What everyone knows about regimes is priced once the regime is observable.
