"""PDF: month-end and FOMC window with DTLA / DTLE in IBKR (run etf_ucits.py first)."""
import pickle, numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm

D = pickle.load(open('/tmp/fomcpdf/etf.pkl', 'rb')); R, C = D['R'], D['COMB']
OUTPDF = '/mnt/project-files/swing-backtest/Estrategias_bonos_DTLA_DTLE_IBKR.pdf'
st = getSampleStyleSheet()
H1 = ParagraphStyle('h1', parent=st['Heading1'], fontSize=17, textColor=colors.HexColor('#191919'), spaceAfter=6)
H2 = ParagraphStyle('h2', parent=st['Heading2'], fontSize=12.5, textColor=colors.HexColor('#191919'), spaceBefore=10, spaceAfter=4)
P = ParagraphStyle('p', parent=st['BodyText'], fontSize=9.3, leading=13)
SM = ParagraphStyle('sm', parent=P, fontSize=7.8, textColor=colors.HexColor('#666'), leading=10)
n2 = lambda x, k=2: f"{x:.{k}f}".replace('.', ',')
eur = lambda x: f"{x:+,.0f} €".replace(',', '.')
eu0 = lambda x: f"{x:,.0f} €".replace(',', '.')
MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
fm = lambda d: f"{MES[d.month - 1]} {d.year}"

def tbl(rows, widths, hl=()):
    t = Table(rows, colWidths=widths, hAlign='LEFT')
    sty = [('FONT', (0, 0), (-1, -1), 'Helvetica', 8.2), ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 8.2), ('LINEBELOW', (0, 0), (-1, 0), 0.6, colors.HexColor('#999')),
           ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f6f8')]),
           ('TOPPADDING', (0, 0), (-1, -1), 2.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5)]
    for r in hl: sty += [('FONT', (0, r), (-1, r), 'Helvetica-Bold', 8.2)]
    t.setStyle(TableStyle(sty)); return t

def img(p, w=17):
    i = Image(p); return Image(p, width=w * cm, height=w * cm * i.imageHeight / i.imageWidth)

def row(lab, k):
    v = R[k]; return [lab, fm(v['start']), str(v['n']), eur(v['eur_ano']), n2(v['sharpe']), eur(v['maxdd']), eur(v['worst']), eu0(v['cost_op']), eur(v['y2026'])]

hdr = ['Producto', 'Desde', 'Ops', '€/año', 'Sharpe', 'Peor caída', 'Peor op.', 'Coste/op.', '2026']
W = [3.6 * cm, 1.6 * cm, 0.9 * cm, 1.7 * cm, 1.3 * cm, 2 * cm, 1.8 * cm, 1.6 * cm, 1.7 * cm]
el = [Paragraph('Fin de mes y ventana FOMC con DTLA y DTLE en IBKR', H1),
      Paragraph('iShares $ Treasury Bond 20+yr UCITS ETF: DTLA (USD, acumulación) y DTLE (cubierto a EUR, reparto), Bolsa de Londres · 50.000 € · mismas comisiones que el informe de fin de mes · Sokovia Partners · 26 dic 2026', SM), Spacer(1, 6),
      Paragraph(f"<b>Resultado:</b> las dos estrategias siguen ganando con los ETFs, pero mucho menos que con futuros. En el mismo periodo, con 50.000 € y sin apalancar, "
                f"fin de mes + ventana FOMC con DTLA da {eur(C['DTLA.L']['eur_ano'])} al año (Sharpe {n2(C['DTLA.L']['sharpe'])}) y con DTLE {eur(C['DTLE.L']['eur_ano'])} (Sharpe {n2(C['DTLE.L']['sharpe'])}), "
                f"frente a {eur(C['2 ZF + 1 ZB']['eur_ano'])} (Sharpe {n2(C['2 ZF + 1 ZB']['sharpe'])}) con 2 ZF + 1 ZB. "
                f"Cada operación con ETF cuesta unos 105 € entre comisión y spread, cinco veces más que con futuros, y la Bolsa de Londres cierra antes de que ocurra lo que buscan las dos estrategias. "
                f"Cifras históricas, antes de impuestos. <b>No es consejo de inversión.</b>", P),
      Paragraph('1. Resultados, 50.000 € sin apalancar', H2),
      Paragraph('<b>Fin de mes</b>: comprar al cierre de Londres 4 días hábiles antes de fin de mes, vender al cierre del último día.', P),
      tbl([hdr, row('DTLA (USD, en euros)', ('me', 'DTLA.L', 1)), row('DTLE (cubierto a EUR)', ('me', 'DTLE.L', 1)), row('Referencia: 2 futuros ZF', ('me', 'ZF2', 1))], W, hl=[3]),
      Spacer(1, 6),
      Paragraph('<b>Ventana FOMC</b>: comprar al cierre de Londres dos días hábiles antes de la decisión de la Fed, vender al cierre del día siguiente a la decisión.', P),
      tbl([hdr, row('DTLA (USD, en euros)', ('fomc', 'DTLA.L', 1)), row('DTLE (cubierto a EUR)', ('fomc', 'DTLE.L', 1)), row('Referencia: 1 futuro ZB', ('fomc', 'ZB1', 1)), row('Referencia: 1 futuro ZN', ('fomc', 'ZN1', 1))], W, hl=[3, 4]),
      Spacer(1, 6),
      Paragraph('<b>Las dos juntas</b> sobre los mismos 50.000 € (los días en que coinciden se usa margen):', P),
      tbl([['Producto', '€/año', 'Sharpe', 'Peor caída', '2026']] + [[k.replace('.L', ''), eur(v['eur_ano']), n2(v['sharpe']), eur(v['maxdd']), eur(v['y2026'])] for k, v in C.items()],
          [3.6 * cm, 2.2 * cm, 1.6 * cm, 2.4 * cm, 2.2 * cm], hl=[3]),
      Paragraph('Periodo: desde el primer mes con datos de cada ETF (DTLE sep 2017, DTLA may 2018) hasta dic 2025; 2026 aparte (fin de mes hasta noviembre). Coste/op. = comisión IBKR (0,05 %, mínimo 3 £, + 1,5 € de bolsa y liquidación por orden) más 5 pb de medio spread por lado; en DTLA, además, dos cambios EUR/USD (mínimo 2 $ cada uno). Precios de cierre de Yahoo ajustados por cupones; días sin negociación descartados.', SM),
      img('/tmp/fomcpdf/f_etf.png', 17),
      Paragraph('€ acumulados con 50.000 € sin apalancar. En gris, 2026. Futuros de referencia con los mismos costes de IBKR que los informes anteriores.', SM)]

