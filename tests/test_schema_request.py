"""The schema's request description (api, parameters, per-call request) matches what eptr2 sends."""

import json
import warnings
from types import SimpleNamespace

import pytest

import eptr2.main as main
from eptr2 import EPTR2
from eptr2.agentic.schema import SCHEMA_FORMAT_VERSION, build_schema
from eptr2.mapping import get_optional_parameters, get_path_map, get_required_parameters
from eptr2.mapping.request import FIXED_PARAMS, PARAM_SPECS
from eptr2.processing.preprocess import preprocess_parameter

SAMPLE = {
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


@pytest.fixture(scope="module")
def schema():
    return json.loads(json.dumps(build_schema()))


@pytest.fixture
def client(monkeypatch):
    seen = {}

    def transport(*a, **kw):
        seen["body"] = kw.get("call_body")
        seen["method"] = kw.get("call_method")
        return SimpleNamespace(data=b'{"items": []}', status=200)

    monkeypatch.setattr(main, "transparency_call", transport)
    eptr = EPTR2.__new__(EPTR2)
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
    )
    eptr.check_renew_tgt = lambda **k: None
    return eptr, seen


def test_format_version_and_sections(schema):
    assert schema["schema_format_version"] == SCHEMA_FORMAT_VERSION == "2.2"
    api = schema["api"]
    assert api["base_url"] == "https://seffaflik.epias.com.tr"
    assert api["auth"]["url"].endswith("/cas/v1/tickets")
    assert api["request"]["headers"]["TGT"]
    assert api["date_format_sent"] == "YYYY-MM-DDT00:00:00+03:00"
    assert set(schema["parameters"]) == set(PARAM_SPECS)
    for name, spec in schema["parameters"].items():
        assert spec["type"] in {"date", "datetime", "integer", "string", "boolean", "array"}, name
        assert spec["label"], name


def test_every_parameter_of_every_call_is_described(schema):
    used = set()
    for key, ep in schema["endpoints"].items():
        fixed = FIXED_PARAMS.get(key, {})
        params = set(ep["required_params"]) | set(ep["optional_params"])
        assert set(ep["request"]["fields"]) == params - set(fixed), key
        assert set(ep["request"].get("fixed_params", {})) == set(fixed), key
        used |= params
        if ep["call_method"] == "GET":
            assert ep["request"]["fields"] == {}, key
    assert used == set(schema["parameters"])


@pytest.mark.parametrize("key", sorted(get_path_map(just_call_keys=True)))
def test_body_matches_the_schema(schema, client, key):
    """Each call's body has exactly the fields the schema names, values formatted by type."""
    eptr, seen = client
    ep = schema["endpoints"][key]
    req = ep["request"]
    params = get_required_parameters(key) + get_optional_parameters(key)
    given = {p: SAMPLE.get(p, 7) for p in params if p not in req.get("fixed_params", {})}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        eptr.call(key, allow_discontinued=True, **given)
    body = seen["body"]
    assert seen["method"] == ep["call_method"]

    expected = {}
    for p, field in req["fields"].items():
        spec = schema["parameters"][p]
        value = given[p]
        if spec["type"] == "date":
            value = value[:10] + "T00:00:00+03:00"
        elif spec["type"] == "array":
            value = [str(v) for v in value]
        for f in field if isinstance(field, list) else [field]:
            expected[f] = value
    for p, fixed in req.get("fixed_params", {}).items():
        expected[fixed["field"]] = fixed["value"]
    expected.update(req.get("body_extras", {}))
    assert body == expected


def test_defaults_fill_missing_required_parameters(schema, client):
    eptr, seen = client
    eptr.call("kgup", start_date="2026-01-05", end_date="2026-01-05")
    assert seen["body"]["region"] == schema["parameters"]["region"]["default"] == "TR1"


def test_enums_are_enforced():
    assert preprocess_parameter("price_type", None) == "SMP"
    with pytest.raises(Exception, match="price_type must be one of MCP, SMP"):
        preprocess_parameter("price_type", "PTF")
    with pytest.raises(Exception, match="point_type must be one of INPUT, OUTPUT"):
        preprocess_parameter("point_type", None)
    with pytest.raises(Exception, match="cannot be longer than 1000"):
        preprocess_parameter("org_ids", list(range(1001)))


def test_urls_and_headers_match_the_library(schema):
    from eptr2.main import build_call_url
    from eptr2.mapping.path import get_total_path

    api = schema["api"]
    for key, ep in schema["endpoints"].items():
        url = api["url"].format(base_url=api["base_url"], call_path=ep["call_path"])
        assert url == build_call_url(get_total_path(key), api["base_url"]), key
    assert api["auth"]["url"] == "https://giris.epias.com.tr/cas/v1/tickets"
    assert api["auth"]["test_url"] == "https://giris-prp.epias.com.tr/cas/v1/tickets"
    assert api["request"]["headers"]["Content-Type"] == "application/json"
    assert set(api["parameter_types"]) == {"date", "datetime", "integer", "string", "boolean", "array"}


def test_library_sends_the_schema_urls_and_headers(monkeypatch):
    """transparency_call and the login read eptr2.mapping.request.API."""
    seen = {}

    class Http:
        def __init__(self, *a, **k):
            pass

        def request(self, method, url, body=None, headers=None, **kw):
            seen.setdefault("calls", []).append((method, url, headers))
            return SimpleNamespace(status=200, data=b"TGT-1" if "cas" in url else b'{"items": [1]}')

    monkeypatch.setattr(main.urllib3, "PoolManager", Http)
    main.transparency_call(call_path="electricity-service/v1/markets/dam/data/mcp", call_method="POST", call_body={}, tgt="T")
    method, url, headers = seen["calls"][-1]
    assert url == "https://seffaflik.epias.com.tr/electricity-service/v1/markets/dam/data/mcp"
    assert headers == {"Content-Type": "application/json", "TGT": "T"}

    eptr = EPTR2.__new__(EPTR2)
    eptr.__dict__.update(username="u", password="p", is_test=True, ssl_verify=True, recycle_tgt=False)
    eptr.get_tgt()
    method, url, headers = seen["calls"][-1]
    assert (method, url) == ("POST", "https://giris-prp.epias.com.tr/cas/v1/tickets")
    assert headers == {"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
