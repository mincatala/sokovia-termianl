# ARQ · Arquitecto de datos · infraestructura en el PC

## Diagnóstico
- `db/raw` = 160 MB en 9 días (~18 MB/día gz), única verdad point-in-time; `db/pq` (160 MB) solo copia 15 tipos como columna `j`: no hay tablas.
- Espejo CSV 1,1 GB, casi todo repetido: cada registro `mkt` lleva 63 series × 520 días y cada `macro` 207 series con todo su mensual (`m0`+`m`) → 49 + 31 MB en 10 días para unos miles de datos nuevos.
- Sin catálogo, sin país, sin tablas de sorpresas/forecasts, sin Tradier. `autorun/daily.py` no está en el repo (no revisado).

## Propuestas

**ARQ-1 · Tres capas, un dueño cada una** (S, bajo)
1. `db\raw` (motor, intocable) = verdad, para siempre (~6,5 GB/año).
2. `db\tablas\<dataset>\<año>.parquet` (zstd) = canónico largo, reconstruible desde raw + hist; `connect()` añade vistas `t_<dataset>`.
3. `Sokovia Datos\` = solo espejo CSV para Excel (generado, nunca fuente). Si el Escritorio está en OneDrive: espejo en `C:\Sokovia Datos` + acceso directo.

**ARQ-2 · Tablas largas = registro de cambios** (M, medio)
`research/sokoresearch/tablas.py` despliega cada `j` en `(id, ref, valor)` y guarda fila solo si el valor de `(id, ref)` cambia respecto al último conocido, con `tk` de la primera vez y `src`. Cada dato aparece una vez; las revisiones salen solas como vintages.

| Tabla | De | Columnas |
|---|---|---|
| `mercado_diario` | mkt, yq, sect | id, fecha, cierre, tk |
| `macro_obs` | macro, official.json | pais, id, ref, valor, unidad, src, rev, tk |
| `calendario` | ecal | evento_id=hash(pais,título,fecha), pais, divisa, título, fecha_utc, impacto, consenso, previo, actual, tk_consenso, tk_actual |
| `sorpresas` | calendario | evento_id, pais, grupo, actual−consenso, z (σ últimos 24 del evento), tk |
| `forecast_sokovia` | fchist, fclog, fcpit | modelo, ref, sokovia, se, consenso, naive, primer_dato, revisado, tk_congelado |
| `bc_curvas` | g10 | pais, tenor, fecha, tipo, tk |
| `nowcast` | nowc | fuente, trimestre, fecha, valor, banda, tk |
| `bonos`, `posicion`, `cripto_liq`, `dots` | treas, lev, chain, dots | id, fecha, valor, tk |
| `gex`, `polymarket`, `opc_escaner` | gex, poly, opt | una fila por strike/resultado/flag, tk |

Clave `(dataset,id,ref,tk)`; idempotente (reconstruir dos veces = mismo hash). `ctx`, `hluniv`, `cflow` tal cual.

**ARQ-3 · Carpetas numeradas, por país y clase** (S, bajo)
```
00 LEEME.txt · CATALOGO.csv · MANIFEST.csv
1 Historico\            (existe, igual)
2 Grabacion diaria\     (existe; deja de crecer en tipos j, lo viejo se queda)
3 Macro por pais\US|EA|GB|JP|CA|AU|NZ|CH|NO|SE|CN\ series · calendario · sorpresas · banco_central
4 Forecasts y sorpresas\ forecast_sokovia · sorpresas_todas · sorpresas_indice_pais · nowcast
5 Mercados\Renta variable|Bonos y tipos|FX|Materias primas|Cripto|Volatilidad\
6 Opciones\Tradier\cadenas\<SUBY>\<AAAA-MM-DD>.csv · resumen_diario · flow ; Escaner\flags
7 Posicionamiento y flujos\ CFTC · ETF flows · GEX · leverage · stablecoins
8 Prediccion\ polymarket
9 Sistema\ ESTADO.html · logs\
```
País por tabla fija (divisa ecal → país, `EA_`/`rg` en macro; cripto → `GLOBAL`). El script solo escribe en 0, 2 (lo suyo) y 3–9: Models/, zips, notebooks y PDFs intactos.

**ARQ-4 · CATALOGO.csv y formato Excel** (S, bajo)
Una fila por CSV: `dataset;archivo;tabla_parquet;pais;clase;subclase;fuente;frecuencia;columnas;unidad;desde;hasta;filas;bytes;actualizado_madrid;tk_max;retraso_h;estado(OK/ATRASADO/VACIO);point_in_time;descripcion`. `;`, coma decimal, UTF-8 BOM, fechas ISO, `tk` Madrid + `tk_utc`. >1 M filas → un fichero por año. Escritura atómica (`.tmp`→`os.replace`); si Excel bloquea → `_nuevo.csv` + aviso en ESTADO.

**ARQ-5 · Integridad, tamaño, rotación** (S, bajo)
- `MANIFEST.csv`: sha256, filas, min/max ref y tk, raw de origen, hora.
- Cada noche: tablas append-only no encogen, ningún `tk` nulo o futuro, y búsqueda de claves (`tradierKey`, `Bearer`, tokens largos) en todas las salidas → si aparece, falla.
- Tamaño: macro + mercados < 50 MB/año; cadenas Tradier (~20 subyacentes) ~10 MB/día Parquet (~2,5 GB/año, para siempre). CSV de cadenas solo últimas 20 sesiones (rotación solo en `6 Opciones\Tradier\cadenas`, ficheros nuestros); lo antiguo bajo demanda (`python -m sokoresearch export opciones SPY 2027-01`). Espejo: de ~100 MB/semana a < 10 MB.

**ARQ-6 · `daily.py` ampliado, en el repo, sin claves** (M, medio)
- Subir `autorun/daily.py` al repo; rutas de `paths.py`, nunca lee config.json.
- "Sokovia Diario" 07:00: `compact` → `tablas` (incremental, marca en `db\tablas\_estado.json`) → `export` (espejo + CATALOGO + MANIFEST) → `verificar` → ESTADO.html.
- "Sokovia Estado" horaria: solo calendario, sorpresas, polymarket, ESTADO (< 60 s).
- Cadenas Tradier: captura dentro del motor (mismo limitador que el escáner, ≤ 60 req/min en total), tras el cierre (22:20 Madrid); `daily.py` solo exporta.
- Lockfile contra solapes; logs `9 Sistema\logs\`; salida 0 OK / 2 atrasado, visible en ESTADO.

## Reparto en agentes (orden)
1. **tablas** (ARQ-2). Prueba: dos reconstrucciones = mismo sha; cero claves duplicadas; `mkt` de 10 días ≈ 63×10 filas nuevas; `test_lookahead.py` verde.
2. En paralelo: **sorpresas-forecasts** (calendario, sorpresas, forecast, país). Prueba: sorpresa del último CPI = ecal; `tk_consenso` < `tk_actual` en el 100 %. **tradier** (cadenas + flow en el motor). Prueba: simulación en seco ≤ 60/min con backoff 429; foto SPY completa con greeks y OI.
3. **espejo-csv** (ARQ-3/4/5). Prueba: todo CSV se lee con `sep=';', decimal=','`; sha del MANIFEST cuadra; listado de carpetas personales idéntico antes/después.
4. **autorun** (ARQ-6). Prueba: dos ejecuciones seguidas sin cambios; horaria < 60 s; lock funciona.
5. **revisor**: claves en repo y salidas, point-in-time, LEEME en castellano. Cierra.
