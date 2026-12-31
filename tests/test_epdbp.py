"""epdbp: Dâhilî Bilgi Platformu client (experimental). Hosts, bare GET, end-of-day date, paging, tables, schema."""

import json
from types import SimpleNamespace

import pytest
import urllib3

import eptr2.main as main
from epdbp import EPDBP
from epdbp.client import build_body, format_param
from epdbp.schema import SCHEMA_PATH, build_schema
from epdbp.spec import API, CALLS, PARAMS
from eptr2.mapping import get_path_map


def _client(**extra):
    """An EPDBP without login: a stub auth with a fixed ticket."""
    d = EPDBP.__new__(EPDBP)
    d.__dict__.update(
        is_test=True,
        root_phrase=API["test_base_url"],
        postprocess=True,
        connect_timeout=10.0,
        read_timeout=60.0,
        retry_attempts=1,
        ssl_verify=True,
        auth=SimpleNamespace(tgt="T", check_renew_tgt=lambda: None, note_request=lambda: None),
    )
    d.__dict__.update(extra)
    return d


def _notice(i):
    return {
        "messageId": f"m{i}",
        "eventStatus": {"id": 1, "value": "ACTIVE", "localizations": []},
        "typeOfEvent": {"id": 1, "value": "ELECTRIC_PRODUCTION", "localizations": []},
        "typeOfUnavailability": None,
        "startTime": "2026-12-15T10:00:00+03:00",
        "endTime": "2026-12-16T15:00:00+03:00",
        "uevcbList": [{"id": 1, "name": "U"}],
        "messageTimelineDtoList": [{"unavailableCapacity": 1.0}],
    }


class Http:
    """A fake urllib3 pool: records requests, serves `total` notices in pages."""

    calls = []
    total = 0

    def __init__(self, *a, **k):
        pass

    def request(self, method, url, body=None, headers=None, **kw):
        Http.calls.append({"method": method, "url": url, "body": body, "headers": headers})
        if url.endswith("/message/list"):
            page = json.loads(body)["page"]
            n0 = (page["number"] - 1) * page["size"]
            items = [_notice(i) for i in range(n0, min(n0 + page["size"], Http.total))]
            data = {"body": {"content": {"items": items, "page": {"number": page["number"], "size": page["size"], "total": Http.total}}}}
        elif url.endswith("/message/info"):
            data = {"body": {"content": [_notice(0)]}}
        elif url.endswith("/organization/list"):
            data = {"body": {"content": {"items": [{"id": 396, "name": "AKSA"}]}}}
        else:
            data = {"body": {"content": [{"marketType": {"id": 1, "value": "ELECTRIC"}, "typeOfEventList": [{"id": 1, "value": "ELECTRIC_PRODUCTION"}]}]}}
        return SimpleNamespace(status=200, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})


@pytest.fixture
def http(monkeypatch):
    Http.calls = []
    Http.total = 0
    monkeypatch.setattr(main.urllib3, "PoolManager", Http)
    return Http


def test_eptr2_has_no_dbp_calls():
    assert not [k for k in get_path_map(just_call_keys=True) if k.startswith("dbp")]


def test_messages_go_to_the_dbp_host_with_all_pages(http):
    http.total = 230
    df = _client().messages("2026-12-01", "2026-12-31", org_ids=["396"], event_types=["1"])
    assert len(df) == 230 and df["messageId"].is_unique
    assert [json.loads(c["body"])["page"] for c in http.calls] == [{"number": n, "size": 100} for n in (1, 2, 3)]
    first = http.calls[0]
    assert first["url"] == "https://dahilibilgi-prp.epias.com.tr/iip-service/v1/message/list"
    assert first["headers"] == {"Content-Type": "application/json", "TGT": "T"}
    body = json.loads(first["body"])
    assert body["startDate"] == "2026-12-01T00:00:00+03:00"
    assert body["endDate"] == "2026-12-31T23:59:59+03:00"  ## the whole last day
    assert body["organizationId"] == [396] and body["typeOfEvent"] == [1]
    assert df.loc[0, "eventStatus"] == "ACTIVE" and df.loc[0, "eventStatusId"] == 1
    assert df.loc[0, "uevcbId"] == 1 and df.loc[0, "uevcbName"] == "U"
    assert df.loc[0, "unavailableCapacity"] == 1.0


def test_raw_and_unprocessed_results_of_a_paged_call(http):
    http.total = 150
    d = _client()
    raw = d.call("messages", start_date="2026-12-01", end_date="2026-12-31", postprocess=False)
    assert len(raw["body"]["content"]["items"]) == 150
    assert raw["body"]["content"]["page"] == {"number": 1, "size": 150, "total": 150}
    assert len(d.call("messages", start_date="2026-12-01", end_date="2026-12-31", get_raw_response=True)) == 2


