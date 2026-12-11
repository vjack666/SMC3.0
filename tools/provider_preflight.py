"""Build a fail-closed symbol onboarding report from any provider inventory."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from tools.provider_symbol_resolver import load_registry, resolve_many


def build_preflight(registry: dict, inventory: dict, inventory_bytes: bytes) -> dict:
    if inventory.get("schema") != "ict3-provider-inventory/1":
        raise ValueError("unsupported provider inventory schema")
    provider, server = inventory.get("provider"), inventory.get("server")
    if not provider or not server:
        raise ValueError("provider and server identity are required")
    symbols = inventory.get("symbols")
    if not isinstance(symbols, list):
        raise ValueError("symbols must be a list")
    names = [item.get("name") for item in symbols]
    if any(not name for name in names) or len(names) != len(set(names)):
        raise ValueError("symbol names must be present and unique")
    resolutions = resolve_many(registry, provider, server, symbols)
    ready = bool(resolutions) and all(x["download_allowed"] for x in resolutions.values())
    return {
        "schema": "ict3-provider-preflight/1",
        "provider": provider,
        "server": server,
        "adapter": inventory.get("adapter"),
        "observed_at_utc": inventory.get("observed_at_utc"),
        "registry_version": registry.get("registry_version"),
        "registry_sha256": hashlib.sha256(json.dumps(
            registry, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "inventory_sha256": hashlib.sha256(inventory_bytes).hexdigest(),
        "status": "READY_FOR_DOWNLOAD" if ready else "BLOCKED_REVIEW",
        "download_allowed": ready,
        "counts": {
            "instruments": len(resolutions),
            "resolved": sum(x["status"] == "RESOLVED" for x in resolutions.values()),
            "review_required": sum(not x["download_allowed"] for x in resolutions.values()),
        },
        "resolutions": resolutions,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    registry = load_registry(args.registry)
    inventory_bytes = args.inventory.read_bytes()
    inventory = json.loads(inventory_bytes.decode("utf-8-sig"))
    report = build_preflight(registry, inventory, inventory_bytes)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{report['status']}: {report['counts']['resolved']}/{report['counts']['instruments']} resolved")
    return 0 if report["download_allowed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
