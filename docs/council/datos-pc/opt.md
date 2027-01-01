# opt · Opciones Tradier para backtests (1 ene 2027)

## Diagnóstico
1. El escáner pide unas **2.400 cadenas con greeks por pasada** (≈305 subyacentes × ≤7 vencimientos de 30-400 DTE, 1 req/s, ~40 min), dos veces al día: ~4.900 peticiones diarias. Solo guarda los marcados (`opt/days`, 90 días).
2. Doc oficial: 120 req/min por token, ventanas de 1 min. Greeks ORATS **cada hora desde ~10:15 ET**. Timesales: tick 5 días, 1 min 20 días, 5/15 min 40 días. Vencidos sin history. **Una sola** sesión de streaming; límite de símbolos no publicado y vigilancia de abuso.
3. Fallo latente: pasarse de cuota da **HTTP 400 «Quota Violation: Expires <ms>»**, no 429. `tradier()` no pausa con ese 400. Hoy lo evita solo el freno `X-Ratelimit-Available < 15`.

## Propuestas

**OPT-1 · Guardar todo lo que ya se pide (0 peticiones extra) · S · riesgo bajo.**
Cada cadena que recibe `optScan` se escribe completa en `db/raw/optchain/<día>/<HHMM>_<und>.ndjson.gz`, con escritor propio (no `rec()`, que acumula 4 MB en memoria). Añade `run`, `tk` y `spot`.

**OPT-2 · Fotos propias del universo core · M · riesgo medio (presupuesto).**
Universo:
- **A, todos los vencimientos** (~200 req): SPY QQQ IWM SPX(+SPXW) NDX VIX.
- **B, ≤13 vencimientos** (~340 req): XLF XLE XLK XLV XLI XLY XLP XLU XLB XLRE XLC SMH KRE TLT IEF HYG LQD GLD SLV USO UNG EEM EFA FXI EWZ IBIT.
- **C, top 100 por volumen de opciones** (columna `sum` del escáner), solo los vencimientos de <30 DTE que el escáner no cubre (~500 req).

Horarios (ET):
- 15:50 A; 15:54 B; 16:55 C, tras el escáner.
- **08:45 del día siguiente, A+B «pre»** (~540 req): captura el OI ya actualizado por la OCC, que es el único modo de medir el ΔOI del día t.
- Cada hora 10:20-15:20, SPY/QQQ/SPX con 5 vencimientos (~90 req/día), alineado con ORATS.

**OPT-3 · Esquema exacto · M · riesgo bajo.**
`db/pq/optchain/<día>.parquet`, una fila por contrato y foto:
- tiempo y contrato: `tk` (ms UTC), `ts_et`, `run`, `underlying`, `root`, `symbol`, `expiry`, `dte`, `exp_type`, `strike`, `cp`
- cotización: `bid` `ask` `bidsize` `asksize` `bid_date` `ask_date` `last` `last_volume` `trade_date` `open` `high` `low` `close` `prevclose` `volume`
- OI y greeks: `oi` + `oi_asof` (sesión anterior), `contract_size`, `iv`(=mid_iv) `bid_iv` `ask_iv` `smv_vol` `delta` `gamma` `theta` `vega` `rho` `phi` `greeks_at` (updated_at)
- subyacente y origen: `spot` `spot_tk` `src`

Son ~150 k filas por día, unos 8 MB en zstd (~2 GB al año). Excel no recibe la cadena completa: recibe las derivadas en `Sokovia Datos\3 Opciones\<tabla>\<día>.csv` (formato actual).

**OPT-4 · Derivadas diarias (`research/sokoresearch/optderiv.py`) · M · riesgo bajo.**
- `iv_surface`: DTE {7, 14, 30, 60, 90, 180, 365} × delta {10P, 25P, ATM, 25C, 10C}.
- `skew_term`: RR/BF 25Δ, ATM 30 d, 30/90 y VIX frente a la ATM de SPX.
- `gex_strike`: GEX/DEX por strike (OI·γ·S²·0,01·100, con el signo de los dealers declarado como supuesto) y zero-gamma.
- `pcr`: volumen, OI y prima.
- `flow`: vol_t, OI_t−1, **ΔOI = OI_pre(t+1) − OI_t−1**, vol/OI y lado aproximado (last frente a bid/ask: ≥0,6 buy, ≤0,4 sell).

**OPT-5 · Backfill de contratos vivos · M · riesgo medio.**
- `markets/options/lookup` da todos los símbolos en 1 petición. Luego `markets/history` por contrato (|K/S−1| ≤ 30 %): SPY ~6 k, QQQ ~5 k, SPX ~12 k contratos.
- Con ≤3.000 peticiones por tarde, SPY+QQQ tardan ~4 tardes.
- Se guarda en `db/hist/opt_daily_<und>.parquet` con `tk_backfill`.
- La IV se reconstruye con Black-Scholes (spot `yahoo_daily`, tipos `fred_daily`) y se marca `iv_reconstructed`. Los días con v=0 se descartan.

**OPT-6 · Streaming de flujo real (fase 2) · L · riesgo alto.**
- Una sesión `markets/events` con `filter:["timesale","quote"]` y ≤150 contratos: SPY/QQQ/SPX ±5 % de los 3 vencimientos más cercanos, re-suscritos cada hora.
- El bid/ask en cada print permite Lee-Ready, que sí da el agresor real.
- Coste: 1 `createSession` por reconexión. Unos 10-20 MB gz al día en `db/raw/opttape/`.
- Piloto: 20 símbolos, una semana.

## Presupuesto diario (misma cola `tradier()` a 1 req/s, así el total nunca pasa de 60/min)

| Pasada (ET) | Peticiones |
|---|---|
| pre 08:45 | 540 |
| horarias | 90 |
| escáner 14:00 | 2.450 |
| cierre A+B | 540 |
| escáner 16:15 | 2.450 |
| C | 500 |
| backfill | ≤3.000 |

Total ≈ 9.600 al día. El escáner tiene prioridad. Con `Available < 30` o el 400, pausa hasta `Expiry`; se recorta C primero.

## Qué sirve para backtests y sesgos
- **Supervivencia:** sin vencidos; el DTE corto solo es testeable desde hoy.
- **OI del día anterior:** nunca se une al volumen del mismo día.
- **Greeks hasta 60 min tarde** (`greeks_at`): recalcular con el mid al cierre.
- **Lado buy/sell aproximado:** solo OPT-6 da agresor.
- **Universo C variable:** guardar `universe_<día>.csv`.
- **PC apagado:** huecos en `optchain_status.csv`, sin rellenar.

## Reparto en agentes
1. **motor-opt** (collector.mjs): OPT-1, la pausa ante el 400 y OPT-2 sobre la cola `OPT.last`. Prueba: un `tradier()` simulado sin más de 60 peticiones en ninguna ventana de 60 s, más un día real escrito.
2. **store-opt** (store.py): compacta con el esquema de OPT-3 y crea la vista DuckDB. Prueba: tipos y columnas correctos, y `test_lookahead.py`.
3. **deriv-opt**: OPT-4 y los CSV. Prueba: una cadena sintética con IV conocida da un error < 0,1 vol, y el GEX coincide con un cálculo a mano.
4. **backfill-opt**: OPT-5, reanudable. Prueba: 50 contratos y ningún duplicado al ejecutarlo dos veces.
5. **stream-opt** (si Pau lo aprueba): OPT-6. Prueba: una semana estable y cada print con bid/ask.

Orden: 1 → 2 → 3, con 4 en paralelo y 5 al final.
