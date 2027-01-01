"""Calls whose data leaves the mandatory Transparency Platform list on 2027-01-01.

EPDK Decision 14968 (15/10/2026, Resmî Gazete 20/10/2026 No. 33406) replaces the
list of data EPİAŞ must publish on the Transparency Platform (Decision 10711) from
1 January 2027. Decision 14967 (same date and issue) moves outage and capacity
notices to the Dâhilî Bilgi Platformu (DBP, inside information platform).

The decisions set what must be published; they do not switch endpoints off. EPİAŞ
may keep serving some of these series voluntarily. Series that identify a single
market participant are a different matter: the Transparency Regulation (RG
14/2/2026 No. 33168, in force from 1/1/2027) Art. 6/4 bars publishing individual
data that reveals a participant's identity, so they are likely to stop.

`eptr.call` warns once per call key and process with
:class:`TransparencyListWarning` (a ``FutureWarning``, shown by default). Turn the warnings off, from the narrowest to the widest scope:

- per call: ``eptr.call(..., transparency_warnings=False)``
- per client: ``EPTR2(..., transparency_warnings=False)``
- per process: :func:`set_transparency_warnings` (``eptr2.set_transparency_warnings(False)``)
- by environment: ``EPTR2_TRANSPARENCY_WARNINGS=0`` (also read from the ``.env`` file
  of ``EPTR2(use_dotenv=True)``; a variable already set in the environment wins)
- or the standard filter:
  ``warnings.filterwarnings("ignore", category=TransparencyListWarning)``

The narrowest setting given wins: ``transparency_warnings=True`` on a call or client
warns even when the process setting or the environment variable is off.

On 1 January 2027 EPİAŞ removed 28 calls (HTTP 404) and began to ignore ``org_id`` in
four others, which then return the whole market's figures (:data:`DISCONTINUED`).
`eptr.call` stops these requests with :class:`TransparencyDiscontinuedError` before any
login or request. Responses the local archive kept from before that day are still served.
``allow_discontinued=True`` sends the request anyway, with the same scopes as above:
per call, per client, :func:`set_allow_discontinued` and ``EPTR2_ALLOW_DISCONTINUED=1``.
"""

import os
import warnings

EFFECTIVE_DATE = "2027-01-01"
SOURCE_LIST = "EPDK Decision 14968, RG 20/10/2026 No. 33406"
SOURCE_DBP = "EPDK Decision 14967, RG 20/10/2026 No. 33406"
SOURCE_ART64 = "Art. 6/4 of the Transparency Regulation (RG 14/2/2026 No. 33168)"

