"""Explicit account/feed isolation for the local observation-only runtime."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import os

STATE_SCOPE = "account-v1"
MONITOR_SETTINGS_FILE = "cuenta-monitor.json"
TRADE_MODES = {"REAL": "ACCOUNT_TRADE_MODE_REAL", "DEMO": "ACCOUNT_TRADE_MODE_DEMO"}


def require_trade_mode(settings, api, account):
    selected = settings.get("trade_mode")
    if selected not in TRADE_MODES:
        raise ValueError("Falta elegir un modo MT5 explicito: REAL o DEMO.")
    if account.trade_mode != getattr(api, TRADE_MODES[selected]):
        raise RuntimeError(f"La cuenta activa en este terminal no esta en modo {selected}.")


@dataclass(frozen=True)
class AccountState:
    journal: Path
    monitor: Path
    opening_notices: Path
    motor_notices: Path
    chart_notes: Path


def account_state(data, settings):
    mode = settings.get("state_scope")
    if mode is None:
        return None
    if mode != STATE_SCOPE:
        raise ValueError("Ambito MT5 de persistencia no reconocido.")
    if settings.get("trade_mode") not in TRADE_MODES:
        raise ValueError("Falta elegir un modo MT5 explicito: REAL o DEMO.")
    terminal = Path(settings["terminal"]).resolve(strict=False)
    if type(settings["login"]) is not int or settings["login"] <= 0 or not settings["server"]:
        raise ValueError("Identidad MT5 incompleta.")
    payload = (STATE_SCOPE, settings["trade_mode"], os.path.normcase(str(terminal)), settings["server"], settings["login"])
    key = sha256(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    root = Path(data) / "by-account" / key
    return AccountState(root / "diario.json", root / "ict3-monitor-state.json",
                        root / "avisos-apertura.json", root / "avisos-motor.json",
                        root / "marcajes.json")


def prepare_selected_settings(previous, api, trade_mode):
    """Read the already-active terminal without requesting a login or changing state."""
    if trade_mode not in TRADE_MODES:
        raise ValueError("Falta elegir un modo MT5 explicito: REAL o DEMO.")
    path = Path(previous["terminal"]).resolve(strict=True)
    if not path.is_file():
        raise RuntimeError("No se reconoce el ejecutable MT5 configurado.")
    if not api.initialize(str(path), timeout=5000):
        raise RuntimeError("No se pudo consultar el terminal MT5 configurado.")
    try:
        terminal, account = api.terminal_info(), api.account_info()
        if terminal is None or not terminal.connected or account is None:
            raise RuntimeError("MT5 no tiene una cuenta activa conectada.")
        if not os.path.samefile(Path(terminal.path), path.parent):
            raise RuntimeError("El terminal MT5 conectado no coincide con la instalacion configurada.")
        require_trade_mode({"trade_mode": trade_mode}, api, account)
        candidate = {"login": account.login, "server": account.server, "terminal": str(path),
                     "state_scope": STATE_SCOPE, "trade_mode": trade_mode}
        account_state(path.parent, candidate)  # Validate the identity; do not create any path.
        confirmed_terminal, confirmed = api.terminal_info(), api.account_info()
        if confirmed_terminal is None or not confirmed_terminal.connected or confirmed is None:
            raise RuntimeError("MT5 se desconecto durante la comprobacion de la cuenta.")
        if not os.path.samefile(Path(confirmed_terminal.path), path.parent):
            raise RuntimeError("La instalacion del terminal MT5 cambio durante la comprobacion.")
        if (confirmed.login, confirmed.server, confirmed.trade_mode) != (
            account.login, account.server, account.trade_mode
        ):
            raise RuntimeError("La identidad activa MT5 cambio durante la comprobacion.")
        return candidate
    finally:
        api.shutdown()
