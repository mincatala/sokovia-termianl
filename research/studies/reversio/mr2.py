import sys;sys.path.insert(0,'/tmp/res')
exec(open('/tmp/res/mr.py').read().split('# ---------- D1 on futures')[0])
# ---------- D2
def d2(f,rule):
  X=F[f];E=X['E'];mtm=np.r_[np.nan,E[1:]/E[:-1]-1];sig=pd.Series(mtm).rolling(20).std().shift().values
  z=np.r_[np.nan,X['O900'][1:]/E[:-1]-1]/sig
  lh=X['C58']/X['O900']-1;lhn=lh/pd.Series(np.abs(lh)).rolling(20).mean().shift().values
  pnl=np.zeros(n);tr=[]
  for d in range(21,n-1):
    sgn=0
    if rule=='R2a' and abs(z[d])>=1.5:sgn=-np.sign(z[d])
    if rule=='R2b' and abs(lhn[d])>=2:sgn=-np.sign(lhn[d])
    if sgn!=0 and not np.isnan(X['O585'][d+1]):
      r=sgn*(X['O585'][d+1]/E[d]-1)-CB-NF;pnl[d+1]+=r;tr.append((d,1,sgn,0))
  ptr=lambda d,k,s:s*(X['O585'][d+1]/E[d]-1)-CB-NF
  return pnl,tr,ptr
# ---------- D3
vix=pd.read_csv('/tmp/vx/VIXCLS.csv',index_col=0,parse_dates=True).iloc[:,0].dropna()
vy=vix.reindex(pd.date_range(vix.index[0],cal[-1])).ffill().shift(1).reindex(cal).values   # VIX of previous calendar day (last known)
vmed=vix.rolling(252).median().reindex(pd.date_range(vix.index[0],cal[-1])).ffill().shift(1).reindex(cal).values
calm=vy<vmed
def d3(f,rule):
  X=F[f];Cr=X['C'].values;Cm=X['C'].ffill(axis=1).values;Om=X['O'].values
  tw=np.nancumsum(Cr,axis=1)/np.maximum(np.cumsum(~np.isnan(Cr),axis=1),1)   # TWAP of available 1-min closes from 9:30
  i=lambda m:m-570
  dev=np.log(Cm[:,i(839)]/tw[:,i(839)]);band=pd.Series(np.abs(dev)).rolling(20).mean().shift().values
  pnl=np.zeros(n);tr=[]
  for d in range(21,n):
    cond=calm[d] if rule=='R3a' else (~calm[d])
    if np.isnan(band[d]) or np.isnan(vy[d]) or not cond or abs(dev[d])<=band[d]:continue
    s=-np.sign(dev[d]);en=Om[d,i(841)]
    if np.isnan(en):continue
    ex=X['E'][d]
    for m in range(841,958):
      if (s<0 and Cm[d,i(m)]<=tw[d,i(m)]) or (s>0 and Cm[d,i(m)]>=tw[d,i(m)]):
        o=Om[d,i(m+1)];ex=o if not np.isnan(o) else Cm[d,i(m)];break
    v=s*(ex/en-1)-CB
    if np.isnan(v):continue
    pnl[d]=v;tr.append((d,0,s,0))
  ser=pd.Series(pnl)
  def ptr(d,k,s):   # placebo: same side, same 14:01 entry, exit 15:59 if no cross (simplified: hold to TWAP rule on that day)
    en=Om[d,i(841)];ex=X['E'][d]
    if np.isnan(en):return np.nan
    for m in range(841,958):
      if (s<0 and Cm[d,i(m)]<=tw[d,i(m)]) or (s>0 and Cm[d,i(m)]>=tw[d,i(m)]):
        o=Om[d,i(m+1)];ex=o if not np.isnan(o) else Cm[d,i(m)];break
    return s*(ex/en-1)-CB
  return pnl,tr,ptr
OUT={}
spec0={'R2a':(d2,('2006','2015-12-31'),('2016','2026-12-31')),'R2b':(d2,('2006','2015-12-31'),('2016','2026-12-31')),
      'R3a':(d3,('2006','2014-12-31'),('2015','2026-12-31')),'R3b':(d3,('2006','2014-12-31'),('2015','2026-12-31'))}
spec={k:v for k,v in spec0.items() if k.startswith('R3')}
for rule,(fn,disc,conf) in spec.items():
  sers=[];res={}
  for f in ['NQ','ES']:
    s,t,p=fn(f,rule);sers.append(s)
    m=(cal>=conf[0])&(cal<=conf[1]);idx=np.where(m)[0][:-5];tc=[x for x in t if m[x[0]]]
    a,pp=placebo(tc,idx,p) if len(tc)>5 else (np.nan,1.0);res[f'bp_{f}']=round(a*1e4,1);res[f'p_{f}']=round(pp,4);res[f'n_{f}']=len(tc);res[f'SR_{f}']=round(sr(s[m]),2)
  ser=(sers[0]+sers[1])/2
  dm=(cal>=disc[0])&(cal<=disc[1]);cm=(cal>=conf[0])&(cal<=conf[1]);ci=np.where(cm)[0];h=len(ci)//2
  res.update(disc=round(sr(ser[dm]),2),conf=round(sr(ser[cm]),2),conf_h1=round(sr(ser[ci[:h]]),2),conf_h2=round(sr(ser[ci[h:]]),2),t_conf=round(nwt(ser[cm]),2))
  if rule.startswith('R3'):res['2015_22']=round(sr(ser[(cal>='2015')&(cal<='2022-12-31')]),2)
  res['placebo_p']=max(res['p_NQ'],res['p_ES']);OUT[rule]=dict(res=res,ser=ser);print(rule,res)
O2=pd.read_pickle('/tmp/mr/d23.pkl');O2.update(OUT);pd.to_pickle(O2,'/tmp/mr/d23.pkl')
