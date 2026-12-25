"""Features for the boosted model (all known at or before the signal trade)."""
import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np, pickle
def feats(E, tr, S, RV):
    E=E.sort_values(['id','t','n'],ascending=[True,True,False]).reset_index(drop=True)
    X=pd.DataFrame(index=E.index)
    X['lm']=P.logit(E.model.values); X['lp']=P.logit(E.pf_prev.values); X['tau']=E.tau.values
    X['asset']=E.asset.map({'BTC':0,'ETH':1,'SOL':2,'XRP':3}).values
    # spot returns over 5, 30, 120 min, in hourly-vol units
    for a in E.asset.unique():
        k=(E.asset==a).values; t_s,c_s=S[a]; t=E.t.values[k]
        i0=np.searchsorted(t_s,t,side='right')-1
        f=P.har_features(RV[a]); hv=np.sqrt(f.h24.reindex((t//3600)*3600).values)
        for mins in (5,30,120):
            i1=np.searchsorted(t_s,t-60*mins,side='right')-1
            X.loc[k,f'r{mins}']=np.log(c_s[i0]/c_s[np.maximum(i1,0)])/(hv*np.sqrt(mins/60))
        X.loc[k,'hv']=hv
    # market's own flow over the previous hour: price change, trades, signed first-outcome dollars
    g=E.groupby('id')
    E['sf']=np.where(E.side_first,1,-1)*E.usd
    out=[]
    for k,d in g:
        t=d.t.values; pf=d.pf_prev.values; sf=np.r_[0,np.cumsum(d.sf.values)[:-1]]  # flows before this trade
        j=np.searchsorted(t,t-3600,side='left')
        out.append(pd.DataFrame({'dp1h':pf-pf[j],'n1h':np.arange(len(t))-j,'flow1h':sf-sf[j],'age':t-t[0]},index=d.index))
    X=X.join(pd.concat(out))
    X['flow1h']=np.sign(X.flow1h)*np.log1p(np.abs(X.flow1h))
    return E, X
if __name__=='__main__':
    co,Z=pickle.load(open('/tmp/w/h45_cz.pkl','rb')); S=P.spot(); RV=P.hourly_rv(S)
    E=pd.read_parquet(sys.argv[1]); tr=pd.read_parquet(sys.argv[2])
    E,X=feats(E,tr,S,RV); E.to_parquet(sys.argv[3]); X.to_parquet(sys.argv[4]); print(X.describe().T)
