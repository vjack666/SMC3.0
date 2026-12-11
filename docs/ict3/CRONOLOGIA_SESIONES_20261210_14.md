# Cronología ICT 3.0 — sesiones del 10–14 de diciembre de 2026

Estado: **PARTIAL / evidencia original incompleta**. Este registro distingue archivos de sesión recuperados, datos históricos disponibles e interpretación. No reconstruye velas ausentes ni simula capturas.

## Evidencia encontrada

| Fecha local Ecuador | Asia | Londres 08:15 | Nueva York 08:15 | Conclusión |
| --- | --- | --- | --- | --- |
| Jue 10-dic-2026 | Shell de recuperación de 37 archivos; `DATA_UNAVAILABLE`, no acredita la sesión. | Diagnóstico local conservado: `FULL` 33/33, 132/132 series, 206 archivos, verificación SHA íntegra. `live_capture=false`, `eligible=false`, `promotable=false`, `CANONICAL_BLOCKED`. | Diagnóstico local conservado: mismos conteos e integridad. `live_capture=false`, `eligible=false`, `promotable=false`, `CANONICAL_BLOCKED`. Excluida variante NY cuyo reloj falla. | Señales disponibles solo como diagnóstico histórico local. No son captura programada ni publicación canónica. Ver handoff sanitizado. |
| Vie 11-dic-2026 | No se encontró paquete fechado. | No se encontró paquete fechado. | No se encontró paquete fechado. | Original ausente en las rutas revisadas; replay histórico aprobado solo llega al 9-dic. |
| Lun 14-dic-2026 | Pendiente. Eva estuvo apagada durante la sesión asiática según la solicitud de seguimiento. No contar como captura en vivo. | Pendiente. Eva estuvo apagada durante la sesión londinense. No contar como captura en vivo. | Pendiente de verificar el corte programado M2. Un histórico descargado después se etiquetará como backfill, nunca como publicación en vivo. |

## Lectura de mercado

Asia del 10-dic continúa sin rango verificable. Los diagnósticos locales de Londres y NY del día sí conservan análisis por instrumento y sus cortes exactos, pero solo respaldan una lectura de investigación histórica. No demuestran publicación/captura operativa. Para el 11-dic faltan los paquetes originales y no hay barras aprobadas en el archivo vigente. No atribuir movimientos de precio a esas sesiones.

Los timestamps de noticias o calendario macroeconómico, si se agregan luego desde una fuente oficial, se registrarán como contexto de evento. No sustituyen barras OHLC ni demuestran que el precio reaccionara. Las conclusiones técnicas ICT requerirán barras cerradas D1/H4/H1/M15 con proveedor, símbolo, zona/reloj, cutoff y hashes identificados.

## Alcance de la búsqueda y backfill

- Revisado `recovery_ict3_historical/snapshots` del checkout local y su contenido para 10-dic. No contiene paquetes del 11-dic.
- Revisadas las fechas del histórico local versionado `datasets/ict3_history_2y_2024-12-11_2026-12-11`. Su procedencia y elegibilidad continúan siendo parciales. La revisión B4 indica calendario histórico MT5 pendiente y no habilita promoción de estos segmentos.
- Para MT5 solo se admite el paquete de los 31 instrumentos con procedencia MetaQuotes-Demo y reloj/calendario demostrables. Para UKOUSD/USOUSD solo se admite Dukascopy. No usar fuente sustituta.
- La herramienta de replay existente genera informes derivados del histórico. Sus artefactos deben llevar identificadores propios, clasificación `HISTORICAL_RECONSTRUCTION`, hashes, cobertura y cutoff. No escribir sobre los manifiestos originales ni llamar a un replay una captura en vivo.
- Sin un segmento de fechas y marcos verificable, registrar `PARTIAL` o `DATA_UNAVAILABLE` para ese instrumento/sesión.

## Lunes 14-dic

Esperar el encendido de Eva después de las 07:30 Ecuador. Verificar después, desde registros y repositorio remoto, si M2 produjo realmente el corte de Nueva York correspondiente, con frescura, procedencia, cierre, cobertura y hash. Mantener Asia/Londres como ausentes en vivo. Cualquier recuperación posterior de esas horas se mostrará aparte como backfill histórico. Esta revisión no acciona ni modifica tareas programadas.
