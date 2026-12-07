# EUR/CAD | Lectura historica del minimo previo

Estudio descriptivo nuevo sobre el archivo congelado de eurcad_pdl_m15_v1. No es validacion independiente. Sin ganancias, perdidas, ATR, ordenes ni comparacion de rentabilidad.
La unidad es un dia nativo del broker con cobertura completa. Ventana: la primera M15 cuya mecha cruza el minimo anterior y las cuatro M15 cerradas siguientes. El resultado es el lado del cierre D1, no el movimiento de Nueva York.
Grupos disjuntos: ninguna M15 cierra debajo; alguna cierra debajo y una posterior cierra estrictamente arriba; alguna cierra debajo sin recuperacion en esta ventana. El empate al cierre D1 va aparte.
Fuente SHA-256: 892c9fd82c967caec864a6f3b4c91cc4ec74c722a3df72f84b091e125cf680eb

| Bloque | Patron | Cierre D1 arriba | Cierre D1 debajo | Empate |
|---|---|---:|---:|---:|
| development | Mecha por debajo, ningun cierre debajo | 27 | 13 | 0 |
| development | Cierre debajo, luego recupera | 26 | 24 | 1 |
| development | Cierre debajo, no recupera en la ventana | 12 | 30 | 0 |
| check | Mecha por debajo, ningun cierre debajo | 24 | 14 | 0 |
| check | Cierre debajo, luego recupera | 20 | 18 | 0 |
| check | Cierre debajo, no recupera en la ventana | 7 | 17 | 0 |
| confirm | Mecha por debajo, ningun cierre debajo | 12 | 8 | 0 |
| confirm | Cierre debajo, luego recupera | 3 | 7 | 0 |
| confirm | Cierre debajo, no recupera en la ventana | 2 | 8 | 0 |
| visual | Mecha por debajo, ningun cierre debajo | 0 | 0 | 0 |
| visual | Cierre debajo, luego recupera | 1 | 1 | 0 |
| visual | Cierre debajo, no recupera en la ventana | 0 | 0 | 0 |
| seen_november | Mecha por debajo, ningun cierre debajo | 1 | 2 | 0 |
| seen_november | Cierre debajo, luego recupera | 0 | 0 | 0 |
| seen_november | Cierre debajo, no recupera en la ventana | 1 | 2 | 0 |

No se cambia el protocolo original. Las zonas se usan de contexto: el modelo con FVG/OB no mejoro de forma reproducible en el estudio original. El filtro M5 de la caja NY v4 responde a otra pregunta y no se incorpora a este conteo.

Casos del replay visual:
- 2026-06-05: Cierre debajo, luego recupera; cierre D1 -1; PDL 1.61034.
- 2026-06-10: Cierre debajo, luego recupera; cierre D1 1; PDL 1.60775.
