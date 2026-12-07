# MASTER SPEC — ICT 3.0 AUTONOMOUS MARKET INTELLIGENCE SYSTEM

## 0. PRIMARY OBJECTIVE

Complete ICT 3.0 as a fully integrated, persistent, autonomous, evidence-driven market intelligence and intraday research system.

Repository:\
[https://github.com/vjack666/SMC3.0](https://github.com/vjack666/SMC3.0)

Local repository:\
C:\Users\v_jac\Desktop\MT5-POI-Compartido\SMC3.0

Local server:\
[http://127.0.0.1:8766/](http://127.0.0.1:8766/)

Notion research library:\
[https://app.notion.com/p/42a31005be7f81688d29d3af97588307](https://app.notion.com/p/42a31005be7f81688d29d3af97588307)

The final system must autonomously:

1. Obtain real market data from MT5.
2. Analyze the complete supported instrument universe.
3. Discover valid ICT events.
4. Persist and monitor their lifecycle.
5. Verify closed-M15 structural confirmations.
6. Generate real multi-timeframe charts.
7. Publish traceable technical evidence.
8. Enable GPT to interpret technical and macroeconomic context.
9. Publish selected instrument studies into Notion.
10. Track subsequent market developments.
11. Evaluate previous intraday hypotheses.
12. Recover automatically from supported infrastructure failures.

The system remains strictly observation-only.

Do not enable automated trading.

## MASTER SPEC MANAGEMENT

Create a canonical specification directory using the existing repository documentation conventions, or:

docs/specs/ict3_master/

Maintain:

- MASTER_SPEC.md
- STATUS.md
- DEPENDENCIES.md
- ACCEPTANCE_MATRIX.md
- EVIDENCE_INDEX.md
- Individual sub-specifications.
- A persistent technical task queue.

Each sub-specification must contain:

- Objective.
- Existing implementation.
- Verified capabilities.
- Missing functionality.
- Dependencies.
- Required changes.
- Acceptance criteria.
- Automated tests.
- Production verification.
- Evidence references.
- Current status.

Use the following statuses:

- NOT_STARTED
- IN_PROGRESS
- IMPLEMENTED
- TESTED
- PENDING_SCHEDULED_VALIDATION
- BLOCKED_EXTERNAL
- PRODUCTION_VERIFIED

Audit the actual repository and running system before assigning statuses.

Do not assume that previously reported functionality is currently active.

Preserve all completed and verified work.

---

## Sub-specifications

- [01: SERVER INFRASTRUCTURE AND LIFECYCLE](SUB_SPEC_01.md)
- [02: ICT ENGINE INTEGRITY](SUB_SPEC_02.md)
- [03: AUTONOMOUS MARKET DISCOVERY](SUB_SPEC_03.md)
- [04: PERSISTENT SETUP LIFECYCLE MONITOR](SUB_SPEC_04.md)
- [05: COMPLETE MULTI-TIMEFRAME OHLC EVIDENCE](SUB_SPEC_05.md)
- [06: AUTOMATIC TECHNICAL CHART GENERATION](SUB_SPEC_06.md)
- [07: KNOWLEDGE GRAPH INTEGRATION](SUB_SPEC_07.md)
- [08: SNAPSHOT PUBLICATION PIPELINE](SUB_SPEC_08.md)
- [09: GPT TECHNICAL ANALYSIS INTERFACE](SUB_SPEC_09.md)
- [10: INTRADAY MACROECONOMIC THESIS](SUB_SPEC_10.md)
- [11: AUTOMATIC NOTION RESEARCH LIBRARY](SUB_SPEC_11.md)
- [12: NOTIFICATIONS AND CONTINUOUS TRACKING](SUB_SPEC_12.md)
- [13: OUTCOME REVIEW AND RESEARCH MEMORY](SUB_SPEC_13.md)
- [14: HISTORICAL REPLAY AND VALIDATION](SUB_SPEC_14.md)
- [15: SECURITY, OPERATIONS AND OBSERVABILITY](SUB_SPEC_15.md)
- [16: END-TO-END PRODUCTION CERTIFICATION](SUB_SPEC_16.md)

# IMPLEMENTATION ORDER AND DEPENDENCIES

Execute in this order:

Phase A — Operational foundation

SUB-SPEC 01, 02, 03 and 04.

Phase B — Complete technical evidence

SUB-SPEC 05, 06 and 07.

Phase C — Remote publication and intelligence

SUB-SPEC 08, 09 and 10.

Phase D — Research library and continuous monitoring

SUB-SPEC 11, 12 and 13.

Phase E — Verification and certification

SUB-SPEC 14, 15 and 16.

Testing and security requirements apply continuously to all phases.

Independent tasks may run concurrently.

Do not postpone security or testing until the final phase.

---

# MULTI-AGENT EXECUTION

Coordinate four specialized agents when the environment supports them.

Agent A — Infrastructure and operations

Server lifecycle, Windows, MT5 connectivity, deployment and security.

Agent B — ICT intelligence

Engine integrity, event discovery, persistent monitoring, graph and replay.

Agent C — Evidence and publication

OHLC, chart generation, snapshots, GitHub and consumer schema.

Agent D — Research integration

GPT analysis contract, macro thesis, Notion, notifications and outcome review.

The principal agent owns architectural decisions, dependency management, integration and final acceptance.

Prevent overlapping edits.

Use isolated branches or another approved coordination mechanism when available.

Do not claim multi-agent execution if the environment does not support it.

---

# BLOCKER RESOLUTION POLICY

Do not stop at diagnosis.

For each actionable failure:

1. Identify root cause.
2. Inspect existing code.
3. Implement the appropriate correction.
4. Run targeted tests.
5. Run relevant regression tests.
6. Verify the actual integrated system.
7. Preserve evidence.

Waiting for the next London or New York session is not an implementation blocker.

Waiting for a genuine qualifying event is not an implementation blocker.

Register such requirements as PENDING_SCHEDULED_VALIDATION and continue independent work.

Use only verified, supported persistent scheduling mechanisms.

If an indispensable external permission or physical action is required, provide exact instructions and continue independent tasks.

Never bypass security or authorization controls.

---

# PROGRESS AND COMPLETION CONTRACT

Track separately:

- Implementation completion.
- Automated test completion.
- Integration completion.
- Genuine production certification.

Calculate percentages from explicit acceptance criteria, not estimated effort.

Do not count:

- Prepared scripts as registered scheduled tasks.
- Written code as active deployed code.
- Mocked tests as genuine live verification.
- Historical replay as production execution.
- Manual recovery as timely scheduled publication.
- Created chart files as verified Notion rendering.
- Unsent alerts as confirmed delivery.

A sub-specification is complete only when its mandatory acceptance criteria are supported by evidence.

The master objective is complete only when all mandatory sub-specifications are production verified.

---

# FINAL DELIVERABLES

Deliver:

- Complete MASTER_SPEC.
- All completed sub-specifications.
- Acceptance matrix.
- Final architecture documentation.
- Verified test results.
- Production evidence index.
- Active server revision.
- GitHub commit references.
- Snapshot URLs.
- Notion research library URL.
- Real chart examples.
- Persistent monitor evidence.
- Notification evidence.
- Recovery and restart evidence.
- Known limitations, if any.

Keep all progress and decisions in the existing technical log and specification files.

Do not send routine progress messages unless user intervention is indispensable.

When every mandatory criterion is genuinely satisfied, send one final notification in Spanish:

**OBJETIVO COMPLETADO — ICT 3.0 SISTEMA AUTÓNOMO DE INTELIGENCIA Y ESTUDIO DE MERCADO, VERIFICADO AL 100%.**

If any required criterion remains unresolved, do not declare completion.

Begin by auditing the actual current implementation, creating the canonical specification structure, reconciling previous objectives and executing the first unresolved dependency.

Continue autonomously until all actionable work and required production certification are complete.
