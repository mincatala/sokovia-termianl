import pandas as pd,numpy as np,os
X=pd.read_pickle(os.path.expanduser('~/orb/X.pkl')); X=X[X.day>='2011-01-01']
X['R_gross']=(X.pnl_close+0.04+0.04)/X.R1; X['cost_R']=0.08/X.R1
X['P']=np.where(X.day<'2020-01-01','2011-19','2020-26')
print('Bruto (sin costes) Exp R:',X.groupby('P').R_gross.mean().round(3).to_dict(),' · coste medio en R:',X.groupby('P').cost_R.mean().round(3).to_dict(),' · R1 medio $:',X.groupby('P').R1.mean().round(2).to_dict())
X['hora']=X.t_entry.str[:2].astype(int)
X['gapdir']=np.sign(X.gap_pct)*X.side  # +1 ruptura a favor del gap
feats={'Rango ORB / ATR14':'orb_atr','Volumen 15 min relativo':'rvol','|Gap| %':'absgap','Coste en R':'cost_R'}
X['absgap']=X.gap_pct.abs()
pd.set_option('display.width',220)
for lab,c in feats.items():
    X['q']=X.groupby('P')[c].transform(lambda s:pd.qcut(s,5,labels=False,duplicates='drop'))
    t=X.pivot_table(index='q',columns='P',values='R_close',aggfunc='mean').round(3); print('\n',lab,'(Exp R neta por quintil, 0 = bajo)'); print(t.to_string())
print('\nRuptura a favor del gap (+1) o en contra (−1):'); print(X.pivot_table(index='gapdir',columns='P',values='R_close',aggfunc=['mean','size']).round(3).to_string())
print('\nHora de entrada:'); print(X.pivot_table(index='hora',columns='P',values='R_close',aggfunc=['mean','size']).round(3).to_string())
print('\nSalidas por motivo 2020-26:',X[X.P=='2020-26'].why_close.value_counts().to_dict())
