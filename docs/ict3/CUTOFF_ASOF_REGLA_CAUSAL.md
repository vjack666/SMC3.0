# Regla causal del corte `asof`

> Alcance vigente: el perfil soportado es exclusivamente D1/H4/H1/M15. M15 es
> la autoridad para ruptura, POI y retest. No se leen temporalidades inferiores.

## Regla

`ict.analyze_cached` construye el contexto y el bloque ICT con un único corte
causal. `ict_chart` mantiene ese mismo `cutoff` o usa el último M15 cerrado
cuando no se solicita un corte histórico.

`ict3_contract.validate(block, cutoff=C)` exige que toda marca temporal validada
sea conocida a lo sumo en `C`. Un consumidor debe pasar el mismo `C` usado para
construir el bloque; mezclar una ancla diaria anterior con un payload nuevo
produce un uso incorrecto del validador.

## Perfil y carga

El payload activo declara:

- `authority_timeframes = ["D1", "H4", "H1", "M15"]`;
- `load.frames` con esa lista exacta;
- `load.load_reason = "SUPPORTED_PROFILE_LOADED"`;
- `entry_authorized = false`.

Solicitudes o claves asociadas a otra temporalidad se rechazan. Las secciones
catalogadas del contrato son estrictas: una clave desconocida o una clave
retirada genera una incidencia.

## Verificación ejecutable

La regresión vigente se cubre con:

```text
.venv/Scripts/python.exe -m unittest -v test_ict3_contract test_ict3_contract_dictionary
```

También se verifican los límites de corte en `test_ict3_contract.py` y
`test_ict3_contract_dictionary.py`. Las pruebas usan datos deterministas, sin
MT5, credenciales ni escrituras en `data/`.
