import pandas as pd,numpy as np
exec(open('osler.py').read().split("print('continuación")[0])
mm=(t.hour*60+t.minute).values;dd=t.tz_localize(None).normalize()
v=x.volume.values.astype(float);rg=(x.high-x.low).values/c
df=pd.DataFrame({'v':v,'rg':rg,'m':mm},index=t)
# typical by minute-of-day over previous 20 sessions (approx: rolling over same minute)
g=df.groupby('m')
vn=g.v.transform(lambda s:s.rolling(20,min_periods=10).median().shift()).values
rn=g.rg.transform(lambda s:s.rolling(20,min_periods=10).median().shift()).values
j30=np.maximum(np.arange(n)-30,0);ok30=(tn-tn[j30])==30;tr=np.where(ok30,np.log(c/c[j30]),np.nan)
hv=v>3*vn;small=rg<0.8*rn;big=rg>=1*rn
inr=(mm>=570)&(mm<930)
y=t.year.values
for lab,mask in {'absorción (vol alto, rango pequeño)':hv&small,'control (vol alto, rango normal/grande)':hv&big}.items():
  for sess,sm in {'RTH':inr,'fuera de RTH':~((mm>=570)&(mm<960))}.items():
    ev=np.where(mask&sm&np.isfinite(tr)&(np.abs(tr)>0))[0]
    s=pd.Series(ev,index=dd[ev]).groupby(level=0).first().values  # 1 por día
    dr=-np.sign(tr[s])
    out=[]
    for h in (30,60):
      r=dr*F[h][s];m=np.isfinite(r);a=r[m&(y[s]<2020)];b=r[m&(y[s]>=2020)]
      out.append(f'{h}m {a.mean()*1e4:+5.1f}/{b.mean()*1e4:+5.1f} pb ({100*(a>0).mean():.0f}/{100*(b>0).mean():.0f}%)')
    print(f'{lab:40s} {sess:12s} n {len(s):4d} | '+' | '.join(out))
