import json,pandas as pd,numpy as np
x=pd.DataFrame(json.load(open('15m.json')));x['t']=pd.to_datetime(x.t,unit='ms',utc=True).dt.tz_convert('America/New_York')
for c in 'ohlcv':x[c]=x[c].astype(float)
x=x.sort_values('t');x['d']=x.t.dt.tz_localize(None).dt.normalize();x['m']=x.t.dt.hour*60+x.t.dt.minute-570
r=x[(x.m>=0)&(x.m<390)]
hol=pd.to_datetime(['2026-11-26','2026-12-25']);short=pd.to_datetime(['2026-11-27','2026-12-24'])
cnt=r.groupby('d').size();days=[d for d in cnt.index if cnt[d]==26 and d.weekday()<5 and d not in hol and d not in short]
r=r[r.d.isin(days)]
C=r.pivot(index='d',columns='m',values='c');O=r.pivot(index='d',columns='m',values='o')
r=r.assign(pv=(r.h+r.l+r.c)/3*r.v);VW=r.pivot(index='d',columns='m',values='pv').cumsum(axis=1)/r.pivot(index='d',columns='m',values='v').cumsum(axis=1)
op=O[0];cl=C[375];prev=cl.shift()
dd=pd.DataFrame(json.load(open('1d.json')));dd['t']=pd.to_datetime(dd.t,unit='ms');dc=dd.set_index('t').c.astype(float)
vol=dc.pct_change().rolling(20).std().shift()  # known before the day
w=(0.01/vol).clip(upper=1).reindex(C.index,method='ffill')
cp=list(range(30,390,30))
cpc={m:C[m-15] for m in cp};cpv={m:VW[m-15] for m in cp}
sc={m:(cpc[m]/op-1).abs().rolling(14).mean().shift() for m in cp}
log=[];CB=1.8e-4
for d in C.index:
  if not np.isfinite(sc[30][d]) or not np.isfinite(prev[d]) or not np.isfinite(w[d]):continue
  pos=0
  for m in cp:
    c_,v_=cpc[m][d],cpv[m][d];u=max(op[d],prev[d])*(1+sc[m][d]);lo=min(op[d],prev[d])*(1-sc[m][d]);px=O[m][d] if m<390 and m in O else None
    if pos==1 and c_<=v_:log.append((d,1,ti,en,m,px,w[d]));pos=0
    elif pos==-1 and c_>=v_:log.append((d,-1,ti,en,m,px,w[d]));pos=0
    if pos==0:
      if c_>v_ and c_>u:pos,ti,en=1,m,px
      elif c_<v_ and c_<lo:pos,ti,en=-1,m,px
  if pos:log.append((d,pos,ti,en,390,cl[d],w[d]))
T=pd.DataFrame(log,columns=['dia','lado','min_in','entrada','min_out','salida','w'])
hm=lambda m:f'{(570+m)//60}:{(570+m)%60:02d}'
T['hora_in']=T.min_in.map(hm);T['hora_out']=T.min_out.map(lambda m:'15:59' if m==390 else hm(m))
T['lev']=np.where(T.lado==1,2,1)*T.w;T['bp']=T.lado*(T.salida/T.entrada-1)*1e4
T['neto_%']=T.lev*(T.bp-1.8)/100
eq=1000;rows=[]
for d in sorted(set(T.dia)|set(C.index[C.index>=T.dia.min()])):
  day=eq;t=T[T.dia==d]
  for _,row in t.iterrows():pnl=day*row['neto_%']/100;eq+=pnl
  rows.append((d,eq))
E=pd.Series(dict(rows))
print('sesiones usadas',len(C),'primera operable',T.dia.min().date(),'última',C.index.max().date())
print(T[['dia','lado','hora_in','entrada','hora_out','salida','lev','bp','neto_%']].round(2).to_string(index=False))
print('capital final',round(eq,2),'ops',len(T),'acierto',round((T.bp>1.8).mean()*100,1))
ret=E.pct_change().fillna(E.iloc[0]/1000-1);print('Sharpe(anual, ojo muestra corta)',round(np.sqrt(252)*ret.mean()/ret.std(),2),'DD',round(100*(E/E.cummax()-1).min(),2))
mk=(cl[E.index[-1]]/cl[E.index[0]]-1)*100 if E.index[0] in cl else None;print('XYZ100 mismo periodo %',round((cl.loc[E.index[-1]]/prev.loc[E.index[0]]-1)*100,2))
T.to_csv('trades_hl.csv',index=False);E.to_csv('eq_hl.csv');pd.to_pickle((x,C,O,VW,sc,op,prev,cpc,cpv),'mats.pkl')
