"""Conformance cases for eptr2-compatible clients in any language.

``eptr2/assets/eptr2_conformance.json`` holds the exact request eptr2 sends for sample parameters
of every call, and how to take the records out of each response shape. A port reads the file and
compares its own output; no login or network is needed. ``eptr2 conformance`` prints it and, in a
repo checkout, ``eptr2 conformance --write`` regenerates it by running :meth:`eptr2.EPTR2.call`
with the network replaced.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

CONFORMANCE_FORMAT_VERSION = "1.0"

SAMPLES = {
    "start_date": "2026-01-05",
    "end_date": "2026-01-06",
    "date": "2026-01-05",
    "date_time": "2026-01-05T13:00:00+03:00",
    "period": "2026-01-01",
    "se_date": "2026-01-05",
    "period_start_date": "2026-01-01",
    "period_end_date": "2026-02-01",
    "version_start_date": "2026-01-01",
    "version_end_date": "2026-02-01",
    "price_type": "MCP",
    "order_type": "UP_REGULATION",
    "intl_direction": "TRGR",
    "point_type": "INPUT",
    "load_type": "Puant",
    "uevcb_ids": [1, 2],
    "pp_ids": [3],
    "org_ids": [4],
    "is_txn_period": True,
}
_BY_TYPE = {"integer": 7, "string": "abc", "boolean": False}

## One call per response shape, with a made-up answer
_RESPONSES = [
    ("mcp", {"items": [{"price": 1.5}, {"price": None}], "page": None, "statistic": {"priceAvg": 1.5}}),
    ("mcp", {"items": [], "page": None}),
    ("ren-capacity", {"installedCapacities": [{"id": 1}]}),
    ("basin-list", ["Basin A", "Basin B"]),
    ("page-update-date", {"menuId": 1, "updateTime": "2026-01-05T00:00:00+03:00"}),
]


def bundled_conformance_path() -> Path:
    from importlib.resources import files

    return Path(str(files("eptr2.assets") / "eptr2_conformance.json"))


def load_bundled_conformance() -> str:
    return bundled_conformance_path().read_text(encoding="utf-8")


def _offline_client(seen: dict):
    import eptr2.main as main
    from eptr2.mapping import get_path_map

    eptr = main.EPTR2.__new__(main.EPTR2)
    eptr.__dict__.update(
        custom_aliases={},
        path_map_keys=get_path_map(just_call_keys=True),
        root_phrase="https://seffaflik.epias.com.tr",
        ssl_verify=True,
        is_test=False,
        tgt="T",
        tgt_exp=9e9,
        recycle_tgt=False,
        postprocess=False,
        get_raw_response=False,
        transparency_warnings=False,
        archive=False,
    )
    eptr.check_renew_tgt = lambda **k: None

    def transport(*args, **kwargs):
        seen.update(kwargs)
        return SimpleNamespace(data=b'{"items": []}', status=200)

    return eptr, mock.patch.object(main, "transparency_call", transport)


def _request_cases() -> list[dict]:
    from eptr2.mapping.help import get_call_help
    from eptr2.mapping.path import get_path_map
    from eptr2.mapping.request import API, PARAM_SPECS, request_spec

    seen: dict = {}
    eptr, patched = _offline_client(seen)
    cases = []
    with patched, warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for key in sorted(get_path_map(just_call_keys=True)):
            h = get_call_help(key)
            fields = list(request_spec(key)["fields"])
            required = [p for p in h["required_body_params"] if p in fields]
            no_default = [p for p in required if "default" not in PARAM_SPECS[p]]
            variants = [("all", fields), ("required", required)]
            if no_default != required:
                variants.append(("defaults", no_default))
            for name, params in variants:
                given = {p: SAMPLES.get(p, _BY_TYPE.get(PARAM_SPECS[p]["type"])) for p in params}
                seen.clear()
                eptr.call(key, allow_discontinued=True, **given)
                cases.append(
                    {
                        "key": key,
                        "case": name,
                        "params": given,
                        "method": seen["call_method"],
                        "url": API["url"].format(base_url=API["base_url"], call_path=h["call_path"]),
                        "body": seen["call_body"],
                    }
                )
    return cases


def _response_cases() -> list[dict]:
    from eptr2.mapping.response import response_spec

    cases = []
    for key, response in _RESPONSES:
        where = response_spec(key)["records"]
        records = None if where is None else response if where == "" else response[where]
        cases.append({"key": key, "response": response, "records": records})
    return cases


def build_conformance() -> dict:
    from eptr2.mapping.request import API

    return {
        "conformance_format_version": CONFORMANCE_FORMAT_VERSION,
        "description": (
            "Checks for eptr2-compatible clients in any language, generated from eptr2 (Python). "
            "requests: for `key` called with `params`, a client must send `method` to `url` with this JSON `body` "
            "(for GET calls the body may be left out). Case `all` gives every parameter, `required` the required "
            "ones, `defaults` the required ones that have no default. responses: `records` is what a client takes "
            "out of the raw `response` of `key` (null: the response is a single object)."
        ),
        "headers": dict(API["request"]["headers"]),
        "requests": _request_cases(),
        "responses": _response_cases(),
    }


def conformance_json() -> str:
    """Deterministic JSON with one case per line."""
    data = build_conformance()

    def line(x):
        return json.dumps(x, ensure_ascii=False, sort_keys=True)

    parts = []
    for k in sorted(data):
        v = data[k]
        body = "[\n" + ",\n".join("  " + line(x) for x in v) + "\n ]" if isinstance(v, list) else line(v)
        parts.append(f' "{k}": {body}')
    return "{\n" + ",\n".join(parts) + "\n}\n"


def write_conformance(path=None) -> Path:
    p = Path(path) if path else bundled_conformance_path()
    p.write_text(conformance_json(), encoding="utf-8")
    return p
