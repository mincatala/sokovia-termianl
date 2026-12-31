import pandas as pd,numpy as np,os
T=pd.read_pickle(os.path.expanduser('~/orb/trades.pkl')); T=T.sort_values(['sym','day'])
T['rvol']=T.groupby('sym').vol15.transform(lambda x:x/x.shift(1).rolling(20,min_periods=10).mean())
X=T[T.side!=0].copy(); X['year']=X.day.dt.year
def summ(x,col):
    p=x['pnl_'+col]; r=x['R_'+col]; w=p[p>0].sum(); l=-p[p<0].sum()
    return pd.Series({'N':len(x),'Win %':(p>0).mean()*100,'PF':w/l if l>0 else np.nan,'AvgWin/AvgLoss':(p[p>0].mean()/-p[p<0].mean()),'Exp R':r.mean(),'t R':r.mean()/(r.std()/np.sqrt(len(r))),'$/acción total':p.sum()})
pd.set_option('display.width',220)
for col in ('close','tp'):
    print('\n== Salida:',{'close':'stop o 15:30 (sin objetivo)','tp':'stop, 1,5R o 15:30'}[col],'==')
    rows=[]
    for (lab,a,b) in [('2020-2026 (original)','2020-01-01','2026-01-20'),('2011-2019 (nunca probado)','2011-01-01','2019-12-31')]:
        for s in ('SPY','QQQ','SPY+QQQ'):
            x=X[(X.day>=a)&(X.day<=b)]; x=x if s=='SPY+QQQ' else x[x.sym==s]
            rows.append(pd.concat([pd.Series({'Periodo':lab,'Activo':s}),summ(x,col)]))
    print(pd.DataFrame(rows).round(3).to_string(index=False))
x=X[(X.day>='2020-01-01')]
print('\nOperaciones 2020-2026 SPY+QQQ:',len(x),' · por activo:',x.sym.value_counts().to_dict(),' · días con ruptura filtrada por SMA:',int(((T.side==0)&T.brk&(T.day>='2020')).sum()))
print('Largos vs cortos (stop/15:30, 2011-2026):',X.groupby('side').R_close.agg(['size','mean']).round(3).to_dict())
print('Por año (Exp R stop/15:30, SPY+QQQ):',X.groupby('year').R_close.mean().round(3).to_dict())
X.to_pickle(os.path.expanduser('~/orb/X.pkl'))
