"""Fail closed; enabling requires an implementation that verifies provenance."""

BLOCKED = (
    "London capture and publication are disabled: approved account identity "
    "and date-specific broker-clock provenance have not been established. "
    "A verified capture and publication implementation is required to enable them."
)


def require_verified_publication():
    raise RuntimeError(BLOCKED)
