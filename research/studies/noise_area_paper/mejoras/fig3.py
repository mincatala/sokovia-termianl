import pandas as pd,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,matplotlib.dates as md
F,out,log=pd.read_pickle('reg.pkl');y=pd.read_pickle('y.pkl')
low=F.vix<F.vix.expanding(252).quantile(1/3)
S=[('Sin régimen',y,'#364c65',2.2),('VIX bajo → medio tamaño',y.where(~low,y*.5),'#008371',1.5),('VIX bajo → apagada',y.where(~low,0),'#b7552e',1.5),('Régimen elegido cada año (walk-forward)',out['A'],'#5c61a0',1.3)]
fig,(ax,bx)=plt.subplots(2,1,figsize=(11.5,7.3),gridspec_kw={'height_ratios':[2,1]})
fig.subplots_adjust(left=.085,right=.97,top=.81,bottom=.1,hspace=.35)
fig.text(.085,.939,'SOKOVIA   /   NASDAQ-100 CFD   •   RÉGIMEN S&P 500 Y VIX, CONOCIDO EL DÍA ANTES',color='#08786d',size=11,weight='bold')
fig.text(.085,.875,'Ningún filtro de régimen mejora la estrategia fuera de muestra',size=18,weight='bold',color='#142e49')
sh=lambda v:np.sqrt(252)*v.mean()/v.std()
for n,v,c,lw in S:
  v=v['2016':];e=1000*(1+v).cumprod();ax.plot(e.index,e,color=c,lw=lw,label=f'{n}: Sharpe {sh(v):.2f} · 2024–25 {sh(v["2024":]):.2f}'.replace('.',',').replace('2024–25','2024–25'))
for a in (ax,bx):a.spines[:].set_visible(False);a.tick_params(length=0,pad=6);a.grid(axis='y',color='#e0e6ea')
ax.legend(frameon=False,loc='upper left');ax.set_title('Capital partiendo de 1.000 USD (2x, costes CFD)',loc='left',size=11)
ax.xaxis.set_major_locator(md.YearLocator());ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
yrs=list(range(2016,2025));a1=[-2.82,-.28,2.44,1.86,np.nan,np.nan,np.nan,1.46,3.22];a2=[-.28,.14,1.68,.56,2.22,1.52,1.73,1.63,.28];x=np.arange(len(yrs))
bx.bar(x-.2,a1,.38,color='#b7552e',label='Días con VIX bajo');bx.bar(x+.2,a2,.38,color='#364c65',label='Resto de días');bx.axhline(0,color='#9aa7b1',lw=.8)
bx.set_xticks(x,yrs);bx.legend(frameon=False,ncol=2,loc='lower right');bx.set_title('Sharpe por año: el VIX bajo solo fue malo en 2016–2017 (sin barra: menos de 20 días)',loc='left',size=11)
fig.text(.085,.025,'VIX bajo = por debajo del tercil de los 12 meses anteriores o más. NQ 1 min, 2016 – jul 2025. Simulado. Not investment advice.',size=9.5,color='#526573')
fig.savefig('/mnt/project-files/vix-ratio/paper-noise-area/regimen-sp500.png',dpi=165)
