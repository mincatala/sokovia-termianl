# H59 · Hyperliquid liquidation pools on 30 coins: magnet and absorption — rejected

30 Dec 2026, Pau. `/mnt/project-files/oil-sesion/barrido/h59*`. HL 1h candles Jun-Dec 2026 (HL keeps 5000 bars) for 30 coins.
No OI history, so pools = the page's volume model (leverage 5-50x, 0.2 % bins, 1 %/h decay, consumed when traded through).
Magnet (hit within 48 h, big pools vs small/empty, same distance in sigma): 1st half +1.4 to +5.8 pp, 2nd half -3.3 to +3.2 pp
(mostly negative). After absorbing a big pool (>= 3x median consumption), signed in sweep direction: 1st half 1h -18 bp (t -2.5),
4h -30 bp; 2nd half 1h +1, 4h +17 bp. Signs flip; continuation net 4h -9 bp, fading -9 bp. Same as H21 and the oil stop study.