## kind:
##   participant  - per-participant series; not on the list and barred by Art. 6/4
##   dbp          - moves to the Dâhilî Bilgi Platformu (Decision 14967)
##   not_listed   - not on the 14968 list (no longer mandatory)
##   aggregated   - the list keeps only a total; the per-item breakdown goes
## when_params: the notice applies only when one of these parameters is given
## (the total without them stays on the list).
PUBLICATION_CHANGES: dict[str, dict] = {
    "dam-clearing": {
        "kind": "participant",
        "when_params": ["org_id"],
        "alternative": "the market total (without org_id) stays on the list (row 11)",
    },
    "dam-clearing-org-list": {
        "kind": "participant",
        "when_params": None,
        "alternative": "only market totals of GÖP matching stay on the list (row 11)",
    },
    "idm-qty": {
        "kind": "participant",
        "when_params": ["org_id"],
        "alternative": "the market total per contract (without org_id) stays on the list (row 17)",
    },
    "bi-long": {
        "kind": "participant",
        "when_params": ["org_id"],
        "alternative": "the hourly market total (without org_id) stays on the list (row 49)",
    },
    "bi-short": {
        "kind": "participant",
        "when_params": ["org_id"],
        "alternative": "the hourly market total (without org_id) stays on the list (row 50)",
    },
    "mms": {
        "kind": "dbp",
        "when_params": None,
        "alternative": "outage and maintenance notices move to the Dâhilî Bilgi Platformu "
        "(14967 rows 1-3: 30 MW per facility, 50 MW per portfolio, within 1 hour); "
        "read them with epdbp (experimental): EPDBP().messages(...)",
    },
    "international-line-events": {
        "kind": "dbp",
        "when_params": None,
        "alternative": "transmission and interconnection outage notices move to the "
        "Dâhilî Bilgi Platformu (14967 row 4); read them with epdbp (experimental): "
        "EPDBP().messages(..., event_types=[2])",
    },
    "planned-outages": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": None,
    },
    "unplanned-outages": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": None,
    },
    "long-term-demand-forecast": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "the day-ahead load plan (load-plan, row 71) stays",
    },
    "monthly-index": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": None,
    },
    "consumption-breakdown": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "consumption by province and profile group is not on the list; "
        "UEÇM (row 73) and eligible consumer consumption (row 79) stay",
    },
    "consumer-breakdown": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "consumer counts by province and profile group are not on the list; "
        "the eligible consumer count (row 78) stays",
    },
    "percentage-consumption-info": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": None,
    },
    "ren-rt-gen": {
        "kind": "aggregated",
        "when_params": ["pp_id"],
        "alternative": "the list keeps YEKDEM real-time generation by source and "
        "organization (row 81); per plant, use rt-gen (row 66)",
    },
    "dams-active-fullness": {
        "kind": "aggregated",
        "when_params": None,
        "alternative": "the list keeps only the Türkiye total (row 102); this call returns "
        "one row per dam, with or without basin_name/dam_name",
    },
    "dams-active-volume": {
        "kind": "aggregated",
        "when_params": None,
        "alternative": "the list keeps only the Türkiye total (row 102); this call returns "
        "one row per dam, with or without basin_name/dam_name",
    },
    "dams-water-energy-provision": {
        "kind": "aggregated",
        "when_params": None,
        "alternative": "the list keeps only the Türkiye total (row 103); this call returns "
        "one row per dam, with or without basin_name/dam_name",
    },
    "dams-daily-level": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "dam data on the list are Türkiye totals: active fullness and "
        "volume (row 102) and water energy provision (row 103)",
    },
    "dams-daily-volume": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "dam data on the list are Türkiye totals: active fullness and "
        "volume (row 102) and water energy provision (row 103)",
    },
    "dams-level-minmax": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "dam data on the list are Türkiye totals: active fullness and "
        "volume (row 102) and water energy provision (row 103)",
    },
    "dams-volume-minmax": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "dam data on the list are Türkiye totals: active fullness and "
        "volume (row 102) and water energy provision (row 103)",
    },
    "dams-info": {
        "kind": "not_listed",
        "when_params": None,
        "alternative": "dam data on the list are Türkiye totals: active fullness and "
        "volume (row 102) and water energy provision (row 103)",
    },
}

## What EPİAŞ stopped serving, checked live on 2027-01-01 against every call:
##   removed - the endpoint is gone (HTTP 404)
##   ignored - the service answers, but ignores the parameter and returns the whole
##             market's figures, also for past dates
DISCONTINUED_SINCE = "2027-01-01"
_IGNORED_ORG = {"effect": "ignored", "when_params": ["org_id"]}
_REMOVED = {"effect": "removed", "when_params": None}
DISCONTINUED: dict[str, dict] = {
    **{k: _IGNORED_ORG for k in ("dam-clearing", "idm-qty", "bi-long", "bi-short")},
    **{
        k: _REMOVED
        for k in (
            "basin-list",
            "bi-euas",
            "consumer-breakdown",
            "consumption-breakdown",
            "dam-clearing-org-list",
            "dam-list",
            "dams-active-fullness",
            "dams-active-volume",
            "dams-daily-level",
            "dams-daily-volume",
            "dams-info",
            "dams-level-minmax",
            "dams-volume-minmax",
            "dams-water-energy-provision",
            "distribution-region-list",
            "elig-profile-groups",
            "eligible-consumer-count-detail",
            "get-distribution-companies",
            "international-line-events",
            "long-term-demand-forecast",
            "main-tariff-group-list",
            "mms",
            "mms-message-type-list",
            "monthly-index",
            "percentage-consumption-info",
            "planned-outages",
            "profile-group-list",
            "unplanned-outages",
        )
    },
}
## Alternatives that differ from PUBLICATION_CHANGES or are missing there
_DISCONTINUED_ALTERNATIVE = {
    "dam-clearing": "without org_id it returns the market total",
    "idm-qty": "without org_id it returns the market total",
    "bi-long": "without org_id it returns the market total",
    "bi-short": "without org_id it returns the market total",
    "dam-clearing-org-list": None,
    "bi-euas": "bi-public-private (hourly, with EÜAŞ sales)",
    "dams-active-fullness": "dams-active-water (Türkiye total)",
    "dams-active-volume": "dams-active-water (Türkiye total)",
    "dams-water-energy-provision": "dams-water-energy (Türkiye total)",
    "eligible-consumer-count-detail": "eligible-consumer-count gives the counts EPİAŞ still publishes",
    "mms": "notices published from 2026-12-31 on are on the Dâhilî Bilgi Platformu: "
    "epdbp, EPDBP().messages(...)",
    "international-line-events": "transmission notices published from 2026-12-31 on are on the "
    "Dâhilî Bilgi Platformu: epdbp, EPDBP().messages(..., event_types=[2])",
    "long-term-demand-forecast": "the day-ahead load plan (load-plan)",
    "consumption-breakdown": None,
    "consumer-breakdown": None,
}


