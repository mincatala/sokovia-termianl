import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from math import erf,sqrt
S=pd.read_pickle('/tmp/vxs/m25fc.pkl'); FC,PX=S['FC'],S['PX']; OUT='/mnt/project-files/vix-ratio/'
def pv(t): return 2*(1-0.5*(1+erf(abs(t)/sqrt(2))))
H=10; START='2011-01-01'; END='2026-12-30'
feat={}
for a,p in PX.items():
    r=np.log(p.C).diff(); rv20=(r**2).rolling(20).mean()*252; rv5=(r**2).rolling(5).mean()*252
    tr=pd.concat([p.H-p.L,(p.H-p.C.shift()).abs(),(p.L-p.C.shift()).abs()],axis=1).max(axis=1); atr=tr.rolling(14).mean()
    exp_C=np.log(FC[a]['HAR']/rv20); exp_D=np.log(FC[a]['HAR + IV']/rv20)
    pct=lambda s: s.expanding(500).rank(pct=True)
    feat[a]=pd.DataFrame({'atr':atr,'B':rv5/rv20,'C':pct(exp_C),'D':pct(exp_D),'hi':p.H.rolling(10).max(),'lo':p.L.rolling(10).min()})
# ===== FASE 2: trayectorias =====
rows=[]
for a,p in PX.items():
    f=feat[a]; C,Hh,L=p.C.values,p.H.values,p.L.values; atr=f.atr.values; n=len(p)
    rec=[]
    for i in range(len(p)):
        if p.index[i]<pd.Timestamp(START) or i+H>=n or np.isnan(f.D.iloc[i]): continue
        c0=C[i]; seg=slice(i+1,i+H+1); A_=atr[i]
        path=C[seg]; mx,mn=Hh[seg].max(),L[seg].min()
        er=abs(path[-1]-c0)/np.abs(np.diff(np.r_[c0,path])).sum()
        cross=np.sum(np.diff(np.sign(path-c0))!=0)
        # ruptura del canal de 10 días vigente en t y si es falsa (vuelve dentro en ≤3 sesiones)
        hi,lo=f.hi.iloc[i],f.lo.iloc[i]; brk=None;false=np.nan
        for k in range(i+1,i+H+1):
            if Hh[k]>=hi: brk=('up',k);break
            if L[k]<=lo: brk=('dn',k);break
        if brk:
            k=brk[1]; nxt=C[k:min(k+3,n)]
            false=float(np.any(nxt<hi) if brk[0]=='up' else np.any(nxt>lo))
        rec.append({'D':f.D.iloc[i],'C':f.C.iloc[i],'rango/ATR':(mx-mn)/A_,'|ret|/ATR':abs(path[-1]-c0)/A_,'ER10':er,'Máx subida/ATR':(mx-c0)/A_,'Máx bajada/ATR':(c0-mn)/A_,'Cruces':cross,'Ruptura %':100.0*(brk is not None),'Falsa ruptura %':100*false if brk else np.nan})
    R=pd.DataFrame(rec); R['Quintil D']=pd.cut(R.D,[0,.2,.4,.6,.8,1.0001],labels=['Q1','Q2','Q3','Q4','Q5'])
    g=R.groupby('Quintil D')[['rango/ATR','|ret|/ATR','ER10','Máx subida/ATR','Máx bajada/ATR','Cruces','Ruptura %','Falsa ruptura %']].mean(); g.insert(0,'Activo',a); g.insert(1,'N',R.groupby('Quintil D').size()); rows.append(g.reset_index())
