import pandas as pd,numpy as np,itertools
M=pd.read_pickle('/tmp/ps2/gridM.pkl');base=(20,0.4,1.0,900,959)
sh=lambda r:np.sqrt(252)*r.mean()/r.std() if r.std()>0 else 0
# walk-forward: for each year Y from 2021, choose config with best SR on [Y-2,Y-1] (rolling 2y) and on expanding; apply to Y
out={'roll2':[],'exp':[]};chosen=[]
for Y in range(2021,2027):
  tr2=M.loc[str(Y-2):str(Y-1)];tre=M.loc[:str(Y-1)];te=M.loc[str(Y)]
  c2=tr2.apply(sh).idxmax();ce=tre.apply(sh).idxmax()
  out['roll2'].append(te[c2]);out['exp'].append(te[ce]);chosen.append((Y,c2,ce))
wf2=pd.concat(out['roll2']);wfe=pd.concat(out['exp']);fx=M[base].loc['2021':]
print('Walk-forward 2021-26: fija SR',round(sh(fx),2),'| WF 2 años',round(sh(wf2),2),'| WF expansiva',round(sh(wfe),2))
for y,c2,ce in chosen:print(y,'2a',c2,'exp',ce)
yr=pd.DataFrame({'fija':fx,'wf2':wf2,'wfe':wfe});print((yr.groupby(yr.index.year).apply(lambda d:d.apply(sh))).round(2))
pd.to_pickle(yr,'/tmp/ps2/wf.pkl')
# PBO via CSCV
S=10;n=len(M);blk=np.array_split(np.arange(n),S);logits=[];deg=[]
for comb in itertools.combinations(range(S),S//2):
  IS=np.concatenate([blk[i] for i in comb]);OS=np.concatenate([blk[i] for i in range(S) if i not in comb])
  si=M.iloc[IS].apply(sh);so=M.iloc[OS].apply(sh);best=si.idxmax()
  rk=(so.rank()[best])/(len(so)+1);logits.append(np.log(rk/(1-rk)));deg.append((si[best],so[best]))
logits=np.array(logits);deg=np.array(deg)
print('PBO',round((logits<=0).mean(),3),'| SR IS del mejor medio',round(deg[:,0].mean(),2),'-> OOS',round(deg[:,1].mean(),2),'| OOS de la mejor <0:',round((deg[:,1]<0).mean(),3),'| combos',len(logits))
pd.to_pickle((logits,deg),'/tmp/ps2/pbo.pkl')
print('base rank en la graella total',int(M.apply(sh).rank(ascending=False)[base]),'de 270; SR',round(sh(M[base]),2))
