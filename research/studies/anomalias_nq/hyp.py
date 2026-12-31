import pandas as pd,numpy as np,json,sys
sys.path.insert(0,'/tmp/imp')
from statistics import NormalDist
N01=NormalDist()
x=pd.read_pickle('nq1m.pkl');x['d']=x.index.tz_localize(None).normalize();x['m']=x.index.hour*60+x.index.minute
CB=1.8e-4
# roll windows
def third_fri(y,mo):
  d=pd.Timestamp(y,mo,15);return d+pd.Timedelta(days=(4-d.weekday())%7)
roll=set()
for y in range(2015,2026):
  for mo in (3,6,9,12):
    f=third_fri(y,mo)
    for k in range(0,9):roll.add(f-pd.Timedelta(days=k))
rth=x[(x.m>=570)&(x.m<960)]
g=rth.groupby('d');cnt=g.size();days=cnt[cnt>=380].index
P=rth.pivot_table(index='d',columns='m',values='close').reindex(days)
Op=rth.pivot_table(index='d',columns='m',values='open').reindex(days)
O=Op[570];C=P[959];prevC=C.shift()
ok=pd.Series(~days.isin(list(roll)),index=days)
# also previous day must be consecutive trading day in set
nt=lambda r:r.where(ok,np.nan)
res={}
# H1
r1=(prevC.notna())&ok;sig=np.sign(P[929]/prevC-1);h1=(sig*(C/P[929]-1)-CB).where(r1).fillna(0)
res['H1']=h1
# H2 overnight
h2=(O/prevC-1-CB).where(ok&prevC.notna()).fillna(0);res['H2']=h2
# H4 gap fade
gap=O/prevC-1;sd=gap.where(ok).rolling(60,min_periods=40).std().shift()
cond=(gap.abs()>sd)&ok;h4=(-np.sign(gap)*(P[599]/Op[571]-1)-CB).where(cond).fillna(0);res['H4']=h4
# H7 TOM close-to-close
dd=pd.Series(days,index=days);ym=dd.dt.to_period('M');first=dd.groupby(ym).rank(method='first');last=dd.groupby(ym).rank(method='first',ascending=False)
tom=(first<=3)|(last==1);cc=(C/prevC-1);h7=(cc-CB).where(tom&ok).fillna(0);res['H7']=h7
# H3 Europe noise area 03:00-09:29
eu=x[(x.m>=180)&(x.m<570)];ce=eu.groupby('d').size();ed=ce[ce>=370].index
EP=eu.pivot_table(index='d',columns='m',values='close').reindex(ed);EO=eu.pivot_table(index='d',columns='m',values='open').reindex(ed)
eu=eu.assign(pv=(eu.high+eu.low+eu.close)/3*eu.volume)
EV=(eu.pivot_table(index='d',columns='m',values='pv').reindex(ed).fillna(0).cumsum(axis=1)/eu.pivot_table(index='d',columns='m',values='volume').reindex(ed).fillna(0).cumsum(axis=1))
eo=EO[180];ec=EP[569]
# "prev close" of the session: previous day's 15:59 RTH close (gap reference)
pc=C.reindex(ed).shift().where(lambda s:s.notna())
dvol=C.pct_change().rolling(20).std().shift().reindex(ed)
w=(0.01/dvol).clip(upper=1)
sc={m:(EP[m-1]/eo-1).abs().rolling(14).mean().shift() for m in range(210,570,30)}
out=pd.Series(0.0,index=ed)
for d in ed:
  if not np.isfinite(w[d]) or not np.isfinite(pc[d]) or not np.isfinite(sc[210][d]) or d in roll:continue
  pos=0;r=0
  for m in range(210,570,30):
    c_,v_,p_=EP[m-1][d],EV[m-1][d],EO.get(m,pd.Series(dtype=float)).get(d,np.nan) if m in EO else np.nan
    if not np.isfinite(c_+v_+p_):continue
    u=max(eo[d],pc[d])*(1+sc[m][d]);lo=min(eo[d],pc[d])*(1-sc[m][d])
    if pos==1 and c_<=v_:r+=(p_/en-1)-CB;pos=0
    elif pos==-1 and c_>=v_:r+=-(p_/en-1)-CB;pos=0
    if pos==0:
      if c_>v_ and c_>u:pos,en=1,p_
      elif c_<v_ and c_<lo:pos,en=-1,p_
  if pos:r+=pos*(ec[d]/en-1)-CB
  out[d]=w[d]*r
res['H3']=out
# H5 & H6 on RTH noise area daily (existing engine trades, HL cost)
import var
T=pd.read_pickle('/tmp/fp/T.pkl');A=var.A
def dr(t,peso):
  lev=np.where(t.lado==1,2,1)
  r=peso*lev*(t.lado*(t.salida/t.entrada-1)-CB);return pd.Series(np.asarray(r),index=t.fecha).groupby(level=0).sum().reindex(A.index,fill_value=0)
base=dr(T,T.peso.values)
Xc=A.X.copy();ch=Xc.diff();up=ch.clip(lower=0).rolling(5).mean();dn=(-ch.clip(upper=0)).rolling(5).mean();rsi=(100-100/(1+up/dn)).shift()
f5=np.where(rsi.reindex(T.fecha).values>70,.5,1.0);h5=dr(T,T.peso.values*f5)
s14=Xc.pct_change().rolling(14).std().shift();w6=(0.02/s14).clip(upper=4).reindex(T.fecha).values/2  # /2 so long target ~ same scale (lev 2 applied)
h6=dr(T,w6)
res['H5']=h5;res['H6']=h6;res['NA_base']=base
pd.to_pickle((res,rsi),'res.pkl')
def nw(v,L=5):
  v=np.asarray(v);m=v.mean();u=v-m;n=len(v);s=u@u/n
  for l in range(1,L+1):s+=2*(1-l/(L+1))*(u[l:]@u[:-l])/n
  return m/np.sqrt(s/n)
sh=lambda r:np.sqrt(252)*r.mean()/r.std() if r.std()>0 else 0
rows=[]
for k,r in res.items():
  r=r[r.index>=pd.Timestamp('2015-03-01')];a=r[:'2021'];b=r['2022':]
  t=nw(r);p=2*(1-N01.cdf(abs(t)));act=(r!=0).mean()
  rows.append((k,round(act*100),round(sh(a),2),round(sh(b),2),round(nw(b),2),round(t,2),p,round(100*((1+r).prod()**(252/len(r))-1),2)))
D=pd.DataFrame(rows,columns=['h','% días','SR 15-21','SR 22-25','t 22-25','t total','p','anual %'])
fam=D[D.h.isin(['H1','H2','H3','H4','H7'])].copy()
# Holm over 7 (H5,H6 compare vs base: test difference)
print(D.to_string(index=False))
# H5/H6 difference vs base: bootstrap
rng=np.random.default_rng(0)
for k in ['H5','H6']:
  a=base.values;b=res[k].values;m=len(a);dd=[]
  for _ in range(2000):
    ids=((rng.integers(m,size=m//5+1)[:,None]+np.arange(5)).ravel()[:m])%m;dd.append(sh(pd.Series(b[ids]))-sh(pd.Series(a[ids])))
  print(k,'ΔSR',round(sh(res[k])-sh(base),2),'P(>0)',round((np.array(dd)>0).mean(),3),'Δ15-21',round(sh(res[k][:'2021'])-sh(base[:'2021']),2),'Δ22-25',round(sh(res[k]['2022':])-sh(base['2022':]),2))
D.to_csv('hyp.csv',index=False)
