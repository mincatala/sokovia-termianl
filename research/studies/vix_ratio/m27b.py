exec(open('/tmp/vxs/m27.py').read().split("POL=[")[0].split("P('== M26 contrastes")[0])
src=open('/tmp/vxs/m27.py').read(); exec(src[src.index('def harvest('):src.index('rows=[];SR={}')])
rng=np.random.default_rng(3)
for assets,lab in [(['SPY'],'SPY'),(['QQQ'],'QQQ'),(['IWM'],'IWM'),(['SPY','QQQ','IWM','GLD','TLT'],'5 ETF')]:
    a,_=harvest(assets,POL[6],'2008-01-01','2026-12-30'); b,_=harvest(assets,'diario','2008-01-01','2026-12-30')
    for c in (3e-4,5e-4):
        a3,_=harvest(assets,POL[6],'2008-01-01','2026-12-30',cost={k:c for k in assets}); m3,_=harvest(assets,'mensual','2008-01-01','2026-12-30',cost={k:c for k in assets}); d3,_=harvest(assets,'diario','2008-01-01','2026-12-30',cost={k:c for k in assets})
        print(lab,f'coste {c*1e4:.0f} pb: cond−mensual {(a3-m3).mean()*25200:+.3f}  diario−mensual {(d3-m3).mean()*25200:+.3f}')
    d=(a-b); print(lab,'cond − diario (1 pb): %+.3f pts/año'%(d.mean()*25200))
    m,_=harvest(assets,'mensual','2008-01-01','2026-12-30'); dd=(b-m)
    print(lab,'diario − mensual por mitades: 08-16 %+.3f · 17-26 %+.3f'%(dd.loc[:'2016'].mean()*25200,dd.loc['2017':].mean()*25200))
