# H48 · Zone bounce + break of failed zones, 7 daily futures — REJECTED

Registered 30 Dec 2026 (`research/hypotheses/H48_zone_bounce_break.toml`, sha256 7e0a9fff…4bb4) before the walk-forward.
First walk-forward (2006-2024 Sharpe 1.44, 19/19 years positive, PBO 0.00) had a look-ahead: the target could be hit on
the entry bar before the fill. Fixed (`h48fix.py`, target only from the next bar): walk-forward OOS 2006-2024 Sharpe 0.15,
max DD -20 %, 2025-26 Sharpe -1.03; family of 48 managements median Sharpe 0.00, 31 % positive; DSR (108 trials) 0.03;
frozen management at 25 bp -0.89. Rejected. Scripts and outputs: `/mnt/project-files/oil-sesion/zonas/h45/`.
H46 (adaptive stop/target) and H47 (per-market momentum weights) used the same flawed trades and are void.
