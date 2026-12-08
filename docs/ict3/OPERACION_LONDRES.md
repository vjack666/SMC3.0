# Operación de snapshots ICT 3.0 de Londres y Nueva York

La verificación del 8 de diciembre de 2026 dejó ambos mercados en estado
operativo `PARTIAL`. La sesión de datos requiere la cuenta MT5 DEMO autorizada
en el usuario interactivo de Windows. En el catálogo observado de
`MetaQuotes-Demo`, `UKOUSD` y `USOUSD` estaban ausentes. La evidencia y el
estado de las tareas instaladas están en la [bitácora](BITACORA_IA.md).

## Horarios de los días hábiles

| Mercado y corte local | Captura local | Lectura local | Captura Ecuador verano / invierno | Lectura Ecuador verano / invierno |
| --- | --- | --- | --- | --- |
| Londres 08:15 | 08:20 | 08:40 | 02:20 / 03:20 | 02:40 / 03:40 |
| Londres 08:30 | 08:35 | 08:40 | 02:35 / 03:35 | 02:40 / 03:40 |
| Nueva York 08:15 | 08:16 | 08:30 | 07:16 / 08:16 | 07:30 / 08:30 |

Los disparadores de Windows cubren las horas UTC posibles. El despachador
selecciona la ventana con la zona IANA del mercado, `Europe/London` o
`America/New_York`, y calcula `America/Guayaquil` para el registro. Las dos
transiciones estacionales se evalúan por separado. Los horarios de 08:15
certifican la primera vela M15 cerrada desde las 08:00. Londres 08:30 exige
las primeras dos. Una fecha hábil solo habilita el intento de captura.

## Plan de Windows y salida para GPT

Desde la raíz del checkout, `tools\london\registrar_londres.cmd` muestra el
plan de seis tareas. El parámetro `-Python` permite indicar el ejecutable de
Python si el entorno no está en `.venv`. `-Register` aplica el plan y exige
que las tareas equivalentes antiguas estén deshabilitadas. Reutiliza los mismos
nombres al aplicar el plan nuevamente. La migración en producción requiere
resolver la divergencia del checkout y comprobar primero la cuenta DEMO y los
33 instrumentos bajo el usuario que ejecutará las tareas.

Las dos fases llaman a `tools/london/session_dispatch.py`. Un intento en la
ventana correspondiente deja un registro JSONL en `data/ict3_schedule/`.
El lector emite `advance_gpt=true` solo con `CANONICAL_CERTIFIED` para la fecha
y sesión solicitadas. La salida incluye `latest`, `main_sha`, `raw_manifest`
y `raw_readme`. GPT debe consumir esas referencias inmutables después de
verificar la fecha y el estado del registro. La tarea de Windows produce el
registro de entrega y la automatización consumidora debe leerlo para completar
la entrega a GPT. La prueba operativa de ese paso sigue pendiente.

## Certificación y diagnósticos

1. El exportador valida estructura y conserva el perfil D1/H4/H1/M15 con
   `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.
2. La publicación exige la lista exacta de 33 instrumentos, velas M15 cerradas
   en el corte, resolución en la cuenta DEMO, frescura y captura dentro de la
   ventana del mercado. `PASS` estructural puede coexistir con `CANONICAL_BLOCKED`.
3. Se comprueban los artefactos publicados por SHA de Git y sus hashes SHA-256.
   Después se publica el puntero certificado. Londres 08:15 y Nueva York 08:15
   conservan su `latest.json` respectivo. Londres 08:30 usa `latest_0830.json`.
4. El lector vuelve a comprobar el puntero y los artefactos. Un fallo, un
   puntero de otra fecha o una recuperación histórica deja la lectura bloqueada.

Para consultar las opciones del productor sin tocar MT5, ejecuta
`python tools/london/run_daily.py --help`. Las recuperaciones locales conservan
su propia evidencia y quedan fuera de los punteros canónicos. El modo activo
mantiene los límites del motor causal, el reporte compacto y la exclusión de
credenciales, datos de cuenta y órdenes.
