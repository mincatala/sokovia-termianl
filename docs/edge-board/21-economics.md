# Edge board · 21 · Economics of the traffic light (first principles)

Role: who pays each leg, and what sign each asset's next-period return should have in each state. Thinking only, no data touched. Not investment advice.

## 1. Who pays, leg by leg (first principles)

**SVXY in calm: risk bearing, not skill.** Hedgers pay: pension and insurance mandates, structured-product desks and long-vol ETP holders (VXX/VIXY lose −50 %/yr) buy VIX futures and puts above fair value. They accept it because insurance is their job (a structural mandate). Nobody "faster" takes it all away because the payoff is a crash put: capital charges and career risk cap the supply of sellers. Two parts: (a) the variance premium (VIX > realised 86 % of days, H27), (b) roll-down in contango. Both are compensation for the tail (6 Feb 2018 −84 % overnight). **Expected sign: positive.** But the dollar premium scales with the vol level, so calm is the state where the premium is *smallest* in absolute terms. "SVXY only in calm" is mainly a variance filter.

**Gold in the middle: nobody pays.** Gold has no cash flow and no natural seller who loses to you in mid-vol states. Flight-to-quality buying happens *at the same time* as the stress, not before it. The only links to its next-period return are slow ones (real rates, the dollar, central-bank buying), and the vol light measures none of them. **Expected sign: the unconditional drift, about the same in every state.** In the worst state it can be negative: in March 2020 margin calls forced sales of gold for cash. Gold is a parking spot that cuts portfolio variance. Any extra return in the backtest is the 2019-2025 gold bull, i.e. which sample was picked.

**Long mid-term VIX futures (VXZ) in crashes: you are the payer.** Holding long vol means paying the premium (VXZ −3.6 %/yr). It can earn money only through **forced flows that keep going**: leveraged and inverse VIX ETPs buy futures into the close after vol rises, vol-target and risk-parity funds sell with a lag, dealers short gamma add to moves, and margin calls trigger more selling. These do cause short-lived momentum in vol. But they play out over hours to a few days, and the VIX then mean-reverts. When the curve is inverted (backwardation), the mid-term future already prices that reversion in. **Expected sign: positive for 1 to 3 days after the first leg down, negative at 21 days.** On our data, 12 of the 20 worst SVXY days were jumps from calm, so a light set at the close usually switches after the gap.

## 2. Expected signs, next period (about 5 to 21 days)

| State | SVXY | Gold | VXZ |
|---|---|---|---|
| Calm (contango, VRP > 0) | + small | drift | − (roll-down) |
| Middle (flat curve, VIX elevated) | + larger, fatter tail | drift | − smaller |
| Crash (backwardation) | − at 1-3 d, + at 21 d (reversion) | ambiguous (dash for cash) | + at 1-3 d, − at 21 d |

**Real return predictability (my view):** only the **term-structure slope → short-vol return** link. Carry is known in advance (contango is the roll you will earn) and it is a recognised predictor of VIX-futures returns. Our placebo on the curve exit already gave p 0.047. **Volatility (sizing) only:** the VIX level, and almost everything about gold. **Most likely marketing:** the VXZ leg. It is 2.65 % of days, so perhaps 5 to 8 independent episodes. Its thresholds are fitted, and its payoff depends on hour-level timing. The "four times the S&P" headline also leans on picking the gold sample.

**Prior (outside view, a guess):** about 10 % that the light shows sign predictability beyond "hold less SVXY when vol is high", net of costs. After 23 rejections, including six short-vol variants (H33-H38), it should be lower, not higher.

## 3. State variables (at most 4, fixed in advance)

1. **VIX3M/VIX slope** (or VIX/VIX3M). It is the carry of the trade, so it is the main *sign* candidate.
2. **VRP gap: VIX² minus the HAR forecast of realised variance** (F1 valid). It is the expected payoff of being short variance. Use it only together with (1): on its own it was long into February 2018 (H37).
3. **log VIX level, as a control.** It sets the scale. If (1) and (2) lose significance once returns are scaled by VIX, the light is only sizing.
4. **VVIX/VIX.** This is the price hedgers pay for convexity while the VIX is still low. It is the only one of the four that could flag a jump from calm, which is where the tail losses come from.

Left out on purpose: trend, credit and GEX. They belong in the omitted-variable controls for item 4, not in the light.

## Kill criteria (falsifiability, fixed now)
* If the slope coefficient on SVXY's next 5-21 day return becomes insignificant (HAC t < 2 in the 2019+ confirmation) once returns are divided by lagged VIX, the light is sizing and adds nothing to H33/H35.
* If gold's mean return does not differ between states (|t| < 2), drop the gold leg and go to cash or IEF.
* If VXZ in the crash state has a negative mean at 5 days, or fewer than 10 independent episodes, the leg is marketing.

Bias check: we built the short-vol pipeline (sunk cost), and three legs make a neat story (narrative fallacy). The premium is real, but that is risk bearing, not skill.
