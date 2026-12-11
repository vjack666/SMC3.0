"""Read-only MT5 adapter for the pinned ICT 2.0 market engine."""
from bisect import bisect_right
from datetime import datetime, timezone
from functools import lru_cache
import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import math
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path, PurePosixPath

import MetaTrader5 as mt5
import pandas as pd

from diario import ROOT, FRAMES, checked, connection, mt5_time, workspace_key
from ict22 import book22_setups
from ict3_link import link_breaks
from motor_smc.instrumentos import MT5_SYMBOLS, resolve_mt5_symbol

REVISION = "f453bf2a9d35997cec774048a7ead25237399ac9"
SOURCE = ROOT / "motor_smc" / "fuentes" / "ict2"
ENGINE_MANIFEST_SHA256 = "5123c53da6452a04939d25d818f7cab00bee0b0266fc9100fa1dffe5683b9a2a"
# Keep identity metadata in the parent repository, outside the ignored ICT2 checkout.
ENGINE_METADATA = SOURCE.parent / "ict2_integrity"
ENGINE_IDENTITY_MODE_ENV = "ICT2_ENGINE_IDENTITY_MODE"
SYMBOL = "EURUSD"
EURUSD_DIGITS = 5
PROFILE = ("D1", "H4", "H1", "M15")
SECONDS = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900, "M5": 300, "M1": 60}
# Fixed warm-up for comparisons at the same market cutoff.
BAR_COUNT = 550
MIN_HISTORY = 40
_ENGINE_IMPORT_LOCK = threading.RLock()
_ICT2_IMPORT_ROOTS = ("detectors", "engine", "tools")


class _VerifiedICT2SourceLoader(importlib.abc.Loader):
    def __init__(self, source, path, expected_size, expected_sha256):
        self.source = source
        self.path = path
        self.expected_size = expected_size
        self.expected_sha256 = expected_sha256

    def exec_module(self, module):
        if _path_has_symlink(self.path, self.source) or not _path_is_within(
            self.path, self.source
        ):
            raise RuntimeError("ICT 2.0 module path escaped its pinned source.")
        try:
            source_bytes = _normalize_lf_bytes(self.path.read_bytes())
        except OSError as exc:
            raise RuntimeError(f"ICT 2.0 module source is unavailable: {self.path.name}") from exc
        if (len(source_bytes) != self.expected_size
                or hashlib.sha256(source_bytes).hexdigest() != self.expected_sha256):
            raise RuntimeError(f"ICT 2.0 module changed after integrity verification: {self.path.name}")
        code = compile(source_bytes, str(self.path), "exec", dont_inherit=True)
        module.__file__ = str(self.path)
        module.__cached__ = None
        exec(code, module.__dict__)


class _VerifiedICT2Finder(importlib.abc.MetaPathFinder):
    def __init__(self, source, expected_files):
        self.source = source
        self.expected_files = dict(expected_files)

    def find_spec(self, fullname, path=None, target=None):
        parts = fullname.split(".")
        package = parts[0]
        if package not in _ICT2_IMPORT_ROOTS:
            return None
        if fullname == "tools":
            return None
        if not all(part.isidentifier() for part in parts):
            raise ModuleNotFoundError(f"Invalid ICT 2.0 module name: {fullname}")

        base = self.source.joinpath(*parts)
        package_init = base / "__init__.py"
        module_file = base.with_suffix(".py")
        if package_init.is_file():
            path = package_init
            is_package = True
        elif module_file.is_file():
            path = module_file
            is_package = False
        elif base.is_dir():
            if _path_has_symlink(base, self.source):
                raise RuntimeError(f"ICT 2.0 package path contains a symbolic link: {fullname}")
            if not _path_is_within(base, self.source):
                raise RuntimeError(f"ICT 2.0 package path escaped its pinned source: {fullname}")
            if _has_unverified_import_artifact(base, self.source):
                raise RuntimeError(f"ICT 2.0 package has an unverified import artifact: {fullname}")
            spec = importlib.machinery.ModuleSpec(fullname, loader=None, is_package=True)
            spec.submodule_search_locations = [str(base)]
            return spec
        elif _has_unverified_import_artifact(base, self.source):
            raise RuntimeError(f"ICT 2.0 module has an unverified import artifact: {fullname}")
        else:
            return None

        if _path_has_symlink(path, self.source) or not _path_is_within(path, self.source):
            raise RuntimeError(f"ICT 2.0 module path escaped its pinned source: {fullname}")
        relative = path.relative_to(self.source).as_posix()
        expected = self.expected_files.get(relative)
        if expected is None:
            raise RuntimeError(f"ICT 2.0 module is not covered by its integrity manifest: {relative}")
        loader = _VerifiedICT2SourceLoader(self.source, path, *expected)
        spec = importlib.util.spec_from_loader(fullname, loader, origin=str(path), is_package=is_package)
        if is_package:
            spec.submodule_search_locations = [str(path.parent)]
        return spec


