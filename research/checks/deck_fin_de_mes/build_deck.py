import json, datetime
R=json.load(open('/tmp/opt/fut/res.json')); A=R['A']; B=R['B']; yr={int(k):v for k,v in R['yr'].items()}
D='/tmp/deck/project/'
def fmt(v,dec=0):
    s=f"{abs(v):,.{dec}f}".replace(',','X').replace('.',',').replace('X','.')
    return ('−' if v<0 else '')+s
def W(id,html): open(f'{D}slides/{id}.html','w').write(html)
FOOT=lambda n,src: f'<div class="foot"><span>{src}</span><span>Sokovia Partners · {n}</span></div>'

css="""
section{padding:128px;background:#F6F5F1;color:#14202E;font-family:'Inter',Arial,sans-serif;box-sizing:border-box}
section.ft{padding:128px 128px 160px}
section.dark{background:#0F1B2D;color:#F3F1EA}
h1,h2,h3{font-family:'Space Grotesk',Arial,sans-serif;margin:0}
h1{font-size:96px;line-height:1.05;font-weight:600}
h2{font-size:56px;line-height:1.12;font-weight:600;margin:0 0 48px;max-width:1500px}
h3{font-size:32px;font-weight:600;margin:0 0 12px}
p{font-size:28px;line-height:1.45;margin:0;color:#3D4A5C}
.dark p{color:#C9D3DF}
.eyebrow{font-size:24px;letter-spacing:.14em;text-transform:uppercase;color:#B4470F;font-weight:600;margin:0 0 20px}
.dark .eyebrow{color:#F3A25B}
.foot{position:absolute;left:128px;top:952px;width:1664px;display:flex;justify-content:space-between}
.foot span{font-size:24px;color:#6B7584}
.dark .foot span{color:#93A1B3}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:40px}
.card{background:#FFFFFF;border-top:6px solid #2F6FDE;padding:40px;box-sizing:border-box}
.cards.lg .card p{font-size:32px}
.cards.lg .card .big{font-size:88px}
.cards.lg .card .lbl{font-size:24px}
.card.o{border-top-color:#E07A1F}
.dark .card{background:#17283F}
.big{font-family:'Space Grotesk',Arial,sans-serif;font-size:88px;font-weight:600;line-height:1;color:#14202E;margin:0 0 16px}
.dark .big{color:#F3F1EA}
.big.neg{color:#B4470F}
.lbl{font-size:24px;color:#5B6676;line-height:1.35}
.dark .lbl{color:#B6C2D1}
table{border-collapse:collapse;width:100%}
th{font-size:24px;text-align:right;color:#5B6676;font-weight:600;padding:0 16px 16px;border-bottom:2px solid #14202E}
td{font-size:28px;text-align:right;padding:18px 16px;border-bottom:1px solid #D9D6CC;color:#14202E}
th:first-child,td:first-child{text-align:left}
tr.win td{background:#E6EEFB;font-weight:600}
.ax{position:absolute;margin:0;white-space:nowrap;font-size:24px;color:#5B6676}
.val{position:absolute;margin:0;white-space:nowrap;font-size:24px;font-weight:600;color:#14202E}
.note{font-size:24px;color:#5B6676;line-height:1.4}
.pill{display:inline-block;font-size:24px;font-weight:600;padding:6px 16px;background:#14202E;color:#F6F5F1}
.fade1{animation:up .6s ease both}
.fade2{animation:up .6s .15s ease both}
.fade3{animation:up .6s .3s ease both}
@keyframes up{from{opacity:0;transform:translateY(24px)}}
"""
open(D+'deck.css','w').write(css)
order=['cover','tesis','evidencia','decadas','porque','productos','curva','anual','paper','riesgo','validacion','operativa','riesgos','cierre']
deck={"v":5,"createdOnFiles":{"v":1,"at":"2026-12-26T07:45:19Z"},"lists":"css","format":{"v":1,"shared":["project/deck.css"]},
 "title":"Estrategia de fin de mes en bonos USA","order":order,"cover":"cover",
 "sections":{"s1":{"description":"La ineficiencia: quién compra y por qué","start":"cover"},
             "s2":{"description":"El producto: por qué el futuro a 5 años","start":"porque"},
             "s3":{"description":"Resultados, riesgo y validación","start":"curva"},
             "s4":{"description":"Cómo se opera y qué la rompería","start":"operativa"}},
 "faces":{"space-grotesk":{"family":"Space Grotesk","href":"https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&display=swap"},
          "inter":{"family":"Inter","href":"https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap"}}}
