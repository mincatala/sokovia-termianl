CAPITAL=50000
OBJETIVO=2
COMISION_LADO=1.36
TICKS_LADO=1
import numpy as np,pandas as pd
d=pd.read_csv('NQ.csv',index_col=0,parse_dates=True)
assert d.index.is_unique and d.index.is_monotonic_increasing
c=d.X.dropna()
d['prev']=c.reindex(d.index).ffill().shift()
d['w']=(.01/c.pct_change().rolling(20).std()).clip(upper=1).reindex(d.index).ffill().shift().fillna(0)
a=d[~d.breve & (d.N>=375)].copy()
for m in range(30,390,30):
 k=str(m);cl=a['C'+k]
 scale=(cl/a.O-1).abs().dropna().rolling(14).mean().reindex(a.index).ffill().shift()
 a['U'+k]=np.maximum(a.O,a.prev)*(1+scale)
def signals(delay=False):
 log=[]
 for r in a.itertuples():
  row=r._asdict();held=False
  if r.w<=0:continue
  for m in range(30,390,30):
   k=str(m);cl=row['C'+k];vw=row['V'+k];p=row[('Q' if delay else 'P')+k]
   if np.isfinite(cl+vw+p):
    if held and cl<=vw:
     log.append((r.Index,start,m+1+int(delay),ref,entry,p,min(low,p),max(high,p),r.w));held=False
    elif not held and cl>vw and cl>row['U'+k]:
     start=m+1+int(delay);ref=cl;entry=p;low=high=p;held=True
   if held:low=min(low,row['L'+k]);high=max(high,row['H'+k])
  if held:log.append((r.Index,start,389,ref,entry,r.E,min(low,r.E),max(high,r.E),r.w))
 t=pd.DataFrame(log,columns=['date','ini','fin','ref','entrada','salida','minimo','maximo','peso'])
 assert (t.fin>t.ini).all() and (t.fin<=389).all() and not ((t.date==t.date.shift())&(t.ini<t.fin.shift())).any()
 return t
T=signals();L=signals(True)
def sim(cap=50000,lev=2,fee=1.36,ticks=1,mult=2,first='2019-05-06',last='2025-07-24',fixed=False,delay=False,save=None,margin=.15):
 y=(L if delay else T);y=y[y.date.between(first,last)]
 dates=a.loc[first:last].index
 pnl=np.zeros(len(dates));dip=pnl.copy();trades=[];eq=cap;prior=None
 cost=2*(fee+ticks*.25*mult)
 for r in y.itertuples():
  if prior!=r.date:prior=r.date;day=eq;i=dates.get_loc(r.date)
  q=min(int(eq/(margin*r.ref*mult)),1 if fixed else int(day*lev*r.peso/(mult*r.ref)))
  if q<=0:continue
  gross=q*mult*(r.salida-r.entrada);net=gross-q*cost
  worst=eq+q*(mult*(r.minimo-r.entrada)-cost)
  dip[i]=min(dip[i],worst-day)
  trades.append([r.date,r.ini,r.fin,q,r.entrada,r.salida,eq,q*mult*r.entrada/eq,gross,q*cost,net,worst,q*mult*r.entrada*margin])
  pnl[i]+=net;eq+=net
  if eq<=0:break
 tr=pd.DataFrame(trades,columns=['fecha','inicio','fin','contratos','entrada','salida','capital','exposicion','bruto','costes','neto','capital_min','margen_simulado'])
 e=pd.Series(cap+pnl.cumsum(),index=dates);prev=e.shift(fill_value=cap);ret=pnl/prev
 assert np.isclose(eq,e.iloc[-1])
 if save:tr.to_csv(save+'.csv',index=False)
 result=[len(dates),len(y),len(tr),tr.contratos.sum(),tr.exposicion.mean(),eq,100*(eq/cap-1),100*((eq/cap)**(252/len(dates))-1),ret.mean()/ret.std()*np.sqrt(252) if ret.std()>0 else np.nan,100*(e/e.cummax().clip(lower=cap)-1).min(),100*ret.min(),100*(dip/prev).min(),tr.costes.sum(),(tr.capital_min<tr.margen_simulado).sum()]
 return result,e
cols='dias señales operaciones contratos exposicion_media saldo retorno anual sharpe DD peor_dia peor_intra costes alertas'.split()
out={};curves={}
for period,first,last in [('MNQ','2019-05-06','2025-07-24'),('previo','2019-05-06','2023-12-31'),('nuevo','2024-01-01','2025-07-24')]:
 for lev in [0,1,2,3,4]:
  key='fijo' if not lev else str(lev)+'x'
  out[period,key],e=sim(lev=lev,first=first,last=last,fixed=not lev,save='trades_'+key if period=='MNQ' else None)
  if period=='MNQ':curves[key]=e
for cap in [5000,10000,25000,50000,100000]:
 out['capital',cap],_=sim(cap=cap)
