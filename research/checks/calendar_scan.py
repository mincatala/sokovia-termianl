import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
y=pd.read_parquet('/mnt/project-files/research-hist/yahoo_daily.parquet')
y['d']=pd.to_datetime(y.ts,utc=True).dt.normalize(); y['ao']=y.o*y.ac/y.c
AC=y.pivot_table(index='d',columns='sym',values='ac').sort_index(); AO=y.pivot_table(index='d',columns='sym',values='ao').sort_index()
AC=AC['1993':]; AO=AO.reindex(AC.index)
idx=AC.index; s=pd.Series(idx,index=idx)
ym=idx.to_period('M'); pos_in_month=s.groupby(ym).cumcount().values; n_in_month=s.groupby(ym).transform('count').values
tdm=pos_in_month+1; tdm_end=n_in_month-pos_in_month   # 1 = last day
def show(name,mask,syms,ret='cc'):
    for sym in syms:
        r=(AC[sym].pct_change()) if ret=='cc' else (AO[sym].shift(-1)/AO[sym]-1)
        out=[]
        for a,b in (('1993','2008'),('2009','2017'),('2018','2025')):
            rr=r[a:b]; m=pd.Series(mask,index=idx)[a:b]
            if rr.notna().sum()<500: out.append('   n/a   '); continue
            i,o=rr[m].mean()*1e4,rr[~m].mean()*1e4; t=(rr[m].mean()-rr[~m].mean())/np.sqrt(rr[m].var()/m.sum()+rr[~m].var()/(~m).sum())
            out.append(f'{a}-{b}: in {i:+5.1f} out {o:+5.1f} t {t:+.1f}')
        print(f'{name:22s}{sym:5s}',' | '.join(out))
syms=['SPY','QQQ','IWM','TLT','IEF','GLD','EEM']
show('turn of month (-1..+3)',(tdm_end<=1)|(tdm<=3),syms)
show('month-end last 3d',(tdm_end<=3),syms)
show('mid-month 8-14 td', (tdm>=8)&(tdm<=14),syms)
dow=idx.dayofweek
show('Monday',dow==0,syms); show('Friday',dow==4,syms)
# pre-holiday: day before a gap >= 3 calendar days not weekend
gap=pd.Series(idx,index=idx).shift(-1)-pd.Series(idx,index=idx)
show('pre-holiday',((gap.dt.days>=2)&(dow!=4))|((gap.dt.days>=4)&(dow==4)),syms)