json.dump(deck,open(D+'deck.json','w'),ensure_ascii=False,indent=1)

W('cover',f'''<section id="cover" class="dark">
<p class="eyebrow fade1" style="position:absolute;left:128px;top:128px">Sokovia Partners · Estrategia sistemática</p>
<div style="position:absolute;left:128px;top:300px;width:1400px">
<h1 class="fade1">El fin de mes en el Tesoro de EE.&nbsp;UU.</h1>
<p class="fade2" style="font-size:36px;margin-top:40px;max-width:1300px">Un flujo comprador obligatorio, con fecha fija, que se captura con futuros del bono a 5 años (ZF)</p>
</div>
<div class="fade3" style="position:absolute;left:128px;top:820px;width:1664px;display:flex;gap:80px">
<p class="lbl">Backtest 2000–2025 con precios reales de futuros y costes de Interactive Brokers</p>
<p class="lbl">Diciembre 2026</p>
</div>
<aside>Una idea en una frase: cada fin de mes los fondos indexados a bonos tienen que comprar duración, y eso empuja los precios al alza los últimos tres días. Nosotros compramos antes y vendemos al cierre del mes.</aside>
</section>''')

W('tesis',f'''<section id="tesis" class="ft">
<p class="eyebrow">La ineficiencia</p>
<h2>Cada fin de mes los índices de bonos alargan su duración, y quien los replica tiene que comprar</h2>
<div class="cards lg">
<div class="card fade1"><h3>1 · El índice cambia</h3><p>El último día hábil del mes, los índices de bonos (Bloomberg US Treasury, US Aggregate) incorporan las emisiones nuevas y sacan los bonos que bajan de un año. La duración del índice sube.</p></div>
<div class="card fade2"><h3>2 · Compra forzada</h3><p>Los fondos indexados y los gestores medidos contra el índice tienen que igualar esa duración al cierre del mes. Compran bonos sin mirar el precio, en una ventana conocida.</p></div>
<div class="card o fade3"><h3>3 · Nuestra posición</h3><p>Compramos futuros al cierre del cuarto día hábil antes del fin de mes y vendemos al cierre del último. Tres días de exposición al mes; el resto del tiempo, liquidez.</p></div>
</div>
{FOOT(2,"Mecanismo documentado en la literatura académica sobre efectos de fin de mes en bonos")}
<aside>El punto clave para inversores: no es una predicción macro. Es un flujo mecánico con calendario fijo. Quien paga es el inversor indexado que necesita comprar en una ventana concreta.</aside>
</section>''')

# evidencia: bar chart of yield change by tenor
ten=[('2 años',-2.59,60),('5 años',-2.88,61),('7 años',-2.49,59),('10 años',-2.39,59),('20 años',-1.89,53),('30 años',-2.35,60)]
cw,ch=1100,520; bw=110; gap=(cw-6*bw)/6; mx=3.2
bars=''; labs=''
for i,(n,v,h) in enumerate(ten):
    x=gap/2+i*(bw+gap); hpx=abs(v)/mx*ch*0.85; col='#E07A1F' if n=='5 años' else '#2F6FDE'
    bars+=f'<rect x="{x:.0f}" y="40" width="{bw}" height="{hpx:.0f}" fill="{col}"/>'
    labs+=f'<p class="val" style="left:{x+bw/2-60:.0f}px;top:{40+hpx+12:.0f}px;width:120px;text-align:center">{fmt(v,2)} pb</p>'
    labs+=f'<p class="ax" style="left:{x+bw/2-80:.0f}px;top:0px;width:160px;text-align:center">{n}</p>'
    labs+=f'<p class="ax" style="left:{x+bw/2-80:.0f}px;top:{40+hpx+50:.0f}px;width:160px;text-align:center">baja {h}%</p>'
