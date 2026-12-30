"""Builds the FOMC window validation PDF from /tmp/fomcpdf/data.pkl (run data.py first)."""
import pickle, pandas as pd, numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm

D = pickle.load(open('/tmp/fomcpdf/data.pkl', 'rb')); S = D['S']; F = '/tmp/fomcpdf/'
OUTPDF = '/mnt/project-files/swing-backtest/Estrategia_ventana_FOMC_bonos.pdf'
st = getSampleStyleSheet()
H1 = ParagraphStyle('h1', parent=st['Heading1'], fontSize=17, textColor=colors.HexColor('#191919'), spaceAfter=6)
H2 = ParagraphStyle('h2', parent=st['Heading2'], fontSize=12.5, textColor=colors.HexColor('#191919'), spaceBefore=10, spaceAfter=4)
P = ParagraphStyle('p', parent=st['BodyText'], fontSize=9.3, leading=13)
SM = ParagraphStyle('sm', parent=P, fontSize=7.8, textColor=colors.HexColor('#666'), leading=10)
CELL = ParagraphStyle('c', parent=st['BodyText'], fontSize=8.2, leading=10)
MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
fd_ = lambda d: f"{d.day:02d} {MES[d.month - 1]} {d.year}"
fm_ = lambda d: f"{MES[d.month - 1]} {d.year}"
n2 = lambda x, k=2: f"{x:.{k}f}".replace('.', ',')
pc = lambda x, k=1: f"{x * 100:.{k}f} %".replace('.', ',')
eur = lambda x: f"{x:+,.0f} €".replace(',', '.')
eu0 = lambda x: f"{x:,.0f} €".replace(',', '.')
usd = lambda x: f"{x:,.2f} $".replace(',', 'X').replace('.', ',').replace('X', '.')

