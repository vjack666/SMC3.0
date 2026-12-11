# Consolidación integral ICT 3.0 — candidato aislado

Estado: **PARTIAL**. Coordinación GPT-6 Sol, esfuerzo medio. Subagentes GPT-6 Sol, esfuerzo medio: inventario, ciclo de vida y seguridad, sesiones/UTC/OHLC. La primera asignación a otro modelo se interrumpió y se sustituyó tras la instrucción del usuario. No se atribuye trabajo terminado a esos agentes interrumpidos.

## Base y preservación

- `vjack666/SMC3.0` `main` remoto verificado en `6dd8c7f578047171454886a149c88bf89b539202`, con 18 ramas remotas. Checkout de integración `integration/ict3-unified` creado desde esa revisión en un worktree aislado. El checkout operativo está en `28d16fd` y conserva cambios locales.
- Inventario: 18 worktrees registrados, un clon de preflight no registrado, una copia del pin ICT2 `f453bf2a9d35997cec774048a7ead25237399ac9`, y directorios de scratch con archivos sin registrar. Ninguna fuente original se ha movido, borrado ni fusionado.
- Fuentes recuperadas en este candidato: cambios M2–M6 del worktree `codex/ict3-06-07-20261211`, M1 del worktree `codex/module1-server-lifecycle-20261209` y herramientas M7 del worktree `codex/ict3-provider-portability-20261211`. La suite completa se ejecutó con `ICT3_ICT2_SOURCE` fijado a la revisión exacta.

## Decisiones por fuente

| Fuente | Disposición | Motivo |
| --- | --- | --- |
| `codex/ict3-06-07-20261211` | Recuperada selectivamente | M2 UTC, captura OHLC, M3 gráficos de corte, M5 replay sintético y M6 cambio de fuente. Su informe previo de 349 tests es antecedente hasta repetir suite completa aquí. |
| `codex/m2-dukascopy-session-hours-20261211` | Duplicada | El código de horario dominical coincide byte por byte con el candidato. |
| `codex/module2-session-pipeline-20261209`, `recovery/ict3-historical-20261210` | Ya incorporadas en `main` | No repetir cherry-pick. |
| `codex/module1-server-lifecycle-20261209` | Integración en revisión | El circuito persistente y el arranque semanal requieren probar fallos de escritura y configuración externa de cuenta. |
| `codex/module3-engine-20261209` | Pendiente de reconciliación | Radar, FVG, watchlist y UI de cuatro gráficos son adicionales. La UI antigua consulta cuatro rutas legadas y no conserva identidad de fuente común, por lo que no se incorpora sin adaptar su transporte. |
| `codex/module3-historical-certification-20261209` | Pendiente de prueba de elegibilidad | Verificador B4 y corrección de conteos requieren cotejo con recibos originales. |
| `codex/ict3-provider-portability-20261211` | Herramientas recuperadas, integración parcial | Registro de contratos, inventario y preflight pasan pruebas offline. La descarga queda sujeta a bindings aprobados. Faltan adaptador Dukascopy y conexión completa del preflight a cada entrada operativa. |
| `SMC3.0.m6-integration-scratch-v2-20261210`, `SMC3.0.module5-scratch-20261210` | Preservadas para comparación | Replay y descubrimiento de perfiles adicionales requieren cotejar el contrato causal con M5/M6 actuales. |
| Ramas remotas anteriores y documentación de reportes | Preservadas | No sobrescribir el plan y bitácora vigentes con versiones anteriores. |

## Evidencia y bloqueos

- Suite completa del candidato: **462 PASS, 7 SKIP, 1 advertencia Pandas4** del pin ICT2 (63,11 s). M5/M6 focal: 44 PASS; M7 focal: 31 PASS con `PYTHONPATH` de raíz y `tools`; Londres/NY focal: 154 PASS. La primera invocación M7 sin ruta de `tools` falló en recolección y se corrigió la invocación. La primera suite completa mostró contaminación entre pruebas porque el fixture M5 cargaba otra copia del pin y alteraba `sys.modules`; se corrigió el fixture y la repetición completa pasó. `node --check` y la prueba JS de transición M6 pasaron.
- El flujo de publicación M2 tenía una discrepancia entre el inventario antiguo y los nuevos sidecars/PNG/GZIP. El candidato ahora exige el inventario versionado, calcula los hashes sobre bytes crudos y verifica el artefacto remoto simulado. La suite focal Londres/NY pasó **154 pruebas**. El presupuesto de 32 MB para documentos compactos y otro de 32 MB para capturas se verifican por separado, con inventario exacto y SHA-256 en ambos. Esta prueba es offline; faltan ventanas reales y lectura remota operativa.
- B4 permanece **0/1.032** en el archivo principal. El paquete separado candidato de un segmento no tiene recibo que vincule los bytes y hash del exportador exacto con los CSV, ni calendario versionado MetaQuotes-Demo para clasificar huecos. El hash declarado del exportador difiere del blob Git. No se promueve el 1/1.032 a aceptado.
- Observación de Eva del 11 de diciembre a las 15:11 Ecuador: supervisor detenido por cierre semanal, worker ausente, puerto 8766 sin listener. La tarea de las 15:00 terminó con código 0; el log indica `WEEKEND_OFF`. El marcador persistente seguía `OPEN` con tres fallos. El corte no prueba drenaje porque el worker ya estaba ausente.
- El M1 integrado valida el marcador persistente, registra el intento antes del arranque y conserva el intento consumido ante fallo de escritura al liberar. La regresión M1/M2 pasó 101 pruebas, con 7 omisiones de casos interactivos. La importación de `tools` y del motor ICT2 se verificó desde un proceso nuevo. El ciclo real de reapertura del lunes sigue pendiente.
- Alcance de seguridad: D1/H4/H1/M15, 31 instrumentos MT5 y UKOUSD/USOUSD de Dukascopy, cuenta DEMO, `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`. Ninguna prueba ejecutó órdenes ni publicación.

## Propuesta de release y rollback

Completar la suite offline desde este worktree y la prueba de integración del inventario binario. Conservar estados `PARTIAL` donde falten recibos o ventanas reales. La promoción se revisa con una comparación del diff de este candidato contra `6dd8c7f`, un manifiesto de archivos y evidencia de tests. Rollback propuesto: conservar `6dd8c7f` como punto de retorno y revertir el futuro commit de integración mediante una nueva revisión, sin reescribir historial ni tocar los datasets originales. Ningún despliegue, push, merge, tarea Windows o GitHub Actions forma parte de este candidato.