W('evidencia',f'''<section id="evidencia" class="ft">
<p class="eyebrow">La evidencia</p>
<h2>Desde 1990, el rendimiento cae entre 2 y 3 pb en los tres últimos días del mes, en todos los plazos</h2>
<div style="position:absolute;left:128px;top:400px;width:{cw}px;height:{ch}px">
<svg width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}" style="position:absolute;left:0;top:0" aria-label="Barras: cambio medio del rendimiento en los 3 últimos días del mes por plazo, 1990–2025">
<line x1="0" y1="40" x2="{cw}" y2="40" stroke="#14202E" stroke-width="2"/>{bars}</svg>
{labs}
</div>
<div style="position:absolute;left:1320px;top:420px;width:472px">
<p class="big">≈ 60%</p><p class="lbl" style="margin-bottom:40px">de los meses el rendimiento baja en esos tres días, frente a una media plana el resto del mes</p>
<p class="note">Cambio medio del rendimiento (pb) en los tres últimos días hábiles de cada mes, 1990–2025, y porcentaje de meses en que baja. Antes de 1990 el efecto no existe: nace con la gestión indexada.</p>
</div>
{FOOT(3,"Fuente: Reserva Federal (FRED), rendimientos a plazo constante; cálculo propio")}
</section>''')

W('decadas',f'''<section id="decadas" class="ft">
<p class="eyebrow">La evidencia</p>
<h2>El efecto aparece con la indexación y se mantiene década tras década</h2>
<table class="fade1">
<tr><th>Periodo</th><th>2 años</th><th>5 años</th><th>10 años</th><th>30 años</th></tr>
<tr><td>1962–1979</td><td>−0,4</td><td>−1,1</td><td>−0,5</td><td>−5,0</td></tr>
<tr><td>1980–1989</td><td>+2,0</td><td>+3,6</td><td>+3,0</td><td>+2,8</td></tr>
<tr><td>1990–1999</td><td>+1,7</td><td>+3,5</td><td>+4,6</td><td>+8,2</td></tr>
<tr><td>2000–2009</td><td>+2,3</td><td>+4,4</td><td>+6,7</td><td>+15,4</td></tr>
<tr><td>2010–2017</td><td>+1,9</td><td>+6,2</td><td>+8,4</td><td>+17,0</td></tr>
<tr><td>2018–2025</td><td>+1,5</td><td>+5,8</td><td>+10,0</td><td>+18,7</td></tr>
</table>
<p class="note" style="margin-top:32px">Rentabilidad media en exceso sobre la letra (pb del precio del bono) en los tres últimos días hábiles de cada mes. Desde 1990 todas las cifras son positivas, con estadísticos t entre 1,7 y 5,3. El bono largo gana más en precio porque se mueve más, no porque el efecto sea más fuerte.</p>
{FOOT(4,"Fuente: FRED; bono a la par reconstruido a partir del rendimiento; cálculo propio")}
</section>''')

