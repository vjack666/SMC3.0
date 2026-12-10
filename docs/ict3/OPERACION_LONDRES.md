# Operación de snapshots ICT 3.0 de Londres y Nueva York

**Vigencia:** consultar el [plan ICT-03–05](00_PLAN_TRABAJO_ICT3.md). ChatGPT coordina; Hermes está inactivo. El perfil del motor es D1/H4/H1/M15. No ejecutar comandos históricos sin comprobar la revisión y el feed.

## Estado operativo verificado

La revisión del 8 de diciembre de 2026 dejó Londres y Nueva York en `PARTIAL / NO-GO`. El terminal observado era `MetaQuotes-Demo`; el catálogo tenía 33 instrumentos, pero UKOUSD y USOUSD no estaban presentes. No se habilitó publicación canónica.

En la máquina, las seis tareas `ICT3_Session_*` de Londres/Nueva York se registraron deshabilitadas el 10 de diciembre desde el worktree aislado de integración M2. Las tareas antiguas de sesión también están deshabilitadas. Ninguna ejecuta capturas actualmente; esas rutas no se consideran producción hasta integrar el checkout y completar la transición autorizada.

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

Desde el checkout, `tools\london\registrar_sesiones.ps1` muestra el plan sin registrar tareas. `-Register` prepara las seis tareas deshabilitadas y conserva los nombres anteriores; `-Activate` es un corte separado. En el estado actual, las tareas siguen deshabilitadas y apuntan al worktree M2 aislado.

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
