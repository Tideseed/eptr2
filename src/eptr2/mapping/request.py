"""How eptr2 builds a request to the EPİAŞ Transparency Platform, as data.

The library builds its requests from this module, and the machine-readable
schema (``eptr2 schema``) exports it, so clients in other languages can send
the same requests without reading eptr2's Python code.

- :data:`API`: base URLs, login (TGT) and request conventions
- :data:`PARAM_SPECS`: every eptr2 parameter name with its EPİAŞ body field(s),
  type, format, default and allowed values
- per call: :data:`LABEL_OVERRIDES` (a call that spells a field differently),
  :data:`FIXED_PARAMS` (parameters the call always sends with a fixed value) and
  :data:`BODY_EXTRAS` (fields added to the body as they are)
"""

from __future__ import annotations

import copy

## Dates are sent as midnight in the market time zone: "2024-07-29T00:00:00+03:00"
EPIAS_DATE_FORMAT = "YYYY-MM-DDT00:00:00+03:00"

API = {
    "base_url": "https://seffaflik.epias.com.tr",
    "test_base_url": "https://seffaflik-prp.epias.com.tr",
    "url": "{base_url}/{call_path}",
    "auth": {
        "url": "https://giris.epias.com.tr/cas/v1/tickets",
        "test_url": "https://giris-prp.epias.com.tr/cas/v1/tickets",
        "method": "POST",
        "content_type": "application/x-www-form-urlencoded",
        "accept": "text/plain",
        "form_fields": {"username": "registration e-mail", "password": "password"},
        "success_status": [200, 201],
        "response": "the ticket granting ticket (TGT) as plain text",
        "note": (
            "eptr2 logs in again 1 h 45 min after a login, or after 90 minutes without a call, "
            "and can keep the TGT in a file between runs (recycle_tgt)"
        ),
    },
    "request": {
        "headers": {"Content-Type": "application/json", "TGT": "<ticket granting ticket>"},
        "post_body": "a JSON object: each parameter under its EPİAŞ field name (`label`), plus the call's fixed parameters and body extras",
        "get_body": "GET calls take no parameters; no body is needed (eptr2 sends `{}`, which also works)",
        "omitted_optional": "an optional parameter that is not given (or None) is not sent",
        "missing_required": "a required parameter that is not given is sent with its `default`; one without a default should be given (eptr2 sends null)",
        "caller_params": "the parameters a caller gives are the call's `request.fields`; `fixed_params` are set by the client, although `required_params` lists them",
        "success_status": [200, 201],
        "response": (
            "JSON; each call's `response.records` names the key that holds the list of records (`items` in most "
            "calls), is \"\" when the body itself is the list, and null when the body is a single object. "
            "`response.record` describes one record; a field may be null or missing"
        ),
    },
    "parameter_types": {
        "date": "a day, sent as YYYY-MM-DDT00:00:00+03:00",
        "datetime": "sent as given, ISO 8601 with offset",
        "integer": "a JSON number; EPİAŞ accepts the same number as a string (checked live for the id parameters)",
        "string": "a JSON string",
        "boolean": "a JSON boolean",
        "array": "a JSON array of `items` (strings), at most `max_items`",
    },
}

