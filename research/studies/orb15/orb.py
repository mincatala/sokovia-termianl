import pandas as pd, numpy as np, os, sys
src=os.path.expanduser('~/mnt/data 67/')
F={'SPY':'SPY_ohlcv_1min_2010-01-04_2026-01-20.csv','QQQ':'QQQ_ohlcv_1min_2011-03-23_2026-01-20.csv'}
COMM=0.04; SLIP=0.02  # $/acción: comisión ida y vuelta; slippage por lado
out=[]
for s,f in F.items():
    d=pd.read_csv(src+f); t=pd.to_datetime(d.timestamp).dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)
    d.index=t; d=d.drop(columns='timestamp'); d=d[(d.index.time>=pd.Timestamp('09:30').time())&(d.index.time<pd.Timestamp('16:00').time())]
    d['day']=d.index.normalize(); d['hm']=d.index.strftime('%H:%M')
    daily=d.groupby('day').agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'),v=('volume','sum'))
    daily['sma20']=daily.c.rolling(20).mean().shift(1)   # media de los 20 cierres anteriores
    daily['prevc']=daily.c.shift(1)
    tr=pd.concat([daily.h-daily.l,(daily.h-daily.prevc).abs(),(daily.l-daily.prevc).abs()],axis=1).max(axis=1); daily['atr14']=tr.rolling(14).mean().shift(1)
    for day,g in d.groupby('day'):
        if day not in daily.index or np.isnan(daily.sma20[day]): continue
        orb=g[g.hm<'09:45']
        if len(orb)<10: continue
        hi,lo=orb.high.max(),orb.low.min(); rest=g[(g.hm>='09:45')&(g.hm<'15:30')]
        if len(rest)<30: continue
        C=rest.close.values; O=rest.open.values; Hh=rest.high.values; L=rest.low.values; hm=rest.hm.values
        sig=None
        for i in range(len(C)-1):
            if C[i]>hi and C[i]>daily.sma20[day]: sig=(1,i);break
            if C[i]<lo and C[i]<daily.sma20[day]: sig=(-1,i);break
            if C[i]>hi or C[i]<lo: sig=('nofilter',i);break
        if sig is None or sig[0]=='nofilter': 
            out.append({'sym':s,'day':day,'side':0,'brk':sig is not None}); continue
        side,i=sig; e=O[i+1]+side*SLIP; stop=lo if side==1 else hi; R1=abs(e-stop)
        if R1<=0: continue
        tp=e+side*1.5*R1
        res={}
        for mode in ('cierre15:30','tp1.5R'):
            ex=None;why='15:30'
            for k in range(i+1,len(C)):
                hitS=(L[k]<=stop) if side==1 else (Hh[k]>=stop)
                hitT=mode=='tp1.5R' and ((Hh[k]>=tp) if side==1 else (L[k]<=tp))
                if hitS: ex=(min(O[k],stop) if side==1 else max(O[k],stop))-side*SLIP; why='stop'; break   # si toca ambos, stop
                if hitT: ex=tp-side*SLIP; why='tp'; break
            if ex is None:
                last=g[g.hm<'15:30'].close.values[-1]; ex=last-side*SLIP
            pnl=side*(ex-e)-COMM
            res[mode]=(pnl,pnl/R1,why)
        out.append({'sym':s,'day':day,'side':side,'brk':True,'t_entry':hm[i+1],'entry':e,'R1':R1,'orb_pct':(hi-lo)/orb.open.iloc[0]*100,'gap_pct':(orb.open.iloc[0]/daily.prevc[day]-1)*100,
                    'orb_atr':(hi-lo)/daily.atr14[day],'vol15':orb.volume.sum(),'pnl_close':res['cierre15:30'][0],'R_close':res['cierre15:30'][1],'why_close':res['cierre15:30'][2],
                    'pnl_tp':res['tp1.5R'][0],'R_tp':res['tp1.5R'][1],'why_tp':res['tp1.5R'][2]})
    print(s,'hecho',flush=True)
T=pd.DataFrame(out); T.to_pickle(os.path.expanduser('~/orb/trades.pkl')); print(len(T))
