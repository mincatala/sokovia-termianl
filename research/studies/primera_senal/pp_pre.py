import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
D=pd.read_pickle('/tmp/ps2/pre_piv.pkl');P0=D['P'];early=D['early'];nyse=D['nyse']
def mkcal(insts,start,end):
  c=None
  for f in insts:
    s=set(P0[f]['Open'].index);c=s if c is None else c&s
  c=pd.DatetimeIndex(sorted(c));c=c[(c>=start)&(c<=end)&(~c.isin(early))]
  return c
def prevc(f,cal):
  ny=nyse[(nyse>=cal.min()-pd.Timedelta(days=10))&(nyse<=cal.max())]
  cl=pd.Series([P0[f]['_e'].get(d,np.nan) if d in early else P0[f]['_last'].get(d,np.nan) for d in ny],index=ny)
  return cl.shift().reindex(cal)
CHK=list(range(600,900,5))
def run(T,insts,cal,cost=1.8e-4,look=20,minobs=15,wick=0.4,k=1.0,short=True,idx=True,gapf=True,stop=None):
  P={f:{kk:P0[f][kk].reindex(cal).reindex(columns=range(570,960)) for kk in ['Open','High','Low','Close']} for f in set(insts)|{T}}
  OpB=P[T]['Open'].bfill(axis=1)               # next available print
  ExO=P[T]['Open'].ffill(axis=1)[959].fillna(P[T]['Close'].ffill(axis=1)[959])
  op=np.stack([P[f]['Open'][570].values for f in insts],1)
  c=np.stack([np.stack([P[f]['Close'][m-1].values for f in insts],1) for m in CHK],1)
  oT=P[T]['Open'][570].values;cT=np.stack([P[T]['Close'][m-1].values for m in CHK],1)
  ret=np.log(cT/oT[:,None]);band=pd.DataFrame(np.abs(ret)).rolling(look,min_periods=minobs).mean().shift().values*k
  prev=prevc(T,cal);gap=pd.Series(oT/prev.values-1,index=cal)
  sig=(ret>band)&((c>op[:,None,:]).all(2) if idx else True)&((gap.values[:,None]>=0) if gapf else True)
  j=sig.argmax(1);go=sig.any(1)
  enm=np.array([CHK[i]+1 for i in j]);en=OpB.values[np.arange(len(cal)),enm-570]
  exT=ExO.values
  rl=exT/en-1
  if stop is not None:
    Lo=P[T]['Low'].values;Oo=P[T]['Open'].values;rl=rl.copy()
    for d in np.where(go)[0]:
      lv=en[d]*(1-stop);seg=Lo[d,enm[d]-570:959-570]
      h=np.where(seg<=lv)[0]
      if len(h):
        oo=Oo[d,enm[d]-570+h[0]];px=min(lv,oo) if not np.isnan(oo) else lv
        rl[d]=px/en[d]-1-0.5e-4
  lng=np.where(go,rl-cost,0.0)
  H=P[T]['High'].loc[:,570:629].max(1);L=P[T]['Low'].loc[:,570:629].min(1);C1=P[T]['Close'][629];n=P[T]['Close'].loc[:,570:629].notna().sum(1)
  med=gap.abs().dropna().rolling(look).median().reindex(cal).ffill().shift()
  ent=P[T]['Open'][631];sal=P[T]['Open'][690]
  hs=(gap>med)&((H-np.maximum(P[T]['Open'][570],C1))>wick*(H-L))&(n==60)&ent.notna()&sal.notna()
  rs=(1-sal/ent)-cost
  if not short:hs=hs&False
  useS=hs.values&((~go)|(j>=7))
  r=pd.Series(np.where(useS,rs.values,lng),index=cal).fillna(0)
  side=pd.Series(np.where(useS,-1,np.where(go,1,0)),index=cal)
  return r,side,pd.Series(np.where(useS,rs.values,np.where(go,rl,np.nan)),index=cal)
def stats(r,side):
  t=r[side!=0];n=len(t)
  if n<5:return dict(n=n)
  sr=np.sqrt(252)*r.mean()/r.std()
  x=r.values-r.mean();T_=len(x);g=x@x/T_
  for L in range(1,6):g+=2*(1-L/6)*(x[L:]@x[:-L])/T_
  nw=r.mean()/np.sqrt(g/T_)
  e=(1+r).cumprod();dd=(e/e.cummax()-1).min()
  return dict(n=n,win=round((t>0).mean()*100,1),avg_bp=round(t.mean()*1e4,1),sr=round(sr,2),t=round(nw,2),cagr=round((e.iloc[-1]**(252/len(r))-1)*100,2),dd=round(dd*100,1),pf=round(t[t>0].sum()/-t[t<0].sum(),2))
if __name__=='__main__':
  out={}
  c4=mkcal(['NQ','ES','YM','RTY'],pd.Timestamp('2017-07-10'),pd.Timestamp('2026-05-01'))
  c3=mkcal(['NQ','ES','YM'],pd.Timestamp('2006-01-05'),pd.Timestamp('2026-05-01'))
  r4,s4,_=run('NQ',['NQ','ES','YM','RTY'],c4)
  r3,s3,_=run('NQ',['NQ','ES','YM'],c3)
  for nm,(r,s) in {'4 índexs':(r4,s4),'3 índexs':(r3,s3)}.items():
    for a,b in [('2006-01-01','2012-12-31'),('2013-01-01','2019-05-03'),('2006-01-01','2019-05-03'),('2017-07-01','2019-05-03'),('2019-05-06','2026-05-01'),('2019-05-06','2022-12-31'),('2023-01-01','2026-05-01')]:
      rr=r[a:b];ss=s[a:b]
      if len(rr)>100:print(nm,a[:7],b[:7],len(rr),stats(rr,ss))
  pd.to_pickle({'r4':r4,'s4':s4,'r3':r3,'s3':s3},'/tmp/ps2/pre_res.pkl')
  # compare with author's antiguo
  a=pd.read_csv('/tmp/ctl/antiguo.csv',parse_dates=['fecha']).set_index('fecha')
  mine=s4['2017-07-01':'2019-05-03'];mine=mine[mine!=0]
  print('autor antiguo',len(a),'jo',len(mine),'dies comuns',len(a.index.intersection(mine.index)),'mateix costat',(a.lado.reindex(mine.index)==mine).sum())
  # MNQ in-sample check
  T=pd.read_pickle('/tmp/ps2/trades.pkl');rm,sm_=T['MNQ'];rm=rm-1.8e-4*(sm_!=0)
  x=r4.reindex(rm.index).fillna(0);print('corr NQ-full vs MNQ 2019-26',round(np.corrcoef(x,rm)[0,1],3),'dies amb operació iguals',((s4.reindex(rm.index).fillna(0)!=0)==(sm_!=0)).mean().round(3))
