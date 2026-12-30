# Bancos frágiles: puntuación FDIC frente a la acción · pre-registro (30 dic 2026, antes de ver resultados)

Pregunta (Pau, idea 2): un banco cotizado con mal balance cuya acción todavía no ha caído, ¿lo hace peor después? ¿Y uno con buen balance cuya acción ha caído lo hace mejor?

Datos: puntuación FDIC por banco (la misma del terminal, core.py del zip, 0-100, alto = más riesgo), agregada por grupo cotizado con pesos por activos (bkListed), trimestres 2006-2026. La señal se conoce el día fin de trimestre + 60 días. Precios ajustados de Yahoo de los 316 grupos que cotizan hoy (sesgo de supervivencia: faltan SVB, First Republic, Signature… y eso juega EN CONTRA de encontrar el efecto).

Variables, en la fecha de señal:
- S = percentil de la puntuación entre los grupos cotizados ese trimestre.
- R = rentabilidad de la acción en las 63 sesiones previas, menos KRE.
Resultado: rentabilidad de las 63 sesiones siguientes (de la apertura del día siguiente a la señal), menos KRE.

Pruebas (familia de 4, Bonferroni ×4):
- B1: correlación de rangos (S, resultado) media por trimestre < 0 (más riesgo → peor).
- B2: cartera «frágil sin castigar» (S en el quintil peor y R por encima de la mediana) menos el resto.
- B3: cartera «sana castigada» (S en el quintil mejor y R por debajo de la mediana) menos el resto.
- B4: interacción: el efecto de S es más fuerte cuando R es alto (regresión trimestral de rangos con S, R y S×R).
t de Newey-West sobre la serie trimestral (lag 1, los horizontes de 63 sesiones no se solapan entre trimestres). Descubrimiento 2006-2016, confirmación 2017-2026: para contar debe tener el mismo signo y p < 0,05 en ambas mitades y sobrevivir al ajuste en la muestra completa. Placebo: 500 permutaciones de S dentro de cada trimestre. Costes: 30 pb por vuelta en carteras de bancos pequeños. Solo trimestres con ≥ 100 grupos con datos.
Si nada pasa, la tabla del terminal puede seguir mostrando puntuación y acción juntas, pero sin llamarlo «candidato a corto».
