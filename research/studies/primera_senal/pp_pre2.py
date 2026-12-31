import sys;sys.path.insert(0,'/tmp/res')
from pp_pre import *
R=pd.read_pickle('/tmp/ps2/pre_res.pkl');r3,s3=R['r3'],R['s3']
sh=lambda r:np.sqrt(252)*r.mean()/r.std() if r.std()>0 else 0
print('any  n  win  bp  SR(3idx) | long n SR | short n SR')
c3=r3.index
rl,sl,_=run('NQ',['NQ','ES','YM'],c3,short=False)
g,sg,_=run('NQ',['NQ','ES','YM'],c3,cost=0)
rs1,ss1,_=run('NQ',['NQ','ES','YM'],c3,stop=0.01)
rows=[]
for y in range(2006,2027):
  q=str(y);t=r3[q][s3[q]!=0];tl=rl[q][sl[q]!=0]
  rows.append(dict(any=y,n=len(t),win=round((t>0).mean()*100),bp=round(t.mean()*1e4,1),sr=round(sh(r3[q]),2),sr_brut=round(sh(g[q]),2),sr_stop=round(sh(rs1[q]),2),n_long=len(tl),sr_long=round(sh(rl[q]),2),n_short=int((s3[q]==-1).sum())))
Y=pd.DataFrame(rows).set_index('any');print(Y.to_string())
for a,b in [('2006','2019-05-03'),('2019-05-06','2026')]:
  print(a,b,'net',round(sh(r3[a:b]),2),'gross',round(sh(g[a:b]),2),'stop1%',round(sh(rs1[a:b]),2),'long only',round(sh(rl[a:b]),2),'short only',round(sh((r3-rl.where(s3!=-1,0)).where(s3==-1,0)[a:b]),2))
pd.to_pickle({'Y':Y,'rl':rl,'g':g,'rs1':rs1},'/tmp/ps2/pre_res2.pkl')
