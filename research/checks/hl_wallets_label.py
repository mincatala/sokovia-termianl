# Hyperliquid wallets study (25 Dec 2026), step 'label'. Paths point at the scratch download folder /tmp/hlw (see hl_wallets_download.py).
import numpy as np,pandas as pd
S=pd.read_parquet('/tmp/hlw/work/wallet_stats.parquet'); S=S[S.n>=50].copy()
def lab(r):
    if r.maker>=0.75 and r.fills_day>=300: return 'market_maker'
    if r.fills_day>=1000 and r.maker<0.5: return 'fast_taker'
    if r.fills_day>=300: return 'hf_mixed'
    if (r.hold_h>=24) or (np.isnan(r.hold_h) and r.fills_day<20): return 'swing_directional'
    return 'intraday_discretionary'
S['style']=S.apply(lab,axis=1)
S['conc']=np.where(S.top_coin>=0.8,'one_coin','multi')
S.to_parquet('/tmp/hlw/work/wallet_styles.parquet')
g=S.groupby('style')
T=pd.DataFrame({'wallets':g.size(),'allTime_pnl_M':g.allTime_pnl.sum()/1e6,'med_allTime_M':g.allTime_pnl.median()/1e6,'month_pnl_M':g.month_pnl.sum()/1e6,
 'pos_month':g.month_pnl.apply(lambda s:(s>0).mean()),'fills_day':g.fills_day.median(),'maker':g.maker.median(),'hold_h':g.hold_h.median(),
 'majors':g.majors.median(),'hip3':g.hip3.mean(),'one_coin':g.top_coin.apply(lambda s:(s>=0.8).mean()),'short':g.short_share.median(),
 'win':g.win.median(),'gross_bp_ntlw':g.apply(lambda d:d.cpnl.sum()/d.ntl.sum()*1e4),'net_bp_ntlw':g.apply(lambda d:(d.cpnl.sum()-d.fee.sum())/d.ntl.sum()*1e4),
 'fee_bp':g.apply(lambda d:d.fee.sum()/d.ntl.sum()*1e4),'window_d':g.span_d.median()})
pd.set_option('display.width',250); print(T.round(2).to_string())
