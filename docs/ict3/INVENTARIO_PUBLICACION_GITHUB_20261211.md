# Inventario de publicación ICT3 en GitHub — 11-dic-2026

Destino confirmado por el usuario: repositorio público `vjack666/SMC3.0`. Este inventario distingue referencias Git publicadas de directorios locales que aún no se incorporan.

## Estado de ramas

- Antes de sincronizar: 33 ramas locales, 19 ramas remotas, 19 worktrees registrados.
- Se publicaron bajo el mismo nombre las 15 ramas locales cuyos objetos no tenían una rama remota equivalente. No se usó force push.
- La referencia local `heads/reproducible-ict3-mt5-20261204` no se pudo crear con ese nombre, porque incluye el prefijo técnico `heads/`; su commit `50c7d13` ya es idéntico al remoto `reproducible-ict3-mt5-20261204`.
- `main` no se actualizó. El `main` local estaba en `28d16fd`, 23 commits detrás del `origin/main` `6dd8c7f`.
- El checkout de trabajo principal tenía 63 entradas modificadas/no rastreadas en `git status`, 16 archivos modificados y 10.051 archivos no rastreados al contar rutas expandidas en la auditoría local. No se volcó ese árbol en bloque.

## Carpetas locales identificadas

| Carpeta | Tamaño/ficheros aproximados | Estado |
| --- | ---: | --- |
| `SMC3.0/` | 1,9 GB, 40.970 archivos | Repo Git; checkout sucio con cambios de usuario, históricos y worktrees internos. No publicar como copia ciega. |
| `SMC3.0.worktrees/` | 4,0 GB, 32.295 archivos | Conjunto de worktrees y productos temporales. Los commits se publican como ramas. No subir `.git`, entornos, cachés o logs como archivos. |
| `recovery_ict3_historical/` | 0,39 GB, 3.550 archivos | Repo Git local. Publicar por separado solo tras deduplicar con las ramas de recovery y clasificar datos. |
| `SMC3.0-ict3-m15-isolated/` | 0,27 GB, 7.407 archivos | Repo Git histórico; rama local ya está representada por su ref remota. Verificar deltas antes de importar carpetas. |
| `SMC3.0-report-tmp/` | 0,45 GB, 3.395 archivos | Repo temporal; revisar y seleccionar documentos. |
| `SMC3.0.m6-integration-scratch-20261210/` | 0,45 GB, 3.609 archivos | Repo scratch; conservar historia/rama, excluir caches y productos temporales. |
| `SMC3.0.m6-integration-scratch-v2-20261210/` | 0,21 GB, 3.258 archivos | Repo scratch con trabajo M3/M5/M6. Revisar deltas para importar en branch de auditoría. |
| `SMC3.0.module5-scratch-20261210/` | 4 archivos | Harness/replay aislado; conservar con procedencia y rama propia. |
| `SMC3.0.refresh-stage-20261211/` | 8 archivos principales más recuperación | Contiene recuperación Asia del 10-dic parcial. Su snapshot se copia a este branch con hashes propios. |

## Archivos de auditoría añadidos a esta rama

`reports/ict3_backfill_20261210_11/` conserva un snapshot Asia parcial Dukascopy y los dos diagnósticos locales de Londres/Nueva York del 10-dic. Los diagnósticos tienen cobertura 33/33 y verificación de integridad PASS, pero son `LOCAL_DIAGNOSTIC`, `live_capture=false`, `eligible=false`, `promotable=false`, `CANONICAL_BLOCKED`. Se preservan con sus manifiestos y se etiquetan como históricos locales. No son publicaciones operativas.

El muestreo MT5 EURUSD M15 de lectura histórica contiene 191 velas cerradas y no incluye identificador de cuenta. Incluye MetaQuotes-Demo y permisos de trading. La cuenta reporta permiso del bróker, aunque el terminal deshabilita trading algorítmico. No hubo órdenes.

## Exclusiones pendientes de revisión por directorios

- No se copian carpetas `.git`, entornos `.venv`, `__pycache__`, caches de MT5/Dukascopy, artefactos de pytest, logs, bases locales, archivos de cuenta, configuraciones de OpenCode ni binarios ejecutables.
- Los históricos y los CSV OHLC no se consolidan en un único branch sin revisión de procedencia y límites. La fuente activa ocupa 160 MB y B4 permanece parcial. Algunos intervalos no son elegibles para replay de estrategia.
- Carpetas personales hermanas como `auditorias/`, `mensajeria IA/` y temporales del workspace quedan fuera de este repositorio ICT3 hasta verificar que su contenido corresponde al proyecto y no revela información privada de terceros.

La lista completa de referencias locales y sus hashes se obtiene con `git for-each-ref`; este documento no sustituye una auditoría exhaustiva de cada blob histórico. El branch se preparó para revisión, no constituye autorización de merge ni certifica todos los snapshots.
