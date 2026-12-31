# Registre previ · Reversió a la mitjana en índexs (31 des. 2026, 20:50 Madrid)
Escrit abans de mirar cap resultat d'aquestes regles. Not investment advice.

## Pensament previ (sense dades)
- **Primers principis.** Una reversió paga si algú ven (o compra) per obligació i no per informació, i ningú més ràpid se la queda. Candidats: venedors forçats al tancament (fons que gestionen per volatilitat, crides de marge, ETF palanquejats, ordres MOC), pànic minorista, i intermediaris llargs de gamma que en dies calmats venen pujades i compren baixades. El nostre avantatge comparatiu és només aguantar posicions incòmodes i petites: 1-2 sobre 5. No en tenim de velocitat ni d'informació.
- **Inversió.** Ja hem fet el que garanteix no trobar res: moltes variants de finestres fixes, mostres curtes (2015-25) i proves amb poca potència. Ja rebutjats en aquest fil: corregir gaps de 9:31 a 10:00 (H4), contrari a l'excés de l'obertura (I3), comprar pànics intradia (I1), barrida i recuperació, absorció, recompres (A1). No els repetim.
- **Taxa base.** Un investigador sol que troba una reversió en índexs que aguanta fora de mostra, neta de costos: un 10-30 % per a la reversió diària (en part és una prima de risc, i per això dura) i un 5-10 % per a la intradia. És un supòsit.
- **Potència.** Un Sharpe de 0,4 en 10 anys dona t ≈ 1,3, i en 20 anys t ≈ 1,8. Per això fem servir mostres llargues: índexs des del 1990 i futurs des del 2006.
- **Pre-mortem.** Com fallaria: és prima de risc i es menja un 2008 (30 %); decau després de publicar-se, el 2013 (30 %); els costos i el finançament de nit se l'emporten (15 %); el règim ha canviat des del 2022 (20 %). Senyal d'alarma: 2016-26 pitjor que 2006-15.
- **Pista que ja tenim.** «Miedo agotado» (EMOCIONES-1): real per operació, però Sharpe de 0,3-0,4 com a estratègia perquè està poc temps al mercat.

## Regles comunes
Futurs NQ i ES, barres d'1 minut en horari regular, 2006-2026 (conjunt públic de Hugging Face). La mesura principal és la mitjana de NQ i ES (cartera 50/50 a 1x); també es dona cada un per separat. Cost: 1,8 pb per operació completa més 1 pb per nit mantinguda (finançament a Hyperliquid, xifra suposada). Sèrie diària amb zeros quan no hi ha posició.

**Criteri per passar, tot alhora:**
1. Sharpe net > 0 al tram de descobriment.
2. Sharpe net ≥ 0,3 al tram de confirmació, i > 0 en cadascuna de les seves dues meitats.
3. Placebo: mateixa finestra i mateix sentit en dies a l'atzar (2.000 sorteigs); p < 0,05 per al guany mitjà per operació a la confirmació.
4. BH-FDR q = 0,10 sobre les 7 proves.
5. Sharpe deflactat ≥ 0,9 amb N = 7. També es dona amb N = 60, comptant tot el fil.

## D1 · Pressió de venda al tancament → rebot l'endemà (1-3 dies)
Paguen els venedors forçats al tancament, i el que es cobra és la prima per donar liquiditat. Descobriment: índexs S&P 500 i Nasdaq-100 diaris (Yahoo), 1990-2005, entrant i sortint al tancament. Confirmació: futurs 2006-2026, entrant a l'obertura de la barra de les 15:59 amb dades fins al tancament de la de les 15:58.
- IBS = (C − L)/(H − L) del dia (futurs: de 9:30 a 15:58).
- **R1a**: llarg si IBS < 0,2; es manté 1 dia (de 15:59 a 15:59).
- **R1b**: llarg si el rendiment del dia ≤ −1,5 σ20 (desviació dels 20 dies previs); es manté 3 dies, sense solapar.
- **R1c**: curt si IBS > 0,8; 1 dia (cama curta, la més dubtosa).

## D2 · Pressió del tancament → es desfà durant la nit
Paguen els ETF palanquejats i els fons per volatilitat que operen al tancament en la direcció del dia; Àsia i Europa desfan la pressió. Descobriment 2006-2015, confirmació 2016-2026.
- **R2a**: z = rendiment del tancament previ (15:59) fins a les 15:00 / σ20. Si |z| ≥ 1,5, posició contrària de 15:59 a les 9:45 de la sessió següent.
- **R2b**: rendiment de l'última hora (15:00 → 15:58) / la seva mitjana absoluta de 20 dies. Si ≥ 2 en valor absolut, posició contrària de 15:59 a les 9:45 de l'endemà.

## D3 · Dies calmats, intermediaris llargs de gamma → la tarda torna a la mitjana
Quan els intermediaris són llargs de gamma (volatilitat baixa), es cobreixen venent pujades i comprant baixades. Descobriment 2006-2014, dades que cap prova d'aquest fil ha tocat. Confirmació 2015-2026; com que la idea ve en part de H1 (reversió a l'última mitja hora el 2023-25), també es demana que el 2015-2022 sigui positiu.
- TWAP = mitjana dels tancaments d'1 minut des de les 9:30. Desviació a les 14:00 = ln(C13:59/TWAP). Banda = mitjana de |desviació a les 14:00| dels 20 dies previs. Calmat = VIX d'ahir < mediana del VIX dels 252 dies previs.
- **R3a**: dia calmat i |desviació| > banda → posició contrària a les 14:01; es surt a l'obertura del minut següent al primer tancament que creua el TWAP, o a les 15:59.
- **R3b**: la mateixa regla en dies no calmats (control; s'espera ≤ 0).

## Ronda 2 · Rèplica de R1a amb la regla congelada (31 des. 2026, 21:25 Madrid, abans de mirar-la)
Resultat de la ronda 1: R1a passa els criteris 1-4, però falla el 5 (Sharpe deflactat 0,66 amb N = 7). R2b falla el criteri 1. La resta es rebutgen. No canviem cap llindar de R1a: IBS < 0,2, compra al tancament i venda al tancament de l'endemà, 1,8 pb + 1 pb per nit.
Mercats nous, que no s'han fet servir mai en aquest fil:
- Futurs YM (2006-2026) i RTY (jul. 2017-2026), amb la mateixa execució a les 15:59.
- Índexs al comptat diaris de Yahoo, 2006-2026, entrant i sortint al tancament: DAX, FTSE 100, Nikkei 225, Euro Stoxx 50 (des del 2007), CAC 40, Hang Seng, ASX 200, TSX, Dow Jones i Russell 2000.
Passa si: (a) la mitjana del Sharpe net dels 10 índexs al 2006-2026 és > 0,3; (b) n'hi ha almenys 7 de 10 amb Sharpe positiu; (c) YM i RTY tenen cadascun Sharpe net > 0,3; (d) el placebo conjunt (mateixos dies de retenció en dies a l'atzar) dona p < 0,05. Si passa, R1a queda validada com a candidata; si no, rebutjada. Compta com 1 prova nova (N = 8).
