import var,pandas as pd,numpy as np
A=var.A;t=var.trades(side='B')
t['bp']=t.lado*(t.salida/t.entrada-1)*1e4;t['cbp']=2.0/t.entrada*1e4;t['y']=t.fecha.dt.year
g=t.groupby('y')
D=pd.DataFrame({'ops':g.size(),'acierto %':g.bp.apply(lambda v:(v>0).mean()*100),'bruto bp/op':g.bp.mean(),'coste bp/op':g.cbp.mean(),'ganancia media bp':g.bp.apply(lambda v:v[v>0].mean()),'pérdida media bp':g.bp.apply(lambda v:v[v<0].mean())})
# intraday momentum of the market: corr of 30-min return with next 30-min return, and with rest of day
C=np.column_stack([A['C'+str(m)] for m in range(30,390,30)]+[A.X.values]);O=A.O.values[:,None]
R=np.diff(np.log(np.column_stack([O,C])),axis=1)
ac=pd.Series([np.corrcoef(R[i,:-1],R[i,1:])[0,1] if np.isfinite(R[i]).all() else np.nan for i in range(len(R))],index=A.index)
# eficiencia de tendencia: |cierre-apertura| / suma |movimientos 30 min|
eff=pd.Series(np.abs(np.log(A.X.values/A.O.values))/np.nansum(np.abs(R),axis=1),index=A.index)
vol=A.X.pct_change().rolling(20).std()*np.sqrt(252)*100
D['autocorr 30m']=ac.groupby(ac.index.year).mean();D['eficiencia tendencia']=eff.groupby(eff.index.year).mean();D['vol anual %']=vol.groupby(vol.index.year).mean()
D['nivel NQ']=A.O.groupby(A.index.year).mean()
print(D.round(2).to_string());D.round(3).to_csv('why.csv')
a=D.loc[2015:2017];b=D.loc[2018:2025];print('15-17',a.mean().round(2).to_dict());print('18-25',b.mean().round(2).to_dict())
