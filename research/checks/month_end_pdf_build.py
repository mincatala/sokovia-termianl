import pickle,pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
D=pickle.load(open('/tmp/pdf/data.pkl','rb')); S=D['S']
st=getSampleStyleSheet()
H1=ParagraphStyle('h1',parent=st['Heading1'],fontSize=17,textColor=colors.HexColor('#191919'),spaceAfter=6)
H2=ParagraphStyle('h2',parent=st['Heading2'],fontSize=12.5,textColor=colors.HexColor('#191919'),spaceBefore=10,spaceAfter=4)
P=ParagraphStyle('p',parent=st['BodyText'],fontSize=9.3,leading=13)
SM=ParagraphStyle('sm',parent=P,fontSize=7.8,textColor=colors.HexColor('#666'),leading=10)
MES=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
fd_=lambda d:f"{d.day:02d} {MES[d.month-1]} {d.year}"
fm_=lambda d:f"{MES[d.month-1]} {d.year}"
CELL=ParagraphStyle('c',parent=st['BodyText'],fontSize=8.2,leading=10)
eur=lambda x:f"{x:+,.0f} €".replace(',','.')
eu0=lambda x:f"{x:,.0f} €".replace(',','.')
def tbl(rows,widths=None,hdr=True):
    t=Table(rows,colWidths=widths,hAlign='LEFT')
    sty=[('FONT',(0,0),(-1,-1),'Helvetica',8.2),('LINEBELOW',(0,0),(-1,0),0.6,colors.HexColor('#999')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),
         ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f5f6f8')]),('TOPPADDING',(0,0),(-1,-1),2.5),('BOTTOMPADDING',(0,0),(-1,-1),2.5)]
    if hdr: sty.append(('FONT',(0,0),(-1,0),'Helvetica-Bold',8.2))
    t.setStyle(TableStyle(sty)); return t
img=lambda p,w=17: Image(p,width=w*cm,height=w*cm*(Image(p).imageHeight/Image(p).imageWidth))
el=[]
el+= [Paragraph('Efecto fin de mes en bonos del Tesoro de EE. UU.',H1),
      Paragraph('Estrategia, backtest con futuros ZF (5 años) en IBKR, costes exactos, drawdowns y cómo mejorarla · Sokovia Partners · 25 dic 2026',SM),Spacer(1,6),
      Paragraph('<b>Estado:</b> rechazada por el gate de investigación por muy poco (HB12: DSR 0,949 frente a 0,95; PBO 0,47). Pendiente de seguimiento en papel y de un nuevo gate con datos no vistos. Todos los números de este documento son históricos, antes de impuestos, y no incluyen el último año reservado (dic 2025 - nov 2026). <b>No es consejo de inversión.</b>',P)]
el+=[Paragraph('1. Resumen',H2),
 tbl([['Concepto','Valor'],
      ['Regla',Paragraph('Comprar al cierre de EE. UU. del 4.º día hábil antes de fin de mes; vender al cierre del último día hábil',CELL)],
      ['Producto','2 futuros ZF (Tesoro 5 años, CBOT) por cada 50.000 €'],
      ['Periodo',f"{fm_(S['start'])} - nov 2025 · {S['n']} operaciones"],
      ['Resultado total',eur(S['total'])+f"  ({eur(S['per_year'])} al año, {S['per_year']/50000:.1%} sobre 50.000 €)"],
      ['Sharpe (12 operaciones/año)',f"{S['sharpe']:.2f}"],
      ['Acierto',f"{S['hit']:.0%} · ganancia media {eur(S['avg_win'])} · pérdida media {eur(S['avg_loss'])} · factor de beneficio {S['pf']:.2f}"],
      ['Peor operación / mejor',f"{eur(S['worst'])} / {eur(S['best'])}"],
      ['Peor caída (drawdown)',f"{eur(S['maxdd'])} ({S['maxdd']/50000:.1%} del capital) · racha máxima de pérdidas: {S['streak']} meses"],
      ['Costes totales pagados',f"{eu0(S['cost_total'])} ({S['cost_total']/S['gross_total']:.0%} del beneficio bruto)"],
      ['Nominal medio',f"{S['nominal']/1000:.0f}k $ (≈ {S['nominal']/1.12/50000:.1f} veces el capital, 3 días al mes)"]],[4.2*cm,12.8*cm])]
el+=[Paragraph('2. Por qué funciona',H2),Paragraph('El último día hábil de cada mes, los índices de bonos de referencia (Bloomberg US Aggregate y US Treasury) incorporan las emisiones nuevas del mes y alargan su duración. Los fondos indexados y los gestores que se miden contra esos índices tienen que comprar duración en ese momento, sin mirar el precio. Ese flujo es predecible y se concentra en los últimos días del mes. El efecto aparece a partir de 1990, cuando la gestión indexada se generaliza, y desde entonces es positivo en todas las décadas y en todos los plazos de 2 a 30 años.',P),
 Spacer(1,4),img('/tmp/pdf/f_profile.png',15.5),Paragraph('Rentabilidad media diaria del bono a 5 años sobre las letras, por día hábil respecto a fin de mes, 1990-2025 (tipos diarios de la Fed). En azul, los tres días de la estrategia.',SM)]
el+=[PageBreak(),Paragraph('3. Backtest: 2 ZF con 50.000 €',H2),img('/tmp/pdf/f_equity.png',16.5),Paragraph('Capital sin reinvertir y caída desde máximos. Precios de cierre del futuro continuo ZF (Yahoo), P&amp;L pasado a euros al cambio de cada fecha (BCE vía FRED).',SM),
 img('/tmp/pdf/f_years.png',16.5)]
Yr=D['Yr']
rows=[['Año','Ops','Neto','Acierto','Peor op.']]+[[str(y),int(r.ops),eur(r.neto),f"{r.acierto:.0%}",eur(r.peor)] for y,r in Yr.iterrows()]
half=(len(rows)+1)//2
el+=[Spacer(1,4),Table([[tbl(rows[:half],[1.3*cm,1*cm,2.1*cm,1.5*cm,2*cm]),tbl([rows[0]]+rows[half:],[1.3*cm,1*cm,2.1*cm,1.5*cm,2*cm])]],hAlign='LEFT')]
el+=[PageBreak(),Paragraph('4. Costes exactos por operación (IBKR, verificados el 25 dic 2026)',H2),
 tbl([['Concepto','Por contrato y lado','2 contratos, ida y vuelta'],
      ['Comisión IBKR (fija, futuros EE. UU.)','0,85 $','3,40 $'],
      ['Tasa CBOT (recargo de IBKR, ZF/ZN)','0,80 $','3,20 $'],
      ['Tasa reguladora NFA','0,02 $','0,08 $'],
      ['Medio tick de spread (tick ZF = 1/4 de 1/32 = 7,8125 $)','3,91 $','15,63 $'],
      ['Total',f"{D['SIDE']:.2f} $".replace('.',','),f"{4*D['SIDE']:.2f} $ ≈ 1 pb del nominal".replace('.',',')]],[8*cm,4*cm,5*cm]),
 Spacer(1,4),Paragraph('Comparación: con un ETF UCITS (DTLE) y 50.000 €, una operación cuesta unos 50 € entre comisión (0,05 % en IBKR o 20 £ en ING) y spread, y además cierra a las 17:30 de Madrid, antes de que el índice compre al cierre de EE. UU. Resultado DTLE 2017-2025: unos +725-748 € al año (Sharpe 0,33), frente a unos +3.000 € con 2 ZF.',P),
 Paragraph('5. Ejemplos de operaciones (últimas 12)',H2)]
T=D['T'].tail(12)
rows=[['Entrada','Salida','Precio entrada','Precio salida','Ticks','Bruto $','Costes $','Neto $','Neto €']]
for d,r in T.iterrows(): rows.append([fd_(r.entrada),fd_(d),f"{r.p_in:.4f}",f"{r.p_out:.4f}",f"{r.ticks:+.0f}",f"{r.bruto_usd:+,.0f}".replace(',','.'),f"{r.coste_usd:.2f}",f"{r.neto_usd:+,.0f}".replace(',','.'),f"{r.neto_eur:+,.0f}".replace(',','.')])
el+=[tbl(rows,[2.1*cm,2.1*cm,2*cm,2*cm,1.2*cm,1.7*cm,1.6*cm,1.7*cm,1.6*cm]),Paragraph('Ticks por contrato. 1 punto = 1.000 $ por contrato; con 2 contratos, cada tick de 1/4 de 1/32 vale 15,63 $. Bruto = (salida − entrada) × 1.000 × 2.',SM)]
el+=[PageBreak(),Paragraph('6. Análisis de drawdowns',H2)]
E=D['E']; rows=[['Inicio','Fondo','Recuperado','Profundidad','Duración']]
for _,r in E.iterrows(): rows.append([fm_(r.inicio),fm_(r.fondo),fm_(r.recuperado) if pd.notna(r.recuperado) else 'sin recuperar',eur(r.profundidad),f"{r.meses:.0f} meses"])
el+=[tbl(rows,[2.8*cm,2.8*cm,2.8*cm,3*cm,2.6*cm]),Spacer(1,4),
 Paragraph(f"La peor racha (2003-2007) fue lenta más que profunda: {eur(E.profundidad.min())}, un {E.profundidad.min()/50000:.1%} del capital, pero tardó más de 4 años en recuperarse. La de 2008-2009 coincidió con la crisis financiera, cuando los bonos tuvieron movimientos muy grandes. La peor operación aislada fue de {eur(S['worst'])} y la racha más larga de meses perdedores, {S['streak']}.",P),
 img('/tmp/pdf/f_hist.png',15.5),Paragraph('Distribución del resultado por operación. Asimetría positiva: las ganancias medias superan a las pérdidas medias.',SM),
 Paragraph('Cómo dimensionar el riesgo',H2),
 tbl([['Tamaño','€/año','Peor caída','Peor operación','Nominal / capital']]+[[k,eur(v['eur_ano']),eur(v['maxdd']),eur(v['peor']),f"{v['nominal_x']:.1f}x"] for k,v in D['MX'].items()],[2.5*cm,3*cm,3*cm,3*cm,3*cm]),
 Paragraph('Regla práctica: el colchón en efectivo debería cubrir al menos 2 veces la peor caída histórica del tamaño elegido. Con 2 ZF, unos 10.000-15.000 €.',P)]
el+=[PageBreak(),Paragraph('7. Cómo maximizar la estrategia',H2),
 Paragraph('Las pruebas siguientes son diagnósticos sobre los mismos datos (no pasaron por el gate). Sirven para entender la estrategia, no para elegir la variante con mejor número.',SM),
 Paragraph('<b>a) Producto.</b> En toda la curva, el futuro a 5 años (ZF) da el mejor equilibrio entre efecto, coste y estabilidad: Sharpe 1,16 en 2000-2025, igual en los tres tramos (1,13 · 1,25 · 1,18). Ultra 10 años (TN) y 30 años (ZB) rinden algo parecido pero con caídas mayores. Los ETFs europeos pierden 2/3 del efecto por costes y horario.',P),
 Paragraph('<b>b) Ventana.</b>',P),
 tbl([['Ventana','€/año','Sharpe','Acierto']]+[[k,eur(v['eur_ano']),f"{v['sharpe']:.2f}",f"{v['acierto']:.0%}"] for k,v in D['WIN'].items()],[4*cm,3*cm,2.5*cm,2.5*cm]),
 Paragraph('El resultado es estable entre 2 y 5 días: el efecto no depende de un día concreto. Se mantienen los 3 días por ser la regla registrada.',P),
 Paragraph(f"<b>c) Tamaño según volatilidad.</b> Ajustar los contratos (1-4) a la volatilidad de los últimos 3 meses da {eur(D['VT']['eur_ano'])} al año y Sharpe {D['VT']['sharpe']:.2f}, frente a {eur(S['per_year'])} y {S['sharpe']:.2f} con 2 fijos. Mejora poco; añade complejidad.",P),
 Paragraph(f"<b>d) Combinarla con la tendencia del bono a 2 años (HB13, que sí pasó el gate).</b> Cuando la tendencia es positiva, la operación de fin de mes media {eur(D['FT']['tendencia 2 años positiva']['media'])} (Sharpe {D['FT']['tendencia 2 años positiva']['sharpe']:.2f}); cuando es negativa, {eur(D['FT']['tendencia negativa']['media'])} (Sharpe {D['FT']['tendencia negativa']['sharpe']:.2f}). Funciona en ambos casos: mejor mantenerla siempre y añadir HB13 como segunda estrategia, porque están poco correlacionadas.",P),
 Paragraph(f"<b>e) Tesorería.</b> El futuro solo inmoviliza el margen (≈ 3.500 $ para 2 ZF). El resto puede estar en letras o en un fondo monetario: con el tipo medio de las letras de 2000-2025, unos 38.000 € invertidos habrían aportado ≈ {eu0(D['cash'])} al año más, que se suman a la estrategia.",P),
 Paragraph('<b>f) Ejecución.</b> Órdenes al cierre (MOC) programadas en IBKR o por API; en feb, may, ago y nov operar el contrato siguiente (el actual entra en periodo de entrega); revisar festivos y cierres anticipados de EE. UU.',P)]
el+=[Paragraph('8. Riesgos',H2),Paragraph('• Es una sola idea: si cambia la forma en que se rebalancean los índices, el efecto puede desaparecer.<br/>• Apalancamiento de unas 4 veces en nominal durante 3 días al mes; en un mes de crisis una operación puede perder más que la peor histórica.<br/>• El backtest usa la serie continua de Yahoo y cierres diarios; la ejecución real puede diferir algo.<br/>• Antes de impuestos (Impuesto de Sociedades si se opera desde la empresa).<br/>• El gate la rechaza por muy poco: falta confirmación con datos nuevos.',P),
 Paragraph('9. Próximos pasos',H2),Paragraph('1) Seguimiento en papel 3-6 meses con calendario automático. 2) Nuevo gate a mediados de 2027. 3) Gestor: objeto social, política de inversión escrita, contabilidad y fiscalidad. 4) Cuenta IBKR Irlanda de pequeña empresa con permiso de futuros. 5) Ejecución automática y informe mensual real frente a backtest.',P),
 Spacer(1,8),Paragraph('Fuentes: Yahoo Finance (futuros ZF, ZN, ZB, TN, UB y ETFs), FRED (tipos diarios del Tesoro, letras, EUR/USD), Interactive Brokers (comisiones de futuros y tasas CBOT), CME Group (especificaciones), ING (tarifas Broker Naranja). Código: repositorio mincatala/sokovia-termianl, PR 36. No es consejo de inversión.',SM)]
def foot(c,d):
    c.saveState(); c.setFont('Helvetica',7); c.setFillColor(colors.HexColor('#888'))
    c.drawString(1.6*cm,1*cm,'Sokovia Partners · Efecto fin de mes en bonos del Tesoro · No es consejo de inversión'); c.drawRightString(19.4*cm,1*cm,f'{d.page}'); c.restoreState()
doc=SimpleDocTemplate('/mnt/project-files/swing-backtest/Estrategia_fin_de_mes_bonos.pdf',pagesize=A4,leftMargin=1.6*cm,rightMargin=1.6*cm,topMargin=1.5*cm,bottomMargin=1.6*cm,title='Efecto fin de mes en bonos del Tesoro',author='Sokovia Partners')
doc.build(el,onFirstPage=foot,onLaterPages=foot); print('ok')
