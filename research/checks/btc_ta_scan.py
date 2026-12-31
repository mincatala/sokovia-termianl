"""Technical-indicator scan, BTC Binance 1 h, discovery 2020-22 / confirmation 2023-26 / last 3 years."""
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
d=pd.read_parquet('/mnt/project-files/research-hist/binance_btc_1h.parquet').set_index('ts').sort_index(); d=d[~d.index.duplicated()]
c,h,l,o,qv=d.c,d.h,d.l,d.o,d.qv
ema=lambda x,n: x.ewm(span=n,adjust=False).mean()
lr=np.log(c).diff(); atr=(pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1)).ewm(span=14,adjust=False).mean()
F=pd.DataFrame(index=d.index)
vol_btc=qv/c; tp=(h+l+c)/3
for n in (24,72,168):
    vw=(tp*vol_btc).rolling(n).sum()/vol_btc.rolling(n).sum(); F[f'vwap{n}_dev']=(c-vw)/atr
    F[f'twap{n}_dev']=(c-tp.rolling(n).mean())/atr
day=d.index.floor('D'); svw=(tp*vol_btc).groupby(day).cumsum()/vol_btc.groupby(day).cumsum(); F['sess_vwap_dev']=(c-svw)/atr
m=ema(c,12)-ema(c,26); sg=ema(m,9); F['macd_hist']=(m-sg)/atr; F['macd']=m/atr; F['macd_cross']=np.sign(m-sg)-np.sign((m-sg).shift())
for a,b in ((9,21),(20,50),(50,200)): F[f'ema{a}_{b}']=(ema(c,a)-ema(c,b))/atr
F['px_ema200']=(c-ema(c,200))/atr
dlt=c.diff(); up=dlt.clip(lower=0).ewm(alpha=1/14,adjust=False).mean(); dn=(-dlt.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean(); F['rsi14']=100-100/(1+up/dn)
F['rsi_ext']=np.where(F.rsi14>70,1,np.where(F.rsi14<30,-1,0))
F['boll_z20']=(c-c.rolling(20).mean())/c.rolling(20).std()
F['stoch14']=(c-l.rolling(14).min())/(h.rolling(14).max()-l.rolling(14).min())
for n in (24,72): F[f'donch{n}']=np.where(c>=h.rolling(n).max().shift(),1,np.where(c<=l.rolling(n).min().shift(),-1,0))
pdm=(h.diff()).where((h.diff()>-l.diff())&(h.diff()>0),0); ndm=(-l.diff()).where((-l.diff()>h.diff())&(-l.diff()>0),0)
pdi=100*pdm.ewm(alpha=1/14,adjust=False).mean()/atr; ndi=100*ndm.ewm(alpha=1/14,adjust=False).mean()/atr
adx=(100*(pdi-ndi).abs()/(pdi+ndi)).ewm(alpha=1/14,adjust=False).mean(); F['adx']=adx; F['di_diff']=(pdi-ndi)
F['ret4_x_adx']=np.log(c/c.shift(4))*(adx>25).map({True:1,False:-1})   # momentum if trending, reversal if not
F['bollz_x_adx']=F.boll_z20*(adx>25).map({True:1,False:-1})
F=F.replace([np.inf,-np.inf],np.nan)
fwd={H:np.log(o.shift(-1-H)/o.shift(-1)) for H in (1,4,24)}
rows=[]
for col in F.columns:
  for H,y in fwd.items():
    z=pd.concat([F[col],y],axis=1).dropna(); z.columns=['x','y']
    ic=lambda q: q.x.rank().corr(q.y.rank())
    A,B,C3=z[z.index<'2023'],z[z.index>='2023'],z[z.index>='2024']
    s=lambda q: (np.sign(q.x-A.x.median())*q.y).iloc[::H].mean()*1e4
    rows.append(dict(f=col,H=H,ic_A=ic(A),ic_B=ic(B),ic_3y=ic(C3),bp_B=s(B),stable=np.sign(ic(A))==np.sign(ic(B))==np.sign(ic(C3))))
R=pd.DataFrame(rows); pd.set_option('display.width',200)
print(R.sort_values('ic_B',key=abs,ascending=False).round(3).to_string(index=False))
F.to_parquet('/tmp/btc/ta_feats.parquet')
