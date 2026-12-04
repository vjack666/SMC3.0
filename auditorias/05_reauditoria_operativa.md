# Reauditoría operativa — 2026-12-04

## Estado inicial

- Inicio observado: MT5 y el lanzador SMC.
- Después de 3 minutos: `127.0.0.1:8766` aceptó TCP.
- `GET /` respondió 200 y mostró `app-ict3.0`.
- MT5 activo: `terminal64.exe`.
- Cuenta: `MetaQuotes-Demo`.
- Modo directo: DEMO.
- Balance/equidad: USD 5.991,00.
- Resultado neto: USD -9,00.
- Posiciones cerradas: 2.
- Posiciones abiertas: 0.
- Órdenes pendientes: 0.

El lanzador informó que el supervisor no confirmó la revisión segura esperada, pese a que el servidor respondió. No se atribuye este mensaje a un rechazo de mercado ni a una desconexión de MT5.

## Interfaces observadas

Solicitudes descubiertas mediante el funcionamiento real del navegador:

- `GET /api/poi-universe`: 200, catálogo de 33 activos.
- `GET /api/journal`: 200, cuenta y operaciones cerradas.
- `GET /api/graph`: 200, regla ICT3-CONT-v1 activa y modo `OBSERVE_ONLY_NO_ORDER`.
- `GET /api/ny-snapshot`: 200, estado `DISABLED`.
- `GET /api/market-universe`: 200, universo 33; varios activos estaban `stale`, `loading` o en recuperación.
- `POST /api/sync`: 200, sincronización manual solicitada.
- `GET /api/market?symbol=EURUSD&tf=M15`: 200 y 550 velas.
- `GET /api/market?symbol=GBPUSD&tf=M15`: 200 y 550 velas.

## Casos observados

### EURUSD M15

- Corte: datos consultados el 2026-12-04 16:54 UTC.
- Velas: 550.
- FVG: 115.
- OB: 9.
- Última cotización age: 1 segundo.
- Resultado: sin POI candidato al corte.
- Lectura: contexto bajista, descuento, señal descartada por falta de FVG/OB del desplazamiento de ruptura.
- Estado: `Datos en revisión`.

### GBPUSD M15

- Corte: datos consultados el 2026-12-04 16:54 UTC.
- Velas: 550.
- FVG: 119.
- OB: 10.
- Resultado: sin POI candidato al corte.
- Lectura visible: sesgo bajista; señal de continuación descartada porque el swing que protegía la ruptura fue superado.

### Temporalidades pendientes

- EURUSD M5: respuestas HTTP 200 pero cuerpo `state=loading`; no hubo gráfico completo.
- EURUSD M1: respuestas HTTP 200 pero cuerpo `state=loading`; no hubo gráfico completo.
- GBPUSD D1: respuestas HTTP 200 pero cuerpo `state=loading`; no hubo gráfico completo.
- El monitor de universo informó activos en `IN_PROGRESS` y `pending`, no todos finalizados.

## Diario MT5

Se observaron dos posiciones cerradas reales de la cuenta DEMO:

| Símbolo | Lado | Apertura MT5 | Cierre MT5 | Entrada | Salida | Volumen | Resultado |
|---|---|---|---|---|---|---:|---:|
| EURUSD | Venta | 2026-12-02 16:20:39 | 2026-12-02 16:41:24 | 1.08529 | 1.08619 | 0.05 | USD -4.50 |
| EURUSD | Venta | 2026-12-02 16:20:39 | 2026-12-02 16:41:24 | 1.08529 | 1.08619 | 0.05 | USD -4.50 |

La conciliación mostró balance, equity y costo neto consistentes con esos dos cierres. No se observaron posiciones abiertas ni una ejecución activa durante la auditoría.

## Veredicto

VERIFICADO — CUMPLE:

- El servidor 8766 quedó accesible.
- MT5 mostró una cuenta DEMO local.
- La app obtuvo el catálogo y datos M15 de EURUSD y GBPUSD.
- El diario mostró datos cerrados coherentes con MT5.
- El modo observado declaró `OBSERVE_ONLY_NO_ORDER`.

PARCIALMENTE VERIFICADO:

- Carga M15, catálogo e universo.
- Detecciones visibles y descartes de EURUSD/GBPUSD.
- Sincronización manual mediante `/api/sync`.

NO COMPROBABLE O PENDIENTE:

- D1/M5/M1 no estuvieron completos durante la muestra.
- Completitud del universo de 33 activos.
- Publicación automática.
- Causalidad matemática independiente en velas históricas.
- Vida completa de POI y ciclos de seguimiento.

## Hallazgo prioritario

**MEDIA — Carga incompleta de temporalidades y universo**

Después de más de tres minutos, M15 sí respondió, pero D1/M5/M1 continuaron con `state=loading` y el universo siguió mostrando recuperación pendiente. Se requiere tiempo adicional o historial para determinar si es carga lenta, rebrote o degradación persistente.

No se observaron errores 4xx/5xx en M15. Las respuestas de carga usaron HTTP 200 con estado interno `loading`, por lo que el problema es de completitud de datos, no de endpoint.
