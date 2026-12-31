import pandas as pd,numpy as np
x=pd.read_pickle('nq1m.pkl');x['d']=x.index.tz_localize(None).normalize();x['m']=x.index.hour*60+x.index.minute
x=x[x.index.dayofweek<5]
def piv(col,lo,hi):s=x[(x.m>=lo)&(x.m<hi)];return s.pivot_table(index='d',columns='m',values=col)
V=piv('volume',480,960);C=piv('close',480,960);O=piv('open',480,960)
def ev(t0,pre_lo,pre_hi):
  base=V.loc[:,pre_lo:pre_hi].median(axis=1);spike=V.loc[:,t0:t0+4].sum(axis=1)/5
  return spike/base
out={}
# 8:30 events
r830=ev(510,480,509);px=C[509]  # close 8:29
for nm,m in [('a830',515),('a900',539),('a929',569),('a1000',599),('a1030',629),('a1200',719),('a1559',959)]:out[nm]=C[m]
D=pd.DataFrame(out);D['p829']=px;D['spk']=r830
D['o930']=O[570]
# FOMC 14:00
r14=ev(840,780,839);D['spk14']=r14;D['p1359']=C[839];D['p1405']=C[844];D['p1430']=C[869];D['p1500']=C[899];D['p1559b']=C[959]
D.to_pickle('news.pkl')
print(D.spk.describe().round(1));print((D.spk>4).sum(),(D.spk14>6).sum())
print(D[D.spk14>6].index.strftime('%Y-%m-%d').tolist()[:30])
