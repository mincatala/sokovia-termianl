import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
exec(open('/tmp/opt/long.py').read().split("rows=[]")[0])
Mo=R.groupby(R.index.to_period('M')).sum()        # monthly excess returns
Ye=Y.groupby(Y.index.to_period('M')).last()
slope=Ye['DGS10']-Ye['DGS3MO'].fillna(Ye['DGS1'])
slope2=Ye['DGS5']-Ye['DGS3MO'].fillna(Ye['DGS1'])
mom=lambda s,n: Mo[s].rolling(n).sum()
for tgt in ('DGS5','DGS10','DGS2'):
    for lab,x in (('slope10-3m',slope),('slope5-3m',slope2),('mom3',mom(tgt,3)),('mom12',mom(tgt,12)),('yield chg 6m',-(Ye[tgt]-Ye[tgt].shift(6)))):
        out=[]
        for a,b in (('1990','2007'),('2008','2025')):
            d=pd.concat([x.shift(1),Mo[tgt]],axis=1).dropna()[a:b]; d.columns=['x','y']
            ic=d.x.rank().corr(d.y.rank()); p=np.sign(d.x)*(1 if 'slope' not in lab else 1)
            if 'slope' in lab: p=(d.x>d.x.expanding().median().shift(1)).astype(float)  # long when slope above its past median, else flat
            sr=(p*d.y).mean()/(p*d.y).std()*np.sqrt(12); bh=d.y.mean()/d.y.std()*np.sqrt(12)
            out.append(f"{a}: IC {ic:+.2f} strat SR {sr:+.2f} vs hold {bh:+.2f}")
        print(f"{tgt} {lab:13s}"," | ".join(out))
