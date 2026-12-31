# Scenario C: 3-index rule on full-size NQ 2006-2026 with stop 1% -> prop accounts and HL leverage
import sys;sys.path.insert(0,'/tmp/res')
from pp_pre import *
c3=mkcal(['NQ','ES','YM'],pd.Timestamp('2006-01-05'),pd.Timestamp('2026-05-01'))
r,s,_=run('NQ',['NQ','ES','YM'],c3,stop=0.01)
# MAE per trade (long: min low after entry until exit; short: max high 10:31-11:29)
Lo=P0['NQ']['Low'].reindex(c3).reindex(columns=range(570,960));Hi=P0['NQ']['High'].reindex(c3).reindex(columns=range(570,960))
Op=P0['NQ']['Open'].reindex(c3).reindex(columns=range(570,960)).bfill(axis=1)
# recover entry minute from run internals: recompute quickly
oT=P0['NQ']['Open'].reindex(c3)[570].values
insts=['NQ','ES','YM'];CHKm=CHK
c=np.stack([np.stack([P0[f]['Close'].reindex(c3)[m-1].values for f in insts],1) for m in CHKm],1)
op=np.stack([P0[f]['Open'].reindex(c3)[570].values for f in insts],1)
cT=c[:,:,0];ret=np.log(cT/oT[:,None]);band=pd.DataFrame(np.abs(ret)).rolling(20,min_periods=15).mean().shift().values
gap=oT/prevc('NQ',c3).values-1
sig=(ret>band)&(c>op[:,None,:]).all(2)&(gap[:,None]>=0);j=sig.argmax(1)
mae=np.zeros(len(c3))
for d in range(len(c3)):
  if s.iloc[d]==1:
    m0=CHKm[j[d]]+1;en=Op.values[d,m0-570];mae[d]=np.nanmin(Lo.values[d,m0-570:959-570])/en-1
  elif s.iloc[d]==-1:
    en=Op.values[d,631-570];mae[d]=1-np.nanmax(Hi.values[d,631-570:690-570])/en
mae=np.maximum(np.nan_to_num(mae),-0.0102)
pd.to_pickle({'r':r,'s':s,'mae':pd.Series(mae,index=c3)},'/tmp/ps2/preC.pkl')
sh=lambda x:np.sqrt(252)*x.mean()/x.std()
print('C stop1% SR 2006-26',round(sh(r),2),'2006-19',round(sh(r[:'2019-05-03']),2),'2019-26',round(sh(r['2019-05-06':]),2),'trades',int((s!=0).sum()),'win',round(((r>0)&(s!=0)).sum()/(s!=0).sum()*100,1))
r0,s0,_=run('NQ',['NQ','ES','YM'],c3);print('C no stop SR 2006-26',round(sh(r0),2))
# ---------- prop
rC,sC,maeC=r,s,mae
src=open('/tmp/res/ps_prop2.py').read().split('FIRMS=')[0]
exec(src)
r,s,mae=rC,sC,maeC
CB=1.8e-4;NOT=54200;COST=3.72;on=(s!=0).values
pnl=((r.values+CB*on)*NOT-COST*on);mae_=np.minimum(mae*NOT-COST*on,pnl);mae=mae_
print('per contract: mean',round(pnl[on].mean()),'win',round((pnl[on]>0).mean()*100,1),'avg win',round(pnl[on][pnl[on]>0].mean()),'avg loss',round(pnl[on][pnl[on]<0].mean()))
exec('FIRMS='+open('/tmp/res/ps_prop2.py').read().split('FIRMS=')[1].split('H=252')[0])
H=252;NP=2000;allidx=np.arange(len(pnl));pre=np.where(c3<=pd.Timestamp('2019-05-03'))[0]
res=[]
for nm,pool in [('2006-26',allidx),('2006-19',pre)]:
  for nc in [2,3,4,6,8]:
    I=paths(pool,H*3,P=NP)
    for firm,(fe,ff,fee,act) in FIRMS.items():
      p1=[];fpaid=[];yr=[]
      for p in range(NP):
        seq=I[p];ok,dd=fe(nc,seq[:H]);p1.append(ok)
        if ok:
          pd_,npy,dl,sv=ff(nc,seq[dd:dd+H]);fpaid.append(pd_)
        d=0;cost=0;cash=0
        while d<H:
          ok,dd=fe(nc,seq[d:H]);cost+=fee(dd);d+=dd
          if ok and d<H:
            cost+=act;pd_,npy,dl,sv=ff(nc,seq[d:H]);cash+=pd_;d+=dl
            if sv:break
        yr.append(cash-cost)
      yr=np.array(yr);fpaid=np.array(fpaid)
      res.append(dict(pool=nm,firm=firm,nc=nc,pass1=round(100*np.mean(p1),1),payout=round(100*(fpaid>0).mean(),1),net=round(yr.mean()),med=round(np.median(yr)),ppos=round(100*(yr>0).mean(),1)))
      print(res[-1])
pd.to_pickle(pd.DataFrame(res),'/tmp/ps2/preC_prop.pkl')
# ---------- HL leverage MC 1y
rng2=np.random.default_rng(5);x=r.values;n=252;Pn=10000
st=rng2.integers(len(x),size=(Pn,(n+4)//5));B=x[((st[:,:,None]+np.arange(5)).reshape(Pn,-1)[:,:n])%len(x)]
for L in [1,3,5]:
  E=np.cumprod(1+L*B,axis=1);dd=(E/np.maximum.accumulate(E,axis=1)-1).min(1)
  print('C',L,'x: median',round((np.median(E[:,-1])-1)*100,1),'% p5',round((np.quantile(E[:,-1],.05)-1)*100,1),'P(loss)',round((E[:,-1]<1).mean()*100,1),'P(DD>25%)',round((dd<-.25).mean()*100,1))
