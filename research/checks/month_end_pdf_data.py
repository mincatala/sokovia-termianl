import json,numpy as np,pandas as pd,warnings,pickle;warnings.filterwarnings('ignore')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#999','xtick.color':'#555','ytick.color':'#555'})
B,O,G,Y_='#257de0','#f47230','#00b894','#f2a600'
def load(s):
    d=json.load(open(f'/tmp/opt/yh/{s}.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
    f=pd.DataFrame({'o':q['open'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
    f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; return f[~f.index.duplicated(keep='last')]
fd=pd.read_parquet('/mnt/project-files/research-hist/fred_daily.parquet'); eu=fd[fd.sid=='DEXUSEU'].assign(d=lambda x:pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()
tb=fd[fd.sid=='DTB3'].assign(d=lambda x:pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()/100
END='2025-12-23'; CAP=50000.0
TICK=7.8125; HALF=TICK/2; COMM=0.85; CBOT=0.80; NFA=0.02
SIDE=COMM+CBOT+NFA+HALF
f=load('ZF=F')[:END]; idx=f.index; k=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
def trades(n=2,days=3,ncon=None):
    rows=[]
    for i in np.where(fe==days+1)[0]:
        j=i+days
        if j>=len(f) or fe[j]!=1: continue
        nc=n if ncon is None else int(ncon.asof(idx[i]))
        if nc<=0: continue
        p0,p1=f.c.iloc[i],f.c.iloc[j]; g=(p1-p0)*1000*nc; c=2*SIDE*nc; fx=eu.asof(idx[i])
        rows.append(dict(entrada=idx[i],salida=idx[j],p_in=p0,p_out=p1,contratos=nc,ticks=(p1-p0)*1000/TICK*1,bruto_usd=g,coste_usd=c,neto_usd=g-c,fx=fx,neto_eur=(g-c)/fx,nominal=p0*1000*nc))
    t=pd.DataFrame(rows).set_index('salida'); return t[t.index<'2025-12-01']
T=trades(2)
eq=CAP+T.neto_eur.cumsum(); dd=eq-eq.cummax()
yrs=(T.index[-1]-T.index[0]).days/365.25
S=dict(n=len(T),total=T.neto_eur.sum(),per_year=T.neto_eur.sum()/yrs,hit=(T.neto_eur>0).mean(),avg_win=T.neto_eur[T.neto_eur>0].mean(),avg_loss=T.neto_eur[T.neto_eur<0].mean(),
       sharpe=T.neto_eur.mean()/T.neto_eur.std()*np.sqrt(12),maxdd=dd.min(),worst=T.neto_eur.min(),best=T.neto_eur.max(),
       pf=T.neto_eur[T.neto_eur>0].sum()/-T.neto_eur[T.neto_eur<0].sum(),cost_total=(T.coste_usd/T.fx).sum(),gross_total=(T.bruto_usd/T.fx).sum(),
       start=T.index[0],end=T.index[-1],nominal=T.nominal.mean())
# loss streak
s=(T.neto_eur<0).astype(int); streak=(s.groupby((s!=s.shift()).cumsum()).cumsum()*s).max(); S['streak']=int(streak)
# drawdown episodes
ep=[];peak=eq.iloc[0];pk_d=eq.index[0];trough=0;tr_d=None
uw=eq/eq.cummax()
cm=eq.cummax(); in_dd=False
for d,v in eq.items():
    if v>=cm[d]-1e-9:
        if in_dd: ep.append(dict(inicio=start,fondo=tr_d,recuperado=d,profundidad=trough,meses=(d-start).days/30.4)); in_dd=False
        start=d; trough=0
    else:
        in_dd=True
        if v-cm[d]<trough: trough=v-cm[d]; tr_d=d
if in_dd: ep.append(dict(inicio=start,fondo=tr_d,recuperado=None,profundidad=trough,meses=(eq.index[-1]-start).days/30.4))
E=pd.DataFrame(ep).sort_values('profundidad').head(5)
Yr=T.groupby(T.index.year).agg(ops=('neto_eur','size'),neto=('neto_eur','sum'),acierto=('neto_eur',lambda x:(x>0).mean()),peor=('neto_eur','min'))
# figures
fig,ax=plt.subplots(2,1,figsize=(7.2,4.6),dpi=150,sharex=True,gridspec_kw={'height_ratios':[3,1.2]})
ax[0].step(eq.index,eq.values,where='post',color=B,lw=1.6); ax[0].axhline(CAP,color='#bbb',lw=.7); ax[0].set_ylabel('Capital (€)'); ax[0].grid(axis='y',color='#eee')
ax[1].fill_between(dd.index,dd.values,0,step='post',color=O,alpha=.5,lw=0); ax[1].set_ylabel('Caída (€)'); ax[1].grid(axis='y',color='#eee')
plt.tight_layout(); plt.savefig('/tmp/pdf/f_equity.png'); plt.close()
fig,ax=plt.subplots(figsize=(7.2,2.6),dpi=150)
ax.bar(Yr.index,Yr.neto,color=[B if v>0 else O for v in Yr.neto],width=0.7); ax.axhline(0,color='#999',lw=.7); ax.set_ylabel('€ por año'); ax.grid(axis='y',color='#eee')
plt.tight_layout(); plt.savefig('/tmp/pdf/f_years.png'); plt.close()
fig,ax=plt.subplots(figsize=(7.2,2.6),dpi=150)
ax.hist(T.neto_eur,bins=40,color=B,alpha=.85); ax.axvline(0,color='#999',lw=.7); ax.set_xlabel('Resultado por operación (€)'); ax.set_ylabel('Operaciones')
plt.tight_layout(); plt.savefig('/tmp/pdf/f_hist.png'); plt.close()
# day profile (FRED 5y model, 1990-2025)
ns={}; exec(open('/tmp/opt/long.py').read().split("rows=[]")[0],ns); R=ns['R']
ii=R.index; kk=pd.Series(np.arange(len(ii)),index=ii); fs=pd.Series(kk.groupby(ii.to_period('M')).cumcount().values+1,index=ii)
prof={}
for j in range(8,0,-1): prof[f'-{j}']=R['DGS5'][(fe_:= (kk.groupby(ii.to_period('M')).transform('count')-kk.groupby(ii.to_period('M')).cumcount()))==j]['1990':END].mean()*1e4
for j in (1,2,3,4,5): prof[f'+{j}']=R['DGS5'][fs==j]['1990':END].mean()*1e4
fig,ax=plt.subplots(figsize=(7.2,2.6),dpi=150)
ks=list(prof); ax.bar(ks,[prof[x] for x in ks],color=[B if x in ('-3','-2','-1') else '#bbb' for x in ks]); ax.axhline(0,color='#999',lw=.7)
ax.set_ylabel('pb al día (5 años, sobre letras)'); ax.set_xlabel('Día hábil respecto a fin de mes'); ax.grid(axis='y',color='#eee')
plt.tight_layout(); plt.savefig('/tmp/pdf/f_profile.png'); plt.close()
# maximize diagnostics
MX={}
for n in (1,2,3,4):
    t=trades(n); e=CAP+t.neto_eur.cumsum()
    MX[f'{n} ZF']=dict(eur_ano=t.neto_eur.sum()/yrs,maxdd=(e-e.cummax()).min(),peor=t.neto_eur.min(),nominal_x=t.nominal.mean()/1.12/CAP)
WIN={}
for dd_ in (2,3,4,5):
    t=trades(2,dd_); WIN[f'últimos {dd_} días']=dict(eur_ano=t.neto_eur.sum()/yrs,sharpe=t.neto_eur.mean()/t.neto_eur.std()*np.sqrt(12),acierto=(t.neto_eur>0).mean())
# vol targeting: contracts = round(2 * target/realized 3m vol of ZF)
rv=f.c.pct_change().rolling(63).std()*np.sqrt(252); ncon=(2*rv.expanding(252).median()/rv).clip(1,4).round().fillna(2)
t=trades(ncon=ncon); e=CAP+t.neto_eur.cumsum()
VT=dict(eur_ano=t.neto_eur.sum()/yrs,sharpe=t.neto_eur.mean()/t.neto_eur.std()*np.sqrt(12),maxdd=(e-e.cummax()).min())
# HB13 trend filter: 2y 12m excess momentum known at prior month-end
m2=R['DGS2'].groupby(R.index.to_period('M')).sum().rolling(12).sum()
T['trend']=[m2.get(d.to_period('M')-1,np.nan) for d in T.index]
FT={'tendencia 2 años positiva':T.neto_eur[T.trend>0],'tendencia negativa':T.neto_eur[T.trend<=0]}
FT={k:dict(n=len(v),media=v.mean(),sharpe=v.mean()/v.std()*np.sqrt(12)) for k,v in FT.items()}
# cash yield on idle capital
cash=(CAP-12000)*tb[T.index[0]:END].mean()   # avg T-bill on capital outside margin+buffer
pickle.dump(dict(S=S,E=E,Yr=Yr,T=T,MX=MX,WIN=WIN,VT=VT,FT=FT,cash=cash,SIDE=SIDE,prof=prof),open('/tmp/pdf/data.pkl','wb'))
print(S); print(E); print(MX); print(WIN); print(VT); print(FT); print('cash',cash)
print(T.tail(12)[['entrada','p_in','p_out','contratos','ticks','bruto_usd','coste_usd','neto_usd','neto_eur']].round(2))
