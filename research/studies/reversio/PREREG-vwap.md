# Registre previ · Reversió intradia al VWAP (31 des. 2026, 21:05 Madrid)
Escrit abans de calcular cap d'aquestes regles. Tot és intradia: es tanca sempre abans de les 16:00, de manera que es pot operar en comptes fondejats. Not investment advice.

## Què ja sabem (i no repetim)
- Els moviments grans comparats amb el que és normal a aquella hora continuen (àrea de soroll, Primera senyal). D3, que esvaïa a les 14:00 els dies calmats, perd (−0,74).
- Mapa 1 (2015-25): amb volatilitat baixa, el que ha fet el dia s'inverteix a la tarda (IC de −6 a −11 %), però amb regles simples dona 1-2 pb bruts, menys que el cost.
- Rebutjats: corregir el gap de 9:31 a 10:00 (H4), contrari a l'excés de l'obertura (I3), pànics intradia (I1), barrida i recuperació, absorció, règim de GEX (H4 de v50).
- Pista pendent (Mapa 2): els gaps baixistes extrems (z ≤ −3) reboten de 9:30 a 10:00. Va sortir de mirar 27 caselles de NQ 2015-25 i encara no s'ha provat en dades noves.

## Qui pot pagar una reversió al VWAP
Els algoritmes d'execució que es mesuren contra el VWAP compren més quan el preu és per sota del VWAP i menys quan és per sobre: és una força petita que torna el preu cap al VWAP. Els creadors de mercat desfan l'inventari després d'una ràfega d'ordres agressives (Campbell, Grossman i Wang, 1993; Llorente, Michaely, Saar i Wang, 2002: en actius amb poca informació privada, com els índexs, els moviments amb molt volum es reverteixen). També poden pagar els qui compren trencaments que fallen i han de sortir pel seu stop. Esperança prèvia que alguna regla passi el filtre: un 5-10 % (suposat), perquè l'efecte és petit i el cost de 1,8 pb pesa molt.

## Regles comunes
Futurs NQ i ES d'1 minut, 9:30-16:00, del 2006 al 2026. VWAP de la sessió des de les 9:30 amb preu típic (H+L+C)/3 i volum real; σ = desviació ponderada per volum del preu típic respecte al VWAP. La senyal surt del tancament d'un minut i s'executa a l'obertura del minut següent. Objectiu: el primer tancament que creua el VWAP (sortida a l'obertura del minut següent). Stop: un tancament més enllà del nivell d'stop. Sortida per temps a les 15:55. Una posició alhora per índex, com a màxim 3 per dia. Cost: 1,8 pb per operació completa (com a sensibilitat també es dona 1,0 pb amb ordres limitades, però no compta per passar). Mesura principal: mitjana de NQ i ES. Descobriment 2006-2015, confirmació 2016-2026.
**Criteri per passar, tot alhora:** Sharpe net > 0 al descobriment; ≥ 0,3 a la confirmació i > 0 en cadascuna de les seves meitats; placebo (mateix minut d'entrada, mateixa durada i mateix sentit en dies a l'atzar, 2.000 sorteigs) amb p < 0,05; BH-FDR q = 0,10 sobre les 7 proves; Sharpe deflactat ≥ 0,9 amb N = 7.

## Les 7 proves
- **V0 · Bandes clàssiques.** De 10:00 a 15:30: tancament > VWAP + 2σ → curt; < VWAP − 2σ → llarg. Stop a 3σ (nivell fixat en entrar).
- **V1 · Bandes en dies de rang.** Només si el VIX d'ahir és per sota de la seva mediana de 252 dies i l'eficiència de 9:30-10:30 (|moviment net| / suma de |moviments de 5 min|) és ≤ 0,3. De 10:30 a 15:30, entrada a 1,5σ, stop a 3σ.
- **V2a · Desviació amb molt volum.** Cada 15 minuts de 10:30 a 15:00: z = ln(C/VWAP) / mitjana de |ln(C/VWAP)| a la mateixa hora en els 20 dies previs; volum relatiu = volum dels últims 15 minuts / la seva mitjana a la mateixa franja en 20 dies. Si |z| ≥ 1 i el volum relatiu ≥ 1,5 → contrari. Stop a una desviació típica més enllà de l'entrada; sortida al cap de 60 minuts si no arriba al VWAP.
- **V2b · Desviació amb poc volum.** Igual que V2a amb volum relatiu ≤ 0,8.
- **V3 · Trencament fallit.** Banda de soroll del paper (14 sessions, k = 1, sobre màx/mín de l'obertura i el tancament previ). Si a partir de les 10:00 un tancament surt de la banda i en els 30 minuts següents un tancament hi torna a entrar → posició contrària. Stop a l'extrem del trencament. Una per dia.
- **V4 · Divergència NQ-ES.** Cada 15 minuts de 10:30 a 15:00: s = desviació de l'NQ respecte al seu VWAP − la de l'ES; z = s / mitjana de |s| a la mateixa hora en 20 dies. Si |z| ≥ 2 → curt de l'índex que va al davant i llarg del que va al darrere, amb el mateix nominal. Es surt quan s creua el zero o a les 15:55; stop si |z| ≥ 4. Una per dia. Cost: 2 × 1,8 pb. La mesura és el parell.
- **V5 · Gap baixista extrem (pista del Mapa 2).** z = gap / mitjana de |gap| en 60 dies. Si z ≤ −3 → compra a les 9:31 i venda a les 10:00. Dades que no s'han mirat mai per a aquesta idea: NQ 2006-2014, i ES i YM 2006-2026. Passa si la mitjana neta per operació de les tres mostres juntes és > 0 amb placebo p < 0,05 i és positiva a cadascuna.
