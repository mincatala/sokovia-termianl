import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from math import erf,sqrt
exec(open('/tmp/vxs/m14.py').read().split("# --- proxy normalizado")[0])
OUT='/mnt/project-files/vix-ratio/'
def P(*a): print(*a,flush=True)
I=yh('spy').loc['2005-01-01':'2026-12-30'].index
cashI=cash.reindex(I).fillna(0); fin=cashI+0.005/252
vxtlt=pd.read_csv(D+'cboe/VXTLT.csv'); vxtlt.index=pd.to_datetime(vxtlt.DATE,format='%m/%d/%Y'); vxtlt=pd.to_numeric(vxtlt.VXTLT,errors='coerce')
A={'SPY':('spy',fred('VIXCLS')),'QQQ':('QQQ',fred('VXNCLS')),'IWM':('IWM',fred('RVXCLS')),'GLD':('GLD',fred('GVZCLS')),'TLT':('TLT',vxtlt),'BTC':('BTC-USD',None)}
PX={};IVs={}
for k,(t,iv) in A.items():
    d=yh(t); d=d.reindex(d.index.union(I)).ffill().reindex(I) if k=='BTC' else d.reindex(I)
    PX[k]=d; IVs[k]=None if iv is None else al(iv).reindex(I)
H=10
def forecasts(k):
    r=np.log(PX[k].ac).diff(); v=r**2*252; y=np.log(v.rolling(H).mean().shift(-H))
    X=pd.DataFrame({'d':np.log(v+1e-8),'w':np.log(v.rolling(5).mean()),'m':np.log(v.rolling(22).mean())})
    if IVs[k] is not None: X['iv']=np.log((IVs[k]/100)**2)
    out={}
    for nm,cols in [('HAR',['d','w','m']),('HAR+IV',['d','w','m','iv'])]:
        if not set(cols)<=set(X): continue
        p=pd.Series(np.nan,index=I); b=None
        for i in range(300,len(I)):
            if b is None or i%21==0:
                tr=pd.concat([X[cols],y.rename('y')],axis=1).iloc[:i-H].dropna()
                if len(tr)<250: continue
                A_=np.c_[np.ones(len(tr)),tr[cols].values]; b=np.linalg.lstsq(A_,tr.y.values,rcond=None)[0]; s2=np.var(tr.y.values-A_@b)
            xv=X[cols].iloc[i].values
            if b is not None and not np.isnan(xv).any(): p.iloc[i]=np.sqrt(np.exp(np.r_[1,xv]@b+0.5*s2))
        out[nm]=p
    out['RV20']=np.sqrt(v.rolling(20).mean()); out['lr']=np.sqrt(v.expanding(252).mean())  # vol de largo plazo conocida
    return out,r
FC={};R={}
for k in A: FC[k],R[k]=forecasts(k); P(k,'previsiones listas')
pd.to_pickle({'FC':FC,'PX':PX},'/tmp/vxs/m26fc.pkl')
# ===== M26 =====
CAP=2.0; COST=1e-4; BAND=0.10
def simulate(w,k,start,end):
    # w decidido al cierre t, rebalanceo semanal (viernes) con banda; ejecutado al cierre siguiente (aprox.)
    ret=PX[k].ac.pct_change(); fri=(pd.Series(I.dayofweek,index=I)==4)
    cur=1.0; out=[]
    for t_,x,f in zip(I,w.values,fri.values):
        if f and not np.isnan(x) and abs(min(x,CAP)-cur)>=BAND: cur=min(x,CAP)
        out.append(cur)
    W=pd.Series(out,index=I).shift(1).fillna(1.0)
    carry=np.where(W<=1,(1-W)*cashI,-(W-1)*fin)
    sr=W*ret+carry-W.diff().abs().fillna(0)*COST
    return pd.Series(sr,index=I).loc[start:end].fillna(0),W.loc[start:end]
def st(sr,c):
    eq=(1+sr).cumprod(); y=len(sr)/252; ex=sr-c
    return {'CAGR %':(eq.iloc[-1]**(1/y)-1)*100,'Vol %':sr.std()*np.sqrt(252)*100,'Sharpe':ex.mean()/ex.std()*np.sqrt(252),'MaxDD %':(eq/eq.cummax()-1).min()*100}
def nwalpha(sr,b,c,L=10):
    y=(sr-c).values; x=(b-c).values; X=np.c_[np.ones_like(x),x]; bb=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@bb
    XtXi=np.linalg.inv(X.T@X); S=(X*e[:,None]).T@(X*e[:,None])
    for l in range(1,L+1):
        g=(X[l:]*e[l:,None]).T@(X[:-l]*e[:-l,None]); S+=(1-l/(L+1))*(g+g.T)
    V=XtXi@S@XtXi; t=bb[0]/np.sqrt(V[0,0]); return bb[0]*252*100,t
rows=[]; RETS={}
for k in A:
    start='2008-01-01' if k!='BTC' else '2016-01-01'; end='2026-12-30'
    f=FC[k]; lr=f['lr']
    models={'A Buy & Hold':pd.Series(1.0,index=I),'B 1/RV20':lr/f['RV20'],'C 1/HAR':lr/f['HAR']}
    if 'HAR+IV' in f: models['D 1/(HAR+IV)']=lr/f['HAR+IV']; models['E 1/(HAR+IV)²']=(lr/f['HAR+IV'])**2
    else: models['E 1/HAR²']=(lr/f['HAR'])**2
    c=cashI.loc[start:end]; b,_=simulate(models['A Buy & Hold'],k,start,end)
    for nm,w in models.items():
        sr,W=simulate(w,k,start,end); RETS[(k,nm)]=sr; s=st(sr,c)
        L=sr.std()/b.std(); lv=L*b+(1-L)*np.where(L<=1,c,fin.loc[start:end]); s_iv=st(pd.Series(lv,index=b.index),c)
        a,t=nwalpha(sr,b,c)
        h1=sr.loc[:'2016'];h2=sr.loc['2017':]
        rows.append({'Activo':k,'Modelo':nm,**s,'Expo media':W.mean(),'Activo a igual vol: CAGR %':s_iv['CAGR %'],'DD igual vol %':s_iv['MaxDD %'],'Alfa %':a,'t alfa':t,'Sharpe 1ª/2ª mitad':f"{(h1-c.loc[:'2016']).mean()/h1.std()*np.sqrt(252):.2f} / {(h2-c.loc['2017':]).mean()/h2.std()*np.sqrt(252):.2f}"})
M=pd.DataFrame(rows); pd.set_option('display.width',280); P('\n== M26 =='); P(M.round(2).to_string(index=False)); M.round(4).to_csv(OUT+'m26_vol_managed.csv',index=False)
# cartera igual riesgo de los 5 ETF (2008+)
P('\nCartera de los 5 ETF (pesos iguales de cada versión):')
for nm in ['A Buy & Hold','B 1/RV20','C 1/HAR','D 1/(HAR+IV)','E 1/(HAR+IV)²']:
    s=sum(RETS[(k,nm)] for k in ['SPY','QQQ','IWM','GLD','TLT'])/5; P(f'  {nm:16s}',{k:round(v,2) for k,v in st(s,cashI.loc['2008':'2026-12-30']).items()})
pd.to_pickle(RETS,'/tmp/vxs/m26rets.pkl')
