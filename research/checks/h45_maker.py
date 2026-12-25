import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np
E=pd.read_parquet('/tmp/w/h45_E25.parquet')
E=E.sort_values(['id','t','n'],ascending=[True,True,False]).reset_index(drop=True)
mid=E.t.median(); iA=(E['T']<mid).values; iB=(E.t>mid).values
E['gap']=E.groupby('id').t.diff()
def run(D,m,cap=10.0,refresh=600,maxgap=600):
    # quote set from info before trade j (model, pf_prev); trade j revealed ask a on outcome Y.
    PY=np.where(D.side_first,D.P,1-D.P); yY=np.where(D.side_first,D.y,1-D.y)
    ours=PY+m                      # our ask on Y (= bid on not-Y at 1-PY-m)
    hit=(D.ask.values>ours+1e-9)&(ours<0.98)&(ours>0.02)&(D.gap.values<=maxgap)
    F=D[hit].copy(); F['px']=ours[hit]; F['yY']=yY[hit]
    F['slot']=F.t//refresh
    F=F.drop_duplicates(['id','slot','side_first'])        # one fill per side per quote life
    F['sh']=np.minimum(F.usd/F.ask, cap/(1-F.px))            # shares of not-Y we buy at 1-px, capped at $cap
    F['net']=F.px-F.yY                                       # per share: sold Y at px
    F['pnl']=F.net*F.sh
    return F
def stats(F):
    mk=F.groupby('id').pnl.sum(); day=F.assign(d=F.t//86400).groupby('d').pnl.sum()
    return 'fills %6d mkts %4d net %+.2fc/sh (se %.2f) $ %+.0f daySR %.2f'%(len(F),len(mk),100*np.average(F.net,weights=F.sh),100*mk.std()*np.sqrt(len(mk))/F.sh.sum()*1,F.pnl.sum(),day.mean()/day.std()*np.sqrt(365))
for tr_ix,te_ix,nm in ((iA,iB,'fit A → B'),(iB,iA,'fit B → A')):
    beta=P.blend_fit(E[tr_ix]); D=E[te_ix].copy(); D['P']=P.blend(D,beta)
    for lab,PP in (('blend',D.P.values),('price only',D.pf_prev.values)):
        D2=D.copy(); D2['P']=PP
        for m in (0.01,0.02,0.03,0.05):
            F=run(D2,m); print(nm,'%-10s m %.2f'%(lab,m),stats(F),'|',' '.join(f'{k}:{100*np.average(g.net,weights=g.sh):+.1f}' for k,g in F.groupby('asset')))
print('--- by month, blend m 0.03, and by sign of model-price gap')
for tr_ix,te_ix,nm in ((iA,iB,'A→B'),(iB,iA,'B→A')):
    beta=P.blend_fit(E[tr_ix]); D=E[te_ix].copy(); D['P']=P.blend(D,beta)
    F=run(D,0.03); F['mo']=pd.to_datetime(F.t,unit='s').dt.strftime('%Y-%m')
    print(nm, ' '.join(f'{k}:{g.pnl.sum():+.0f}' for k,g in F.groupby('mo')))
    F['dir']=np.where(np.where(F.side_first,D.loc[F.index,'model']-D.loc[F.index,'pf_prev'],D.loc[F.index,'pf_prev']-D.loc[F.index,'model'])>0,'model above price on Y','model below')
    print('   ', {k:'%+.2fc n%d'%(100*np.average(g.net,weights=g.sh),len(g)) for k,g in F.groupby('dir')})
    F['mny']=pd.cut(D.loc[F.index,'pf_prev'],[0,.1,.3,.7,.9,1])
    print('   ', {str(k):'%+.2fc n%d'%(100*np.average(g.net,weights=g.sh),len(g)) for k,g in F.groupby('mny')})