def test_empty_result_makes_one_request(http):
    assert len(_client().messages("2026-12-01", "2026-12-01")) == 0 and len(http.calls) == 1


def test_get_sends_no_body_and_no_content_type(http):
    df = _client().org_list()
    call = http.calls[-1]
    assert call["method"] == "GET" and call["body"] is None and call["headers"] == {"TGT": "T"}
    assert df.loc[0, "id"] == 396
    assert _client().event_types().to_dict("records") == [
        {"marketType": "ELECTRIC", "marketTypeId": 1, "typeOfEvent": "ELECTRIC_PRODUCTION", "typeOfEventId": 1}
    ]


def test_latest_messages_default_market_type(http):
    _client().latest_messages()
    assert json.loads(http.calls[-1]["body"]) == {"marketTypeId": 1}


def test_transparency_get_is_unchanged(http):
    main.transparency_call(call_path="electricity-service/v1/generation/data/powerplant-list", call_method="GET", call_body={}, tgt="T")
    assert http.calls[-1]["headers"] == {"Content-Type": "application/json", "TGT": "T"}
    assert http.calls[-1]["body"] == "{}"


def test_hosts():
    assert API["base_url"] == "https://dahilibilgi.epias.com.tr"
    assert API["test_base_url"] == "https://dahilibilgi-prp.epias.com.tr"
    assert _client(root_phrase="https://dbp.example/").url("org-list") == "https://dbp.example/iip-service/v1/organization/list"


def test_html_page_with_200_is_an_error(monkeypatch):
    class Blocked(Http):
        def request(self, method, url, body=None, headers=None, **kw):
            return SimpleNamespace(status=200, data=b"<html>Erisim Talebiniz Engellendi.</html>", headers={"Content-Type": "text/html; charset=utf-8"})

    monkeypatch.setattr(main.urllib3, "PoolManager", Blocked)
    with pytest.raises(Exception, match="HTML page instead of JSON"):
        _client().org_list()


def test_unreachable_host_raises_a_connection_error(monkeypatch):
    class Down(Http):
        def request(self, method, url, body=None, headers=None, **kw):
            raise urllib3.exceptions.MaxRetryError(None, url, "name resolution failed")

    monkeypatch.setattr(main.urllib3, "PoolManager", Down)
    with pytest.raises(ConnectionError, match="dahilibilgi.epias.com.tr.*root_phrase"):
        _client(root_phrase=API["base_url"]).org_list()


def test_parameters_are_checked():
    assert format_param("event_status", "2") == 2
    assert format_param("event_types", ["1", 6]) == [1, 6]
    with pytest.raises(ValueError, match="market_type must be one of 1, 2, 3"):
        format_param("market_type", 4)
    with pytest.raises(ValueError, match="does not accept"):
        build_body("messages", {"start_date": "2026-12-01", "end_date": "2026-12-01", "orgIds": [1]})
    assert build_body("latest-messages", {}) == {"marketTypeId": 1}


def test_every_call_parameter_is_described():
    used = {p for c in CALLS.values() for p in c["required"] + c["optional"]}
    assert used == set(PARAMS)
    for key, call in CALLS.items():
        if call["method"] == "GET":
            assert call["required"] == call["optional"] == [], key


def test_schema_is_current_and_describes_the_requests():
    schema = json.loads(json.dumps(build_schema()))
    assert json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) == schema, "run: python -m epdbp.schema"
    ep = schema["endpoints"]["messages"]
    assert ep["fields"]["org_ids"] == "organizationId"
    assert ep["end_of_day"] == ["end_date"] and ep["paging"]["max_size"] == 100
    assert ep["records"] == ["body", "content", "items"]
    assert schema["api"]["get_headers"] == {"TGT": "<ticket granting ticket>"}


def test_test_client_keeps_its_own_ticket_file(tmp_path):
    from epdbp.client import TEST_TGT_FILE, auth_class
    from eptr2 import EPTR2

    assert auth_class(False) is EPTR2
    test_auth = auth_class(True).__new__(auth_class(True))
    prod_auth = EPTR2.__new__(EPTR2)
    test_auth.tgt_dir_path = prod_auth.tgt_dir_path = str(tmp_path)
    assert test_auth.tgt_file_path() == str(tmp_path / TEST_TGT_FILE)
    assert prod_auth.tgt_file_path() == str(tmp_path / ".eptr2-tgt")


