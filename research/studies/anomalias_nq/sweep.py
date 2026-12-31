import pandas as pd,numpy as np
exec(open('osler.py').read().split("print('continuación")[0])
x2=x.assign(m=t.hour*60+t.minute,d=t.tz_localize(None).normalize())
rth=x2[(x2.m>=570)&(x2.m<960)].groupby('d').agg(h=('high','max'),l=('low','min'))
ph=rth.h.shift().reindex(x2.d.values).values;pl=rth.l.shift().reindex(x2.d.values).values;rg=ph-pl
mm=x2.m.values;inr=(mm>=570)&(mm<930);dd=x2.d.values
def sweep(lvH,lvL,W=15):
  rows=[]
  for side,lv,sgn in (('H',lvH,1),('L',lvL,-1)):
    cross=(sgn*(c-lv)>0)&(sgn*(np.roll(c,1)-np.roll(lv,1))<=0)&inr
    idx=np.where(cross)[0];s=pd.Series(idx,index=dd[idx]).groupby(level=0).first().values
    for i in s:
      seg=c[i+1:i+1+W];back=np.where(sgn*(seg-lv[i])<0)[0]
      if len(back)==0 or (tn[i+W]-tn[i])!=W:continue
      j=i+1+back[0];ext=sgn*(c[i:j].max()-lv[i]) if sgn==1 else (lv[i]-c[i:j].min())
      rows.append((t[j],-sgn,j,ext/rg[i]))
  return rows
for lab,(H_,L_) in {'máx/mín previo':(ph,pl),'control +0,3 rango':(ph+0.3*rg,pl-0.3*rg)}.items():
  R=sweep(H_,L_);
  if not R:continue
  ts,dr,j,ext=map(np.array,zip(*R));y=pd.DatetimeIndex(ts).year
  for h in (30,60):
    r=dr*F[h][j];m=np.isfinite(r)
    a=r[m&(y<2020)];b=r[m&(y>=2020)]
    print(f'{lab:20s} n {m.sum():4d} {h}m 15-19 {a.mean()*1e4:+5.1f} pb ({len(a)}, {100*(a>0).mean():.0f}%) 20-25 {b.mean()*1e4:+5.1f} pb ({len(b)}, {100*(b>0).mean():.0f}%) neto {((r[m]-1.8e-4).mean())*1e4:+.1f}')
  # by penetration size
  if lab.startswith('máx'):
    r=dr*F[60][j];q=pd.qcut(ext,3,labels=['poca','media','mucha'])
    print(pd.DataFrame({'r':r*1e4,'q':q,'p':np.where(y<2020,'15-19','20-25')}).dropna().groupby(['q','p'],observed=True).r.agg(['mean','count']).round(1).unstack().to_string())