T2=pd.concat(rows); pd.set_option('display.width',250); print('== FASE 2: 10 sesiones siguientes por quintil de expansión prevista (HAR+IV / RV20, percentil expansivo) =='); print(T2.round(2).to_string(index=False)); T2.round(3).to_csv(OUT+'m25_trayectorias.csv',index=False)
# ===== FASE 3-5: Donchian 10 =====
RISK=0.0025
def run(a,filt,cost_bp=1.0,start=START,end=END):
    p=PX[a].loc[:end]; f=feat[a].loc[:end]; O,Hh,L,C=p.O.values,p.H.values,p.L.values,p.C.values; idx=p.index; n=len(p)
    pnl=np.zeros(n); trades=[]; i=0; amb=0
    s0=idx.searchsorted(pd.Timestamp(start))
    i=max(s0,30)
    while i<n:
        j=i-1; hi,lo,A_=f.hi.iloc[j],f.lo.iloc[j],f.atr.iloc[j]
        ok=True
        if filt=='B': ok=f.B.iloc[j]>1
        elif filt in('C','D'): ok=f[filt].iloc[j]>0.5
        if np.isnan(hi) or np.isnan(A_) or not ok: i+=1; continue
        up,dn=Hh[i]>=hi,L[i]<=lo
        if up and dn: amb+=1; i+=1; continue
        if not(up or dn): i+=1; continue
        side=1 if up else -1; e=max(O[i],hi) if up else min(O[i],lo)
        stop=e-side*1.5*A_; q=RISK/(1.5*A_); cost=cost_bp*1e-4*e*q
        ext=e; k=i; exitp=None
        # día de entrada: conservador, si el rango toca el stop se asume stop
        if (side==1 and L[i]<=stop) or (side==-1 and Hh[i]>=stop): exitp=stop
        else:
            pnl[i]+=side*q*(C[i]-e); ext=Hh[i] if side==1 else L[i]; last=C[i]
            for k in range(i+1,min(i+H,n)):
                stop=max(stop,ext-2*A_) if side==1 else min(stop,ext+2*A_)
                if (side==1 and O[k]<=stop) or (side==-1 and O[k]>=stop): exitp=O[k]
                elif (side==1 and L[k]<=stop) or (side==-1 and Hh[k]>=stop): exitp=stop
                if exitp is not None: pnl[k]+=side*q*(exitp-last); break
                pnl[k]+=side*q*(C[k]-last); last=C[k]; ext=max(ext,Hh[k]) if side==1 else min(ext,L[k])
            if exitp is None: exitp=last
        if exitp is not None and k==i and ((side==1 and L[i]<=stop) or (side==-1 and Hh[i]>=stop)) and pnl[i]==0: pnl[i]+=side*q*(exitp-e)
        pnl[k]-=2*cost
        Rm=(side*(exitp-e))/(1.5*A_)-2*cost/RISK
        trades.append({'fecha':idx[i],'activo':a,'lado':side,'R':Rm,'dias':k-i+1}); i=k+1
    return pd.Series(pnl,index=idx).loc[start:end],pd.DataFrame(trades),amb
def metrics(r,tr):
    y=len(r)/252; eq=1+r.cumsum(); dd=(eq/eq.cummax()-1).min(); ann=r.mean()*252
    sh=r.mean()/r.std()*np.sqrt(252) if r.std()>0 else np.nan; so=r.mean()*252/(r[r<0].std()*np.sqrt(252))
    g=tr.R[tr.R>0].sum(); l=-tr.R[tr.R<0].sum()
    return {'Ret. anual %':ann*100,'Sharpe':sh,'Sortino':so,'Calmar':ann/abs(dd) if dd<0 else np.nan,'MaxDD %':dd*100,'ES95 diario %':r[r<=r.quantile(0.05)].mean()*100,'Operaciones/año':len(tr)/y,'Expectativa R':tr.R.mean(),'Profit factor':g/l if l>0 else np.nan,'% ganadoras':(tr.R>0).mean()*100}
print('\n== FASE 3: Donchian 10 · cartera ES+NQ+RTY · 0,25 % de riesgo por operación · 1 pb por lado · 2011-2026 ==')
res={};port={};TR={}
for flt,lab in [('A','A Sin filtro'),('B','B RV5/RV20 > 1'),('C','C HAR: expansión > mediana'),('D','D HAR+IV: expansión > mediana')]:
    rs=[];ts=[];am=0
    for a in PX: r,t,amb=run(a,flt); rs.append(r); ts.append(t); am+=amb
    r=sum(rs); t=pd.concat(ts); port[lab]=r; TR[lab]=t
    m=metrics(r,t); m['Ambiguas saltadas']=am; res[lab]=m
