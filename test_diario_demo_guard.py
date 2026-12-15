"""The server must fail closed unless the configured account is an authorized DEMO."""
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import diario


@pytest.fixture
def settings():
    return {"login": 123456, "server": "Example-Demo"}


def test_verify_account_accepts_matching_demo_account(settings):
    account = SimpleNamespace(login=123456, server="Example-Demo",
                              trade_mode=diario.mt5.ACCOUNT_TRADE_MODE_DEMO)
    with patch.object(diario.mt5, "terminal_info", return_value=SimpleNamespace(connected=True)), \
         patch.object(diario.mt5, "account_info", return_value=account):
        assert diario.verify_account(settings) is account


@pytest.mark.parametrize("trade_mode", [
    diario.mt5.ACCOUNT_TRADE_MODE_CONTEST,
    diario.mt5.ACCOUNT_TRADE_MODE_REAL,
    None,
])
def test_verify_account_rejects_non_demo_or_unknown_mode(settings, trade_mode):
    account = SimpleNamespace(login=123456, server="Example-Demo", trade_mode=trade_mode)
    with patch.object(diario.mt5, "terminal_info", return_value=SimpleNamespace(connected=True)), \
         patch.object(diario.mt5, "account_info", return_value=account):
        with pytest.raises(RuntimeError, match="solo permite lecturas desde la cuenta DEMO"):
            diario.verify_account(settings)


def test_verify_account_rejects_demo_on_unconfigured_identity(settings):
    account = SimpleNamespace(login=123456, server="Other-Demo",
                              trade_mode=diario.mt5.ACCOUNT_TRADE_MODE_DEMO)
    with patch.object(diario.mt5, "terminal_info", return_value=SimpleNamespace(connected=True)), \
         patch.object(diario.mt5, "account_info", return_value=account):
        with pytest.raises(RuntimeError, match="no coincide"):
            diario.verify_account(settings)
