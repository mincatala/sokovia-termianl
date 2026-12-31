import pandas as pd,numpy as np,json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,matplotlib.dates as md
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9aa7b1','axes.titlesize':10})
INK='#142e49';G='#008371';N='#364c65';O='#b7552e';BLUE='#2c5d8a'
R=pd.read_pickle('R.pkl');tab=json.load(open('tab.json'))
def clean(a):a.grid(axis='y',color='#e6ebef');a.tick_params(length=0)
# 1 equity
fig,ax=plt.subplots(2,2,figsize=(10,5.6),gridspec_kw={'height_ratios':[2.2,1]},sharex=True)
for j,(base,cap) in enumerate([('CFD 1.000 $',1000),('MNQ 50.000 $ IBKR',50000)]):
  for k,c,lw in [('solo largos',N,1.3),('L+S½',G,1.8)]:
    e,r=R[base+' · '+k];s=tab['S'][base+' · '+k]['todo']
    ax[0,j].plot(e.index,e,color=c,lw=lw,label=("Solo largos" if k=='solo largos' else "Largos + cortos ½")+": "+f"{s['final']:,}".replace(',','.')+" $ · Sharpe "+f"{s['sharpe']:.2f}".replace('.',','))
    ax[1,j].plot(e.index,100*(e/e.cummax()-1),color=c,lw=1)
  ax[0,j].axvspan(pd.Timestamp('2024-01-01'),e.index.max(),color='#eef2f5',zorder=0);ax[1,j].axvspan(pd.Timestamp('2024-01-01'),e.index.max(),color='#eef2f5',zorder=0)
  ax[0,j].set_title(['CFD NAS100 · 1.000 USD · 1,5 pt + 0,5 pt por operación','MNQ · 50.000 USD · IBKR 0,62 $ + 1 tick por lado'][j],loc='left',color=INK)
  ax[0,j].legend(frameon=False,loc='upper left',fontsize=8);ax[1,j].set_title('Caída desde máximos (%)',loc='left',fontsize=9)
  for a in ax[:,j]:clean(a)
  ax[1,j].xaxis.set_major_locator(md.YearLocator(2));ax[1,j].xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.tight_layout();fig.savefig('f_equity.png',dpi=200);plt.close()
# 2 why + ablation
w=pd.read_csv('why.csv',index_col=0);ab=pd.read_csv('abl.csv')
fig,(a,b)=plt.subplots(1,2,figsize=(10,3.6),gridspec_kw={'width_ratios':[1.25,1]})
x=w.index.values;a.bar(x-.2,w['bruto bp/op'],.4,color=G,label='Ganancia bruta media por operación (pb)');a.bar(x+.2,w['coste bp/op'],.4,color=O,label='Coste por operación (pb)')
a2=a.twinx();a2.plot(x,w['vol anual %'],color=N,marker='o',ms=3,lw=1.2,label='Volatilidad NQ (%, eje dcho.)');a2.spines[:].set_visible(False);a2.tick_params(length=0)
a.axvspan(2014.5,2017.5,color='#f4e3d7',zorder=0);a.text(2016,17.5,'estancamiento',ha='center',color='#8a4a26',fontsize=8.5)
a.set_xticks(x,[str(v)[2:] for v in x]);clean(a);a.set_title('Por qué se estancó: poco movimiento y coste fijo caro',loc='left',color=INK)
h1,l1=a.get_legend_handles_labels();h2,l2=a2.get_legend_handles_labels();a.legend(h1+h2,l1+l2,frameon=False,fontsize=7.5,loc='upper left',bbox_to_anchor=(0,-.1),ncol=2)
ab=ab[ab.variante!='Motor sin costes'].iloc[::-1];y=np.arange(len(ab))
b.barh(y,ab['L+S/2 15-23'],.38,color=G,label='2015–23');b.barh(y-.4,ab['L+S/2 24-25'],.38,color='#7fc1b8',label='2024–25')
for i,(v1,v2) in enumerate(zip(ab['L+S/2 15-23'],ab['L+S/2 24-25'])):b.text(max(v1,0)+.03,i,f'{v1:.2f}'.replace('.',','),va='center',fontsize=7.5);b.text(max(v2,0)+.03,i-.4,f'{v2:.2f}'.replace('.',','),va='center',fontsize=7.5)
b.set_yticks(y-.2,ab.variante,fontsize=8);b.axvline(0,color='#9aa7b1',lw=.8);b.set_xlim(-.5,1.45);b.legend(frameon=False,fontsize=8,loc='center right');b.set_title('Qué aporta cada pieza (Sharpe al quitarla)',loc='left',color=INK);b.tick_params(length=0);b.grid(axis='x',color='#e6ebef')
fig.tight_layout();fig.savefig('f_why.png',dpi=200);plt.close()
# 3 WF + MC
wf,fixed,Gd=pd.read_pickle('wf.pkl');P1=np.load('P1y.npy');P5=np.load('P5y.npy')
fig,(a,b,c)=plt.subplots(1,3,figsize=(10,3.3),gridspec_kw={'width_ratios':[1.2,1,1]})
for s,col,lab in [(fixed,N,'Regla fija 14 / 1,0'),(wf,G,'Walk-forward (elige cada enero)')]:
  e=(1+s).cumprod();a.plot(e.index,100*(e-1),color=col,lw=1.4,label=f'{lab}: Sharpe {np.sqrt(252)*s.mean()/s.std():.2f}'.replace('.',','))
