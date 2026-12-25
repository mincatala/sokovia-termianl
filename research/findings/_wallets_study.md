# Who wins on Polymarket, and how (25 Dec 2026)

Public data only (data-api v2 leaderboard, positions, trades). No wallet addresses or names are stored in the
repository; the downloads live in the research database (`research/checks/pm_wallets_download.py`). Not investment advice.

## Sample
- Leaderboard by PnL, all-time and last month, top 100 in 10 categories (overall, politics, sports, crypto, culture,
  economics, finance, tech, weather, esports): 1,467 distinct wallets. Studied the 400 best ranked.
- Their resolved positions (closed + redeemable; `REDEEMABLE` already includes lost ones, so deduplicated), capped at the
  3,000 most recent per status and aligned to a common window per wallet: 687,428 positions, median 188 days per wallet.
  Our PnL matches the leaderboard (correlation 0.66, many wallets to the dollar).
- Their last 7 days of fills, all fills and taker-only (`taker_only=false/true`), to get the maker share: 591,558 fills.

## Where they win (resolved positions of the 400)
| Category | Positions | PnL | ROI on cost |
|---|---|---|---|
| Politics | 45,703 | $142 M | 9.9 % |
| Sports | 198,082 | $108 M | 3.4 % |
| Other | 93,679 | $26 M | 4.2 % |
| Economics | 7,089 | $12 M | 3.2 % |
| Crypto price | 64,212 | $11 M | 2.8 % |
| Weather | 128,386 | $4.3 M | 6.7 % |
| Mentions | 14,075 | $1.6 M | 3.7 % |
| Crypto up/down | 108,600 | $1.1 M | 2.0 % |

## Six styles (rules on the wallet's own numbers)
| Style | Wallets | PnL | Aggregate ROI | Signature |
|---|---|---|---|---|
| Concentrated conviction | 96 | $215 M | 45 % | median 38 positions, top 10 = 99 % of profits, politics/sports |
| Discretionary / mixed | 113 | $52 M | 1.7 % | ~1,500 positions, mostly sports |
| Favourites grinder | 75 | $26 M | 2.0 % | ≥ 60 % of cost above 0.80, win 66 % |
| Market maker (bot) | 64 | $7.7 M | 0.5 % | 97 % maker, 24 h, 260 fills/day, both sides of 26 % of markets |
| Fast taker (bot) | 39 | $4.0 M | 2.0 % | 440 fills/day, 68 % taker, 24 h |
| Longshot hunter | 13 | $1.7 M | 4.1 % | ≥ 35 % of cost below 0.20, few huge wins |

- Favourites are not where grinders make money: on their own positions bought at 0.90-0.95 ROI is −1.0 %, at
  0.95-0.98 −1.6 %, above 0.98 −1.9 %; their profit comes from positions bought below 0.50 (+21.6 %).
- Persistence between the two halves of each wallet's window (Spearman of ROI ranks; selection on all-time PnL biases
  the share of winners upward, not the rank correlation): market makers 0.29, favourites 0.25, fast takers 0.14,
  discretionary 0.11, conviction −0.12, longshots −0.60. Systematic styles persist; big bets do not (luck or private
  information). By category: crypto price 0.29, crypto up/down 0.22, economics 0.17, politics 0.16, weather 0.13,
  sports 0.02.
- Weather bots: 54 wallets with 140,446 weather fills in a week; two weather makers earn ~19-20 % ROI. Their fills
  cluster in minutes 0-10 of every hour (24.6 % of fills vs ~16 % expected), i.e. right after the hourly METAR
  observations / hourly model runs. That is an information edge measured in minutes, not milliseconds.

## Next
Weather intraday (observations so far + remaining diurnal rise vs bucket prices right after each METAR), scored at
traded prices. Needs the Iowa Environmental Mesonet ASOS/METAR archive.
