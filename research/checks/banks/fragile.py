"""Bancos frágiles: puntuación FDIC vs acción. python -I estudio.py <Sokovia.duckdb> <bank_tickers.json> <dir px>"""
import sys,json,glob,os,numpy as np,pandas as pd,duckdb
db,tk,pxd=sys.argv[1:4]
T=json.load(open(tk))
a=duckdb.connect(db,read_only=True).execute("select CERT,RSSDHCR,NAMEHCR,fecha,ASSET,score,cre,LNRENRES,LNREMULT,LNRECONS,capital from historico where score is not null").df()
def key(r):
    h=r.RSSDHCR
    try: h=int(float(h))
    except: h=0
    k=('h%d'%h) if (isinstance(r.NAMEHCR,str) and r.NAMEHCR and h) else 'c%d'%r.CERT
    return T.get(k) or T.get('c%d'%r.CERT)
a['t']=[key(r) for r in a.itertuples()]
a=a.dropna(subset=['t'])
a['w']=a.score*a.ASSET
g=a.groupby(['t','fecha']).agg(w=('w','sum'),A=('ASSET','sum')).reset_index();g['sc']=g.w/g.A
P={}
for f in glob.glob(pxd+'/*.json'):
    j=json.load(open(f))['chart']['result']
    if not j:continue
    j=j[0];ts=j.get('timestamp');
    if not ts:continue
    c=j['indicators'].get('adjclose',[{}])[0].get('adjclose') or j['indicators']['quote'][0]['close']
    P[os.path.basename(f)[:-5]]=pd.Series(c,index=pd.to_datetime(ts,unit='s').normalize()).dropna()
px=pd.DataFrame(P).sort_index();px=px[~px.index.duplicated()]
kre=px.KRE;idx=px.index
rows=[]
for q,b in g.groupby('fecha'):
    sd=q+pd.Timedelta(days=60);i=idx.searchsorted(sd)
    if i<64 or i+64>=len(idx):continue
    for r in b.itertuples():
        s=px.get(r.t)
        if s is None:continue
        v=s.reindex(idx).values
        p0,pm,p1,p2=v[i-63],v[i],v[i+1],v[i+64]
        if not np.all(np.isfinite([p0,pm,p1,p2])) or p0<=0 or p1<=0:continue
        k0,km,k1,k2=kre.values[[i-63,i,i+1,i+64]]
        rows.append(dict(q=q,t=r.t,sc=r.sc,R=pm/p0-km/k0,Y=p2/p1-k2/k1))
d=pd.DataFrame(rows)
d=d.groupby('q').filter(lambda x:len(x)>=100)
d['S']=d.groupby('q').sc.rank(pct=True);d['Rr']=d.groupby('q').R.rank(pct=True)
def nw(x,L=1):
    x=np.asarray(x,float);x=x[np.isfinite(x)];n=len(x);m=x.mean();e=x-m;v=e@e/n
    for l in range(1,L+1):v+=2*(1-l/(L+1))*(e[l:]@e[:-l])/n
    return m,m/np.sqrt(v/n),n
def stats(d,rng=None):
    out={}
    per=[]
    for q,x in d.groupby('q'):
        ic=x[['S','Y']].corr('spearman').iloc[0,1]
        fr=x[(x.S>=.8)&(x.Rr>.5)].Y.mean()-x[~((x.S>=.8)&(x.Rr>.5))].Y.mean()
        sh=x[(x.S<=.2)&(x.Rr<=.5)].Y.mean()-x[~((x.S<=.2)&(x.Rr<=.5))].Y.mean()
        z=x.assign(S=x.S-.5,R=x.Rr-.5);Z=np.c_[np.ones(len(z)),z.S,z.R,z.S*z.R];yy=z.Y.rank(pct=True)-.5
        bi=np.linalg.lstsq(Z,yy,rcond=None)[0][3]
        per.append((q,ic,fr,sh,bi,len(x)))
    p=pd.DataFrame(per,columns=['q','B1','B2','B3','B4','n'])
    return p
p=stats(d)
from math import erf,sqrt
pv=lambda t:2*(1-0.5*(1+erf(abs(t)/sqrt(2))))
res=[]
for k in ['B1','B2','B3','B4']:
    for nm,m in [('todo',p.q>'1900'),('2006-16',p.q<'2017'),('2017-26',p.q>='2017')]:
        mu,t,n=nw(p[m][k]);res.append(dict(prueba=k,muestra=nm,media=round(mu,4),t=round(t,2),p=round(pv(t),3),n=n))
R=pd.DataFrame(res);print(R.to_string(index=False))
# placebo
rng=np.random.default_rng(7);obs={k:p[k].mean() for k in ['B1','B2','B3','B4']};cnt={k:0 for k in obs}
for _ in range(500):
    dd=d.copy();dd['S']=dd.groupby('q').S.transform(lambda s:rng.permutation(s.values))
    pp=stats(dd)
    for k in obs:
        sign=-1 if k in('B1','B4') else 1  # expected: B1<0,B2<0 (fragile unpunished worse), B3>0, B4<0
        sign={'B1':-1,'B2':-1,'B3':1,'B4':-1}[k]
        cnt[k]+= (sign*pp[k].mean()>=sign*obs[k])
print('placebo p (una cola, en la dirección esperada):',{k:round((cnt[k]+1)/501,3) for k in cnt})
print('n grupos medio por trimestre',round(p.n.mean()),'trimestres',len(p),p.q.min().date(),p.q.max().date())
p.to_csv('/mnt/project-files/bancos-fragiles/trimestres.csv',index=False);R.to_csv('/mnt/project-files/bancos-fragiles/pruebas.csv',index=False)
d.to_csv('/tmp/bf/panel.csv',index=False)
