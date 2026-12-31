> **Actualització 31-XII-2026.** El paper `Sokovia-Primera-Senyal-paper.pdf` substitueix aquest informe. Afegeix una prova fora de mostra amb dades del 2006 al 2019 que la regla no havia vist: Sharpe 0,28 (t 1,1) amb tres índexs i −0,17 en la prova de l'autor del 2017–19 amb quatre. Per això rebaixa el Sharpe realista a 0,3–0,7, el palanquejament prudent a 2–3x i els números dels comptes fondejats.

# Primera senyal (MNQ) · validació completa · 31 des. 2026
Dades: futuresss (Hugging Face, revisió c9a6359), 1 minut, MNQ/MES/MYM/M2K, 6 maig 2019 – 1 maig 2026, 1.743 sessions. Not investment advice.

## 1. Reproducció
- El zip es reprodueix exactament: 387 operacions, 12.533,36 USD (original) i 12.132,36 USD (stop 1 %).
- Reconstrucció independent des de les dades crues (hora de Chicago, final de barra → inici de barra a NY; tancament previ = sessió regular anterior, amb tancament anticipat a les 13:00): 387 operacions, idèntiques dia a dia.

## 2. Validació (MNQ, costos Hyperliquid 1,8 pb anada i tornada, 1x)
| Versió | Ops | Encert | Mitjana | Sharpe | 2019–22 | 2023–24 | 2025–26 | t |
|---|---|---|---|---|---|---|---|---|
| Original | 387 | 64 % | +11,7 pb | 1,11 | 1,15 | 1,45 | 0,47 | 3,24 |
| Stop 1 % | 387 | 61 % | | 1,21 | 1,32 | 1,43 | 0,44 | |
| Estrès 2,4 pb | 387 | 63 % | +11,1 pb | 1,05 | | | 0,40 | 3,08 |
| Només llargs | 310 | 67 % | +13,4 pb | 1,05 | | | 0,70 | |
| Només curts | 77 | 52 % | +4,7 pb | 0,38 | | | −0,61 | 1,02 |
- 270 variants (finestra 10–40 sessions, metxa 0,3–0,5, banda ×0,8–1,2, última revisió 11:00/13:00/14:55, sortida 15:29/15:59): totes amb Sharpe > 0, mediana 1,19 (p10 0,91, p90 1,43). En 2025–26, mediana 0,47. Sortir a les 15:29 dona millor resultat (1,33 davant de 1,00), però és una troballa a posteriori.
- Filtres: sense el filtre dels 4 índexs, 0,81 (−0,32 en 2025–26); sense el filtre de gap, 0,79; sense cap dels dos, 0,39. Els dos filtres aporten.
- PSR(0) 0,997. DSR amb N = 270: 0,91 si les proves de l'autor tenien una dispersió com la meva graella (0,19); 0,21 si era de 0,5. Bootstrap del Sharpe des de 2019: [0,57; 1,93]; des de 2025: [−0,95; 2,09].
- És parenta de la Zona de soroll (mateixa idea: sortir del moviment normal a la mateixa hora). Correlació diària 0,41; juntes, a parts iguals de risc, Sharpe 1,57 davant de 1,40 i 1,23 per separat (maig 2019 – jul. 2025).
- Pèrdua de força: 2025 −0,21 (stop 1 %), 2026 +2,48 en 17 operacions.

## 3. S&P 500 (MES, mateixa regla)
396 operacions, 60 % d'encert, +4,6 pb, Sharpe 0,49 (0,63 / 0,36 / 0,22), t 1,35. No supera el llindar. A Hyperliquid existeix xyz:SP500 (fins a 50x, diferencial 0,14 pb), però l'avantatge és massa petit.

## 4. Hyperliquid i palanquejament (stop 1 %, bootstrap per blocs de 5 dies)
Kelly complet sobre l'històric 24x, però amb el Sharpe recent (0,44) seria unes 9x; caiguda intradia pitjor −5 % sense stop (amb stop, −1 %).
| Palanq. | CAGR mediana | P(pèrdua a 1 any) | P(caiguda > 25 % en 3 anys) | P(caiguda > 50 % en 3 anys) |
|---|---|---|---|---|
| 1x | 6 % | 9 % | 0 % | 0 % |
| 3x | 19 % | 10 % | 3 % | 0 % |
| 5x | 31 % | 11 % | 28 % | 0,3 % |
| 8x | 50 % | 12 % | 81 % | 6 % |
| 10x | 62 % | 14 % | 95 % | 18 % |

## 5. Compte fondejat 50K (MNQ amb stop 1 %, nocional actual 54.200 $/contracte, 3,72 $ per operació)
Per contracte: +65 $ de mitjana, 61 % d'encert, guany mitjà 281 $, pèrdua mitjana −273 $, pitjor −548 $, 38 % dels dies amb ≥ 150 $.
Normes (consultades el 31 des. 2026): Topstep 49 $/mes, objectiu 3.000 $, MLL 2.000 $ intradia que es bloqueja al saldo inicial, consistència 55 %, activació 149 $, cobrament amb 5 dies ≥ 150 $, màx. 50 % del saldo o 2.000 $, 90 %. Apex EOD 20,27 $ (preu promocional), objectiu 3.000 $ en 30 dies, arrossegament EOD de 2.000 $, DLL 1.000 $, activació 79 $, 5 dies ≥ 250 $, consistència 50 %, topalls 1.500–3.000 $, 6 cobraments, 100 %.
| Empresa · contractes | Passa al 1r intent | Fondejat: ≥ 1 cobrament | Any amb reinicis: net mitjà | P(net > 0) | Només 2025–26: net mitjà |
|---|---|---|---|---|---|
| Topstep · 3 MNQ | 43 % | 47 % | 1.931 $ | 62 % | 51 $ |
| Topstep · 4 MNQ | 37 % | 35 % | 2.182 $ | 62 % | −22 $ |
| Apex · 4 MNQ | 34 % | 38 % | 1.890 $ | 72 % | 521 $ |
| Apex · 6 MNQ | 52 % | 35 % | 2.654 $ | 85 % | 1.080 $ |
| Apex · 8 MNQ | 60 % | 35 % | 2.871 $ | 89 % | 1.439 $ |
A Topstep, el MLL intradia de 2.000 $ mata el compte fondejat (només sobreviu un any el 13 %). A Apex, l'arrossegament de final de dia no veu les caigudes intradia i l'avaluació és barata; si el preu fos el de tarifa (no el promocional), el ROI baixa molt.

## 6. Veredicte
L'efecte és real i robust en 2019–24 i és parent d'un efecte publicat (Zarattini). Però en 2025–26 el Sharpe cau a ~0,45, i aquest tram ja el va veure l'autor. Recomanació de procediment: congelar la versió amb stop 1 %, fer 100 operacions en paper (com proposa el mateix zip) i, si es manté, començar amb 3x a Hyperliquid o 1 compte Apex amb 4–6 MNQ.
