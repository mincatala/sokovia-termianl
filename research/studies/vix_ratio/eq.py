import sys; sys.argv=['x']
exec(open('/tmp/vxs/bt.py').read().split("periods=[")[0])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,(a1,a2)=plt.subplots(2,1,figsize=(12,7.5),sharex=True,gridspec_kw={'height_ratios':[3,1.2]})
fig.patch.set_facecolor('#0b0d10')
cols={'Comprar y mantener':'#9aa4b2','Media 200 días':'#e0a43a','VIX/VIX3M p70':'#3fb6ff'}
for name,k in [('Comprar y mantener','bh'),('Media 200 días','sma'),('VIX/VIX3M p70','vx')]:
    m,sr=run(strat(k),'2009-01-01','2026-12-31'); eq=(1+sr).cumprod()*100; dd=(eq/eq.cummax()-1)*100
    a1.plot(eq.index,eq,color=cols[name],lw=1.4,label=f"{name}  ·  CAGR {m['cagr']:.1f}%  Sharpe {m['sharpe']:.2f}  DD {m['maxdd']:.0f}%")
    a2.plot(dd.index,dd,color=cols[name],lw=1)
a1.set_yscale('log'); a1.set_ylabel('100 → (escala log)',color='#c8cdd4'); a2.set_ylabel('Caída %',color='#c8cdd4')
a1.set_title('SPY con salida por ratio VIX/VIX3M (p70, 1 año) vs comprar y mantener vs media 200 · 2009-2026',color='#e6e9ee',fontsize=11,loc='left')
for a in (a1,a2):
    a.set_facecolor('#0b0d10'); a.grid(color='#1d2128',lw=.6); a.tick_params(colors='#c8cdd4')
    for s in a.spines.values(): s.set_color('#2a2f37')
a1.legend(loc='upper left',frameon=False,labelcolor='#e6e9ee',fontsize=9)
fig.text(.99,.005,'Fuera = letras del Tesoro · señal al cierre, ejecución cierre siguiente · 2 pb por cambio · Not investment advice',ha='right',color='#7d8590',fontsize=7.5)
plt.tight_layout(); plt.savefig('/mnt/project-files/vix-ratio/equity.png',dpi=150,facecolor=fig.get_facecolor())
