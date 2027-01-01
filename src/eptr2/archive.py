"""Experimental local SQLite archive of EPİAŞ responses.

Off by default. When on, :meth:`eptr2.EPTR2.call` answers a request from a local
SQLite file if it has it, and keeps settled responses after fetching them, so an
archive builds up as a side effect of ordinary use. A hit needs no network and no
login, and goes through the normal postprocessing, so ``postprocess=True`` and
``False`` share one row and later fixes in eptr2's processing apply to archived data.
Archived rows do not expire.

Settings (the narrowest one given wins):

- per call: ``eptr.call(..., archive=True, archive_path=..., archive_overwrite=True,
  archive_settle_days=...)``
- per client: ``EPTR2(..., archive=True, archive_path=..., ...)`` (same names)
- per process: :func:`set_archive`
- by environment: ``EPTR2_ARCHIVE``, ``EPTR2_ARCHIVE_PATH``, ``EPTR2_ARCHIVE_OVERWRITE``,
  ``EPTR2_ARCHIVE_SETTLE_DAYS`` (also read from the ``.env`` file of
  ``EPTR2(use_dotenv=True)``; a variable already set in the environment wins)

What is kept (see :mod:`eptr2.mapping.settle`):

- only responses whose last date is outside the call's settle window; a request
  reaching into the window is not kept at all
- only JSON bodies with a non-empty ``items`` list (or ``installedCapacities``):
  empty, error and non-JSON (e.g. a firewall page) responses are not kept
- never requests without a date parameter, nor :data:`~eptr2.mapping.settle.NEVER_ARCHIVE` calls

Rows are keyed by the exact request, so the same period asked as one range and as
single days is kept twice, and a different range is fetched. :func:`fill_archive`
fills a range a calendar month (else a day) at a time, so fills reuse each other. ``archive_overwrite=True``
skips the lookup, fetches and replaces the row; a failed, empty or unsettled refetch
keeps the existing row.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import zlib
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256

from eptr2.mapping.settle import _ISTANBUL

logger = logging.getLogger(__name__)

ENV_ENABLED = "EPTR2_ARCHIVE"
ENV_PATH = "EPTR2_ARCHIVE_PATH"
ENV_OVERWRITE = "EPTR2_ARCHIVE_OVERWRITE"
ENV_SETTLE_DAYS = "EPTR2_ARCHIVE_SETTLE_DAYS"
ENV_VARS = (ENV_ENABLED, ENV_PATH, ENV_OVERWRITE, ENV_SETTLE_DAYS)

## Names of the options on EPTR2(...) and eptr.call(...)
OPTION_NAMES = ("archive", "archive_path", "archive_overwrite", "archive_settle_days")

SCHEMA_VERSION = 1
_TRUE_VALUES = {"1", "true", "yes", "on"}

_UNSET = object()
_process: dict = {name: None for name in OPTION_NAMES}
_init_lock = threading.Lock()
_initialized: set[str] = set()
_announced = False


@dataclass(frozen=True)
class ArchiveSettings:
    path: str
    overwrite: bool
    settle_days: int | None  ## replaces DEFAULT_SETTLE_DAYS only (client/process/env)
    call_settle_days: int | None  ## replaces the key's rule (per call)


def set_archive(enabled=_UNSET, path=_UNSET, overwrite=_UNSET, settle_days=_UNSET) -> None:
    """Set the process-wide archive settings (experimental).

    Only the arguments given change; ``None`` clears one, so it follows the
    environment variable again. ``settle_days`` replaces only the general default
    window (2 days); calls with their own rule keep it.

    >>> import eptr2
    >>> eptr2.set_archive(True, path="/data/eptr2_archive.sqlite")  # doctest: +SKIP
    """
    global _process
    new = dict(_process)
    for name, value in zip(OPTION_NAMES, (enabled, path, overwrite, settle_days)):
        if value is not _UNSET:
            new[name] = value
    _process = new


def _env_bool(name: str) -> bool | None:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return None
    return value.strip().lower() in _TRUE_VALUES


def _env_number(name: str, cast):
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return None
    try:
        return cast(value.strip())
    except ValueError:
        logger.warning("Ignoring %s=%r: not a number.", name, value)
        return None


def default_archive_path() -> str:
    """``$XDG_DATA_HOME/eptr2/archive.sqlite``, else ``~/.local/share/eptr2/archive.sqlite``.

    A data directory, not a cache directory: cleanup tools may empty cache directories.
    """
    root = os.environ.get("XDG_DATA_HOME") or os.path.join("~", ".local", "share")
    return os.path.abspath(os.path.expanduser(os.path.join(root, "eptr2", "archive.sqlite")))


def _first(*values):
    for v in values:
        if v is not None:
            return v
    return None


def resolve_archive_settings(call: dict | None = None, client: dict | None = None) -> ArchiveSettings | None:
    """Resolve the archive settings of one call, or None if the archive is off.

    ``call`` and ``client`` map the option names (:data:`OPTION_NAMES`) to values;
    None or a missing name defers to the next level (process, then environment).
    """
    call = call or {}
    client = client or {}
    p = _process

    def pick(name, env_value):
        return _first(call.get(name), client.get(name), p.get(name), env_value)

    enabled = pick("archive", _env_bool(ENV_ENABLED))
    if not enabled:
        return None
    path = pick("archive_path", os.environ.get(ENV_PATH) or None) or default_archive_path()
    overwrite = bool(pick("archive_overwrite", _env_bool(ENV_OVERWRITE)))
    settle_days = _first(
        client.get("archive_settle_days"), p.get("archive_settle_days"), _env_number(ENV_SETTLE_DAYS, int)
    )
    call_days = call.get("archive_settle_days")
    return ArchiveSettings(
        path=os.path.abspath(os.path.expanduser(str(path))),
        overwrite=overwrite,
        settle_days=None if settle_days is None else int(settle_days),
        call_settle_days=None if call_days is None else int(call_days),
    )


def canonical_body(value):
    """The request body as the archive key sees it: whole-number strings as numbers.

    ``org_id=123`` and ``org_id="123"`` (from the command line) send the same request,
    so they share one archived row.
    """
    if isinstance(value, dict):
        return {k: canonical_body(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [canonical_body(v) for v in value]
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("-").isdigit() and text.lstrip("-")[:1] != "0" or text == "0":
            return int(text)
    return value


def request_key(call_key: str, method: str, url: str, body_json: str) -> str:
    """Archive key of a request: a hash of the call key, method, URL and canonical body."""
    raw = json.dumps([call_key, method, url, body_json], separators=(",", ":"), ensure_ascii=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def storable_items(data: bytes) -> int:
    """Number of records in a response body, 0 if it must not be stored.

    Only UTF-8 JSON objects with a non-empty ``items`` (or ``installedCapacities``)
    list count; empty, error-shaped and non-JSON bodies (a firewall page served with
    HTTP 200) give 0.
    """
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, AttributeError):
        return 0
    if not isinstance(payload, dict):
        return 0
    for name in ("items", "installedCapacities"):
        value = payload.get(name)
        if isinstance(value, list) and value:
            return len(value)
    return 0


_SCHEMA = """
CREATE TABLE IF NOT EXISTS responses (
    request_key TEXT PRIMARY KEY,
    call_key TEXT NOT NULL,
    method TEXT NOT NULL,
    url TEXT NOT NULL,
    request_body TEXT NOT NULL,
    end_date TEXT NOT NULL,
    response BLOB NOT NULL,
    n_items INTEGER NOT NULL,
    http_status INTEGER NOT NULL,
    fetched_at TEXT NOT NULL,
    eptr2_version TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS responses_call ON responses(call_key, end_date);
CREATE TABLE IF NOT EXISTS empty_checks (
    request_key TEXT PRIMARY KEY,
    call_key TEXT NOT NULL,
    end_date TEXT NOT NULL,
    checked_at TEXT NOT NULL
);
"""


def _connect(path: str, create: bool) -> sqlite3.Connection | None:
    """Open the archive file, creating the schema once per path; None if unusable."""
    global _announced
    if not create and not os.path.exists(path):
        return None
    if create:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = sqlite3.connect(path, timeout=30)
    try:
        with _init_lock:
            if path not in _initialized:
                con.execute("PRAGMA journal_mode=WAL")
                version = con.execute("PRAGMA user_version").fetchone()[0]
                if version > SCHEMA_VERSION:
                    con.close()
                    logger.warning(
                        "eptr2 archive %s has schema version %s (this eptr2 knows %s); not using it.",
                        path,
                        version,
                        SCHEMA_VERSION,
                    )
                    return None
                con.executescript(_SCHEMA)
                con.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                _initialized.add(path)
                if not _announced:
                    _announced = True
                    logger.info("eptr2 local archive (experimental) in use: %s", path)
        con.execute("PRAGMA synchronous=NORMAL")
        return con
    except Exception:
        con.close()
        raise


def lookup(settings: ArchiveSettings, archive_key: str) -> dict | None:
    """Archived row for ``archive_key`` (with the decompressed ``response`` bytes), or None.

    Errors (unreadable file, corrupt row) are logged and count as a miss.
    """
    try:
        con = _connect(settings.path, create=False)
        if con is None:
            return None
        try:
            row = con.execute(
                "SELECT response, fetched_at, end_date, n_items, eptr2_version FROM responses WHERE request_key = ?",
                (archive_key,),
            ).fetchone()
        finally:
            con.close()
        if row is None:
            return None
        return {
            "response": zlib.decompress(row[0]),
            "fetched_at": datetime.fromisoformat(row[1]),
            "end_date": date.fromisoformat(row[2]),
            "n_items": row[3],
            "eptr2_version": row[4],
        }
    except (sqlite3.Error, OSError, zlib.error, ValueError) as e:
        logger.warning("eptr2 archive lookup failed (%s); fetching instead.", e)
        return None


def store(
    settings: ArchiveSettings,
    archive_key: str,
    *,
    call_key: str,
    method: str,
    url: str,
    body_json: str,
    end_date: date,
    data: bytes,
    n_items: int,
    http_status: int,
) -> bool:
    """Insert or replace a row; False (logged) if the archive cannot be written."""
    from eptr2 import __version__

    try:
        con = _connect(settings.path, create=True)
        if con is None:
            return False
        try:
            with con:
                con.execute(
                    "INSERT OR REPLACE INTO responses VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        archive_key,
                        call_key,
                        method,
                        url,
                        body_json,
                        end_date.isoformat(),
                        zlib.compress(data),
                        int(n_items),
                        int(http_status),
                        datetime.now(timezone.utc).isoformat(),
                        str(__version__),
                    ),
                )
        finally:
            con.close()
        return True
    except (sqlite3.Error, OSError) as e:
        logger.warning("eptr2 archive store failed (%s); the result is returned without archiving.", e)
        return False


def mark_empty(settings: ArchiveSettings, archive_key: str, *, call_key: str, end_date: date) -> bool:
    """Record that a settled request returned no records (used by :func:`fill_archive`).

    Empty responses are not archived; the record only lets a later fill skip the request.
    """
    try:
        con = _connect(settings.path, create=True)
        if con is None:
            return False
        try:
            with con:
                con.execute(
                    "INSERT OR REPLACE INTO empty_checks VALUES (?, ?, ?, ?)",
                    (archive_key, call_key, end_date.isoformat(), datetime.now(timezone.utc).isoformat()),
                )
        finally:
            con.close()
        return True
    except (sqlite3.Error, OSError) as e:
        logger.warning("eptr2 archive could not record an empty response (%s).", e)
        return False


def checked_empty(settings: ArchiveSettings, archive_key: str, settled: date | None = None) -> bool:
    """True if :func:`fill_archive` already found this request empty once it was settled.

    A record made before ``settled`` (under a shorter settle window) does not count.
    """
    try:
        con = _connect(settings.path, create=False)
        if con is None:
            return False
        try:
            row = con.execute("SELECT checked_at FROM empty_checks WHERE request_key = ?", (archive_key,)).fetchone()
        finally:
            con.close()
        if row is None:
            return False
        return settled is None or fetched_day_istanbul(datetime.fromisoformat(row[0])) >= settled
    except (sqlite3.Error, OSError) as e:
        logger.warning("eptr2 archive lookup failed (%s).", e)
        return False


def fetched_day_istanbul(fetched_at: datetime) -> date:
    return fetched_at.astimezone(_ISTANBUL).date()


def archive_info(path: str | None = None) -> dict:
    """Path, size, row count and, per call key, rows and the range of archived end dates."""
    path = os.path.abspath(os.path.expanduser(path)) if path else resolve_path()
    out = {"path": path, "exists": os.path.exists(path), "rows": 0, "bytes": 0, "calls": {}}
    if not out["exists"]:
        return out
    out["bytes"] = os.path.getsize(path)
    con = sqlite3.connect(path, timeout=30)
    try:
        rows = con.execute(
            "SELECT call_key, COUNT(*), MIN(end_date), MAX(end_date) FROM responses GROUP BY call_key"
        ).fetchall()
        try:
            empties = dict(con.execute("SELECT call_key, COUNT(*) FROM empty_checks GROUP BY call_key").fetchall())
        except sqlite3.Error:
            empties = {}
    except sqlite3.Error:
        rows, empties = [], {}
    finally:
        con.close()
    calls = {k: {"rows": n, "first_end_date": lo, "last_end_date": hi, "empty_checked": 0} for k, n, lo, hi in rows}
    for k, n in empties.items():
        calls.setdefault(k, {"rows": 0, "first_end_date": None, "last_end_date": None, "empty_checked": 0})
        calls[k]["empty_checked"] = n
    out["calls"] = dict(sorted(calls.items()))
    out["rows"] = sum(v["rows"] for v in calls.values())
    return out


def clear_archive(path: str | None = None, call_key: str | None = None) -> int:
    """Delete all rows (or one call key's rows) from an archive file; returns the count.

    The records of requests found empty by :func:`fill_archive` are deleted with them.
    """
    path = os.path.abspath(os.path.expanduser(path)) if path else resolve_path()
    if not os.path.exists(path):
        return 0
    con = sqlite3.connect(path, timeout=30)
    try:
        with con:
            if call_key is None:
                cur = con.execute("DELETE FROM responses")
            else:
                cur = con.execute("DELETE FROM responses WHERE call_key = ?", (call_key,))
            n = cur.rowcount
            try:
                if call_key is None:
                    con.execute("DELETE FROM empty_checks")
                else:
                    con.execute("DELETE FROM empty_checks WHERE call_key = ?", (call_key,))
            except sqlite3.OperationalError:
                pass  ## archive written before empty_checks existed
        return n
    finally:
        con.close()


def resolve_path() -> str:
    """The archive path from the process setting, the environment or the default."""
    path = _process.get("archive_path") or os.environ.get(ENV_PATH) or default_archive_path()
    return os.path.abspath(os.path.expanduser(str(path)))


## ---------------------------------------------------------------------------
## Backfill
## ---------------------------------------------------------------------------

## Calls known to reject a month in one request (fill them a day at a time)
DAY_ONLY_CALLS = frozenset({"idm-log"})

## How each date-parameter shape is chunked: (parameters, allowed chunk sizes)
_SHAPES = {
    ("end_date", "start_date"): ("range", ("day", "month")),
    ("version_end_date", "version_start_date"): ("version_range", ("day", "month")),
    ("start_date",): ("start", ("day", "month")),
    ("date",): ("date", ("day",)),
    ("se_date",): ("se_date", ("day",)),
    ("period",): ("period", ("month",)),
    ("period_end_date", "period_start_date"): ("period_range", ("month",)),
}
_DATE_PARAM_NAMES = {
    "start_date",
    "end_date",
    "date",
    "date_time",
    "se_date",
    "period",
    "period_start_date",
    "period_end_date",
    "version_start_date",
    "version_end_date",
    "delivery_period",
}


def _fill_shape(call_key: str):
    """(shape, allowed chunk sizes) of a call key, or raise ValueError if it cannot be filled."""
    from eptr2.mapping import get_required_parameters
    from eptr2.mapping.path import get_path_map
    from eptr2.mapping.settle import NEVER_ARCHIVE, SETTLE_RULES

    if call_key not in get_path_map(just_call_keys=True):
        raise ValueError(f"Unknown call key '{call_key}'.")
    if call_key in NEVER_ARCHIVE:
        raise ValueError(f"'{call_key}' is never archived.")
    dates = tuple(sorted(p for p in get_required_parameters(call_key) if p in _DATE_PARAM_NAMES))
    if dates not in _SHAPES:
        if not dates:
            raise ValueError(f"'{call_key}' has no date parameter, so it is not archived.")
        raise ValueError(f"'{call_key}' (date parameters {list(dates)}) cannot be filled by date.")
    shape, sizes = _SHAPES[dates]
    if shape == "start":
        ## One start date answers for one day (interim-mcp), or for its month in the
        ## monthly lists (month settle rule)
        sizes = ("month",) if SETTLE_RULES.get(call_key, ("days", 0))[0] == "month" else ("day",)
    return shape, sizes


def _chunk_params(shape: str, first: date, last: date) -> dict:
    iso_first, iso_last = first.isoformat(), last.isoformat()
    if shape == "range":
        return {"start_date": iso_first, "end_date": iso_last}
    if shape == "version_range":
        return {"version_start_date": iso_first, "version_end_date": iso_last}
    if shape == "start":
        return {"start_date": iso_first}
    if shape == "date":
        return {"date": iso_first}
    if shape == "se_date":
        return {"se_date": iso_first}
    if shape == "period":
        return {"period": iso_first}
    if shape == "period_range":
        return {"period_start_date": iso_first, "period_end_date": iso_first}
    raise ValueError(shape)


def _months(start: date, end: date):
    """(month start, month end) of every calendar month overlapping [start, end]."""
    from eptr2.mapping.settle import _month_end

    m = start.replace(day=1)
    while m <= end:
        yield m, _month_end(m)
        m = _month_end(m) + timedelta(days=1)


def _days(start: date, end: date):
    d = start
    while d <= end:
        yield d, d
        d += timedelta(days=1)


def fill_archive(
    call_key: str,
    start_date,
    end_date,
    *,
    eptr,
    by: str | None = None,
    path: str | None = None,
    overwrite: bool = False,
    recheck_empty: bool = False,
    pause: float = 0.0,
    max_errors: int = 3,
    max_requests: int | None = None,
    progress=None,
    **params,
) -> dict:
    """Fill the local archive with one call over a date range (experimental).

    Requests are made a calendar day or a calendar month at a time, so repeated runs
    (and other ranges) make the same requests and reuse what is archived. A run can be
    stopped and started again: archived requests are skipped without network or login.

    - ``by``: ``"month"`` (default where the call allows it) or ``"day"``. A month that
      is only partly in the range, or not settled yet, is requested day by day. Calls
      with a single date (``date``, ``se_date``) go by day, monthly calls (``period``)
      by month. If EPİAŞ rejects a month (HTTP 400), the rest of the run goes by day.
    - Requests inside the call's settle window are skipped (``not_settled``), not fetched.
    - Settled requests that return no records are not archived, but are recorded so a
      later fill skips them; ``recheck_empty=True`` requests them again.
    - ``overwrite=True`` refetches every request and replaces archived rows.
    - ``params``: other call parameters, e.g. ``org_id=...``.
    - The run stops after ``max_errors`` consecutive failed requests, after
      ``max_requests`` requests (if given; run it again to continue) or on Ctrl-C.
      Either way the summary is returned (``stopped`` says why).

    ``eptr`` is an :class:`eptr2.EPTR2` client; the archive is used whatever its own
    settings, at ``path`` (default: the resolved archive path).

    Returns a summary: counts per outcome (``archived``, ``stored``, ``empty``,
    ``not_settled``, ``failed``), the number of ``requests`` made, ``errors`` and ``stopped``.

    >>> from eptr2.archive import fill_archive
    >>> fill_archive("idm-qty", "2025-01-01", "2026-11-30", eptr=eptr, org_id=123)  # doctest: +SKIP
    """
    import time

    from eptr2.mapping.path import alias_to_path
    from eptr2.mapping.settle import SETTLE_RULES, _to_date, today_istanbul

    key = alias_to_path(alias=call_key, custom_aliases=getattr(eptr, "__dict__", {}).get("custom_aliases") or {})
    shape, sizes = _fill_shape(key)
    first, last = _to_date(start_date), _to_date(end_date)
    if first is None or last is None:
        raise ValueError("start_date and end_date must be dates (YYYY-MM-DD).")
    if first > last:
        raise ValueError("start_date is after end_date.")
    if by is None:
        by = "day" if (key in DAY_ONLY_CALLS or "month" not in sizes) else "month"
    if by not in ("day", "month"):
        raise ValueError("by must be 'day' or 'month'.")
    if by not in sizes:
        raise ValueError(f"'{key}' can only be filled by {sizes[0]}.")
    clash = sorted(set(params) & (_DATE_PARAM_NAMES | set(OPTION_NAMES) | {"postprocess", "get_raw_response"}))
    if clash:
        raise ValueError(f"fill_archive sets {clash} itself.")

    path = os.path.abspath(os.path.expanduser(path)) if path else resolve_path()
    options = {
        "archive": True,
        "archive_path": path,
        "archive_overwrite": bool(overwrite),
        "archive_settle_days": None,
        "postprocess": False,
    }
    month_rule = SETTLE_RULES.get(key, ("days", 0))[0] == "month"
    today = today_istanbul()

    summary = {
        "call_key": key,
        "path": path,
        "start_date": first.isoformat(),
        "end_date": last.isoformat(),
        "params": dict(params),
        "archived": 0,
        "stored": 0,
        "empty": 0,
        "not_settled": 0,
        "failed": 0,
        "requests": 0,
        "errors": [],
        "stopped": None,
    }
    state = {"by": by, "consecutive_errors": 0}

    def report(label, outcome):
        summary[outcome] += 1
        if progress is not None:
            progress(label, outcome)

    def chunks():
        if state["by"] == "day":
            yield from _days(first, last)
            return
        for m_first, m_last in _months(first, last):
            whole = m_first >= first and m_last <= last
            if "day" not in sizes:
                ## monthly calls: a month touched by the range is requested whole
                yield m_first, m_last
            elif whole:
                yield m_first, m_last
            else:
                yield from _days(max(first, m_first), min(last, m_last))

    def one(c_first, c_last, allow_split=True):
        """Process one chunk; returns False to stop the run."""
        call_params = _chunk_params(shape, c_first, c_last)
        label = c_first.isoformat() if c_first == c_last else f"{c_first.isoformat()}..{c_last.isoformat()}"
        ctx = eptr.call(key, **params, **call_params, **options, _archive_probe=True)
        if ctx is None:
            raise ValueError(f"'{key}' with {call_params} is not archived.")
        if today < ctx["settled"]:
            ## A month not settled yet: its settled days can be filled one by one
            if c_first != c_last and allow_split and not month_rule and "day" in sizes:
                for d_first, d_last in _days(c_first, c_last):
                    if not one(d_first, d_last, allow_split=False):
                        return False
                return True
            report(label, "not_settled")
            return True
        if ctx["hit"] is not None:
            report(label, "archived")
            return True
        if ctx["discontinued"]:
            ## The rest of the range would fail (or store other data) in the same way
            summary["errors"].append(f"{label}: {ctx['discontinued']}")
            report(label, "failed")
            summary["stopped"] = "EPİAŞ no longer serves this data"
            return False
        if not overwrite and not recheck_empty and checked_empty(ctx["settings"], ctx["archive_key"], ctx["settled"]):
            report(label, "empty")
            return True

        if max_requests is not None and summary["requests"] >= max_requests:
            summary["stopped"] = f"request limit ({max_requests}) reached; run again to continue"
            return False
        if pause and summary["requests"]:
            time.sleep(pause)
        summary["requests"] += 1
        try:
            res = eptr.call(key, **params, **call_params, **options)
        except KeyboardInterrupt:
            raise
        except Exception as e:  ## noqa: BLE001 - reported in the summary
            msg = str(e)
            if "status code: 400" in msg and c_first != c_last and "day" in sizes and allow_split:
                logger.warning("%s: EPİAŞ rejected %s as one request; filling by day.", key, label)
                state["by"] = "day"
                for d_first, d_last in _days(c_first, c_last):
                    if not one(d_first, d_last, allow_split=False):
                        return False
                return True
            summary["errors"].append(f"{label}: {msg.splitlines()[0][:300]}")
            report(label, "failed")
            state["consecutive_errors"] += 1
            if state["consecutive_errors"] >= max_errors:
                summary["stopped"] = f"{max_errors} consecutive failed requests"
                return False
            return True

        state["consecutive_errors"] = 0
        n = None
        if isinstance(res, dict):
            for name in ("items", "installedCapacities"):
                if isinstance(res.get(name), list):
                    n = len(res[name])
                    break
        if n is None:
            summary["errors"].append(f"{label}: response without an items list; not archived")
            report(label, "failed")
            state["consecutive_errors"] += 1
            if state["consecutive_errors"] >= max_errors:
                summary["stopped"] = f"{max_errors} consecutive failed requests"
                return False
        elif n == 0:
            mark_empty(ctx["settings"], ctx["archive_key"], call_key=key, end_date=ctx["end_date"])
            report(label, "empty")
        else:
            report(label, "stored")
        return True

    try:
        for c_first, c_last in chunks():
            if state["by"] == "day" and c_first != c_last:
                ## switched to days after a rejected month
                ok = all(one(d, d, allow_split=False) for d, _ in _days(c_first, c_last))
            else:
                ok = one(c_first, c_last)
            if not ok:
                break
    except KeyboardInterrupt:
        summary["stopped"] = "interrupted"
    return summary
