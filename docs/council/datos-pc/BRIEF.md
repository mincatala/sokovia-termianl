# Junta «Base de datos Sokovia en el PC» · brief (1 ene 2027)

Pau: «quiero base de datos en mi ordenador en la carpeta de Sokovia Datos, todos los CSV, orden y claridad de toda la info que se recopila»; «diseña la mejor infraestructura para mi PC, mejora toda la data recopilada, más el forecast y surprises de todo, ordénalo por país»; «de Tradier la cadena de opciones y el flow, sobre todo, para poder hacer backtests luego»; «divide todo en agentes, quiero estructura de todo bien hecha».

Lee primero: `/mnt/project-files/datos-pc/INVENTARIO.md` (lo que hay hoy en el PC, verificado), el CLAUDE.md del repo (/home/user/sokovia-termianl/CLAUDE.md), `docs/RESEARCH.md`, `research/sokoresearch/store.py` y `backfill.py`, y el código del motor que toque tu tema (`collector.mjs`: ecal/SURP, official, fcst/fclog, g10, opt/tradier).

Reglas del dueño: nunca claves en código, repo, logs ni CSV (solo config.json del PC); repo público sin datos personales; no tocar las tareas programadas de newsletter/quant/«daily data» de Claude (las tareas de Windows "Sokovia ..." sí se pueden ampliar); point-in-time siempre (cada fila con cuándo se supo, `tk`); nada de borrar ni mover lo que Pau tiene en Sokovia Datos (Models/, zips, notebooks, PDFs); el motor puede estar escribiendo: copiar, no mover. Tradier: respetar el límite (compartir presupuesto con el escáner de opciones, ≤ 60 req/min en total es lo seguro) — un baneo es un riesgo real.

Tu rol está en tu prompt. Escribe SOLO tu fichero `/mnt/project-files/datos-pc/junta/<tu-id>.md` (máx. 900 palabras):
- 3 líneas de diagnóstico con números.
- Hasta 6 propuestas: ID (p.ej. ARQ-1), qué se construye exactamente (carpetas, ficheros, columnas, scripts, frecuencia), por qué sirve a Pau (Excel diario y backtests), esfuerzo S/M/L, riesgo.
- Una propuesta de reparto en agentes de implementación (qué agente hace qué, en qué orden, qué prueba cierra cada pieza).
No edites ningún fichero del repo ni del PC. Tu mensaje final: la lista de IDs y títulos, una línea cada uno.
