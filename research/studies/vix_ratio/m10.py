import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
src=open('/tmp/vxs/m8.py').read()
exec(src[:src.index('models={')])
OUT='/mnt/project-files/vix-ratio/'
cash=df.cash.loc[START:END]; r=df.ret
bench,_=run(pd.Series(1.0,index=df.index))
wk=df.index.to_series().dt.isocalendar().week.values; LAST=np.r_[wk[1:]!=wk[:-1],True]
def weekly_band(target,emergency,band=0.25):
    w=[];cur=1.0
    for t,e,l in zip(target.values,emergency.values,LAST):
        if np.isnan(t): t=1.0
        if e: cur=min(cur,0.0)
        elif l and abs(t-cur)>=band-1e-9: cur=t
        w.append(cur)
    return pd.Series(w,index=df.index)
def q(x,step=0.25): return (x/step).round()*step
def full(sr,wp,name):
    st=stats(sr,wp,cash); a,b,t,p=nw_alpha(sr,bench,cash); st.update(Alfa=a,Beta=b,p_alfa=p)
    L=sr.std()/bench.std(); lv=L*bench+(1-L)*(cash if L<=1 else df.fin.loc[START:END])
    sv=stats(pd.Series(lv,index=bench.index),pd.Series(L,index=bench.index),cash)
    st.update(SPYiv_CAGR=sv['CAGR'],SPYiv_DD=sv['MaxDD'],SPYiv_Sharpe=sv['Sharpe'])
    for lab,(aa,bb) in {'S1':('2009','2017'),'S2':('2018','2026')}.items():
        s2,w2=run(W[name],aa,bb); st['Sharpe_'+lab]=stats(s2,w2,df.cash.loc[aa:bb])['Sharpe']
    return st
W={}
W['M0 Buy & Hold']=pd.Series(1.0,index=df.index); W['M7 actual']=M7
# ---------- 1. atribución M7 ----------
def attrib(name):
    sr,wp=run(W[name]); x=pd.DataFrame({'s':sr,'w':wp,'r':r.loc[START:END],'c':cash})
    y=len(x)/252; out={}
    out['Exposición media %']=x.w.mean()*100
    out['Días con <100 % %']=(x.w<1).mean()*100
    ex=x.r-x.c
    out['Coste: SPY-efectivo no capturado, pts/año']=((1-x.w)*ex).mean()*252*100
    out['  · parte estática (infraexposición × prima)']=(1-x.w.mean())*ex.mean()*252*100
    out['  · parte timing (cov(w,r), + = ayuda)']=((x.w-x.w.mean())*(ex-ex.mean())).mean()*252*100
    turn=(x.w.diff().abs().fillna(0)); out['Costes de rotación, pts/año']=(turn*COST).sum()/y*100
    up=x.r>0; out['Captura alcista %']=x.s[up].mean()/x.r[up].mean()*100; out['Captura bajista %']=x.s[~up].mean()/x.r[~up].mean()*100
    b50=x.r.nlargest(50).index; w50=x.r.nsmallest(50).index
    out['Exposición en las 50 mejores sesiones %']=x.w[b50].mean()*100; out['Exposición en las 50 peores %']=x.w[w50].mean()*100
    out['Rebote perdido en las 50 mejores, pts']=((1-x.w[b50])*x.r[b50]).sum()*100
    out['Caída evitada en las 50 peores, pts']=-((1-x.w[w50])*x.r[w50]).sum()*100
    d=x.w.diff(); C=df.C
    exits=x.index[d<=-0.25]; entries=x.index[d>=0.25]
    def fr(ix,h,back=False):
        v=[]
        for t in ix:
            i=df.index.get_loc(t)
            if back: v.append(C.iloc[i-1]/C.iloc[max(i-1-h,0)]-1)
            elif i+h<len(C): v.append(C.iloc[i+h]/C.iloc[i-1]-1)
        return np.mean(v)*100, np.mean(np.array(v)>0)*100
    out['Salidas (n)']=len(exits); m,p=fr(exits,20); out['SPY 20d tras salida, media %']=m; out['  · % salidas tras las que SPY sube']=p
    out['Reentradas (n)']=len(entries); m,p=fr(entries,20,True); out['SPY 20d antes de reentrada %']=m
    a,b,t,pv=nw_alpha(sr,bench,cash); out['Beta']=b; out['Alfa CAPM pts/año (p)']=f'{a:.2f} ({pv:.2f})'
    return out
A7=pd.Series(attrib('M7 actual')); print(A7.to_string()); A7.to_csv(OUT+'atribucion_m7.csv')
# ---------- 2. M8A-D ----------
ew=np.sqrt((r**2).ewm(alpha=0.06,adjust=False).mean()*252)   # EWMA lambda 0,94
for nm,tg,cap in [('M8A 12 %',0.12,1.5),('M8B 15 %',0.15,1.5),('M8C 18 %',0.18,1.75),('M8D 20 %',0.20,1.75)]:
    t=(M7*(tg/ew).clip(upper=cap)).clip(upper=cap)
    W[nm]=weekly_band(q(t),emerg)
