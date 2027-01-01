# H51 · Long only above moving averages, with an ADX filter, seven commodity futures — REJECTED

Fixed before running (30 Dec 2026, Pau). Script and output: `/mnt/project-files/oil-sesion/barrido/h51.py`, `h51_resultado.txt`.
15 configs (EMA 10/50, 20/100, 50/200, price > SMA 50 / SMA 200; ADX(14) none / > 20 / > 25), same engine as H50.
2001-2024: no config has a positive alpha against equal-risk buy and hold beyond t 0.52 (best SMA 50: alpha +0.3 %/yr,
DSR 0.09 with 145 trials, at 25 bp Sharpe -0.02; random long/flat blocks with the same exposure p 0.08). The rules are
buy and hold at half the exposure (beta 0.4-0.6). ADX lowers the Sharpe in all 10 cases where it is added. 2025-26 had
been seen in H50; shown for reference only.
