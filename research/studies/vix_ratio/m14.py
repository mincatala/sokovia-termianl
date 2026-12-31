import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from math import erf,sqrt
D='/tmp/vx/'; OUT='/mnt/project-files/vix-ratio/'
def P(*a): print(*a,flush=True)
def fred(s):
    x=pd.read_csv(D+s+'.csv',index_col=0,parse_dates=True).iloc[:,0]; return pd.to_numeric(x,errors='coerce')
def yh(t):
    r=json.load(open(D+t+'.json'))['chart']['result'][0]; q=r['indicators']['quote'][0]
    i=pd.to_datetime(r['timestamp'],unit='s').normalize()
    d=pd.DataFrame({'o':q['open'],'c':q['close'],'v':q['volume'],'ac':r['indicators']['adjclose'][0]['adjclose']},index=i)
    d=d[~d.index.duplicated()]; d['ao']=d.o*d.ac/d.c; return d
def cboe(c,col):
    x=pd.read_csv(D+c+'.csv'); x.index=pd.to_datetime(x.DATE,format='%m/%d/%Y'); return pd.to_numeric(x[col],errors='coerce')
spy=yh('spy'); idx=spy.index
def al(s): return s.reindex(s.index.union(idx)).ffill().reindex(idx)
vix,vx3,baa,tb=al(fred('VIXCLS')),al(fred('VXVCLS')),al(fred('BAA10Y')),al(fred('DTB3'))
cash=tb/100/252
c5=(baa-baa.shift(5))<=0
def dedup(ids,gap=10):
    out=[];last=-10**9
    for i in ids:
        if i-last>=gap: out.append(i); last=i
    return out
def signal(px,iv,ratio,hi_th,lo_th):
    ema5=px.ewm(span=5,adjust=False).mean()
    return (ratio.rolling(5).max()>hi_th)&(iv<=0.85*iv.rolling(10).max())&(ratio<lo_th)&(px>ema5)&c5
def fwd(asset,ids,hs=(5,10,20,40)):
    O,C=asset.ao.values,asset.ac.values; cv=cash.reindex(asset.index).fillna(0).values; n=len(C); out={}
    for h in hs: out[h]=np.array([C[i+h]/O[i+1]-1-cv[i+1:i+h+1].sum() for i in ids if i+h<n])
    return out
# --- proxy normalizado: IV / media 63 sesiones; umbrales por cuantiles equivalentes en SPY ---
prox_spy=vix/vix.rolling(63).mean(); vr=vix/vx3
both=pd.DataFrame({'vr':vr,'px':prox_spy}).loc['2008':'2026'].dropna()
q105=(both.vr<=1.05).mean(); q100=(both.vr<=1.0).mean()
H=both.px.quantile(q105); Lo=both.px.quantile(q100)
P('Proxy IV/media63: umbrales equivalentes a 1,05 y 1,00 → %.3f y %.3f (cuantiles %.3f, %.3f)'%(H,Lo,q105,q100))
assets={'SPY':('spy','VIXCLS'),'QQQ':('QQQ','VXNCLS'),'IWM':('IWM','RVXCLS'),'DIA':('DIA','VXDCLS'),'GLD':('GLD','GVZCLS'),'USO':('USO','OVXCLS'),'EEM':('EEM','VXEEMCLS')}
rows=[];allev=[]
base_rows=[]
for name,(tk,ivs) in assets.items():
    a=yh(tk); a=a.loc['2008-01-01':'2026-12-30']; iv=al(fred(ivs)).reindex(a.index)
    px=a.ac; prox=iv/iv.rolling(63).mean()
    m=signal(px,iv,prox,H,Lo).reindex(a.index).fillna(False)
    ids=dedup(list(np.flatnonzero(m.values))); ids=[i for i in ids if a.index[i]>=pd.Timestamp('2008-04-01')]
    f=fwd(a,ids); b=fwd(a,list(range(63,len(a)-41)))
    row={'Activo':name,'N':len(ids)}
    for h in (5,10,20,40):
        row[f'{h}d exc']=f[h].mean()*100; row[f'{h}d base']=b[h].mean()*100
    row['20d P']=(f[20]>0).mean()*100; row['20d P base']=(b[20]>0).mean()*100
    v=f[10]; bb=b[10]; t=(v.mean()-bb.mean())/(v.std(ddof=1)/np.sqrt(len(v))); row['t 10d']=t
    rows.append(row)
    for i,x in zip(ids,f[10]): allev.append((a.index[i],name,x-bb.mean()))
