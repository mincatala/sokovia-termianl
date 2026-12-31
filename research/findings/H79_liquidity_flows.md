# H79 · Liquidity and fund flows lead prices? (31 Dec 2026)

Pau: track central-bank liquidity and fund flows. FRED weekly: net liquidity WALCL − WTREGEN − RRPONTSYD, ECB assets ECBASSETSW, retail money funds WRMFNS (2-week lag). Position from Friday close after the Thursday release; SPY, TLT, HYG−IEF, gold; 2003-2026. Script `/mnt/project-files/oil-sesion/flujos/h79.py`.

```
next-4-week return (%/4w): top tercile of the signal minus bottom tercile (expanding terciles) · and timing Sharpe (long if signal>0 else cash) vs always long
  Fed net liquidity 4w                       SPY      hi-lo +0.07 (03-13) +1.58 (14-26) · timing +0.44/+0.76 vs long +0.42/+0.74
  Fed net liquidity 4w                       TLT      hi-lo -0.12 (03-13) +0.22 (14-26) · timing +0.22/+0.22 vs long +0.36/+0.07
  Fed net liquidity 4w                       HYG-IEF  hi-lo +0.64 (03-13) +0.54 (14-26) · timing +0.16/+0.26 vs long +0.02/+0.22
  Fed net liquidity 4w                       GOLD     hi-lo -1.12 (03-13) +0.26 (14-26) · timing +0.40/+0.15 vs long +0.58/+0.51
  Fed+ECB 4w                                 SPY      hi-lo -0.65 (03-13) +1.77 (14-26) · timing +0.30/+0.93 vs long +0.42/+0.74
  Fed+ECB 4w                                 TLT      hi-lo +0.32 (03-13) +0.18 (14-26) · timing +0.16/+0.46 vs long +0.36/+0.07
  Fed+ECB 4w                                 HYG-IEF  hi-lo +0.34 (03-13) +0.74 (14-26) · timing +0.11/+0.29 vs long +0.02/+0.22
  Fed+ECB 4w                                 GOLD     hi-lo +0.28 (03-13) +0.04 (14-26) · timing +0.44/+0.12 vs long +0.58/+0.51
  retail money funds 4w (inflow = risk off?) SPY      hi-lo -0.11 (03-13) +0.11 (14-26) · timing +0.51/+0.65 vs long +0.42/+0.74
  retail money funds 4w (inflow = risk off?) TLT      hi-lo -0.06 (03-13) -0.31 (14-26) · timing +0.21/+0.20 vs long +0.36/+0.07
  retail money funds 4w (inflow = risk off?) HYG-IEF  hi-lo -1.10 (03-13) +0.13 (14-26) · timing +0.21/+0.23 vs long +0.02/+0.22
  retail money funds 4w (inflow = risk off?) GOLD     hi-lo +1.54 (03-13) +1.34 (14-26) · timing +0.29/+0.06 vs long +0.58/+0.51
  Fed net liquidity 13w                      SPY      hi-lo -1.40 (03-13) +1.33 (14-26) · timing +0.42/+0.71 vs long +0.42/+0.74
  Fed net liquidity 13w                      TLT      hi-lo -0.02 (03-13) +0.67 (14-26) · timing +0.19/+0.28 vs long +0.36/+0.07
  Fed net liquidity 13w                      HYG-IEF  hi-lo -0.84 (03-13) +0.14 (14-26) · timing +0.04/+0.04 vs long +0.02/+0.22
  Fed net liquidity 13w                      GOLD     hi-lo -0.13 (03-13) -0.00 (14-26) · timing +0.38/+0.32 vs long +0.58/+0.51
  Fed+ECB 13w                                SPY      hi-lo -2.50 (03-13) +1.18 (14-26) · timing +0.13/+0.77 vs long +0.42/+0.74
  Fed+ECB 13w                                TLT      hi-lo +1.80 (03-13) -0.10 (14-26) · timing +0.46/+0.17 vs long +0.36/+0.07
  Fed+ECB 13w                                HYG-IEF  hi-lo -1.95 (03-13) +0.58 (14-26) · timing -0.20/+0.26 vs long +0.02/+0.22
  Fed+ECB 13w                                GOLD     hi-lo +0.78 (03-13) -0.43 (14-26) · timing +0.51/+0.21 vs long +0.58/+0.51
  retail money funds 13w (inflow = risk off?) SPY      hi-lo -0.62 (03-13) -0.48 (14-26) · timing +0.46/+0.52 vs long +0.42/+0.74
  retail money funds 13w (inflow = risk off?) TLT      hi-lo -0.29 (03-13) +0.13 (14-26) · timing +0.37/+0.17 vs long +0.36/+0.07
  retail money funds 13w (inflow = risk off?) HYG-IEF  hi-lo -0.85 (03-13) -0.41 (14-26) · timing +0.15/+0.17 vs long +0.02/+0.22
  retail money funds 13w (inflow = risk off?) GOLD     hi-lo +1.24 (03-13) +2.13 (14-26) · timing +0.30/-0.32 vs long +0.58/+0.51
```

Verdict: **rejected** as a timing signal (no timing rule beats always long in both halves). Net liquidity → SPY appears only 2014-26 (+1.3 to +1.8 %/4w top-minus-bottom tercile) and has the opposite sign in 2003-13: a QE/RRP-era relationship, not a stable one. Only consistent leads in both halves: money-fund inflows → gold (+1.2 to +2.1 %/4w) and Fed net liquidity 4w → HYG−IEF (+0.5/+0.6); 24 tests, so they are leads for a fixed re-test, not findings.
