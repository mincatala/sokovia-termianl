# Junta «Base de datos en el PC» · síntesis (1 ene 2027)

Cuatro miembros: arquitecto de datos (`arq.md`), economista macro (`mac.md`), opciones/Tradier (`opt.md`), investigador de backtests (`res.md`).

## Diagnóstico común
- `Sokovia Datos` ya se llena sola (tareas de Windows «Sokovia Diario» 07:00 y «Sokovia Estado» cada hora, `autorun/daily.py`), pero 15 de los 19 tipos diarios son una celda con el JSON entero: ilegibles en Excel y repetidos (mkt 49 MB y macro 31 MB en 10 días).
- No hay nada por país. Las sorpresas del terminal solo cubren US (23 reglas) y EA (6), tienen la σ fijada a mano y viven en el navegador. El consenso grabado empieza el 23 dic.
- No se distingue un hueco por PC apagado de una fuente caída o de «nada nuevo».
- De Tradier solo se guarda el resumen del escáner (los contratos marcados), no la cadena.

## Lo que se construye (acordado)
1. **Tres capas.** `db\raw` sigue siendo la fuente de verdad y no se toca. Las tablas canónicas largas van en Parquet en `C:\Users\Pau\.terminal-geomacro\db\tablas\` (una fila solo cuando el valor de la clave cambia, con `tk` = la primera vez que se supo). `Sokovia Datos` queda como espejo en CSV para Excel (`;`, coma decimal, BOM, hora de Madrid más `tk` UTC).
2. **Carpetas de Sokovia Datos** (lo personal de Pau no se toca):
   ```
   LEEME.txt · CATALOGO.csv · MANIFEST.csv · ESTADO.html
   1 Historico\            (igual)
   2 Grabacion diaria\     (igual; desde hoy solo los tipos tabulares ctx, hluniv, cflow)
   3 Macro por pais\<US|EA|GB|JP|CA|AU|NZ|CH|NO|SE|CN>\ series · vintages · calendario · sorpresas · forecasts · banco_central
   4 Forecasts y sorpresas\ indice_sorpresas · sorpresas_todas · forecasts_todos · nowcasts · modelos_sokovia
   5 Mercados\ Renta variable · Bonos y tipos · FX · Materias primas · Cripto · Volatilidad
   6 Opciones\Tradier\ resumen_diario · superficie_iv · flow · gex_strike · cadenas\<SUBY>\<día>.csv (últimas 20 sesiones) ; Escaner\ flags
   7 Posicionamiento y flujos\ CFTC · ETF · GEX · apalancados · stablecoins
   8 Prediccion\ polymarket
   9 Calidad\ huecos · controles
   ```
3. **Sorpresas por país** (MAC-4): sorpresa = actual (primer dato) − consenso anterior a la publicación; σ = RMS de las 60 sorpresas anteriores del mismo indicador (mínimo 12; si no, se marca `sigma_ref`); `z_dir` con el signo «bueno para la economía»; índice por país × {inflación, crecimiento, empleo, total} con decaimiento exponencial. Histórico de consenso: copia pública del calendario de ForexFactory 2007-2025 (Hugging Face, solo en el PC, nunca en el repo), más `ecal` grabado. El hueco de abril 2025 a diciembre 2026 queda marcado, sin inventarse nada.
4. **Forecasts en una sola tabla** por país: Sokovia (macro.fcst, fclog, fchist), consenso, futuros de fed funds / forwards de g10 y nowcasts.
5. **Tradier** (OPT-1…5): captura propia en Python, separada del motor para no tocar el artifact. Cola ≤ 30 peticiones/min, que sumadas a las ≤ 60 del escáner quedan por debajo de las 120. El 400 «Quota Violation» se trata como una pausa. Fotos: cierre (15:00 y 16:00 ET), más una pasada a las 08:45 ET para el OI nuevo. Universo A (SPY, QQQ, IWM, SPX, NDX, VIX, todos los vencimientos) + B (ETFs de sectores, bonos, materias primas y países, ≤ 13 vencimientos). Parquet por día y subyacente, y tablas derivadas. Backfill del OHLCV diario de los contratos vivos de SPY y QQQ en tandas.
6. **Calidad** (RES-1, RES-5): tabla de huecos (motor apagado / fuente caída / sin cambios) a partir de los `tk`, y controles diarios (duplicados, `tk` en el futuro, tablas que encogen), además de buscar claves en todas las salidas.
7. **Sin cambios en el motor ni en el artifact**: todo es Python en `research/sokoresearch/` (va al PC con el `git pull` diario) más `daily.py`, que pasa a estar en el repo (`tools/autorun/daily.py`).

Queda para después (fase 2, con el visto bueno de Pau): el streaming de Tradier para el agresor real (OPT-6), el latido dentro del motor (RES-1 motor), las APIs oficiales de cada país para las vintages (MAC-3 completo) y que el terminal adopte el nuevo índice de sorpresas (eso pasa por el `terminal-organizer`).

## Reparto en agentes (contrato común)
Cada módulo expone `build(eng: Path) -> list[dict]`. Escribe `eng/db/tablas/<nombre>.parquet` y devuelve, por tabla, `{nombre, pais, clase, carpeta, fuente, freq, desc, parquet}`, donde `carpeta` es la ruta relativa del CSV dentro de Sokovia Datos. Cada tabla lleva `tk` (UTC) cuando tiene sentido.
- **A1 tablas** → `sokoresearch/tablas.py`: despliega los tipos `j` y clasifica por país y clase. Prueba: dos ejecuciones dan el mismo hash, sin claves duplicadas.
- **A2 macro** → `sokoresearch/macro_pais.py`: diccionario de indicadores, calendario, sorpresas, índice, forecasts, series y vintages por país. Prueba: sorpresa del último dato = ecal; `tk_consenso` < `tk_actual` en el 100 %.
- **A3 tradier** → `sokoresearch/tradier_cap.py`: captura, backfill y derivadas. Prueba: simulación del limitador, foto real de SPY completa con greeks y OI.
- **A4 espejo + autorun + calidad** → `sokoresearch/espejo.py`, `calidad.py`, `tools/autorun/daily.py`. Prueba: todo CSV se lee con `sep=';'`, el MANIFEST cuadra, las carpetas personales quedan idénticas y la pasada horaria tarda menos de 60 s.
- Revisor final: claves, point-in-time y LEEME.