# SPY con el ratio real (M12 original) como referencia
a=spy.loc['2008-01-01':'2026-12-30']; m=signal(a.ac,vix.reindex(a.index),vr.reindex(a.index),1.05,1.0).reindex(a.index).fillna(False)
ids=dedup(list(np.flatnonzero(m.values))); f=fwd(a,ids); b=fwd(a,list(range(63,len(a)-41)))
r0={'Activo':'SPY (ratio real, M12)','N':len(ids)}
for h in (5,10,20,40): r0[f'{h}d exc']=f[h].mean()*100; r0[f'{h}d base']=b[h].mean()*100
r0['20d P']=(f[20]>0).mean()*100; r0['20d P base']=(b[20]>0).mean()*100; r0['t 10d']=(f[10].mean()-b[10].mean())/(f[10].std(ddof=1)/np.sqrt(len(f[10])))
rows.insert(0,r0)
T=pd.DataFrame(rows).set_index('Activo'); pd.set_option('display.width',250)
P(T.round(2).to_string()); T.round(2).to_csv(OUT+'m14_activos.csv')
# --- episodios: eventos de cualquier activo a ≤10 sesiones = un episodio ---
E=pd.DataFrame(allev,columns=['fecha','activo','exc10']).sort_values('fecha')
ep=[];cur=None
for _,r in E.iterrows():
    if cur is None or (r.fecha-cur['fin']).days>14: cur={'ini':r.fecha,'fin':r.fecha,'act':[r.activo],'x':[r.exc10]}; ep.append(cur)
    else: cur['fin']=r.fecha; cur['act'].append(r.activo); cur['x'].append(r.exc10)
EP=pd.DataFrame([{'inicio':e['ini'].date(),'activos':','.join(e['act']),'n':len(e['act']),'exceso10_vs_base':np.mean(e['x'])*100} for e in ep])
x=EP.exceso10_vs_base.values; t=x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))
P('\nEpisodios independientes (todos los activos): %d · exceso 10 d vs base %.2f %% · positivos %.0f %% · t %.2f · p %.3f'%(len(x),x.mean(),(x>0).mean()*100,t,2*(1-0.5*(1+erf(abs(t)/sqrt(2))))))
ns=EP[~EP.activos.str.contains('SPY')]; xs=ns.exceso10_vs_base.values; ts=xs.mean()/(xs.std(ddof=1)/np.sqrt(len(xs)))
P('Episodios SIN el SPY (fuera de la muestra original): %d · exceso %.2f %% · positivos %.0f %% · t %.2f'%(len(xs),xs.mean(),(xs>0).mean()*100,ts))
ne=EP[~EP.activos.str.contains('SPY|QQQ|IWM|DIA')]; xe=ne.exceso10_vs_base.values
if len(xe)>2: P('Solo GLD/USO/EEM sin bolsa EE.UU. a la vez: %d · exceso %.2f %% · positivos %.0f %% · t %.2f'%(len(xe),xe.mean(),(xe>0).mean()*100,xe.mean()/(xe.std(ddof=1)/np.sqrt(len(xe)))))
EP.round(2).to_csv(OUT+'m14_episodios.csv',index=False)
# ================= M15: qué acompaña a los 16 eventos =================
P('\n== M15 ==')
vvix=al(cboe('VVIX','VVIX')); skew=al(cboe('SKEW','SKEW')); v9=al(cboe('VIX9D','CLOSE'))
rsp=yh('RSP').ac.reindex(idx); iwm=yh('IWM').ac.reindex(idx); r=spy.ac.pct_change()
V=pd.DataFrame({
 'VVIX':vvix,'VVIX Δ5d %':(vvix/vvix.shift(5)-1)*100,
 'SKEW':skew,'SKEW Δ5d':skew-skew.shift(5),
 'VIX9D/VIX':v9/vix,'VIX9D/VIX Δ5d':v9/vix-(v9/vix).shift(5),
 'BAA10Y Δ20d':baa-baa.shift(20),'BAA10Y Δ5d':baa-baa.shift(5),
 'RSP/SPY Δ10d %':((rsp/spy.ac)/(rsp/spy.ac).shift(10)-1)*100,'IWM/SPY Δ10d %':((iwm/spy.ac)/(iwm/spy.ac).shift(10)-1)*100,
 'Volumen rel. (5d/50d)':spy.v.rolling(5).mean()/spy.v.rolling(50).mean(),'Volumen máx 10d / 50d':spy.v.rolling(10).max()/spy.v.rolling(50).mean(),
 'Vol real 5d / 20d':r.rolling(5).std()/r.rolling(20).std(),'Vol real 20d %':r.rolling(20).std()*np.sqrt(252)*100,
 'VIX / vol real 20d':vix/(r.rolling(20).std()*np.sqrt(252)*100),'SPY caída desde máx 60d %':(spy.ac/spy.ac.rolling(60).max()-1)*100})
m=signal(spy.ac,vix,vr,1.05,1.0); ev=[i for i in dedup(list(np.flatnonzero(m.values))) if idx[i]>=pd.Timestamp('2008-01-02') and idx[i]<=pd.Timestamp('2026-12-30')]
ctl=((vr.rolling(5).max()>1.05)&(vr<1.0)); cev=[i for i in dedup(list(np.flatnonzero(ctl.values))) if idx[i]>=pd.Timestamp('2008-01-02') and i not in ev]
stress=(vr.rolling(5).max()>1.05)  # días de estrés en general
rows=[]
for c in V:
    x=V[c]; e=x.iloc[ev]; k=x.iloc[cev]; s_=x[stress&x.notna()]; a_=x.loc['2008':].dropna()
    rows.append({'Variable':c,'M12 (16) mediana':e.median(),'n M12':e.notna().sum(),'Control sin las otras 4 condiciones':k.median(),'Días de estrés':s_.median(),'Todos los días':a_.median(),'Percentil M12 en historia':(a_<e.median()).mean()*100})
M=pd.DataFrame(rows).set_index('Variable'); P(M.round(2).to_string()); M.round(3).to_csv(OUT+'m15_mecanismo.csv')
