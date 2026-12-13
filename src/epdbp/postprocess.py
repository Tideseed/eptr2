"""Tables from Dâhilî Bilgi Platformu responses."""

from __future__ import annotations

from epdbp.spec import CALLS, dig


def records(res, key: str) -> list:
    """The records of a response, found by the call's `records` path."""
    return dig(res, CALLS[key]["records"]) or []


def _is_lookup(v) -> bool:
    return isinstance(v, dict) and "id" in v and "value" in v


def flatten(record: dict) -> dict:
    """Lookups ({id, value, localizations}) become two fields: `<name>` (value) and `<name>Id`."""
    row = {}
    for k, v in record.items():
        if _is_lookup(v):
            row[k] = v["value"]
            row[k + "Id"] = v["id"]
        else:
            row[k] = v
    return row


def _period(row: dict, period: dict) -> dict:
    """A notice row with one timeline period: periodStart, periodEnd and the period's capacities."""
    r = dict(row)
    for k, v in period.items():
        if k in ("startTime", "endTime"):
            r["period" + k[0].upper() + k[1:-4]] = v
        elif v is not None or r.get(k) is None:
            r[k] = v
    return r


def timeline_rows(row: dict, field: str, timeline: bool = True) -> list[dict]:
    """A notice's rows: one per timeline period (timeline=True), or one with periodCount (timeline=False).

    A notice without periods stays one row with periodStart and periodEnd empty. With timeline=False the
    period columns are filled only when the notice has exactly one period.
    """
    periods = row.pop(field, None) or []
    base = {**row, "periodStart": None, "periodEnd": None}
    if not timeline:
        base["periodCount"] = len(periods)
        return [_period(base, periods[0]) if len(periods) == 1 else base]
    if not periods:
        return [base]
    return [_period(base, p) for p in periods]


def _prefix(name: str) -> str:
    for suffix in ("DtoList", "List"):
        if name.endswith(suffix) and len(name) > len(suffix):
            return name[: -len(suffix)]
    return name


def _join(values: list):
    values = [v for v in values if v is not None]
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return ", ".join(str(v) for v in values)


def plain(row: dict) -> dict:
    """Nested values become plain columns, so a table has no lists or dicts in its cells.

    A list of records (uevcbList) becomes one column per filled field (uevcbId, uevcbName, uevcbEic),
    values joined with ", " when there are several; a dict becomes prefixed columns; a list of plain
    values is joined.
    """
    out = {}
    for k, v in row.items():
        if (isinstance(v, list) and not v) or (v is None and k.endswith("List")):
            continue  ## an empty or null list adds no column (other rows may fill its fields)
        if isinstance(v, list) and any(isinstance(x, dict) for x in v):
            pre = _prefix(k)
            keys = []
            for x in v:
                for kk in x if isinstance(x, dict) else []:
                    if kk not in keys:
                        keys.append(kk)
            for kk in keys:
                vals = [flatten(x).get(kk) if isinstance(x, dict) else None for x in v]
                if any(val is not None for val in vals):
                    out[pre + kk[0].upper() + kk[1:]] = _join(vals)
        elif isinstance(v, list):
            out[k] = _join(v)
        elif isinstance(v, dict):
            for kk, vv in plain(flatten(v)).items():
                out[k + kk[0].upper() + kk[1:]] = vv
        else:
            out[k] = v
    return out


def rows(res, key: str, timeline: bool = True) -> list[dict]:
    """Flat rows of a response, with plain values only (see plain()).

    Notices (calls with a `timeline` entry) get one row per period when timeline is True, or one row
    each with periodCount when it is False (see timeline_rows()).
    """
    recs = records(res, key)
    if key == "event-types":
        out = []
        for market in recs:
            mt = market.get("marketType") or {}
            for ev in market.get("typeOfEventList") or []:
                out.append(
                    {
                        "marketType": mt.get("value"),
                        "marketTypeId": mt.get("id"),
                        "typeOfEvent": ev.get("value"),
                        "typeOfEventId": ev.get("id"),
                    }
                )
        return out
    flat = [flatten(r) for r in recs]
    field = (CALLS[key].get("timeline") or {}).get("field")
    if field:
        flat = [r for row in flat for r in timeline_rows(row, field, timeline)]
    return [plain(r) for r in flat]


def to_table(res, key: str, timeline: bool = True):
    """A pandas DataFrame of the rows, or the list of rows without pandas."""
    data = rows(res, key, timeline=timeline)
    try:
        import pandas as pd
    except ImportError:
        return data
    return pd.DataFrame(data)
