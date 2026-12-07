# ICT 3.0 Nueva York +15 minutos

El servicio forma parte del servidor local ICT3. Al iniciar `smc.py serve`, el
servidor programa el snapshot diario a las **08:16 America/New_York** usando la
zona IANA, de modo que el cambio estacional se ajusta automáticamente. El corte
de datos sigue siendo la M15 cerrada de 08:00 a 08:15 ET. A las 08:16 de Nueva
York corresponden 07:16 o 08:16 en Ecuador, según la estación.

## Qué analiza

El proceso verifica la primera M15 cerrada para cada instrumento configurado,
confirma el reloj del bróker y calcula el análisis ICT3 hasta el corte de
08:15. El paquete reúne estructura por temporalidad, eventos, POI, liquidez,
cobertura y frescura. Se valida y solo se publica si todos los controles
requeridos pasan.

El grafo ejecutable es `ICT3-CONT-v1`, implementado por
`ict3_rules.decision_trace` e invocado desde la confirmación de eventos. Evalúa
dirección/PDH-PDL, ruptura M15 aceptada, POI causal, retest, datos y defensa M5,
estructura M5, stop estructural y objetivos distintos de 3R/5R. Devuelve el
primer requisito pendiente. Es observacional: nunca autoriza ni envía órdenes.
`GRAFO_TRADING.md` conserva la memoria explicativa y los casos de control;
Graphify documenta relaciones del código, pero no sustituye la regla ejecutada.

## Integración y operación

- No se usa Windows Task Scheduler. El ciclo de vida pertenece al proceso
  `smc.py serve`, iniciado por `abrir-smc.cmd`.
- El servicio usa la misma conexión y el mismo bloqueo MT5 que el diario y el
  monitor del servidor; no abre otra sesión concurrente al terminal.
- El servidor debe seguir encendido, MT5 conectado a la cuenta configurada y la
  red disponible durante la ventana 08:16–08:30 ET. Si inicia dentro de esa
  ventana, ejecuta al ponerse en marcha; reintenta fallos cada minuto hasta las
  08:30 y luego deja el estado como `MISSED_WINDOW`.
- El snapshot local aparece en
  `reports/ict3_newyork/snapshots/YYYY-MM-DD/newyork_0815/`.
- `GET /api/ny-snapshot` informa el estado de publicación. `GET /api/graph`
  expone la regla activa, sus etapas y la disponibilidad/frescura del mapa.
- La pestaña **Análisis detallado** muestra el estado del grafo y del servicio.
- La publicación a GitHub requiere conectividad y credenciales Git válidas en
  el equipo servidor. Si falla, se conserva el snapshot local validado y el
  estado informa el error; no se adelanta `latest.json` sin verificación.
- La revisión lectora de ChatGPT está prevista para 08:30 ET y consume el
  `latest.json` publicado, no datos locales no publicados.

## Uso manual

```powershell
.venv\Scripts\python.exe tools\ny\run_daily.py --repo . --no-publish
.venv\Scripts\python.exe tools\ny\run_daily.py --repo .
```

`--no-publish` valida solo en local. No se publican snapshots de fechas
históricas como si fueran el reporte del día. La ruta fechada es inmutable;
`latest.json` avanza únicamente después de validar el snapshot y verificar sus
hashes remotos. No se exportan órdenes, saldos de cuenta ni credenciales.
