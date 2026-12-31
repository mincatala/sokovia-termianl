import sys;sys.path.insert(0,'/tmp/pp');from bt import *
import pickle,json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,matplotlib.dates as md
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
INK='#142e49';TEAL='#08786d';RED='#c0392b';BLUE='#304f86';GREY='#8a8f98'
t=pd.read_pickle('t.pkl');O={}
# main backtests
S={}
for lev in (1,2,3):
  e,r,tr=sim(t,lev=lev);S[lev]=(e,r,tr)
  O[f'{lev}x']={p:st(e.loc[a:b] if p!='all' else e, r.loc[a:b] if p!='all' else r,(e.loc[:a].iloc[-1] if False else 1000)) for p,(a,b) in {}.items()}
def stats_period(e,r,a,b):
  ee=e.loc[a:b];rr=r.loc[a:b];c0=ee.iloc[0]/(1+rr.iloc[0]);
  yrs=len(rr)/252;ann=100*((ee.iloc[-1]/c0)**(1/yrs)-1);dd=100*(ee/ee.cummax().clip(lower=c0)-1).min()
  return round(ann,1),round(np.sqrt(252)*rr.mean()/rr.std(),2),round(dd,1)
tab={}
for lev in (1,2,3):
  e,r,tr=S[lev]
  tab[lev]={'2015-23':stats_period(e,r,'2015','2023'),'2024-25':stats_period(e,r,'2024','2025'),'total':stats_period(e,r,'2015','2025'),'final':round(e.iloc[-1]),'ops':len(tr),'pf':round(tr.neto.clip(lower=0).sum()/-tr.neto.clip(upper=0).sum(),2),'win':round(100*(tr.neto>0).mean(),1),'costes':round(tr.coste.sum())}
for sp in (1.0,2.5,4.0):
  e,r,tr=sim(t,lev=2,spread=sp);tab[f'sp{sp}']={'total':stats_period(e,r,'2015','2025'),'2024-25':stats_period(e,r,'2024','2025')}
e2,r2,tr2=S[2]
yr=(r2+1).groupby(r2.index.year).prod()-1
tab['anual']={int(k):round(100*v,1) for k,v in yr.items()}
r_ex=r2.drop(pd.Timestamp('2025-04-09'));tab['sin9abril_2425']=round(np.sqrt(252)*r_ex.loc['2024':].mean()/r_ex.loc['2024':].std(),2)
# Fig A: equity
fig,(ax,bx)=plt.subplots(2,1,figsize=(8,4.6),sharex=True,gridspec_kw={'height_ratios':[2.2,1]})
for lev,c in [(3,RED),(2,TEAL),(1,BLUE)]:
  e=S[lev][0];ax.plot(e.index,e,color=c,lw=1.6,label=f'{lev}x');bx.plot(e.index,100*(e/e.cummax()-1),color=c,lw=1)
for a in (ax,bx):a.axvspan(pd.Timestamp('2024-01-01'),e.index[-1],color='#eef1f4');a.grid(axis='y',color='#e3e7ea')
ax.text(pd.Timestamp('2024-02-01'),1080,'fuera de\nmuestra',va='top',fontsize=8,color='#556')
ax.set_ylabel('Capital (USD)');bx.set_ylabel('Caída %');ax.legend(frameon=False,ncol=3,loc='upper left')
ax.set_title('Capital de 1.000 USD en CFD NAS100 · diferencial 1,5 pt + 0,5 pt de deslizamiento',loc='left',fontsize=10,color=INK)
bx.xaxis.set_major_locator(md.YearLocator());bx.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.tight_layout();fig.savefig('f_equity.png',dpi=200);plt.close()
# Fig B: walk-forward
W=pickle.load(open('wf.pkl','rb'));R=W['R'];wf=W['wf']
fig,(ax,bx)=plt.subplots(1,2,figsize=(8,3),gridspec_kw={'width_ratios':[1.6,1]})
ax.plot(wf.index,100*((1+wf).cumprod()-1),color=TEAL,lw=1.7,label='Walk-forward (parámetros elegidos cada enero)')
fz=R[(14,1.0)].loc['2018':];ax.plot(fz.index,100*((1+fz).cumprod()-1),color=GREY,lw=1.4,label='Regla fija (14 sesiones, banda 1,0)')
ax.legend(frameon=False,fontsize=8,loc='upper left');ax.set_ylabel('Rentabilidad acumulada % (2x)');ax.grid(axis='y',color='#e3e7ea')
ax.set_title('Walk-forward 2018-2025',loc='left',fontsize=10,color=INK)
sh=R.apply(lambda x:np.sqrt(252)*x.mean()/x.std()).unstack()
im=bx.imshow(sh.values,cmap='GnBu',vmin=0,vmax=1.2);bx.set_xticks(range(3),[f'{k:.1f}' for k in sh.columns]);bx.set_yticks(range(3),sh.index)
for i in range(3):
  for j in range(3):bx.text(j,i,f'{sh.values[i,j]:.2f}',ha='center',va='center',fontsize=9,color=INK)
