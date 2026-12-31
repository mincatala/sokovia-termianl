# H80 · Mortgage convexity hedging (31 Dec 2026)

Pau: review the fourth forced flow. Coupon of the outstanding stock ≈ 5-year mean of MORTGAGE30US; refinancing incentive = coupon − current rate; at the money = −0.25 to +1.25 pp. DGS10 weekly and daily 1990-2026, TLT 2003-2026. Script `/mnt/project-files/oil-sesion/flujos/h80.py`.

```
ATM share of weeks: 0.63 · incentive today -0.79 pp (coupon proxy 6.42 %, mortgage 7.21 %) -> not ATM
== Test 1: weekly 10y yield change on last week's change (ATM interaction)
  1990-2026    lag -0.032 (t -0.75) · lag x ATM -0.043 (t -0.81) · n 1930
  1990-2007    lag +0.029 (t +0.43) · lag x ATM -0.109 (t -1.54) · n 939
  2008-2026    lag -0.079 (t -1.50) · lag x ATM +0.013 (t +0.16) · n 991
== daily version
  1990-2026    lag +0.033 (t +1.82) · lag x ATM -0.019 (t -0.78) · n 9253
  1990-2007    lag +0.076 (t +3.15) · lag x ATM -0.025 (t -0.80) · n 4503
  2008-2026    lag +0.006 (t +0.23) · lag x ATM -0.036 (t -1.05) · n 4750
== Test 2: TLT, follow last week's yield move (weekly)
  ATM weeks only                           Sharpe -0.29 · 2003-14 -0.23 · 2015-26 -0.35 · weeks active 726
  placebo: non-ATM weeks                   Sharpe -0.20 · 2003-14 -0.23 · 2015-26 -0.17 · weeks active 506
  all weeks                                Sharpe -0.35 · 2003-14 -0.32 · 2015-26 -0.37 · weeks active 1232
== Test 3: next 13-week 10y yield change on the incentive level (Hanson: low incentive = long MBS duration = higher term premium, yields fall later)
  1990-2026    slope +0.031 pp of yield per pp of incentive (t +0.99); Hanson predicts positive (low incentive = long duration -> yields fall later)
  1990-2007    slope +0.160 pp of yield per pp of incentive (t +2.56); Hanson predicts positive (low incentive = long duration -> yields fall later)
  2008-2026    slope +0.007 pp of yield per pp of incentive (t +0.19); Hanson predicts positive (low incentive = long duration -> yields fall later)
```

Verdict: **rejected**. No extra persistence of yield moves when the stock is at the money (weekly or daily, either half); following the move in TLT loses. Hanson (2014) duration → term premium holds 1990-2007 (t 2.6) and disappears 2008-2026: after 2008 the Fed holds a large share of MBS and the GSE portfolios that hedged shrank, so the forced hedger is much smaller. Coupon proxy is crude (no free data on the outstanding coupon stack).
