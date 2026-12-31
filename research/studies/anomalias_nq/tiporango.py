import pandas as pd,numpy as np
x=pd.read_pickle('nq1m.pkl');x['d']=x.index.tz_localize(None).normalize();x['m']=x.index.hour*60+x.index.minute
roll=set()
for y in range(2015,2026):
  for mo in (3,6,9,12):
    d=pd.Timestamp(y,mo,15);f=d+pd.Timedelta(days=(4-d.weekday())%7)
    for k in range(9):roll.add(f-pd.Timedelta(days=k))
r=x[(x.m>=570)&(x.m<960)&~x.d.isin(list(roll))].copy();r['b']=(r.m-570)//5
B=r.groupby(['d','b']).agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'))
cnt=B.groupby(level=0).size();days=cnt[cnt>=76].index
CB=1.8e-4;rows=[];tr=[]
for d in days:
  b=B.loc[d];c=b.c.values;h=b.h.values;l=b.l.values;o=b.o.values[0]
  if len(c)<78:continue
  lab=abs(c[-1]-o)/(h.max()-l.min())
  k=18  # bars 0..17 = 9:30-11:00
  er=abs(c[k-1]-o)/(np.abs(np.diff(np.r_[o,c[:k]])).sum()+1e-9)
  ph,pl=h[:k].max(),l[:k].min();rg=ph-pl
  pc=pd.Series(c);e9=pc.ewm(span=9,adjust=False).mean().values;e21=pc.ewm(span=21,adjust=False).mean().values
  rows.append((d,lab,er))
  last=76  # 15:50-15:55 bar index 76 closes 15:55
  if er>=0.5:
    dirn=np.sign(c[k-1]-o);pos=0
    for i in range(k,last):
      if pos==0 and np.sign(e9[i]-e21[i])==dirn and dirn*(l[i]-e21[i] if dirn>0 else e21[i]-h[i])<=0 and dirn*(c[i]-e21[i])>0:
        pos=dirn;en=c[i]
      elif pos!=0 and np.sign(e9[i]-e21[i])!=pos:
        tr.append((d,'T',pos*(c[i]/en-1)-CB));pos=0
    if pos!=0:tr.append((d,'T',pos*(c[last]/en-1)-CB))
  if er<=0.25 and rg>0:
    pos=0
    for i in range(k,last):
      if pos==0:
        if c[i]>=pl+0.9*rg and c[i]<=ph+0.25*rg:pos,en=-1,c[i]
        elif c[i]<=pl+0.1*rg and c[i]>=pl-0.25*rg:pos,en=1,c[i]
      else:
        mid=pl+0.5*rg
        if (pos==-1 and (c[i]<=mid or c[i]>ph+0.25*rg)) or (pos==1 and (c[i]>=mid or c[i]<pl-0.25*rg)):
          tr.append((d,'R',pos*(c[i]/en-1)-CB));pos=0
    if pos!=0:tr.append((d,'R',pos*(c[last]/en-1)-CB))
D=pd.DataFrame(rows,columns=['d','lab','er']).set_index('d');T=pd.DataFrame(tr,columns=['d','s','r'])
D['tipo']=np.select([D.lab>=0.6,D.lab<=0.3],['tendencia','rango'],'mixto')
D['pred']=np.select([D.er>=0.5,D.er<=0.25],['tendencia','rango'],'—')
print('frecuencia real:',D.tipo.value_counts(normalize=True).round(2).to_dict())
print(pd.crosstab(D.pred,D.tipo,normalize='index').round(2))
for s in 'TR':
  t=T[T.s==s].set_index('d').r;a=t[t.index.year<2020];b=t[t.index.year>=2020]
  print(s,'ops',len(t),f'{a.mean()*1e4:+.1f}/{b.mean()*1e4:+.1f} pb aciertos {100*(a>0).mean():.0f}/{100*(b>0).mean():.0f}%','total pb/año',round(t.groupby(t.index.year).sum().mean()*1e4))
T.to_pickle('tr_tiporango.pkl');D.to_pickle('D_tiporango.pkl')
