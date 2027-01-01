# res · Investigador: base para backtests honestos y fáciles

## Diagnóstico
1. `rec()` (collector.mjs) solo graba cuando el valor cambia y no hay latido: hoy, una hora sin filas puede ser PC apagado, fuente caída o nada nuevo, y no se distinguen. El volcado cada 60 s pierde hasta 1 min si se va la luz o el PC se suspende.
2. El point-in-time está incompleto:
   - `official.json` solo guarda vintages de los últimos 36 periodos (línea 1585) y no está en `REC_T`, así que no queda en `raw/`.
   - `backfill._save` reescribe el Parquet entero y machaca las revisiones (`fred_cpi`, `fred_weekly`, `rates_3m`).
   - Consenso: `ff_consensus` acaba en mar 2025 y `raw/ecal` empieza el 23 dic 2026, así que faltan 21 meses.
3. Orden y catálogo:
   - El PC tiene 14 datasets en `db/hist` (13 MB) y la copia de la nube `research-hist` 91 (928 MB); muchos salen de `checks/` y no están en `SOURCES`.
   - 15 de los 18 tipos `raw` son una columna `j` con JSON.
   - No hay catálogo, ni país/clase, ni tabla de sorpresas.

## Propuestas

**RES-1 · Latido y huecos** (S, riesgo bajo)
- Motor: tipo `hb` en `REC_T`, sin deduplicar, cada 60 s: `{tk, sha, up_s}`. Tipo `src` en cada cambio de `status()`.
- `sokoresearch gaps` escribe `pq/_gaps.parquet` con columnas `start_utc, end_utc, min, cause`. Causas: `engine_off` (sin `hb` más de 3 min), `source_error` o `unchanged`.
- Se exporta como `Sokovia Datos\0 Calidad\huecos.csv`. Los backtests sobre datos grabados marcan o excluyen las barras `engine_off`.

**RES-2 · Vintages sin pérdida: primer dato vs revisado** (M, riesgo medio)
- Motor: tipo `off` que graba solo las vintages nuevas `{id, rg, ref, pub, v, prel}`. La poda a 36 periodos queda solo para el JSON de la app.
- `_save` seguro ante revisiones: el valor pasado que cambia se guarda en `hist/_rev/<name>.parquet` con `tk_seen`, y la fila nueva lleva `tk` = descarga.
- Vistas `obs_first` y `obs_latest`. Por defecto se usa el primer dato o el as-of; v59 ya mostró que las notas bajan con primeros datos.

**RES-3 · Catálogo, calendario de disponibilidad y vistas por país/clase** (M, riesgo bajo)
- `research/catalog.csv` (en el repo, sin datos): `series_id, dataset, col, clase (macro|tipos|fx|indice|materia|cripto|opcion), pais (US EA JP GB CH CA AU NZ NO SE CN XX), unidad, freq, fuente, tk_regla, lag_pub`.
- `store.connect()` añade la vista larga `obs(series_id, ts, tk, v, kind)` con `hist_*` y los `raw` aplanados por campo, y luego `v_<clase>` y `v_pais_<cc>`.
- `hist/_manifest.csv` (filas, rango, sha256, `code_sha`) y `backfill sync` para que el PC y la nube converjan.

**RES-4 · Sorpresas por país y panel diario ancho** (M, riesgo medio)
- Tabla `releases(pais, evento, ref, t_pub, cons, cons_tk, actual_primero, rev_prev, sokovia, sokovia_tk)`, hecha con `raw/ecal` (último consenso con `tk` < `t_pub`), `ff_consensus` y `fclog`.
- `surprise_z` causal: se divide por la σ de las sorpresas anteriores.
- `panel(cols, start, end, corte="21:00Z")` devuelve fecha × `clase.pais.serie`, as-of sobre `tk`, con una tabla `_edad_dias` al lado. Se guarda en Parquet y en `3 Panel\panel_diario.csv`.
- **Prueba de truncado:** el panel del día d con toda la base debe ser igual al panel con la base cortada a `tk ≤ corte(d)`.

**RES-5 · Calidad automática `sokoresearch qa`** (S, riesgo bajo)
- Se ejecuta en «Sokovia Diario» después de `compact`. Comprueba:
  - duplicados `(series, ts, tk)`;
  - `tk < ts + lag_pub` (datos del futuro) y `tk > ahora`;
  - saltos de más de 8σ robusta (se marcan, nunca se borran);
  - series sin actualizar durante más de 2× su frecuencia;
  - cambios de esquema y caídas de filas;
  - paridad raw ↔ pq.
- Salida: `0 Calidad\qa_<día>.csv` y una línea en `ESTADO.html`. Con un fallo de «futuro» o «duplicados», `test` se niega a usar esa serie.

**RES-6 · Backfills gratis que faltan** (M-L; riesgo: bloqueos a scripts)
- Macro: OECD MEI *Original Release and Revisions* (primeros datos G7+), ECB Real-Time Database, Philly Fed RTDSM + SPF, ECB SPF y ALFRED para PIB, PCE, retail, IP, claims y PPI.
- FX: el H.10 completo (faltan NZD, NOK y SEK), referencias diarias del BCE desde 1999 y CFTC TFF desde 2006.
- Índices: Yahoo `^N225 ^STOXX50E ^GDAXI ^FTSE ^GSPTSE ^AXJO ^SSMI`, con Stooq como segunda fuente.
- Materias primas: CFTC disaggregated desde 2006 y el Pink Sheet del Banco Mundial.
- Opciones:
  - Cboe (VIX9D/3M, VVIX, SKEW, put/call) y Deribit.
  - Tradier no guarda contratos vencidos, así que hay que hacer una foto EOD diaria: cadena + greeks con `updated_at` + OI, con `tk` del OI = mañana siguiente.
  - Universo fijo de ~10 subyacentes, unas 200 peticiones a ≤ 30/min, compartidas con el escáner.
- Consenso abr 2025-dic 2026: se declara como hueco, no se inventa.

## Reparto en agentes
1. **A-motor**: RES-1 y la parte de motor de RES-2 (`stamp.py`, `node --check`). Prueba: parar el motor 5 min y que `gaps` detecte `engine_off` con ±1 min de error.
2. **A-store**: RES-3. Prueba: `test_lookahead.py` en verde y las filas de `obs` = la suma de las fuentes.
3. **A-pit**: `_save` seguro ante revisiones y RES-6. Prueba: repetir un backfill no cambia nada, y una revisión forzada queda en `_rev`.
4. **A-qa** (en paralelo con A-pit): RES-5. Prueba: inyectar un duplicado, un `tk < ts` y un salto; deben saltar los tres.
5. **A-panel** (el último): RES-4. Prueba: la de truncado en 20 fechas, y las sorpresas de CPI/NFP 2007-2025 deben cuadrar con `fcpit`.

Gate y trials intactos; los CSV son copias, la investigación lee el Parquet. Not investment advice.
