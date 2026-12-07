# Verificación recurrente del snapshot Londres 08:15

## Secuencia operativa

| Hora Europe/London | Acción | Evidencia que habilita el siguiente paso |
| --- | --- | --- |
| 08:15 | Cierre técnico | `snapshot_cutoff_london` y M15 cerradas al corte, fechados con el reloj UTC y el offset del broker. |
| 08:20 | Productor local | Exportación MT5, validación PASS, publicación del snapshot y lectura remota del commit y sus hashes. |
| Antes de 08:40 | Puntero remoto | `reports/ict3_london/latest.json` apunta al snapshot de la sesión y contiene las horas UTC de publicación y verificación remota. |
| 08:40 | Certificador/consumidor | Lectura independiente del `latest.json` remoto en el SHA de `main`, verificación de manifiesto y archivos en el SHA inmutable del snapshot, comprobación M15 y hora de la ejecución programada. |

La producción conserva el horario 08:15/08:20/08:40 Europe/London, con cambio estacional IANA. En Ecuador los disparadores equivalentes de las 08:40 son 02:40 en BST y 03:40 en GMT. El registro configura ambos horarios diarios; el otro horario estacional se descarta antes de consultar GitHub y antes de escribir evidencia. Así, una ejecución fuera de ventana no puede sobrescribir el cotejo del día. El productor existente sigue usando su propio guard de zona y fecha. El piloto 08:30 queda como evidencia histórica, no como certificación del flujo canónico 08:15.

## Criterios de aceptación

- El puntero remoto debe corresponder al día de Londres y al corte 08:15, tener estado `VALIDATED`/`PASS`, modo `OBSERVE_ONLY_NO_ORDER` y apuntar al directorio canónico del snapshot.
- El manifiesto remoto y cada archivo listado se leen de GitHub por SHA inmutable; se verifican conteo, bytes y SHA-256. El archivo `validation.json` debe ser PASS.
- El origen debe ser `MetaTrader5`. Cada instrumento exportado debe tener evidencia M15 cerrada y fresca al cutoff de motor. Cada solicitado debe estar exportado o figurar como no disponible; no se acepta cobertura silenciosa.
- `published_at_utc` y `snapshot_remote_verified_at_utc` deben ser timestamps con zona, en ese orden y anteriores al corte 08:40.
- La lectura debe ocurrir entre 08:40 y 08:54 London y el historial de Task Scheduler debe mostrar que la tarea recurrente exacta se ejecutó ese mismo día en esa ventana. Un replay manual, histórico o recuperado no certifica producción.
- El resultado y sus fallas se guardan en `reports/ict3_london/certifications/YYYY-MM-DD/london_0815_0840.json`. El verificador no genera snapshots, no cambia punteros y no autoriza órdenes.

## Estado de preparación al 2026-12-01

- **Implementación del certificador:** lista; comprobaciones unitarias/regresión pasan.
- **Registro del disparador:** `BLOCKED_EXTERNAL`. El registro desde esta sesión recibió HRESULT `0x80041003` (CIM `PermissionDenied`) y la consulta posterior confirmó que `ICT3_Londres_0840_CERT` no quedó registrado.
- **Guard estacional:** implementado y probado; el disparador no correspondiente responde `SKIPPED_OUTSIDE_SCHEDULE_WINDOW`, no consulta el remoto y no escribe ni reemplaza el JSON del día. El registro real de Task Scheduler sigue pendiente; no se volvió a intentar.
- **Último puntero remoto confirmado en `main`:** sesión 2026-11-24, SHA verificado `ea5f83e7d5f1c1c7d370e813a34a92e7225a1992`. Aún no apunta a 2026-12-01.
- **Snapshot local del 2026-12-01:** `london0815_20261201_1796112900_cf161a1802`, `validation_status=FAIL`; se conserva intacto y no se publica ni se considera candidato de producción. El fallo de tamaño (`34,117,423` bytes frente al máximo exclusivo de `32,000,000`) provino de repetir las mismas matrices de eventos en `analysis.json` y `events.json`. La compactación lógica contrafactual ahorra `7,815,782` bytes y deja `26,354,911` bytes; 33/33 documentos `analysis.json` contienen referencias exactas a los arrays conservados en `events.json`.
- **Ciclo de vida POI:** el snapshot fallido seleccionó candidatos repetidos `not_linked` antes del candidato aceptado para la misma zona. La nueva selección prioriza el último candidato `primary`/`secondary` y conserva exactamente `lifecycle_state`, `invalidated_at` y `invalidation_reason` del motor. Al reconstruir POI en memoria desde el snapshot archivado, el control verificó 132 candidatos y encontró 0 inválidos; los archivos históricos no se reescribieron.
- **Lectura GitHub directa desde esta sesión:** `BLOCKED_EXTERNAL`; Git no pudo conectar a `github.com:443` por el proxy local `127.0.0.1`. La lectura autenticada del conector confirma que el puntero remoto vigente sigue en 2026-11-24; no se afirma publicación del snapshot local.
- **Próxima certificación real:** `PENDING_SCHEDULED_VALIDATION`; solo cuenta cuando el próximo snapshot de mercado y el disparador recurrente produzcan evidencia real.

Para registrar la tarea desde una sesión con acceso al servicio Task Scheduler, ejecutar `tools/london/registrar_certificacion_0840.ps1` en PowerShell del usuario que ejecuta ICT 3.0. El script registra únicamente `ICT3_Londres_0840_CERT`; no modifica el informe ni las tareas de 07:45.
