"""What EPİAŞ returns, as data: where the records of a call are, their fields, and known quirks.

The field lists come from EPİAŞ's Swagger files (``assets/epias_responses.json``, written by
``scripts/update_responses.py``); :data:`RESPONSE_OVERRIDES` corrects what the live API returned
differently and :data:`QUIRKS` names data that needs care. Everything here is about the raw JSON;
eptr2's DataFrames may differ where a quirk says so.
"""

from __future__ import annotations

import copy
import json
from functools import lru_cache

## call key -> keys that replace those of the generated description
## (one live request per call was compared with it on 2026-12-27)
RESPONSE_OVERRIDES: dict[str, dict] = {
    "ren-capacity": {
        "other": {
            "statisticsDto": {
                "type": "object",
                "fields": {
                    "totalLicencedCapacity": {"type": "number"},
                    "totalUnlicencedCapacity": {"type": "number"},
                    "totalOfSubTotals": {"type": "number"},
                },
            }
        }
    },
}


def _vgp_dates(without_dates: bool, key: str) -> list[dict]:
    note = "with is_txn_period true EPİAŞ also requires a start and end date (HTTP 400, error SEF1144)"
    if without_dates:
        note += f", which this call does not take: use {key}-se instead"
    else:
        note += f"; {key}-se and {key}-period set is_txn_period for you"
    return [{"id": "dates_required_for_transaction_period", "note": note, "eptr2": "sent as given"}]


## Known traps in EPİAŞ's data. `eptr2`: what the Python library does about it
QUIRKS: dict[str, list[dict]] = {
    **{
        f"ng-vgp-{name}": _vgp_dates(name.startswith("transaction"), f"ng-vgp-{name}")
        for name in (
            "contract-price-summary",
            "ggf",
            "matched-quantity",
            "open-positions",
            "transaction-history",
            "transaction-volumes",
        )
    },
    "idm-qty": [
        {
            "id": "bid_ask_swapped",
            "fields": ["clearingQuantityAsk", "clearingQuantityBid"],
            "note": (
                "the names are swapped: clearingQuantityAsk is the BOUGHT quantity (alış) and "
                "clearingQuantityBid the SOLD quantity (satış)"
            ),
            "eptr2": "the DataFrame swaps them back from eptr2 1.4.1 (Bid = bought, Ask = sold); raw JSON is untouched",
        }
    ],
    "mcp-smp-imb": [
        {
            "id": "duplicate_hours",
            "note": "EPİAŞ returned every hour of 2026-11-01 twice; check for repeated rows before adding up",
            "eptr2": "returned as sent; drop_duplicates=True removes identical rows",
        }
    ],
    "kgtp": [
        {
            "id": "null_without_data",
            "fields": ["kgtp"],
            "note": "hours before May 2025 and hours that are not published yet are rows with a null value",
            "eptr2": "returned as sent",
        }
    ],
    "storage-capacity": [
        {
            "id": "misleading_path",
            "note": "the path says hydroelectric, but the rows are storage units by technology (e.g. LFP)",
            "eptr2": "returned as sent",
        }
    ],
    "kudup": [
        {
            "id": "zero_before_publication",
            "note": "hours that are not published yet come back as zeros, not as missing rows",
            "eptr2": "returned as sent",
        }
    ],
    "bpm-up": [
        {
            "id": "zero_before_publication",
            "note": "hours that are not published yet come back as zeros, not as missing rows",
            "eptr2": "returned as sent",
        }
    ],
    "bpm-down": [
        {
            "id": "zero_before_publication",
            "note": "hours that are not published yet come back as zeros, not as missing rows",
            "eptr2": "returned as sent",
        }
    ],
}


@lru_cache(maxsize=1)
def _generated() -> dict:
    from importlib.resources import files

    return json.loads((files("eptr2.assets") / "epias_responses.json").read_text(encoding="utf-8"))


def response_source() -> dict:
    """EPİAŞ Swagger versions the field lists come from, per service."""
    return dict(_generated()["source"])


def response_spec(call_key: str) -> dict:
    """The raw response of a call: ``records`` (the key of the list; "" when the body itself is the
    list; None when the body is a single object), ``record`` (type and fields of one record) and
    ``other`` (further keys next to the records, such as totals)."""
    spec = copy.deepcopy(_generated()["calls"][call_key])
    spec.update(copy.deepcopy(RESPONSE_OVERRIDES.get(call_key, {})))
    return spec


def quirks(call_key: str) -> list[dict]:
    return copy.deepcopy(QUIRKS.get(call_key, []))
