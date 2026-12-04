# Auditoría independiente consolidada

**Fecha de corte:** 2026-12-04
**Zona horaria:** America/Guayaquil (UTC-05:00)
**Sistema:** ICT 3.0 / SMC 3.0

## A. Dictamen ejecutivo

La auditoría operativa no pudo establecer qué hace actualmente el sistema en su instancia real: `127.0.0.1:8766` rechazó TCP y no devolvió respuesta HTTP durante la comprobación realizada a las 11:38:43 -05:00.

Capacidades demostradas por evidencia directa:

- Existe un repositorio público con resultados publicados y manifiestos para sesiones Londres, Nueva York y Asia.
- Los punteros `latest` observados existen y conservan cortes, referencias de versión, validaciones declaradas y conteos de archivos.
- Hay cachés locales extensos de MT5 `.hcc` y `.tkc`, con actividad reciente según metadatos de archivos.
- No se observó ninguna ejecución de Actions ni releases públicos.

Errores demostrados:

- No se confirmó un error funcional del sistema. La única contradicción demostrable fue operacional: la instancia local de referencia no estuvo accesible.

Limitaciones principales:

- No fue posible observar la app ni sus solicitudes reales.
- No se verificaron datos originales de mercado provenientes de MT5.
- No se pudieron comprobar detectores, reglas, vida de POI, ejecución, riesgo, diario, alertas ni publicación automática.
- No se recalcularon los snapshots publicados ni los datasets.

## B. Alcance y entorno

Entorno comprobado:

- Dirección efectiva: `127.0.0.1:8766`.
- Resultado TCP: `TcpTestSucceeded=False`.
- Solicitud HTTP: `GET http://127.0.0.1:8766/` falló por conexión rechazada.
- No se observó MT5 en ejecución mediante una interfaz accesible.
- No se obtuvo cuenta, modo, versión ni commit vigente de la instancia.

Fuentes usadas:

- Respuesta real de TCP/HTTP local.
- Inventario en modo lectura de cachés locales MT5.
- API pública de GitHub para metadatos y resultados.

No se modificó código, configuración, datos de producción ni cuentas. No se enviaron órdenes ni se ejecutaron publicaciones.

## C. Inventario real

| Capacidad | Visible | Con salida | En funcionamiento | Independiente | Estado |
|---|---:|---:|---:|---:|---|
| Servidor 8766 | Sí, como dirección | No | No | Sí, conexión probada | NO COMPROBABLE |
| Aplicación web | No | No | No | No | NO COMPROBABLE |
| Detección ICT/SMC | No | No | No | No | NO COMPROBABLE |
| Cachés MT5 locales | No en app | Sí, inventario HCC/TKC | No implica feed vivo | No calculado | PARCIAL |
| Snapshots Londres | No en app | Sí, remotos | No probado | Existencia verificada | OBSERVADO SIN VALIDAR |
| Snapshots Nueva York | No en app | Sí, remotos | No probado | Existencia y hash parcial | OBSERVADO SIN VALIDAR |
| Snapshot Asia | Sí en repositorio | Sí, remoto | No probado | Existencia verificada | OBSERVADO SIN VALIDAR |
| Publicación GitHub | No | Sí, archivos JSON | No observado | Existencia remota | INCONCLUSO |
| GitHub Actions | No | API sin workflows/runs | No observado | API verificable | NO COMPROBABLE |
| Diario MT5 | No | No | No | No | NO COMPROBABLE |
| Riesgo y ejecución | No | No | No | No | NO COMPROBABLE |
| Alertas | No | No | No | No | NO COMPROBABLE |

## D. Matriz de pruebas