ma, fa = R[('me', 'DTLA.L', 1)], R[('fomc', 'DTLA.L', 1)]
el += [Paragraph('2. Por qué rinden menos que los futuros', H2),
       Paragraph(f"<b>Costes.</b> Con 50.000 €, cada operación paga unos 53 € de comisiones y unos 50 € de spread: unos 1.250 € al año en fin de mes y 850 € en la ventana FOMC. Con futuros, 20-31 € por operación.", P),
       Paragraph("<b>Horario.</b> Londres cierra a las 17:30 de Madrid. En fin de mes, los índices compran duración al cierre de EE. UU. del último día (22:00 en Madrid): el ETF vende antes de esa última tarde. "
                 "En la ventana FOMC, la Fed decide a las 20:00 de Madrid: el ETF recoge la reacción solo hasta la mañana siguiente de Nueva York. Vender un día más tarde no lo arregla (sección 4).", P),
       Paragraph(f"<b>Plazo.</b> Los ETFs son de bonos a más de 20 años, mucho más volátiles que el ZF (5 años). El fin de mes funciona en toda la curva, pero con 20+ años el ruido es mayor; por eso 2026 fue malo con los ETFs "
                 f"({eur(R[('me', 'DTLE.L', 1)]['y2026'])} con DTLE) y plano con ZF ({eur(R[('me', 'ZF2', 1)]['y2026'])}).", P),
       Paragraph(f"<b>Divisa.</b> DTLA cotiza en dólares: con capital en euros, cada operación queda expuesta al EUR/USD durante 3 días (±{eu0(fa['fx_sd'])} por operación, una desviación típica). "
                 f"Sin ese efecto, DTLA en la ventana FOMC daría {eur(fa['noFX_eur'])} al año y Sharpe {n2(fa['noFX_sharpe'])} (con efecto, {n2(fa['sharpe'])}): parte de su ventaja sobre DTLE fue suerte con el dólar. "
                 "DTLE elimina ese riesgo con una cobertura mensual, que cuesta el diferencial de tipos y deja algo de ruido; en el periodo rindió menos que DTLA en las dos estrategias.", P)]

el += [Paragraph('3. Apalancamiento con margen (2x)', H2),
       Paragraph('100.000 € de posición con 50.000 € de capital; el préstamo de IBKR cuesta el tipo de referencia del euro (€STR, mínimo 0) + 1,5 % durante los días naturales de cada operación.', P),
       tbl([['Estrategia y ETF', '€/año', 'Sharpe', 'Peor caída', 'Peor op.', '2026']] +
           [[f"{'Fin de mes' if k[0] == 'me' else 'Ventana FOMC'} · {k[1].replace('.L', '')}", eur(R[k]['eur_ano']), n2(R[k]['sharpe']), eur(R[k]['maxdd']), eur(R[k]['worst']), eur(R[k]['y2026'])]
            for k in (('me', 'DTLA.L', 2), ('me', 'DTLE.L', 2), ('fomc', 'DTLA.L', 2), ('fomc', 'DTLE.L', 2))], [4.4 * cm, 2.2 * cm, 1.6 * cm, 2.4 * cm, 2.2 * cm, 2.2 * cm]),
       Paragraph(f"El apalancamiento dobla resultado, costes y caídas; el Sharpe baja un poco por los intereses. Con una exposición parecida, 1 ZB en la ventana FOMC ganó {eur(R[('fomc', 'ZB1', 1)]['eur_ano'])} al año con una peor caída de {eur(R[('fomc', 'ZB1', 1)]['maxdd'])}, frente a {eur(R[('fomc', 'DTLA.L', 2)]['eur_ano'])} y {eur(R[('fomc', 'DTLA.L', 2)]['maxdd'])} con DTLA 2x.", SM)]

