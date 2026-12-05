# Ciclo semanal y aplicación de escritorio de ICT 3.0

## Operación

El repositorio usa un supervisor por cuenta de Windows, un worker HTTP en 127.0.0.1:8766 y un navegador con perfil dedicado. Abrir el acceso **ICT 3.0 — Abrir aplicación** solicita la apertura mediante el canal local autenticado. Cerrar la ventana permite que el worker continúe. El acceso restaura, enfoca y maximiza una ventana del perfil dedicado, y recarga la vista cuando corresponde.

El descanso empieza el viernes a las 15:00:00 de Ecuador y termina el lunes a las 00:00. El supervisor reconcilia ese estado y espera el drenaje de trabajo en curso. La tarea semanal ejecuta la misma reconciliación el viernes, al iniciar sesión, al desbloquear y al reanudar. Una apertura manual durante el descanso se identifica como `WEEKEND_MANUAL_OVERRIDE` y se limita al periodo en curso. El panel y el supervisor conservan `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.

El programador usa un disparador de calendario con desfase UTC−5. Cuando la tarea existente solo tiene un disparador al iniciar sesión, la tarea semanal también programa el lunes a las 00:00. Esa acción solicita `start` al mismo supervisor y respeta la exclusión mutua. En este equipo, Windows denegó modificar la tarea original desde la cuenta limitada. La reconciliación del viernes y el arranque del lunes comparten `ICT3_Weekend_Reconcile`. Londres conserva sus tareas y Nueva York conserva su servicio dentro del worker.

## Instalación y diagnóstico

Desde la raíz del repositorio, en la sesión Windows que usa MT5.

```powershell
& .\tools\register_ict3_weekend.ps1
& .\tools\register_ict3_weekend.ps1 -Install
& .\tools\register_ict3_desktop.ps1
& .\tools\register_ict3_desktop.ps1 -Verify
& .\.venv\Scripts\python.exe server_lifecycle.py status
& .\.venv\Scripts\python.exe server_lifecycle.py health
```

La primera llamada valida la definición de Scheduler sin instalarla. `status` informa la identidad de la instancia, la revisión activa, el worker HTTP y el estado semanal. `health` añade el latido del motor y el estado de MT5. La disponibilidad de MT5 se diagnostica por separado del inicio del panel. Los registros de supervisor, worker y tarea están en `data\server-lifecycle`. El lanzador registra apertura, reutilización y errores en `%LOCALAPPDATA%\ICT3\<perfil>\launcher.log`.

Si el puerto pertenece a otro proceso, el diagnóstico identifica la colisión y el supervisor conserva ese proceso. Cuando se agota el plazo de drenaje, conserva la referencia al worker y comprueba su salida posterior. Si el primer despliegue encuentra un supervisor previo, verifica primero por IPC su identidad y modo. El cierre controlado puede hacerse con la operación `stop` de esa versión una vez confirmados el estado de la publicación y el respaldo del estado. Durante el descanso corresponde ejecutar `reconcile-weekend` una vez que ya no haya un supervisor previo o listener. El lunes el siguiente inicio usa el código actualizado.

Los JSON activos se guardan mediante reemplazo atómico con el contenido sincronizado a disco. Los respaldos de reinicio cubren los checkpoints y avisos del ámbito general y de las cuentas dedicadas, los marcajes y el grafo. Se excluyen la configuración de cuenta y las credenciales. Nueva York materializa un snapshot completo en un directorio temporal hermano y renombra el directorio cuando todos sus archivos están escritos. Los conjuntos canónicos existentes permanecen inmutables. Si una carpeta canónica parcial proviene de una versión anterior, la ejecución registra el bloqueo para revisión.

## Evidencia del 5 de diciembre de 2026

| Control | Resultado |
|---|---|
| Programador de Windows | Tarea semanal registrada con viernes 15:00, lunes 00:00, inicio de sesión, desbloqueo y reanudación. Próxima ejecución prevista el lunes 7 a las 00:00 EC. Supervisor existente en inicio de sesión. Monitor heredado deshabilitado. |
| Acceso directo | Instalado y verificado en el escritorio de la cuenta. Prueba gráfica de Windows con panel aislado verificó Edge, enfoque, restauración, maximización, reconexión de la misma ventana y ausencia de consola. |
| Ciclo semanal con reloj inyectado | Prueba aislada con procesos reales, IPC autenticado y puerto efímero. Dos aperturas concurrentes reutilizaron el worker. Se verificaron el segundo del cierre, la conservación del checkpoint, la excepción manual, la reanudación del lunes y la recuperación tras una caída. El listener ajeno siguió activo. |
| Operaciones y publicación | La revisión de fuente encontró rutas de lectura de posiciones y órdenes. Se verificó drenaje y persistencia con un publicador y un checkpoint de prueba. |
| Entorno | Windows 11 Pro, sesión interactiva y cuenta limitada. La prueba temporal de Scheduler devolvió código 0. Quedan por observar un ciclo de calendario real, una suspensión o reinicio completos con la versión nueva y la ejecución en Windows 10. |
| Relevo de producción | La ejecución inicial de la tarea registró WinError 233. Se acreditó por IPC el worker anterior de la demo, se respaldaron seis archivos y se solicitó el cierre. El supervisor registró un timeout inicial. El worker terminó posteriormente con código 0 y el supervisor anterior salió. Al repetir la tarea a las 09:43 EC, Windows registró código 0, puerto libre y causa `WEEKEND_SCHEDULED_SHUTDOWN`. A las 09:44 EC, la tarea de inicio existente terminó con código 0 durante el descanso y conservó el puerto libre. |
| Acceso al servidor real | La primera apertura mediante el acceso directo mostró el diagnóstico de ACL. Se corrigió el arranque para verificar y reutilizar una ACL ya privada. A las 09:48 EC se abrió el panel real en Edge y se verificaron el motor, la identidad de la instancia, MT5 conectado en la demo y `WEEKEND_MANUAL_OVERRIDE` en los datos del panel. El respaldo confirmó 31 de 31 checkpoints conservados y la misma huella del registro de avisos disponible. |
| Reconciliación con excepción vigente | La tarea semanal devolvió código 0 y conservó el identificador de instancia y el PID HTTP del panel real. |
| Regresión | 108 pruebas pasaron desde una copia limpia del commit, con IPC y pruebas gráficas de Windows habilitados. Otras 91 pruebas del motor, replay, reglas y notificaciones pasaron en el checkout operativo, con una advertencia de obsolescencia de pandas en ICT 2.0. |

Para repetir las pruebas aisladas desde PowerShell.

```powershell
$env:ICT3_LIFECYCLE_LIVE_IPC = '1'
$env:ICT3_TEST_GUI = '1'
& .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test_ict3_weekend_windows_integration.py test_ict3_weekend_drain.py test_desktop_launcher.py test_server_lifecycle.py test_supervisor_entry.py test_server_health.py tools/ny/test_export_newyork.py
```
