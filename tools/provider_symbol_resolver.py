"""Fail-closed symbol resolver for broker/provider onboarding.

Names produce suggestions only. A download is authorized only by a reviewed,
provider/server-specific mapping whose contract fingerprint matches exactly.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


REQUIRED_CONTRACT_FIELDS = ("instrument_type", "underlying", "quote_currency",
                            "contract_size", "price_basis")


def name_key(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def load_registry(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "ict3-provider-symbol-registry/1":
        raise ValueError("unsupported registry schema")
    return data


def _suggest_candidates(instrument: dict[str, Any], discovered: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Suggest plausible suffix/prefix aliases without authorizing any of them."""
    names = {name_key(instrument.get("instrument_id", ""))}
    names.update(name_key(x) for x in instrument.get("known_aliases", []))
    names.discard("")
    terms = [tuple(name_key(x) for x in phrase.split() if name_key(x))
             for phrase in instrument.get("search_phrases", [])]
    candidates = []
    for symbol in discovered:
        name = symbol.get("name", "")
        description = symbol.get("description", "")
        normalized_name, normalized_description = name_key(name), name_key(description)
        reasons = []
        if normalized_name in names or normalized_description in names:
            reasons.append("exact_alias_text")
        if any(len(alias) >= 4 and (normalized_name.startswith(alias)
                                    or normalized_name.endswith(alias))
               for alias in names):
            reasons.append("possible_broker_suffix_or_prefix")
        combined = normalized_name + normalized_description
        for phrase_terms in terms:
            if phrase_terms and all(term in combined for term in phrase_terms):
                reasons.append("description_terms:" + "+".join(phrase_terms))
        if reasons:
            candidates.append({"name": name, "description": description,
                               "reasons": sorted(set(reasons))})
    candidates.sort(key=lambda item: (item["name"], item["description"]))
    return candidates


def resolve_symbol(*, registry: dict[str, Any], provider: str, server: str,
                   instrument_id: str, discovered: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a reviewed binding or a non-authorizing suggestion list."""
    instrument = registry.get("instruments", {}).get(instrument_id)
    if not instrument:
        return {"status": "UNKNOWN_INSTRUMENT", "download_allowed": False, "candidates": []}
    bindings = [b for b in registry.get("bindings", [])
                if b.get("provider") == provider and b.get("server") == server
                and b.get("instrument_id") == instrument_id]
    if len(bindings) > 1:
        return {"status": "AMBIGUOUS_BINDING", "download_allowed": False, "candidates": []}
    if bindings:
        binding = bindings[0]
        if binding.get("review_status") != "APPROVED":
            return {"status": "REVIEW_REQUIRED", "download_allowed": False, "candidates": []}
        symbol = binding.get("symbol")
        found = [s for s in discovered if s.get("name") == symbol]
        if len(found) != 1:
            suggestion_instrument = {**instrument, "instrument_id": instrument_id}
            candidates = _suggest_candidates(suggestion_instrument, discovered)
            status = ("CANDIDATES_REQUIRE_REVIEW"
                      if not found and candidates else "MISSING_OR_DUPLICATE_SYMBOL")
            return {"status": status, "download_allowed": False,
                    "bound_symbol": symbol,
                    "candidates": candidates}
        expected = binding.get("contract", {})
        observed = found[0].get("contract", {})
        fields = binding.get("verified_fields", [])
        if any(field not in REQUIRED_CONTRACT_FIELDS for field in fields):
            return {"status": "INVALID_BINDING", "download_allowed": False, "candidates": []}
        if set(fields) != set(REQUIRED_CONTRACT_FIELDS):
            return {"status": "INCOMPLETE_CONTRACT_PROOF", "download_allowed": False, "candidates": []}
        if any(expected.get(field) is None or observed.get(field) != expected.get(field)
               for field in REQUIRED_CONTRACT_FIELDS):
            return {"status": "CONTRACT_MISMATCH", "download_allowed": False,
                    "candidates": [symbol]}
        return {"status": "RESOLVED", "download_allowed": True,
                "provider": provider, "server": server, "instrument_id": instrument_id,
                "symbol": symbol, "contract": observed}

    candidates = _suggest_candidates({**instrument, "instrument_id": instrument_id}, discovered)
    return {"status": "CANDIDATES_REQUIRE_REVIEW" if candidates else "NO_CANDIDATE",
            "download_allowed": False, "candidates": candidates}


def resolve_many(registry: dict[str, Any], provider: str, server: str,
                 discovered: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {key: resolve_symbol(registry=registry, provider=provider, server=server,
                                 instrument_id=key, discovered=discovered)
            for key in sorted(registry.get("instruments", {}))}