@lru_cache(maxsize=1)
def engine():
    with _ENGINE_IMPORT_LOCK:
        expected_files = _verify_engine_identity(SOURCE, include_manifest=True)
        source = SOURCE.resolve()
        tools_source = source / "tools"
        _ensure_project_tools_bridge(source)
        _install_verified_importer(source, expected_files)
        _clear_ict2_modules(source, expected_files)

        modules = {
            name: _import_verified_module(name, root)
            for name, root in (
                ("engine.bos", source),
                ("engine.daily_motor", source),
                ("engine.ltf_canonical_feed", source),
                ("engine.plan", source),
                ("tools.displacement", tools_source),
            )
        }
        detect_market_structure = modules["engine.bos"].detect_market_structure
        build_daily_motor_snapshot = modules["engine.daily_motor"].build_daily_motor_snapshot
        build_ltf_canonical_feed = modules["engine.ltf_canonical_feed"].build_ltf_canonical_feed
        dealing_range_pd = modules["engine.plan"].dealing_range_pd
        detect_displacement = modules["tools.displacement"].detect_displacement
    return (detect_market_structure, build_daily_motor_snapshot, build_ltf_canonical_feed,
            dealing_range_pd, detect_displacement)


def _path_is_within(path, root):
    try:
        candidate = os.path.normcase(str(Path(path).resolve()))
        resolved_root = os.path.normcase(str(Path(root).resolve()))
        return os.path.commonpath((candidate, resolved_root)) == resolved_root
    except (OSError, ValueError):
        return False


def _path_has_symlink(path, root):
    try:
        relative = Path(path).relative_to(Path(root))
    except ValueError:
        return True
    candidate = Path(root)
    for part in relative.parts:
        candidate = candidate / part
        if candidate.is_symlink():
            return True
    return False


def _has_unverified_import_artifact(base, source):
    base = Path(base)
    if not _path_is_within(base, source):
        return False
    if not base.parent.is_dir():
        return False
    executable_suffixes = {".pyc", ".pyd", ".so", ".dll"}
    try:
        for candidate in base.parent.iterdir():
            stem = candidate.name.rsplit(".", 1)[0]
            if (candidate.is_file()
                    and candidate.suffix.casefold() in executable_suffixes
                    and (stem == base.name or stem.startswith(base.name + "."))):
                return True
    except OSError as exc:
        raise RuntimeError("Could not inspect ICT 2.0 module cache artifacts.") from exc
    module_cache = base.parent / "__pycache__"
    if module_cache.is_dir() and any(module_cache.glob(base.name + ".*.pyc")):
        return True
    if base.is_dir():
        if (base / "__init__.pyc").is_file():
            return True
        package_cache = base / "__pycache__"
        if package_cache.is_dir() and any(package_cache.glob("__init__.*.pyc")):
            return True
    return False


def _same_path(path, expected):
    try:
        return os.path.normcase(str(Path(path).resolve())) == os.path.normcase(
            str(Path(expected).resolve())
        )
    except (OSError, ValueError):
        return False


def _module_is_within_root(module, root):
    locations = []
    module_file = getattr(module, "__file__", None)
    if module_file:
        locations.append(module_file)
    spec = getattr(module, "__spec__", None)
    spec_origin = getattr(spec, "origin", None)
    if spec_origin and spec_origin not in ("built-in", "frozen"):
        locations.append(spec_origin)
    module_path = getattr(module, "__path__", None)
    if module_path is not None:
        locations.extend(module_path)
    return bool(locations) and all(_path_is_within(location, root) for location in locations)


def _module_is_from_verified_loader(module, root):
    if not _module_is_within_root(module, root):
        return False
    if getattr(module, "__file__", None) is None and getattr(module, "__path__", None) is not None:
        return True
    return isinstance(getattr(module, "__loader__", None), _VerifiedICT2SourceLoader)


def _is_project_tools_bridge(module, source):
    project_tools = source.parents[2] / "tools"
    expected_init = project_tools / "__init__.py"
    module_file = getattr(module, "__file__", None)
    if not module_file or not _same_path(module_file, expected_init):
        return False
    spec = getattr(module, "__spec__", None)
    spec_origin = getattr(spec, "origin", None)
    if spec_origin and not _same_path(spec_origin, expected_init):
        return False
    paths = tuple(getattr(module, "__path__", ()))
    allowed_paths = (project_tools, source / "tools")
    return (
        any(_same_path(path, source / "tools") for path in paths)
        and all(any(_same_path(path, allowed) for allowed in allowed_paths) for path in paths)
    )


