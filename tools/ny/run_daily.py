"""Generate one immutable New York historical recovery; publication is impossible."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

if __package__:
    from . import export_newyork
    from ..london import export_london
else:
    import export_newyork  # noqa: E402
    from tools.london import export_london  # noqa: E402


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.environ.get("ICT3_ROOT"))
    parser.add_argument("--historical-recovery", action="store_true")
    parser.add_argument("--no-publish", action="store_true")
    parser.add_argument("--date")
    parser.add_argument("--offset", type=int)
    return parser


def historical_recovery(args):
    if (not args.historical_recovery or not args.no_publish
            or not args.date or args.offset is None):
        raise SystemExit(
            "historical recovery requires --historical-recovery, --no-publish, "
            "explicit --date and explicit --offset")
    if not args.repo:
        raise SystemExit("--repo or ICT3_ROOT is required")
    repo = Path(args.repo).resolve()
    if not (repo / ".git").is_file() and not (repo / ".git").is_dir():
        raise SystemExit("invalid repository root: " + str(repo))
    if not 0 <= args.offset <= 21600:
        raise SystemExit("broker offset is outside the plausible range")

    session = export_newyork.resolve_session(args.date)
    engine = export_london.load_local_recovery_engine(str(repo))
    if len(engine.MT5_SYMBOLS) != 33:
        raise RuntimeError("New York recovery requires the complete 33-symbol catalog")
    attempt = "local_recovery_" + uuid4().hex
    bundle = export_newyork.recover(
        engine, repo, session, args.offset, attempt)
    if bundle["validation"]["status"] != "PARTIAL":
        raise RuntimeError("recovery did not produce the expected two-symbol PARTIAL report")
    export_london.write_bundle(bundle, allowed_statuses=("PARTIAL",))
    print("LOCAL_HISTORICAL_RECOVERY", str(bundle["out_dir"]))
    print("RESULT", "PARTIAL", "symbols_exported",
          len(bundle["manifest"]["symbols_exported"]), "symbols_unavailable",
          len(bundle["manifest"]["symbols_unavailable"]))
    return 0


def main(argv=None):
    return historical_recovery(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
