# Informe consolidado — auditoría run_20261204T122526Z

## Respuesta directa

Con la evidencia obtenida, el sistema respondió en `127.0.0.1:8766`, mostró una cuenta DEMO MetaQuotes-Demo con balance/equidad observables y devolvió catálogo, estado intraday y diario conciliado parcialmente.

Se comprobó mediante respuestas HTTP, procesos de MT5 y capturas visibles de app. No se logró demostrar corrección independiente de detectores, secuencia POI completa, actualización autónoma continua ni correspondencia exacta app-servidor-GitHub.

## Alcance

- Fecha: 2026-12-04
- Instancia: 127.0.0.1:8766
- Cuenta: MetaQuotes-Demo, DEMO, identificador protegido
- Ventana observada: aproximadamente 12:27–12:32 America/Guayaquil
- Agentes: A0–A6 documentados; A6 realizó revisión independiente

## 24 pruebas

T01 y T02 quedaron aprobados solo en la muestra. T22 fue NO_CONCLUSIVO y T23 NO_ACTIVO_EVIDENCIADO. Las demás pruebas quedaron NO_VERIFICABLE por falta de OHLC, criterios, ventanas o correspondencia exacta. Ninguna prueba se marcó FALLIDA sin una contradicción demostrable con criterio aplicable.

## Evidencia operacional

- La app obtuvo el catálogo de 33 activos.
- EURUSD/D1 mostró 550 velas en una lectura visible.
- El diario mostró dos cierres EURUSD con -4.50 USD cada uno.
- El modo declarado fue OBSERVE_ONLY_NO_ORDER.
- No hubo posiciones abiertas ni órdenes pendientes visibles.
- `/api/sync` apareció junto a una recarga; no se declaró acción autónoma.

## Resultados por familia

- Datos T01–T05: identidad/catálogo parcialmente aprobados; OHLC, reloj broker y calidad original pendientes.
- Detectores T06–T12: todos NO_VERIFICABLE.
- Secuencia T13–T17: todos NO_VERIFICABLE por criterio y/o ventana.
- App y diario T18–T21: consistencia parcial; cálculos internos y conciliación completa pendientes.
- Autonomía T22–T24: actualización/captura/publicación no acreditadas como cadena autónoma.

## Revisión independiente

A6 encontró problemas de trazabilidad, cortes temporalmente mezclados y correspondencia incompleta Git-source_revision. El resultado de revisión fue NO_VERIFICABLE.

## Límites

No se leyó código ni documentación funcional. No se modificó el sistema, no se operó ni se reinició. La auditoría no demuestra rentabilidad futura ni preparación institucional.
