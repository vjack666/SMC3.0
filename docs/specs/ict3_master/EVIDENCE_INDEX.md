# Evidence index · 2026-12-02

- **London +15, genuine scheduled end-to-end:** 08:15 UTC, PASS 33/33; producer exit 0, 203 payload files remotely verified at 08:27:23 UTC; 08:40 consumer used the same [pinned snapshot](https://github.com/vjack666/SMC3.0/blob/b2b13245e5549cd87bdb630074323d5cd7a405e2/reports/ict3_london/snapshots/2026-12-02/london_0815/validation.json). London +30 PASS local only. Dec 1 manual recovery remains distinct.
- **Windows startup:** prior reboot test verified a single server and connected MT5; recheck active revision and persistence separately. See [technical journal](../../ict3/COLA_TECNICA_CONTINUA.md).
- **EUR/USD continuity:** prior native MT5 read returned 708 M15 bars across the interval with weekend breaks only, while the monitor's 551-row request did not reach the saved Nov 20 15:00 UTC checkpoint. This diagnoses the M15 input window; live recovery not certified.
- **New York Dec 2:** exact cutoff, producer, GitHub pointer and consumer consumption require independent reconciliation. Do not substitute a prior-session snapshot.
- **Notion:** selected research destination is defined by the original spec. Signed-in read/write, rendering, idempotency and lifecycle update are separate checks.


## Initial integrated audit

| Control | Evidence observed | Remaining gate |
|---|---|---|
| ICT3-01 Live HTTP health | One listener, MT5 CONNECTED, catalog CURRENT with 33; observe-only. Active revision f62442c8. | Clean controlled restart and state restoration after reviewed change. |
| ICT3-01 Canonical local control | Read-only CLI STATUS fails closed with PID identity mismatch and pipe disconnect; HTTP stays healthy. | Isolated Windows redirector and pipe tests; do not kill a PID by inference. |
| ICT3-04 Recovery | M15 checkpoint dates outside the default loader's 551 rows; terminal has the earlier history. | Causal lower-TF history, ordered replay on copied state and then live checkpoint proof. |
| ICT3-08 NY 2026-12-02 | Service status held RUNNING. Observed git ls-remote child started before MT5 capture; no local snapshot/promotion for the date. | Bound Git wait and prove recovery in isolation; certify next genuine scheduled run independently. |
| ICT3-11 Existing Notion hierarchy | Read-back of CADJPY, EURNZD and EURCAD session reports confirms pinned source and technical/macro text. | Existing attachments are labeled maps, not complete OHLC candlesticks. Unattended writer/attachment rendering not certified. |

### Live feed regression at 14:15 UTC, December 2

Same revision and 33-symbol catalog; health changed from healthy to degraded, MT5 UNAVAILABLE. A native probe using the repository's configured identity reported that the active account does not match the journal account. Preserve the guard; no account switch, login, order, or configuration change was made. Do not infer that this newer mismatch caused the 13:15 New York interruption. Isolated tests may continue; native replay and live certification require the intended feed.

## Dedicated demo · 2026-12-02

| Existing controls | Evidence observed | Gate |
|---|---|---|
| ICT3-01/15 · SYS-01, OPS-02/03, LIFE-01 | At 15:05 UTC, native MT5 was connected to the private demo identity and broker configured for the dedicated monitor. The earlier demo is recorded in the matching legacy ledger and uses a distinct identity and broker. Native account and terminal trading permissions are enabled. The existing service returned `HEALTHY`, `CONNECTED`, `DEMO`, `OBSERVE_ONLY_NO_ORDER` and `entry_authorized=false`. | Read-only verification. Health computes the revision from disk; it does not prove that the running worker loaded these edits. |
| ICT3-02/03/05/14 · EVT-01, VAL-01 | The revised native adapter read fresh M15 heads and ticks for 31/33 at 15:08:22 UTC, with measured broker offset +7,200 s and quote age 0–1 s. GER30 mapped to DE40, NDX100 to USTEC and SPX500 to US500. EURUSD and the three mapped indices returned 550 closed, ordered, unique bars per frame across D1/H4/H1/M15/M5/M1. | UKOUSD and USOUSD have no verified equivalents. This is sampled native evidence, with no scheduled demo snapshot or full historical coverage claim. |
| ICT3-04/07/14/16 · OPS-01/05, SYS-02 | Recovery regression pins lower frames to the same feed. Native 30-day deal history was readable; the dedicated journal cache was absent. HTTP fixtures verified that both journal routes label the local demo and omit the login, and that a wrong-account cache is rejected. | The old checkpoint needs original-feed history. Persistent recovery and a genuine trigger remain pending. |
| ICT3-05/08/09 · POI-01, PUB-01/02 | Canonical capture guards were tested and new manifests mark the configured publication feed. Existing remote `main` at `014396c` still references the validated Dec 2 London snapshot. The active local scoped profile shows the New York service as disabled. | Separate, authorized demo evidence publication and consumption are pending. A canonical artifact cannot supply that evidence. |
| ICT3-10/11/12/13 · NOT-01 | Notion read-only verification found three Dec 2 London reports, for CADJPY, EURNZD and EURCAD. All pin `b2b13245` at 08:15 UTC and include macro text, attachment references for level maps and conditional tracking notes. | OHLC attachment rendering, autonomous write, receipt, linked updates and terminal outcomes remain pending. |

Local verification rebuilt the code graph to 1,385 nodes and 3,559 edges. A privacy check of 33 touched or related code and documentation files found neither configured login value. The latest HTTP recheck confirmed the same running worker and both observation-only invariants.

## Controlled demo restart and initial journal sync · 2026-12-02

- The first reload restored the previous release after the supervisor's health check timed out. The reviewed sources were restored from their verified local archive. On the second attempt, all 33 deployment checks passed, the previous worker exited with code 0 at 15:19:06 UTC, and the supervisor recorded revision `03891dbe` as running and known good at 15:19:25 UTC. HTTP confirmed one loopback listener, a connected demo, `OBSERVE_ONLY_NO_ORDER` and `entry_authorized=false`. The control client returned WinError 233 despite the recorded operations.
- After activation, the existing sync route created the dedicated demo journal. Follow-up read matched the synced response and omitted the login. The journal contains five deal records and two closed positions, with unique deal tickets. The prior journal, state/notice files and both private configurations matched their pre-restart checksums.
- Against the private pre-restart backup, the monitor retained all 28 saved checkpoints and the three scenario IDs. The recovered watchlist had zero duplicate IDs, and the opening-notice ledger remained byte-identical. No motor-notice ledger or new delivery was observed in that verification window. This verifies observed recovery and repeat-read uniqueness, while scheduled publication and live notification remain separate controls.

Post-restart verification at 10:20 Ecuador confirmed revision `03891dbe`, 28 recovered checkpoints, three unique recovered scenarios, and a synchronized dedicated journal. The first live cycle showed 31 current instruments and two unavailable oil symbols. The global radar therefore continues to report `stale`.

### Canal de control y petróleo · 2026-12-02

El WinError 233 se reprodujo después de enviar una solicitud autenticada. Una prueba del mismo canal mostró que el servidor desconectaba inmediatamente después de escribir la respuesta. Se añadió FlushFileBuffers antes de desconectar y la prueba aislada leyó la respuesta correctamente. Pasaron 19 pruebas de ciclo de vida y una se omitió. La activación del supervisor existente requiere un reinicio de su tarea, aún pendiente de comprobar en vivo.

En el catálogo de la demo activa se buscaron UKOUSD y USOUSD, y nombres o descripciones de Brent, WTI, crude, oil, XBR y XTI. Las coincidencias fueron fondos, acciones o notas financieras. Ninguna acreditó un contrato continuo equivalente con metadatos e histórico del producto. Ambos símbolos siguen indisponibles. Se conservaron OBSERVE_ONLY_NO_ORDER y entry_authorized=false.
