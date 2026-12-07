# ICT3 M15 Implementation Status — Phase 0

Fecha de corte: `2026-12-06`. Worktree:
`C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated`.

## Estados permitidos

`NOT_STARTED` · `IN_PROGRESS` · `BLOCKED` · `IMPLEMENTED` · `VALIDATED` ·
`REJECTED` · `INSUFFICIENT_EVIDENCE`

## Estado actual

| Área | Estado | Evidencia verificable |
| --- | --- | --- |
| Baseline aislado | VALIDATED | `ef5ecaa63fcccc951fce96d12ed9af24eeaa93a0` |
| Perfil ICT | VALIDATED | D1/H4/H1/M15 en `ict.py:25` |
| Protección de vela cerrada | VALIDATED | `closed_frame()` y pruebas de lifecycle |
| Protección contra M5/M1 en chart M15 | VALIDATED | `test_ict3_m15_lifecycle.py` |
| Identidad causal del POI | VALIDATED | `ict3_link.py` y pruebas de causalidad |
| Contrato observe-only | VALIDATED | `ict3_contract.py`; `entry_authorized=false` |
| Suite ICT | VALIDATED | `137 passed` y una advertencia upstream |
| Sintaxis JavaScript | VALIDATED | `node --check app.js` pasó |
| Higiene del diff | VALIDATED | `git diff --check` pasó |
| Dataset Dukascopy | IMPLEMENTED | EURUSD D1/H1/H4, 2006–2025 |
| Dataset real MT5 M15 | INSUFFICIENT_EVIDENCE | No hay dataset histórico M15 verificado |
| Verificación live de cierre M15 | BLOCKED | Mercado cerrado en la evidencia auditada |
| `entry` | NOT_STARTED | No implementado |
| `stop` | NOT_STARTED | No implementado como flujo de ejecución |
| `target` | NOT_STARTED | No implementado como flujo de ejecución |
| `expiry` | NOT_STARTED | No implementado |
| Reconciliación de ramas | VALIDATED | Divergencia registrada: 3 original-side / 1 isolated-side |

## Qué no debe afirmarse

- El dataset de Dukascopy no es M15 MT5.
- Las pruebas no demuestran rentabilidad ni ejecución real.
- `stop_price` o `target_price` observacionales no autorizan una orden.
- La ausencia de una nueva vela M15 no es una validación live.

## Próximo desbloqueo verificable

Para cerrar el bloqueo live, iniciar el servidor aislado en el puerto `8791`,
esperar un cierre M15 nuevo, comprobar que `latest_closed/asof` avanza
`900` segundos, y guardar API y chart bajo
`.ict3-m15-test-runtime/output/`. El procedimiento está descrito en
[`ICT3_M15_INTEGRATION_AUDIT.md`](ICT3_M15_INTEGRATION_AUDIT.md).

## Comandos reproducibles

```powershell
cd C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0-ict3-m15-isolated
& .\.venv\Scripts\python.exe -c "import glob, pytest; raise SystemExit(pytest.main(['-q','--tb=short',*sorted(glob.glob('test_ict3_*.py'))]))"
node --check app.js
git diff --check
```
