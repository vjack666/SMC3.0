# Auditoría independiente de datos locales MT5

**Corte del inventario:** 2026-12-04 (hora local del sistema).
**Resultado:** se encontraron archivos binarios de historial y ticks dentro del directorio normal de datos de una instalación MT5. Son cachés locales con estructura propia de MT5; **no puedo certificar que sean datos originales, completos ni auténticos del broker** basándome solo en nombres, rutas y metadatos. No se encontraron CSV/HST/BIDASK/`real_timeseries` que permitan verificar una exportación original de barras.

## Inventario de cobertura MT5

| Tipo | Cantidad | Tamaño total | Estructura de cobertura observada | Modificación más reciente |
|---|---:|---:|---|---|
| `.hcc` — caché de historial MT5 | 677 | 11,975,362,422 bytes (≈11.15 GiB) | Segmentos anuales por símbolo; años indicados: 1971–2026 | 2026-12-04 10:13:28 |
| `.tkc` — caché de ticks MT5 | 117 | 1,279,123,426 bytes (≈1.19 GiB) | Segmentos mensuales por símbolo | 2026-12-02 09:14:23 |

## Cobertura HCC por servidor

| Servidor según carpeta | Archivos | Símbolos | Años de segmento | Tamaño | Modificación más reciente |
|---|---:|---:|---|---:|---|
| `MetaQuotes-Demo` | 354 | 38 | 1971–2026 | 6,592,439,667 bytes | 2026-12-04 10:13:28 |
| `FundedNext-Server 3` | 319 | 67 | 1993–2026 | 5,343,363,858 bytes | 2026-12-02 09:12:22 |
| `Default` | 4 | 4 | 2023 | 39,558,897 bytes | 2026-11-19 09:12:57 |

Los nombres de archivo `.hcc` ofrecen año/símbolo, pero no una temporalidad explícita. No asigno M1 u otra temporalidad sin inspeccionar/decodificar registros. **Temporalidad verificable por metadatos HCC: no determinada.**

## Cobertura TKC por símbolo

| Servidor | Símbolo | Archivos mensuales | Meses indicados | Tamaño | Modificación más reciente |
|---|---|---:|---|---:|---|
| FundedNext-Server 3 | EURAUD | 1 | 2026-11 | 1,206,841 bytes | 2026-11-20 13:55:51 |
| FundedNext-Server 3 | EURCAD | 35 | 2024-01–2026-11 | 592,682,703 bytes | 2026-11-27 15:18:54 |
| FundedNext-Server 3 | EURGBP | 18 | 2025-06–2026-11 | 114,467,028 bytes | 2026-11-27 18:10:59 |
| FundedNext-Server 3 | EURUSD | 20 | 2025-04–2026-12 | 165,738,969 bytes | 2026-12-02 09:14:23 |
| FundedNext-Server 3 | GBPJPY | 1 | 2026-11 | 852,066 bytes | 2026-11-24 08:44:30 |
| FundedNext-Server 3 | GBPUSD | 18 | 2025-06–2026-11 | 182,179,299 bytes | 2026-11-27 16:57:57 |
| FundedNext-Server 3 | USDCAD | 24 | 2024-12–2026-11 | 221,996,520 bytes | 2026-11-27 16:55:06 |

## Fuentes no encontradas

| Fuente/formato buscado | Resultado |
|---|---:|
| `.hst` | 0 |
| `.hcc` fuera de cachés MT5 | 0 en proyecto |
| `.tkc` fuera de cachés MT5 | 0 en proyecto |
| Nombre/extensión BIDASK | 0 |
| Directorio `real_timeseries` | 0 |
| CSV potencialmente original MT5 verificable | 0 |
| CSV Dukascopy en el proyecto | EURUSD D1/H1/H4, fuente indicada por nombre/ruta |

## Conclusión

Hay cachés locales HCC/TKC de una terminal MT5, con actividad reciente según su fecha de modificación. No hallé una exportación original verificable ni metadatos suficientes para autenticar su contenido, proveedor real, continuidad o último timestamp de mercado. Por lo tanto, **no afirmo haber encontrado datos originales verificables**.
