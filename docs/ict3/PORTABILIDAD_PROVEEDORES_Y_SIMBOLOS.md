# Portabilidad de proveedor y símbolos ICT3

## Contrato de seguridad

El nombre de pantalla (por ejemplo, `GER40`, `DE40`, `US30M` o `USTECH100M`) identifica como máximo un candidato. No demuestra por sí mismo que dos series representen el mismo contrato ni la misma fuente de precios. El sistema no debe resolver por similitud, sufijo, descripción o cercanía del precio.

Cada instalación descubre la lista de símbolos del proveedor conectado y la compara con un registro versionado. Una descarga solo se habilita cuando existe una asociación revisada para ese proveedor/servidor y coinciden exactamente los campos probados: tipo de instrumento, subyacente, moneda de cotización, tamaño contractual y base del precio (bid/ask/last). Si el proveedor no expone un campo, hay más de una coincidencia, o la especificación cambió, el resultado es `REVIEW_REQUIRED` y la descarga queda bloqueada.

## Cambio de computadora o servidor

1. Instalar el adaptador del proveedor y consultar símbolos y especificaciones en modo lectura.
2. Crear un recibo con proveedor, servidor, terminal/adaptador, revisión, fecha UTC, zona, calendario disponible, símbolos y hashes del perfil.
3. Resolver los instrumentos contra los bindings aprobados. Los nombres nuevos aparecen como sugerencias; no se incorporan automáticamente.
4. Si no hay binding, comparar la ficha contractual y obtener revisión explícita; luego agregar una entrada nueva sin sobrescribir las anteriores.
5. Descargar a una carpeta inmutable con nuevo `dataset_id`, mantener origen y timestamps crudos, validar cobertura/hash/calendario y solo después seleccionarla en el catálogo.
6. Si cambia el proveedor, mantener su población separada. No mezclar filas, completar huecos ni reutilizar aceptación de otra fuente.

### Instalación en otra computadora o conexión con otro proveedor

El paquete histórico y sus manifiestos usan rutas relativas, así que pueden
copiarse a otra computadora sin depender de la ruta absoluta de esta máquina.
La descarga es otro paso: MT5 requiere el terminal, la biblioteca Python y una
conexión al servidor; cada nueva conexión produce un inventario y un preflight
nuevos. No se presupone que el nombre del servidor ni el catálogo de símbolos
sean iguales entre instalaciones.

El motor ICT 2.0 que usa ICT3 está fijado a la revisión
`f453bf2a9d35997cec774048a7ead25237399ac9`. Por defecto se busca en
`motor_smc/fuentes/ict2`; si la instalación lo conserva en otra ubicación,
`ICT3_ICT2_SOURCE` permite indicar la ruta. El cargador vuelve a comprobar el
hash completo de revisión y rechaza una versión distinta; la variable cambia
la ubicación, no el motor aprobado.

El punto de entrada común para fuentes nuevas es
`ict3-provider-inventory/1`. Un adaptador de proveedor debe entregar identidad
estable de fuente/servidor, nombre y descripción originales del instrumento,
los cinco campos contractuales requeridos, versión del adaptador, hora de
observación UTC y, para las barras, símbolo original, reloj documentado y
archivos con hash. En fuentes por archivo (CSV u otro formato), un importador
debe exigir un manifiesto lateral con esos datos; sin procedencia o reloj
verificable, el archivo queda en revisión y no entra al histórico aceptado.
El preflight común compara esa salida con el registro aprobado y bloquea la
descarga si hay nombres nuevos, ambigüedad o cambios contractuales.

La detección puede ser automática; la aprobación de un contrato nuevo no.
Aceptar automáticamente `EURUSDm`, por ejemplo, podría confundir un símbolo
con spread/precio base o especificación distinta. El flujo propone candidatos,
conserva el inventario para revisarlos y solo una entrada revisada habilita
captura. Un adaptador nuevo se incorpora por separado; no se simula soporte
universal por cambiar el nombre del proveedor.

