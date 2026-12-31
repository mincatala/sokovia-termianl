import json,numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
D='/tmp/vx/'; OUT='/mnt/project-files/vix-ratio/'
def fred(s):
    x=pd.read_csv(D+s+'.csv',index_col=0,parse_dates=True).iloc[:,0]; return pd.to_numeric(x,errors='coerce')
def yh(t):
    r=json.load(open(D+t+'.json'))['chart']['result'][0]; q=r['indicators']['quote'][0]
    i=pd.to_datetime(r['timestamp'],unit='s').normalize()
    d=pd.DataFrame({'o':q['open'],'c':q['close'],'ac':r['indicators']['adjclose'][0]['adjclose']},index=i)
    d=d[~d.index.duplicated()]; d['ao']=d.o*d.ac/d.c; return d
spy,rsp,iwm=yh('spy'),yh('RSP'),yh('IWM')
df=pd.DataFrame({'C':spy.ac,'O':spy.ao,'rsp':rsp.ac,'iwm':iwm.ac})
for k,s in {'vix':'VIXCLS','vx3':'VXVCLS','tb':'DTB3','baa':'BAA10Y'}.items():
    df[k]=fred(s).reindex(df.index.union(fred(s).index)).ffill().reindex(df.index)
df=df.dropna(subset=['C'])
df['vr']=df.vix/df.vx3
df['cash']=df.tb/100/252; df['fin']=(df.tb/100+0.005)/252
df['ret']=df.C.pct_change()
s50,s200=df.C.rolling(50).mean(),df.C.rolling(200).mean()
COST=0.0003
START,END='2009-01-02','2026-12-30'

# ---------- engines (1 = risk on) ----------
vr=df.vr
A=pd.Series(np.select([vr<0.95,vr<1.0,vr<1.10],[1,0.66,0.33],0),index=df.index)
B=((df.C>s200).astype(float)+(s50>s200).astype(float)+(s200>s200.shift(20)).astype(float))/3
dC=df.baa-df.baa.shift(20)
Cc=pd.Series(np.select([dC>0.15,dC>0.05],[0,0.5],1),index=df.index).where(dC.notna(),1)
br1=df.rsp/df.C; br2=df.iwm/df.C
Dd=((br1>br1.rolling(100).mean()).astype(float)+(br2>br2.rolling(100).mean()).astype(float))/2

def pctrank(s,w): return s.rolling(w).apply(lambda a:(a[:-1]<a[-1]).mean()*100,raw=True)
pr=pctrank(vr,252)

def latch(enter_out,enter_in,init=1.0,out_val=0.0):
    out=[];cur=init
    for a,b in zip(enter_out.values,enter_in.values):
        if cur==1.0 and a: cur=out_val
        elif cur!=1.0 and b: cur=1.0
        out.append(cur)
    return pd.Series(out,index=enter_out.index)

def hysteresis():
    # >1.02 -> 50%, >1.15 -> 0 (emergencia), vuelta a 100% tras 2 cierres <0.95; zona intermedia mantiene
    w=[];cur=1.0;below=0
    for v in vr.values:
        below=below+1 if v<0.95 else 0
        if v>1.15: cur=0.0
        elif v>1.02 and cur==1.0: cur=0.5
        elif cur<1.0 and below>=2: cur=1.0
        w.append(cur)
    return pd.Series(w,index=df.index)

def weekly(target,emergency):
    # rebalanceo con la señal del último cierre de la semana; emergencia diaria
    wk=df.index.to_series().dt.isocalendar().week.values
    last=np.r_[wk[1:]!=wk[:-1],True]
    w=[];cur=1.0
    for t,e,l in zip(target.values,emergency.values,last):
        if e: cur=min(cur,0.0)
        elif l: cur=t
        w.append(cur)
    return pd.Series(w,index=df.index)

emerg=vr>1.15
M4=hysteresis()
M5_t=(0.5*M4+0.5*B)
M5=weekly(M5_t,emerg)
M6_t=0.25*(A+B+Cc+Dd)
M6=weekly(M6_t,emerg)

def recovery(base):
    # tras estrés extremo (>1.10), cuando el ratio vuelve bajo 1: si crédito y amplitud mejoran -> 125 % 20 sesiones, si no 50 % 20 sesiones
    w=base.to_numpy(copy=True); armed=False; hold=0; lvl=None
    cimp=(df.baa-df.baa.shift(10)<0).values; bimp=((br1/br1.shift(10)>1)|(br2/br2.shift(10)>1)).values
    v=vr.values
    for i in range(len(w)):
        if v[i]>1.10: armed=True
        if armed and v[i]<1.0:
            lvl=1.25 if (cimp[i] and bimp[i]) else 0.5; hold=20; armed=False
        if hold>0:
            w[i]=lvl; hold-=1
    return pd.Series(w,index=base.index)
M7=recovery(M6)
rv20=df.ret.rolling(20).std()*np.sqrt(252)
M8=(M7*(0.16/rv20).clip(0,1.5)).clip(0,1.5)
M8=weekly(M8,emerg) # mismo calendario

