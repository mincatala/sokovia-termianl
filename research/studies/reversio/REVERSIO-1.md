# Reversió a la mitjana en índexs · rondes 1 i 2 · 31 des. 2026
Registre previ: `PREREG-reversio.md` (fet abans de mirar cap resultat). Dades: futurs NQ, ES, YM i RTY d'1 minut (2006-2026, conjunt públic de Hugging Face) i índexs diaris de Yahoo. Cost: 1,8 pb per operació més 1 pb per nit (finançament a Hyperliquid, xifra suposada). Not investment advice.

## Ronda 1 · 7 proves (cartera NQ+ES)
| Prova | Descobriment | Confirmació | Meitats | Placebo p | Veredicte |
|---|---|---|---|---|---|
| R1a · tanca al 20 % inferior del rang (IBS < 0,2) → compra a les 15:59, ven a les 15:59 de l'endemà | 0,04 (índexs 1990-2005) | **0,97** (2006-26, t 4,6) | 0,98 / 0,97 | < 0,001 | Passa 1-4, **falla el Sharpe deflactat (0,66 < 0,9)** |
| R1b · dia ≤ −1,5 σ → compra 3 dies | 0,10 | 0,34 | 0,37 / 0,30 | 0,50 | Rebutjada |
| R1c · IBS > 0,8 → curt 1 dia | −0,43 | −0,15 | 0,11 / −0,39 | 0,13 | Rebutjada |
| R2a · dia ≥ 1,5 σ a les 15:00 → contrari de 15:59 a 9:45 | −0,02 | −0,36 | 0,05 / −0,88 | 0,89 | Rebutjada |
| R2b · última hora ≥ 2× → contrari de 15:59 a 9:45 | −0,16 | 0,61 (2016-26) | 0,58 / 0,66 | 0,01 | Falla el descobriment: només funciona des del 2016 |
| R3a · dia calmat, lluny del TWAP a les 14:00 → contrari | −0,45 | −0,74 | −0,69 / −0,81 | 0,79 | Rebutjada: a la tarda hi ha continuació, no reversió |
| R3b · el mateix en dies no calmats (control) | −0,43 | −0,57 | | 0,99 | Rebutjada |
BH-FDR (q 0,10): passen R1a i R2b. Sharpe deflactat de R1a: 0,66 amb N = 7 i 0,005 amb N = 60 (tot el fil).

## Ronda 2 · rèplica de R1a amb la regla congelada en mercats nous
| Mercat | Sharpe 2006-26 | 2006-15 | 2016-26 | Ops. | pb/op. | Placebo p |
|---|---|---|---|---|---|---|
| Russell 2000 (comptat) | 0,86 | 1,04 | 0,66 | 1.231 | 21,9 | < 0,001 |
| YM futur | 0,73 | 0,87 | 0,56 | 891 | 17,6 | < 0,001 |
| RTY futur (des del 2017) | 0,66 | | 0,66 | 448 | 17,9 | 0,03 |
| Dow Jones (comptat) | 0,65 | 0,90 | 0,39 | 1.018 | 16,0 | < 0,001 |
| Nikkei 225 | 0,45 | 0,60 | 0,27 | 1.101 | 13,2 | 0,01 |
| ASX 200 | 0,42 | 0,52 | 0,32 | 1.193 | 9,6 | 0,006 |
| Hang Seng | 0,29 | 0,05 | 0,61 | 1.053 | 9,8 | 0,05 |
| TSX | 0,08 | 0,03 | 0,12 | 1.116 | 4,1 | 0,33 |
| FTSE 100 | −0,31 | 0,05 | −0,71 | 1.137 | −2,6 | 0,92 |
| CAC 40 | −0,40 | −0,01 | −0,82 | 1.122 | −5,3 | 0,97 |
| Euro Stoxx 50 | −0,42 | −0,23 | −0,62 | 1.034 | −6,3 | 0,97 |
| DAX | −0,44 | −0,32 | −0,57 | 1.002 | −6,5 | 1,00 |
Criteris: (a) mitjana dels 10 índexs 0,12 < 0,3 ✗; (b) 6 de 10 positius < 7 ✗; (c) YM 0,73 i RTY 0,66 > 0,3 ✓; (d) placebo conjunt p < 0,001 ✓. **No passa com a regla universal.** Als EUA funciona en els quatre índexs, en futurs i al comptat, i a les dues dècades; a Europa s'inverteix. Abans del 2006 era zero als EUA (S&P 500: 0,00 el 1990-99 i 0,06 el 2000-05).

## R1a als EUA (NQ+ES, 2006-2026, descriptiu)
- 925 operacions a l'NQ, encert del 58 %, +24 pb per operació (guany mitjà +119 pb, pèrdua mitjana −107 pb), pitjor operació −8,8 %. Està al mercat el 18 % dels dies.
- Cartera NQ+ES a 1x: CAGR del 9,8 %, caiguda màxima del −14,2 %. Pitjors dies: 4-IV-2025 (−6,1 %) i 20-XI-2008 (−5,8 %).
- Per any: tots positius tret del 2015 (−0,59), el 2018 (−0,10) i el 2026 fins a l'abril (−0,90). Dades noves de maig a desembre de 2026 (índexs al comptat, fora de tota prova): Nasdaq-100 +1,46, S&P 500 +0,62, Russell +0,79, Dow −0,60.
- Llindar: IBS < 0,1: 0,79 · 0,15: 0,90 · 0,2: 0,97 · 0,25: 0,99 · 0,3: 0,98 · 0,4: 0,89. La superfície és plana.
- Costos de 3,6 pb + 3 pb per nit: 0,80. Sense les setmanes de venciment: 0,78 (els índexs al comptat, que no tenen venciments, donen 0,6-1,1).
- L'hora compta: amb senyal a les 15:45, 0,68; a les 15:30, 0,47. Sortint a les 9:45 de l'endemà, 0,37; a les 12:00, 0,61. El rebot arriba sobretot durant la sessió següent.
- Amb Primera senyal (2019-26): correlació 0,09, i el Sharpe conjunt amb el mateix risc puja a 1,51 (1,21 i 1,02 per separat).
- Hyperliquid, un any (10.000 camins): 1x mediana +9 %, probabilitat de perdre 16 %; 2x +18 %, caiguda > 25 % en un 5 %; 3x +27 %, caiguda > 25 % en un 22 %. Una operació dolenta pot costar un 6 % a 1x.
- Als comptes fondejats no es pot fer servir: Topstep i Apex obliguen a tancar abans del final de la sessió, i aquesta regla manté la posició de nit.

## Lectura
És la millor pista de reversió del fil i probablement real als EUA. Paguen els qui venen als darrers minuts (fons per volatilitat, ETF palanquejats, crides de marge, ordres al tancament). Però no està validada segons les nostres regles: falla el Sharpe deflactat, s'inverteix a Europa sense que en sapiguem el motiu i no existia abans del 2006. Coincideix amb el naixement dels ETF palanquejats (juny 2006), però això és una pista, no una prova.

## Pas següent, fixat ara
Regla congelada (IBS < 0,2 a les 15:58, NQ i ES, entrada a les 15:59 i sortida a les 15:59 de l'endemà) apuntada cada dia en un registre de senyals, sense diners o amb 1 MNQ. Revisió amb 60 operacions noves (uns 4 mesos). S'abandona si el guany mitjà net és ≤ 0. No es provaran més variants d'aquesta família amb les dades d'abans del 2027.
