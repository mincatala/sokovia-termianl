# MAC · Economista macro · la macro por país

## Diagnóstico
- Sorpresas solo USD y EUR: 23 reglas US (`FFM`) + 6 EA (`FFM_EA`) en `index.html`; σ **fijo a mano** (p. ej. NFP 70K, CPI 0,1); viven en localStorage 150 días. ForexFactory trae 9 divisas (USD EUR GBP JPY CAD AUD NZD CHF CNY) y 7 se tiran.
- El histórico de consenso empieza el 23 dic (`db/raw/ecal`, 9 días); `ecal.json` se sobrescribe cada semana. `fclog` solo US y 9 modelos.
- Oficial: `official.json` tiene 59 series (46 US, 13 EA). No hay nada de UK, JP, CA, AU, NZ, CH, NO, SE ni CN, salvo los tipos y curvas de `g10.json` (10 divisas, 800 días).

## Fuentes gratuitas de consenso histórico (comprobadas en la web el 1 ene)
- **Calendario ForexFactory 2007-01 → 2025-04-07 en Hugging Face** (`Ehsanrs2/Forex_Factory_Calendar` y copias: 83,4k filas, 9-10 divisas; DateTime, Currency, Impact, Event, Actual, Forecast, Previous). La ficha dice MIT, pero los datos son de FF y la ficha pide «solo investigación». Se guarda en el PC y **nunca en el repo público**. Hora Asia/Tehran → convertir.
- El hueco de 2025-04 a 2026-12 se rellena con las páginas semanales de FF (`calendar?week=dec1.2026`) desde el PC, a 1 semana/min. Si Cloudflare bloquea, hueco documentado, sin insistir; desde ahora, `ecal` grabado cada hora.
- Descartados: Investing.com y TradingView (sin API, bloquean scripts), Trading Economics y Bloomberg ECO (de pago).
- El mercado como consenso alternativo ya está en el PC: Polymarket (`poly`, `polymacro`) para US CPI, NFP, paro y Fed.
- Primer dato y vintages: ALFRED para US; **ALFRED fuente OECD (MEI, vintages desde 2010)** para el resto de la OCDE; las APIs oficiales sin clave (ONS, StatCan WDS, ABS SDMX, SSB, SCB, ECB, Eurostat con `geo`=DE/FR/IT/ES); e-Stat JP con appId gratuito en config.json. CN: NBS no sirve para scripts, así que se usa OECD/FRED.

## Propuestas

**MAC-1 · Diccionario de indicadores** (S, riesgo bajo)
- Fichero `3 Macro por pais\_diccionario\indicadores.csv`, un solo mapeo para todo.
- Columnas: `ind_id;pais;grupo(infl|crec|empleo|politica|confianza|vivienda);nombre;ff_moneda;ff_titulo_regex;transform(mm|yy|qq_saar|nivel|cambio);unidad;dir(+1|-1);impacto;fuente_oficial;serie_oficial;sigma_prior`.
- Sustituye `FFM`/`FFM_EA` (pasan a generarse de aquí) y añade unos 15 indicadores por país.
- `pais`: US, EA, DE, FR, IT, ES, UK, JP, CA, AU, NZ, CH, NO, SE, CN.
- NO y SE no salen en FF: solo series y mercado, sin sorpresa.

**MAC-2 · Calendario histórico por país** (M, riesgo medio: scraping)
- Fichero `3 Macro por pais\<PAIS>\calendario.csv`.
- Columnas: `evento_id(ind_id|periodo_ref);pais;ind_id;titulo;hora_utc;hora_madrid;impacto;periodo_ref;consenso;previo_anunciado;previo_revisado;actual_primer;fuente_consenso(ff_hf|ff_web|ff_live);tk_consenso;tk_actual`.
- `previo_revisado` es el «Previous» del mes siguiente, lo que da la revisión gratis.
- Con `ff_live`, `tk_consenso` es la última hora en que se vio el consenso antes de la publicación.
- Fuentes: HF (2007-2025), relleno de la web y raw `ecal`. Se deduplica por `evento_id`, con prioridad live > web > hf.

**MAC-3 · Series oficiales y primer dato** (L, riesgo medio: 12 APIs)
- `<PAIS>\series.csv`: `fecha_ref;ind_id;valor;unidad;fuente;vintage;tipo(primer|ultimo);tk`.
- `<PAIS>\vintages.csv`: largo, todas las vintages, append only.
- US sale de `official.json` + ALFRED. El resto, de OECD-ALFRED (histórico) + API nacional (desde hoy), grabando cada vintage nueva.
- Política monetaria por país desde `g10.json`: tipo oficial, 3/6/12m, 2y y próxima reunión.

