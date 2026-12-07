# ICT 3.0 dependencies

Engineering follows phases A–E; defensive security and tests apply continuously. A dependency may be audited early without promoting its dependents.

| Sub-spec | Owner | Prerequisites |
|---|---|---|
| 01 | A | — |
| 02 | B | — |
| 03 | B | 02 |
| 04 | B | 01,02,03 |
| 05 | C | 01,02 |
| 06 | C | 05 |
| 07 | B | 02,04,05 |
| 08 | C | 01,02,03 |
| 09 | C | 02,04,05,08 |
| 10 | D | 09 |
| 11 | D | 06,08,09,10 |
| 12 | D | 04,11 |
| 13 | D | 04,10,11,12 |
| 14 | B | 01–13 |
| 15 | A | Transversal; 01,04,08,11,12 para certificar |
| 16 | Integración | 01–15 |
