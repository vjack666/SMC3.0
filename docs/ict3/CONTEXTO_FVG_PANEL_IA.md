# Contexto FVG para el panel y la IA

Leer GET /api/ict?symbol=EURUSD&tf=M15 (o analysis en GET /api/market).
El bloque fvg_context 1.0 aporta H4/H1/M15 en una misma consulta.
fvg_context.reference es el cierre M15 y su rango, nunca el bid en vivo.
Los tiempos son epochs en el reloj de MT5, no UTC real. Cada TF declara
sus barras y su cobertura; no interpretar una zona fuera de alcance como
inexistente. Si el cierre de referencia es antiguo, no presentarlo como vivo.

1. Leer inside_original e inside_remaining por separado. La caja original
   permanece como contexto histórico; el tramo pendiente solo existe si
   quedó desequilibrio utilizable para estudiar, no para ejecutar.
2. Si el cierre no quedó dentro pero la vela cerrada cruzó el rango, leer
   candle_only_overlaps como intersección, no como cierre dentro de la zona.
   La vela M15 solo puede visitar una zona que ya existía a su apertura.
3. lifecycle se construye con velas cerradas de la temporalidad original.
   UNTOUCHED = sin contacto; TOUCHED = borde sin penetración;
   PARTIALLY_MITIGATED = queda tramo; FULLY_FILLED = la mecha alcanzó
   el extremo lejano; CLOSED_THROUGH = hubo un cierre más allá de ese
   extremo. Un salto completo sin solapamiento no demuestra toque ni
   relleno. El cierre adverso nunca revalida la caja y no confirma un IFVG.
4. reaction exige retorno desde el lado del impulso seguido por una
   vela posterior que cierra de nuevo fuera por ese lado, sin relleno total
   ni cierre adverso antes de la salida. Es evidencia histórica de reacción,
   no MSS, autorización de entrada ni promesa de continuidad por debajo del perfil soportado.
   Si entre las tres velas hubo discontinuidad, la caja es solo contexto.
5. Los listados tienen ocho registros por temporalidad y declaran el
   total cuando se recortan. Para consultar todas las cajas de un TF,
   pedir sus marks en /api/ict. nearest_remaining es distancia en unidades
   del precio, no pips. Comparar edades con el corte declarado.

El bloque no emite avisos, no altera Libro 22/ICT3 ni toca órdenes.
La detección de FVG sigue siendo la versión ICT2 fijada por el proyecto.

