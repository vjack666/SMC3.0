# Reporte de bloqueos para GPT â€” ICT 3.0 (no 100% finalizado)

**Fecha (Ecuador):** 2026-12-09 12:30 -05:00 (aprox., sesiÃ³n local)  
**Repositorio local:** `C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0`  
**Rama local:** `main`  
**HEAD local:** `28d16fd docs(ict3): actualiza latest.json al snapshot validado 2026-12-09`  
**Remoto:** `origin https://github.com/vjack666/SMC3.0.git`

## PolÃ­tica aplicada (por instrucciÃ³n del usuario + restricciones de misiÃ³n)
- No se realizÃ³ `git push` porque el proyecto **no estÃ¡ 100% finalizado/certificado**.
- No se publicÃ³ nada a GitHub: existe `.github/workflows/ict3-validation.yml` con disparadores `push` y `pull_request` a `main` (y `workflow_dispatch`). La misiÃ³n indica: **no publicar si la publicaciÃ³n dispararÃ­a GitHub Actions**; retener commits validados localmente y reportar el bloqueador.
- No se ejecutaron Ã³rdenes de trading. No se usaron Codex Cloud/GitHub Actions/Hermes. No se reabrieron decisiones cerradas.

## Evidencia verificada en esta sesiÃ³n (local)

