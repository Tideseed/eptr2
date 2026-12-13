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


def rows(res, key: str) -> list[dict]:
    """Flat rows of a response. Notices keep their lists (uevcbList, messageTimelineDtoList)."""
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
    return [flatten(r) for r in recs]


def to_table(res, key: str):
    """A pandas DataFrame of the rows, or the list of rows without pandas."""
    data = rows(res, key)
    try:
        import pandas as pd
    except ImportError:
        return data
    return pd.DataFrame(data)
