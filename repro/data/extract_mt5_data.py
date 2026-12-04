import csv
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import MetaTrader5 as mt5

TERMINAL_EXE = r"C:\Program Files\MetaTrader 5\terminal64.exe"
BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR.parent / "data_extraction_report.md"
SYMBOLS = ("EURUSD", "GBPUSD")
TIMEFRAMES = (
    ("D1", mt5.TIMEFRAME_D1),
    ("H4", mt5.TIMEFRAME_H4),
    ("H1", mt5.TIMEFRAME_H1),
    ("M15", mt5.TIMEFRAME_M15),
    ("M5", mt5.TIMEFRAME_M5),
    ("M1", mt5.TIMEFRAME_M1),
)
HISTORY_START = datetime(2024, 12, 1, tzinfo=timezone.utc)
TARGET_START = datetime(2026, 11, 25, tzinfo=timezone.utc)
FIELDS = (
    "time_epoch_utc", "time_utc", "open", "high", "low", "close",
    "tick_volume", "spread", "real_volume", "symbol", "timeframe",
    "terminal_build", "terminal_version", "account_login_masked",
    "account_mode", "server", "source", "extracted_at_utc",
)


def mask_login(login):
    value = str(login)
    if len(value) <= 4:
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 4) + value[-2:]


def utc_text(epoch):
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    # Refuse to initialize unless the expected terminal process is already open.
    ps = (
        "$exe='" + TERMINAL_EXE + "'; "
        "$p=Get-CimInstance Win32_Process -Filter \"name='terminal64.exe'\" "
        "| Where-Object { $_.ExecutablePath -eq $exe }; "
        "if ($p) { 'present' } else { 'absent' }"
    )
    check = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", ps],
        capture_output=True, text=True, check=False,
    )
    if check.returncode != 0 or check.stdout.strip() != "present":
        raise RuntimeError("Expected already-running terminal process not found; refusing initialization.")

    if not mt5.initialize(path=TERMINAL_EXE):
        raise RuntimeError(f"MT5 API attach failed: {mt5.last_error()}")

    terminal = mt5.terminal_info()
    account = mt5.account_info()
    version = mt5.version()
    if terminal is None or account is None or not terminal.connected:
        raise RuntimeError(f"MT5 terminal/account not connected: {mt5.last_error()}")
    if os.path.normcase(terminal.path) != os.path.normcase(os.path.dirname(TERMINAL_EXE)):
        raise RuntimeError(f"Connected terminal path differs from expected terminal: {terminal.path}")

    history_end = datetime.now(timezone.utc)
    extracted_at = history_end.strftime("%Y-%m-%dT%H:%M:%SZ")
    build = int(terminal.build)
    terminal_version = f"{version[0]}.{version[1]} ({version[2]})"
    account_mode = "demo" if int(account.trade_mode) == 0 else "real/other"
    metadata = {
        "source": "MetaTrader 5 Python package connected to the already-running terminal; no third-party data provider",
        "package": "MetaTrader5",
        "package_version": mt5.__version__,
        "terminal_name": terminal.name,
        "terminal_executable": TERMINAL_EXE,
        "terminal_build": build,
        "terminal_version": terminal_version,
        "terminal_company": terminal.company,
        "terminal_connected": bool(terminal.connected),
        "terminal_maxbars": int(terminal.maxbars),
        "account_login_masked": mask_login(account.login),
        "account_mode": account_mode,
        "server": account.server,
        "history_start_requested_utc": HISTORY_START.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "target_start_utc": TARGET_START.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "history_end_utc": extracted_at,
        "time_semantics": "MT5 rate time is Unix epoch seconds in UTC; time_utc is its ISO-8601 rendering",
        "spread_semantics": "MT5 bar spread integer as provided by terminal (points)",
        "no_account_switch_or_trade_operations": True,
        "no_explicit_terminal_synchronization_requested": True,
    }

    results = []
    for symbol in SYMBOLS:
        info = mt5.symbol_info(symbol)
        if info is None:
            for label, _ in TIMEFRAMES:
                results.append({"symbol": symbol, "timeframe": label, "count": 0, "error": f"symbol_info unavailable: {mt5.last_error()}"})
            continue
        for label, timeframe in TIMEFRAMES:
            err = None
            if label == "M1":
                split = datetime(2025, 12, 1, tzinfo=timezone.utc)
                collected = {}
                for chunk_start, chunk_end in ((HISTORY_START, split), (split, history_end)):
                    chunk = mt5.copy_rates_range(symbol, timeframe, chunk_start, chunk_end)
                    if chunk is None:
                        err = str(mt5.last_error())
                        break
                    collected.update({int(rate["time"]): rate for rate in chunk})
                rates = [collected[key] for key in sorted(collected)] if err is None else None
            else:
                rates = mt5.copy_rates_range(symbol, timeframe, HISTORY_START, history_end)
                if rates is None:
                    err = str(mt5.last_error())
            rows = [] if rates is None else list(rates)
            filename = f"{symbol}_{label}_20241201_20261204_UTC.csv"
            path = BASE_DIR / filename
            first = last = None
            target_count = 0
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                for rate in rows:
                    epoch = int(rate["time"])
                    stamp = datetime.fromtimestamp(epoch, timezone.utc)
                    if stamp < HISTORY_START or stamp > history_end:
                        continue
                    iso = stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
                    if first is None:
                        first = iso
                    last = iso
                    if stamp >= TARGET_START:
                        target_count += 1
                    writer.writerow({
                        "time_epoch_utc": epoch,
                        "time_utc": iso,
                        "open": float(rate["open"]),
                        "high": float(rate["high"]),
                        "low": float(rate["low"]),
                        "close": float(rate["close"]),
                        "tick_volume": int(rate["tick_volume"]),
                        "spread": int(rate["spread"]),
                        "real_volume": int(rate["real_volume"]),
                        "symbol": symbol,
                        "timeframe": label,
                        "terminal_build": build,
                        "terminal_version": terminal_version,
                        "account_login_masked": metadata["account_login_masked"],
                        "account_mode": account_mode,
                        "server": account.server,
                        "source": "MT5 terminal API",
                        "extracted_at_utc": extracted_at,
                    })
            results.append({
                "symbol": symbol, "timeframe": label, "file": filename,
                "count": sum(1 for _ in rows) if rows else 0,
                "exported_first_utc": first, "exported_last_utc": last,
                "target_window_count": target_count, "error": err,
                "digits": int(info.digits), "point": float(info.point),
            })

    manifest = {"metadata": metadata, "series": results}
    (BASE_DIR / "extraction_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lines = [
        "# MT5 data extraction report", "",
        f"- Extraction time (UTC): `{extracted_at}`",
        f"- Source: MetaTrader 5 Python package `{mt5.__version__}` attached to the already-running terminal; no alternate provider used.",
        f"- Terminal: `{terminal.name}`, build `{build}` (version `{terminal_version}`), `{TERMINAL_EXE}`.",
        f"- Connected account: `{metadata['account_login_masked']}`; mode: **{account_mode}**; server: `{account.server}`.",
        "- Requested symbols/timeframes: EURUSD and GBPUSD; D1, H4, H1, M15, M5, M1.",
        f"- Requested history: `{metadata['history_start_requested_utc']}` through extraction time; focal period from `{metadata['target_start_utc']}` through extraction time.",
        "- `time_epoch_utc` is Unix epoch seconds (UTC). `spread` is the integer reported per MT5 bar (points); volumes are passed through as MT5 values.",
        "- No account change, order/operation, terminal close/restart, explicit terminal synchronization, or third-party data source was used. The script refuses to attach unless the expected terminal process is already running.",
        "- Account identifiers are masked; personal account fields and balances are not exported.",
        "", "## Exported series", "",
        "| Symbol | TF | Rows | Earliest UTC | Latest UTC | Bars since 2026-11-25 UTC | File | Result |",
        "|---|---:|---:|---|---|---:|---|---|",
    ]
    for item in results:
        lines.append(
            f"| {item['symbol']} | {item['timeframe']} | {item.get('count', 0)} | "
            f"{item.get('exported_first_utc') or '—'} | {item.get('exported_last_utc') or '—'} | "
            f"{item.get('target_window_count', 0)} | `data/{item.get('file', '')}` | "
            f"{item.get('error') or 'OK'} |"
        )
    lines.extend([
        "", "## Limits and notes", "",
        "These are the bars returned by the connected terminal for the requested interval, bounded by its reported Max bars setting. Empty or shorter series indicate that the terminal did not return that requested history; no substitute source was used. MT5 history is broker/terminal-provided and not independently authenticated.",
        "", "Re-run from the project venv while this same terminal is already running: `SMC3.0\\.venv\\Scripts\\python.exe auditorias\\run_reproducible\\data\\extract_mt5_data.py`.",
    ])
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(REPORT_PATH), "manifest": str(BASE_DIR / 'extraction_manifest.json'), "series": results}, indent=2))


if __name__ == "__main__":
    main()


