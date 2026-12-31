import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
src=open('/tmp/vxs/m10.py').read()
exec(src[:src.index('# ---------- 1. atribución')])
s=A+B+Cc+Dd
post=(vr.rolling(40).max()>1.10)&(vr<1.0)&((df.baa-df.baa.shift(10))<0)
rec=post.astype(int).rolling(20).max().fillna(0)>0
crisis=(vr>1.10)&(Cc==0)
lvl=pd.Series(np.select([s>=3.75,s>=3,s>=2,s>=1],[1.5,1.25,1.0,0.75],0.5),index=df.index); lvl[rec]=1.5; lvl[crisis]=0.0
M9=weekly_band(lvl,crisis)
OUT='/mnt/project-files/vix-ratio/'
def P(*a): print(*a,flush=True)
# ================= 1. prueba decisiva de M9 =================
s9,w9=run(M9); b=bench
P('== M9 prueba decisiva ==')
def cagr(x): return ((1+x).prod()**(252/len(x))-1)*100
no20=s9.index.year!=2020
P('CAGR M9 / SPY completo: %.2f / %.2f'%(cagr(s9),cagr(b)))
P('CAGR sin 2020 M9 / SPY: %.2f / %.2f'%(cagr(s9[no20]),cagr(b[no20])))
rel=s9-b; top=rel.nlargest(10).index
P('CAGR M9 sin sus 10 mejores días relativos: %.2f (SPY %.2f); esos 10 días suman %.1f pts relativos'%(cagr(s9.drop(top)),cagr(b.drop(top)),rel[top].sum()*100))
top20=rel.nlargest(20).index
P('  sin los 20 mejores: %.2f vs %.2f'%(cagr(s9.drop(top20)),cagr(b.drop(top20))))
Y=pd.DataFrame({'M9':(1+s9).groupby(s9.index.year).prod()-1,'SPY':(1+b).groupby(b.index.year).prod()-1})*100; Y['Relativa']=Y.M9-Y.SPY
Y['Expo media']=w9.groupby(w9.index.year).mean()*100
P(Y.round(1).to_string()); P('Años que gana: %d de %d'%((Y.Relativa>0).sum(),len(Y)))
eq9=(1+s9).cumprod(); eqb=(1+b).cumprod(); h=756
r9=(eq9/eq9.shift(h)); rb=(eqb/eqb.shift(h)); win=(r9>rb).dropna()
P('Ventanas móviles de 3 años que bate al SPY: %.1f %%'%(win.mean()*100))
a,beta,t,p=nw_alpha(s9,b,cash); P('Expo %.0f %%, beta %.2f, alfa NW %.2f pts (t %.2f, p %.2f)'%(w9.mean()*100,beta,a,t,p))
rng=np.random.default_rng(11); n=len(b); blk=20; nb=n//blk+1; d=rel.values; c=0; bs=[]
for _ in range(5000):
    ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; bs.append(d[ix].mean()*252*100)
bs=np.array(bs); P('Exceso medio anual vs SPY %.2f pts; bootstrap IC90 [%.2f, %.2f]; P(≤0) %.3f'%(d.mean()*252*100,*np.percentile(bs,[5,95]),(bs<=0).mean()))
L=s9.std()/b.std(); lv=L*b+(1-L)*df.fin.loc[START:END]
P('SPY a igual vol (L %.2f): CAGR %.2f, DD %.1f; M9 CAGR %.2f DD %.1f'%(L,cagr(lv),((1+lv).cumprod()/(1+lv).cumprod().cummax()-1).min()*100,cagr(s9),((eq9/eq9.cummax())-1).min()*100))
Y.round(2).to_csv(OUT+'m9_por_año.csv')
# ================= 2. M12 Fear Reversal =================
P('\n== M12 Fear Reversal ==')
ema5=df.C.ewm(span=5,adjust=False).mean()
c1=vr.rolling(5).max()>1.05; c2=df.vix<=0.85*df.vix.rolling(10).max(); c3=vr<1.0; c4=df.C>ema5; c5=(df.baa-df.baa.shift(5))<=0
sig=c1&c2&c3&c4&c5
simple=c1&c3  # control: solo vuelve bajo 1 tras >1,05
Ocl,Ccl=df.O.values,df.C.values; N=len(df)
def events(m,gap=10):
    idx=np.flatnonzero(m.values); out=[];last=-10**9
    for i in idx:
        if i-last>=gap and df.index[i]>=pd.Timestamp('2008-01-02') and df.index[i]<=pd.Timestamp(END): out.append(i); last=i
    return out
