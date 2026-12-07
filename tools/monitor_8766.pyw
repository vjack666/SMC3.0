"""Start the local, no-order dashboard from Windows Task Scheduler."""
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]


class TaskStream:
    """Console-less pythonw needs streams for HTTPServer and error logging."""

    def __init__(self, handler):
        self.logger = logging.getLogger("smc-task-console")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self.logger.addHandler(handler)

    def write(self, text):
        if text and text.strip():
            self.logger.info("%s", text.rstrip())
        return len(text)

    def flush(self):
        pass


if __name__ == "__main__":
    logs = ROOT / "data"
    logs.mkdir(exist_ok=True)
    handler = RotatingFileHandler(logs / "monitor-8766.log",
                                  maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    sys.stdout = sys.stderr = TaskStream(handler)
    sys.path.insert(0, str(ROOT))
    os.chdir(ROOT)
    sys.argv = [str(ROOT / "smc.py"), "serve"]
    runpy.run_path(sys.argv[0], run_name="__main__")
