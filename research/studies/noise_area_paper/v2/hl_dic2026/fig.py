import pandas as pd,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
x,C,O,VW,sc,op,prev,cpc,cpv=pd.read_pickle('mats.pkl');T=pd.read_csv('trades_hl.csv',parse_dates=['dia']);E=pd.read_csv('eq_hl.csv',index_col=0,parse_dates=True).iloc[:,0]
fig=plt.figure(figsize=(11,7));gs=fig.add_gridspec(2,2,height_ratios=[1,1.15],hspace=.42,wspace=.18,left=.07,right=.98,top=.86,bottom=.08)
fig.text(.07,.95,'SOKOVIA   /   HYPERLIQUID XYZ100   •   PRUEBA EN VIVO SIMULADA, DICIEMBRE 2026',color='#08786d',size=10.5,weight='bold')
fig.text(.07,.905,'10 operaciones en diciembre: 1.000 → '+f'{E.iloc[-1]:,.0f}'.replace(',','.')+' USD (+'+f'{100*(E.iloc[-1]/1000-1):.1f}'.replace('.',',')+' %) con datos reales de Hyperliquid',size=14,weight='bold',color='#142e49')
a=fig.add_subplot(gs[0,0]);a.plot(E.index,E.values,color='#008371',lw=1.8,marker='o',ms=3);a.axhline(1000,color='#9aa7b1',lw=.8);a.set_title('Capital (USD) al cierre de cada sesión',loc='left');a.grid(axis='y',color='#e6ebef')
a.tick_params(axis='x',rotation=0);import matplotlib.dates as md;a.xaxis.set_major_formatter(md.DateFormatter('%d/%m'))
b=fig.add_subplot(gs[0,1]);col=['#16a085' if v>0 else '#d35454' for v in T['neto_%']]
lab=[f"{d:%d/%m} {'L' if s==1 else 'C'}" for d,s in zip(T.dia,T.lado)];b.bar(range(len(T)),T['neto_%'],color=col);b.set_xticks(range(len(T)),lab,rotation=45,fontsize=7.5);b.axhline(0,color='#9aa7b1',lw=.8)
b.set_title('Resultado neto de cada operación (% del capital) · L largo, C corto',loc='left');b.grid(axis='y',color='#e6ebef')
for k,(day,ttl) in enumerate([('2026-12-17','Largo 17/12: compra 10:00, cierre 15:59, +146 pb'),('2026-12-10','Corto 10/12: vende 11:00, cierre 15:59, +141 pb')]):
  ax=fig.add_subplot(gs[1,k]);d=pd.Timestamp(day);g=x[(x.d==d)&(x.m>=0)&(x.m<390)]
  for _,r in g.iterrows():
    c='#16a085' if r.c>=r.o else '#d35454';ax.plot([r.m+7.5]*2,[r.l,r.h],color=c,lw=.7);ax.add_patch(Rectangle((r.m+1.5,min(r.o,r.c)),12,max(abs(r.c-r.o),.5),color=c))
  ax.plot(VW.loc[d].index+15,VW.loc[d].values,color='#2c5d8a',lw=1.3,label='VWAP')
  ms=list(range(30,390,30));band=[(max(op[d],prev[d])*(1+sc[m][d]) if k==0 else min(op[d],prev[d])*(1-sc[m][d])) for m in ms]
  ax.step(ms,band,where='post',color='#e67e22',ls='--',lw=1.1,label='Banda de ruido '+('superior' if k==0 else 'inferior'))
  t=T[T.dia==d].iloc[0];ax.scatter(t.min_in,t.entrada,marker='^' if t.lado==1 else 'v',s=80,color='#0b6e2e' if t.lado==1 else '#a61b1b',zorder=5,edgecolor='white');ax.scatter(389,t.salida,marker='s',s=60,color='#444',zorder=5)
  for m in ms:ax.axvline(m,color='#e3e3e3',lw=.5,zorder=0)
  ticks=list(range(0,391,90));ax.set_xticks(ticks,[f'{9+(30+v)//60}:{(30+v)%60:02d}' for v in ticks]);ax.set_title(ttl,loc='left');ax.legend(frameon=False,fontsize=8,loc='upper left' if k==0 else 'upper right');ax.grid(axis='y',color='#eee')
fig.text(.07,.015,'Velas de 15 min de XYZ100 (Hyperliquid). Largos 2x y cortos 1x por el peso de volatilidad, 1,8 pb de coste por operación. Simulado, no ejecutado. Not investment advice.',size=7.8,color='#526573')
fig.savefig('/mnt/project-files/vix-ratio/paper-noise-area/hyperliquid-diciembre-2026.png',dpi=165)
