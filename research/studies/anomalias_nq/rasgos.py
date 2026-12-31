import pandas as pd,numpy as np,json
D=pd.read_pickle('D_tiporango.pkl');N=pd.read_pickle('news.pkl')
x=pd.read_pickle('nq1m.pkl');x['d']=x.index.tz_localize(None).normalize();x['m']=x.index.hour*60+x.index.minute
r=x[(x.m>=570)&(x.m<960)];g=r.groupby('d')
day=g.agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'))
m11=r[r.m<660].groupby('d').agg(h=('high','max'),l=('low','min'))
rng=day.h-day.l;pr=rng.shift()/day.c.shift()
F=pd.DataFrame(index=day.index)
F['rango_ayer_z']=(pr/pr.rolling(20).mean())
lab=(day.c-day.o).abs()/rng;F['ayer_fue_rango']=(lab.shift()<=0.3).astype(float)
gap=np.log(day.o/day.c.shift());F['gap_z']=(gap.abs()/gap.abs().rolling(60).mean().shift())
or_=(m11.h-m11.l)/day.o;F['rango_mañana_z']=or_/or_.rolling(20).mean().shift()
F['apertura_dentro_ayer']=((day.o<day.h.shift())&(day.o>day.l.shift())).astype(float)
F['mañana_dentro_ayer']=((m11.h<day.h.shift())&(m11.l>day.l.shift())).astype(float)
v=json.load(open('/tmp/yd/VIX.json'))['chart']['result'][0];V=pd.Series(v['indicators']['quote'][0]['close'],index=pd.to_datetime(v['timestamp'],unit='s').normalize())
V=V[~V.index.duplicated()].reindex(day.index).ffill()
F['vix_ayer']=V.shift();F['vix_cambio5']=V.shift()/V.shift(6)-1
F['dato_830']=(N.spk.reindex(day.index)>4).astype(float);F['fed_14h']=(N.spk14.reindex(day.index)>4).astype(float)
F['opex']=[float(d.weekday()==4 and 15<=d.day<=21) for d in day.index];F['lunes']=(day.index.dayofweek==0).astype(float);F['viernes']=(day.index.dayofweek==4).astype(float)
F['eficiencia_11h']=D.er.reindex(day.index)
F=F.join(D.tipo,how='inner').dropna()
Y=(F.tipo=='rango').astype(int);feats=[c for c in F.columns if c!='tipo']
print('días',len(F),'rango',Y.mean().round(2))
rows=[]
for f in feats:
  s=F[f]
  if s.nunique()<=2:
    p1=Y[s==1].mean();p0=Y[s==0].mean();rows.append((f,'sí vs no',round(p1*100),round(p0*100),int((s==1).sum())))
  else:
    q=pd.qcut(s,5,labels=False,duplicates='drop');pr_=Y.groupby(q).mean();rows.append((f,'quintil bajo vs alto',round(pr_.iloc[0]*100),round(pr_.iloc[-1]*100),len(s)//5))
print(pd.DataFrame(rows,columns=['rasgo','comparación','% rango A','% rango B','n A']).to_string(index=False))
# estabilidad por periodo de los 4 rasgos más fuertes
for f in ['eficiencia_11h','rango_mañana_z','gap_z','rango_ayer_z','vix_cambio5','dato_830','mañana_dentro_ayer']:
  out=[]
  for a,b in [('2015','2019'),('2020','2025')]:
    s=F.loc[a:b,f];y=Y.loc[a:b]
    if s.nunique()<=2:out.append(f'{y[s==1].mean()*100:.0f} vs {y[s==0].mean()*100:.0f}')
    else:q=pd.qcut(s,5,labels=False,duplicates='drop');pp=y.groupby(q).mean();out.append(f'{pp.iloc[0]*100:.0f} vs {pp.iloc[-1]*100:.0f}')
  print(f'{f:20s} 15-19: {out[0]:10s} 20-25: {out[1]}')
# logistic regression simple (numpy) train 15-19 test 20-25
Xs=F[feats].copy();Xs['vix_ayer']=np.log(Xs.vix_ayer)
for c in ['rango_ayer_z','gap_z','rango_mañana_z']:Xs[c]=np.log(Xs[c].clip(lower=0.05))
tr=Xs.index.year<2020;mu=Xs[tr].mean();sd=Xs[tr].std();Z=((Xs-mu)/sd).values;Z=np.c_[np.ones(len(Z)),Z]
w=np.zeros(Z.shape[1]);y=Y.values
for _ in range(3000):
  p=1/(1+np.exp(-Z[tr]@w));w-=0.1*(Z[tr].T@(p-y[tr])/tr.sum()+0.01*np.r_[0,w[1:]])
p=1/(1+np.exp(-Z@w))
def auc(s,y):
  o=np.argsort(s);r_=np.empty(len(s));r_[o]=np.arange(1,len(s)+1);n1=y.sum();n0=len(y)-n1;return (r_[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
te=~tr;print('AUC entrenamiento',round(auc(p[tr],y[tr]),3),'prueba 2020-25',round(auc(p[te],y[te]),3))
q=pd.qcut(p[te],5,labels=False);print('2020-25 % rango por quintil de probabilidad:',(pd.Series(y[te]).groupby(q).mean()*100).round(0).tolist())
print('pesos',dict(zip(['c']+feats,np.round(w,2))))
pd.to_pickle((F,p),'rasgos.pkl')