M=pd.DataFrame(res).T; print(M.round(3).to_string()); M.round(4).to_csv(OUT+'m25_estrategias.csv')
# contraste principal D vs C
rng=np.random.default_rng(25)
def boot_sh(a,b,nrep=2000):
    x,y=a.values,b.values; n=len(x); blk=20; nb=n//blk+1; c=0
    for _ in range(nrep):
        ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; c+=(x[ix].mean()/x[ix].std()-y[ix].mean()/y[ix].std())<=0
    return c/nrep
def tdiff(a,b):
    t=(a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b)); return t
tests=[]
for x,y in [('D HAR+IV: expansión > mediana','C HAR: expansión > mediana'),('D HAR+IV: expansión > mediana','A Sin filtro'),('C HAR: expansión > mediana','A Sin filtro'),('B RV5/RV20 > 1','A Sin filtro')]:
    t=tdiff(TR[x].R,TR[y].R); tests.append({'Contraste':f'{x[:1]} vs {y[:1]}','Principal':x[0]=='D' and y[0]=='C','ΔExpectativa R':TR[x].R.mean()-TR[y].R.mean(),'t Welch':t,'p':pv(t),'P(Sharpe x ≤ y) bootstrap':boot_sh(port[x],port[y])})
TT=pd.DataFrame(tests); p_=TT.p.values; o=np.argsort(p_); m=len(p_); holm=np.empty(m); acc=0
for k,i in enumerate(o): acc=max(acc,min(1,(m-k)*p_[i])); holm[i]=acc
TT['p Holm']=holm; print('\n'); print(TT.round(3).to_string(index=False)); TT.round(4).to_csv(OUT+'m25_contrastes.csv',index=False)
# emparejado: dentro de las rupturas sin filtro, comparar las que D aprueba y C no, y viceversa
tA=TR['A Sin filtro'].copy()
for flt in 'CD':
    tA[flt]=[feat[r_.activo][flt].shift(1).get(r_.fecha,np.nan)>0.5 for r_ in tA.itertuples()]
g=tA.groupby(['C','D']).R.agg(['size','mean']); print('\nRupturas sin filtro por aprobación de C y D (R medio):'); print(g.round(3).to_string())
# subperiodos, crisis, costes
print('\n== FASE 5 ==')
for lab in ['A Sin filtro','C HAR: expansión > mediana','D HAR+IV: expansión > mediana']:
    r=port[lab]; t=TR[lab]
    s1=r.loc['2011':'2018']; s2=r.loc['2019':'2026']
    out=[f'Sharpe 11-18 {s1.mean()/s1.std()*np.sqrt(252):.2f}',f'19-26 {s2.mean()/s2.std()*np.sqrt(252):.2f}']
    for c in (3,5):
        rs=[];ts=[]
        for a in PX: rr,tt,_=run(a,lab[0],cost_bp=c); rs.append(rr); ts.append(tt)
        rr=sum(rs); out.append(f'{c} pb: Sharpe {rr.mean()/rr.std()*np.sqrt(252):.2f}, R {pd.concat(ts).R.mean():.3f}')
    ex=[]
    for k,(x0,x1) in {'2011':('2011-07-15','2011-12-31'),'2015-16':('2015-08-01','2016-03-31'),'2018':('2018-01-25','2018-12-31'),'2020':('2020-02-15','2020-07-31'),'2022':('2022-01-01','2022-12-31'),'2025':('2025-03-01','2025-06-30')}.items():
        rr=r[~((r.index>=x0)&(r.index<=x1))]; ex.append(f'{k} {rr.mean()/rr.std()*np.sqrt(252):.2f}')
    print(lab,'|',' · '.join(out),'| sin crisis:',' '.join(ex))
pd.to_pickle({'port':port,'TR':TR},'/tmp/vxs/m25.pkl')
