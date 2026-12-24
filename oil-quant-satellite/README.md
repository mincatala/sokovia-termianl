# oil-quant-satellite · paper

Pau's oil model (WTI and Brent, Hyperliquid xyz:CL and xyz:BRENTOIL) as he specified it: five modules on one DuckDB
file, `data/processed/oil_quant.duckdb`. The terminal installs these files next to its engine
(`~/.terminal-geomacro/oil-quant-satellite`, SHA-256 checked) and the engine keeps `run_paper.py` running 24/7.
Results show in Commodities › OIL MODEL · PAPER. Not investment advice.

| File | What |
|---|---|
| `01_market_data.py` | yfinance CL=F BZ=F RB=F HO=F DX-Y.NYB (Yahoo chart fallback), EIA Cushing weekly (API v2 with `EIA_API_KEY`, else the public page), Hyperliquid candles, funding and live snapshot |
| `02_ais_collector.py` | Norway AIS TCP (153.44.253.27, ports 4712 then 5631) with pyais, Finland Digitraffic MQTT (meri.digitraffic.fi, websockets), tankers 80-89, draught changes near oil terminals |
| `03_satellite_sar.py` | Sentinel-1 GRD over Cushing via openeo (Copernicus Data Space) + opencv → `shadow_index`. Run `python 03_satellite_sar.py --login` once yourself (free account) |
| `04_train_model.py` | the original LightGBM + TimeSeriesSplit code; features with < 60 days wait; at 00:03 UTC the day's probability is frozen (`predictions`, `paper_log.ndjson` hash chain) |
| `05_hyperliquid_bot.py` | paper (default): live mid fills, taker fee, hourly funding; isolated, ≤ 2x on 200 USDC, 2-3 barrels, SL 1.5 × ATR(14), TP 1:2, closes at the UTC day end. `testnet` needs `HL_TESTNET_SECRET`, set by you. No mainnet mode |
| `run_paper.py` | the 24/7 scheduler and the forward record |

By hand: `pip install -r requirements.txt`, then `python run_paper.py`. The historical test of the market inputs
(research H41) was rejected; this is a forward test.
