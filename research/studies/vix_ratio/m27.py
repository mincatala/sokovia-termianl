import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
src=open('/tmp/vxs/m26.py').read()
exec(src[:src.index('FC={};R={}')])
S=pd.read_pickle('/tmp/vxs/m26fc.pkl'); FC=S['FC']; RETS=pd.read_pickle('/tmp/vxs/m26rets.pkl')
rng=np.random.default_rng(26)
def bsh(a,b,c,n_=2000):
    x=(a-c).values;y=(b-c).values;n=len(x);blk=20;nb=n//blk+1;k=0
    for _ in range(n_):
        ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; k+=(x[ix].mean()/x[ix].std()-y[ix].mean()/y[ix].std())<=0
    return k/n_
P('== M26 contrastes (bootstrap por bloques, P(Sharpe x ≤ y)) ==')
rows=[]
for k in ['SPY','QQQ','IWM','GLD','TLT']:
    c=cashI.loc['2008':'2026-12-30']; a=RETS[(k,'A Buy & Hold')]
    for x,y in [('D 1/(HAR+IV)','C 1/HAR'),('C 1/HAR','B 1/RV20'),('B 1/RV20','A Buy & Hold'),('D 1/(HAR+IV)','A Buy & Hold')]:
        p_full=bsh(RETS[(k,x)],RETS[(k,y)],c)
        xs,ys=RETS[(k,x)].loc['2010':],RETS[(k,y)].loc['2010':]; cc=cashI.loc['2010':'2026-12-30']
        rows.append({'Activo':k,'Contraste':f'{x[0]} vs {y[0]}','P 2008-26':p_full,'ΔSharpe sin 2008-09':((xs-cc).mean()/xs.std()-(ys-cc).mean()/ys.std())*np.sqrt(252),'P sin 2008-09':bsh(xs,ys,cc,1000)})
T=pd.DataFrame(rows); pd.set_option('display.width',250); P(T.round(3).to_string(index=False)); T.round(4).to_csv(OUT+'m26_contrastes.csv',index=False)
# ===== M27 harvesting =====
P('\n== M27 rebalanceo ==')
def vr(r,q):
    r=r.dropna(); rq=r.rolling(q).sum().dropna(); return rq.var()/(q*r.var())
for k in A:
    r=np.log(PX[k].ac).diff().loc['2008':]; hi=(FC[k]['HAR+IV' if 'HAR+IV' in FC[k] else 'HAR'].expanding(252).rank(pct=True)>0.6).reindex(r.index)
    P(f'  {k}: VR(5) {vr(r,5):.2f}  VR(21) {vr(r,21):.2f}  | con vol prevista alta: VR(5) {vr(r[hi.fillna(False)],5):.2f}')
def harvest(assets,policy,start,end,cost=None):
    rets=pd.DataFrame({k:PX[k].ac.pct_change() for k in assets}).loc[start:end].fillna(0)
    rets['CASH']=cashI.loc[start:end]
    tgt=np.array([0.5/len(assets)]*len(assets)+[0.5]) if len(assets)==1 else np.array([1/len(assets)]*len(assets)+[0.0])
    cst=np.array([(cost or {}).get(k,1e-4) for k in assets]+[0.0])
    w=tgt.copy(); out=[]; turn=0; idx=rets.index
    m_=pd.Series(idx.month,index=idx); last_m=(m_!=m_.shift(-1)).values; fri=(idx.dayofweek==4)
    q_=pd.Series(idx.quarter,index=idx); last_q=(q_!=q_.shift(-1)).values
    hiv=None
    if policy.startswith('cond'):
        key='HAR+IV'
        pr=sum(FC[k][key if key in FC[k] else 'HAR'].expanding(252).rank(pct=True) for k in assets)/len(assets)
        hiv=(pr.reindex(idx)>0.6).values
    for t,(i,row) in enumerate(rets.iterrows()):
        g=w*(1+row.values); val=g.sum(); out.append(val-1); w=g/val
        do={'nunca':False,'diario':True,'semanal':fri[t],'mensual':last_m[t],'trimestral':last_q[t],'banda 5pp':np.abs(w-tgt).max()>0.05,
            'cond: diario si vol prevista alta, si no mensual':(hiv[t] if hiv is not None else False) or last_m[t],
            'cond: solo con vol prevista alta (semanal)':(hiv[t] if hiv is not None else False) and fri[t]}[policy]
        if do:
            tc=(np.abs(w-tgt)*cst).sum(); turn+=np.abs(w-tgt).sum()/2; w=tgt.copy(); out[-1]-=tc
    sr=pd.Series(out,index=idx); y=len(sr)/252; eq=(1+sr).cumprod()
    return sr,{'CAGR %':(eq.iloc[-1]**(1/y)-1)*100,'Vol %':sr.std()*np.sqrt(252)*100,'Sharpe':(sr-cashI.loc[start:end]).mean()/sr.std()*np.sqrt(252),'MaxDD %':(eq/eq.cummax()-1).min()*100,'Rotación/año':turn/y}
POL=['nunca','diario','semanal','mensual','trimestral','banda 5pp','cond: diario si vol prevista alta, si no mensual','cond: solo con vol prevista alta (semanal)']
rows=[];SR={}
cases=[(['SPY'],'SPY 50/50 efectivo'),(['QQQ'],'QQQ 50/50 efectivo'),(['IWM'],'IWM 50/50 efectivo'),(['GLD'],'GLD 50/50 efectivo'),(['TLT'],'TLT 50/50 efectivo'),(['BTC'],'BTC 50/50 efectivo'),(['SPY','QQQ','IWM','GLD','TLT'],'5 ETF a partes iguales'),(['SPY','QQQ','IWM','GLD','TLT','BTC'],'5 ETF + BTC a partes iguales')]
for assets,lab in cases:
    st_='2016-01-01' if 'BTC' in assets else '2008-01-01'
    for p in POL:
        sr,m=harvest(assets,p,st_,'2026-12-30',cost={'BTC':1e-3}); SR[(lab,p)]=sr; rows.append({'Cartera':lab,'Política':p,**m})
H_=pd.DataFrame(rows); P(H_.round(2).to_string(index=False)); H_.round(4).to_csv(OUT+'m27_rebalanceo.csv',index=False)
P('\nContraste principal por cartera: condicionada (diario si vol alta, si no mensual) vs mensual; y mensual vs nunca')
rows=[]
for _,lab in cases:
    st_='2016-01-01' if 'BTC' in lab else '2008-01-01'; c=cashI.loc[st_:'2026-12-30']
    a,b,n0=SR[(lab,POL[6])],SR[(lab,'mensual')],SR[(lab,'nunca')]
    d=(a-b); bs=[]; n=len(d); blk=20; nb=n//blk+1
    for _ in range(2000):
        ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; bs.append(d.values[ix].mean()*252*100)
    rows.append({'Cartera':lab,'Cond − mensual pts/año':d.mean()*252*100,'P(≤0)':(np.array(bs)<=0).mean(),'Mensual − nunca pts/año':(b-n0).mean()*252*100,'Diario − mensual pts/año':(SR[(lab,'diario')]-b).mean()*252*100})
C_=pd.DataFrame(rows); P(C_.round(3).to_string(index=False)); C_.round(4).to_csv(OUT+'m27_contrastes.csv',index=False)