def _ensure_project_tools_bridge(source):
    project_tools = source.parents[2] / "tools"
    expected_init = project_tools / "__init__.py"
    existing = sys.modules.get("tools")
    if existing is not None and _is_project_tools_bridge(existing, source):
        return existing
    if not expected_init.is_file() or expected_init.is_symlink():
        raise RuntimeError("The local project tools bridge is unavailable.")

    for name in tuple(sys.modules):
        if name == "tools" or name.startswith("tools."):
            sys.modules.pop(name, None)

    spec = importlib.util.spec_from_file_location(
        "tools",
        expected_init,
        submodule_search_locations=[str(project_tools)],
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("The local project tools bridge could not be loaded.")
    module = importlib.util.module_from_spec(spec)
    sys.modules["tools"] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        if sys.modules.get("tools") is module:
            sys.modules.pop("tools", None)
        raise
    if not _is_project_tools_bridge(module, source):
        sys.modules.pop("tools", None)
        raise RuntimeError("The local project tools bridge has an unexpected origin.")
    return module


def _install_verified_importer(source, expected_files):
    for index, finder in enumerate(sys.meta_path):
        if isinstance(finder, _VerifiedICT2Finder):
            if finder.source != source or finder.expected_files != expected_files:
                raise RuntimeError("A different ICT 2.0 verified importer is already active.")
            if index != 0:
                raise RuntimeError("The ICT 2.0 verified importer was shadowed in sys.meta_path.")
            return
    # Keep this narrow namespace finder installed so lazy ICT2 imports bypass pyc too.
    sys.meta_path.insert(0, _VerifiedICT2Finder(source, expected_files))


def _is_project_tools_module(module, name, source, expected_files):
    if not name.startswith("tools."):
        return False
    project_tools = source.parents[2] / "tools"
    if not _module_is_within_root(module, project_tools):
        return False

    relative_name = name.split(".", 1)[1].replace(".", "/")
    base = source / "tools" / relative_name
    if (f"tools/{relative_name}.py" in expected_files
            or f"tools/{relative_name}/__init__.py" in expected_files
            or base.is_dir()
            or base.with_suffix(".py").is_file()
            or (base / "__init__.py").is_file()
            or _has_unverified_import_artifact(base, source)):
        return False
    return True


def _clear_ict2_modules(source, expected_files):
    for package in ("detectors", "engine"):
        for name in tuple(sys.modules):
            if name == package or name.startswith(package + "."):
                sys.modules.pop(name, None)

    tools_module = sys.modules.get("tools")
    keep_project_bridge = tools_module is not None and _is_project_tools_bridge(
        tools_module, source
    )
    for name in tuple(sys.modules):
        if name == "tools":
            if not keep_project_bridge:
                sys.modules.pop(name, None)
        elif name.startswith("tools."):
            if not _is_project_tools_module(sys.modules[name], name, source, expected_files):
                sys.modules.pop(name, None)


def _import_verified_module(name, root):
    module = importlib.import_module(name)
    package_names = [".".join(name.split(".")[:index]) for index in range(1, name.count(".") + 1)]
    if not _module_is_from_verified_loader(module, root) or any(
        parent not in sys.modules
        or (
            not _module_is_from_verified_loader(sys.modules[parent], root)
            and not (
                parent == "tools"
                and _is_project_tools_bridge(sys.modules[parent], root.parent)
            )
        )
        for parent in package_names
    ):
        raise RuntimeError(f"ICT 2.0 module {name!r} is not loaded from the pinned source.")
    return module


def _normalize_lf_bytes(content):
    return content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def _verify_engine_checkout_revision(source):
    """Verify Git HEAD by default; allow manifest-only packages only by explicit opt-in."""
    mode = os.environ.get(ENGINE_IDENTITY_MODE_ENV, "git-checkout")
    git_metadata = source / ".git"
    has_git_metadata = git_metadata.exists() or git_metadata.is_symlink()

    if mode == "manifest-only-package":
        if has_git_metadata:
            raise RuntimeError("ICT 2.0 package mode is invalid when Git metadata is present.")
        return
    if mode != "git-checkout":
        raise RuntimeError("ICT 2.0 engine identity mode is invalid.")
    if not has_git_metadata or git_metadata.is_symlink():
        raise RuntimeError(
            "ICT 2.0 Git checkout metadata is missing; set "
            f"{ENGINE_IDENTITY_MODE_ENV}=manifest-only-package only for packaged deployments."
        )

    git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    try:
        git_root = subprocess.run(
            ["git", "-C", str(source), "rev-parse", "--show-toplevel"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            timeout=5, env=git_env,
        ).stdout.strip()
        revision = subprocess.run(
            ["git", "-C", str(source), "rev-parse", "--verify", "HEAD"],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            timeout=5, env=git_env,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError("ICT 2.0 Git checkout revision could not be verified.") from exc

    if Path(git_root).resolve() != source:
        raise RuntimeError("ICT 2.0 Git checkout root does not match the pinned source.")
    if revision != REVISION:
        raise RuntimeError("ICT 2.0 Git HEAD does not match the pinned revision.")


def _verify_engine_identity(source, *, include_manifest=False):
    source = source.resolve()
    _verify_engine_checkout_revision(source)
    marker = ENGINE_METADATA / "REVISION"
    manifest_path = ENGINE_METADATA / "integrity_manifest.json"
    try:
        if ENGINE_METADATA.is_symlink() or marker.is_symlink() or manifest_path.is_symlink():
            raise RuntimeError("ICT 2.0 integrity metadata must not contain symbolic links.")
        revision_marker = _normalize_lf_bytes(marker.read_bytes())
        manifest_bytes = _normalize_lf_bytes(manifest_path.read_bytes())
    except OSError as exc:
        raise RuntimeError("ICT 2.0 packaged identity files are missing.") from exc

    if revision_marker != f"{REVISION}\n".encode("ascii"):
        raise RuntimeError("ICT 2.0 revision marker does not match the pinned revision.")
    if hashlib.sha256(manifest_bytes).hexdigest() != ENGINE_MANIFEST_SHA256:
        raise RuntimeError("ICT 2.0 integrity manifest does not match its pinned SHA-256.")

    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("ICT 2.0 integrity manifest is invalid.") from exc
    if (manifest.get("schema_version") != 1
            or manifest.get("revision") != REVISION
            or manifest.get("hash_normalization") != "CRLF/CR to LF"):
        raise RuntimeError("ICT 2.0 integrity manifest identity is invalid.")

    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise RuntimeError("ICT 2.0 integrity manifest has no file inventory.")

    expected_paths = set()
    for entry in entries:
        relative = entry.get("path") if isinstance(entry, dict) else None
        path = PurePosixPath(relative) if isinstance(relative, str) else None
        if (path is None or path.is_absolute() or ".." in path.parts
                or "\\" in relative or relative in ("", "integrity_manifest.json")):
            raise RuntimeError("ICT 2.0 integrity manifest contains an invalid path.")
        if relative in expected_paths:
            raise RuntimeError("ICT 2.0 integrity manifest contains duplicate paths.")
        expected_paths.add(relative)
    if "REVISION" not in expected_paths:
        raise RuntimeError("ICT 2.0 integrity manifest does not cover its revision marker.")

    # REVISION is tracked in the parent repository beside the external checkout.
    actual_paths = set()
    for path in source.rglob("*"):
        relative = path.relative_to(source)
        if "__pycache__" in relative.parts or relative.suffix == ".pyc":
            continue
        if ".git" in relative.parts:
            continue
        if path.is_symlink():
            raise RuntimeError("ICT 2.0 package must not contain symbolic links.")
        if path.is_file():
            actual_paths.add(relative.as_posix())
    if actual_paths != expected_paths - {"REVISION"}:
        raise RuntimeError("ICT 2.0 package file inventory does not match its integrity manifest.")

    for entry in entries:
        relative = entry["path"]
        if relative == "REVISION":
            content = revision_marker
        else:
            path = source.joinpath(*PurePosixPath(relative).parts)
            content = _normalize_lf_bytes(path.read_bytes())
        if (len(content) != entry.get("size_bytes")
                or hashlib.sha256(content).hexdigest() != entry.get("sha256")):
            raise RuntimeError(f"ICT 2.0 packaged file failed integrity validation: {relative}")
    if include_manifest:
        return {
            entry["path"]: (entry["size_bytes"], entry["sha256"])
            for entry in entries
        }
    return REVISION


def read_bars(settings, symbol, timeframes):
    with connection(settings):
        broker_symbol = resolve_mt5_symbol(mt5, symbol)
        info = checked(mt5.symbol_info(broker_symbol) if broker_symbol else None,
                       f"símbolo {symbol}")
        rates = {
            tf: checked(mt5.copy_rates_from_pos(
                broker_symbol, FRAMES[tf], 0, BAR_COUNT + 1), f"velas {symbol} {tf}")
            for tf in timeframes
        }
    bars = {
        tf: tuple((int(row["time"]), *[float(row[k]) for k in ("open", "high", "low", "close")])
                  for row in rows)
        for tf, rows in rates.items()
    }
    spreads = tuple((int(row["time"]), int(row["spread"]) * info.point)
                    for row in rates["M15"][:-1]) if "M15" in rates else ()
    return info.digits, info.trade_tick_size or info.point, bars, spreads


def closed_frame(rows, tf, cutoff=None):
    # The MT5 position-zero bar is never sent to the engine. A successor
    # confirms that the previous bar is no longer the terminal's live bar.
    # Nominal maturity prevents a weekend gap from stretching Friday's bar.
    values = []
    for row, successor in zip(rows, rows[1:]):
        opened, o, h, low, c = row
        closed = min(opened + SECONDS[tf], successor[0])
        if cutoff is None or closed <= cutoff:
            values.append((opened, closed, o, h, low, c))
    frame = pd.DataFrame(values, columns=("opened", "closed", "open", "high", "low", "close"))
    frame["time"] = pd.to_datetime(frame["closed"], unit="s", utc=True)
    return frame


def timestamp(value):
    return int(value.timestamp()) if value is not None else None


def previous_daily(daily_rows, cutoff):
    sessions = [row for row in daily_rows if row[0] <= cutoff]
    return sessions[-2:] if len(sessions) >= 2 else None


def classify_range_bar(opened, high, low, close, previous, pdh, pdl, *, digits=EURUSD_DIGITS):
    """Book 22 event for a closed candle against two known range levels."""
    o, h, low, close, previous, pdh, pdl = (
        round(value, digits) for value in (opened, high, low, close, previous, pdh, pdl))

    def side(value):
        return "PDH" if value > pdh else "PDL" if value < pdl else None

    above, below = h > pdh, low < pdl
    close_side, previous_side, open_side = side(close), side(previous), side(o)
    level = "PDH" if above else "PDL" if below else None
    if above and below:
        kind, level = "both", None
    elif open_side and open_side != previous_side:
        kind, level = "gap", open_side
    elif close_side:
        if close_side == previous_side:
            return None
        kind, level = "break", close_side
    elif pdl < close < pdh and previous_side:
        kind, level = "late_return", previous_side
    elif level:
        kind = "sweep" if pdl < close < pdh else "boundary_close"
    elif h == pdh or low == pdl:
        kind, level = "touch", "PDH" if h == pdh else "PDL"
    else:
        return None
    return {"kind": kind, "level": level, "high": h, "low": low,
            "close": close, "close_side": close_side}


def daily_liquidity(daily_rows, m15, cutoff, *, digits=EURUSD_DIGITS):
    """Book 22. Use the previous broker D1 and classify closed M15 candles."""
    sessions = previous_daily(daily_rows, cutoff)
    if sessions is None:
        return None
    source, current = sessions
    opened, _, high, low, prior_close = source
    session = current[0]
    pdh, pdl, previous = (round(value, digits) for value in (high, low, prior_close))
    if pdh <= pdl:
        return None

    source_m15 = m15.loc[(m15["opened"] >= opened) & (m15["closed"] <= session)]
    highs = source_m15.loc[source_m15["high"].round(digits) == pdh, "opened"]
    lows = source_m15.loc[source_m15["low"].round(digits) == pdl, "opened"]
    events = []
    candles = m15.loc[(m15["opened"] >= session) & (m15["closed"] <= cutoff)]
    for bar in candles.itertuples(index=False):
        event = classify_range_bar(bar.open, bar.high, bar.low, bar.close, previous, pdh, pdl, digits=digits)
        previous = bar.close
        if event:
            events.append({**event, "time": int(bar.closed)})
    return {
        "pdh": pdh, "pdl": pdl, "source_open": opened, "session_open": session,
        "pdh_m15_open": int(highs.iloc[0]) if not highs.empty else None,
        "pdl_m15_open": int(lows.iloc[0]) if not lows.empty else None,
        "m15_count": len(candles), "events": events,
    }


def last_friday_reference(daily_rows, cutoff, *, digits=EURUSD_DIGITS):
    """Return the newest Friday D1 that was fully closed at the cutoff."""
    found = None
    for index, row in enumerate(daily_rows):
        opened, _, high, low, _ = row
        successor = daily_rows[index + 1][0] if index + 1 < len(daily_rows) else None
        closed = min(opened + SECONDS["D1"], successor) if successor is not None else opened + SECONDS["D1"]
        if closed > cutoff or datetime.fromtimestamp(opened, timezone.utc).weekday() != 4:
            continue
        high, low = round(high, digits), round(low, digits)
        if high <= low:
            continue
        found = {"high": high, "low": low, "source_open": opened, "source_close": closed}
    return found


def break_event_id(symbol, session_open, level_name, level, direction,
                   signal_open, signal_close, digits):
    """Deterministic id: stable for the same symbol, D1 session, level, side and signal bar."""
    identity = "|".join((
        str(symbol), str(int(session_open)), str(level_name),
        f"{float(level):.{int(digits)}f}", str(int(direction)),
        str(int(signal_open)), str(int(signal_close)),
    ))
    return "evt_" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16]


def daily_break_studies(daily_rows, m15, cutoff, *, symbol=SYMBOL, digits=EURUSD_DIGITS,
                        force_body_ratio=0.70, force_body_multiple=1.5,
                        force_close_extension=0.50):
    """Causal ICT 3.0 observations for PDH/PDL breaks.

    This is deliberately an observation layer: it never creates an order,
    position, size, or fill. It preserves strong accepted breaks even when no
    structural stop or retest exists yet.
    """
    if m15 is None or m15.empty or len(daily_rows) < 2:
        return []
    studies = []
    rows = list(m15.itertuples(index=False))
    row_cursor = 0
    for day_index in range(1, len(daily_rows)):
        day = daily_rows[day_index]
        if day[0] > cutoff:
            break
        source = daily_rows[day_index - 1]
        next_open = daily_rows[day_index + 1][0] if day_index + 1 < len(daily_rows) else None
        session_end = min(next_open, cutoff) if next_open is not None else cutoff
        while row_cursor < len(rows) and rows[row_cursor].opened < day[0]:
            row_cursor += 1
        session_end_index = row_cursor
        while session_end_index < len(rows) and rows[session_end_index].closed <= session_end:
            session_end_index += 1
        session = rows[row_cursor:session_end_index]
        row_cursor = session_end_index
        if not session:
            continue
        for direction, level_name, level in ((1, "PDH", round(source[2], digits)),
                                             (-1, "PDL", round(source[3], digits))):
            # A truncated cache cannot prove a crossing at its first bar. Use
            # that bar only as the preceding observation, then retain its
            # absolute index position while scanning genuine later crossings.
            partial_session = int(session[0].opened) > int(day[0])
            if partial_session:
                first_close = float(session[0].close)
                previous_side = 1 if first_close > level else -1 if first_close < level else 0
                session_to_scan = session[1:]
            else:
                previous_side = 0
                session_to_scan = session
            candidate = None
            accepted = None
            for index, bar in enumerate(session_to_scan, start=1 if partial_session else 0):
                side = 1 if bar.close > level else -1 if bar.close < level else 0
                outside = side == direction
                prior = session[max(0, index - 14):index]
                ranges = [float(item.high - item.low) for item in prior if item.high >= item.low]
                average_range = sum(ranges) / len(ranges) if ranges else None
                candle_range = max(float(bar.high - bar.low), 0.0)
                body = abs(float(bar.close - bar.open))
                body_ratio = body / candle_range if candle_range else 0.0
                body_multiple = body / average_range if average_range else None
                close_extension = direction * (float(bar.close) - level) / average_range \
                    if average_range else None
                close_location = (direction * (float(bar.close) - float(bar.low if direction == 1 else bar.high))
                                  / candle_range if candle_range else 0.0)
                if outside and previous_side != direction and candidate is None:
                    candidate = {
                        "session_open": int(day[0]), "source_open": int(source[0]),
                        "level_name": level_name, "level": level, "direction": direction,
                        "signal_open": int(bar.opened), "signal_close": int(bar.closed),
                        "body_ratio": round(body_ratio, 4),
                        "body_multiple": round(body_multiple, 4) if body_multiple is not None else None,
                        "close_extension": round(close_extension, 4) if close_extension is not None else None,
                        "close_location": round(close_location, 4),
                        "strong_body": body_ratio >= force_body_ratio,
                        "strong_range": body_multiple is not None and body_multiple >= force_body_multiple,
                        "strong_extension": close_extension is not None and close_extension >= force_close_extension,
                        "strong": body_ratio >= force_body_ratio and body_multiple is not None
                                  and body_multiple >= force_body_multiple and close_extension is not None
                                  and close_extension >= force_close_extension,
                    }
                    candidate["state"] = "BREAK_CANDIDATE"
                    candidate["event_id"] = break_event_id(
                        symbol, candidate["session_open"], level_name, level,
                        direction, candidate["signal_open"], candidate["signal_close"], digits)
                    candidate["observed_at"] = int(bar.closed)
                    candidate["state_time"] = int(bar.closed)
                if candidate is not None and accepted is None:
                    if not outside:
                        candidate["state"] = "FAILED_BREAK"
                        candidate["failure_time"] = int(bar.closed)
                        candidate["state_time"] = int(bar.closed)
                        studies.append(candidate)
                        candidate = None
                    elif candidate["signal_open"] != bar.opened and index > 0:
                        previous = session[index - 1]
                        previous_side = 1 if previous.close > level else -1 if previous.close < level else 0
                        if previous_side == direction:
                            candidate["state"] = "ACCEPTED_BREAK_WAIT_RETEST"
                            candidate["accept_time"] = int(bar.closed)
                            candidate["accept_open"] = int(bar.opened)
                            candidate["state_time"] = int(bar.closed)
                            accepted = candidate
                            studies.append(candidate)
                            candidate = None
                previous_side = side
            if candidate is not None:
                # No M15 bar closed back inside the level, so this is still an
                # open candidate. FAILED_BREAK is only set above, together with
                # a real failure_time from the bar that closed back inside.
                candidate["state"] = "BREAK_CANDIDATE"
                candidate["state_time"] = candidate["signal_close"]
                studies.append(candidate)
    return studies


def zone_payload(obj, frame, relationships):
    return {
        "id": f"{obj.origin_tf}-{timestamp(obj.confirmation_time)}-{obj.type.value}-{obj.direction}",
        "tf": obj.origin_tf, "kind": "FVG" if obj.type.value == "FVG" else "OB",
        "direction": obj.direction, "low": obj.zone_low, "high": obj.zone_high,
        "open": int(frame.iloc[obj.confirmation_bar]["opened"]),
        "confirmed": timestamp(obj.confirmation_time), "touch": timestamp(obj.first_touch_time),
        "related": obj.id in relationships,
    }


def parent_event(frame, direction):
    # The engine annotates using only the truncated frame for this decision.
    # A BOS must meet the engine's real-BOS gate. A CHOCH is read from the
    # canonical active state, never from an unconfirmed event flag.
    bos = (frame["bos_dir"] == direction) & frame["bos_real"] & (frame["bos_status"] == "active")
    choch = (frame["choch_dir"] == direction) & (frame["choch_status"] == "active")
    events = frame.loc[bos | choch]
    if events.empty:
        return None
    event = events.iloc[-1]
    return {"kind": "CHOCH" if choch.loc[event.name] else "BOS", "time": timestamp(event["time"])}


def candidate_pois(objects, frames, annotated, snapshot, dealing_range, displacement):
    """Compose the thesis criteria from canonical outputs; keep them candidates."""
    direction = snapshot["direction"]
    if not direction or not snapshot["context"]["allowed"]:
        return []
    t = frames["M15"]["time"].iloc[-1]
    area = dealing_range(frames["D1"], t)
    if not math.isfinite(area["eq"]):
        return []
    found = []
    for tf, parent in (("H4", "D1"), ("H1", "H4")):
        anchor = parent_event(annotated[parent], direction)
        if not anchor:
            continue
        frame = frames[tf]
        movement = displacement(frame)
        field = "displacement_bullish" if direction > 0 else "displacement_bearish"
        for obj in objects[tf]:
            if obj.direction != direction or obj.first_touch_time is not None:
                continue
            # Require the whole zone on the favorable side of the D1 midpoint.
            inside = (area["range_low"] <= obj.zone_low < obj.zone_high <= area["eq"]
                      if direction > 0 else area["eq"] <= obj.zone_low < obj.zone_high <= area["range_high"])
            impulse_bar = obj.meta.get("middle_bar", obj.confirmation_bar)
            if not inside or not bool(movement.iloc[impulse_bar][field]):
                continue
            payload = zone_payload(obj, frame, set())
            payload.update(kind="POI", base="FVG" if obj.type.value == "FVG" else "OB",
                           parent=parent, anchor=anchor, evaluated=timestamp(t))
            found.append(payload)
    return sorted(found, key=lambda row: row["confirmed"], reverse=True)[:3]


def ict3_payload(breaks, zones, m15, cutoff, *, symbol=""):
    """Versioned observation-only ICT 3.0 view built from causal links."""
    accepted = [event for event in breaks if event.get("state") == "ACCEPTED_BREAK_WAIT_RETEST"]
    links = link_breaks(accepted, zones, m15, cutoff)
    events = []
    for event, link in zip(accepted, links):
        state = link.get("current_state")
        primary = link.get("primary_poi")
        pending = []
        if not primary:
            pending.append("CAUSAL_POI_NOT_CONFIRMED")
        if state == "ACCEPTED_BREAK_WAIT_RETEST" and primary:
            pending.append("RETEST_NOT_OBSERVED")
        if state == "EXPANSION_NO_ENTRY":
            pending.append("NO_RETEST_WITHIN_COMPARABLE_WINDOWS")
        if state in ("ACCEPTANCE_LOST", "POI_INVALID"):
            pending.append("BREAK_INVALIDATED")
        if state == "EVENT_HISTORY_UNAVAILABLE":
            pending.append("EVENT_HISTORY_UNAVAILABLE")
        events.append({
            "event_id": event.get("event_id"),
            "symbol": symbol,
            "session_open": event.get("session_open"),
            "observed_at": event.get("observed_at"),
            "state_time": link.get("state_time", event.get("state_time")),
            "accept_time": event.get("accept_time"),
            "level_name": event.get("level_name"),
            "level": event.get("level"),
            "direction": event.get("direction"),
            "force": {
                "body_ratio": event.get("body_ratio"),
                "body_multiple": event.get("body_multiple"),
                "close_extension": event.get("close_extension"),
                "close_location": event.get("close_location"),
                "strong": event.get("strong"),
            },
            "link_state": link.get("link_state"),
            "current_state": state,
            "retest_at": link.get("retest_at"),
            "poi_candidates": link.get("poi_candidates", []),
            "primary_poi": primary,
            "primary_poi_key": link.get("primary_poi_key"),
            "primary_poi_snapshot": link.get("primary_poi_snapshot"),
            "transition_history": link.get("transition_history", []),
            "window_results": link.get("window_results", {}),
            "observation_windows": link.get("observation_windows", []),
            "pending_evidence": pending,
            "wait_reason": "; ".join(pending) if pending else "OBSERVATION_ONLY",
            "entry_authorized": False,
            "mode": "OBSERVE_ONLY_NO_ORDER",
        })
    return {
        "schema_version": "0.2-research",
        "mode": "OBSERVE_ONLY_NO_ORDER",
        "authority_timeframes": ["D1", "H4", "H1", "M15"],
        "load": {
            "m5_loaded": False,
            "m1_loaded": False,
            "last_closed_m5": None,
            "last_closed_m1": None,
            "coverage": {"m5_bars_closed": 0, "m1_bars_closed": 0,
                         "m5_first_closed": None, "m1_first_closed": None,
                         "events_requested": 0},
            "load_reason": "NOT_USED_M15_AUTHORITY",
        },
        "events": events,
    }


@lru_cache(maxsize=20)
def analyze_cached(history, selected, cutoff=None, include_sequence=False, *, symbol=SYMBOL,
                   digits=EURUSD_DIGITS, tick=None, spreads=()):
    detect_structure, daily, feed, dealing_range, displacement = engine()
    frames = {tf: closed_frame(rows, tf, cutoff) for tf, rows in history}
    if any(len(frames[tf]) < MIN_HISTORY for tf in PROFILE):
        raise RuntimeError(f"Historial cerrado insuficiente para el perfil ICT de {symbol}.")
    # The current daily snapshot is anchored to the latest closed M15 bar
    # unless reviewing a historical order at its own (server-clock) timestamp.
    decision = frames["M15"]["time"].iloc[-1] if cutoff is None else pd.Timestamp(cutoff, unit="s", tz="UTC")
    decision_epoch = timestamp(decision)
    # Context and POI use the same as-of instant and closed-candle profile.
    context_frames = {tf: frames[tf].loc[frames[tf]["closed"] <= decision_epoch].reset_index(drop=True)
                      for tf in PROFILE}
    annotated = {tf: detect_structure(frame).frame for tf, frame in context_frames.items()}
    output = {
        tf: feed(context_frames, decision, exec_tf=tf,
                 include_sequence=include_sequence and tf == "M15", symbol=symbol)
        for tf in ("H4", "H1", "M15")
    }
    objects = {tf: result["zones"][tf] for tf, result in output.items()}
    snapshot = daily(annotated, decision_time=decision, canonical_zones=objects,
                     sequence_snapshot=output["M15"]["sequence"])
    if snapshot["entry_authorized"] or snapshot["policy"] != "OBSERVE_ONLY_NO_ORDER":
        raise RuntimeError("El motor de observación devolvió una política inesperada.")

    if selected in output and len(frames[selected]) == len(context_frames[selected]):
        selected_feed = output[selected]
        selected_frame = context_frames[selected]
    else:
        selected_frame = frames[selected]
        selected_feed = feed(frames, selected_frame["time"].iloc[-1] if len(selected_frame) else decision,
                             exec_tf=selected, include_sequence=False, symbol=symbol)
    relations = {object_id for rel in selected_feed.get("relations", [])
                 for object_id in (rel["fvg_id"], rel["ob_id"])}
    marks = [zone_payload(obj, selected_frame, relations)
             for obj in selected_feed["zones"][selected]]
    pois = candidate_pois(objects, context_frames, annotated, snapshot, dealing_range, displacement)
    daily_rows = dict(history)["D1"]
    level_cutoff = max(decision_epoch, daily_rows[-1][0]) if cutoff is None else decision_epoch
    setups = []
    if selected == "M15":
        from engine.plan import _bias_from_frame

        h4 = annotated["H4"]
        closed_h4 = h4["time"].tolist()

        @lru_cache(maxsize=None)
        def trend_at(index):
            return _bias_from_frame(h4, closed_h4[index]) if index >= 0 else "RANGING"

        setups = book22_setups(
            daily_rows, context_frames["M15"], level_cutoff, objects["M15"],
            classify=classify_range_bar, displacement=displacement,
            h4_bias=lambda time: trend_at(bisect_right(closed_h4, time) - 1),
            digits=digits, tick=tick or 10 ** -digits, spreads=dict(spreads),
        )
    breaks = daily_break_studies(daily_rows, context_frames["M15"], level_cutoff,
                                 symbol=symbol, digits=digits)
    return {
        "enabled": True, "source": REVISION, "symbol": symbol, "frame": selected,
        "time_basis": "Reloj MT5", "asof": decision_epoch,
        "latest_closed": int(selected_frame["closed"].iloc[-1]) if len(selected_frame) else None,
        "bias": snapshot["direction_label"], "status": snapshot["status"],
        "context_reason": snapshot["context"]["reason"],
        "regime": snapshot["context"]["regime_stack"],
        "structure": snapshot["ltf"]["structure"],
        "retest": snapshot["ltf"]["retest_state"],
        "sequence": snapshot["sequence"],
        "last_closed_by_tf": {tf: int(frame["closed"].iloc[-1]) for tf, frame in context_frames.items()},
        "ltf_zones": [zone_payload(obj, context_frames["M15"], set()) for obj in objects["M15"]],
        "marks": marks, "pois": pois,
        "daily_liquidity": daily_liquidity(daily_rows, context_frames["M15"], level_cutoff, digits=digits),
        "ict3_breaks": breaks,
        "ict3": ict3_payload(breaks, objects["M15"], context_frames["M15"], level_cutoff,
                             symbol=symbol),
        "book22": setups,
    }


def ict_chart(settings, symbol, frame, cutoff=None):
    workspace_key(symbol, frame)
    if symbol not in MT5_SYMBOLS:
        return {"enabled": False, "reason": "ICT automático se aplica al universo confirmado de MT5."}
    if frame not in PROFILE:
        return {"enabled": False, "reason": "Estrategia ICT3 limitada a D1/H4/H1/M15."}
    source = read_bars(settings, symbol, PROFILE)
    return analyze_bars(symbol, frame, source, cutoff)


def analyze_bars(symbol, frame, source, cutoff=None):
    digits, tick, bars, spreads = source
    # Exclude the evolving OHLC of position zero from the cache and analysis.
    history = tuple((tf, (*rows[:-1], (rows[-1][0], 0, 0, 0, 0)) if rows else ())
                    for tf, rows in bars.items())
    result = analyze_cached(history, frame, cutoff, symbol=symbol, digits=digits, tick=tick, spreads=spreads)
    reference_cutoff = cutoff if cutoff is not None else int(time.time())
    result["friday_reference"] = last_friday_reference(
        bars["D1"], reference_cutoff, digits=digits)
    return {k: v for k, v in result.items() if k not in {"ltf_zones", "sequence"}}


def replay(settings, deal_rows):
    digits, tick, bars, spreads = read_bars(settings, SYMBOL, PROFILE)
    history = tuple(bars.items())
    report = []
    for moment in sorted({row["time"] for row in deal_rows}):
        result = analyze_cached(history, "M15", moment, include_sequence=True, digits=digits,
                                tick=tick, spreads=spreads)
        events = []
        for deal in (row for row in deal_rows if row["time"] == moment):
            side = 1 if deal["type"] == mt5.DEAL_TYPE_BUY else -1
            covering = []
            for zone in result["ltf_zones"]:
                if zone["direction"] == side and zone["low"] <= deal["price"] <= zone["high"]:
                    covering.append(zone)
            events.append({"position": deal["position_id"], "price": deal["price"],
                           "volume": deal["volume"], "m15_compatible_zone_at_price": covering})
        report.append({key: result[key] for key in (
            "bias", "status", "context_reason", "regime", "structure", "retest",
            "sequence", "last_closed_by_tf", "pois")} |
            {"time": mt5_time(moment), "events": events})
    return report
