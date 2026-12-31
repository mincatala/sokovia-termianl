import pandas as pd,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt,matplotlib.dates as md
H=pd.read_pickle('Rhl.pkl');R=pd.read_pickle('R.pkl')
S=[('Hyperliquid maker/maker',H['Maker/maker · L+S½'],'#5c61a0',1.2),('Hyperliquid maker entrada / taker salida',H['Maker entrada / taker salida · L+S½'],'#008371',1.4),('Hyperliquid taker/taker',H['Taker/taker (crecimiento activo) · L+S½'],'#b7552e',1.8),('CFD NAS100 (2 pt)',R['CFD 1.000 $ · L+S½'],'#364c65',1.2),('MNQ IBKR (normalizado a 1.000 $)',(R['MNQ 50.000 $ IBKR · L+S½'][0]/50,R['MNQ 50.000 $ IBKR · L+S½'][1]),'#999999',1.2)]
fig,ax=plt.subplots(figsize=(10,5));fig.subplots_adjust(left=.08,right=.97,top=.8,bottom=.1)
fig.text(.08,.93,'SOKOVIA   /   NOISE AREA NASDAQ-100   •   LARGOS + CORTOS ½, 1.000 USD',color='#08786d',size=10.5,weight='bold')
fig.text(.08,.87,'Hyperliquid (XYZ100) frente a CFD y MNQ',size=16,weight='bold',color='#142e49')
for n,(e,r),c,lw in S:
  s=np.sqrt(252)*r.mean()/r.std();s2=np.sqrt(252)*r['2024':].mean()/r['2024':].std()
  ax.plot(e.index,e,color=c,lw=lw,label=f'{n}: {e.iloc[-1]:,.0f} $ · Sharpe {s:.2f} (2024–25 {s2:.2f})'.replace(',','X').replace('.',',').replace('X','.'))
ax.axvspan(pd.Timestamp('2024-01-01'),e.index.max(),color='#eef2f5',zorder=0);ax.legend(frameon=False,loc='upper left',fontsize=8.5)
for s in ['top','right']:ax.spines[s].set_visible(False)
ax.grid(axis='y',color='#e6ebef');ax.xaxis.set_major_locator(md.YearLocator());ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
fig.text(.08,.025,'Comisión XYZ100 con modo crecimiento: taker 0,009 %, maker 0,003 % por lado, más 0,6 pb de diferencial y deslizamiento. Precios NQ 2015–jul 2025. Simulado. Not investment advice.',size=8,color='#526573')
fig.savefig('/mnt/project-files/vix-ratio/paper-noise-area/hyperliquid-vs-cfd-mnq.png',dpi=165)
