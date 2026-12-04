# Auditoría independiente ICT3/SMC3.0 — A1

- **run_id:** run_20261204T122526Z
- **Propietario:** A1 — Datos y entorno
- **Captura HTTP/entorno:** 2026-12-04T17:27:23.974Z / 2026-12-04T12:27:23.974-05:00 (America/Guayaquil)
- **Zona Windows:** SA Pacific Standard Time; UTC=2026-12-04T17:27:23.974Z; Guayaquil=2026-12-04T12:27:23.974-05:00; diferencia local–UTC=-05:00; Guayaquil–UTC=-05:00.
- **Nota temporal:** se conserva el run_id proporcionado. Su componente 12:25:26Z no coincide con la captura UTC 17:27:23.974Z (diferencia aproximada +05:01:58); la hora local de Guayaquil fue 12:27:23.974−05:00.
- **Alcance:** solo lecturas HTTP, proceso/ventana MT5 y respuestas de catálogo/estado; no se pulsó sincronizar/exportar ni se cambió timeframe, cuenta, orden, proceso o estado.

## Resultados T01–T05

| ID | Estado | Evidencia y observación | Dependencias |
|---|---|---|---|
| T01 Identidad/entorno | APROBADA_EN_LA_MUESTRA | MT5 visible: servidor MetaQuotes-Demo, modo DEMO, cuenta Demo Account - Hedge, número enmascarado ******7008; empresa MetaQuotes Ltd. Proceso terminal64 en ejecución. App HTTP en 127.0.0.1:8766 respondió 200; listener local identificado por PID 17128. | Ninguna |
| T02 Catálogo real | APROBADA_EN_LA_MUESTRA | GET /api/poi-universe y /api/market-universe respondieron 200/200. Catálogo POI: 26 forex + 4 índices + 3 commodities = 33; mercado reporta 33 instrumentos, universo CURRENT (33). UKOUSD y USOUSD aparecen sin equivalente verificado y con datos no disponibles en la cuenta; no se asumen como válidos. | T01 |
| T03 Temporalidades/símbolos | NO_VERIFICABLE | Ventanas MT5 observadas muestran EURUSD,Daily y GBPUSD,M15; no se alteraron gráficos. No hay evidencia directa de barras originales para EURUSD M1/M5 ni GBPUSD D1 en las lecturas permitidas. Estado de metadatos intraday API para los símbolos pedidos: EURUSD: state=current, closed=1796411700, analyzed=1796411700, checked_at=2026-12-04T17:26:56.430662+00:00, recovery=COMPLETE, pending=0, checkpoint=1796411700, latest_closed=1796411700; GBPUSD: state=current, closed=1796411700, analyzed=1796411700, checked_at=2026-12-04T17:26:56.468199+00:00, recovery=COMPLETE, pending=0, checkpoint=1796411700, latest_closed=1796411700. No se infiere timeframe de ese campo ni se sustituye por barras originales. | T01; lecturas originales de MT5 por timeframe |
| T04 Reloj broker vs UTC local | NO_VERIFICABLE | Reloj Windows y America/Guayaquil observados en UTC−05:00; UTC independiente se registró arriba. Ningún reloj de servidor/broker comparable estuvo expuesto por la lectura permitida, por lo que no se calcula desfase broker↔UTC. | T01; reloj broker legible sin alterar MT5 |
| T05 Gaps/duplicados/stale/loading | NO_VERIFICABLE | El API reportó estados intraday current para EURUSD/GBPUSD con recuperación COMPLETE, pending=0, checkpoint=latest_closed; esto es estado agregado, no inspección de velas. No se obtuvieron barras/ticks originales, así que gaps/duplicados no se pueden afirmar ni descartar. No se vio estado loading; algunos campos checked_at tienen edades distintas y los símbolos UKOUSD/USOUSD están unavailable, no se etiquetan stale sin umbral definido. | T02; acceso de solo lectura a barras originales y criterio de frescura |

## Evidencias

- environment-and-identity.csv — reloj, status HTTP, listener/proceso y observaciones de identidad MT5 (cuenta enmascarada).
- poi-universe.csv — símbolos y categorías del endpoint POI.
- market-universe-status.csv — last_closed, errores, marcas de comprobación y recuperación declaradas por el endpoint de mercado.
- api_poi-universe.json — respuesta original capturada del endpoint /api/poi-universe.
- api_market-universe.json — respuesta original capturada del endpoint /api/market-universe.

**Límite:** no se leyó código, documentación, pruebas, configuración interna, git/diffs ni módulos internos; no se realizaron acciones de trading, sincronización, exportación, cambios ni reinicios. La muestra no permite validar contenido de velas ni hora broker.