## eptr2 parameter name -> EPİAŞ field and value rules.
## type: date (sent in EPIAS_DATE_FORMAT), datetime (sent as given), integer
## (an integer or a numeric string), string, boolean, array (of `items`).
PARAM_SPECS: dict[str, dict] = {
    "start_date": {"label": "startDate", "type": "date"},
    "end_date": {"label": "endDate", "type": "date"},
    "date": {"label": "date", "type": "date"},
    "date_time": {
        "label": "date",
        "type": "datetime",
        "note": "sent as given, e.g. 2024-07-29T13:00:00+03:00",
    },
    "period": {"label": "period", "type": "date", "note": "the first day of the month"},
    "se_date": {
        "label": ["startDate", "endDate"],
        "type": "date",
        "note": "one day, sent as both startDate and endDate",
    },
    "period_start_date": {"label": "periodStartDate", "type": "date"},
    "period_end_date": {"label": "periodEndDate", "type": "date"},
    "version_start_date": {"label": "versionStartDate", "type": "date"},
    "version_end_date": {"label": "versionEndDate", "type": "date"},
    "org_id": {"label": "organizationId", "type": "integer"},
    "imb_org_id": {"label": "organizationId", "type": "integer"},
    "uevcb_id": {"label": "uevcbId", "type": "integer"},
    "pp_id": {"label": "powerPlantId", "type": "integer"},
    "region": {"label": "region", "type": "string", "default": "TR1"},
    "region_id": {"label": "regionId", "type": "integer", "default": 1},
    "year": {"label": "year", "type": "integer"},
    "price_type": {"label": "priceType", "type": "string", "enum": ["MCP", "SMP"], "default": "SMP"},
    "order_type": {
        "label": "orderType",
        "type": "string",
        "enum": ["UP_REGULATION", "DOWN_REGULATION", "BOTH_REGULATIONS"],
        "default": "BOTH_REGULATIONS",
    },
    "message_type_id": {"label": "mesajTipId", "type": "integer"},
    "intl_direction": {"label": "direction", "type": "string", "enum": ["TRGR", "GRTR", "TRBG", "BGTR"]},
    "province_id": {"label": "provinceId", "type": "integer"},
    "uevcb_name": {"label": "uevcbName", "type": "string"},
    "basin_name": {"label": "basinName", "type": "string"},
    "dam_name": {"label": "damName", "type": "string"},
    "idm_contract_id": {"label": "contractId", "type": "integer"},
    ## The misspelling is EPİAŞ's
    "dist_org_id": {"label": "distrubutionOrganization", "type": "integer"},
    "profile_group_id": {"label": "profileGroupId", "type": "integer"},
    "distribution_id": {"label": "distributionId", "type": "integer"},
    "ra_spg_name": {"label": "subscriberProfileGroupName", "type": "string"},
    "mr_org_id": {"label": "meterReadOrgId", "type": "integer"},
    "is_txn_period": {"label": "isTransactionPeriod", "type": "boolean"},
    "delivery_year": {"label": "deliveryYear", "type": "integer"},
    "delivery_period": {"label": "deliveryPeriod", "type": "string"},
    "point_type": {"label": "pointType", "type": "string", "enum": ["INPUT", "OUTPUT"]},
    "storage_facility_id": {"label": "storageFacilityId", "type": "integer"},
    "point_id": {"label": "pointId", "type": "integer"},
    "menu_id": {"label": "menuId", "type": "integer"},
    "load_type": {"label": "loadType", "type": "string", "enum": ["Baz", "Puant", "Puant Dışı"], "default": "Baz"},
    "tariff_group_id": {"label": "groupId", "type": "integer"},
    "mr_type": {"label": "meterReadingType", "type": "string"},
    "subscriber_pg": {"label": "subscriberProfileGroup", "type": "string"},
    "dist_company_id": {"label": "distributionCompanyId", "type": "integer"},
    "district_name": {"label": "districtName", "type": "string"},
    "uevcb_ids": {"label": "uevcbIds", "type": "array", "items": "string", "max_items": 1000},
    "pp_ids": {"label": "powerPlantIds", "type": "array", "items": "string", "max_items": 1000},
    "org_ids": {"label": "organizationIds", "type": "array", "items": "string", "max_items": 1000},
}

## Calls that spell a field differently from every other call
LABEL_OVERRIDES: dict[str, dict[str, str]] = {
    "uevm": {"pp_id": "powerplantId"},
}

_NG_VGP = (
    "contract-price-summary",
    "ggf",
    "matched-quantity",
    "open-positions",
    "transaction-history",
    "transaction-volumes",
)

## Parameters a call always sends with this value (the caller does not give them)
FIXED_PARAMS: dict[str, dict] = {
    **{f"ng-vgp-{name}-period": {"is_txn_period": False} for name in _NG_VGP},
    **{f"ng-vgp-{name}-se": {"is_txn_period": True} for name in _NG_VGP},
}

## Fields added to a call's body as they are (EPİAŞ field names)
BODY_EXTRAS: dict[str, dict] = {
    "bpm-orders-w-avg": {"page": {"number": 1, "size": 24}},
}


def param_label(call_key: str | None, name: str):
    """EPİAŞ field name(s) of an eptr2 parameter in a call (a list for se_date)."""
    override = LABEL_OVERRIDES.get(call_key or "", {}).get(name)
    if override is not None:
        return override
    spec = PARAM_SPECS.get(name)
    return spec["label"] if spec else name


def body_extras(call_key: str) -> dict:
    return copy.deepcopy(BODY_EXTRAS.get(call_key, {}))


def request_spec(call_key: str) -> dict:
    """What a call sends: field names of its parameters, fixed parameters and body extras."""
    from eptr2.mapping import get_optional_parameters, get_required_parameters

    fixed = FIXED_PARAMS.get(call_key, {})
    params = [p for p in get_required_parameters(call_key) + get_optional_parameters(call_key) if p not in fixed]
    spec = {"fields": {p: param_label(call_key, p) for p in params}}
    if fixed:
        spec["fixed_params"] = {p: {"field": param_label(call_key, p), "value": v} for p, v in fixed.items()}
    if call_key in BODY_EXTRAS:
        spec["body_extras"] = body_extras(call_key)
    return spec
