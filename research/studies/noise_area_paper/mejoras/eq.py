import var,pandas as pd,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,matplotlib.dates as md
t=var.trades(side='B');rl=var.daily(t[t.lado==1]);rs=var.daily(t[t.lado==-1])
y=rl+.5*rs;y=y*rl[:'2023'].std()/y[:'2023'].std()
S={'Base (solo largos)':(rl,'#364c65'),'Largos + cortos a medio peso':(y,'#008371'),'Solo cortos (medio peso, referencia)':(.5*rs*rl[:'2023'].std()/y[:'2023'].std()*1.0,'#b7552e')}
fig,(ax,bx)=plt.subplots(2,1,figsize=(11.5,7.3),sharex=True,gridspec_kw={'height_ratios':[2.2,1]})
fig.subplots_adjust(left=.085,right=.97,top=.81,bottom=.13,hspace=.22)
fig.text(.085,.939,'SOKOVIA   /   NASDAQ-100 CFD   •   NOISE AREA, 2x, DIFERENCIAL 1,5 pt + 0,5 pt',color='#08786d',size=11,weight='bold')
fig.text(.085,.875,'Añadir cortos a medio peso sube el Sharpe de 0,83 a 0,94',size=18,weight='bold',color='#142e49')
for a in (ax,bx):a.spines[:].set_visible(False);a.tick_params(length=0,pad=6);a.grid(axis='y',color='#e0e6ea');a.axvspan(pd.Timestamp('2024-01-01'),rl.index.max(),color='#f0f3f6')
for k,(r,c) in S.items():
  e=1000*(1+r).cumprod();lw=2.2 if 'medio' in k and 'Solo' not in k else 1.4
  sh=np.sqrt(252)*r.mean()/r.std()
  ax.plot(e.index,e,color=c,lw=lw,label=k+': '+f'{e.iloc[-1]:,.0f}'.replace(',','.')+' $ · Sharpe '+f'{sh:.2f}'.replace('.',','))
  if 'Solo' not in k:bx.plot(e.index,(e/e.cummax()-1)*100,color=c,lw=1.2)
ax.axhline(1000,color='#9aa7b1',lw=.8);ax.legend(frameon=False,loc='upper left')
ax.set_title('Capital partiendo de 1.000 USD',loc='left',size=11);bx.set_title('Caída desde máximos (%)',loc='left',size=11)
ax.text(pd.Timestamp('2024-02-01'),ax.get_ylim()[0]+20,'fuera de muestra',color='#526573',size=9)
bx.xaxis.set_major_locator(md.YearLocator());bx.xaxis.set_major_formatter(md.DateFormatter('%Y'));bx.set_xlim(rl.index.min(),rl.index.max())
fig.text(.085,.033,'NQ 1 min, 02/2015 – 24/07/2025. Riesgo igualado a la base en 2015–23. Simulado, sin lote mínimo. Not investment advice.',size=9.5,color='#526573')
fig.savefig('/mnt/project-files/vix-ratio/paper-noise-area/equity-cortos-medio-peso.png',dpi=165)
for k,(r,c) in S.items():
  e=(1+r).cumprod();print(k,round(e.iloc[-1]*1000),var.stats(r),{yr:round(100*v,1) for yr,v in ((1+r).groupby(r.index.year).prod()-1).items()})