# ---------- 3. M9 núcleo + táctico ----------
s=A+B+Cc+Dd
post=(vr.rolling(40).max()>1.10)&(vr<1.0)&((df.baa-df.baa.shift(10))<0)
rec=post.astype(int).rolling(20).max().fillna(0)>0
crisis=(vr>1.10)&(Cc==0)
lvl=pd.Series(np.select([s>=3.75,s>=3,s>=2,s>=1],[1.5,1.25,1.0,0.75],0.5),index=df.index)
lvl[rec]=1.5; lvl[crisis]=0.0
W['M9 Núcleo + táctico']=weekly_band(lvl,crisis)
print('\nM9 días por régimen %:',(pd.Series(np.select([crisis,rec,s>=3.75,s>=3,s>=2,s>=1],['crisis','recuperación','exp. fuerte','exp. normal','neutral','det. moderado'],'det. fuerte'),index=df.index).loc[START:END].value_counts(normalize=True)*100).round(1).to_dict())
# ---------- 4. M10 matriz 81 estados ----------
eA=pd.Series(np.select([vr<0.90,vr<=1.0],[1,0],-1),index=df.index)
eB=pd.Series(np.select([B>0.99,B>0.01],[1,0],-1),index=df.index)
eC=pd.Series(np.select([dC< -0.05,dC<=0.10],[1,0],-1),index=df.index)
eD=pd.Series(np.select([Dd>0.99,Dd>0.01],[1,0],-1),index=df.index)
st_=eA.astype(str)+'|'+eB.astype(str)+'|'+eC.astype(str)+'|'+eD.astype(str)
O,Cl=df.O,df.C
def fw(h): return Cl.shift(-h)/O.shift(-1)-1
F={h:fw(h) for h in (5,10,20,60)}
cash20=df.cash.rolling(20).sum().shift(-20)
path=pd.concat([Cl.shift(-k)/O.shift(-1)-1 for k in range(1,21)],axis=1)
mae=path.min(axis=1); vol20=r.rolling(20).std().shift(-20)*np.sqrt(252)
T=pd.DataFrame({'st':st_,'f5':F[5],'f10':F[10],'f20':F[20],'f60':F[60],'v20':vol20,'mae':mae,'ex20':F[20]-cash20}).loc[START:'2026-09-30'].dropna()
runs=(T.st!=T.st.shift()).cumsum()
def es(x): x=np.sort(x); k=max(1,int(len(x)*0.05)); return x[:k].mean()
G=T.groupby('st').agg(dias=('f20','size'),f5=('f5','mean'),f10=('f10','mean'),f20=('f20','mean'),f60=('f60','mean'),P20=('f20',lambda z:(z>0).mean()),P60=('f60',lambda z:(z>0).mean()),vol20=('v20','mean'),mae20=('mae','mean'),ES95_20=('f20',es),exceso20=('ex20','mean'))
G['episodios']=T.assign(run=runs).groupby('st').run.nunique()
for c in ['f5','f10','f20','f60','P20','P60','vol20','mae20','ES95_20','exceso20']: G[c]=G[c]*100
G=G.sort_values('exceso20',ascending=False)
print('\nEstados observados:',len(G),'de 81; con ≥60 días:',(G.dias>=60).sum())
big=G[G.dias>=60]; small=T[T.st.isin(G[G.dias<60].index)]
print(big.round(2).to_string()); print('otros (<60 días):',len(small),'días, exceso20 %.2f'%(small.ex20.mean()*100))
print('base exceso20 %.2f'%(T.ex20.mean()*100))
G.round(3).to_csv(OUT+'m10_estados.csv')
# estrategia M10 con ventana expansiva (solo observaciones cuyo horizonte ya terminó)
ex20=(F[20]-cash20); score=s.round(0)  # estado grueso de respaldo: suma de motores
w10=pd.Series(1.0,index=df.index); idx=df.index; i0=idx.get_loc(pd.Timestamp('2009-01-02'))
hist=pd.DataFrame({'st':st_,'co':score,'ex':ex20})
for i in range(i0,len(idx)):
    if not LAST[i]: continue
    past=hist.iloc[:max(i-21,0)].dropna(); past=past[past.index>=pd.Timestamp('2005-06-01')]
    if len(past)<500: continue
    cur=st_.iloc[i]; sub=past[past.st==cur]
    if len(sub)<120: sub=past[past.co==score.iloc[i]]
    if len(sub)<120: continue
    d=sub.ex.mean()-past.ex.mean(); se=sub.ex.std()/np.sqrt(len(sub)/20)  # observaciones solapadas: n efectiva /20
    t=d/se
    w10.iloc[i]=1.5 if t>2 else 1.25 if t>1 else 0.5 if t<-2 else 0.75 if t<-1 else 1.0
w10=w10.where(pd.Series(LAST,index=idx)).ffill().fillna(1.0)
W['M10 Matriz expansiva']=weekly_band(w10,emerg&False)
# ---------- tabla ----------
res={}
for k,w in W.items():
    sr,wp=run(w); res[k]=full(sr,wp,k)
R=pd.DataFrame(res).T
pd.set_option('display.width',260);pd.set_option('display.max_columns',30)
print('\n',R.round(2).to_string()); R.round(3).to_csv(OUT+'m8_m10.csv')
rng=np.random.default_rng(7); n=len(bench); blk=20; nb=n//blk+1; ex0=(bench-cash).values
print('\nBootstrap P(Sharpe<=M0):')
rets={}
for k in W:
    sr,_=run(W[k]); rets[k]=sr
    if k=='M0 Buy & Hold': continue
    exk=(sr-cash).values; c=0
    for _ in range(2000):
        ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; a=exk[ix]; b=ex0[ix]; c+=(a.mean()/a.std()-b.mean()/b.std())<=0
    print(f'  {k:22s} {c/2000:.3f}')
pd.to_pickle(rets,'/tmp/vxs/rets3.pkl')
