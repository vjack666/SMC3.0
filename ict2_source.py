"""Locate the exact ICT 2.0 checkout used by ICT 3.0."""
import os
from pathlib import Path


REVISION = "f453bf2a9d35997cec774048a7ead25237399ac9"
_ROOT = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get("ICT3_ICT2_SOURCE", _ROOT / "motor_smc" / "fuentes" / "ict2")).expanduser().resolve()


def matches_revision(source=SOURCE):
    head = source / ".git" / "HEAD"
    return head.is_file() and head.read_text(encoding="utf-8").strip() == REVISION
