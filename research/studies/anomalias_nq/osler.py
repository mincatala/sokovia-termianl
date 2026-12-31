import pandas as pd,numpy as np
x=pd.read_pickle('nq1m.pkl');x=x[x.index.dayofweek<5]
roll=set()
for y in range(2015,2026):
  for mo in (3,6,9,12):
    d=pd.Timestamp(y,mo,15);f=d+pd.Timedelta(days=(4-d.weekday())%7)
    for k in range(9):roll.add(f-pd.Timedelta(days=k))
d=x.index.tz_localize(None).normalize();x=x[~d.isin(list(roll))]
c=x.close.values;t=x.index;n=len(c)
# gaps in time: forbid horizon crossing big time gaps
tn=t.asi8//60_000_000_000
H=[10,30,60]
def fwd(h):
  j=np.minimum(np.arange(n)+h,n-1);ok=(tn[j]-tn)==h;return np.where(ok,np.log(c[j]/c),np.nan)
F={h:fwd(h) for h in H}
yr=t.year.values
def res(ev,dirn,name):
  out=[]
  for h in H:
    r=dirn*F[h][ev];m=np.isfinite(r);a=r[m&(yr[ev]<2020)];b=r[m&(yr[ev]>=2020)]
    out.append(f'{h}m {a.mean()*1e4:+5.2f}/{b.mean()*1e4:+5.2f}')
  return f'{name:28s} n {len(ev):6d} | '+' | '.join(out)
def grid(step,off):
  k=np.floor((c-off)/step);dk=np.diff(k,prepend=k[0]);ev=np.where((dk!=0)&(np.abs(dk)==1))[0];return ev,np.sign(dk[ev])
print('continuación tras cruzar (pb, 2015-19/2020-25)')
for s in (100,500,1000):
  for off,lab in ((0,'redondo'),(s/2,'control ½'),(s*0.37,'control 0,37')):
    ev,dr=grid(s,off);print(res(ev,dr,f'rejilla {s} {lab}'))
# prior RTH day high/low
x2=x.assign(m=t.hour*60+t.minute,d=t.tz_localize(None).normalize())
rth=x2[(x2.m>=570)&(x2.m<960)].groupby('d').agg(h=('high','max'),l=('low','min'))
ph=rth.h.shift().reindex(x2.d.values).values;pl=rth.l.shift().reindex(x2.d.values).values;rg=(ph-pl)
inr=((x2.m>=570)&(x2.m<960)).values
for lab,lvH,lvL in (('máx/mín previo',ph,pl),('control +0,3 rango',ph+0.3*rg,pl-0.3*rg)):
  up=(c>lvH)&(np.roll(c,1)<=np.roll(lvH,1))&inr;dn=(c<lvL)&(np.roll(c,1)>=np.roll(lvL,1))&inr
  # first cross of the day only
  dd=x2.d.values
  def first(mask):
    idx=np.where(mask)[0];s=pd.Series(idx,index=dd[idx]);return s.groupby(level=0).first().values
  eu,ed=first(up),first(dn);ev=np.concatenate([eu,ed]);dr=np.concatenate([np.ones(len(eu)),-np.ones(len(ed))])
  print(res(ev,dr,lab))
