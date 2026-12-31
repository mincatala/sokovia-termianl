import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
S=pd.read_pickle('/tmp/vxs/state.pkl'); df=S['df']; rets=S['rets']; OUT='/mnt/project-files/vix-ratio/'
src=open('/tmp/vxs/m8.py').read()
exec(src[src.index('COST=0.0003'):src.index('# ---------- engines')]); exec(src[src.index('def run('):src.index('models={')])
r=np.log(df.C).diff(); rv=r**2*252
X=pd.DataFrame({'d':rv,'w':rv.rolling(5).mean(),'m':rv.rolling(22).mean()})
y=rv.rolling(21).mean().shift(-21)  # varianza realizada de t+1..t+21
fc=pd.Series(np.nan,index=df.index); idx=df.index
beta=None
for i in range(len(idx)):
    t=idx[i]
    if t<pd.Timestamp('2008-01-01'): continue
    if beta is None or i%21==0:
        # solo filas cuyo objetivo ya se conoce en t (terminó 21 días antes)
        tr=pd.concat([X,y.rename('y')],axis=1).iloc[:i-21].dropna()
        A=np.c_[np.ones(len(tr)),tr[['d','w','m']].values]; beta=np.linalg.lstsq(A,tr.y.values,rcond=None)[0]
    xv=X.iloc[i].values
    if not np.isnan(xv).any(): fc.iloc[i]=max(beta@np.r_[1,xv],1e-4)
vrp=(df.vix/100)**2-fc
med=vrp.expanding(252).median()
print('HAR: corr previsión vs realizada (2009-2026):',round(fc.loc['2009':].corr(y.loc['2009':]),3),' VRP media',round(vrp.loc['2009':].mean(),4),' VRP<0 %',round((vrp.loc['2009':]<0).mean()*100,1))
vr=df.vr
rlab=pd.Series(np.select([vr<0.90,vr<=1.0],['Bajo <0,90','Medio'],'Alto >1,00'),index=df.index)
vlab=pd.Series(np.where(vrp>med,'VRP alta','VRP baja'),index=df.index).where(vrp.notna())
O=df.O;C=df.C
f20=C.shift(-20)/O.shift(-1)-1; f5=C.shift(-5)/O.shift(-1)-1
T=pd.DataFrame({'r':rlab,'v':vlab,'f5':f5,'f20':f20}).loc['2009':'2026-11-30'].dropna()
g=T.groupby(['r','v']).agg(dias=('f20','size'),f5_media=('f5',lambda s:s.mean()*100),f20_media=('f20',lambda s:s.mean()*100),f20_P_sube=('f20',lambda s:(s>0).mean()*100),f20_p10=('f20',lambda s:np.percentile(s,10)*100))
print(g.round(2).to_string()); print('base 20d media',round(T.f20.mean()*100,2))
g.round(2).to_csv(OUT+'vrp_celdas.csv')
# descenso tras estrés: ratio bajó >0,10 en 10 días desde >1 y VRP alta
desc=(vr.rolling(10).max()>1.0)&(vr<vr.rolling(10).max()-0.10)
D=pd.DataFrame({'desc':desc,'v':vlab,'f20':f20}).loc['2009':'2026-11-30'].dropna()
print('Descendente tras estrés:',D[D.desc].groupby('v').f20.agg(['size','mean']).assign(mean=lambda x:x['mean']*100).round(2).to_dict())
# estrategia de la tabla (pesos fijados antes de mirar)
w=pd.Series(1.0,index=df.index)
w[(rlab=='Bajo <0,90')&(vlab=='VRP alta')]=1.25
w[(rlab=='Alto >1,00')&(vlab=='VRP baja')]=0.5
w[desc&(vlab=='VRP alta')]=1.25
w=w.where(vrp.notna(),1.0)
sr,wp=run(w); cash=df.cash.loc[START:END]; b,_=run(pd.Series(1.0,index=df.index))
st=stats(sr,wp,cash); st.update(dict(zip(['Alfa','Beta','t','p_alfa'],nw_alpha(sr,b,cash))))
print('Estrategia VRP x ratio:',{k:round(float(v),2) for k,v in st.items()})
L=sr.std()/b.std(); lv=L*b+(1-L)*np.where(L<=1,cash,df.fin.loc[START:END])
print('SPY a igual vol L=%.2f'%L,{k:round(float(v),2) for k,v in stats(pd.Series(lv,index=b.index),pd.Series(L,index=b.index),cash).items()})
for aa,bb in (('2009','2017'),('2018','2026')):
    s2,w2=run(w,aa,bb); b2,_=run(pd.Series(1.0,index=df.index),aa,bb); c2=df.cash.loc[aa:bb]
    print(aa,bb,'Sharpe VRP',round(stats(s2,w2,c2)['Sharpe'],2),'vs B&H',round(stats(b2,pd.Series(1.0,index=b2.index),c2)['Sharpe'],2))
rets['VRP x ratio']=sr; pd.to_pickle({'rets':rets,'df':df},'/tmp/vxs/state2.pkl')
