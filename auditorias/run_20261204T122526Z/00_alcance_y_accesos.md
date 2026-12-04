# Alcance y accesos

- run_id: `run_20261204T122526Z`
- Sistema: ICT3 / SMC3.0
- URL observada: `http://127.0.0.1:8766`
- Zona de presentación: America/Guayaquil
- Inicio reportado: 2026-12-04T17:27:23.974Z
- Cuenta observable: MetaQuotes-Demo; cuenta protegida `******7008`
- Modo: DEMO
- Revisión operativa: 24 pruebas, T01–T24

## Accesos disponibles

- App y servidor local HTTP.
- Respuestas de interfaces observadas por la app.
- Estado de procesos y metadatos operativos.
- Diario observado de MT5.
- Repositorio público limitado a resultados y metadatos.

## Accesos insuficientes

- OHLC/ticks originales para todos los casos exigidos.
- Reloj broker comparable con UTC.
- Criterios exactos de varios detectores.
- Ventanas completas de secuencia POI/M5.
- Evidencia continua sin interacción de autonomía.
- Correspondencia exacta source_revision–commit Git.

## Agentes

- A0 Coordinador
- A1 Datos y entorno
- A2 Detectores
- A3 Secuencia y POI
- A4 App, herramientas y diario
- A5 Autonomía y publicación
- A6 Revisor independiente

No se declaró ejecución real de agentes independientes cuando la plataforma no permitió aislar contextos. Las responsabilidades fueron ejecutadas por turnos y quedaron identificadas por rol.
