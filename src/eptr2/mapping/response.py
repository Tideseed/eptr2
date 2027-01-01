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

## call key -> record field -> description, where EPİAŞ's own is missing or wrong
## (daily-report: each column was compared with the call named here on 2027-01-01)
FIELD_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "daily-report": {
        "date": "Start of the hour",
        "time": "Start of the hour",
        "yukTahminPlani": "Load plan (MWh), as load-plan",
        "ikiliAnlasma": "Bilateral contract quantity (MWh), as bi-long",
        "ptf": "MCP (TL/MWh)",
        "sam": "Matched day-ahead purchases (MWh), as dam-clearing",
        "ssm": "Matched day-ahead sales (MWh), as dam-clearing",
        "kgup": "Final daily production plan, total (MWh), as kgup",
        "smf": "SMP (TL/MWh)",
        "yal0": "Up instructions, code 0 (MWh), as bpm-up",
        "yal1": "Up instructions, code 1 (MWh), as bpm-up",
        "yal2": "Up instructions, code 2 (MWh), as bpm-up",
        "yalTeslimEdilmeyen": "Up instructions not delivered (MWh)",
        "yat0": "Down instructions, code 0 (MWh), as bpm-down",
        "yat1": "Down instructions, code 1 (MWh), as bpm-down",
        "yat2": "Down instructions, code 2 (MWh), as bpm-down",
        "yatTeslimEdilmeyen": "Down instructions not delivered (MWh)",
    },
    "aoptf": {
        "date": "Month",
        "aoptf": "MCP weighted by day-ahead (GÖP) volume (TL/MWh)",
        "yekdemUnitCost": "YEKDEM unit cost, first version (TL/MWh); null until published",
    },
    "market-volume-monthly": {"period": "Month"},
    "mcp-smp-avg-monthly": {"period": "Month"},
    "mcp-smp-avg-range": {"tarih": "Time of the request"},
    "eligible-meter-count-growth": {"period": "Month", "artisOrani": "Growth over the previous month (%)"},
    "eligible-meter-count": {
        "period": "Month",
        "sayacAdedi": "Number of eligible consumer meters",
        "sayacArtisOrani": "Share of eligible consumers in withdrawal (%)",
    },
    **{
        f"smp-avg-{p}": {"averageMcp": "Average SMP (TL/MWh)"}
        for p in ("daily", "weekly", "monthly", "periods")
    },
}


def _vgp_dates(without_dates: bool, key: str) -> list[dict]:
    note = "with is_txn_period true EPİAŞ also requires a start and end date (HTTP 400, error SEF1144)"
    if without_dates:
        note += f", which this call does not take: use {key}-se instead"
    else:
        note += f"; {key}-se and {key}-period set is_txn_period for you"
    return [{"id": "dates_required_for_transaction_period", "note": note, "eptr2": "sent as given"}]


_SMP_FIELD = {
    "id": "misleading_field_name",
    "fields": ["averageMcp"],
    "note": "averageMcp holds the average SMP (SMF), not the MCP",
    "eptr2": "returned as sent",
}
_STATISTICS = {
    "id": "statistics_next_to_records",
    "note": (
        "minimum, maximum, simple and (MCP and SMP only) weighted average of the answer are in `statistics`, "
        "next to the records"
    ),
    "eptr2": "the DataFrame has the records only; postprocess=False returns both",
}
_WHOLE_MONTHS = {
    "id": "more_than_requested",
    "note": "returns every month the date range touches in full, also days outside the range",
    "eptr2": "returned as sent",
}
_WHOLE_YEARS = {
    "id": "more_than_requested",
    "note": "returns every calendar year the date range touches in full, also periods outside the range",
    "eptr2": "returned as sent",
}
_SMP_YEARS = {
    "id": "empty_without_january_1",
    "note": (
        "returns whole calendar years, but only those whose 1 January is inside the date range: 2026-01-01 to "
        "2026-01-31 gives all of 2026, 2026-02-01 to 2026-04-30 gives nothing (HTTP 200)"
    ),
    "eptr2": "returned as sent: an empty DataFrame does not mean that there are no data",
}

_SMP_MONTHS = {
    "id": "empty_without_first_of_month",
    "note": (
        "returns whole months, but only those whose 1st day is inside the date range: 2026-05-01 to 2026-05-05 gives "
        "all of May, 2026-05-10 to 2026-05-20 gives nothing (HTTP 200)"
    ),
    "eptr2": "returned as sent: an empty DataFrame does not mean that there are no data",
}
_WRONG_LONG_PERIODS = {
    "id": "wrong_half_year_and_year",
    "note": (
        "use the QUARTERLY rows only: HALF_YEAR and YEARLY rows repeat the value of the first quarter they return. "
        "For 2025 the YEARLY MCP is 2387.37, the value of Q1; the average of the year's hours is 2619.81"
    ),
    "eptr2": "returned as sent; compute longer averages from mcp, smp or wap",
}
_FIRST_DAY_OF_TIE = {
    "id": "first_day_only",
    "fields": ["tarih", "saat"],
    "note": "when several days share the lowest or highest price, only the first one is named",
    "eptr2": "returned as sent",
}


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
    "mcp-avg-daily": [_STATISTICS],
    "mcp-avg-weekly": [_WHOLE_MONTHS, _STATISTICS],
    "mcp-avg-monthly": [_WHOLE_YEARS, _STATISTICS],
    "mcp-avg-periods": [_WRONG_LONG_PERIODS, _WHOLE_YEARS],
    "smp-avg-daily": [_SMP_FIELD, _SMP_MONTHS, _STATISTICS],
    "smp-avg-weekly": [_SMP_FIELD, _WHOLE_MONTHS, _STATISTICS],
    "smp-avg-monthly": [_SMP_FIELD, _SMP_YEARS, _STATISTICS],
    "smp-avg-periods": [_WRONG_LONG_PERIODS, _SMP_FIELD, _SMP_YEARS],
    "wap-avg-daily": [_WHOLE_MONTHS, _STATISTICS],
    "wap-avg-weekly": [_WHOLE_MONTHS, _STATISTICS],
    "wap-avg-monthly": [_WHOLE_MONTHS, _STATISTICS],
    "wap-avg-periods": [
        _WRONG_LONG_PERIODS,
        {
            "id": "more_than_requested",
            "note": "returns every quarter the date range touches in full; the half-year and year rows change with the range",
            "eptr2": "returned as sent",
        },
    ],
    "daily-prices-minmax-monthly": [_FIRST_DAY_OF_TIE],
    "daily-prices-minmax-yearly": [_FIRST_DAY_OF_TIE],
    "eligible-meter-count": [
        {
            "id": "misleading_field_name",
            "fields": ["sayacArtisOrani"],
            "note": (
                "the name says meter growth rate, but it is the share of eligible consumers in withdrawal (%): equal "
                "to stCekisOran of market-volume-monthly in all 71 months on 2027-01-01. The growth rate is in "
                "eligible-meter-count-growth"
            ),
            "eptr2": "returned as sent",
        }
    ],
    "ren-unit-cost-v1": [
        {
            "id": "subset_of_another_call",
            "note": "the first version of each month in ren-unit-cost, which also has the later ones",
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
    fields = (spec.get("record") or {}).get("fields", {})
    for name, desc in FIELD_DESCRIPTIONS.get(call_key, {}).items():
        fields[name]["desc"] = desc
    return spec


def quirks(call_key: str) -> list[dict]:
    return copy.deepcopy(QUIRKS.get(call_key, []))
