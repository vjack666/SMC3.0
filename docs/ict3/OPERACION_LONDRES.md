# Operación de snapshots ICT 3.0 de Londres y Nueva York

**Vigencia:** consultar el [plan ICT-03–05](00_PLAN_TRABAJO_ICT3.md). ChatGPT coordina; Hermes está inactivo. El perfil del motor es D1/H4/H1/M15. No ejecutar comandos históricos sin comprobar la revisión y el feed.

## Estado operativo verificado

La revisión del 8 de diciembre de 2026 dejó Londres y Nueva York en `PARTIAL / NO-GO`. El terminal observado era `MetaQuotes-Demo`; el catálogo tenía 33 instrumentos, pero UKOUSD y USOUSD no estaban presentes. Ese estado es histórico; no acredita las capturas actuales.

**Comprobación local 2026-12-10 11:31 Ecuador:** el runtime aislado está integrado en `main`, limpio y alineado con `origin/main` (`03f2cce33cf010f49871bf6d008da33c543872a0`). Tras el merge documental #6 se volvió a alinear el checkout que consumen las tareas. De las seis tareas `ICT3_Session_*` configuradas para Londres/Nueva York, están habilitadas las cuatro fases de captura y lectura de las sesiones 08:15; Londres 08:30 y las tareas legacy siguen deshabilitadas. Las cuatro tareas apuntan al runtime y al despachador común, con configuración de cuenta y archivo Dukascopy externos. No hay ejecuciones todavía (`LastRun=1999-11-30`, `LastTaskResult=267011`, `HAS_NOT_RUN`). El preflight sin inicializar MT5 ni publicar importó motor `f453bf2a9d35997cec774048a7ead25237399ac9`, perfil D1/H4/H1/M15 y catálogo 33; el enrutamiento asigna 31 instrumentos a MT5 y 2 a Dukascopy; configuración externa resuelve `MetaQuotes-Demo`; archivo histórico presente con 3284 CSV. El viernes 11-12, los disparos válidos de invierno son Londres 03:20/03:40 y Nueva York 08:16/08:30, hora Ecuador; los disparos alternativos de verano son filtrados por el gate IANA. La sesión Windows estaba activa y suspensión AC/DC tenía timeout cero; revalidar en la ventana antes de inferir disponibilidad.

Los punteros canónicos leídos en GitHub todavía son Londres `2026-12-09` (`VALIDATED`, 190 archivos) y Nueva York `2026-12-01` (`VALIDATED`, 202 archivos). No se ha demostrado captura LIVE, nueva publicación, lectura positiva, recuperación operacional ni recurrencia. M2 permanece `PARTIAL / NO-GO`; estas rutas no se consideran certificadas hasta completar los gates del plan.

## Diagnóstico histórico P0 (23-11-2026)

`READY` fue un resultado histórico y no acredita operación actual. Entonces se comprobó el checkout principal, el motor ICT2 fijado, MT5 conectado y un reloj de broker de +7200 segundos. El resultado del motor debía interpretarse con un `cutoff` explícito y convertirse desde el reloj MT5 a UTC. El proceso requería el terminal abierto y una sesión activa.

## Horarios de los días hábiles

| Mercado y corte local | Captura local | Lectura local | Captura Ecuador verano / invierno | Lectura Ecuador verano / invierno |
| --- | --- | --- | --- | --- |
| Londres 08:15 | 08:20 | 08:40 | 02:20 / 03:20 | 02:40 / 03:40 |
| Londres 08:30 | 08:35 | 08:40 | 02:35 / 03:35 | 02:40 / 03:40 |
| Nueva York 08:15 | 08:16 | 08:30 | 07:16 / 08:16 | 07:30 / 08:30 |

Windows dispone de disparadores para las horas UTC posibles; el despachador comprueba `Europe/London` o `America/New_York` y registra la conversión a `America/Guayaquil`. Las transiciones estacionales se calculan por separado. Londres 08:15 y Nueva York 08:15 requieren la vela M15 cerrada desde las 08:00; Londres 08:30 requiere las dos primeras velas desde 08:00.

## Plan local de Windows y salida para GPT

Desde el checkout, `tools\london\registrar_sesiones.ps1` muestra el plan sin registrar tareas. `-Register` prepara las seis tareas deshabilitadas y conserva los nombres anteriores; `-Activate` es un corte separado. En la comprobación del 10-12, cuatro fases de las sesiones 08:15 están activas y apuntan al worktree runtime sincronizado con `main`; las fases Londres 08:30 están deshabilitadas. Esta activación inicia canarios observacionales, no certifica producción.

Las fases llaman a `tools/london/session_dispatch.py` y dejan un registro JSONL en `data/ict3_schedule/`. El lector solo habilita `advance_gpt=true` para `CANONICAL_CERTIFIED` de la fecha y sesión solicitadas, después de releer el puntero y los artefactos por SHA. La entrega automática a GPT no se ha demostrado.

## Certificación, fallos y recuperación

1. El exportador conserva D1/H4/H1/M15, `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.
2. La certificación requiere los 33 instrumentos, las 132 combinaciones símbolo-marco, velas M15 cerradas en el corte, frescura, resolución DEMO y captura dentro de la ventana correspondiente. `PASS` estructural puede coexistir con `CANONICAL_BLOCKED`.
3. La publicación verifica el inventario y los hashes antes de avanzar los punteros. Londres 08:15 y Nueva York 08:15 usan su `latest.json`; Londres 08:30 usa `latest_0830.json`.
4. MT5 sin sesión, feed obsoleto, festivo, símbolo no resuelto o fallo de publicación dejan el puntero anterior sin cambio. La recuperación local permanece fuera de los punteros canónicos.
5. El lector rechaza punteros de otra fecha, snapshots incompletos y recuperaciones históricas. La salida mantiene la política observe-only y no incluye credenciales ni datos privados de cuenta.

Para consultar las opciones del productor sin iniciar una captura, ejecutar `python tools/london/run_daily.py --help`. El ejemplo histórico del 23 de noviembre con `--no-publish` es solo una referencia; no ejecutarlo como evidencia operativa actual.

## Evidencia remota al 9 de diciembre de 2026

Londres tenía 31/33 instrumentos; UKOUSD y USOUSD seguían sin resolver. `reports/ict3_newyork/latest.json` apuntaba al 1 de diciembre. El PR #3 de certificación no estaba fusionado. El estado de captura y la recurrencia debían verificarse nuevamente antes de retirar el NO-GO.
