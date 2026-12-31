import numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
S=pd.read_pickle('/tmp/vxs/m17.pkl'); a,b='2008-01-01','2026-12-30'
W=S['Wagg'].loc[a:b]; D=S['Dem'][10].loc[a:b]; R=S['Real'][10].loc[a:b]; px=S['spy'].loc[a:b]; f=S['f10'].loc[a:b]*100
bg='#0b0d10';fig,ax=plt.subplots(4,1,figsize=(12,10),sharex=True,gridspec_kw={'height_ratios':[2,1.3,1.3,1]});fig.patch.set_facecolor(bg)
ax[0].plot(px.index,px,color='#9aa4b2',lw=1);ax[0].set_yscale('log');ax[0].set_ylabel('SPY (log)')
ax[1].plot(W.index,W,color='#3fb6ff',lw=1);ax[1].set_ylabel('Exposición agregada\n20 fondos, %')
ax[2].plot(R.index,R,color='#16c784',lw=.8,alpha=.8,label='Cambio real en 10 d');ax[2].plot(D.index,D,color='#e0a43a',lw=1,label='Demanda proyectada 10 d');ax[2].axhline(0,color='#555',lw=.6);ax[2].set_ylabel('pp de patrimonio');ax[2].legend(frameon=False,labelcolor='#e6e9ee',fontsize=8,loc='lower left')
ax[3].bar(f.index,f,color=np.where(f>0,'#16c784','#ea3943'),width=1.5);ax[3].set_ylabel('SPY 10 d\nsiguientes %')
for e in S['ev']:
    for x in ax: x.axvline(e,color='#b48cff',lw=.8,alpha=.7)
ax[0].set_title('M17 · fondos de control de volatilidad simulados (8-15 %, ventanas 10-60 y EWMA) · líneas violeta = 16 eventos M12',color='#e6e9ee',fontsize=10.5,loc='left')
for x in ax:
    x.set_facecolor(bg);x.grid(color='#1d2128',lw=.6);x.tick_params(colors='#c8cdd4');x.yaxis.label.set_color('#c8cdd4')
    for s in x.spines.values(): s.set_color('#2a2f37')
fig.text(.99,.005,'Proyección solo con información de cada fecha (ventana conocida + previsión HAR) · Not investment advice',ha='right',color='#7d8590',fontsize=7.5)
plt.tight_layout();plt.savefig('/mnt/project-files/vix-ratio/m17-historico.png',dpi=150,facecolor=bg)