cashv=df.cash.values
def evstats(ids,label):
    row={'Evento':label,'N':len(ids)}
    for hh in (5,10,20,40):
        v=[Ccl[i+hh]/Ocl[i+1]-1-cashv[i+1:i+hh+1].sum() for i in ids if i+hh<N]
        v=np.array(v)*100; row[f'{hh}d exc']=v.mean(); row[f'{hh}d P']=(v>0).mean()*100; row[f'{hh}d peor']=v.min()
    return row
base=list(range(df.index.get_loc(pd.Timestamp('2008-01-02')),N-41,1))
E=pd.DataFrame([evstats(events(sig),'M12 cinco condiciones'),evstats(events(simple),'Control: ratio vuelve <1 tras >1,05'),evstats(base,'Cualquier día')]).set_index('Evento')
P(E.round(2).to_string()); ev=events(sig)
P('Fechas M12:',', '.join(df.index[i].strftime('%Y-%m-%d') for i in ev))
P('Eventos por año: %.1f'%(len(ev)/18))
# t de exceso a 10 días frente al día cualquiera (eventos independientes)
v10=np.array([Ccl[i+10]/Ocl[i+1]-1-cashv[i+1:i+11].sum() for i in ev if i+10<N]); bv=np.array([Ccl[i+10]/Ocl[i+1]-1-cashv[i+1:i+11].sum() for i in base])
from math import erf,sqrt
tt=(v10.mean()-bv.mean())/(v10.std(ddof=1)/np.sqrt(len(v10))); P('10d: exceso evento %.2f vs base %.2f, t %.2f, p %.3f'%(v10.mean()*100,bv.mean()*100,tt,2*(1-0.5*(1+erf(abs(tt)/sqrt(2))))))
# estrategia
w=np.ones(N); hold=0
for i in range(N):
    if hold>0:
        if vr.iloc[i]>1.05: hold=0
        else: w[i]=1.5; hold-=1
    if sig.iloc[i] and hold==0: hold=10; w[i]=1.5; hold-=1
M12=pd.Series(w,index=df.index)
W['M12 Fear Reversal']=M12; W['M9 Núcleo + táctico']=M9
for hh in (5,20,40):
    w=np.ones(N); hold=0
    for i in range(N):
        if hold>0:
            if vr.iloc[i]>1.05: hold=0
            else: w[i]=1.5; hold-=1
        if sig.iloc[i] and hold==0: hold=hh; w[i]=1.5; hold-=1
    W[f'M12 {hh} sesiones']=pd.Series(w,index=df.index)
