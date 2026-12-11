# Inventario para auditoría pública ICT3 — 11-dic-2026

Destino solicitado y verificado: repositorio público https://github.com/vjack666/SMC3.0. La publicación fue en ramas de auditoría; no se fusionó ni se desplegó.

## Ramas y commits

- Al cierre: 33 ramas locales y 34 ramas remotas.
- Todas las ramas de trabajo del proyecto tienen su punta publicada. La referencia local heads/reproducible-ict3-mt5-20261204 es un alias; su commit ya coincide con la rama remota reproducible-ict3-mt5-20261204.
- main local sigue en 28d16fd, 23 commits detrás de main remoto 6dd8c7f; no tenía commits locales por delante. main remoto no se modificó.
- No se usó force push. No se hizo merge.

Últimos commits publicados durante esta sincronización:

| Rama | Commit | Contenido |
| --- | --- | --- |
| report/bloqueos-gpt-20261209 | e73ac66f | Inventario y datos históricos verificados |
| integration/ict3-unified | 9e155c32 | Consolidación aislada y artefactos para auditoría |
| codex/ict3-06-07-20261211 | df5e72d2 | Código y pruebas pendientes de M2/M3/M5/M6 |
| codex/ict3-provider-portability-20261211 | 280df7c6 | Herramientas y archivo de proveedores |
| codex/module1-server-lifecycle-20261209 | 8fe19dab | Cambios y pruebas de recuperación del ciclo de vida |
| codex/module3-historical-certification-20261209 | edd2627c | Herramienta y prueba de certificación histórica |
| codex/module3-engine-20261209 | 32e917fd | Actualización de contrato UI para revisar |
| consolidate/ict3-integral-20261207 | dd4f52ae | Código selectivo y snapshots fechados |
| recovery/ict3-historical-20261210 | 079f1d51 | Archivo aislado de recuperación histórica |
| ict3-ny-read-test-20261127 | cb992fa0 | Avance local fast-forward |

Las ramas siguen separadas para que el auditor compare decisiones y conflictos. La rama de consolidación no equivale a una versión liberada. M1/M2/M3/M4/M7 conservan pendientes operativos descritos en CONSOLIDACION_INTEGRAL_20261211.md.

## Evidencia y comprobaciones

- Archivo histórico principal: 4.804 entradas SHA-256, 4.804 presentes, cero faltantes y cero diferencias.
- Archivo portable de proveedores: 3.284 CSV y 1.512 archivos de caché, todos coinciden con su SHA-256. Su manifiesto dice PARTIAL / REVIEW_REQUIRED por huecos de mercado; no es un historial completo ni convierte replay en captura original.
- Snapshots fechados de consolidación: 9 manifiestos y 1.754 archivos referenciados verificados, cero faltantes y cero diferencias. Los paquetes local_recovery se conservan como evidencia histórica, no como publicaciones canónicas.
- Archivo recovery_ict3_historical: 24 manifiestos, 3.507 archivos referenciados verificados, cero faltantes y cero diferencias; 21 manifiestos PASS y 3 DATA_UNAVAILABLE.
- Los diagnósticos locales del 10-dic siguen identificados como LOCAL_DIAGNOSTIC, live_capture=false y CANONICAL_BLOCKED. El snapshot de Asia del 10-dic contiene solo UKOUSD/USOUSD; 31 símbolos MT5 se excluyeron por reloj/calendario históricos no verificados.
- Se comprobaron nombres y contenido buscando patrones comunes de tokens, llaves privadas e identificadores de cuenta; no hubo coincidencias en los grupos publicados. La revisión no es una garantía general sobre todo el historial antiguo del repositorio.
- No se ejecutaron pruebas en esta sincronización. Los resultados de suites anteriores están fechados en sus bitácoras y no deben atribuirse a estos commits nuevos.

## Carpetas locales y límites

El objetivo cubre el proyecto SMC3.0 y los materiales ICT3 asociados. No significa que todo el disco del PC se haya copiado a GitHub. Las carpetas personales auditorias/ y mensajeria IA/, otros proyectos, credenciales, archivos de cuenta, entornos, cachés, .serena, .worktrees, __pycache__, pytest temporales, logs de consola y probes locales no se publicaron.

El antiguo directorio vecino recovery_ict3_historical no era un repositorio Git; sus herramientas, documentos y snapshots verificados se copiaron a audit/recovery_ict3_historical en la rama recovery/ict3-historical-20261210. Se excluyeron bytecode y logs de consola. Los scripts archivados contienen rutas absolutas locales y no están listos para ejecutarse desde GitHub.

Los duplicados completos de scratch M6 (aprox. 459 MiB y 211 MiB) no se copiaron como árboles. El código útil identificado se preservó en las ramas M3/M6 y dos herramientas scratch pequeñas quedaron bajo audit/local_worktrees en integration/ict3-unified. Los demás artefactos de prueba locales que no forman parte de las rutas publicadas siguen en el PC.

Los repositorios de worktree limpios SMC3.0-ict3-m15-isolated y SMC3.0-report-tmp ya tienen sus ramas representadas en GitHub. No se copian carpetas .git, entornos, cachés ni logs.

El repositorio es público: los históricos y snapshots comprometidos son visibles para cualquiera. Revisa los límites de cobertura de cada manifiesto antes de usar datos. No hay cambios a producción, automatizaciones de trading, GitHub Actions ni órdenes.