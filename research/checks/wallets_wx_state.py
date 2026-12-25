import pandas as pd, numpy as np, re, math
from zoneinfo import ZoneInfo
exec(open('/tmp/w/wx_mo.py').read().split('M=pd.read_parquet')[0])  # TZ dict
M=pd.read_parquet('/tmp/sokodb/hist/pm_wx_markets.parquet'); R=pd.read_parquet('/tmp/sokodb/hist/metar_wx.parquet')
R=R[R.typ!='SPECI'].copy()
def tval(raw,temp):
    m=re.search(r' T([01])(\d{3})([01])(\d{3})\b',raw or '')
    if m: return (-1 if m.group(1)=='1' else 1)*int(m.group(2))/10
    m=re.search(r' (M?\d{2})/(M?\d{2})? ',raw or '')
    if m: return -int(m.group(1)[1:]) if m.group(1).startswith('M') else int(m.group(1))
    return np.nan
R['tc']=[tval(r,t) for r,t in zip(R.raw,R.temp)]; R=R.dropna(subset=['tc'])
st2city=M.dropna(subset=['station']).groupby('station').city.first()
R['city']=R.station.map(st2city)
R['lday']=[o.tz_convert(TZ[c]).strftime('%B-%d-%Y').lower() for o,c in zip(R.obs,R.city)]
def rh(x): return math.floor(x+0.5)
def parse(b):
    unit='f' if 'f' in b else 'c'; b2=b.replace('neg-','-')
    m=re.match(r'^(-?\d+)(?:f|c)?-(-?\d+)f$',b2)
    if m: return unit,int(m.group(1)),int(m.group(2))
    m=re.match(r'^(-?\d+)(c|f)orhigher$',b2)
    if m: return unit,int(m.group(1)),np.inf
    m=re.match(r'^(-?\d+)(c|f)orbelow$',b2)
    if m: return unit,-np.inf,int(m.group(1))
    m=re.match(r'^(-?\d+)(c|f)$',b2)
    if m: return unit,int(m.group(1)),int(m.group(1))
    return None
P=M.bucket.map(parse); M=M[P.notna()].copy(); P=P[P.notna()]
M['unit']=[p[0] for p in P]; M['lo']=[p[1] for p in P]; M['hi']=[p[2] for p in P]
M=M.dropna(subset=['station'])
def conv(tc,unit): return rh(tc*9/5+32) if unit=='f' else rh(tc)
# per market: sequence of (rcpt, running value) and day-complete time
G={k:g.sort_values('obs') for k,g in R.groupby(['station','lday'])}
nxt={}
for (s,d),g in G.items(): pass
rows=[]; ev=[]
for m in M.itertuples():
    g=G.get((m.station,m.day))
    if g is None or len(g)<12: continue
    v=np.array([conv(x,m.unit) for x in g.tc]); run=np.maximum.accumulate(v) if m.kind=='highest' else np.minimum.accumulate(v)
    fin=run[-1]; yes=(fin>=m.lo)&(fin<=m.hi)
    # day complete: receipt of first obs of next local day
    later=R[(R.station==m.station)&(R.obs>g.obs.iloc[-1])].sort_values('obs')
    tdone=later.rcpt.iloc[0] if len(later) else pd.NaT
    # time when outcome first determined
    if m.kind=='highest': det=np.where((run>m.hi)|((m.hi==np.inf)&(run>=m.lo)))[0]
    else: det=np.where((run<m.lo)|((m.lo==-np.inf)&(run<=m.hi)))[0]
    tdet=g.rcpt.iloc[det[0]] if len(det) else tdone
    tobs=g.obs.iloc[det[0]] if len(det) else pd.NaT
    rows.append(dict(id=m.id,yes_calc=bool(yes),p0=m.p0,tdet=tdet,tobs_det=tobs,tdone=tdone,early=len(det)>0,kind=m.kind,unit=m.unit))
D=pd.DataFrame(rows); print('markets with obs:',len(D),' resolution match: %.4f'%((D.yes_calc==(D.p0>0.5)).mean()))
print(D[D.yes_calc!=(D.p0>0.5)].head())
print('determined before day end: %.3f'%D.early.mean())
D.to_parquet('/tmp/w/wx/D.parquet')