# ================= 3. M11 =================
P('\n== M11 ==')
r=df.ret
hi=pd.Series(json.load(open(D+'spy.json'))['chart']['result'][0]['indicators']['quote'][0]['high']); 
q_=json.load(open(D+'spy.json'))['chart']['result'][0]; ii=pd.to_datetime(q_['timestamp'],unit='s').normalize()
hl=pd.DataFrame({'h':q_['indicators']['quote'][0]['high'],'l':q_['indicators']['quote'][0]['low'],'c':q_['indicators']['quote'][0]['close']},index=ii); hl=hl[~hl.index.duplicated()].reindex(df.index)
tr=pd.concat([hl.h-hl.l,(hl.h-hl.c.shift()).abs(),(hl.l-hl.c.shift()).abs()],axis=1).max(axis=1); atr=tr.rolling(14).mean()*(df.C/hl.c)
Xv={'vr':vr,'dvix5':df.vix/df.vix.shift(5)-1,'vix_rv':df.vix/(r.rolling(20).std()*np.sqrt(252)*100),'dcred20':df.baa-df.baa.shift(20),'ext':(df.C-s200)/atr}
ex20=(df.C.shift(-20)/df.O.shift(-1)-1)-df.cash.rolling(20).sum().shift(-20)
idx=df.index; i0=idx.get_loc(pd.Timestamp('2009-01-02'))
edge=pd.Series(np.nan,index=idx)
Xdf=pd.DataFrame(Xv)
for i in range(i0,N):
    if not LAST[i]: continue
    lim=i-21; vals=[]
    for k in Xdf:
        past=Xdf[k].iloc[:i+1].dropna()
        if len(past)<500: continue
        qs=np.quantile(past.iloc[:-1],np.linspace(0.1,0.9,9))  # deciles con datos hasta t
        dec=lambda z:np.searchsorted(qs,z)
        x_now=Xdf[k].iloc[i]
        if np.isnan(x_now): continue
        ph=pd.DataFrame({'x':Xdf[k].iloc[:lim],'y':ex20.iloc[:lim]}).dropna()
        if len(ph)<500: continue
        same=ph[np.searchsorted(qs,ph.x.values)==dec(x_now)]
        if len(same)<60: continue
        vals.append(same.y.mean()/same.y.std())
    if vals: edge.iloc[i]=np.mean(vals)
eh=edge.dropna(); pct=pd.Series(np.nan,index=idx)
for t_ in eh.index:
    past=eh.loc[:t_]
    if len(past)>=52: pct[t_]=(past.iloc[:-1]<past.iloc[-1]).mean()*100
lv11=pd.Series(np.select([pct<10,pct<25,pct<50,pct<75,pct<90],[0,0.5,1.0,1.15,1.35],1.75),index=idx).where(pct.notna())
lv11=lv11.where(pd.Series(LAST,index=idx)).ffill().fillna(1.0)
W['M11 Edge condicional']=weekly_band(lv11,emerg&False,band=0.15)
P('M11 tiempo por tramo:',(pd.cut(pct.dropna(),[-1,10,25,50,75,90,101]).value_counts(normalize=True).sort_index()*100).round(0).to_dict())
# ================= 4. M13 SPY/QQQ =================
qq=yh('QQQ').reindex(df.index)
qO,qC=qq.ao,qq.ac
mom63=(qC/df.C)/(qC/df.C).shift(63)-1; mom126=(qC/df.C)/(qC/df.C).shift(126)-1
tech=(mom63>0)&(mom126>0)
regS=pd.Series(np.select([crisis,rec,(s>=3)&tech,s>=3,s>=2],[0,0.5,0.3,0.8,1.0],0.5),index=df.index)
regQ=pd.Series(np.select([crisis,rec,(s>=3)&tech,s>=3,s>=2],[0,0.5,0.7,0.2,0.0],0.0),index=df.index)
def weekly_pair(ws,wq,emergency):
    a=[];bq=[];cs,cq=1.0,0.0
    for x,y,e,l in zip(ws.values,wq.values,emergency.values,LAST):
        if e: cs,cq=0.0,0.0
        elif l and (abs(x-cs)+abs(y-cq))>=0.25-1e-9: cs,cq=x,y
        a.append(cs);bq.append(cq)
    return pd.Series(a,index=df.index),pd.Series(bq,index=df.index)
def run2(ws,wq,a=START,bb=END):
    on_s=df.O/df.C.shift(1)-1; in_s=df.C/df.O-1; on_q=qO/qC.shift(1)-1; in_q=qC/qO-1
    x=pd.DataFrame({'os':on_s,'is':in_s,'oq':on_q,'iq':in_q,'ws':ws.shift(1),'wss':ws.shift(2),'wq':wq.shift(1),'wqq':wq.shift(2),'cash':df.cash,'fin':df.fin}).loc[a:bb].fillna(0)
    tot=x.ws+x.wq; carry=np.where(tot<=1,(1-tot)*x.cash,-(tot-1)*x.fin)
    sr=x.wss*x.os+x.ws*x['is']+x.wqq*x.oq+x.wq*x.iq+carry-((x.ws-x.wss).abs()+(x.wq-x.wqq).abs())*COST
    return pd.Series(sr,index=x.index),tot
