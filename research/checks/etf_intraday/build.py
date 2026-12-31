"""Build 5-minute closes (New York regular hours) from Pau's purchased 1-minute OHLCV files ("data 67", not in the repo).
Runs on his PC's VM, where the folder is mounted read-only at ~/mnt/data 67. Output: ~/bars/<SYM>.pkl (pickle, no pyarrow there).
Usage: python3 build.py SPY IWM TLT GLD USO VIXY XLE XLF XLK ARKK QQQ"""
import pandas as pd, numpy as np, sys, os
src = os.path.expanduser('~/mnt/data 67/')
files = {'SPY': 'SPY_ohlcv_1min_2010-01-04_2026-01-20.csv', 'QQQ': 'QQQ_ohlcv_1min_2011-03-23_2026-01-20.csv', 'IWM': 'IWM_ohlcv_1min_2010-01-04_2026-01-20.csv',
         'TLT': 'TLT_ohlcv_1min_2010-01-04_2026-01-20.csv', 'GLD': 'GLD_ohlcv_1min_2010-01-04_2026-01-20.csv', 'USO': 'USO_ohlcv_1min_2010-01-04_2026-01-20.csv',
         'VIXY': 'VIXY_ohlcv_1min_2011-01-04_2026-01-20.csv', 'XLE': 'XLE_ohlcv_1min_2010-01-04_2026-01-20.csv', 'XLF': 'XLF_ohlcv_1min_2010-01-04_2026-01-20.csv',
         'XLK': 'XLK_ohlcv_1min_2010-01-04_2026-01-20.csv', 'ARKK': 'ARKK_ohlcv_1min_2014-10-31_2026-01-20.csv'}
for s in sys.argv[1:]:
    d = pd.read_csv(src + files[s], usecols=['timestamp', 'close', 'volume'])
    t = pd.to_datetime(d.timestamp).dt.tz_localize('UTC').dt.tz_convert('America/New_York')
    d.index = t.dt.tz_localize(None); d = d[(d.index.time > pd.Timestamp('09:30').time()) & (d.index.time <= pd.Timestamp('16:00').time())]
    b = d.close.resample('5min', label='right', closed='right').last()
    b = b[(b.index.time > pd.Timestamp('09:30').time()) & (b.index.time <= pd.Timestamp('16:00').time())].dropna()
    b.to_frame(s).to_pickle(os.path.expanduser(f'~/bars/{s}.pkl'))
    print(s, len(d), len(b), b.index[0], b.index[-1], flush=True)