el += [Paragraph('4. Variantes de horario (diagnóstico, no cambian la conclusión)', H2),
       tbl([['Variante', 'DTLA €/año', 'Sharpe', 'DTLE €/año', 'Sharpe', '2026 DTLA', '2026 DTLE']] +
           [['Fin de mes, vender el día 1 del mes siguiente', eur(R[('me_next', 'DTLA.L', 1)]['eur_ano']), n2(R[('me_next', 'DTLA.L', 1)]['sharpe']), eur(R[('me_next', 'DTLE.L', 1)]['eur_ano']), n2(R[('me_next', 'DTLE.L', 1)]['sharpe']), eur(R[('me_next', 'DTLA.L', 1)]['y2026']), eur(R[('me_next', 'DTLE.L', 1)]['y2026'])],
            ['Ventana FOMC, vender en t+2', eur(R[('fomc_b2', 'DTLA.L', 1)]['eur_ano']), n2(R[('fomc_b2', 'DTLA.L', 1)]['sharpe']), eur(R[('fomc_b2', 'DTLE.L', 1)]['eur_ano']), n2(R[('fomc_b2', 'DTLE.L', 1)]['sharpe']), eur(R[('fomc_b2', 'DTLA.L', 1)]['y2026']), eur(R[('fomc_b2', 'DTLE.L', 1)]['y2026'])]],
           [6.0 * cm, 1.8 * cm, 1.2 * cm, 1.8 * cm, 1.2 * cm, 1.8 * cm, 1.8 * cm]),
       Paragraph('Vender más tarde recoge la última tarde de EE. UU. pero añade un día de ruido; en fin de mes empeora y en la ventana FOMC mejora algo hasta 2025 y empeora en 2026. Se mantienen los mismos días que con futuros.', SM),
       Paragraph('5. Ejecución en IBKR', H2),
       Paragraph('• Órdenes al cierre (subasta de cierre de Londres, 17:30-17:35 en Madrid). La subasta concentra la liquidez y reduce el spread respecto a una orden a mercado.<br/>'
                 '• DTLA: si se compra con euros, IBKR crea un saldo negativo en dólares (préstamo) salvo que se cambie la divisa; cambiarla en cada operación cuesta poco (mínimo 2 $) pero deja el EUR/USD abierto 3 días.<br/>'
                 '• DTLE reparte cupones dos veces al año (mediados de junio y diciembre); el backtest los incluye. DTLA los reinvierte, más sencillo para la contabilidad de una SL.<br/>'
                 '• Calendario 2027 de la ventana FOMC: el mismo del informe de futuros (7 reuniones), con órdenes a las 17:30 en lugar de a la liquidación de Chicago.', P),
       Paragraph('6. Conclusión', H2),
       Paragraph(f"Con ETFs las dos estrategias pagan los costes y siguen siendo positivas, pero se quedan entre una cuarta y una tercera parte de lo que dan los futuros con el mismo capital, con caídas mayores y un 2026 peor. "
                 f"Si se usan ETFs, DTLA rindió más en el periodo y DTLE evita el riesgo de divisa. La validación estadística es la de los futuros: las dos estrategias siguen sin pasar el DSR del gate. No es consejo de inversión.", P),
       Spacer(1, 6),
       Paragraph('Fuentes: Yahoo Finance (DTLA.L, DTLE.L, futuros ZF, ZN, ZB), FRED (tipos del Tesoro, EUR/USD), BCE (€STR y facilidad de depósito), Interactive Brokers (comisiones de acciones y ETFs en Londres, cambio de divisa, intereses de margen). Código: research/checks/fomc_cycle_pdf/etf_ucits.py, PR 36.', SM)]

def foot(c, d):
    c.saveState(); c.setFont('Helvetica', 7); c.setFillColor(colors.HexColor('#888'))
    c.drawString(1.6 * cm, 1 * cm, 'Sokovia Partners · Bonos con DTLA y DTLE en IBKR · No es consejo de inversión'); c.drawRightString(19.4 * cm, 1 * cm, f'{d.page}'); c.restoreState()
doc = SimpleDocTemplate(OUTPDF, pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm, title='Fin de mes y ventana FOMC con DTLA y DTLE', author='Sokovia Partners')
doc.build(el, onFirstPage=foot, onLaterPages=foot); print('ok', OUTPDF)