_KIND_TEXT = {
    "participant": (
        f"is not on the Transparency Platform data list from {EFFECTIVE_DATE} "
        f"({SOURCE_LIST}), and {SOURCE_ART64} bars publishing individual data that "
        "identifies a market participant, so EPİAŞ is likely to stop serving it"
    ),
    "dbp": (
        f"moves from the Transparency Platform to the Dâhilî Bilgi Platformu on "
        f"{EFFECTIVE_DATE} ({SOURCE_DBP}) and is not on the Transparency Platform "
        "data list, so EPİAŞ may stop serving it here"
    ),
    "not_listed": (
        f"is not on the Transparency Platform data list from {EFFECTIVE_DATE} "
        f"({SOURCE_LIST}); publishing it is no longer required and EPİAŞ may stop "
        "serving it"
    ),
    "aggregated": (
        f"is not on the Transparency Platform data list from {EFFECTIVE_DATE} at this "
        f"level of detail ({SOURCE_LIST}); EPİAŞ may stop serving it"
    ),
}


class TransparencyListWarning(FutureWarning):
    """The requested data leaves the mandatory Transparency Platform list on
    2027-01-01 (EPDK Decisions 14968 and 14967)."""


class TransparencyDiscontinuedError(Exception):
    """EPİAŞ no longer serves the requested data (see :data:`DISCONTINUED`)."""


_warned: set[str] = set()

ENV_VAR = "EPTR2_TRANSPARENCY_WARNINGS"
_FALSE_VALUES = {"0", "false", "no", "off"}
## None: follow the environment variable
_process_setting: bool | None = None


def set_transparency_warnings(enabled: bool | None) -> None:
    """Turn the Transparency Platform list warnings on or off for this process.

    ``None`` goes back to the ``EPTR2_TRANSPARENCY_WARNINGS`` environment variable
    (on unless it is ``0``, ``false``, ``no`` or ``off``).
    """
    global _process_setting
    _process_setting = None if enabled is None else bool(enabled)


def transparency_warnings_enabled(enabled: bool | None = None) -> bool:
    """Whether the warnings are on: ``enabled`` if given, else the process setting,
    else the environment variable (default on)."""
    if enabled is not None:
        return bool(enabled)
    if _process_setting is not None:
        return _process_setting
    return os.environ.get(ENV_VAR, "1").strip().lower() not in _FALSE_VALUES


ALLOW_ENV_VAR = "EPTR2_ALLOW_DISCONTINUED"
_TRUE_VALUES = {"1", "true", "yes", "on"}
_allow_process_setting: bool | None = None


def set_allow_discontinued(enabled: bool | None) -> None:
    """Send requests for data EPİAŞ no longer serves (True) or stop them (False) in this process.

    ``None`` goes back to the ``EPTR2_ALLOW_DISCONTINUED`` environment variable (off
    unless it is ``1``, ``true``, ``yes`` or ``on``).
    """
    global _allow_process_setting
    _allow_process_setting = None if enabled is None else bool(enabled)


