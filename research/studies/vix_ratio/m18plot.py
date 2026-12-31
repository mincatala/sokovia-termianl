import numpy as np,pandas as pd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
O='/mnt/project-files/vix-ratio/'; A=pd.read_csv(O+'m17_auditoria.csv'); T=pd.read_csv(O+'m19_temporal.csv'); S=pd.read_pickle('/tmp/vxs/m18.pkl'); d=S['d']
bg='#0b0d10';fig,ax=plt.subplots(1,3,figsize=(15,4.8));fig.patch.set_facecolor(bg)
cols={'1 Original':'#9aa4b2','2 Monte Carlo':'#3fb6ff','3 Directa':'#16c784','4 Cero':'#555b66'}
for k,(m,g) in enumerate(A.groupby('Método')):
    ax[0].bar(np.arange(3)+k*0.2-0.3,g['Sesgo pp'],0.2,color=cols[m],label=m)
ax[0].set_xticks(range(3));ax[0].set_xticklabels(['5 d','10 d','20 d']);ax[0].axhline(0,color='#777',lw=.6);ax[0].set_title('Fase 1 · sesgo de la previsión de exposición (pp)',color='#e6e9ee',fontsize=10,loc='left');ax[0].legend(frameon=False,labelcolor='#e6e9ee',fontsize=8)
q=pd.qcut(d.UVC,5,labels=['Q1\nVIX cae menos','Q2','Q3','Q4','Q5\nVIX cae más']);m=d.y.groupby(q).mean()*100
ax[1].bar(range(5),m.values,color='#e0a43a');ax[1].set_xticks(range(5));ax[1].set_xticklabels(m.index,fontsize=8);ax[1].set_title('Fase 2 · SPY 10 d por quintil de UVC (estrés)',color='#e6e9ee',fontsize=10,loc='left')
lab=['M12 (16)','UVC alto','Estrés','Cualquier día'];x=np.arange(4);a=T['Noche antes de ejecutar %'];b=T['Noches en tenencia %'];c=T['Intradía en tenencia %']
ax[2].bar(x,a,color='#ea3943',label='Noche antes de ejecutar');ax[2].bar(x,b,bottom=a,color='#3fb6ff',label='Noches en tenencia');ax[2].bar(x,c,bottom=a+b,color='#16c784',label='Intradía en tenencia')
ax[2].set_xticks(x);ax[2].set_xticklabels(lab,fontsize=8);ax[2].set_title('Fase 3 · de dónde sale el retorno a 10 d (%)',color='#e6e9ee',fontsize=10,loc='left');ax[2].legend(frameon=False,labelcolor='#e6e9ee',fontsize=8)
for x_ in ax:
    x_.set_facecolor(bg);x_.grid(color='#1d2128',lw=.6,axis='y');x_.tick_params(colors='#c8cdd4')
    for s in x_.spines.values(): s.set_color('#2a2f37')
fig.text(.99,.01,'SPY 2008-2026 · Not investment advice',ha='right',color='#7d8590',fontsize=7.5);plt.tight_layout();plt.savefig(O+'m17-m19.png',dpi=150,facecolor=bg)