a.legend(frameon=False,fontsize=7.5,loc='upper left');clean(a);a.set_title('Walk-forward 2018–2025 (rent. acum. %)',loc='left',color=INK);a.xaxis.set_major_locator(md.YearLocator(2));a.xaxis.set_major_formatter(md.DateFormatter('%y'))
for ax_,P,lab,H in [(b,P1,'1 año',252),(c,P5,'5 años',1260)]:
  for row in P[:80]:ax_.plot(np.arange(H),1000*row,color=G,alpha=.12,lw=.6)
  q=np.percentile(1000*P,[5,50,95],axis=0);ax_.plot(q[1],color=INK,lw=1.4,label='Mediana');ax_.plot(q[0],color=O,lw=1,ls='--',label='p5 / p95');ax_.plot(q[2],color=O,lw=1,ls='--')
  ax_.axhline(1000,color='#9aa7b1',lw=.8);clean(ax_);ax_.set_title(f'Montecarlo {lab}: 80 caminos de 5.000',loc='left',color=INK);ax_.set_xlabel('Sesiones')
b.legend(frameon=False,fontsize=7.5,loc='upper left')
fig.tight_layout();fig.savefig('f_wfmc.png',dpi=200);plt.close()
# 4 examples
ex=pd.read_csv('ex.csv');es=pd.read_csv('ex_short.csv');ex=pd.concat([ex,es],ignore_index=True)
days=['2024-01-08','2024-03-08','2022-08-26','2025-04-09']
titles={'2024-01-08':'A · Tendencia: compra 10:01 y mantiene al cierre','2024-03-08':'B · Ruptura fallida: compra 10:01, sale por VWAP','2022-08-26':'C · Corto: vende 10:31 (Powell, Jackson Hole), cierra 15:59','2025-04-09':'D · Varias entradas: 2 salidas por VWAP, la 3.ª captura el giro'}
fig,axs=plt.subplots(2,2,figsize=(10,5.8));axs=axs.ravel()
for ax,dy in zip(axs,days):
  g=ex[ex.day==dy].reset_index(drop=True)
  for i,r in g.iterrows():
    c='#16a085' if r.close>=r.open else '#d35454'
    ax.plot([r.m+2.5]*2,[r.low,r.high],color=c,lw=.6);ax.add_patch(Rectangle((r.m+.6,min(r.open,r.close)),3.8,max(abs(r.close-r.open),1e-3),color=c))
  ax.plot(g.m+2.5,g.vw,color=BLUE,lw=1.2,label='VWAP');bm=g[g.m>=30]
  short=dy=='2022-08-26'
  if short:ax.step(bm.m,bm.lb,where='post',color='#e67e22',lw=1.1,ls='--',label='Banda inferior de ruido')
  else:ax.step(bm.m,bm.ub,where='post',color='#e67e22',lw=1.1,ls='--',label='Banda superior de ruido')
  held=False;marks=[]
  for cp in range(30,390,30):
    prev=g[g.m==cp-5];row=g[g.m==cp]
    if prev.empty or row.empty:continue
    cl=prev.close.iloc[0];vw=prev.vw.iloc[0];px=row.open.iloc[0];ax.axvline(cp,color='#ddd',lw=.5,zorder=0)
    if not short:
      ub=row.ub.iloc[0]
      if held and cl<=vw:marks.append((cp,px,'v','#a61b1b'));held=False
      elif not held and cl>vw and cl>ub:marks.append((cp,px,'^','#0b6e2e'));held=True
    else:
      lb=row.lb.iloc[0]
      if held and cl>=vw:marks.append((cp,px,'^','#0b6e2e'));held=False
      elif not held and cl<vw and cl<lb:marks.append((cp,px,'v','#a61b1b'));held=True
  if held:marks.append((389,g.close.iloc[-1],'s','#444'))
  for m,p,k,col in marks:ax.scatter(m,p,marker=k,s=60,color=col,zorder=5,edgecolor='white')
  ax.set_title(titles[dy]+f' · {pd.Timestamp(dy):%d/%m/%y}',loc='left',fontsize=8.8,color=INK)
  ticks=list(range(0,391,90));ax.set_xticks(ticks,[f'{9+(30+x)//60}:{(30+x)%60:02d}' for x in ticks]);ax.set_xlim(-3,393);ax.grid(axis='y',color='#eee');ax.tick_params(length=0)
axs[0].legend(frameon=False,fontsize=7.5,loc='lower right');axs[2].legend(frameon=False,fontsize=7.5,loc='upper right')
fig.text(.01,.005,'Velas de 5 min de QQQ (réplica del Nasdaq-100). ▲ compra · ▼ venta · ■ cierre 15:59. Líneas grises: revisiones cada 30 min.',fontsize=7.5,color='#556')
fig.tight_layout(rect=(0,.02,1,1));fig.savefig('f_ex.png',dpi=200);plt.close()
