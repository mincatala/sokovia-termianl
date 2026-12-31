import pandas as pd,numpy as np
x=pd.read_pickle('nq1m.pkl');x['d']=x.index.tz_localize(None).normalize();x['m']=x.index.hour*60+x.index.minute
roll=set()
for y in range(2015,2026):
  for mo in (3,6,9,12):
    d=pd.Timestamp(y,mo,15);f=d+pd.Timedelta(days=(4-d.weekday())%7)
    for k in range(9):roll.add(f-pd.Timedelta(days=k))
r=x[(x.m>=570)&(x.m<960)&~x.d.isin(list(roll))]
cnt=r.groupby('d').size();days=cnt[cnt>=380].index
C=r.pivot_table(index='d',columns='m',values='close').reindex(days).ffill(axis=1)
Vv=r.pivot_table(index='d',columns='m',values='volume').reindex(days).fillna(0)
O=r[r.m==570].groupby('d').open.first().reindex(days)
L=np.log(C);m15=L-L.shift(15,axis=1);v15=Vv.T.rolling(15).sum().T
nm=m15.abs().rolling(20,min_periods=10).mean().shift();nv=v15.rolling(20,min_periods=10).mean().shift()
z=m15/nm;vr=v15/nv
CB=1.8e-4;yrs=pd.Series(days.year,index=days)
def evt(cond,sgn,lab):
  rows=[]
  cols=[m for m in C.columns if 585<=m<=899]
  cc=cond[cols]
  first=cc.idxmax(axis=1)[cc.any(axis=1)]
  for d,m in first.items():
    for h in (30,60):
      e=m+1;x_=min(e+h,959)
      rows.append((d,h,sgn*(C.at[d,x_]/C.at[d,e]-1)-CB))
  R=pd.DataFrame(rows,columns=['d','h','r']);out=[]
  for h in (30,60):
    s=R[R.h==h].set_index('d').r;a=s[s.index.year<2020];b=s[s.index.year>=2020]
    out.append(f'{h}m {a.mean()*1e4:+5.1f}/{b.mean()*1e4:+5.1f} pb ({100*(a>0).mean():.0f}/{100*(b>0).mean():.0f}%)')
  print(f'{lab:44s} n {len(first):4d} | '+' | '.join(out))
print('neto, 2015-19 / 2020-25')
evt((z<=-2.5)&(vr>=2),1,'I1 pánico: caída fuerte + volumen → comprar')
evt((z<=-2.5)&(vr<1.2),1,'   control: caída fuerte sin volumen → comprar')
evt((z>=2.5)&(vr>=2),1,'I2 euforia: subida fuerte + volumen → comprar')
evt((z>=2.5)&(vr>=2),-1,'   euforia → vender')
evt((z>=2.5)&(vr<1.2),1,'   control: subida sin volumen → comprar')
o5=np.log(C[574]/O);no=o5.abs().rolling(20,min_periods=10).mean().shift();zo=o5/no
for th in (2,):
  s=(-np.sign(o5)*(C[599]/C[574]-1)-CB)[zo.abs()>=th];a=s[s.index.year<2020];b=s[s.index.year>=2020]
  print(f'I3 apertura 9:30-9:35 ≥2× → contraria a 10:00   n {len(s)} {a.mean()*1e4:+.1f}/{b.mean()*1e4:+.1f} pb ({100*(a>0).mean():.0f}/{100*(b>0).mean():.0f}%)')
pd.to_pickle((z,vr,C),'iemo.pkl')
