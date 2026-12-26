# Forced-flow ideas, scored before any data look (26 Dec 2026)

Filters set by Pau after HB1-HB43:
1. **Forced**: someone must trade, with no choice of price or date (index rule, mandate, contractual cash flow).
2. **Narrow**: the market is small relative to that flow.
3. **Awkward for big players**: few days a year, small capacity.

Score 0-3 on each filter, plus data (0-2: 2 = free daily history over 15+ years). Already tested ideas are listed for reference.

| Idea | Forced | Narrow | Awkward | Data | Total | Note |
|---|---|---|---|---|---|---|
| **TIPS month-end index extension, hedged with nominals** | 3 | 3 | 2 | 2 (TIP, IEF 2003+; FRED DFII10/DGS10) | **10** | TIPS index funds must extend duration at month end like nominal funds; the TIPS market is about 1/15 of nominals, so the extra buying should show beyond the nominal month-end effect. |
| **Muni summer reinvestment (June-July coupons and redemptions)** | 3 | 3 | 2 | 2 (VWITX since 1977, MUB 2007+) | **10** | About a third of yearly muni principal and coupons are paid on 1 June and 1 July; muni funds and SMAs must reinvest in a market with little new supply. |
| **Muni month-end index extension, hedged** | 3 | 3 | 2 | 2 | **10** | Same index-extension logic as Treasuries, in a narrow market. |
| Euro Stoxx 50 dividend reinvestment (Apr-May) | 2 | 1 | 2 | 1 (needs per-company ex-dates) | 6 | Dividends spread over weeks; price-index futures already fall by the dividend. |
| Gilt month-end extension (UK LDI) | 3 | 2 | 2 | 0 (no free daily gilt data on allowed hosts) | 7 | Parked for data. |
| Russell reconstitution (June) | 3 | 1 | 0 | 1 | 5 | Huge, heavily front-run. |
| S&P quarterly rebalance / triple witching | 3 | 0 | 0 | 2 | 5 | Arbitraged. |
| Japan fiscal year-end (March) repatriation | 1 | 1 | 2 | 2 | 6 | HB22 rejected. |
| Nikkei dividend reinvestment | 3 | 2 | 3 | 2 | 10 | HB20: re-test Mar/Sep 2027. |
| US Treasury month-end | 3 | 1 | 2 | 2 | 8 | HB13 / ZF: validated in research, paper-trade 2027. |
| Commodity index roll | 3 | 1 | 1 | 1 | 6 | HB14 rejected. |
| VIX settlement | 2 | 2 | 2 | 2 | 8 | HB23 rejected. |

**Tested now (top 3):** HB44 TIPS month-end hedged, HB45 muni summer reinvestment, HB46 muni month-end hedged.
Each TOML is written before the series are downloaded or looked at. Not investment advice.
