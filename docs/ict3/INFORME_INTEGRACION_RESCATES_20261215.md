# Informe de integración y validación ICT 3.0 · 15 de diciembre de 2026

## Estado para el centro de control

Los componentes rescatados están consolidados como una rama candidata independiente, codex/ict3-rescue-integration-20261215, derivada de origin/main 42ecf607. El checkout de escritorio en report/bloqueos-gpt-20261209 conserva sus cambios. No se modificó.

La suite integrada da 391 passed, 7 skipped y una Pandas4Warning en 14.97 s. Reejecutada en este corte con caché desactivada y directorio temporal nuevo: `D:/ICT-rescate-20261215-01/final-rerun-2.log`. `git diff --check` pasa. La rama queda TESTED_OFFLINE. No está certificada operativamente y no se ha desplegado.

| Componente | Cambios en la rama | Evidencia local | Estado operativo |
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

Graphify se ejecutó apuntándolo desde el checkout principal a esta rama candidata: reconstruyó 1.149 nodos, 2.912 aristas y 62 comunidades en `graphify-out/` (salida local ignorada por Git). Engram recibió el handoff del rescate en `conv_i47hxbEeTVHLwRRAiIOSK`; la corrección de imports de pruebas se informará en el handoff del siguiente cierre.

## Puertas aún abiertas

1. Integrar la rama con commits auditables y revisión.
2. Verificar M1 bajo la cuenta autorizada y evidenciar señales health/proceso/endpoint/rollback, junto al cierre viernes y arranque lunes.
3. Obtener capturas M2 recientes dentro de ventana, proveedor, frescura, publicación y lectura verificadas.
4. Aceptar M3 con barras cerradas, procedencia, hashes y temporalidades permitidas en un corte común.
5. Aceptar para M4 los registros del colector y calendarios versionados y clasificar segmentos por proveedor/instrumento/marco.
6. Ejecutar M5 únicamente con referencias M3/B4 verificables de mercado.
7. Validar M6 con mismo símbolo, fuente, velas, corte y revisión que el análisis.


Se cerraron el rescate identificado y la validación de software offline. La integración en el proyecto principal y la aceptación operativa ICT 3.0 siguen pendientes.
