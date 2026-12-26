import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
exec(open('/tmp/opt/long.py').read().split("rows=[]")[0])
A=pd.concat([pd.DataFrame(json.load(open(f'/tmp/opt/auc/p{p}.json'))['data']) for p in (1,2,3)])
A['d']=pd.to_datetime(A.auction_date); A=A[A.d<='2025-12-23']
print(A.security_term.value_counts().head(15))
A['yrs']=A.security_term.str.extract(r'^(\d+)-Year')[0].astype(float)
mp={2:'DGS2',3:'DGS3',5:'DGS5',7:'DGS7',10:'DGS10',20:'DGS20',30:'DGS30'}
A=A[A.yrs.isin(mp.keys())&(A.security_type.isin(['Note','Bond']))].drop_duplicates(['d','yrs'])
pos={d:i for i,d in enumerate(R.index)}
prof={}
for per,(a,b) in {'disc 1990-2007':('1990','2007'),'conf 2008-2025':('2008','2025-12-23')}.items():
    rows=[]
    for _,x in A[(A.d>=a)&(A.d<=b)].iterrows():
        if x.d not in pos: continue
        i=pos[x.d]; s=R[mp[x.yrs]]
        sd=s.iloc[max(0,i-250):i].std()
        rows.append({k:s.iloc[i+k]/sd for k in range(-7,8) if 0<=i+k<len(s)})
    D=pd.DataFrame(rows); m=D.mean(); t=m/(D.std()/np.sqrt(D.count()))
    prof[per]=pd.DataFrame({'mean_sd':m.round(3),'t':t.round(1)})
    print(per,'n auctions',len(D)); print(pd.concat({'m':m.round(3),'t':t.round(1)},axis=1).T.to_string())
# by tenor, conf: cumulative -5..-1 and 0..+3
for per,(a,b) in {'disc':('1990','2007'),'conf':('2008','2025-12-23')}.items():
    out={}
    for yv,s_ in mp.items():
        pre,post=[],[]
        for d in A[(A.d>=a)&(A.d<=b)&(A.yrs==yv)].d:
            if d not in pos: continue
            i=pos[d]; s=R[s_]
            pre.append(s.iloc[i-5:i].sum()); post.append(s.iloc[i:i+3].sum())
        if len(pre)>20: out[yv]=f"pre5 {np.mean(pre)*1e4:+.1f}bp(t{np.mean(pre)/np.std(pre)*np.sqrt(len(pre)):+.1f}) post0-2 {np.mean(post)*1e4:+.1f}bp(t{np.mean(post)/np.std(post)*np.sqrt(len(post)):+.1f}) n{len(pre)}"
    print(per,out)
A.to_csv('/tmp/opt/auc/auctions.csv')
