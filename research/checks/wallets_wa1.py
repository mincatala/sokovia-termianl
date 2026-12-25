import pandas as pd, numpy as np, re
H='/tmp/sokodb/hist/'
LB=pd.read_parquet(H+'pm_lb.parquet'); P=pd.read_parquet(H+'pm_wallet_pos.parquet'); T=pd.read_parquet(H+'pm_wallet_trades7d.parquet'); S=pd.read_parquet(H+'pm_wallet_stats.parquet')
print(len(P),'positions',P.wallet.nunique(),'wallets |',len(T),'fills 7d'); print(P.status.value_counts())
def cat(s):
    s=(s or '').lower()
    if re.search(r'updown|up-or-down', s): return 'crypto up/down'
    if re.search(r'bitcoin|btc|ethereum|eth-|solana|xrp|crypto|doge|hype', s): return 'crypto price'
    if re.search(r'nba|nfl|nhl|mlb|epl|ucl|laliga|la-liga|serie|bundesliga|ligue|fifwc|fifa|uefa|mls|atp|wta|itf|tennis|ufc|boxing|cs2|lol-|dota|valorant|val-|cricket|ipl|f1-|golf|pga|ncaa|cbb|cfb|wnba|euroleague|efl|soccer|spread|total|-vs-|kbo|npb|afl|nrl|rugby', s): return 'sports'
    if re.search(r'temperature|weather|rain|snow|hurricane', s): return 'weather'
    if re.search(r'fed-|fomc|rate|cpi|inflation|gdp|jobs|payroll|unemployment|recession|treasury|yield', s): return 'economics'
    if re.search(r'elect|president|senate|house|governor|mayor|trump|biden|vance|harris|primary|parliament|prime-minister|pm-|vote|poll|nominee|cabinet|congress|supreme', s): return 'politics'
    if re.search(r'war|ceasefire|russia|ukraine|israel|iran|china|taiwan|gaza|nato|strike|invade', s): return 'geopolitics'
    if re.search(r'stock|spx|nasdaq|tesla|nvidia|apple|earnings|ipo|aapl|tsla|nvda|s-p-500|close-above', s): return 'finance'
    if re.search(r'mention|say|tweet|elon|musk-|post', s): return 'mentions'
    return 'other'
P['cat']=[cat((a or '')+' '+(b or '')) for a,b in zip(P.event_slug,P.slug)]
P['cost']=P.total_cost_usdc.fillna(0).clip(lower=0)
P['hold_h']=(P.last_event_at-P.first_entry_at)/3600
end=pd.to_datetime(P.end_date,errors='coerce',utc=True)
P['lead_d']=((end-pd.Timestamp(0,tz='UTC')).dt.total_seconds()-P.first_entry_at)/86400
P.to_parquet('/tmp/w/P.parquet')
print('\nPnL by category (all studied wallets, resolved positions):')
c=P.groupby('cat').agg(pos=('pnl' if 'pnl' in P else 'total_pnl','size'),pnl=('total_pnl','sum'),cost=('cost','sum'),win=('total_pnl',lambda x:(x>0).mean()))
c['roi %']=100*c.pnl/c.cost; print(c.sort_values('pnl',ascending=False).round(2).to_string())
