import pandas as pd,numpy as np,var
y=pd.read_pickle('y.pkl')   # NQ combo (largos + cortos 1/2), 2x, costes CFD
m=pd.read_csv('spxvix.csv',index_col=0,parse_dates=True)
r=m.spx.pct_change()
F=pd.DataFrame({
 'vol20':r.rolling(20).std(),
 'vix':m.vix,
 'tend50':m.spx/m.spx.rolling(50).mean()-1,
 'tend200':m.spx/m.spx.rolling(200).mean()-1,
 'ret20':m.spx.pct_change(20),
 'vix_vs_rv':m.vix/(r.rolling(20).std()*np.sqrt(252)*100),
}).shift(1)   # todo conocido el día anterior
F=F.reindex(y.index).ffill()
sh=lambda v:np.sqrt(252)*v.mean()/v.std() if v.std()>0 else 0
# tabla estática por terciles (solo para entender, usa todo el periodo)
print('Sharpe por tercil (estático, todo 2015-25):')
for c in F:
  q=pd.qcut(F[c],3,labels=False);print(f'  {c:10s}',[round(sh(y[q==i]),2) for i in range(3)])
# walk-forward: cada enero desde 2018, con datos pasados (desde 2015) se eligen
# la variable y el tercil peor; el año siguiente ese tercil va a medio tamaño (A) o se apaga (B).
out={'A':y.copy(),'B':y.copy()};log=[]
for Y in range(2018,2026):
  past=y[:str(Y-1)];Fp=F.loc[past.index];best=None
  for c in F:
    edges=Fp[c].quantile([1/3,2/3]).values
    b=np.digitize(Fp[c],edges)
    for i in range(3):
      gain=sh(past.where(b!=i,past*.5))-sh(past)
      if best is None or gain>best[0]:best=(gain,c,i,edges)
  g,c,i,edges=best;cur=y[str(Y)].index;bc=np.digitize(F.loc[cur,c],edges)
  mask=pd.Series(bc==i,index=cur)
  out['A'].loc[cur]=y.loc[cur].where(~mask,y.loc[cur]*.5);out['B'].loc[cur]=y.loc[cur].where(~mask,0)
  log.append((Y,c,['bajo','medio','alto'][i],round(mask.mean()*100),round(g,2)))
print(pd.DataFrame(log,columns=['año','variable','tercil reducido','% días','mejora pasada']).to_string(index=False))
for n,v in [('sin régimen',y),('A medio tamaño',out['A']),('B apagado',out['B'])]:
  v=v['2018':];print(n,'2018-25',round(sh(v),2),'2024-25',round(sh(v['2024':]),2),var.stats(v))
pd.to_pickle((F,out,log),'reg.pkl')