## Evidencia actual MetaQuotes-Demo

La consulta de solo lectura del 11-dic-2026 encontró `DE40`, `US30`, `US500` y `USTEC`, además de `US30M`, `US500M` y `USTECH100M`. El código no encontró una prueba de equivalencia contractual para los minis. Se mantienen como candidatos y no como alias aceptados. El catálogo actual de interfaz contiene `GER40→DE40`, `NAS100→USTEC` y `SPX→US500`; ese mapeo es específico de MetaQuotes-Demo, no una tabla universal.

## Alcance del prototipo

`tools/provider_symbol_resolver.py` implementa la decisión fail-closed: sin binding revisado solo sugiere; con binding aprobado exige identidad de servidor, símbolo único y coincidencia completa de contrato. El prototipo conecta el descubrimiento MT5 al colector; todavía no implementa el adaptador de catálogo Dukascopy ni una pantalla de onboarding. No descarga datos por sí mismo ni autoriza órdenes.

El preflight (`tools/provider_preflight.py`) acepta el inventario común sin
codificar nombres MT5, lo que permite conectar futuros adaptadores de API o
archivo. Hoy solo el descubrimiento MT5 está integrado en el colector de
adquisición; Dukascopy sigue con su ruta explícita y limitada a Brent/WTI. La
compatibilidad con otro broker, servidor o proveedor queda `NO IMPLEMENTADA`
hasta que exista adaptador, inventario de contrato, binding revisado y una
prueba offline que demuestre que falla cerrado ante diferencias.

El ejemplo `tools/provider_symbol_registry.example.json` conserva bindings aprobados vacíos. El resolver sugiere por alias, descripción y posibles prefijos/sufijos de broker (por ejemplo `EURUSDm`); estas señales son solo pistas, nunca equivalencias probadas. Una sugerencia (incluido un mini) siempre devuelve `download_allowed=false`. Si falta el símbolo que tenía un binding, el informe conserva el nombre anterior y lista candidatos; cada servidor nuevo requiere revisión de contrato antes de crear bindings aprobados.

## Preflight común

Cada adaptador convierte sus descubrimientos a `tools/provider_inventory.schema.json` con proveedor, servidor, fecha UTC, símbolo y campos del contrato. Ejecutar `python -m tools.provider_preflight --registry tools/provider_symbol_registry.example.json --inventory <inventario.json> --out <informe.json>`. `READY_FOR_DOWNLOAD` solo aparece si todos los instrumentos tienen binding aprobado y fingerprint completo; cualquier candidato sin resolver produce `BLOCKED_REVIEW` y salida 2. La CLI aún debe quedar como gate obligatorio dentro del colector antes de considerarse integrada.

## Gate conectado al colector (prototipo aislado)

`tools/provider_archive_two_years.py` requiere el registro de símbolos y `--preflight-report <ruta-fuera-del-dataset>`. Antes de llamar `copy_rates_range`, vuelve a descubrir símbolos/especificaciones en el MT5 conectado, verifica DEMO y servidor y guarda dos recibos externos: el inventario completo de símbolos/especificaciones y el preflight con sus hashes. Si aparece otro servidor, conserva ese inventario para revisar nombres/candidatos y bloquea la descarga; aunque ya exista un binding, el cambio de servidor también exige actualizar de forma explícita la configuración de origen. Solo continúa si cada uno de los 31 IDs MT5 tiene binding válido. El archivo usa el ID lógico como nombre de serie y conserva `instrument_id`/`source_symbol` en filas y `symbol_bindings` en el manifiesto. Los bindings aprobados son específicos por proveedor/servidor y no se reutilizan automáticamente en otra instalación.

La opción `--resume` compara el rango, el hash de la configuración de proveedor/servidor y el hash del registro de símbolos con el manifiesto existente. Si cambia cualquiera, detiene la reanudación y exige otro `dataset_id`, evitando mezclar dos feeds o contratos dentro de la misma serie. Para conservar historia, cada dataset anterior permanece inmutable y el nuevo se registra en el catálogo como otra fuente/version; no se borra ni se sobrescribe el archivo antiguo.

