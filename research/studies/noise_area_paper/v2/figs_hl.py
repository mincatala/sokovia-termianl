import pandas as pd,numpy as np,json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,matplotlib.dates as md
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9aa7b1','axes.titlesize':10})
INK='#142e49';G='#008371';N='#364c65';O='#b7552e'
def clean(a):a.grid(axis='y',color='#e6ebef');a.tick_params(length=0)
f=lambda v:f'{v:.2f}'.replace('.',',')
H=pd.read_pickle('Rhl.pkl')
S=[('Largos + cortos ½ · límite/mercado','Maker entrada / taker salida · L+S½',G,1.8,'-'),('Solo largos · límite/mercado','Maker entrada / taker salida · largos',N,1.3,'-'),('Largos + cortos ½ · todo a mercado (estrés)','Taker/taker (crecimiento activo) · L+S½',O,1.1,'--')]
fig,(a,b)=plt.subplots(2,1,figsize=(10,5.4),gridspec_kw={'height_ratios':[2.3,1]},sharex=True)
for n,k,c,lw,ls in S:
  e,r=H[k];a.plot(e.index,e,color=c,lw=lw,ls=ls,label=f'{n}: '+f'{e.iloc[-1]:,.0f}'.replace(',','.')+f' USD · Sharpe {f(np.sqrt(252)*r.mean()/r.std())} · 2024–25 {f(np.sqrt(252)*r["2024":].mean()/r["2024":].std())}')
  b.plot(e.index,100*(e/e.cummax()-1),color=c,lw=1,ls=ls)
for x in (a,b):x.axvspan(pd.Timestamp('2024-01-01'),e.index.max(),color='#eef2f5',zorder=0);clean(x)
a.legend(frameon=False,loc='upper left',fontsize=8.3);a.set_title('Hyperliquid XYZ100 · 1.000 USD · capital (USD)',loc='left',color=INK);b.set_title('Caída desde máximos (%)',loc='left',fontsize=9)
b.xaxis.set_major_locator(md.YearLocator());b.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.tight_layout();fig.savefig('h_equity.png',dpi=200);plt.close()
w=pd.read_csv('why.csv',index_col=0);ab=pd.read_csv('abl_hl.csv')
fig,(a,b)=plt.subplots(1,2,figsize=(10,3.6),gridspec_kw={'width_ratios':[1.25,1]})
x=w.index.values;a.bar(x,w['bruto bp/op'],.6,color=G,label='Ganancia bruta media por operación (pb)');a.axhline(1.8,color=O,lw=1.6,label='Coste Hyperliquid por operación (1,8 pb)')
a2=a.twinx();a2.plot(x,w['vol anual %'],color=N,marker='o',ms=3,lw=1.2,label='Volatilidad NQ (%, eje dcho.)');a2.spines[:].set_visible(False);a2.tick_params(length=0)
a.axvspan(2014.5,2017.5,color='#f4e3d7',zorder=0);a.text(2016,17.5,'estancamiento',ha='center',color='#8a4a26',fontsize=8.5)
a.set_xticks(x,[str(v)[2:] for v in x]);clean(a);a.set_title('Por qué se estancó: el mercado apenas se movía',loc='left',color=INK)
h1,l1=a.get_legend_handles_labels();h2,l2=a2.get_legend_handles_labels();a.legend(h1+h2,l1+l2,frameon=False,fontsize=7.5,loc='upper left',bbox_to_anchor=(0,-.1),ncol=2)
ab=ab.iloc[::-1];y=np.arange(len(ab))
b.barh(y,ab['L+S/2 15-23'],.38,color=G,label='2015–23');b.barh(y-.4,ab['L+S/2 24-25'],.38,color='#7fc1b8',label='2024–25')
for i,(v1,v2) in enumerate(zip(ab['L+S/2 15-23'],ab['L+S/2 24-25'])):b.text(max(v1,0)+.03,i,f(v1),va='center',fontsize=7.5);b.text(max(v2,0)+.03,i-.4,f(v2),va='center',fontsize=7.5)
b.set_yticks(y-.2,ab.variante,fontsize=8);b.axvline(0,color='#9aa7b1',lw=.8);b.set_xlim(-.7,1.6);b.legend(frameon=False,fontsize=8,loc='center right');b.set_title('Qué aporta cada pieza (Sharpe al quitarla)',loc='left',color=INK);b.tick_params(length=0);b.grid(axis='x',color='#e6ebef')
fig.tight_layout();fig.savefig('h_why.png',dpi=200);plt.close()
wf,fx=pd.read_pickle('wf_hl.pkl');P1=np.load('Phl1y.npy');P5=np.load('Phl5y.npy')
fig,(a,b,c)=plt.subplots(1,3,figsize=(10,3.3),gridspec_kw={'width_ratios':[1.2,1,1]})
for s,col,lab in [(fx,N,'Regla fija 14 / 1,0'),(wf,G,'Walk-forward (elige cada enero)')]:
  e=(1+s).cumprod();a.plot(e.index,100*(e-1),color=col,lw=1.4,label=f'{lab}: Sharpe {f(np.sqrt(252)*s.mean()/s.std())}')
a.legend(frameon=False,fontsize=7.5,loc='upper left');clean(a);a.set_title('Walk-forward 2018–2025 (rent. acum. %)',loc='left',color=INK);a.xaxis.set_major_locator(md.YearLocator(2));a.xaxis.set_major_formatter(md.DateFormatter('%y'))
for ax_,P,lab,Hh in [(b,P1,'1 año',252),(c,P5,'5 años',1260)]:
  for row in P[:80]:ax_.plot(np.arange(Hh),1000*row,color=G,alpha=.12,lw=.6)
  q=np.percentile(1000*P,[5,50,95],axis=0);ax_.plot(q[1],color=INK,lw=1.4,label='Mediana');ax_.plot(q[0],color=O,lw=1,ls='--',label='p5 / p95');ax_.plot(q[2],color=O,lw=1,ls='--')
  ax_.axhline(1000,color='#9aa7b1',lw=.8);clean(ax_);ax_.set_title(f'Montecarlo {lab}: 80 de 5.000 caminos',loc='left',color=INK);ax_.set_xlabel('Sesiones')
b.legend(frameon=False,fontsize=7.5,loc='upper left');fig.tight_layout();fig.savefig('h_wfmc.png',dpi=200);plt.close()
e,r=H['Maker entrada / taker salida · L+S½'];u=e<e.cummax();runs=[];c=0
for v in u:
  c=c+1 if v else 0;runs.append(c)
print('racha más larga',max(runs)/252,e.index[int(np.argmax(runs))])
