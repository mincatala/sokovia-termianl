# What explains each asset's weekly move (contemporaneous attribution)

Weekly log returns regressed on seven drivers measured in the same week. **R²** = share of the asset's weekly
variance the drivers explain together; each driver's number = its Shapley share of R² (they add up to R²);
sign = direction of its standardised beta. Where it comes from, not what comes next. An asset is never
explained by itself (SPY without stocks, USO without oil, etc.). Signs are partial (given the other drivers), so with
correlated drivers (stocks, credit, VIX) a sign can look odd; the shares are the robust part.

Reading: equities are stocks + credit + VIX (60-90 %); Treasuries and IG are the 10y (70-97 %); FX and silver are the
dollar and gold; **oil (13-29 %), gold (23-27 %), the dollar (26-34 %) and BTC (1-9 %) are mostly unexplained** by
the other drivers: their moves come from their own news and flows. XLE switched from stocks to oil after 2019.

| Asset | Period | R² | Main driver | stocks | rates (10y Δ) | dollar | credit (HYG−IEF) | oil | gold | VIX Δ |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | 2010-18 | 79% | VIX Δ | — | −7% | −1% | +27% | −5% | +0% | −39% |
| SPY | 2019-26 | 81% | VIX Δ | — | −3% | −7% | +32% | −2% | +2% | −35% |
| QQQ | 2010-18 | 86% | stocks | +43% | −3% | +0% | −14% | −3% | −0% | −22% |
| QQQ | 2019-26 | 89% | stocks | +51% | +1% | +3% | −12% | −1% | −1% | +19% |
| IWM | 2010-18 | 83% | stocks | +37% | −5% | +1% | +17% | +4% | +0% | −19% |
| IWM | 2019-26 | 77% | stocks | +33% | −1% | −6% | +19% | +1% | −1% | −16% |
| EFA | 2010-18 | 85% | stocks | +30% | −4% | −9% | +17% | +5% | −1% | −19% |
| EFA | 2019-26 | 84% | stocks | +29% | −1% | −17% | +15% | −1% | +3% | −18% |
| EEM | 2010-18 | 68% | stocks | +22% | −3% | −4% | +14% | +5% | +3% | −17% |
| EEM | 2019-26 | 62% | stocks | +22% | +1% | −9% | +9% | −1% | +5% | −16% |
| TLT | 2010-18 | 84% | rates (10y Δ) | −6% | −53% | +0% | +17% | −3% | −2% | −4% |
| TLT | 2019-26 | 86% | rates (10y Δ) | +2% | −66% | +2% | −11% | −2% | +2% | −1% |
| IEF | 2010-18 | 97% | rates (10y Δ) | −6% | −78% | −1% | — | +3% | +4% | −5% |
| IEF | 2019-26 | 97% | rates (10y Δ) | −0% | −89% | −3% | — | +2% | +3% | −1% |
| LQD | 2010-18 | 71% | rates (10y Δ) | −1% | −57% | −1% | +7% | −0% | −2% | −1% |
| LQD | 2019-26 | 86% | rates (10y Δ) | −12% | −43% | −7% | +17% | +0% | +3% | +2% |
| HYG | 2010-18 | 59% | stocks | +27% | −2% | −2% | — | +9% | +1% | −18% |
| HYG | 2019-26 | 69% | stocks | +43% | −3% | −10% | — | +2% | −2% | +9% |
| TIP | 2010-18 | 69% | rates (10y Δ) | +2% | −48% | −2% | +8% | +2% | +6% | −1% |
| TIP | 2019-26 | 62% | rates (10y Δ) | +4% | −40% | −5% | −5% | +2% | +6% | −1% |
| GLD | 2010-18 | 27% | dollar | +0% | −6% | −17% | +1% | +2% | — | +0% |
| GLD | 2019-26 | 23% | dollar | +3% | −4% | −14% | −1% | +0% | — | −1% |
| SLV | 2010-18 | 71% | gold | +2% | +1% | −8% | −1% | +3% | +54% | −2% |
| SLV | 2019-26 | 69% | gold | +4% | +1% | −6% | +2% | +1% | +52% | −2% |
| USO | 2010-18 | 29% | credit (HYG−IEF) | −5% | −3% | −3% | +12% | — | +2% | −4% |
| USO | 2019-26 | 13% | credit (HYG−IEF) | −2% | +2% | +0% | +4% | — | +0% | −4% |
| DBC | 2010-18 | 82% | oil | +5% | +2% | −5% | +7% | +51% | +8% | −4% |
| DBC | 2019-26 | 75% | oil | +4% | +2% | −1% | +5% | +55% | +5% | +2% |
| UUP | 2010-18 | 26% | gold | −2% | +1% | — | −1% | −3% | −17% | −1% |
| UUP | 2019-26 | 34% | gold | −8% | +6% | — | −5% | +0% | −13% | −2% |
| FXE | 2010-18 | 95% | dollar | −1% | +0% | −85% | +1% | −1% | −6% | −0% |
| FXE | 2019-26 | 89% | dollar | −5% | +2% | −71% | +4% | −0% | −6% | +1% |
| FXY | 2010-18 | 47% | dollar | −2% | −11% | −16% | −5% | −1% | +9% | +3% |
| FXY | 2019-26 | 51% | dollar | −1% | −15% | −29% | −2% | +0% | +4% | +1% |
| VNQ | 2010-18 | 58% | stocks | +26% | −7% | −2% | +9% | −1% | +1% | −12% |
| VNQ | 2019-26 | 74% | stocks | +26% | −9% | −6% | +23% | +1% | +2% | +7% |
| XLE | 2010-18 | 81% | stocks | +25% | +5% | −2% | +15% | +20% | +1% | +13% |
| XLE | 2019-26 | 54% | oil | +9% | +2% | −2% | +10% | +23% | −0% | −7% |
| XLF | 2010-18 | 83% | stocks | +38% | +8% | −1% | +17% | −3% | −0% | +17% |
| XLF | 2019-26 | 76% | stocks | +31% | −2% | −4% | +25% | +2% | −1% | −12% |
| XLK | 2010-18 | 85% | stocks | +42% | −4% | +0% | −14% | −3% | −0% | −22% |
| XLK | 2019-26 | 84% | stocks | +49% | +1% | +3% | −12% | −1% | −1% | +18% |
| XLU | 2010-18 | 36% | stocks | +14% | −7% | −1% | +4% | −1% | +1% | −8% |
| XLU | 2019-26 | 50% | stocks | +17% | −7% | +3% | +13% | +1% | +4% | −5% |
| XLV | 2010-18 | 73% | stocks | +39% | −2% | −0% | −10% | −2% | −0% | −19% |
| XLV | 2019-26 | 52% | stocks | +25% | −2% | −4% | +8% | −1% | +2% | −11% |
| BTC | 2010-18 | 1% | VIX Δ | −0% | +0% | +0% | −0% | −0% | +0% | −0% |
| BTC | 2019-26 | 9% | dollar | +2% | +0% | −3% | −1% | +0% | +2% | −1% |

Not investment advice.