En la comprobación preliminar del gate: MetaQuotes-Demo build 6389 resolvió 31/31 (`READY_FOR_DOWNLOAD`); un servidor distinto produjo inventario y preflight guardados, `BLOCKED_REVIEW` y cero llamadas a `copy_rates_range`. El `--resume` con hash de origen anterior se rechazó antes de conectar. La compilación sintáctica, el gate `--help` y `git diff --check` pasaron en la rama aislada. En esa comprobación no se bajaron velas y el histórico activo no fue usado ni modificado.

## Adquisición renovada aislada

La primera corrida aceptada por el preflight generó `datasets/ict3_history_2y_2024-12-11_2026-12-11_portable_v1/manifest.json` en la rama aislada, sin tocar la carpeta previa. MetaQuotes-Demo entregó 31 símbolos y Dukascopy solo Brent/WTI; el rango es 2024-12-11 a 2026-12-11 exclusivo, D1/H4/H1/M15. Se verificaron 3.284 CSV y sus SHA-256, 2.141.039 filas, sin errores, duplicados ni OHLC inválido. El manifiesto conserva proveedor, cuenta DEMO, versiones, configuración, bindings, timestamps y hashes.

Resultado: descarga `COMPLETE`, calidad `REVIEW_REQUIRED`, estado global `PARTIAL`. Persisten 16 huecos largos de los cuatro índices MetaQuotes, de 48–55 días en julio-septiembre de 2025. La corrida fresca coincide fila por fila con el archivo previo en los campos comunes (3.084 particiones MT5 y 200 Dukascopy); añade identidad por fila al MT5, pero no recupera barras ausentes ni valida estrategia. No se mezcló Dukascopy con MT5 ni se aceptó ningún segmento B4. El caché HTTP de Dukascopy queda en `.dukascopy-cache/` y el manifiesto enumera cada ruta, tamaño y hash; se distingue de los CSV normalizados. El inventario del caché se añadió al manifiesto después de la adquisición y no cambió las velas.

## Verificación independiente del paquete

El verificador B4 reutilizado en `tools/verify_ict3_history.py` admite el CSV MT5 previo y la extensión portable `instrument_id`/`source_symbol`. Ejecutado contra el paquete nuevo, registra `integrity=PASS`, 3.284/3.284 particiones, 2.141.039 filas, cero issues, preflight/registro/caché verificados y ninguna vela abierta nominalmente al corte. El informe reproducible está en `reports/ict3_history_certification/portable_v1_verification.json`.

La certificación de uso sigue `PARTIAL`: detecta 18.319 intervalos con delta superior al período nominal y 16 huecos de más de siete días; `replay_utc_eligibility=UNVERIFIED` porque falta calendario histórico versionado. Los 23 tests B4 cubren el parser de ambos esquemas, calendarios/DST sintéticos, segmentación y restore/replay fixture offline; 8 pruebas nuevas del onboarding cubren binding exacto, cambio de sufijo, servidor/proveedor nuevos, duplicados y contrato incompleto. La suite conjunta de 31 tests no acredita aceptación de intervalos reales. Por tanto, no se ejecutó replay real ni se aceptó ningún segmento B4.

### Qué puede probar MetaQuotes

La documentación oficial de [`copy_rates_range`](https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesrange_py) especifica que el terminal guarda los tiempos de apertura de barras en UTC y que los datos recibidos también usan UTC; por eso el archivo conserva `rate.time` sin aplicar un offset histórico inventado. La función MQL5 [`SymbolInfoSessionTrade`](https://www.mql5.com/en/docs/marketinformation/symbolinfosessiontrade) devuelve sesiones por símbolo, día de semana e índice, con las fechas ignoradas. Sirve para consultar el horario semanal disponible, pero no acredita por sí sola las sesiones/feriados históricos de 2025 ni sus cambios DST. Por eso el calendario de sesión histórico sigue siendo el bloqueo B4.