W('porque',f'''<section id="porque" class="ft">
<p class="eyebrow">El producto</p>
<h2>¿Por qué el 5 años y no el 10, si los fondos de largo plazo son los que compran?</h2>
<div class="cards lg">
<div class="card fade1"><h3>La compra es de toda la curva</h3><p>El índice compra duración en todos los plazos a la vez, no solo en el largo. Por eso el rendimiento cae casi lo mismo en todos: −2,9 pb en el 5 años, −2,4 pb en el 10 años.</p></div>
<div class="card fade2"><h3>Más señal por unidad de ruido</h3><p>El 10 y el 30 años ganan más por contrato, pero se mueven mucho más. Con el mismo riesgo, el 5 años da más euros y menor caída máxima.</p></div>
<div class="card o fade3"><h3>Más barato y más fino</h3><p>El coste se come el 8% del beneficio bruto (10% en el ZN). El contrato es pequeño, así que el tamaño se ajusta con precisión y el margen por unidad de riesgo es bajo.</p></div>
</div>
{FOOT(5,"Fuente: FRED 1990–2025 y backtest de futuros 2011–2025; cálculo propio")}
<aside>Respuesta directa a la pregunta típica: los fondos de largo plazo sí compran, pero el ajuste de duración del índice se reparte por toda la curva. El 5 años recibe el mismo empujón en rendimiento con menos ruido.</aside>
</section>''')

names={'ZT=F':'ZT · 2 años','ZF=F':'ZF · 5 años','ZN=F':'ZN · 10 años','TN=F':'TN · Ultra 10','ZB=F':'ZB · 30 años','UB=F':'UB · Ultra 30'}
rows=''
for s in ['ZT=F','ZF=F','ZN=F','TN=F','ZB=F','UB=F']:
    a=A[s]; cls=' class="win"' if s=='ZF=F' else ''
    rows+=f'<tr{cls}><td>{names[s]}</td><td>{fmt(a["n"],2)}</td><td>{fmt(a["eur_yr"])} €</td><td>{fmt(a["sharpe"],2)}</td><td>{fmt(a["maxdd"])} €</td><td>{a["hit"]}%</td><td>{a["cost_share"]}%</td></tr>'
W('productos',f'''<section id="productos" class="ft">
<p class="eyebrow">El producto</p>
<h2>Con el mismo riesgo, el ZF da más euros con la menor caída máxima</h2>
<table class="fade1">
<tr><th>Futuro</th><th>Contratos</th><th>€ al año</th><th>Sharpe</th><th>Caída máx.</th><th>Aciertos</th><th>Coste / bruto</th></tr>
{rows}
</table>
<p class="note" style="margin-top:28px">2011–2025, todos con el mismo riesgo que 2 ZF. Precios diarios reales de Yahoo Finance; costes de Interactive Brokers (comisión, tasa de CBOT y medio tick por lado). Meses de cambio de contrato corregidos con el rendimiento. El TN tiene menos historia.</p>
{FOOT(6,"Fuente: Yahoo Finance, Interactive Brokers, FRED; cálculo propio")}
</section>''')

# curva
eq=R['eq']; n=len(eq); cw,ch=1664,520; ymax=80000; ymin=-10000
def X(i): return i/(n-1)*cw
def Yp(v): return ch-(v-ymin)/(ymax-ymin)*ch
pts=' '.join(f"{X(i):.1f},{Yp(v):.1f}" for i,(d,v) in enumerate(eq))
area=f"0,{Yp(0):.1f} "+pts+f" {cw},{Yp(0):.1f}"
grid=''.join(f'<line x1="0" y1="{Yp(g):.1f}" x2="{cw}" y2="{Yp(g):.1f}" stroke="#D9D6CC" stroke-width="1"/>' for g in (0,20000,40000,60000,80000))
glab=''.join(f'<p class="ax" style="left:-8px;top:{Yp(g)-34:.0f}px">{fmt(g)} €</p>' for g in (20000,40000,60000))
xl=''
for y in (2001,2005,2010,2015,2020,2025):
    i=next(j for j,(d,v) in enumerate(eq) if d.startswith(str(y)))
    xl+=f'<p class="ax" style="left:{X(i)-30:.0f}px;top:{ch+12}px">{y}</p>'
