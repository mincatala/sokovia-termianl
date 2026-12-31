# H28_btc_dollar · Bitcoin only when the dollar has been weakening over the last quarter

Run 2026-12-24T14:16:55+00:00 UTC · status **rejected** (DSR 0.94 < 0.95)

Hypothesis: Found by the relationship scan (stage 1, `python -m sokoresearch explore`, 1,783 pairs): the 13-week change of
the dollar is negatively related to bitcoin's next 13 weeks in the discovery sample (2010-2018, rank IC -0.41), in
the confirmation sample (2019-2026, -0.38) and in the last three years (-0.29), with a positive out-of-sample R² in
both. As a strategy: hold BTC on weeks when the dollar's 13-week change, z-scored on its own past, is below a fixed
threshold, flat otherwise, rebalanced weekly. It beats holding BTC with the same average exposure, net of costs,
out of sample.

Why someone pays for it: A weaker dollar loosens global dollar funding and raises the appetite for the most liquidity-sensitive asset;
a stronger dollar tightens it (Bruno and Shin's dollar-credit channel; crypto as a high-beta liquidity asset).
Payer: leveraged and dollar-funded holders forced to cut risk when dollar funding tightens. Caveat: one pair out of
1,783 scanned; about 12 consistent pairs are expected by chance and 18 were found, so this is a candidate, not a fact.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.83773 |
| Return / vol (ann.) | 0.309302 / 0.369215 |
| Max drawdown | -0.563251 |
| Newey-West t | 2.244866 |
| DSR (4 trials) | 0.936867 |
| PBO | 0.208 |
| Subperiod Sharpes | [1.209203, 0.48431, 0.794848] |
| Bootstrap p | 0.031968 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-20 02:00:00; best config on it: `broad_thr+0.5`. Configs tried this run: 4.

Raw (not excess) net metrics: uup_thr+0.0: Sharpe 0.93, max DD -66%, exposure 34%; uup_thr+0.5: Sharpe 0.96, max DD -75%, exposure 56%; broad_thr+0.0: Sharpe 0.91, max DD -66%, exposure 43%; broad_thr+0.5: Sharpe 1.13, max DD -79%, exposure 62%. Buy and hold BTC: Sharpe 1.22, max DD -88%. Weekly bars, ppy 52.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.