for ticks in [0,1,2,4,8]:out['ticks',ticks],_=sim(ticks=ticks)
out['retraso','2min'],_=sim(delay=True)
out['NQ','500k 2x'],_=sim(cap=500000,mult=20,fee=3)
out['NQ','500k 2x 2015+'],_=sim(cap=500000,mult=20,fee=3,first='2015-01-01')
out['usuario','editable'],user=sim(CAPITAL,OBJETIVO,COMISION_LADO,TICKS_LADO,save='personalizado')
summary=pd.DataFrame(out,index=cols).T
print(summary.round(3).to_string());summary.to_csv('resultados.csv')
ec=pd.DataFrame(curves);ec.to_csv('curvas.csv')
def metrics(y):
 r=y.pct_change().dropna(); return [100*(y.iloc[-1]/y.iloc[0]-1),np.sqrt(252)*r.mean()/r.std(),100*(y/y.cummax()-1).min()]
cont=pd.DataFrame({k:metrics(pd.concat([e.loc[:'2023'].tail(1),e.loc['2024':]])) for k,e in curves.items()},index=['ret','Sharpe','dd']).T
print('Continuidad',cont);cont.to_csv('continuidad.csv')
for k,e in curves.items():
 tr=pd.read_csv('trades_'+k+'.csv',parse_dates=['fecha'])
 check=(tr.salida-tr.entrada)*tr.contratos*2-tr.contratos*3.72
 assert np.allclose(check.groupby(tr.fecha).sum().reindex(e.index,fill_value=0).cumsum()+50000,e)
annual=(ec/ec.shift().fillna(50000)).groupby(ec.index.year).prod()-1
annual.to_csv('anual.csv');print(annual.round(3))
tr=pd.read_csv('trades_2x.csv',parse_dates=['fecha']);print(tr.nlargest(3,'neto')[['fecha','neto']])
r=ec['2x']/ec['2x'].shift().fillna(50000)-1
rng=np.random.default_rng(42)
for sub in [r,r.loc['2024':]]:
 v=sub.to_numpy();m=len(v);sr=[]
 for _ in range(100):
  ids=(rng.integers(m,size=(100,(m+4)//5,1))+np.arange(5)).reshape(100,-1)[:,:m]%m
  b=v[ids];sr.extend(b.mean(1)*np.sqrt(252)/b.std(1,ddof=1))
 print('IC',np.percentile(sr,[2.5,97.5]))
print('Sin 5 días',r.mask(r.rank(ascending=False)<=5,0).pipe(lambda y:252**.5*y.mean()/y.std()))
print('sensibilidad capital 2024')
for c0 in [10000,25000,50000,100000]:
 print(c0,sim(cap=c0,first='2024-01-01')[0][:10])
saved=T
for tag,mask in [('sin9abril',T.date.ne('2025-04-09')),('sinSemana',~(T.date.dt.month.isin([3,6,9,12])&T.date.dt.day.between(8,21)))]:
 T=saved[mask]
 for first in ['2019-05-06','2024-01-01']:
  print(tag,first,sim(first=first)[0][5:10])
T=saved
import matplotlib.pyplot as plt,matplotlib.dates as md
from matplotlib.ticker import PercentFormatter
fig,(ax,bx)=plt.subplots(2,1,figsize=(11.5,7.3),sharex=True,gridspec_kw={'height_ratios':[2.2,1]})
fig.subplots_adjust(left=.085,right=.97,top=.81,bottom=.13,hspace=.22)
fig.text(.085,.939,'SOKOVIA     /     NASDAQ 100     •     SIMULACIÓN MNQ CON PRECIOS DE NQ',color='#08786d',size=11,weight='bold')
fig.text(.085,.875,'El apalancamiento amplifica tanto la ganancia como la caída',size=18,weight='bold',color='#142e49')
for axx in [ax,bx]:
 axx.spines[:].set_visible(False);axx.tick_params(length=0,pad=6);axx.grid(axis='y',color='#e0e6ea')
 axx.yaxis.set_major_formatter(PercentFormatter(1,0));axx.set_xlim(ec.index.min(),ec.index.max());axx.axvspan(pd.Timestamp('2024-01-01'),ec.index.max(),color='#f0f3f6')
for k,col in zip(['4x','3x','2x','1x'],['#b7552e','#5c61a0','#008371','#364c65']):
 e=ec[k]
 ax.plot(ec.index,e/50000-1,color=col,lw=1.7,label=k.replace('x','×')+' objetivo')
 bx.plot(ec.index,e/e.cummax().clip(lower=50000)-1,color=col,lw=1.3)
ax.legend(frameon=False,loc='upper left',ncol=2);bx.set_title('Caída desde máximos entre cierres',loc='left',size=11)
ax.set_title('Retorno acumulado sobre 50.000 USD',loc='left',size=11)
bx.xaxis.set_major_locator(md.YearLocator());bx.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.text(.085,.033,'06/05/2019 – 24/07/2025   •   3,72 USD por contrato completo. La zona gris corresponde al periodo posterior al diseño en QQQ.',size=9.5,color='#526573')
fig.savefig('MNQ.png',dpi=165);plt.show()