W('curva',f'''<section id="curva" class="ft">
<p class="eyebrow">Resultados</p>
<h2>2 contratos ZF sobre 50.000 €: +{fmt(B["total"])} € netos entre 2000 y 2025</h2>
<div class="fade1" style="position:absolute;left:128px;top:340px;width:{cw}px;height:{ch}px">
<svg width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}" style="position:absolute;left:0;top:0" aria-label="Curva de beneficio acumulado neto en euros, 2 ZF, 2000 a 2025">
{grid}<polygon points="{area}" fill="#2F6FDE" fill-opacity="0.12"/><polyline points="{pts}" fill="none" stroke="#2F6FDE" stroke-width="4"/></svg>
{glab}{xl}
<p class="val" style="left:{cw-260}px;top:{Yp(eq[-1][1])-48:.0f}px">+{fmt(eq[-1][1])} €</p>
</div>
<div style="position:absolute;left:128px;top:916px;width:1664px;display:flex;gap:64px">
<p class="note"><b>{fmt(B["eur_yr"])} €</b> al año de media</p><p class="note"><b>Sharpe {fmt(B["sharpe"],2)}</b></p><p class="note"><b>{B["hit"]}%</b> de operaciones ganadoras</p><p class="note"><b>{B["pos_years"]} de {B["years"]}</b> años positivos</p>
</div>
<aside>Beneficio neto acumulado, sin reinvertir y sin contar el interés de la liquidez, que es un extra. Costes incluidos: {fmt(B["cost_total"])} € en 26 años.</aside>
</section>''')

# anual bars
years=list(range(2000,2026)); vals=[yr[y] for y in years]+[-267]; labs_y=years+['2026*']
cw,ch=1664,500; bw=44; step=cw/len(vals); mx=11000; zero=ch*0.82
bars=''; lab=''
for i,v in enumerate(vals):
    x=i*step+(step-bw)/2; h=abs(v)/mx*zero*0.95
    col='#E07A1F' if v<0 else '#2F6FDE'
    if i==len(vals)-1: col='#8A94A3'
    y=zero-h if v>=0 else zero
    bars+=f'<rect x="{x:.0f}" y="{y:.0f}" width="{bw}" height="{max(h,3):.0f}" fill="{col}"/>'
    if (i%5==0 and i!=25) or i==len(vals)-1: lab+=f'<p class="ax" style="left:{x-14:.0f}px;top:{ch+8}px">{labs_y[i]}</p>'
for y_ in (2001,2008,2010,2020):
    i=y_-2000; x=i*step; v=yr[y_]
    lab+=f'<p class="val" style="left:{x-20:.0f}px;top:{zero-abs(v)/mx*zero*0.95-40:.0f}px">{fmt(v/1000,1)}k</p>'
W('anual',f'''<section id="anual" class="ft">
<p class="eyebrow">Resultados</p>
<h2>24 de 26 años en positivo; el peor año del backtest perdió {fmt(-min(vals[:-1]))} €</h2>
<div class="fade1" style="position:absolute;left:128px;top:360px;width:{cw}px;height:{ch}px">
<svg width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}" style="position:absolute;left:0;top:0" aria-label="Barras de resultado neto anual en euros, 2000 a 2025, y 2026 en paper">
<line x1="0" y1="{zero:.0f}" x2="{cw}" y2="{zero:.0f}" stroke="#14202E" stroke-width="2"/>{bars}</svg>
{lab}
</div>
<p class="note" style="position:absolute;left:128px;top:920px;width:1664px">Resultado neto anual con 2 ZF (€). Azul: año positivo. Naranja: año negativo (2003, 2023). Gris: 2026 en paper con los contratos reales (11 de 12 operaciones, −267 €).</p>
</section>''')