def _timeline_notice():
    n = _notice(0)
    n["unavailableCapacity"] = None
    n["uevcbList"] = [{"id": 1, "name": "A", "eic": "E1", "statusId": None}, {"id": 2, "name": "B", "eic": "E2", "statusId": None}]
    n["messageTimelineDtoList"] = [
        {"unavailableCapacity": 10.0, "availableCapacity": 43.0, "startTime": "S1", "endTime": "E1"},
        {"unavailableCapacity": 20.0, "availableCapacity": 33.0, "startTime": "S2", "endTime": "E2"},
    ]
    return {"body": {"content": [n]}}


def test_timeline_rows_are_plain():
    from epdbp.postprocess import rows

    by_period = rows(_timeline_notice(), "latest-messages")
    assert [(r["periodStart"], r["periodEnd"], r["unavailableCapacity"], r["availableCapacity"]) for r in by_period] == [
        ("S1", "E1", 10.0, 43.0),
        ("S2", "E2", 20.0, 33.0),
    ]
    by_notice = rows(_timeline_notice(), "latest-messages", timeline=False)
    assert len(by_notice) == 1 and by_notice[0]["periodCount"] == 2 and by_notice[0]["unavailableCapacity"] is None
    for r in by_period + by_notice:
        assert r["uevcbId"] == "1, 2" and r["uevcbName"] == "A, B" and r["uevcbEic"] == "E1, E2"
        assert "uevcbStatusId" not in r and "messageTimelineDtoList" not in r and "uevcbList" not in r
        assert not [v for v in r.values() if isinstance(v, (list, dict))]


def test_notice_with_one_or_no_period():
    from epdbp.postprocess import rows

    one = _timeline_notice()
    one["body"]["content"][0]["messageTimelineDtoList"].pop()
    (r,) = rows(one, "latest-messages", timeline=False)
    assert (r["periodCount"], r["periodStart"], r["unavailableCapacity"]) == (1, "S1", 10.0)
    none = _timeline_notice()
    none["body"]["content"][0]["messageTimelineDtoList"] = []
    none["body"]["content"][0]["uevcbList"] = []
    (r,) = rows(none, "latest-messages")
    assert r["periodStart"] is None and r["unavailableCapacity"] is None
    assert "uevcbList" not in r and "uevcbId" not in r
    none["body"]["content"][0]["uevcbList"] = None
    (r,) = rows(none, "latest-messages")
    assert "uevcbList" not in r


def test_messages_timeline_false(http):
    http.total = 3
    df = _client().messages("2026-12-01", "2026-12-31", timeline=False)
    assert len(df) == 3 and (df["periodCount"] == 1).all()


def test_alias_package_has_no_code_and_requires_eptr2():
    import tomllib
    from pathlib import Path

    alias = tomllib.loads((Path(__file__).parents[1] / "packaging" / "epdbp" / "pyproject.toml").read_text())
    version = alias["project"]["version"]
    assert alias["project"]["name"] == "epdbp"
    assert alias["tool"]["hatch"]["build"]["targets"]["wheel"]["bypass-selection"] is True  ## no epdbp module here
    assert alias["project"]["dependencies"] == [f"eptr2>={version}"]
    assert alias["project"]["optional-dependencies"]["dataframe"] == [f"eptr2[dataframe]>={version}"]


class Renewing:
    """A stub auth that hands out a new ticket when renewal is forced."""

    def __init__(self):
        self.tgt, self.renewals = "OLD", 0

    def check_renew_tgt(self, force_renew_tgt=False, **kw):
        if force_renew_tgt:
            self.renewals += 1
            self.tgt = f"NEW{self.renewals}"

    def note_request(self):
        pass


class Refusing(Http):
    """Answers 401 to every ticket except the accepted ones."""

    accepted = {"NEW1"}

    def request(self, method, url, body=None, headers=None, **kw):
        if headers.get("TGT") not in Refusing.accepted:
            Http.calls.append({"method": method, "url": url, "body": body, "headers": headers})
            data = {"status": "401 UNAUTHORIZED", "errors": [{"errorCode": "AUTH018"}], "body": {}}
            return SimpleNamespace(status=401, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        return super().request(method, url, body=body, headers=headers, **kw)


def test_refused_ticket_is_renewed_once(monkeypatch):
    Http.calls = []
    monkeypatch.setattr(main.urllib3, "PoolManager", Refusing)
    auth = Renewing()
    df = _client(auth=auth).org_list()
    assert len(df) == 1 and auth.renewals == 1
    assert [c["headers"]["TGT"] for c in Http.calls] == ["OLD", "NEW1"]


def test_ticket_refused_again_raises(monkeypatch):
    Http.calls = []
    monkeypatch.setattr(main.urllib3, "PoolManager", Refusing)
    monkeypatch.setattr(Refusing, "accepted", set())
    auth = Renewing()
    with pytest.raises(Exception, match="401"):
        _client(auth=auth).org_list()
    assert auth.renewals == 1 and len(Http.calls) == 2  ## one renewal, no loop
