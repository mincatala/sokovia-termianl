import numpy as np,pandas as pd
d=pd.read_parquet('/mnt/project-files/research-hist/binance_btc_1h.parquet').set_index('ts').sort_index(); d=d[~d.index.duplicated()]
F=pd.read_parquet('/tmp/btc/ta_feats.parquet'); o=d.o
P=np.where(d.index<'2023','A',np.where(d.index<'2025','B','C'))
for col in ['stoch14','sess_vwap_dev','boll_z20','vwap24_dev','rsi14']:
  for H in (1,4,8):
    y=np.log(o.shift(-1-H)/o.shift(-1))*1e4
    X=pd.DataFrame({'x':F[col],'y':y,'P':P}).dropna()
    X['q']=X.groupby('P').x.transform(lambda s: pd.qcut(s,10,labels=False))
    t=X.groupby(['q','P']).y.mean().unstack().round(1)
    print(col,'H',H,'| decile 0 (most oversold) ... 9 (most overbought), bp'); print(t.T.to_string())
