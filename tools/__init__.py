"""Project tools plus compatibility access to the pinned ICT2 tool modules."""

from pathlib import Path


_ICT2_TOOLS = Path(__file__).resolve().parents[1] / "motor_smc" / "fuentes" / "ict2" / "tools"
if _ICT2_TOOLS.is_dir():
    __path__.append(str(_ICT2_TOOLS))

