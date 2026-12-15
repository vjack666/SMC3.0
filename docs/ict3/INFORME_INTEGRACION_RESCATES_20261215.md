# Informe de integración y validación ICT 3.0 · 15 de diciembre de 2026

## Estado para el centro de control

Los componentes rescatados se integraron en `main` mediante el PR #9, fusionado por squash en `cd4deaadbf8925072f158074df74588b926e13f1` (base `42ecf607`). La rama de trabajo fue `codex/ict3-rescue-integration-20261215` y el commit candidato `ace2c180`. El checkout de escritorio `report/bloqueos-gpt-20261209` conserva sus cambios locales y no se modificó.

Validación local reproducible del commit candidato: 391 passed, 7 skipped y una Pandas4Warning en 14.97 s; log `D:/ICT-rescate-20261215-01/final-rerun-2.log`. CI del PR #9 terminó `success`, incluyendo restore de ICT2, compilación, pytest y unittest. El PR se fusionó a `main` como `cd4deaad`. Estado funcional: `INTEGRATED / TESTED_OFFLINE`; no está certificado operativamente ni desplegado.

| Componente | Cambios incorporados | Evidencia local | Estado operativo |
|---|---|---|---|
| M1 ciclo de vida y health | server_lifecycle.py, health, guard DEMO, cierre MarketPanel, supervisor y scripts de acceso/tareas Windows | 60 passed, incluidos en suite global | No se instalaron tareas, no se reinició servidor y no se probaron ciclos viernes/lunes |
| M2 Dukascopy | Apertura M15 esperada, domingo Brent cerrado y cierres de calendario registrados | Pruebas incluidas en la suite global | Fixtures solamente. Sin captura fresca/live |
| ICT2 fijado | .gitmodules apunta a vjack666/ict2.0, gitlink f453bf2a9d35997cec774048a7ead25237399ac9 | git submodule status confirma revisión exacta; clon limpio independiente confirma el hash | Clon limpio independiente verificado en D:/ICT-rescate-20261215-01/ict2-clean-clone; HEAD coincide con f453bf2a9d35997cec774048a7ead25237399ac9 |
| M4 verificador B4 | verify_ict3_history.py, ict3_history_certification.py y ledger | 30 pruebas. Fixture MT5 integrity PASS, b4 accepted 0, denominator 0 | Sin segmentos B4 reales aceptados |
| M5/OOS | Gate exige símbolo/proveedor aprobado y bloquea fixtures sintéticas antes de replay | 24 pruebas | Replay de mercado bloqueado por falta de M3/B4 |
| M6 | Sin promoción automática de variantes visuales | Sin nueva evidencia de mercado común ni E2E | No certificado |

La suite completa termina en 391 tests. Se corrigieron imports de una prueba nueva para que `pytest` estándar resuelva los módulos vía `tools.*`; se verificó sin `PYTHONPATH`. La suite también cubre importaciones cruzadas de ICT2 y `tools.london`. El aviso Pandas4Warning proviene de ICT2. Los siete skips dependen de GUI, IPC interactivo o integración Windows.

## Corrección de seguridad M5

La prueba original entregaba al replay referencias clasificadas SYNTHETIC_TEST_FIXTURE_NOT_MARKET_EVIDENCE. El gate anterior invocaba el callback y devolvía READY. El gate corregido devuelve BLOCKED, replay_started=false y no llama al motor. Se verificó en prueba unitaria y en una ejecución local. El verificador B4 de fixture da cero aceptados y denominador cero.

Este resultado comprueba fail-closed con fixtures. No mide el denominador del archivo histórico de producción.

## Artefactos de reproducción

En D:/ICT-rescate-20261215-01 están final-full-isolated.log, final-focused-tests.log, final-pruebas.md y venv-ict3. El respaldo original de los worktrees sigue en ese volumen.

Graphify se ejecutó sobre la rama candidata antes de la fusión: 1.149 nodos, 2.912 aristas y 62 comunidades; tras la fusión se actualizó sobre `main`: 1.152 nodos, 2.915 aristas y 63 comunidades en `graphify-out/` (salida local ignorada por Git). El handoff del cierre está en Engram `conv_i47hxbEeTVHLwRRAiIOSK`, mensaje `msg_hEr6ElTBmRxuNt8-7y4iu`.

## Puertas aún abiertas


2. Verificar M1 bajo la cuenta autorizada y evidenciar señales health/proceso/endpoint/rollback, junto al cierre viernes y arranque lunes.
3. Obtener capturas M2 recientes dentro de ventana, proveedor, frescura, publicación y lectura verificadas.
4. Aceptar M3 con barras cerradas, procedencia, hashes y temporalidades permitidas en un corte común.
5. Aceptar para M4 los registros del colector y calendarios versionados y clasificar segmentos por proveedor/instrumento/marco.
6. Ejecutar M5 únicamente con referencias M3/B4 verificables de mercado.
7. Validar M6 con mismo símbolo, fuente, velas, corte y revisión que el análisis.


La integración funcional de los componentes recuperados quedó incorporada en `main` mediante PR #9. El rescate y validación offline están cerrados. La aceptación operativa ICT 3.0 sigue pendiente y requiere las puertas M1–M6 enumeradas arriba.
