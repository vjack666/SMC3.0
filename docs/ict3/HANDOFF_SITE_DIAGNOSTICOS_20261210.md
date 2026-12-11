# Handoff local para Site — diagnósticos ICT3, 10-dic-2026

**Estado:** diagnóstico local verificado; no es snapshot canónico, no fue captura live y no es elegible/promotable. Este handoff resume metadatos y señales observacionales de paquetes existentes. No cambia ni copia los paquetes originales.

## Corte y procedencia

| Sesión | Corte UTC | Corte Ecuador | ID interno del manifiesto | Identificador de carpeta | SHA-256 del manifiesto | Archivos listados | Comprobaciones |
| --- | --- | --- | --- | --- | --- | ---: | ---: |
| Londres 08:15 | 2026-12-10 08:15Z | 03:15 -05 | `london0815_20261210_1796890500_f0f3a28ee5` | `local_diagnostic_london_0815_8340a1f397e143cdafe72826c9b8bd83` | `91da3783af9808991e457c1fc20fe74304956a09df41325a9143dbbd20e15918` | 206 | 12 PASS |
| Nueva York 08:15 | 2026-12-10 13:15Z | 08:15 -05 | `newyork0815_20261210_1796908500_1e77c942f8` | `local_diagnostic_newyork_0815_dd0572e0e8ce4450bd1d4a0909a2c181` | `f18a9d18680c22bead079a51549878a4c49a573ddef52d984d14672843c5dfcd` | 206 | 12 PASS |

Ruta de las fuentes en Eva `C:/Users/v_jac/.codex/worktrees/ict3-certification-20261208/SMC3.0/reports/`. En ambas se comprobaron 206/206 archivos listados y cero discrepancias de SHA/tamaño; validación estructural PASS, 33/33 símbolos y 132/132 series, sin stale ni unavailable. Motor fijado `f453bf2a9d35997cec774048a7ead25237399ac9`, modo `OBSERVE_ONLY_NO_ORDER`, `entry_authorized=false`. La fuente/proveedor y su reloj siguen atribuidos desde sus manifiestos. Identificadores internos y nombres de carpeta difieren porque tienen funciones distintas.

## Señales observadas en el motor

Las notas por instrumento y sus datos de corte son legibles bajo `instruments/<SYMBOL>/analysis.md` y `analysis.json` en cada paquete fuente. Mantener la identidad de cada corte al revisarlas. El estado estructural es diagnóstico derivado y no verificación de una publicación en vivo.

No se incluyen datos de cuenta. Brent/WTI solo pueden tomarse del ruteo Dukascopy del mismo paquete y corte. No mezclar la variante secundaria de Nueva York `8f5734ce63f24c57a2758b7a2ef9dd06`, cuyo reloj del bróker falla y cuyos manifiestos no concuerdan.

## Límites para publicación

Estos dos paquetes permiten informar señales de un diagnóstico local histórico con procedencia y reloj declarados. Ambos dicen `live_capture=false`, `eligible=false`, `promotable=false` y `CANONICAL_BLOCKED`; no cuentan como ejecución de tarea ni acreditan entrega automática. El contenido debe presentarse en Site como material de investigación local, no como snapshot oficial.

Asia del 10-dic continúa parcial en el shell de recuperación. Para 11-dic Asia/Londres/NY no se encontraron originales ni segmentos en el archivo aprobado, que termina en `2026-12-11T00:00:00Z`. Conservar marcadores fechados sin datos para esas sesiones. La variante, otro proveedor o las velas posteriores no reemplazan evidencia faltante del corte.