def discontinued_allowed(enabled: bool | str | None = None) -> bool:
    """Whether such requests are sent: ``enabled`` if given, else the process setting,
    else the environment variable (default off)."""
    if isinstance(enabled, str):  ## e.g. from the CLI's -p allow_discontinued=false
        return enabled.strip().lower() in _TRUE_VALUES
    if enabled is not None:
        return bool(enabled)
    if _allow_process_setting is not None:
        return _allow_process_setting
    return os.environ.get(ALLOW_ENV_VAR, "").strip().lower() in _TRUE_VALUES


def get_discontinued(key: str) -> dict | None:
    """Registry entry of a call EPİAŞ no longer serves, wholly or with some parameters."""
    entry = DISCONTINUED.get(key)
    if entry is None:
        return None
    if key in _DISCONTINUED_ALTERNATIVE:
        alternative = _DISCONTINUED_ALTERNATIVE[key]
    else:
        alternative = None
    return {
        "since": DISCONTINUED_SINCE,
        "effect": entry["effect"],
        "when_params": entry["when_params"],
        "alternative": alternative,
        "notice": discontinued_notice(key),
    }


def discontinued_notice(key: str, params: dict | None = None) -> str | None:
    """Why the request cannot be answered, or None if EPİAŞ serves it.

    With ``params`` given, a parameter-dependent entry applies only when one of its
    parameters is set; with ``params=None`` the general notice is returned.
    """
    entry = DISCONTINUED.get(key)
    if entry is None:
        return None
    when = entry["when_params"]
    if when and params is not None and not _given(params, when):
        return None
    if entry["effect"] == "ignored":
        names = " or ".join(when)
        text = (
            f"EPİAŞ no longer serves '{key}' with {names} (since {DISCONTINUED_SINCE}): it ignores "
            f"{names} and returns the whole market's figures, also for past dates."
        )
    else:
        text = f"EPİAŞ removed '{key}' from the Transparency Platform on {DISCONTINUED_SINCE} (HTTP 404)."
    alternative = _DISCONTINUED_ALTERNATIVE.get(key)
    if alternative:
        text += f" Instead: {alternative}."
    return text


def _given(params: dict | None, names: list[str]) -> list[str]:
    params = params or {}
    return [n for n in names if params.get(n) is not None]


def get_publication_change(key: str) -> dict | None:
    """Registry entry for a call key (None if the key's data stays on the list)."""
    entry = PUBLICATION_CHANGES.get(key)
    if entry is None:
        return None
    out = {
        "effective_date": EFFECTIVE_DATE,
        "kind": entry["kind"],
        "when_params": entry["when_params"],
        "source": SOURCE_DBP if entry["kind"] == "dbp" else SOURCE_LIST,
        "alternative": entry["alternative"],
        "notice": publication_notice(key),
    }
    if entry["kind"] == "participant":
        out["source"] = f"{SOURCE_LIST}; {SOURCE_ART64}"
    return out


def publication_notice(key: str, params: dict | None = None) -> str | None:
    """Notice text for a call key, or None if it does not apply.

    With ``params`` given, a parameter-dependent notice applies only when one of
    its parameters is set; with ``params=None`` the general notice is returned.
    """
    gone = discontinued_notice(key, params)
    if gone is not None:
        return gone
    entry = PUBLICATION_CHANGES.get(key)
    if entry is None:
        return None
    when = entry["when_params"]
    if when:
        if params is not None and not _given(params, when):
            return None
        subject = f"'{key}' with {' or '.join(when)}"
    else:
        subject = f"'{key}'"
    text = f"{subject} {_KIND_TEXT[entry['kind']]}."
    if entry["alternative"]:
        text += f" Instead: {entry['alternative']}."
    return text + " eptr2 keeps the call while EPİAŞ serves it."


def warn_publication_change(
    key: str, params: dict | None, stacklevel: int = 3, enabled: bool | None = None
) -> None:
    """Warn once per call key and process if the request's data leaves the list.

    ``enabled`` is the call's or client's ``transparency_warnings`` setting (None:
    see :func:`transparency_warnings_enabled`). A suppressed call does not count as
    warned, so a later call with the warnings on still warns.
    """
    if key in _warned or not transparency_warnings_enabled(enabled):
        return
    notice = publication_notice(key, params if params is not None else {})
    if notice is None:
        return
    _warned.add(key)
    warnings.warn(notice, TransparencyListWarning, stacklevel=stacklevel)
