# RUNBOOK inicial — verificación offline de SMC3.0

## Objetivo / límites

Verificar código causal y contrato de esquema sin ejecutar la aplicación, arrancar/detener/reiniciar el servidor, conectar a MetaTrader 5 ni tocar configuración o datos de cuenta. Ejecutar desde la raíz `C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0`.

## Ruta offline comprobada

```powershell
.\.venv\Scripts\python.exe -m unittest -q test_ict3_causality test_ict3_schema
```

Resultado observado: **PASS, 18 tests** (0.435 s). Se mostró un `Pandas4Warning` en el código del motor ICT vendorizado; no causó fallo. La ruta usa el entorno y checkout de motor que ya existen localmente; no demuestra que se pueda recrear el entorno desde cero sin red.

## Inventario / limitaciones de reproducción

- Python `.venv`: 3.12.14; requisitos declarados en `requirements.txt`: `MetaTrader5==5.0.6231`, `pandas==3.1.1`.
- `MetaTrader5` importa desde este venv como versión 5.0.6231. No se conectó al terminal.
- El motor ICT 2.0 local está en `motor_smc\fuentes\ict2`, revisión fijada `f453bf2a9d35997cec774048a7ead25237399ac9`, checkout limpio. Esa carpeta y `.venv` están fuera del empaquetado Git principal (motor ignorado y venv ignorado).
- No se encontró un wheelhouse ni un lock completo de dependencias transitivas. Para repetir offline se requiere preservar este venv y el checkout fijado; reconstrucción limpia sin red no está demostrada.

## Aplicación / servidor (solo referencia, no ejecutar en este runbook)

`index.html` carga `app.js`; `smc.py serve` sirve en `127.0.0.1:8766`. El launcher `abrir-smc.cmd` invoca `server_lifecycle.py start`, por lo que queda excluido de la verificación offline. `server_lifecycle.py` también expone operaciones `stop`, `restart` y `reload`; no se ejecutaron ni se recomienda ejecutarlas como parte de esta ruta.
