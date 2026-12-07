# SUB-SPEC 07 — KNOWLEDGE GRAPH INTEGRATION

## Objective

Integrate the existing graph as an evidence-linked memory layer.

## Tasks

- Audit the existing graph schema and active endpoints.
- Verify instrument, timeframe, POI and event relationships.
- Link structural events to supporting candles.
- Link POIs to their creation and lifecycle evidence.
- Link accepted breaks to causal POIs.
- Link retests and confirmations to original events.
- Preserve historical relationships.
- Track invalidation and expiry.
- Prevent contradictory directional relationships.
- Detect duplicate and orphan nodes.
- Preserve graph consistency after restart.
- Link selected reports to their underlying evidence with the feed scope, canonical instrument, broker symbol if available and causal cutoff. Keep graph relationships from different feeds distinct and omit private account identifiers.

## Acceptance criteria

The graph must support traceable reasoning and historical retrieval.

It must never override verified MT5 evidence or canonical ICT rules.

---

## Audit record

- **Owner:** B
- **Dependencies:** 02,04,05
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** SYS-02 traces the existing canonical rules and exposes the observation-only contract. The graph does not select the account or retrieve candle history.
- **Missing functionality:** verify joins from graph relationships to published demo evidence and ensure identical instrument/event IDs from different feeds retain separate provenance.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