### MÃ³dulo 1 â€” Infraestructura del servidor (PARCIAL, con evidencia operativa actual)
- `python -m server_lifecycle status` / `health`: supervisor activo, `ok=true`, `port_8766_open=true`, worker PID activo, `revision_matches=true`.
- `GET http://127.0.0.1:8766/api/health`: `status=HEALTHY`, `mode=OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, `engine.state=LIVE`, `frontend_ready=true`, `weekly_state=NORMAL`, `catalog.supported_count=33`.
- MT5 reportado por health: `connected=true`, `state=CONNECTED` (cuenta DEMO verificada por guardas del cÃ³digo; no se muestran identificadores).
- Tareas Windows observadas (schtasks/Get-ScheduledTask):
  - `ICT3_Server_Supervisor` = Ready (logon interactivo, gate PowerShell).
  - `ICT3_Weekend_Reconcile` = Ready (semanal vie 15:00 y lun 00:00; lÃ³gica Ecuador UTC-05:00 en cÃ³digo).
  - `ICT3_Londres_0815_BST` / `_GMT` = Ready.
  - `ICT3_Londres_0815` compuesta = Disabled.
  - Otras tareas ICT/SMC existen deshabilitadas/histÃ³ricas (`ICT3_0830_*`, `ICT3_0840_*`, `ICT3_Londres_0830_BST/GMT`, `SMC3_8766_Monitor`, etc.) â€” requiere decisiÃ³n de limpieza/auditorÃ­a final para certificar â€œsin duplicadosâ€.
- Runtime nuevo escribible en `runtime/ict3-server-lifecycle/` (probe de escritura OK). ACL observada con control total para usuario/SYSTEM/Administradores.
- Cambio local mÃ­nimo de prueba (no publicado): `test_market_notices.py` actualizado para usar sÃ­mbolos vigentes del catÃ¡logo (`DE40/US500`) en lugar de alias antiguos (`GER30/SPX500`); el test fallaba antes por catÃ¡logo actual.

### Pruebas (local)
- `python -m pytest -q` â†’ **283 passed, 7 skipped, 1 warning** (Pandas4Warning no fatal desde ICT2 `narrative.py`).
- `python -m unittest discover -v` â†’ **201 tests OK, 2 skipped**.
- `node --check app.js` â†’ OK.
- `python -m compileall -q -f ...` (archivos clave) â†’ OK.

### Datos/publicaciÃ³n observada
- Londres local y remoto (`reports/ict3_london/latest.json`): snapshot `2026-12-09` `VALIDATED/PASS`, 190 archivos verificados, `engine_mode=OBSERVE_ONLY_NO_ORDER`.
- NY remoto canónico (`reports/ict3_newyork/latest.json`): existe y apunta al snapshot `2026-12-01` (`VALIDATED/PASS`, 202 archivos). El puntero sigue desactualizado respecto al corte esperado; la ruta local incorrecta `reports/ict3_ny/latest.json` no debe usarse.

## QuÃ© impide declarar 100% finalizado (bloqueadores)

### B1. PublicaciÃ³n GitHub dispara Actions (bloqueador de entrega)
- **Evidencia:** `.github/workflows/ict3-validation.yml` dispara en `push`/`pull_request` a `main`.
- **RestricciÃ³n:** misiÃ³n prohÃ­be publicar si dispara GitHub Actions; no deshabilitar controles sin autorizaciÃ³n.
- **Se necesita decisiÃ³n GPT/owner:** Â¿retener solo local? Â¿abrir rama sin push? Â¿autorizar PR/push sabiendo que corre Actions? Â¿ajustar workflow con autorizaciÃ³n explÃ­cita?

### B2. MÃ³dulo 2 (Londres/NY) no certificado de punta a punta
- Falta pipeline unificado Londres+NY con evidencia operativa controlada para ambos cortes (+15, DST IANA, Ecuador report, frescura/procedencia por proveedor, vela cerrada, SHA-256, promociÃ³n atÃ³mica, idempotencia, recuperaciÃ³n, sin duplicados, sin stale latest).
- NY latest remoto ausente (404). Historial indica puntero NY desactualizado en el pasado.
- La certificaciÃ³n recurrente exige ejecuciones reales observadas (no fabricables en esta sesiÃ³n).
- **Pregunta para GPT:** Â¿priorizar primero reparaciÃ³n/publicaciÃ³n NY local controlada y dejar publicaciÃ³n remota retenida por B1, o definir un flujo de release manual autorizado?

### B3. MÃ³dulo 3 (motor ICT/radar/UI) incompleto
- Pendiente eliminar dependencias activas M5/M1 del flujo activo; integrar radar y 4 grÃ¡ficos genuinos por instrumento; cumplir contrato HTTP activo; validaciÃ³n causal completa.
- **Pregunta para GPT:** Â¿quÃ© criterio de â€œintegrado al radar/appâ€ se considera evidencia mÃ­nima aceptable (UI screenshot/log HTTP/flujo end-to-end local)?

### B4. MÃ³dulo 4 (certificaciÃ³n histÃ³rica) incompleto
- Archivo de 2 aÃ±os existe y no debe recrearse, pero faltan certificaciones: semÃ¡ntica temporal/offset histÃ³rico, calendario, huecos inesperados (Ã­ndices con gaps largos conocidos), atribuciÃ³n proveedor, normalizaciÃ³n manifiesto, elegibilidad vela cerrada, restauraciÃ³n offline determinista, inventario aceptado/rechazado/no verificado.
- **Pregunta para GPT:** Â¿aceptamos `REVIEW_REQUIRED` con inventario explÃ­cito para gaps largos de Ã­ndices MT5 sin fuente MT5 idÃ©ntica, o se exige resoluciÃ³n alternativa?

### B5. MÃ³dulo 5 (investigaciÃ³n/replay) bloqueado por prerrequisitos
- Depende de MÃ³dulos 3/4 certificados para replay causal confiable. No se puede afirmar rentabilidad sin evidencia reproducible.
- **Pregunta para GPT:** Â¿quÃ© tamaÃ±o mÃ­nimo de muestra/ventana OOS y mÃ©tricas mÃ­nimas se exigen para â€œcompletadoâ€ en modo observaciÃ³n?

### B6. MÃ³dulo 6 (integraciÃ³n/release) incompleto
- Falta suite completa de integraciÃ³n operacional, reconciliaciÃ³n de ramas, release consolidado con rollback y evidencia de flujo completo.
- AdemÃ¡s hay muchas ramas/worktrees/histÃ³ricos locales no integrados; se requiere consolidaciÃ³n cuidadosa sin borrar.

### B7. Cierre de memoria/grafo/Engram no completado en esta sesiÃ³n
- No se actualizÃ³ Engram Cloud desde esta sesiÃ³n (sin acceso/herramienta Engram configurada en este entorno de chat).
- No se ejecutÃ³ `graphify update` despuÃ©s del cambio mÃ­nimo en `test_market_notices.py`.
- `docs/ict3/BITACORA_IA.md` y `docs/AI_MEMORY_GRAPH.md` no fueron actualizados para este cierre puntual.
- **Estado de cumplimiento de contrato de memoria:** `PARTIAL/BLOCKED` (faltan escrituras de cierre).

## Cambios locales no publicados (actuales)
- Modificados: `.gitignore`, `README.md`, `abrir-smc.cmd`, `diario.py`, `docs/AI_MEMORY_GRAPH.md`, `docs/ict3/00_PLAN_TRABAJO_ICT3.md`, `docs/ict3/BITACORA_IA.md`, `docs/ict3/OPERACION_LONDRES.md`, `ict.py`, `index.html`, `motor_smc/instrumentos.py`, `motor_smc/servicio.py`, `smc.py`, `test_market_notices.py`.
- Sin seguimiento (incluye artefactos locales/codex/tmp/datasets/reportes): varios directorios y archivos; revisar antes de cualquier commit/publicaciÃ³n.

## Solicitud concreta a GPT (instrucciones requeridas)
1. Prioridad exacta de ejecuciÃ³n para cerrar M1â†’M6 con mÃ­nimo riesgo, dado B1 (Actions al push a main).
2. DecisiÃ³n sobre publicaciÃ³n: Â¿cÃ³mo entregar sin disparar Actions no autorizadas? (rama local, PR con autorizaciÃ³n, parche, etc.).
3. Criterio de aceptaciÃ³n operacional para M1 (quÃ© evidencia mÃ­nima falta ademÃ¡s de health/supervisor/tareas visibles).
4. Criterio de aceptaciÃ³n para M2 NY/Londres cuando no se puede publicar remoto por B1.
5. Criterio para certificar M4 pese a gaps largos de Ã­ndices MT5 y reloj/procedencia histÃ³rica.
6. Si autoriza, lista de comandos/validaciones que GPT quiere ver en el prÃ³ximo reporte.

## Nota de seguridad
Este reporte no incluye credenciales, tokens, IDs de cuenta ni secretos. No se realizaron acciones destructivas ni publicaciÃ³n remota.


## Actualización técnica (resolución GPT, 2026-12-09 12:35 -05:00)

### Permisos / entorno (M1)
- `whoami /groups`: sesión de usuario estándar (`Medium Mandatory Level`), sin evidencia de elevación admin en esta sesión.
- ACL efectiva de `runtime/ict3-server-lifecycle`: `FullControl` para `SYSTEM`, `BUILTIN\Administradores` y `Eva\v_jac` (heredado). Probe de crear/escribir/renombrar/borrar en `runtime/ict3-server-lifecycle/_permprobe`: **OK**.
- `TEMP/TMP` actuales: `C:\Users\v_jac\AppData\Local\Temp` (resueltos también por Python del venv). No se reprodujo el fallo antiguo de ACL del runtime en esta sesión; el bloqueo histórico de ACL queda como incidente previo documentado, no reproducido ahora.
- OpenCode: no se encontró `opencode` en PATH de esta sesión; existe config de usuario en `%USERPROFILE%\.config\opencode\opencode.json` (modelo/MCP) y no hay `.opencode/` en el repo. No se aplicaron cambios de permisos OpenCode/globales.
- No se modificaron UAC/Defender/AppLocker/políticas del sistema.

### Corrección de ruta NY (M2)
- Ruta remota canónica verificada: `reports/ict3_newyork/latest.json` (HTTP 200/raw GitHub) apunta a `2026-12-01`, `VALIDATED/PASS`, 202 archivos, `entry_authorized` no aplicable en manifest pero `engine_mode=OBSERVE_ONLY_NO_ORDER`.
- Ruta incorrecta `reports/ict3_ny/latest.json` no existe en remoto (404). No se debe usar.

### Estado servidor/supervisor (evidencia actual)
- `server_lifecycle status/health` + `/api/health`: `HEALTHY`, puerto 8766 en escucha, worker vivo, `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`, MT5 conectado DEMO, `revision_matches=true`.
- No se reinició innecesariamente el observador sano; se usó estado existente.

### Pruebas (local)
- `pytest -q -rs`: **283 passed, 7 skipped, 1 warning**.
- Skips explicados: 2 desktop launcher (requieren escritorio interactivo/permiso de mostrar ventanas), 3 weekend Windows integration (requieren sesión interactiva Windows con acceso IPC local), 1 named-pipe connect live (requiere sesión Windows autorizada explícita), 1 isolated managed child (requiere Windows; skip por condición de entorno de prueba).
- `python -m unittest discover -v`: 201 OK, 2 skipped.
- `node --check app.js` OK; `compileall` OK en archivos clave.

### Publicación
- Producto no 100% finalizado: **no se publica código de producto**.
- Este reporte se publica solo en rama dedicada de reportes, basada en revisión remota verificada, sin PR a `main`.
- Workflow `.github/workflows/ict3-validation.yml` dispara solo en `push/pull_request` a `main` (y `workflow_dispatch`); no debería dispararse por push a rama de reporte.