**MAC-4 · Sorpresas point-in-time e índice tipo Citi** (M, riesgo bajo)
- Sorpresa en unidades: `s = actual_primer − consenso`, en la transformación de FF (m/m %, K, nivel) y redondeada a los decimales del consenso.
- Estandarización: `σ_i,t = √(media de s² de las últimas 60 sorpresas del mismo ind_id con fecha < t)`. Es el RMS, porque se supone que el consenso no tiene sesgo; el sesgo se guarda aparte.
- Con menos de 12 casos se usa `sigma_prior` y la marca `sigma_fuente=prior`.
- `z = s/σ`, `z_dir = z·dir` (positivo = mejor crecimiento/empleo o más inflación). También la revisión estandarizada del previo: `rev_z = (previo_revisado − actual_primer_anterior)/σ`.
- `<PAIS>\sorpresas.csv`: `evento_id;pais;grupo;ind_id;hora_utc;consenso;actual;sorpresa_u;sesgo_hist;sigma;sigma_fuente;n_hist;z;z_clip(±3);z_dir;rev_z;tk`.
- Índice = `surpIndex` de Today (90 d, semivida 14 d, clip ±3) + peso por impacto; el terminal adopta la misma fórmula:
  - Pesos High 1, Medium 0,5, Low 0,25, fijados ex ante (no optimizados).
  - Por país × {infl, crec, empleo, total}, diario.
  - Se guarda en `_global\indice_sorpresas.csv`: `fecha;pais;grupo;indice;n_90d;n_high_90d;tk`.

**MAC-5 · Forecasts en una sola tabla** (M, riesgo bajo)
- `<PAIS>\forecasts.csv`: `ind_id;periodo_ref;fuente;valor;se;banda_lo;banda_hi;horizonte;tk_forecast;actual_primer;error;grado`.
- Fuentes por valor de `fuente`:
  - `sokovia`: `fclog` congelado, y `fcpit` para el histórico.
  - `consenso_ff`.
  - `polymarket`: media implícita de los tramos.
  - `fedfunds_fut` y `g10_fwd`: 3×6, 6×12 y 12×24 por divisa, a partir de la política monetaria de MAC-3.
  - `gdpnow`, `nyfed` y `sokovia_bridge`: de `nowcast.json`.
- El grado es `fcGradePit` donde exista. Nunca se reescribe una fila pasada: solo se añade `actual_primer`/`error`.

**MAC-6 · Exportación y lectura en Excel** (S, riesgo bajo)
- Paso nuevo en `autorun/daily.py` (tarea «Sokovia Diario», 07:00) que escribe `Sokovia Datos\3 Macro por pais\`: `_diccionario\`, `_global\` (índice, `calendario_semana.csv` con todos los países de la semana y consenso vs Sokovia) y una carpeta por país con los 5 CSV.
- Mismo formato que hoy: `;`, coma decimal, BOM, horas Madrid + `tk` UTC.
- Tablas base en Parquet `db/pq/macro_pais/` con vistas DuckDB; los CSV son vistas reescribibles.
- Nada de borrar ni mover lo que Pau ya tiene en Sokovia Datos.

## Reparto en agentes (en este orden)
1. **dicc** (MAC-1) escribe `indicadores.csv` y el generador de `FFM`.
   - Prueba: cada título de FF de 2024 en las 9 divisas con impacto High/Medium está mapeado o listado como ignorado, y los mapeos US/EA reproducen los de `index.html`.
2. **cal** (MAC-2) hace el importador HF + raw `ecal` + relleno web (`sokoresearch backfill ff_hist`).
   - Prueba: conteo por país y año sin huecos > 2 semanas fuera del hueco documentado; NFP de ene-2007 = 167K / 115K.
3. **ofi** (MAC-3) hace un conector por país.
   - Prueba: el último valor coincide con la web oficial en 3 indicadores por país; las vintages son append only (hash del fichero anterior contenido).
4. **surp** (MAC-4) hace `sokoresearch surp`.
   - Prueba: test de look-ahead (σ_t calculado solo con fechas < t, con datos futuros alterados a propósito sin que cambie nada) y reconciliación con `SURP` del terminal en los 9 días grabados (|Δs| = 0).
5. **fc** (MAC-5) hace la unión de forecasts.
   - Prueba: cada entrada de `fclog` aparece con su `tk_forecast` anterior a `hora_utc`.
6. **export** (MAC-6) integra en `daily.py`.
   - Prueba: se abre en Excel, los 15 países tienen 5 CSV y un re-run idéntico da el mismo hash.

Cambios en el terminal (σ PIT, más países en `SURP`) solo vía `terminal-organizer`; claves solo en config.json.

Fuentes: [HF Forex_Factory_Calendar](https://huggingface.co/datasets/obrotowy/Forex_Factory_Calendar/viewer/default/train), [ficha MIT](https://huggingface.co/datasets/Tropstan/Forex_Factory_Calendar/blob/main/README.md), [scraper semanal FF](https://gist.github.com/pohzipohzi/ad7942fc5545675022c1f31123e64c0c), [ALFRED · OECD](https://alfred.stlouisfed.org/source?soid=48), [OECD MEI revisions DB](https://www.oecd.org/en/publications/undertaking-revisions-and-real-time-data-analysis-using-the-oecd-main-economic-indicators-original-release-data-and-revisions-database_146528313656.html).
