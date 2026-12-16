# ICT 3.0 — 16 de diciembre de 2026 · evidencia parcial no canónica

Ambas capturas automáticas se ejecutaron a su hora y generaron manifiestos de diagnóstico locales. El proceso de publicación canónica los bloqueó por cobertura incompleta. Esta página registra el resultado de los diagnósticos; no publica los archivos originales ni datos crudos.

| Sesión | Corte de datos (UTC / Ecuador) | Cobertura verificada por el runner | Ausentes |
|---|---|---:|---|
| Londres | 08:15 / 03:15 | 31 de 33 | GBP/CAD, GBP/NZD |
| Nueva York | 13:15 / 08:15 | 31 de 33 | GBP/CAD, GBP/NZD |

Brent y WTI sí entraron en ambos diagnósticos. Los dos pares de MT5 no acreditaron la vela M15 cerrada al corte; la causa de origen no está confirmada. Estado de ambas ejecuciones: `CANONICAL_BLOCKED`, cobertura `PARTIAL`, sin avance de certificación M2. No modifica `main` ni sus punteros `latest.json`.

Huellas SHA-256 observadas de los manifiestos **locales**, no de esta publicación:
- Londres: `404a6aae0468b13d22b31083cb37c8efa4c1aaf157e5a58263fb6d0110cb4f93`
- Nueva York: `5707d36b6ba34aa56c7f2bb560c4420a5728ee9ebaedc9619bf9c0c8eab83012`

Solo observación. No es una señal de entrada.