def run(w,a=START,b=END):
    w=w.reindex(df.index).fillna(1.0)
    wp=w.shift(1)            # decidido al cierre t-1, ejecutado en la apertura t
    wpp=w.shift(2)           # peso que se arrastra la noche de t-1 a t
    on=df.O/df.C.shift(1)-1; intra=df.C/df.O-1
    x=pd.DataFrame({'on':on,'ii':intra,'wp':wp,'wpp':wpp,'cash':df.cash,'fin':df.fin}).loc[a:b].fillna({'wp':1,'wpp':1})
    carry=np.where(x.wp<=1,(1-x.wp)*x.cash,-(x.wp-1)*x.fin)
    sr=x.wpp*x.on+x.wp*x.ii+carry-(x.wp-x.wpp).abs()*COST
    sr=pd.Series(sr,index=x.index).fillna(0)
    return sr,x.wp
def stats(sr,wp,cash):
    eq=(1+sr).cumprod(); y=len(sr)/252
    cagr=eq.iloc[-1]**(1/y)-1; ex=sr-cash
    vol=sr.std()*np.sqrt(252); sh=ex.mean()/ex.std()*np.sqrt(252)
    dn=ex[ex<0].std()*np.sqrt(252); so=ex.mean()*252/dn
    dd=(eq/eq.cummax()-1).min(); cal=cagr/abs(dd)
    ch=((wp.diff().abs()>1e-9).sum())/y
    return dict(CAGR=cagr*100,Vol=vol*100,Sharpe=sh,Sortino=so,MaxDD=dd*100,Calmar=cal,Expo=wp.mean()*100,Cambios_año=ch)
def nw_alpha(sr,bench,cash,L=10):
    y=(sr-cash).values; x=(bench-cash).values; X=np.c_[np.ones_like(x),x]
    b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; n=len(y)
    XtXi=np.linalg.inv(X.T@X); S=(X*e[:,None]).T@(X*e[:,None])
    for l in range(1,L+1):
        g=(X[l:]*e[l:,None]).T@(X[:-l]*e[:-l,None]); S+=(1-l/(L+1))*(g+g.T)
    V=XtXi@S@XtXi; t=b[0]/np.sqrt(V[0,0])
    from math import erf,sqrt
    p=2*(1-0.5*(1+erf(abs(t)/sqrt(2))))
    return b[0]*252*100,b[1],t,p

models={'M0 Buy & Hold':pd.Series(1.0,index=df.index),'M1 SMA200':(df.C>s200).astype(float),
 'M2 VIX/VIX3M p70':latch(pr>70,pr<=70),'M3 p70 al 50 %':latch(pr>70,pr<=70,out_val=0.5),
 'M4 Histéresis':M4,'M5 Vol + tendencia':M5,'M6 Cuatro motores':M6,'M7 M6 + recuperación':M7,'M8 M7 + hasta 150 %':M8}
res={};rets={}
cash=df.cash.loc[START:END]
bench,_=run(models['M0 Buy & Hold'])
for k,w in models.items():
    sr,wp=run(w); rets[k]=sr
    st=stats(sr,wp,cash)
    a,beta,t,p=nw_alpha(sr,bench,cash); st.update(Alfa=a,Beta=beta,p_alfa=p)
    for lab,(aa,bb) in {'S1':('2009','2017'),'S2':('2018','2026')}.items():
        s2,w2=run(w,aa,bb); st['Sharpe_'+lab]=stats(s2,w2,df.cash.loc[aa:bb])['Sharpe']
    res[k]=st
R=pd.DataFrame(res).T
pd.set_option('display.width',250); pd.set_option('display.max_columns',30)
print(R.round(2).to_string())
R.round(3).to_csv(OUT+'modelos.csv')

# M8 vs SPY apalancado a igual vol
v8=rets['M8 M7 + hasta 150 %'].std(); L=v8/bench.std()
lev=L*bench+(1-L)*np.where(L<=1,cash,df.fin.loc[START:END])
print('\nSPY a igual vol que M8 (L=%.2f):'%L, {k:round(v,2) for k,v in stats(pd.Series(lev,index=bench.index),pd.Series(L,index=bench.index),cash).items()})
for k in ['M6 Cuatro motores','M7 M6 + recuperación']:
    vk=rets[k].std(); Lk=vk/bench.std(); lv=Lk*bench+(1-Lk)*cash
    print('SPY a igual vol que',k,'L=%.2f'%Lk,{kk:round(v,2) for kk,v in stats(pd.Series(lv,index=bench.index),pd.Series(Lk,index=bench.index),cash).items()})

# bootstrap por bloques: diferencia de Sharpe vs M0
rng=np.random.default_rng(7); n=len(bench); blk=20; nb=n//blk+1
ex0=(bench-cash).values
print('\nBootstrap por bloques (20 d, 2000): P(Sharpe modelo <= Sharpe M0)')
for k in list(models)[1:]:
    exk=(rets[k]-cash).values; c=0
    for _ in range(2000):
        st_=rng.integers(0,n-blk,nb); idx=(st_[:,None]+np.arange(blk)).ravel()[:n]
        a=exk[idx];b=ex0[idx]
        c+=(a.mean()/a.std()-b.mean()/b.std())<=0
    print(f'  {k:24s} {c/2000:.3f}')
pd.to_pickle({'rets':rets,'models':models,'df':df},'/tmp/vxs/state.pkl')