| ID | Capacidad | Caso y corte | Esperado | Observado | Evidencia | Estado | Límite |
|---|---|---|---|---|---|---|---|
| INST-001 | Acceso local | 8766, 11:38:43 -05:00 | Respuesta TCP/HTTP | TCP rechazado; HTTP falló | `TcpTestSucceeded=False` | VERIFICADO — FALLA | Solo instancia consultada |
| INST-002 | App y servidor | Inicio de auditoría | Interfaz disponible | Sin respuesta HTTP | WebException de conexión | NO COMPROBABLE | Falta servidor/app activa |
| MT5-001 | Datos originales | Inventario local | HST/BIDASK/exportación verificable | Solo cachés HCC/TKC | 677 HCC, 117 TKC | PARCIALMENTE VERIFICADO | No se decodificó ni autentificó |
| MT5-002 | Procedencia | CSV locales | Series exportadas desde MT5 | CSV indican Dukascopy | Nombres/rutas de datasets | NO COMPROBABLE | No son prueba MT5 |
| GH-001 | Resultados Londres | Main, 2026-12-02 | Puntero vigente | latest apunta a 08:15Z | SHA y manifiesto observados | OBSERVADO SIN VALIDAR | Cálculo no recalculado |
| GH-002 | Resultados Nueva York | Main, 2026-12-01 | Puntero vigente | latest apunta a 08:15Z | SHA y hash parcial coincidentes | OBSERVADO SIN VALIDAR | Cálculo no recalculado |
| GH-003 | Resultados Asia | Main, 2026-11-30 | Snapshot verificable | Snapshot presente; sin latest | Manifest presente | OBSERVADO SIN VALIDAR | Cobertura incompleta |
| GH-004 | Publicación automática | API Actions | Workflow/run observable | 0 workflows/runs | API pública | NO COMPROBABLE | Podría haber otro mecanismo |

## E. Examen de detectores

No se ejecutó. Los detectores de estructura, BOS, CHOCH, FVG, Order Block, barrido, retest, M5/M1 y referencias son **NO COMPROBABLES** porque no hubo servidor, app ni datos originales autorizados para recalcularlos.

## F. Examen de herramientas

Escáner, ranking, POI, referencias, seguimiento, alertas, diario, entrada, stop, objetivo, riesgo y gobernador quedaron **NO COMPROBABLES**.

No se detectó evidencia directa de órdenes reales o demo durante esta auditoría.

## G. Reglas efectivas

No fue posible establecer cuáles reglas aplica el motor de producción en este corte. Las expectativas de causalidad, cierres, dos confirmaciones, retest, invalidación, conservación de POI y exclusión de ATR/OTE permanecieron como criterios pendientes.

## H. Coherencia servidor–app–GitHub

- Servidor–app: no observable por ausencia de servidor HTTP.
- App–GitHub: no observable sin app.
- Servidor–GitHub: no observable sin servidor.
- GitHub: los manifiestos existen y, donde hubo coincidencia, el SHA del contenido de Nueva York coincide con el hash declarado por el puntero.

## J. Hallazgos priorizados

| Problema | Evidencia | Impacto observado | Severidad |
|---|---|---|---|
| Instancia 8766 inaccesible | Rechazo TCP y HTTP | Bloquea observación operativa completa | ALTA |
| Datos originales MT5 no identificados | Solo HCC/TKC, sin HST/BIDASK/exportación legible | Impide comprobaciones independientes | ALTA |
| Autonomía de publicación no demostrada | 0 Actions observables; otros mecanismos no revisados | Evita atribuir publicación a una programación | MEDIA |

## K. Estado de ejecución y autonomía

La única autonomía demostrada fue la existencia remota de artefactos históricos. No existe evidencia de que fueran publicados automáticamente durante esta auditoría.

No se observó ejecución demo ni real. No se atribuyeron operaciones manuales al motor.

## L. Evidencia económica disponible

No hay datos económicos utilizables para una evaluación. Los manifiestos son declaraciones de validación y cobertura, no prueba de rentabilidad.

## M. Pruebas pendientes

1. Iniciar o exponer el servidor real en `127.0.0.1:8766` o proporcionar acceso autorizado a su equipo.
2. Permitir capturas de la app y consultas de datos solo en modo lectura.
3. Proporcionar una exportación MT5 verificable: HST, datos BIDASK o registros originales con símbolo, broker, temporalidad, tipo de precio y timestamps.
4. Ejecutar una ventana viva de al menos dos cierres M5 y un cierre M15.
5. Revisar el mecanismo real de publicación identificado fuera de Actions, sin inspeccionar código más allá de metadatos necesarios.

## Cierre obligatorio

“Con la evidencia obtenida, hoy este sistema puede hacer únicamente que existan resultados remotos visibles en GitHub y que se puedan examinar sus manifiestos. Se comprobó mediante consulta pública de metadatos y archivos, inventario local de cachés MT5 y prueba directa del puerto 8766. Presenta estos fallos demostrados: ninguna instancia funcional respondió en `127.0.0.1:8766` durante la auditoría. No quedó demostrado que pueda hacer detecciones reales, operar, calcular desde MT5 original, sincronizar app-servidor-GitHub o publicar automáticamente. Para resolver esas dudas se necesitan estas pruebas: acceso al servidor/app, datos originales MT5, una ventana de observación viva y evidencia del mecanismo real de publicación.”
