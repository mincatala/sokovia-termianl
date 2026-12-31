exec(open('/tmp/vxs/m14.py').read().split("# --- proxy normalizado")[0])
vr=vix/vx3
a=spy.loc['2008-01-01':'2026-12-30']; m=signal(a.ac,vix.reindex(a.index),vr.reindex(a.index),1.05,1.0).reindex(a.index).fillna(False)
dates=[a.index[i] for i in dedup(list(np.flatnonzero(m.values)))]
rows=[]
for tk in ['spy','QQQ','IWM','DIA','EEM','FEZ','GLD','USO']:
    x=yh(tk).loc['2008-01-01':'2026-12-30']; ids=[x.index.get_loc(d) for d in dates if d in x.index]
    f=fwd(x,ids,(10,20)); b=fwd(x,list(range(63,len(x)-41)),(10,20))
    rows.append({'Activo':tk.upper(),'N':len(ids),'10d exc':f[10].mean()*100,'10d base':b[10].mean()*100,'20d exc':f[20].mean()*100,'20d base':b[20].mean()*100,'20d P':(f[20]>0).mean()*100})
T=pd.DataFrame(rows).set_index('Activo'); print(T.round(2).to_string()); T.round(2).to_csv(OUT+'m14_mismas_fechas.csv')
