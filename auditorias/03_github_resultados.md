# Auditoría independiente de resultados publicados en GitHub

**Repositorio:** [vjack666/SMC3.0](https://github.com/vjack666/SMC3.0)
**Consulta:** 2026-12-04 11:31 (UTC−05:00)
**Alcance:** solo API pública de GitHub para metadatos del repositorio/ramas y directorios de resultados, snapshots, manifiestos, punteros `latest`, Actions y releases. No se leyó código, README ni documentación; no se consultaron commits, diffs o PR; no se clonó el repositorio ni se publicaron cambios ni se ejecutaron Actions.

## Identidad y estado del repositorio

- Repositorio público, no archivado; creado **2026-11-22T18:29:53Z**.
- Rama por defecto: `main`; punta observada **`014396c3e20d544898a6fdeef44beb2a383bc2b2`**.
- Ramas observadas: `main` y `ict3-ny-read-test-20261127`.

## Resultados y cobertura visible

### Londres

- 10 snapshots en 7 fechas entre 2026-11-23 y 2026-12-02.
- `reports/ict3_london/latest.json` apunta a `snapshots/2026-12-02/london_0815`.
- El manifiesto declara 203 archivos, 33/33 símbolos exportados, cero stale/no disponibles, 550 barras, `validation_ok=true` y `OBSERVE_ONLY_NO_ORDER`.

### Nueva York

- 3 snapshots visibles en `main`.
- `reports/ict3_newyork/latest.json` apunta a `snapshots/2026-12-01/newyork_0815`.
- El manifiesto declara 202 archivos y 33 símbolos verificados sin faltantes, stale o no disponibles.
- El SHA-256 del manifiesto coincide con `manifest_sha256` declarado por el puntero.

### Asia

- Existe el snapshot de 2026-11-30/asia_close.
- No se observó `latest.json`.
- El manifiesto declara 36 archivos y estado PASS.

## Releases y publicación automática

- No se encontraron releases ni tag `latest`.
- Actions API: **0 workflows** y **0 workflow runs** observables.
- Los timestamps publicados son declaraciones de los archivos, pero no permiten atribuir la publicación a GitHub Actions.

## Evaluación y límites

Hay resultados publicados y manifiestos verificables por ruta. Esta revisión verifica existencia, nombres, tamaños, SHA de blobs, referencias y algunos hashes; no la exactitud financiera, calidad del origen, reproducibilidad del cálculo ni validez estadística.

No se descargaron ni recalcularon snapshots completos. No se examinó el historial Git ni evidencia fuera de la API pública consultada.