bx.set_xlabel('Multiplicador de banda');bx.set_ylabel('Sesiones de referencia');bx.set_title('Sharpe 2015-25 por parámetro',loc='left',fontsize=10,color=INK)
fig.tight_layout();fig.savefig('f_wf.png',dpi=200);plt.close()
tab['wf']={'sharpe':round(np.sqrt(252)*wf.mean()/wf.std(),2),'anual':round(100*((1+wf).prod()**(252/len(wf))-1),1),'fija_sharpe':round(np.sqrt(252)*fz.mean()/fz.std(),2),'fija_anual':round(100*((1+fz).prod()**(252/len(fz))-1),1),'sel':[(y,f'{int(b[0])} / {b[1]:.1f}') for y,b,_ in W['sel']]}
# Fig C: Monte Carlo
rng=np.random.default_rng(7)
def boot(v,n=10000,L=252,b=5):
  m=len(v);ids=(rng.integers(m,size=(n,(L+b-1)//b,1))+np.arange(b)).reshape(n,-1)[:,:L]%m
  P=np.cumprod(1+v[ids],axis=1);dd=(P/np.maximum.accumulate(np.maximum(P,1),axis=1)-1).min(1);return P,dd
mc={}
fig,(ax,bx)=plt.subplots(1,2,figsize=(8,3))
for name,v,c in [('2015-25',r2.values,TEAL),('2024-25',r2.loc['2024':].values,RED)]:
  P,dd=boot(v);fin=1000*P[:,-1]
  mc[name]=dict(p5=round(np.percentile(fin,5)),p50=round(np.percentile(fin,50)),p95=round(np.percentile(fin,95)),perdida=round(100*(fin<1000).mean(),1),dd50=round(100*np.median(dd),1),dd95=round(100*np.percentile(dd,5),1))
  if name=='2015-25':
    q=np.percentile(1000*P,[5,25,50,75,95],axis=0);x=np.arange(252)
    ax.fill_between(x,q[0],q[4],color=c,alpha=.15,lw=0);ax.fill_between(x,q[1],q[3],color=c,alpha=.3,lw=0);ax.plot(x,q[2],color=c,lw=1.6)
  bx.hist(100*dd,bins=60,color=c,alpha=.55,label=name,density=True)
ax.axhline(1000,color='#444',lw=.7);ax.set_xlabel('Sesiones');ax.set_ylabel('USD');ax.set_title('10.000 años simulados · 2x, 1.000 USD',loc='left',fontsize=10,color=INK)
bx.set_xlabel('Máxima caída en el año (%)');bx.legend(frameon=False);bx.set_yticks([]);bx.set_title('Distribución de la caída',loc='left',fontsize=10,color=INK)
fig.tight_layout();fig.savefig('f_mc.png',dpi=200);plt.close()
tab['mc']=mc
# Fig D: examples
ex=pd.read_csv('ex.csv');days=['2024-01-08','2024-03-08','2025-04-09']
titles={'2024-01-08':'A · Día de tendencia: compra 10:01, mantiene hasta el cierre','2024-03-08':'B · Ruptura fallida: compra 10:01, sale al tocar el VWAP','2025-04-09':'C · Varias entradas: dos salen por VWAP, la última captura el giro'}
fig,axs=plt.subplots(3,1,figsize=(8,8.4))
for ax,dy in zip(axs,days):
  g=ex[ex.day==dy].reset_index(drop=True)
  for i,r in g.iterrows():
    c='#16a085' if r.close>=r.open else '#d35454'
    ax.plot([r.m+2.5,r.m+2.5],[r.low,r.high],color=c,lw=.7)
    ax.add_patch(Rectangle((r.m+0.6,min(r.open,r.close)),3.8,max(abs(r.close-r.open),1e-3),color=c))
  ax.plot(g.m+2.5,g.vw,color=BLUE,lw=1.3,label='VWAP')
  bm=g[g.m>=30];ax.step(bm.m,bm.ub,where='post',color='#e67e22',lw=1.2,ls='--',label='Banda superior de ruido')
  # decisions
  held=False;marks=[]
  for cp in range(30,390,30):
    prev=g[g.m==cp-5];row=g[g.m==cp]
    if prev.empty or row.empty:continue
    cl=prev.close.iloc[0];vw=prev.vw.iloc[0];ub=row.ub.iloc[0];px=row.open.iloc[0]
    ax.axvline(cp,color='#ccc',lw=.5,zorder=0)
    if held and cl<=vw:marks.append((cp,px,'v'));held=False
    elif not held and cl>vw and cl>ub:marks.append((cp,px,'^'));held=True
  if held:marks.append((389,g.close.iloc[-1],'s'))
  for m,p,k in marks:
    ax.scatter(m,p,marker=k,s=70,color={'^':'#0b6e2e','v':'#a61b1b','s':'#a61b1b'}[k],zorder=5,edgecolor='white')
  ax.set_title(titles[dy]+f'   ({pd.Timestamp(dy):%d/%m/%Y})',loc='left',fontsize=9.5,color=INK)
  ticks=list(range(0,391,60));ax.set_xticks(ticks,[f'{9+(30+x)//60}:{(30+x)%60:02d}' for x in ticks]);ax.set_xlim(-3,393);ax.grid(axis='y',color='#eee')
axs[0].legend(frameon=False,fontsize=8,loc='lower right')
fig.text(0.01,0.005,'Velas de 5 minutos de QQQ (réplica del Nasdaq-100). ▲ compra · ▼ venta al tocar VWAP · ■ cierre a las 15:59. Líneas grises: revisiones cada 30 min.',fontsize=7.5,color='#556')
fig.tight_layout(rect=(0,0.02,1,1));fig.savefig('f_ex.png',dpi=200);plt.close()
json.dump(tab,open('tab.json','w'),default=str,indent=1);print(json.dumps(tab,default=str,indent=1))
