"""The scheduled runner may use reviewed code with an external account file."""

import json

import diario


def test_account_config_path_can_be_injected_without_copying_credentials(tmp_path, monkeypatch):
    account_file = tmp_path / "operator" / "cuenta.json"
    account_file.parent.mkdir()
    expected = {"login": 123456, "server": "MetaQuotes-Demo", "terminal": "terminal64.exe"}
    account_file.write_text(json.dumps(expected), encoding="utf-8")
    monkeypatch.setenv("ICT3_ACCOUNT_CONFIG", str(account_file))

    assert diario.config() == expected