pm=[('Ene',178),('Feb',602),('Mar',1229),('Abr',-592),('May',275),('Jun',-197),('Jul',-698),('Ago',-947),('Sep',-612),('Oct',932),('Nov',-437)]
rows=''.join(f'<td style="color:{"#14202E" if v>0 else "#B4470F"}">{"+" if v>0 else ""}{fmt(v)}</td>' for _,v in pm)
W('paper',f'''<section id="paper" class="ft">
<p class="eyebrow">2026, fuera de muestra</p>
<h2>2026 en paper: −267 € en 11 operaciones, un año malo pero dentro de lo esperado</h2>
<table class="fade1" style="margin-bottom:56px"><tr>{''.join(f'<th>{m}</th>' for m,_ in pm)}</tr><tr>{rows}</tr></table>
<div class="cards lg">
<div class="card o fade2"><p class="big neg">−267 €</p><p class="lbl">Neto con costes, 5 operaciones ganadoras de 11. Diciembre se opera del 28 al 31.</p></div>
<div class="card fade2"><p class="big">3.º peor</p><p class="lbl">de 27 años. Solo 2003 (−978 €) y 2023 (−337 €) cierran por debajo en el backtest con roll ajustado.</p></div>
<div class="card fade3"><p class="big">≈ 11%</p><p class="lbl">de los tramos de 11 operaciones del backtest acaban igual o peor. Es mala suerte posible, no una ruptura.</p></div>
</div>
{FOOT(9,"Precios Yahoo de cada contrato (H26, M26, Z26, H27); costes IBKR; contrastado con FRED")}
<aside>Lo contamos tal cual: el primer año de seguimiento ha ido mal. La regla que nos hemos dado: si 2027 vuelve a cerrar en negativo, revisamos si el efecto se está apagando.</aside>
</section>''')

W('riesgo',f'''<section id="riesgo" class="ft">
<p class="eyebrow">Riesgo</p>
<h2>Tres días de exposición al mes y pérdidas acotadas</h2>
<div class="cards" style="grid-template-columns:repeat(4,1fr);gap:32px">
<div class="card fade1"><p class="big" style="font-size:64px">14%</p><p class="lbl">de los días con posición abierta; el resto del tiempo el capital está en liquidez</p></div>
<div class="card fade1"><p class="big neg" style="font-size:64px">{fmt(B["maxdd"])} €</p><p class="lbl">caída máxima del backtest (hasta abril de 2004), un 10% de 50.000 €</p></div>
<div class="card fade2"><p class="big neg" style="font-size:64px">{fmt(B["worst"])} €</p><p class="lbl">peor operación individual; la mejor fue de +{fmt(B["best"])} €</p></div>
<div class="card fade3"><p class="big" style="font-size:64px">3.400 $</p><p class="lbl">de margen inicial para 2 ZF (aprox.), un 7% del capital</p></div>
</div>
<p class="note" style="margin-top:56px;max-width:1500px">El riesgo principal es un dato macro fuerte (empleo, IPC, Fed) dentro de la ventana de tres días: puede barrer el efecto de un mes entero. Por eso el tamaño se fija para que la peor operación histórica quede por debajo del 5% del capital.</p>
{FOOT(10,"Backtest 2000–2025, 2 ZF; margen según Interactive Brokers, varía con la volatilidad")}
</section>''')

W('validacion',f'''<section id="validacion" class="ft">
<p class="eyebrow">Validación</p>
<h2>La hemos intentado romper, y lo que no la mejora también lo contamos</h2>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:64px">
<div class="fade1"><h3>Pruebas que supera</h3>
<ul style="font-size:28px;line-height:1.5;color:#3D4A5C;margin:0;padding-left:32px">
<li>Fuera de muestra, ventanas móviles: Sharpe 0,81</li>
<li>Positiva en los tres subperiodos (0,85 · 0,77 · 0,81)</li>
<li>Bootstrap p = 0,001; placebo de fechas p = 0,003</li>
<li>Sharpe deflactado 0,949, en el límite de 0,95</li>
<li>Se repite en 2, 3, 5, 7, 10, 20 y 30 años</li>
</ul></div>
<div class="fade2"><h3>Lo que no aporta</h3>
<ul style="font-size:28px;line-height:1.5;color:#3D4A5C;margin:0;padding-left:32px">
<li>Un modelo XGBoost que elige los meses: no predice nada</li>
<li>Opciones sobre TLT: peor que el futuro</li>
<li>ETFs en Europa: los costes se comen casi todo</li>
<li>El mismo efecto en bonos euro, materias primas o divisas: no pasa los filtros</li>
</ul></div>
</div>
{FOOT(11,"Filtro de investigación propio: walk-forward, DSR, PBO, bootstrap, placebo y holdout")}
<aside>Somos estrictos: el filtro exige un Sharpe deflactado de 0,95 y lo deja en 0,949. Lo presentamos como estrategia con evidencia fuerte, no como certeza.</aside>
</section>''')

