# SUB-SPEC 03 — AUTONOMOUS MARKET DISCOVERY

## Objective

Discover qualifying ICT setups across the complete supported instrument universe.

## Tasks

- Retrieve the current instrument universe dynamically. Resolve each canonical instrument within the bound MT5 account using an exact broker symbol or an unambiguous equivalent supported by its metadata.
- Remove hard-coded watchlist dependencies.
- Consume the complete engine event feed.
- Separate dashboard rankings from discovery logic.
- Evaluate every available instrument on supported closed-M15 cycles.
- Verify why some instruments were previously excluded from intraday recomputation.
- Include all supported instruments without artificially forcing unsupported ones.
- Handle unavailable or ambiguous broker instruments explicitly, including missing candles or quotes after resolution.
- Admit only accepted M15 breaks with linked causal POIs.
- Reject invalidated, expired and noncausal events.
- Enforce actual session identity and validity windows.
- Record reasons for admission and rejection.

## Acceptance criteria

The watchlist is an output, never an input.

No hard-coded symbols or event IDs.

An empty watchlist is acceptable when no valid event qualifies.

The complete current supported catalog must be evaluated or explicitly accounted for.

---

## Audit record

- **Owner:** B
- **Dependencies:** 02
- **Status:** IN_PROGRESS; no overall certification claimed.
- **Existing implementation and verified capabilities:** EVT-01 reuses the 33-instrument ICT catalog. The native scoped demo adapter returned successive M15 rows and fresh ticks for 31 instruments in a read-only sample, including GER30 → DE40, NDX100 → USTEC and SPX500 → US500. Ambiguous aliases are rejected.
- **Missing functionality:** the demo has no verified matches for UKOUSD and USOUSD. Full closed-M15 discovery and lifecycle acceptance on the running scoped service remain pending.

Broker-change note: resolve canonical oil symbols against the active MT5 catalog on each verified account connection. Accept only one non-expiring oil contract whose description identifies Brent crude for UKOUSD or WTI crude for USOUSD. Exclude stocks, funds, exchange traded products and futures. Revalidate the broker name, contract metadata, closed OHLC and clock before using a replacement. The current demo has no qualifying match, so both remain unavailable. Do not carry a mapping or checkpoint into another account or broker.
- **Automated tests:** record executed suites, outcomes and mandatory skips in [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md).
- **Production verification:** record the dated live run and artifact separately from tests and isolated replay.