ws,wq=weekly_pair(regS,regQ,crisis)
R13={}
s13,t13=run2(ws,wq); R13['M13 Rotación SPY/QQQ']=(s13,t13)
qw=wq.loc[START:END].mean(); sw_=ws.loc[START:END].mean()
P('M13 peso medio SPY %.0f %% QQQ %.0f %% letras %.0f %%'%(sw_*100,qw*100,(1-sw_-qw)*100))
for nm,(x,y) in {'Estática igual peso medio':(sw_,qw),'Estática 50/50':(0.5,0.5),'100 % QQQ':(0.0,1.0)}.items():
    a_,b_=run2(pd.Series(x,index=df.index),pd.Series(y,index=df.index)); R13[nm]=(a_,b_)
# ================= tabla =================
res={}
for k in ['M0 Buy & Hold','M9 Núcleo + táctico','M11 Edge condicional','M12 Fear Reversal','M12 5 sesiones','M12 20 sesiones','M12 40 sesiones']:
    sr,wp=run(W[k]); res[k]=full(sr,wp,k)
for k,(sr,wp) in R13.items():
    st=stats(sr,wp,cash); a_,be,t_,p_=nw_alpha(sr,bench,cash); st.update(Alfa=a_,Beta=be,p_alfa=p_)
    L=sr.std()/bench.std(); lv=L*bench+(1-L)*(cash if L<=1 else df.fin.loc[START:END]); sv=stats(pd.Series(lv,index=bench.index),pd.Series(L,index=bench.index),cash)
    st.update(SPYiv_CAGR=sv['CAGR'],SPYiv_DD=sv['MaxDD'],SPYiv_Sharpe=sv['Sharpe'])
    for lab,(aa,bb) in {'S1':('2009','2017'),'S2':('2018','2026')}.items():
        x_,y_=run2(ws if 'M13' in k else pd.Series(wp.mean()*0+ (sw_ if 'igual' in k else 0.5 if '50' in k else 0),index=df.index), wq if 'M13' in k else pd.Series((qw if 'igual' in k else 0.5 if '50' in k else 1.0),index=df.index),aa,bb)
        st['Sharpe_'+lab]=stats(x_,y_,df.cash.loc[aa:bb])['Sharpe']
    res[k]=st
Rt=pd.DataFrame(res).T; pd.set_option('display.width',260); pd.set_option('display.max_columns',30)
P('\n',Rt.round(2).to_string()); Rt.round(3).to_csv(OUT+'m11_m13.csv'); E.round(2).to_csv(OUT+'m12_eventos.csv')
# M13 vs estática igual peso: diferencia y bootstrap
d=(s13-R13['Estática igual peso medio'][0]).values; bs=[]
for _ in range(3000):
    ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; bs.append(d[ix].mean()*252*100)
P('M13 - estática igual peso: %.2f pts/año, P(≤0) %.3f'%(d.mean()*252*100,(np.array(bs)<=0).mean()))
d=(run(W['M12 Fear Reversal'])[0]-bench).values; bs=[]
for _ in range(3000):
    ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; bs.append(d[ix].mean()*252*100)
P('M12 - SPY: %.2f pts/año, P(≤0) %.3f'%(d.mean()*252*100,(np.array(bs)<=0).mean()))
pd.to_pickle({'M0':bench,'M9':s9,'M11':run(W['M11 Edge condicional'])[0],'M12':run(W['M12 Fear Reversal'])[0],'M13':s13,'Est':R13['Estática igual peso medio'][0]},'/tmp/vxs/rets4.pkl')
