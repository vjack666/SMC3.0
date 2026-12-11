# Historial ICT3 y cambio de proveedor

## Versión de trabajo actual — 11-dic-2026

El catálogo de [`datasets/ict3_history_catalog.json`](../../datasets/ict3_history_catalog.json) apunta a `ict3_history_2y_2024-12-11_2026-12-11`. La adquisición cubre del 11-dic-2024 inclusive al 11-dic-2026 exclusivo y contiene solo D1, H4, H1 y M15.

- MetaQuotes-Demo en modo DEMO: 31 instrumentos, 124 series y 1.993.807 filas. Se conserva el `rate.time` Unix recibido; la documentación de MetaQuotes indica que las barras recibidas por su API Python tienen hora UTC. No se aplicó el antiguo desplazamiento de +7200 segundos.
- Dukascopy: solo Brent (`UKOUSD` → `brentcmdusd`) y WTI (`USOUSD` → `lightcmdusd`), 8 series y 147.232 filas, precio bid. Su adaptador `dukascopy-node@1.52.0` entrega timestamps Unix en milisegundos UTC.
- Los proveedores permanecen en directorios separados. No hubo equivalencias, rellenado de velas ni sustitución de fuente.

La descarga terminó sin errores y el verificador independiente confirmó **3.284/3.284 archivos, 2.141.039 filas y 160.005.276 bytes**, con hashes, esquema, orden, OHLC y manifiesto consistentes. Se corrigieron dos campos agregados de `largest_gap_seconds` para Dukascopy D1; la copia del manifiesto original y el recibo explican esos cambios. Los CSV no se modificaron.

**La adquisición es íntegra; la historia no está certificada para replay.** El manifiesto mantiene `PARTIAL`: 18.319 intervalos superan el paso nominal y hay 16 huecos mayores de siete días en DE40, USTEC, US500 y US30, de 48–55 días entre julio y septiembre de 2025. No se incluyó un calendario histórico versionado del proveedor para explicar cierres. No se rellenan esos huecos ni se traen precios de otro proveedor. MetaQuotes publica una API para consultar horarios semanales de negociación, pero una consulta actual no acredita por sí sola los horarios históricos de dos años.

## Cómo conservar el historial y cambiar la fuente

1. No reemplazar los archivos de una versión existente. Crear una carpeta nueva con ID y rango propios; guardar en cada versión `manifest.json`, `source_provenance.json`, `provider_registry.json`, `SHA256SUMS.txt` y el recibo de adquisición.
2. Antes de descargar, registrar proveedor, servidor, contrato/símbolo, ventanas disponibles, temporalidades, límites, zona horaria, herramienta y versión exactas. Conservar los bytes entregados por el proveedor y su hash.
3. Al cambiar de servidor o proveedor, agregar una entrada nueva al catálogo y al registro de proveedores. Mantener separadas las series; nunca cambiar una etiqueta de proveedor ni usar una equivalencia silenciosa. Si cambia el contrato del instrumento, inicia otra serie identificada.
4. Añadir el adaptador nuevo al formato común solo después de documentar su unidad de tiempo, precios, volumen, contrato y calendario. Guardar los datos crudos y la transformación por separado.
5. Clasificar los intervalos con un calendario versionado y efectivo para proveedor, contrato, símbolo y temporalidad. Sin él, el tramo queda `REVIEW_REQUIRED`; una adquisición nueva no vuelve aceptable un hueco viejo automáticamente.
6. Cambiar `active_dataset_id` en el catálogo únicamente después de verificar los archivos del nuevo paquete. Mantener la versión anterior para reproducir informes y comparar resultados.

El histórico anterior se conservó completo en `datasets/legacy_unverified/ict3_history_2y_2024-12-09_2026-12-09/`, con estado `LEGACY_UNVERIFIED`; se retiró de la ruta activa, no se borró. La nueva ruta activa es para continuar el trabajo de datos y certificación, no una señal de operación live ni una autorización de replay.

El colector configurable está en `tools/london/archive_two_years.py` y su registro de fuentes en `tools/london/history_sources.json`. Exige rango explícito y una ruta de salida nueva; el recibo vincula hashes del colector y la configuración con servidor, paquete, símbolos, temporalidades y versión del terminal. No importa offsets antiguos ni reescribe CSV al reanudar. Antes de cambiar proveedor, versionar el registro y el adaptador; nunca descargar sobre la carpeta activa.

## Referencias de origen

- [MetaQuotes `copy_rates_range`](https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesrange_py): documenta que las barras entregadas por la API Python usan hora UTC.
- [MetaQuotes `SymbolInfoSessionTrade`](https://www.mql5.com/en/docs/marketinformation/symbolinfosessiontrade): describe sesiones semanales por instrumento; no aporta por sí sola un historial versionado de sesiones.
- [dukascopy-node: formato de salida](https://www.dukascopy-node.app/output-formats): define `timestamp` como Unix epoch en milisegundos UTC.
- El registry consultado fijó `dukascopy-node@1.52.0` a `sha512-VPViDrl0JSoZLtZfm59C1fOx8Tz5p1PAola91Vjck/BUeXUW8JOnf7ZFnTCKRfVqKxWwzEvpFp3kWIeWBhtcRg==`.
