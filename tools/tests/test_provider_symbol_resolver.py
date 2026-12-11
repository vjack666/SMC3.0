"""Offline safety checks for onboarding symbols from a new provider."""
from copy import deepcopy

from tools.provider_preflight import build_preflight
from tools.provider_symbol_resolver import resolve_symbol


CONTRACT = {
    "instrument_type": "FX_SPOT",
    "underlying": "Euro vs US Dollar",
    "quote_currency": "USD",
    "contract_size": 100000.0,
    "price_basis": "bid",
}
FIELDS = list(CONTRACT)


def _registry():
    return {
        "schema": "ict3-provider-symbol-registry/1",
        "registry_version": "test-1",
        "instruments": {
            "EURUSD": {"known_aliases": ["EURUSD"], "search_phrases": ["euro dollar"]}
        },
        "bindings": [{
            "provider": "Broker-X",
            "server": "Broker-X-Demo",
            "instrument_id": "EURUSD",
            "symbol": "EURUSD.r",
            "review_status": "APPROVED",
            "contract": deepcopy(CONTRACT),
            "verified_fields": FIELDS,
        }],
    }


def _symbol(name="EURUSD.r", contract=None):
    return {"name": name, "description": "EURUSD spot", "contract": deepcopy(contract or CONTRACT)}


def _inventory(*, provider="Broker-X", server="Broker-X-Demo", symbols=None):
    return {
        "schema": "ict3-provider-inventory/1",
        "provider": provider,
        "server": server,
        "adapter": "fixture-adapter/1",
        "observed_at_utc": "2026-12-11T00:00:00Z",
        "symbols": list(symbols if symbols is not None else [_symbol()]),
    }


def test_reviewed_binding_allows_only_exact_provider_server_and_contract():
    result = resolve_symbol(registry=_registry(), provider="Broker-X", server="Broker-X-Demo",
                           instrument_id="EURUSD", discovered=[_symbol()])
    assert result["status"] == "RESOLVED"
    assert result["download_allowed"] is True
    assert result["symbol"] == "EURUSD.r"


def test_new_symbol_name_is_suggested_but_never_auto_approved():
    result = resolve_symbol(registry=_registry(), provider="Broker-X", server="Broker-X-Demo",
                           instrument_id="EURUSD", discovered=[_symbol("EURUSDm")])
    assert result["status"] == "CANDIDATES_REQUIRE_REVIEW"
    assert result["download_allowed"] is False
    assert any(item["name"] == "EURUSDm" for item in result["candidates"])


def test_same_name_at_new_server_does_not_reuse_old_binding():
    result = resolve_symbol(registry=_registry(), provider="Broker-X", server="Broker-Y-Demo",
                           instrument_id="EURUSD", discovered=[_symbol()])
    assert result["status"] == "CANDIDATES_REQUIRE_REVIEW"
    assert result["download_allowed"] is False


def test_contract_change_blocks_even_when_symbol_name_is_unchanged():
    changed = deepcopy(CONTRACT)
    changed["contract_size"] = 10.0
    result = resolve_symbol(registry=_registry(), provider="Broker-X", server="Broker-X-Demo",
                           instrument_id="EURUSD", discovered=[_symbol(contract=changed)])
    assert result["status"] == "CONTRACT_MISMATCH"
    assert result["download_allowed"] is False


def test_incomplete_contract_proof_blocks_binding():
    registry = _registry()
    registry["bindings"][0]["verified_fields"] = FIELDS[:-1]
    result = resolve_symbol(registry=registry, provider="Broker-X", server="Broker-X-Demo",
                           instrument_id="EURUSD", discovered=[_symbol()])
    assert result["status"] == "INCOMPLETE_CONTRACT_PROOF"
    assert result["download_allowed"] is False


def test_ambiguous_bindings_fail_closed():
    registry = _registry()
    registry["bindings"].append(deepcopy(registry["bindings"][0]))
    result = resolve_symbol(registry=registry, provider="Broker-X", server="Broker-X-Demo",
                           instrument_id="EURUSD", discovered=[_symbol()])
    assert result["status"] == "AMBIGUOUS_BINDING"
    assert result["download_allowed"] is False


def test_provider_neutral_preflight_still_blocks_unregistered_provider():
    inventory = _inventory(provider="NewFeed", server="NewFeed-Endpoint")
    result = build_preflight(_registry(), inventory, b"fixture-inventory")
    assert result["provider"] == "NewFeed"
    assert result["status"] == "BLOCKED_REVIEW"
    assert result["download_allowed"] is False
    assert result["counts"]["resolved"] == 0


def test_duplicate_discovered_names_are_rejected_before_resolution():
    inventory = _inventory(symbols=[_symbol(), _symbol()])
    try:
        build_preflight(_registry(), inventory, b"duplicate-inventory")
    except ValueError as exc:
        assert "unique" in str(exc)
    else:
        raise AssertionError("duplicate provider symbols must be rejected")
