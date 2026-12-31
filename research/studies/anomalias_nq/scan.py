import pandas as pd,numpy as np
x=pd.read_pickle('nq1m.pkl');x['d']=x.index.tz_localize(None).normalize();x['m']=x.index.hour*60+x.index.minute
roll=set()
for y in range(2015,2026):
  for mo in (3,6,9,12):
    d=pd.Timestamp(y,mo,15);f=d+pd.Timedelta(days=(4-d.weekday())%7)
    for k in range(9):roll.add(f-pd.Timedelta(days=k))
rth=x[(x.m>=570)&(x.m<960)];cnt=rth.groupby('d').size();days=cnt[cnt>=380].index
P=rth.pivot_table(index='d',columns='m',values='close').reindex(days).ffill(axis=1)
O=rth[rth.m==570].set_index('d').open.reindex(days)
C=P[959];pc=C.shift()
cuts=[570]+list(range(600,961,30))  # 9:30,10:00..16:00
lv=[O]+[P[m-1] for m in cuts[1:]]
R=pd.DataFrame({f'{cuts[i]//60}:{cuts[i]%60:02d}':np.log(lv[i+1]/lv[i]) for i in range(len(lv)-1)},index=days)
R.insert(0,'ON',np.log(O/pc))
ok=~days.isin(list(roll));R=R[ok].dropna()
vol=R.abs().sum(axis=1).rolling(20).mean().shift()
def ic(a,b):return np.corrcoef(a,b)[0,1]
cols=list(R.columns);out=[]
# predictor: each interval and cumulative-to-t ; target: next interval and rest of day
for i in range(len(cols)-1):
  cum=R[cols[:i+1]].sum(axis=1);rest=R[cols[i+1:]].sum(axis=1);nxt=R[cols[i+1]]
  for nm,p in [('int',R[cols[i]]),('cum',cum)]:
    for tn,t in [('next',nxt),('rest',rest),('last30',R[cols[-1]])]:
      row=dict(pred=f'{nm}:{cols[i]}',tgt=tn)
      for per,(a,z) in {'D15-18':('2015','2018'),'C19-25':('2019','2025'),'L23-25':('2023','2025')}.items():
        s=slice(a,z);row[per]=round(ic(p[s],t[s])*100,1)
      for q,lab in [(0,'lowvol'),(2,'hivol')]:
        tq=pd.qcut(vol,3,labels=False)==q;row[lab]=round(ic(p[tq],t[tq])*100,1)
      out.append(row)
D=pd.DataFrame(out);D['stable']=(np.sign(D['D15-18'])==np.sign(D['C19-25']))&(np.sign(D['C19-25'])==np.sign(D['L23-25']))&(D['C19-25'].abs()>=3)
pd.set_option('display.width',200);print(D[D.stable].to_string(index=False));print('n tests',len(D),'stable',D.stable.sum(),'days',len(R))
D.to_csv('scan.csv',index=False);R.to_pickle('R30.pkl')
