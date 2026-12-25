# H23_vol_forecast · GEX, OpEx and fragility vs HAR + VIX for the 5-day SPY variance

Run 2026-12-24T13:21:41+00:00 UTC · status **rejected** · forecast test (QLIKE, Diebold-Mariano), spec fixed in `docs/edge-board/16-board-decision.md`, one config, booked as one trial.

| Sample | n | QLIKE HAR+VIX | QLIKE full | Gain | DM t | p (one-sided) |
|---|---|---|---|---|---|---|
| 2016+ | 2754 | 0.3947 | 0.3914 | 0.83 % | 0.35 | 0.3628 |
| 2018+ | 2251 | 0.3938 | 0.3931 | 0.16 % | 0.06 | 0.4745 |
| 2018-21 | 1008 | 0.502 | 0.5081 | -1.21 % | -0.28 | 0.6098 |
| 2022+ | 1243 | 0.306 | 0.2999 | 1.99 % | 1.15 | 0.1243 |

Ablations in 2018+ (reported, not used): GEX z 0.31 %, OpEx share 0.04 %, fragility 0.85 %.

Reading: once the VIX is in the regression, GEX, the expiry calendar and fragility breadth add almost nothing to the
5-day variance forecast (0.16 % in 2018+, negative in 2018-21). H4's "GEX predicts the range" is mostly what the VIX
already prices. As fixed in advance: nothing goes in the terminal, no variants, the vol-forecast line is closed.
Timing note: GEX is published 13:00 UTC the next day, so the forecast at the close of t uses GEX(t-1).

Not investment advice.
