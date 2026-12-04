# Auditoría de instancia local (solo observación)

- **Fecha/hora de verificación:** 2026-12-04 11:38:43 -05:00 (America/Guayaquil; zona Windows `SA Pacific Standard Time`).
- **Alcance:** conexión TCP a `127.0.0.1:8766` y una solicitud HTTP `GET /` a `http://127.0.0.1:8766/`. No se inspeccionó código, archivos internos, documentación ni git; no se probaron rutas adicionales, no se modificó producción y no se ejecutó trading.

## Resultado

- **TCP:** no conectó (`TcpTestSucceeded: False`); ICMP/loopback respondió (`PingSucceeded: True`).
- **HTTP / aplicación:** la solicitud a `/` no pudo establecer conexión; no hubo respuesta HTTP ni enlaces/rutas que pudieran descubrirse desde la aplicación.
- **Servidor:** no comprobable a nivel de aplicación; el puerto rechazó la conexión durante la prueba.
- **Modo:** NO COMPROBABLE.
- **Cuenta:** NO COMPROBABLE; no se obtuvo identificador ni dato de cuenta que se pudiera enmascarar.
- **MT5 visible:** NO COMPROBABLE; no se obtuvo una vista legible de la interfaz de MT5.
- **Errores observados:** conexión TCP rechazada en `127.0.0.1:8766`; `Invoke-RestMethod` falló al conectar. No se observaron errores propios de la aplicación porque no hubo respuesta.
- **Asociación a commit:** no determinada ni afirmada.

## Evidencia reproducible

Hora anotada antes de la repetición de las pruebas: `2026-12-04 11:38:43 -05:00`.

Comando TCP ejecutado:

```powershell
Test-NetConnection -ComputerName 127.0.0.1 -Port 8766 -InformationLevel Detailed
```

Salida observada:

```text
ADVERTENCIA: TCP connect to (127.0.0.1 : 8766) failed

ComputerName            : 127.0.0.1
RemoteAddress           : 127.0.0.1
RemotePort              : 8766
NameResolutionResults   : 127.0.0.1
                          Eva
MatchingIPsecRules      : 
NetworkIsolationContext : Loopback
IsAdmin                 : False
SourceAddress           : 127.0.0.1
NetRoute (NextHop)      : 0.0.0.0
PingSucceeded           : True
PingReplyDetails (RTT)  : 0 ms
TcpTestSucceeded        : False
```

Solicitud ejecutada:

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8766/' -Method Get -TimeoutSec 10 -ErrorAction Stop
```

Resultado observado (sin cuerpo/respuesta HTTP):

```text
Invoke-RestMethod error: System.Net.WebException: No es posible conectar con el servidor remoto ---> System.Net.Sockets.SocketException: No se puede establecer una conexión ya que el equipo de destino denegó expresamente dicha conexión 127.0.0.1:8766
```

## Bloqueos y límites

La conexión rechazada impidió observar la aplicación por HTTP y, por tanto, comprobar servidor/aplicación, modo, cuenta o errores internos. El estado visual de MT5 no pudo verificarse. Todo elemento sin evidencia directa queda como **NO COMPROBABLE**; este resultado solo describe las pruebas realizadas en la fecha/hora indicada.
