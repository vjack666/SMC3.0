# ICT3 — correcciones M15, ejecución aislada (4 diciembre 2026)

Rama: `fix/ict3-m15-causal-lifecycle-20261204`  
Base: `8c9279741a9a7a469f914d2d94611fbe03abe157`

## Alcance implementado
1. `ict_chart` solo consulta D1/H4/H1/M15 y conserva `entry_authorized=false`. M5 y M1 no se solicitan; se conserva la carga en respuesta únicamente como metadato explícito `M15_ONLY_LOWER_TIMEFRAMES_DISABLED`.
2. Las rupturas basadas en una ventana recortada no se inventan en la primera vela disponible de una sesión incompleta. Los nuevos cruces observables a partir de la segunda vela se siguen estudiando.
3. El enlazador utiliza una huella de identidad de POI independiente del índice desplazable del detector. La asociación causal se consolida al cerrar la primera M15 posterior a la aceptación; entonces selecciona el FVG/OB causal prioritario sin reemplazarlo por zonas confirmadas más tarde.
4. Eventos sin POI conservan seguimiento del nivel roto y vencen, como comparación técnica, al completar las 32 velas M15 de la máxima ventana existente. No se convierten en entradas.
5. Si falta la vela de aceptación no se reconstruye un estado nuevo: `EVENT_HISTORY_UNAVAILABLE`.
6. El contexto superior observado se adjunta al evento como comparación de dirección, **sin** convertirse en permiso de entrada.
7. La interfaz marca la confirmación M15, el stop y el objetivo como criterios sin definir; evita presentar confirmaciones M5/M1 al visualizar eventos nuevos M15.

## Límites importantes
- **No se modificó el servidor local ni la cuenta MT5**. Sin operaciones, órdenes ni reinicios.
- Las correcciones están en una rama GitHub separada. No se ha unido a `main` ni desplegado a producción.
- Esta versión todavía reconstruye eventos desde barras recientes. El fingerprint estable **no es un journal persistente**; si un POI histórico desaparece del conjunto canónico y no queda su geometría accesible, no puede garantizarse la continuidad completa.
- «32 velas» es la ventana comparativa que ya existía en el motor, no una caducidad de estrategia aprobada. Los retests en curso siguen necesitando una política de expiración explícita.
- El retest es contacto geométrico: no equivale a entrada M15. **No están definidas una confirmación final por cuerpo, un stop ni un TP**. No se inventaron estas reglas.
- La selección causal de primer POI y el límite de una vela tras la aceptación deben verificarse con datos originales MT5 y contra el comportamiento del servidor antes de autorizar cualquier despliegue.
- Los tests focalizados se publican en `test_ict3_m15_lifecycle.py`; se añadió un workflow Windows para intentar su ejecución junto a `test_ict3_link` y `test_ict`. Revisar el estado efectivo del workflow remoto antes de marcarlo «PASS».
- La interfaz sigue conservando código de compatibilidad para respuestas históricas M5/M1, pero el adaptador M15 ya no solicita sus datos.

## Criterios para la siguiente revisión
- Ejecutar y comprobar las pruebas de CI y el replay completo de los mismos datos MT5 con versiones anterior y nueva.
- Validar que los 13 identificadores regenerados y las ocho reactivaciones encontradas previamente desaparezcan en la muestra o documentar los remanentes; no sustituir esta comprobación por tests sintéticos.
- Comprobar la conservación de zona incluso cuando deja de aparecer en el conjunto de candidatos (requiere journal/persistencia si faltan barras).
- Definir formalmente cierre M15 de rechazo, política de caducidad del retest, stop y objetivos.
- Mantener modo de observación hasta que estas condiciones se cumplan.

**Estado de entrega:** modificaciones publicadas para revisión, sin autorización de trading ni despliegue.
