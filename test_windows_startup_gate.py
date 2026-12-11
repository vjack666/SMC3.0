import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


@pytest.mark.skipif(os.name != "nt", reason="requires Windows PowerShell and pythonw.exe")
def test_startup_gate_runs_isolated_supervisor_entry(tmp_path):
    root = tmp_path
    tools = root / "tools"
    scripts = root / ".venv" / "Scripts"
    tools.mkdir()
    scripts.mkdir(parents=True)

    pythonw = Path(sys.executable).with_name("pythonw.exe")
    assert pythonw.is_file()
    shutil.copy2(pythonw, scripts / "pythonw.exe")
    (root / ".venv" / "pyvenv.cfg").write_text(
        f"home = {sys.base_prefix}\n"
        "include-system-site-packages = false\n"
        f"version = {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}\n",
        encoding="utf-8",
    )

    marker = root / "gate-ran.marker"
    (tools / "run_ict3_supervisor.py").write_text(
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('ran', encoding='utf-8')\n",
        encoding="utf-8",
    )
    source_gate = Path(__file__).resolve().parent / "tools" / "ict3_windows_startup_gate.ps1"
    gate = tools / "ict3_windows_startup_gate.ps1"
    shutil.copy2(source_gate, gate)

    result = subprocess.run(
        [
            "powershell.exe", "-NoProfile", "-NonInteractive",
            "-ExecutionPolicy", "RemoteSigned", "-File", str(gate),
            "-Mode", "Supervisor", "-At", "2026-12-09T17:00:00Z",
        ],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert marker.read_text(encoding="utf-8") == "ran"
