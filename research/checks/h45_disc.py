import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np
E=pd.read_parquet('/tmp/w/h45_E25.parquet'); tr=pd.read_parquet('/tmp/w/h45_tr25.parquet')
mid=E.t.median()
A,B=E[E['T']<mid].copy(),E[E.t>mid].copy()
beta=P.blend_fit(A); print('beta',np.round(beta,3))
for nm,D in (('A fit',A),('B eval',B)):
    D['P']=P.blend(D,beta)
    w=1/D.groupby('id').id.transform('size')
    br=lambda p:np.average((p-D.y)**2,weights=w)
    print(nm,len(D),'Brier prevprice %.5f model %.5f blend %.5f'%(br(D.pf_prev),br(D.model),br(D.P)))
    # how good is the revealed ask vs P: realised payoff of buying every revealed ask
    Pq=np.where(D.side_first,D.P,1-D.P); won=(D.y==1)==D.side_first
    D['edge']=Pq-D.ask-0.07*D.ask*(1-D.ask); D['gross']=won-D.ask-0.07*D.ask*(1-D.ask)
    print(' all revealed asks: mean payoff net fee %+.2fc'%(100*np.average(D.gross,weights=w)))
    for lo,hi in ((-1,-.05),(-.05,0),(0,.02),(.02,.05),(.05,.1),(.1,1)):
        k=(D.edge>lo)&(D.edge<=hi)
        print('   edge %+.2f..%+.2f n %7d  realised %+.2fc'%(lo,hi,k.sum(),100*np.average(D.gross[k],weights=w[k])))
A['P']=P.blend(A,beta); B['P']=P.blend(B,beta)
for th in (0.02,0.04,0.06,0.08,0.12):
    for nm,D in (('A',A),('B',B)):
        for ft in (False,True):
            F=P.fills(D,tr,th,first_touch=ft)
            if len(F)==0: print(th,nm,ft,'none'); continue
            print('th %.2f %s %-7s signals %5d filled %4d net %+.2fc won %.3f | %s'%(th,nm,'touch' if ft else 'delay60',F.attrs['signals'],len(F),100*F.net.mean(),F.won.mean(),
                  ' '.join(f'{k}:{100*g.net.mean():+.1f}({len(g)})' for k,g in F.groupby('asset'))))