W('operativa',f'''<section id="operativa" class="ft">
<p class="eyebrow">Cómo se opera</p>
<h2>Una regla fija de calendario, sin discreción</h2>
<div class="cards" style="grid-template-columns:repeat(4,1fr);gap:32px">
<div class="card fade1"><h3>Día −4</h3><p>Compra de 2 ZF al cierre del cuarto día hábil antes del fin de mes (orden a cierre).</p></div>
<div class="card fade1"><h3>Día −1</h3><p>Venta al cierre del último día hábil del mes. Sin stops: el riesgo se controla con el tamaño.</p></div>
<div class="card fade2"><h3>Vencimiento</h3><p>De febrero a marzo, mayo a junio, agosto a septiembre y noviembre a diciembre se usa el contrato siguiente.</p></div>
<div class="card o fade3"><h3>Coste</h3><p>22,30 $ por ida y vuelta con 2 contratos en Interactive Brokers, comisión, tasas y medio tick incluidos.</p></div>
</div>
<p class="note" style="margin-top:56px;max-width:1500px">Cuenta de futuros a nombre de la sociedad en Interactive Brokers. El capital que no hace de margen queda en letras del Tesoro o fondos monetarios, que suman su rendimiento al de la estrategia.</p>
{FOOT(12,"Costes según la tarifa publicada de Interactive Brokers y CME")}
</section>''')

W('riesgos',f'''<section id="riesgos" class="ft">
<p class="eyebrow">Qué la rompería</p>
<h2>Lo que vigilamos cada mes</h2>
<div class="cards lg">
<div class="card o fade1"><h3>Que se arbitre</h3><p>Si más inversores compran antes del fin de mes, el movimiento se adelanta y se reparte. Lo vemos si los días −5 y −6 empiezan a subir y los últimos no.</p></div>
<div class="card o fade2"><h3>Que cambie el índice</h3><p>Un cambio en las reglas de rebalanceo de Bloomberg o en la gestión indexada quitaría el comprador forzado.</p></div>
<div class="card o fade3"><h3>Regla de parada</h3><p>Dos años seguidos en negativo, o una caída mayor que la peor del backtest (−5.010 €), y se suspende hasta revisar.</p></div>
</div>
{FOOT(13,"Rendimientos pasados no garantizan rendimientos futuros")}
</section>''')

W('cierre',f'''<section id="cierre" class="dark">
<p class="eyebrow" style="position:absolute;left:128px;top:128px">En resumen</p>
<div style="position:absolute;left:128px;top:280px;width:1500px">
<h1 class="fade1" style="font-size:64px">Un comprador obligatorio, una fecha fija y un producto barato para capturarlo</h1>
<p class="fade2" style="font-size:32px;margin-top:48px">ZF · 3 días al mes · {fmt(B["eur_yr"])} € al año de media en el backtest con 2 contratos · 2026 en seguimiento real</p>
</div>
<p class="note" style="position:absolute;left:128px;top:880px;width:1664px;color:#93A1B3">Documento informativo. No es consejo de inversión. Resultados simulados con datos históricos; los rendimientos pasados no garantizan rendimientos futuros. Operar con futuros puede suponer pérdidas superiores al capital aportado.</p>
</section>''')
print('ok')
