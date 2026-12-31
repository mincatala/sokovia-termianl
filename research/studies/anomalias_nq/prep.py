import pandas as pd,numpy as np,glob
x=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob('/tmp/data/nq/NQ_*.parquet'))])
x['ts']=pd.to_datetime(x.timestamp).dt.tz_localize('UTC').dt.tz_convert('America/New_York')
x=x.drop(columns='timestamp').drop_duplicates('ts').set_index('ts').sort_index()
print(len(x),x.index.min(),x.index.max())
x.to_pickle('nq1m.pkl')
# biggest 1-min jumps (roll detection)
j=(x.open/x.close.shift()-1).abs();print(j.nlargest(12))