def tbl(rows, widths=None, hdr=True, hl=None):
    t = Table(rows, colWidths=widths, hAlign='LEFT')
    sty = [('FONT', (0, 0), (-1, -1), 'Helvetica', 8.2), ('LINEBELOW', (0, 0), (-1, 0), 0.6, colors.HexColor('#999')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f6f8')]), ('TOPPADDING', (0, 0), (-1, -1), 2.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5)]
    if hdr: sty.append(('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 8.2))
    for r in (hl or []): sty.append(('FONT', (0, r), (-1, r), 'Helvetica-Bold', 8.2))
    t.setStyle(TableStyle(sty)); return t

def img(p, w=17):
    i = Image(p); return Image(p, width=w * cm, height=w * cm * i.imageHeight / i.imageWidth)

PR, LV, ERA, CO, BS, PL, Y26 = D['PR'], D['LV'], D['ERA'], D['CO'], D['BS'], D['PL'], D['Y26']
el = []
el += [Paragraph('Ventana FOMC en bonos del Tesoro de EE. UU.', H1),
       Paragraph('Validación completa: backtest con futuros ZB en IBKR, costes reales, apalancamiento, walk-forward y fuera de muestra 2026 · Sokovia Partners · 26 dic 2026', SM), Spacer(1, 6),
       Paragraph(f"<b>Estado:</b> pasa todas las pruebas salvo una: el Deflated Sharpe Ratio (DSR) se queda en 0,93, por debajo del umbral de 0,95. "
                 f"Por eso la casa no la da por validada, como pasó con el efecto fin de mes (DSR 0,949). "
                 f"Las 8 reuniones de 2026 se han abierto como prueba fuera de muestra; el resultado es neutro (sección 9). "
                 f"La prueba limpia que queda son las 7 reuniones con decisión de 2027. Cifras históricas, antes de impuestos. <b>No es consejo de inversión.</b>", P)]

el += [Paragraph('1. Resumen', H2),
       tbl([['Concepto', 'Valor'],
            ['Regla', Paragraph('Comprar al cierre (liquidación) de EE. UU. dos días hábiles antes de la decisión de la Fed y vender al cierre del día hábil siguiente a la decisión: 3 días en posición, 8 veces al año.', CELL)],
            ['Producto', 'Futuro ZB (bono del Tesoro, CBOT): 1 contrato por cada 50.000 €. Alternativa: 2 ZN'],
            ['Periodo', f"{fm_(S['start'])} - dic 2025 · {S['n']} reuniones programadas (2026 aparte)"],
            ['Resultado total (1 ZB)', eur(S['total']) + f"  ({eur(S['per_year'])} al año, {pc(S['per_year'] / 50000)} sobre 50.000 €)"],
            ['Sharpe (8 operaciones al año)', n2(S['sharpe'])],
            ['Acierto', f"{pc(S['hit'], 0)} · ganancia media {eur(S['avg_win'])} · pérdida media {eur(S['avg_loss'])} · factor de beneficio {n2(S['pf'])}"],
            ['Peor operación / mejor', f"{eur(S['worst'])} / {eur(S['best'])}"],
            ['Peor caída (drawdown)', f"{eur(S['maxdd'])} ({pc(-S['maxdd'] / 50000, 0)} del capital) · 7,5 años hasta recuperar (2012-2019)"],
            ['Años negativos', f"{S['neg_years']} de {S['years']} · peor año {eur(S['worst_year'])}"],
            ['Costes pagados', f"{eu0(S['cost_total'])} ({pc(S['cost_total'] / S['gross_total'], 0)} del beneficio bruto)"],
            ['Nominal medio', f"{S['nominal'] / 1000:.0f}k $ (≈ {n2(LV['1 ZB']['nominal_x'], 1)} veces el capital, 3 días por reunión)"],
            ['2026, fuera de muestra', f"{eur(D['T26'].neto_eur.sum())} con 1 ZB (3 reuniones ganadoras de 8)"]], [4.2 * cm, 12.8 * cm])]

G = D['GATE']['HB49 ventana FOMC (30 años, días t-1 a t+1)']
ok = lambda b: 'Sí' if b else 'No'
el += [Paragraph('2. Veredicto de la validación', H2),
       tbl([['Prueba', 'Umbral', 'Resultado', '¿Pasa?'],
            ['Sharpe fuera de muestra (walk-forward del gate, 2004-2025)', '> 0', n2(G['oos']), 'Sí'],
            [Paragraph('Deflated Sharpe Ratio (corrige por el número de pruebas)', CELL), '≥ 0,95', n2(G['dsr']), 'No'],
            [Paragraph('Probabilidad de sobreajuste (PBO)', CELL), '≤ 0,30', n2(G['pbo']), 'Sí'],
            ['Subperiodos positivos (de 3)', '≥ 2', G['sub'], 'Sí'],
            ['Bootstrap (p)', '≤ 0,05', n2(G['boot'], 3), 'Sí'],
            [Paragraph('Placebo del gate (posición desplazada en el tiempo)', CELL), '≤ 0,05', n2(G['placebo'], 3), 'Sí'],
            [Paragraph('Futuros con costes reales, 2000-2025 (1 ZB)', CELL), 'Sharpe > 0', n2(S['sharpe']), 'Sí'],
            [Paragraph('Placebo con calendarios falsos (futuros, 2.000 calendarios)', CELL), 'p ≤ 0,05', n2(PL['p'], 3), ok(PL['p'] <= .05)],
            [Paragraph('Estabilidad de la elección (walk-forward anclado, rejilla registrada)', CELL), 'misma regla', f"30 años A en {D['AN_counts'].get('30y A', 0)} de 27 años", 'Sí'],
            [Paragraph('Vecindario de la ventana (10 variantes de entrada y salida)', CELL), 'todas > 0', f"{n2(np.nanmin(D['HEAT'].values))} a {n2(np.nanmax(D['HEAT'].values))}", ok(np.nanmin(D['HEAT'].values) > 0)],
            [Paragraph('Costes al doble y al triple (+1 y +2 ticks por lado)', CELL), 'Sharpe > 0', f"{n2(CO['+1 tick por lado']['sharpe'])} · {n2(CO['+2 ticks por lado']['sharpe'])}", 'Sí'],
            [Paragraph('2026 fuera de muestra: regla congelada sobre la TIR a 30 años', CELL), 'baja en ventanas', f"{n2(Y26['sum30'], 0)} pb (resto {n2(Y26['other30'])} pb/día)", ok(Y26['passed'])],
            [Paragraph('2026 fuera de muestra: futuro ZB con costes', CELL), '> 0', eur(D['T26'].neto_eur.sum()), ok(D['T26'].neto_eur.sum() > 0)]],
           [8.2 * cm, 2.3 * cm, 4.3 * cm, 1.4 * cm]),
       Spacer(1, 4),
       Paragraph("Lectura: el efecto es real y estable (el placebo y el bootstrap descartan el azar, la regla elegida no cambia en 27 años y el vecindario es suave). "
                 "Lo que no pasa es el DSR, que castiga el número de ideas probadas en total: con 4 configuraciones y una serie con colas gruesas, 0,54 de Sharpe no basta. "
                 "2026 no lo confirma ni lo desmiente: la TIR bajó en las ventanas como dice la regla, pero muy poco (3 pb), y el futuro perdió 728 € con costes.", P)]

el += [PageBreak(), Paragraph('3. Por qué funciona', H2),
       Paragraph("Hillenbrand (<i>The Fed and the Secular Decline in Interest Rates</i>) muestra que casi toda la caída de los tipos largos de EE. UU. desde 1980 ocurrió en ventanas "
                 "de 3 días alrededor de las reuniones de la Fed: la comunicación de la Fed lleva una y otra vez al mercado a rebajar la senda de tipos a largo plazo. "
                 "Además, quien mantiene duración durante la reunión asume un riesgo concreto, y antes de la reunión muchos inversores lo reducen; esa prima se cobra cuando la incertidumbre se resuelve. "
                 "En nuestros datos la bajada es de tipos reales, no de inflación esperada (TIPS a 10 años −2,3 pb por ventana, breakeven +0,3 pb, 2003-2025), y la bolsa sube a la vez (S&amp;P 500 +31 pb por ventana), "
                 "así que no es una huida a la calidad: es la Fed resultando menos dura de lo que el mercado temía.", P),
       Spacer(1, 4), img(F + 'f_profile.png', 15.5),
       Paragraph('Resultado medio por día del futuro ZB alrededor de cada reunión programada, 2000-2025, en $ por contrato. En azul, los tres días de la estrategia (t−1, t y t+1). Los días t+3 y t+4 devuelven parte (variante corta, sección 10).', SM),
       Paragraph('Por épocas (1 ZB)', H2),
       tbl([['Época', 'Reuniones', 'Sharpe', '€ al año', 'Acierto']] + [[k, v['n'], n2(v['sharpe']), eur(v['eur_ano']), pc(v['hit'], 0)] for k, v in ERA.items()], [3 * cm, 2.2 * cm, 2 * cm, 2.6 * cm, 2 * cm]),
       Paragraph('Positiva en las cuatro épocas, más débil en 2000-2007 y más fuerte desde 2016, cuando la Fed comunica más (conferencia de prensa en todas las reuniones desde 2019).', SM)]

el += [PageBreak(), Paragraph('4. Backtest: 1 ZB con 50.000 €', H2), img(F + 'f_equity.png', 16.5),
       Paragraph('Capital sin reinvertir y caída desde máximos; en naranja, 2026. Cierres diarios del futuro continuo ZB (Yahoo), con el salto de cada cambio de contrato sustituido por el modelo de la TIR (13 días en 26 años). P&amp;L pasado a euros al cambio de cada fecha (BCE vía FRED).', SM),
       img(F + 'f_years.png', 16.5)]
Yr = D['Yr']
rows = [['Año', 'Ops', 'Neto', 'Acierto', 'Peor op.']] + [[str(y), int(r.ops), eur(r.neto), pc(r.acierto, 0), eur(r.peor)] for y, r in Yr.iterrows()]
half = (len(rows) + 1) // 2
el += [Spacer(1, 4), Table([[tbl(rows[:half], [1.3 * cm, 1 * cm, 2.1 * cm, 1.5 * cm, 2 * cm]), tbl([rows[0]] + rows[half:], [1.3 * cm, 1 * cm, 2.1 * cm, 1.5 * cm, 2 * cm])]], hAlign='LEFT')]

side = CO['Base: comisión + tasas + medio tick']['coste_rt'] / 2
el += [PageBreak(), Paragraph('5. Costes reales por operación (IBKR, mismos datos que el informe de fin de mes)', H2),
       tbl([['Concepto', 'Por contrato y lado', '1 ZB, ida y vuelta'],
            ['Comisión IBKR (fija, futuros EE. UU.)', '0,85 $', '1,70 $'],
            ['Tasa CBOT (recargo de IBKR, ZB)', '0,87 $', '1,74 $'],
            ['Tasa reguladora NFA', '0,02 $', '0,04 $'],
            ['Medio tick de spread (tick ZB = 1/32 = 31,25 $)', '15,63 $', '31,25 $'],
            ['Total', usd(side), usd(2 * side) + ' ≈ 2,7 pb del nominal']], [8 * cm, 4 * cm, 5 * cm]),
       Spacer(1, 4),
       tbl([['Escenario de costes', 'Ida y vuelta', '€ al año', 'Sharpe']] + [[k, usd(v['coste_rt']), eur(v['eur_ano']), n2(v['sharpe'])] for k, v in CO.items()], [7 * cm, 3 * cm, 3 * cm, 2.5 * cm]),
       Paragraph('El ZB tiene un tick caro (31,25 $), así que la ejecución importa: cada tick de más por lado resta unos 425 € al año. Con órdenes a liquidación (TAS, sección 12) el deslizamiento sobre el precio del backtest es casi nulo. El 2 ZN equivalente cuesta 37,93 $ ida y vuelta por el mismo riesgo.', P)]

prod = [['Producto', 'Desde', 'Sharpe', '€/año', 'Peor caída', 'Peor op.', 'Coste i/v', 'Margen', '2026']]
for s, v in PR.items():
    prod.append([{'ZF=F': '5 años ZF', 'ZN=F': '10 años ZN', 'ZB=F': 'Bono ZB', 'UB=F': 'Ultra bono UB'}[s], str(v['start'].year), n2(v['sharpe']), eur(v['per_year']), eur(v['maxdd']), eur(v['worst']),
                 usd(v['cost_rt']), f"{v['margin']:,} $".replace(',', '.'), eur(v['y2026'])])
el += [Paragraph('6. Producto y apalancamiento', H2),
       Paragraph('<b>a) Qué futuro.</b> 1 contrato de cada uno, misma regla:', P),
       tbl(prod, [2.4 * cm, 1.2 * cm, 1.3 * cm, 1.9 * cm, 2.1 * cm, 1.9 * cm, 1.9 * cm, 1.7 * cm, 1.7 * cm], hl=[3]),
       Paragraph('El Sharpe es casi igual en toda la curva (0,52-0,56): el efecto mueve todos los plazos a la vez. La regla registrada usa el plazo de 30 años, así que el producto es el ZB (historia desde 2000). El ultra bono (UB) da algo más pero solo tiene datos desde 2010 y caídas mayores. El 10 años de Yahoo (TN, ultra 10) se descarta porque su serie no sigue a la TIR.', SM),
       Paragraph('<b>b) Cuánto apalancamiento.</b> El futuro ya está apalancado: 1 ZB son unos 131.000 $ de nominal con 4.300 $ de margen. Escenarios por cada 50.000 €:', P),
       tbl([['Tamaño', 'Nominal', '€/año', '% capital', 'Peor caída', 'Peor año', 'Peor op.', 'Margen']] +
           [[k, n2(v['nominal_x'], 1) + 'x', eur(v['eur_ano']), pc(v['pct']), eur(v['maxdd']), eur(v['peor_ano']), eur(v['peor']), f"{v['margen']:,} $".replace(',', '.')] for k, v in LV.items()],
           [1.6 * cm, 1.7 * cm, 2.1 * cm, 1.8 * cm, 2.3 * cm, 2.3 * cm, 2.2 * cm, 1.8 * cm]),
       Spacer(1, 4),
       Paragraph(f"<b>Criterio de Kelly.</b> Con la rentabilidad y la volatilidad anuales históricas de 1 ZB por 50.000 € ({pc(D['kelly']['mu'])} y {pc(D['kelly']['sd'])}), "
                 f"Kelly completo saldría en unos {n2(D['kelly']['f'], 1)} ZB y medio Kelly en {n2(D['kelly']['half'], 1)}. Kelly supone que el Sharpe se conoce con exactitud; aquí el intervalo al 90 % va de "
                 f"{n2(BS['lo'])} a {n2(BS['hi'])}, con la mitad del Sharpe el Kelly correcto es la mitad, y apostar el doble del Kelly correcto deja el crecimiento esperado en cero. Por eso se suele usar un cuarto de Kelly o menos: aquí, unos 1,2 ZB (1 ZB o 2 ZN). "
                 f"Con 2 ZB la peor caída histórica sería de más de la mitad del capital.", P),
       Paragraph(f"<b>Dónde rinde más el apalancamiento.</b> El efecto fin de mes (2 ZF) tiene un Sharpe mayor ({n2(D['PORT']['sr_me'])}) y poca correlación con esta ventana ({n2(D['PORT']['corr'])}). "
                 f"Juntas, 2 ZF + 1 ZN dan {eur(D['PORT_ZN']['eur_port'])} al año con Sharpe {n2(D['PORT_ZN']['sr_port'])} y peor caída {eur(D['PORT_ZN']['dd_port'])}; "
                 f"2 ZF + 1 ZB, {eur(D['PORT']['eur_port'])}, Sharpe {n2(D['PORT']['sr_port'])} y {eur(D['PORT']['dd_port'])}. "
                 "Añadir la ventana FOMC suma rentabilidad pero baja un poco el Sharpe del conjunto: por unidad de riesgo, el apalancamiento rinde más en el fin de mes que en la ventana FOMC.", P)]

WF = D['WF']
el += [PageBreak(), Paragraph('7. Walk-forward', H2),
       Paragraph("<b>a) El del gate.</b> La investigación divide 2004-2025 en 5 tramos; en cada uno elige la mejor de las 4 configuraciones registradas (10 o 30 años, ventana t−1..t+1 o t..t+1) solo con datos anteriores "
                 "y la opera en el tramo siguiente. Eligió la misma en los 5 tramos (30 años, t−1..t+1). Sharpe fuera de muestra 0,54.", P),
       Paragraph(f"<b>b) Anclado, año a año, 2000-2026.</b> Cada 1 de enero se elige entre las mismas 4 configuraciones con todo el pasado desde 1990. Eligió 30 años t−1..t+1 los 27 años; Sharpe fuera de muestra 2000-2025 {n2(D['AN_sr'])}.", P),
       Paragraph(f"<b>c) Reoptimizando la ventana (estilo Pardo).</b> Cada año se busca la mejor ventana entre 10 combinaciones de entrada y salida (de t−3 a t, y de t a t+2) con los 6 años anteriores, y se opera al año siguiente con el ZB. "
                 f"Eficiencia del walk-forward (rentabilidad fuera de muestra / dentro de muestra): {n2(D['WFE'])}. Sharpe fuera de muestra 2007-2025: {n2(D['WF_sr']['oos'])}, "
                 f"frente a {n2(D['WF_sr']['frozen'])} de la regla fija. Reoptimizar resta: la ventana fija t−1..t+1 es mejor que perseguir la del momento.", P),
       img(F + 'f_wf.png', 16)]
rows = [['Año', 'Ventana', 'SR dentro', '€ reopt.', '€ fija']]
for y, r in WF.iterrows():
    a, b = r.ventana; lab = lambda k: 't' if k == 0 else (f't{k:+d}')
    rows.append([str(y), f"{lab(a)} a {lab(b)}", n2(r.sr_is), eur(r.eur_oos), eur(r.frozen)])
half = (len(rows) + 1) // 2
el += [Table([[tbl(rows[:half], [1 * cm, 1.9 * cm, 1.6 * cm, 1.9 * cm, 1.9 * cm]), tbl([rows[0]] + rows[half:], [1 * cm, 1.9 * cm, 1.6 * cm, 1.9 * cm, 1.9 * cm])]], hAlign='LEFT')]

STt = D['ST']
el += [PageBreak(), Paragraph('8. Pruebas de robustez', H2),
       Paragraph(f"<b>a) Placebo.</b> Se mueve cada reunión entre 10 y 30 días hábiles al azar y se repite el backtest con costes, 2.000 veces. El Sharpe real ({n2(PL['real'])}) supera al "
                 f"{pc(1 - PL['p'], 1)} de los calendarios falsos (media {n2(PL['mean'])}, percentil 95 {n2(PL['p95'])}). La rentabilidad está en las fechas de la Fed, no en estar largo de bonos.", P),
       img(F + 'f_placebo.png', 15),
       Paragraph(f"<b>b) Bootstrap por reunión</b> (10.000 remuestreos de las 202 reuniones). Sharpe al 90 %: {n2(BS['lo'])} a {n2(BS['hi'])}; probabilidad de que el Sharpe verdadero sea ≤ 0: {pc(BS['p_neg'])}. "
                 f"Con 1 ZB, probabilidad de un año negativo: {pc(BS['p_year_neg'], 0)}; de 3 años seguidos en negativo: {pc(BS['p_3y_neg'], 0)}. Un año malo (percentil 5): {eur(BS['y_p05'])}.", P),
       Paragraph('<b>c) Vecindario de la ventana.</b> Sharpe 2000-2025 con costes para cada combinación de primer y último día en posición (en negrita, la regla). Todas son positivas y la regla está en la zona alta de una superficie suave, sin un pico aislado.', P),
       img(F + 'f_heat.png', 9.5),
       Paragraph('<b>d) Stop de catástrofe</b> (fijo en euros por contrato, con el mínimo intradía; diagnóstico, no registrado):', P),
       tbl([['Stop', 'Salidas', '€/año', 'Sharpe', 'Peor op.', 'Peor caída']] + [[r.stop, int(r.salidas), eur(r.eur_ano), n2(r.sharpe), eur(r.peor), eur(r.maxdd)] for r in STt.itertuples()],
           [2.4 * cm, 1.6 * cm, 2.2 * cm, 1.6 * cm, 2.2 * cm, 2.4 * cm]),
       Paragraph('Un stop amplio (1.500-2.000 € por ZB) recorta la peor operación sin dañar el resultado, porque solo salta en las reuniones con sorpresas grandes. Más ajustado, salta demasiado; más amplio, no cambia nada. Sirve como freno de emergencia, no como mejora.', SM)]

T26 = D['T26']; W26 = D['W26']
rows = [['Reunión', 'Entrada', 'Salida', 'P. entrada', 'P. salida', 'Bruto $', 'Neto €', 'TIR 30a pb']]
for d, r in T26.iterrows():
    rows.append([fd_(d), fd_(r.entrada), fd_(r.salida), n2(r.p_in, 4), n2(r.p_out, 4), f"{r.bruto:+,.0f}".replace(',', '.'), f"{r.neto_eur:+,.0f}".replace(',', '.'), f"{W26.w30.get(d, np.nan):+.0f}"])
rows.append(['Total', '', '', '', '', f"{T26.bruto.sum():+,.0f}".replace(',', '.'), f"{T26.neto_eur.sum():+,.0f}".replace(',', '.'), f"{W26.w30.sum():+.0f}"])
el += [PageBreak(), Paragraph('9. Fuera de muestra: las 8 reuniones de 2026', H2),
       Paragraph('Abiertas el 26 dic 2026 con la regla tal como estaba congelada antes de mirarlas (research/findings/HB49_preregistered_validation.md). Bruto en $ por contrato; TIR 30a = cambio de la TIR a 30 años de la Fed en la ventana (negativo = gana el largo).', SM),
       tbl(rows, [2.2 * cm, 2.1 * cm, 2.1 * cm, 2 * cm, 2 * cm, 1.6 * cm, 1.6 * cm, 1.9 * cm], hl=[len(rows) - 1]),
       Spacer(1, 4),
       Paragraph(f"<b>Regla congelada (TIR a 30 años de la Fed):</b> en las ventanas bajó {n2(-Y26['sum30'], 0)} pb en total ({n2(Y26['mean30'])} pb al día) frente a +{n2(Y26['other30'])} pb al día el resto del año, "
                 f"en un año en que la TIR a 30 años subió {n2(Y26['year30'], 0)} pb. Cumple las dos condiciones. "
                 f"<b>Futuro ZB con costes:</b> {eur(T26.neto_eur.sum())}, 3 de 8 ganadoras. La diferencia viene de la hora de cierre (el futuro liquida a las 15:00 de Nueva York, la Fed toma la TIR hacia las 15:30) y del plazo (el ZB sigue al bono de unos 20 años). "
                 f"Con 8 reuniones, un Sharpe verdadero de 0,5 da un año negativo casi 3 veces de cada 10 (sección 8b): 2026 es compatible con la estrategia y no la confirma.", P),
       Paragraph('10. Variantes probadas y descartadas', H2),
       tbl([['Variante', 'Resultado', 'Por qué no'],
            [Paragraph('Ciclo completo: además, corto los días t+3 y t+4 (HB50), 1 ZN', CELL), Paragraph(f"Sharpe {n2(D['CY']['full']['sharpe'])} en 2000-2025; 2026: {eur(D['CY']['y2026'])}", CELL),
             Paragraph('La pata corta salió de un escaneo y en 2026 falló (la TIR bajó 24 pb esos días). Se mantiene solo en el registro de 2027.', CELL)],
            [Paragraph('Cubrir con Bunds (HB57)', CELL), 'Sharpe 0,15', Paragraph('Los Bunds también bajan los días de Fed: la cobertura se lleva la prima.', CELL)],
            [Paragraph('Más tamaño con el MOVE alto (HB58)', CELL), Paragraph('0,57 pero PBO 0,67', CELL), Paragraph('Mejora inestable: con más incertidumbre el movimiento es mayor pero más ruidoso.', CELL)],
            [Paragraph('Misma ventana en Bunds o con el BCE (HB52, HB53)', CELL), '−0,52 y 0,18', Paragraph('El efecto es de la Fed y del Tesoro de EE. UU.', CELL)],
            [Paragraph('Reoptimizar la ventana cada año', CELL), f"Sharpe {n2(D['WF_sr']['oos'])}", Paragraph('Peor que la regla fija (sección 7c).', CELL)]], [4.8 * cm, 4.2 * cm, 8.0 * cm])]

E = D['E']; rows = [['Inicio', 'Fondo', 'Recuperado', 'Profundidad', 'Duración']]
for _, r in E.iterrows(): rows.append([fm_(r.inicio), fm_(r.fondo), fm_(r.recuperado) if pd.notna(r.recuperado) else 'sin recuperar', eur(r.profundidad), f"{r.meses:.0f} meses"])
el += [PageBreak(), Paragraph('11. Análisis de drawdowns (1 ZB)', H2), tbl(rows, [2.8 * cm, 2.8 * cm, 2.8 * cm, 3 * cm, 2.6 * cm]), Spacer(1, 4),
       Paragraph(f"La peor racha empezó en enero de 2012 y tardó 7,5 años en recuperarse; coincidió con los tipos en cero (hasta 2015) y las subidas de 2016-2018. "
                 f"La de 2002-2009 fue más lenta que profunda. Es la característica más dura de esta estrategia: puede pasar años sin ganar. La peor operación aislada fue de {eur(S['worst'])} y la peor racha, {S['streak']} reuniones seguidas en pérdidas.", P),
       img(F + 'f_hist.png', 15.5), Paragraph('Distribución del resultado por reunión (1 ZB). Asimetría positiva: la ganancia media (1.264 €) supera a la pérdida media (906 €).', SM)]

cal = [('27 ene', '25 ene', '28 ene', '21:00'), ('17 mar', '15 mar', '18 mar', '20:00 *'), ('28 abr', '26 abr', '29 abr', '21:00'), ('9 jun', '7 jun', '10 jun', '21:00'),
       ('28 jul', '26 jul', '29 jul', '21:00'), ('15 sep', '13 sep', '16 sep', '21:00'), ('17 nov', '15 nov', '18 nov', '21:00')]
el += [Paragraph('12. Ejecución y calendario 2027', H2),
       Paragraph('<b>Órdenes.</b> Compra a precio de liquidación (TAS, <i>trading at settlement</i>, disponible en los futuros del Tesoro en CME desde 2021) el lunes antes de la reunión y venta igual el jueves. '
                 'La liquidación es a las 14:00 de Chicago (21:00 en Madrid; 20:00 cuando EE. UU. ya ha cambiado al horario de verano y Europa todavía no). Sin TAS, una orden limitada en los últimos minutos antes de la liquidación.', P),
       Paragraph('<b>Contrato.</b> El de más interés abierto. En las reuniones de marzo, junio y septiembre el contrato del trimestre ya está en periodo de entrega: operar el siguiente.', P),
       tbl([['Decisión 2027 (miércoles)', 'Compra (liquidación)', 'Venta (liquidación)', 'Hora Madrid']] + [[a, b, c, d] for a, b, c, d in cal], [4.2 * cm, 3.8 * cm, 3.8 * cm, 2.6 * cm]),
       Paragraph('Calendario de la Fed publicado el 12 nov 2026. La reunión del 26-27 de octubre de 2027 es solo de estrategia, sin el anuncio habitual de política, y queda fuera. * Del 14 al 27 de marzo EE. UU. ya está en horario de verano y Europa no.', SM),
       Paragraph('<b>Tesorería.</b> El margen (≈ 4.300 $ por ZB) es lo único inmovilizado; el resto del capital puede estar en letras o en un monetario.', P),
       Paragraph('13. Riesgos', H2),
       Paragraph('• Años sin ganar: 2012-2019 bajo el máximo con 1 ZB. Con tipos en cero o una Fed muy previsible, la prima puede desaparecer durante años.<br/>'
                 '• Una sorpresa dura de la Fed puede costar más que la peor operación histórica (−3.190 € con 1 ZB); el stop de catástrofe la limita.<br/>'
                 '• Es una sola idea, conocida y publicada (Hillenbrand). Si más dinero la opera, la prima se reparte.<br/>'
                 '• El DSR no pasa: la probabilidad de que el efecto sea fruto de haber probado muchas ideas no es despreciable.<br/>'
                 '• El backtest usa la serie continua de Yahoo con el salto de los cambios de contrato corregido; la ejecución real puede diferir algo.<br/>'
                 '• Antes de impuestos.', P),
       Paragraph('14. Próximos pasos', H2),
       Paragraph('1) Registrar en papel las 7 reuniones de 2027 con la regla congelada (prueba limpia, se evalúa tras la reunión de noviembre). '
                 '2) Si se opera antes de terminar la prueba, el escenario de un cuarto de Kelly es 1 ZB (o 2 ZN) por cada 50.000 €, con un colchón de al menos 2 veces la peor caída histórica y stop de catástrofe. '
                 '3) Volver a pasar el gate con los datos de 2027.', P),
       Spacer(1, 8),
       Paragraph('Fuentes: Yahoo Finance (futuros ZF, ZN, ZB, UB), FRED (tipos diarios del Tesoro, EUR/USD), calendario de reuniones de la Fed (lista de Hillenbrand en GitHub hasta 2026 y nota de prensa de la Fed del 12 nov 2026 para 2027), '
                 'Interactive Brokers (comisiones y tasas), CME Group (especificaciones y TAS), Hillenbrand, The Fed and the Secular Decline in Interest Rates. Código: repositorio mincatala/sokovia-termianl, research/checks/fomc_cycle_pdf, PR 36. No es consejo de inversión.', SM)]

def foot(c, d):
    c.saveState(); c.setFont('Helvetica', 7); c.setFillColor(colors.HexColor('#888'))
    c.drawString(1.6 * cm, 1 * cm, 'Sokovia Partners · Ventana FOMC en bonos del Tesoro · No es consejo de inversión'); c.drawRightString(19.4 * cm, 1 * cm, f'{d.page}'); c.restoreState()
doc = SimpleDocTemplate(OUTPDF, pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm, title='Ventana FOMC en bonos del Tesoro', author='Sokovia Partners')
doc.build(el, onFirstPage=foot, onLaterPages=foot); print('ok', OUTPDF)
