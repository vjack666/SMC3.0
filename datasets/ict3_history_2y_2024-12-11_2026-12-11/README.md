# Archivo histórico ICT 3.0 — velas de mercado

Rango consultado: `2024-12-11T00:00:00Z` a `2026-12-11T00:00:00Z` (fin exclusivo).

Partición: `año/mes/proveedor/símbolo_temporalidad.csv`; cada fila conserva la hora de apertura que devolvió su proveedor. MT5 `rate.time` se conserva como Unix epoch y se interpreta en UTC según la documentación de MetaQuotes; Dukascopy se conserva como Unix epoch UTC. No se aplicó un offset histórico. Temporalidades: D1, H4, H1 y M15.

MT5 contiene 31 símbolos del catálogo en MetaQuotes-Demo. Brent (`UKOUSD`) y WTI (`USOUSD`) no están en ese feed; sus archivos Dukascopy se guardan bajo el proveedor separado y no deben mezclarse como cotización MT5. El catálogo suma 26 pares forex, 4 índices y 3 materias primas; no son 33 pares FX.

Este archivo conserva velas históricas y metadatos de cobertura; no reconstruye capturas ICT3 originales que no fueron guardadas en su fecha. Cualquier replay debe etiquetarse como reconstrucción y no como captura contemporánea.

El manifiesto incluye conteos, primera/última vela, huecos observados, duplicados, OHLC inválido y SHA-256 por archivo. `download_status` informa si se recibieron las series; `data_quality_status` separa los huecos largos y los datos inválidos. El archivo actual queda `PARTIAL` porque los índices MT5 tienen huecos de 48–55 días en julio-septiembre de 2025; no se sustituyeron con símbolos mini de cotización distinta.


El histórico anterior se conserva aparte como `LEGACY_UNVERIFIED`; esta versión nueva no lo sobrescribe ni mezcla. Las fuentes se mantienen separadas por proveedor. El manifiesto de procedencia y la versión de cada adaptador están en `source_provenance.json` y `provider_registry.json`. La identidad UTC de las barras MT5 se basa en la API documentada; no se incluyó un calendario histórico versionado, por lo que los gaps siguen en revisión.
