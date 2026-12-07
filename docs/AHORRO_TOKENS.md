# Guía de ahorro de tokens para SMC 3.0

Esta guía busca prolongar las sesiones sin perder evidencia ni exactitud.

## Herramientas y orden de uso

### 1. Memoria y contexto persistente

Usar memoria para recuperar decisiones, preferencias y resultados ya establecidos. No tratar la memoria como prueba de un estado cambiante: MT5, el servidor local, la cuenta, las automatizaciones y el mercado deben comprobarse nuevamente.

### 2. Graphify para el mapa general

Usar Graphify cuando la pregunta abarque varios archivos, relaciones o arquitectura.

Ejemplos:

```powershell
.venv\Scripts\graphify.exe query "como fluye una simulacion ICT 3 desde MT5 hasta la API" --budget 500
.venv\Scripts\graphify.exe explain "nombre_del_componente"
.venv\Scripts\graphify.exe path "componente_a" "componente_b"
```

No leer `GRAPH_REPORT.md` completo para una pregunta puntual. Consultar primero `query`, `explain` o `path`.

### 3. Serena para símbolos Python precisos

Serena v2.1.0 está instalada localmente y conectada a Codex como `serena_smc3`. Solo expone estas operaciones de lectura:

- localizar símbolos y declaraciones;
- encontrar implementaciones y referencias;
- obtener el resumen de símbolos de un archivo;
- consultar diagnósticos;
- buscar patrones dentro del proyecto.

Está restringida a SMC 3.0, en modo de solo lectura, sin terminal, escritura, memoria propia, panel web ni telemetría. Se excluyen `data/`, `datasets/`, entornos, cachés, Graphify y la copia de ICT 2.0.

Serena se carga al abrir un chat cuya carpeta de trabajo sea la raíz de SMC 3.0. Si el chat ya estaba abierto antes de instalarla, abrir uno nuevo o reiniciar Codex.

### 4. Búsqueda textual para casos pequeños

Cuando ya se conoce el texto o nombre exacto, usar una búsqueda limitada antes de abrir archivos:

```powershell
rg -n "nombre_exacto" -g "*.py"
rg -n "ruta_api|nombre_funcion" ict.py ict3_*.py
```

Leer únicamente las líneas cercanas a las coincidencias. No imprimir un archivo completo salvo que sea pequeño y toda su estructura sea necesaria.

### 5. Context7 para documentación

Usar Context7 para documentación actualizada de una biblioteca y consultar un solo concepto por vez. Fijar la versión cuando importe. No incluir claves, contraseñas, identificadores de cuenta, operaciones de trading ni código privado innecesario.

## Salidas de comandos y pruebas

- Empezar por el archivo de prueba relacionado.
- Preferir salida breve y detenerse en el primer fallo cuando sea útil.
- No repetir una suite completa si ya existe un fallo claro y reproducible.
- En resultados largos, conservar el primer error, su traza pertinente, el resumen final y las cifras de aprobación/fallo.
- Para Git, pedir primero `status --short`, un rango de historial o una estadística; evitar historiales completos.

Ejemplos:

```powershell
.venv\Scripts\python.exe -m pytest -q test_ict3_contract.py --maxfail=1
git status --short
git diff --stat
```

## Datos de mercado e historiales

- No cargar CSV, JSON o series M5/M15 completas en el chat.
- Procesar localmente y devolver conteos, rangos temporales, muestras pequeñas y anomalías.
- Para simulaciones, separar datos observados, hipótesis, resultados causales y cualquier simulación de rentabilidad.
- Una zona candidata, aceptación o sweep no equivale a una entrada confirmada.

## Cuándo ampliar el contexto

Recuperar más detalle únicamente cuando:

- una conclusión dependa de líneas omitidas;
- existan resultados contradictorios;
- una prueba falle sin causa clara;
- se vaya a modificar una interfaz compartida;
- el cambio afecte riesgo, órdenes, cuenta o datos reales;
- la fuente resumida esté desactualizada.

El objetivo no es usar el mínimo absoluto de tokens, sino evitar contexto irrelevante y reservar capacidad para razonamiento y verificación.

## Comprobaciones de Serena

Ver la conexión configurada:

```powershell
codex mcp get serena_smc3
```

Comprobar el analizador local:

```powershell
$env:PATH = (Resolve-Path '.\.codex\tools\serena-venv\Scripts').Path + ';' + $env:PATH
$env:PYTHONUTF8 = '1'
.codex\tools\serena-venv\Scripts\serena.exe project health-check .
```

La configuración MCP está en `.codex/config.toml` y la configuración de Serena en `.serena/project.yml`.
