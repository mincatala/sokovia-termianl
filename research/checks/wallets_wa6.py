import pandas as pd, numpy as np
Q=pd.read_parquet('/tmp/w/Q.parquet'); F=pd.read_parquet('/tmp/w/F.parquet')
Q=Q.join(F.arch,on='wallet')
Q['half']=Q.groupby('wallet').last_event_at.transform(lambda x:np.where(x>x.median(),'H2','H1'))
h=Q.groupby(['wallet','half']).apply(lambda g:pd.Series({'roi':g.total_pnl.sum()/max(g.cost.sum(),1),'pnl':g.total_pnl.sum(),'n':len(g)})).unstack()
h=h[(h['n']['H1']>=30)&(h['n']['H2']>=30)]
h['arch']=F.arch.reindex(h.index)
out=[]
for a,g in h.groupby('arch'):
    r1,r2=g['roi']['H1'],g['roi']['H2']
    out.append((a,len(g),r1.rank().corr(r2.rank()),(r2>0).mean(),(r2[r1>0]>0).mean(),r2.median(),g['pnl']['H2'].sum()/1e6))
print(pd.DataFrame(out,columns=['arch','wallets(>=30 pos each half)','spearman ROI H1-H2','share +H2','share +H2 | +H1','median ROI H2','PnL H2 M$']).round(3).to_string())
# category-level persistence: wallet x category with >=30 positions per half
qc=Q.groupby(['wallet','cat','half']).apply(lambda g:pd.Series({'roi':g.total_pnl.sum()/max(g.cost.sum(),1),'n':len(g)})).unstack()
qc=qc[(qc['n']['H1']>=30)&(qc['n']['H2']>=30)]
print('\nwallet x category persistence:')
print(qc.groupby(level='cat').apply(lambda g:pd.Series({'pairs':len(g),'spearman':g['roi']['H1'].rank().corr(g['roi']['H2'].rank()),'share +H2':(g['roi']['H2']>0).mean(),'median ROI H2':g['roi']['H2'].median()})).round(3).to_string())
