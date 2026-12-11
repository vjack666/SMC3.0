"""Read-only MetaTrader 5 adapter for the provider-neutral inventory schema."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def build_inventory(mt5_api: Any, *, expected_server: str | None = None) -> dict:
    account = mt5_api.account_info()
    terminal = mt5_api.terminal_info()
    if not account or not terminal:
        raise RuntimeError("MT5 account/terminal information unavailable")
    observed_server = getattr(account, "server", None)
    if not observed_server:
        raise RuntimeError("MT5 did not report a server identity")
    if expected_server is not None and observed_server != expected_server:
        raise RuntimeError(f"unexpected MT5 server: {getattr(account, 'server', None)!r}")
    demo_mode = getattr(mt5_api, "ACCOUNT_TRADE_MODE_DEMO", None)
    if demo_mode is None or getattr(account, "trade_mode", None) != demo_mode:
        raise RuntimeError("inventory adapter requires the configured DEMO mode")

    symbols = []
    for item in mt5_api.symbols_get() or ():
        info = mt5_api.symbol_info(item.name)
        if info is None:
            continue
        chart_mode = int(getattr(info, "chart_mode", -1))
        bid_mode = int(getattr(mt5_api, "SYMBOL_CHART_MODE_BID", 0))
        last_mode = int(getattr(mt5_api, "SYMBOL_CHART_MODE_LAST", 1))
        price_basis = "bid" if chart_mode == bid_mode else "last" if chart_mode == last_mode else None
        path = getattr(info, "path", "") or ""
        root = path.split("\\", 1)[0].lower()
        instrument_type = ("FX_SPOT" if root == "forex" else
                           "INDEX_CFD" if root in {"index", "indexes"} else
                           "CFD" if root in {"metals", "commodities", "energies"} else None)
        symbols.append({
            "name": info.name,
            "description": getattr(info, "description", "") or "",
            "contract": {
                "instrument_type": instrument_type,
                "underlying": getattr(info, "description", "") or info.name,
                "quote_currency": getattr(info, "currency_profit", "") or None,
                "contract_size": float(getattr(info, "trade_contract_size", 0)),
                "price_basis": price_basis,
            },
            "metadata": {
                "digits": int(getattr(info, "digits", 0)),
                "tick_size": float(getattr(info, "trade_tick_size", 0)),
                "path": path,
            },
        })
    return {
        "schema": "ict3-provider-inventory/1",
        "provider": "MT5",
        "server": observed_server,
        "account_mode": "DEMO",
        "adapter": "mt5_inventory_adapter.py",
        "terminal_version": list(mt5_api.version()),
        "terminal_build": getattr(terminal, "build", None),
        "observed_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "symbols": symbols,
    }
