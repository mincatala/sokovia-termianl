import pandas as pd, numpy as np, re, sys
from scipy.stats import norm
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polywxmaker as P
MK=sys.argv[1] if len(sys.argv)>1 else 'pm_wx_test_markets'; TR=sys.argv[2] if len(sys.argv)>2 else 'pm_wx_test_trades'
M,T=P.panel(MK,TR)
M['bucket']=[s[len(e)+1:] for s,e in zip(M.slug,M.event)]
def parse(b):
    unit='f' if 'f' in b else 'c'; b2=b.replace('neg-','-')
    for pat,f in [(r'^(-?\d+)(?:f|c)?-(-?\d+)f$',lambda m:(int(m[1]),int(m[2]))),(r'^(-?\d+)(c|f)orhigher$',lambda m:(int(m[1]),np.inf)),
                  (r'^(-?\d+)(c|f)orbelow$',lambda m:(-np.inf,int(m[1]))),(r'^(-?\d+)(c|f)$',lambda m:(int(m[1]),int(m[1])))]:
        m=re.match(pat,b2)
        if m: lo,hi=f(m); return unit,lo,hi
    return None
pp=M.bucket.map(parse); M=M[pp.notna()].copy(); pp=pp[pp.notna()]
M['unit']=[p[0] for p in pp]; M['lo']=[p[1] for p in pp]; M['hi']=[p[2] for p in pp]
# realized value interval per event = winning bucket
W=M[M.p0==1.0].groupby('event').agg(rlo=('lo','first'),rhi=('hi','first'),nwin=('lo','size'))
M=M.join(W,on='event'); print('events',M.event.nunique(),'with one winner',(W.nwin==1).sum())
E=pd.read_parquet('/tmp/sokodb/hist/ecmwf_pts.parquet'); E['run']=pd.to_datetime(E.run).dt.tz_localize('UTC')
E['wend']=E.run+pd.to_timedelta(E.step,unit='h'); E['wmid']=E.wend-pd.Timedelta(hours=1.5)
# per event: local day window in UTC
ev=M.groupby('event').agg(city=('city','first'),kind=('kind','first'),day=('day','first'),dayend=('dayend','first'),unit=('unit','first'),rlo=('rlo','first'),rhi=('rhi','first')).reset_index()
ev['daystart']=ev.dayend-pd.Timedelta(hours=24)  # DST days ignored (±1 h)
runs=np.array(sorted(E.run.unique()))
rows=[]
Eg={k:g for k,g in E.groupby(['city','param'])}
for e in ev.itertuples():
    g=Eg.get((e.city,'mx2t3' if e.kind=='highest' else 'mn2t3'))
    if g is None: continue
    g=g[(g.wmid>=e.daystart)&(g.wmid<e.dayend)]
    for r,gr in g.groupby('run'):
        if len(gr)<8: continue
        v=(gr.k.max() if e.kind=='highest' else gr.k.min())-273.15
        if e.unit=='f': v=v*9/5+32
        rows.append((e.event,r,v))
FC=pd.DataFrame(rows,columns=['event','run','fc']); FC['known']=FC.run+pd.Timedelta(hours=8)
ev=ev.merge(FC,on='event'); ev['lead']=(ev.dayend-ev.known).dt.total_seconds()/3600
ev['rmid']=np.where(np.isfinite(ev.rlo)&np.isfinite(ev.rhi),(ev.rlo+ev.rhi)/2,np.nan)
ev['res']=ev.rmid-ev.fc
D=ev[(ev.lead>=12)&(ev.lead<=60)].dropna(subset=['res'])
print('residual (realized - HRES), by lead bin:'); print(D.groupby(pd.cut(D.lead,[12,24,36,48,60])).res.agg(['count','mean','std']).round(2).to_string())
print('by unit:'); print(D.groupby('unit').res.agg(['count','mean','std']).round(2).to_string())
cs=D.groupby(['city','kind']).res.agg(['count','mean','std']); print('city x kind std quantiles', cs['std'].describe().round(2).to_dict(), 'bias abs mean', cs['mean'].abs().mean().round(2))
ev.to_parquet('/tmp/w/wx/ev48.parquet'); M.to_parquet('/tmp/w/wx/M48.parquet')
