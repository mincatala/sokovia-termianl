import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
D=pd.read_parquet('/tmp/oc/cm_onchain.parquet')
out=[]
for a,g in D.groupby('asset'):
    g=g.set_index('ts').sort_index(); p=g.PriceUSD
    f=pd.DataFrame(index=g.index)
    net=(g.FlowInExNtv-g.FlowOutExNtv)/g.SplyCur*1e4
    for n in (1,7,30): f[f'netflow_{n}d']=net.rolling(n).sum()
    f['exsupply_chg7']=np.log(g.SplyExNtv/g.SplyExNtv.shift(7)); f['exsupply_chg30']=np.log(g.SplyExNtv/g.SplyExNtv.shift(30))
    f['inflow_z']=(g.FlowInExNtv-g.FlowInExNtv.rolling(90).mean())/g.FlowInExNtv.rolling(90).std()
    for c,nm in (('AdrActCnt','aa'),('TxCnt','tx'),('TxTfrCnt','tfr'),('AdrBalCnt','bal')):
        f[f'{nm}_g7_28']=np.log(g[c].rolling(7).mean()/g[c].rolling(28).mean())
    f['fee_z']=(np.log(g.FeeTotNtv)-np.log(g.FeeTotNtv).rolling(90).mean())/np.log(g.FeeTotNtv).rolling(90).std()
    if a=='btc': f['hash_ribbon']=np.log(g.HashRate.rolling(30).mean()/g.HashRate.rolling(60).mean())
    f['mvrv']=np.log(g.CapMVRVCur); f['mvrv_z']=(f.mvrv-f.mvrv.rolling(365).mean())/f.mvrv.rolling(365).std()
    f['mvrv_chg30']=f.mvrv.diff(30)
    f['mom30']=np.log(p/p.shift(30))   # reference
    f=f.replace([np.inf,-np.inf],np.nan)
    for H in (1,5,20):
        y=np.log(p.shift(-1-H)/p.shift(-1))   # from close D+1
        for c in f.columns:
            z=pd.concat([f[c],y],axis=1).dropna(); z.columns=['x','y']
            ic=lambda q: q.x.rank().corr(q.y.rank()) if len(q)>100 else np.nan
            A,B,C=z[z.index<'2021'],z[z.index>='2021'],z[z.index>='2024']
            out.append(dict(asset=a,f=c,H=H,ic_A=ic(A),ic_B=ic(B),ic_3y=ic(C),nA=len(A),stable=np.sign(ic(A))==np.sign(ic(B))==np.sign(ic(C))))
R=pd.DataFrame(out); pd.set_option('display.width',200)
R['minabs']=R[['ic_A','ic_B','ic_3y']].abs().min(axis=1)*R.stable
print(R.sort_values('minabs',ascending=False).round(3).head(40).to_string(index=False))
print('== partial IC after removing 30d momentum')
for a,g in D.groupby('asset'):
    g=g.set_index('ts').sort_index(); p=g.PriceUSD
    mom=np.log(p/p.shift(30)); ex7=np.log(g.SplyExNtv/g.SplyExNtv.shift(7)); ex30=np.log(g.SplyExNtv/g.SplyExNtv.shift(30))
    for nm,x in (('ex7',ex7),('ex30',ex30)):
        for H in (5,20):
            y=np.log(p.shift(-1-H)/p.shift(-1)); z=pd.concat([x,mom,y],axis=1).dropna(); z.columns=['x','m','y']
            res=[]
            for lab,q in (('A',z[z.index<'2021']),('B',z[z.index>='2021']),('3y',z[z.index>='2024'])):
                xr=q.x.rank(); mr=q.m.rank(); yr=q.y.rank()
                bx=np.polyfit(mr,xr,1); xres=xr-np.polyval(bx,mr); by=np.polyfit(mr,yr,1); yres=yr-np.polyval(by,mr)
                res.append(round(np.corrcoef(xres,yres)[0,1],3))
            print(a,nm,H,'corr with mom',round(z.x.corr(z.m),2),'partial IC A/B/3y',res)
