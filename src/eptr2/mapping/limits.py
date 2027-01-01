"""What EPİAŞ accepts per request, as data: the longest date range of each call and the request rate.

EPİAŞ does not document these. They were read from its own error messages on 2026-12-27
(``SEF1117 ... (3 MONTH) fazla olamaz``, HTTP 429 ``80 req/min``) by asking every call that takes
a date range for several years. eptr2 does not enforce them; the machine-readable schema
(``eptr2 schema``) exports them, so a client can split a long range before sending it.
"""

from __future__ import annotations

CHECKED = "2026-12-27"

## Calls added later, checked in the same way
CHECKED_LATER = {
    k: "2027-01-01"
    for k in (
        "kgtp",
        "installed-capacity",
        "hydro-installed-capacity",
        "hydro-installed-capacity-pp-list",
        "storage-capacity",
        "storage-org-list",
        "bi-public-private",
        "ng-domestic-consumption",
        "mcp-avg-daily",
        "mcp-avg-weekly",
        "mcp-avg-monthly",
        "mcp-avg-periods",
        "smp-avg-daily",
        "smp-avg-weekly",
        "smp-avg-monthly",
        "smp-avg-periods",
        "wap-avg-daily",
        "wap-avg-weekly",
        "wap-avg-monthly",
        "wap-avg-periods",
        "mcp-smp-avg-daily",
        "mcp-smp-avg-range",
        "daily-report",
        "aoptf",
        "ren-unit-cost-v1",
        "ren-unit-cost-mcp",
    )
}

RATE_LIMIT = {
    "requests_per_minute": 80,
    "status": 429,
    "note": (
        "seen as 'Throttling limits(80 req/min)' in the answer, which is not JSON; "
        "wait for the next minute and send the request again"
    ),
    "checked": CHECKED,
}

DATE_RANGE_RULE = (
    "a call's `date_range.max` is the longest range of one request: the end date may be at most the start date "
    "plus `count` `unit`s (2024-01-01 to 2025-01-01 is accepted for 1 year, 2025-01-02 is not). Both days are "
    "included, so start the next request on the day after the end date. A longer range is refused with HTTP 400, "
    "error SEF1117. `max` is null when several years were accepted"
)

_RANGES = (
    ("start_date", "end_date"),
    ("period_start_date", "period_end_date"),
    ("version_start_date", "version_end_date"),
)

DEFAULT_MAX = (1, "year")

## Calls whose longest range is not DEFAULT_MAX; None: no limit found
MAX_RANGE: dict[str, tuple[int, str] | None] = {
    "idm-log": (7, "day"),
    "ng-green-code-ops": (1, "month"),
    "ren-rt-gen": (1, "month"),
    "eak": (3, "month"),
    "kgup": (3, "month"),
    "kudup": (3, "month"),
    "rt-gen": (3, "month"),
    "uevm": (3, "month"),
    "mcp-avg-daily": (1, "month"),
    "mcp-avg-weekly": (3, "month"),
    "mcp-avg-monthly": (3, "month"),
    "mcp-avg-periods": (3, "year"),
    "smp-avg-daily": (1, "month"),
    "smp-avg-weekly": (3, "month"),
    "smp-avg-monthly": (3, "month"),
    "smp-avg-periods": (3, "year"),
    "wap-avg-daily": (1, "month"),
    "wap-avg-weekly": (3, "month"),
    "wap-avg-monthly": (3, "month"),
    "wap-avg-periods": (3, "year"),
    "aoptf": (3, "year"),
    "kgup-v1": (3, "year"),
    "kgtp": (3, "year"),
    "ng-domestic-consumption": (3, "year"),
    "yek-g-expirations": (3, "year"),
    "yek-g-issued": (3, "year"),
    "yek-g-match-price-minmax": (3, "year"),
    "yek-g-match-quantity": (3, "year"),
    "yek-g-order-quantity": (3, "year"),
    "yek-g-trade-volume": (3, "year"),
    "yek-g-wap": (3, "year"),
    "yek-g-withdrawals": (3, "year"),
    "gen-org": None,
    "imb-org-list": None,
    "ng-tr-capacity-point": None,
    "pp-list-for-date-range": None,
    "vep-delivery-period-list": None,
    "vep-delivery-year-list": None,
    "vep-ggf-period": None,
    "vep-load-types": None,
    "vep-transaction-history-periods": None,
}

## Calls EPİAŞ refuses before this day (HTTP 400, error SEF1123)
FIRST_DATE: dict[str, str] = {
    "bi-euas": "2019-01-01",
    "dam-diff": "2016-06-01",
    "vep-contract-price-summary": "2021-06-01",
    "vep-ggf": "2021-06-01",
    "vep-matching-quantity": "2021-06-01",
    "vep-open-positions": "2021-06-01",
    "vep-trade-volume": "2021-06-01",
    "vep-transaction-history": "2021-06-01",
}

## Calls whose start and end must be in the same calendar year (error SEF1184)
SAME_YEAR = {"bi-euas"}


def date_range(call_key: str) -> dict | None:
    """The date range of a call: its two parameters, the longest range and the first day.

    None for calls without a start and end date. For the calls with a period and a version range
    (``ra-meter-volumes-*``) it is the required one.
    """
    from eptr2.mapping.parameters import get_optional_parameters, get_required_parameters

    required = get_required_parameters(call_key)
    given = required + get_optional_parameters(call_key)
    pairs = [p for p in _RANGES if p[0] in given and p[1] in given]
    if not pairs:
        return None
    start, end = next((p for p in pairs if p[0] in required), pairs[0])
    limit = MAX_RANGE.get(call_key, DEFAULT_MAX)
    out = {
        "start": start,
        "end": end,
        "max": None if limit is None else {"count": limit[0], "unit": limit[1]},
        "checked": CHECKED_LATER.get(call_key, CHECKED),
    }
    if call_key in FIRST_DATE:
        out["first_date"] = FIRST_DATE[call_key]
    if call_key in SAME_YEAR:
        out["same_calendar_year"] = True
    return out
