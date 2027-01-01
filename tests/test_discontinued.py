"""Requests EPİAŞ stopped serving on 2027-01-01 are stopped before they are sent (eptr2.mapping.publication.DISCONTINUED)."""

import json
import sqlite3
from types import SimpleNamespace

import pytest

import eptr2.main as main
import eptr2.mapping.publication as publication
from eptr2 import EPTR2, TransparencyDiscontinuedError, set_allow_discontinued
from eptr2.archive import fill_archive
from eptr2.mapping import get_path_map

DAY = {"start_date": "2026-11-10", "end_date": "2026-11-10"}
ORG_CALLS = ["dam-clearing", "idm-qty", "bi-long", "bi-short"]


@pytest.fixture
def client(monkeypatch, tmp_path):
    for name in (publication.ALLOW_ENV_VAR, "EPTR2_ARCHIVE"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    monkeypatch.setattr(publication, "_allow_process_setting", None)
    monkeypatch.setattr(publication, "_process_setting", False)
    sent = []

    def transport(*a, **kw):
        sent.append(kw["call_body"])
        return SimpleNamespace(data=json.dumps({"items": [{"quantity": 1}]}).encode(), status=200)

    monkeypatch.setattr(main, "transparency_call", transport)
    eptr = EPTR2.__new__(EPTR2)  ## no __init__: it would log in
    eptr.check_renew_tgt = lambda **kw: None
    eptr.custom_aliases = {}
    eptr.path_map_keys = get_path_map(just_call_keys=True)
    eptr.root_phrase = "https://example.invalid"
    eptr.ssl_verify = True
    eptr.is_test = False
    eptr.tgt = "TGT-FAKE"
    eptr.tgt_exp = 9999999999
    eptr.recycle_tgt = False
    eptr.postprocess = False
    eptr.get_raw_response = False
    eptr.archive_path = str(tmp_path / "a.sqlite")
    return eptr, sent


def test_registry():
    keys = set(get_path_map(just_call_keys=True))
    assert set(publication.DISCONTINUED) <= keys and len(publication.DISCONTINUED) == 32
    assert sorted(k for k, v in publication.DISCONTINUED.items() if v["effect"] == "ignored") == sorted(ORG_CALLS)


@pytest.mark.parametrize("key", ORG_CALLS)
def test_org_id_is_stopped_and_the_market_total_is_not(client, key):
    eptr, sent = client
    with pytest.raises(TransparencyDiscontinuedError, match="whole market's figures.*allow_discontinued=True"):
        eptr.call(key, **DAY, org_id=195)
    assert sent == []
    eptr.call(key, **DAY)
    eptr.call(key, **DAY, org_id=None)
    assert len(sent) == 2


def test_removed_calls_are_stopped(client):
    eptr, sent = client
    with pytest.raises(TransparencyDiscontinuedError, match="removed 'mms'.*epdbp"):
        eptr.call("mms", **DAY)
    with pytest.raises(TransparencyDiscontinuedError, match="removed 'dam-list'"):
        eptr.call("dam-list", basin_name="Sakarya")
    assert sent == []


@pytest.mark.parametrize("scope", ["call", "client", "process", "env"])
def test_override(client, monkeypatch, scope):
    eptr, sent = client
    kw = {}
    if scope == "call":
        kw = {"allow_discontinued": True}
    elif scope == "client":
        eptr.allow_discontinued = True
    elif scope == "process":
        set_allow_discontinued(True)
    else:
        monkeypatch.setenv(publication.ALLOW_ENV_VAR, "1")
    eptr.call("idm-qty", **DAY, org_id=195, **kw)
    assert sent[0]["organizationId"] == 195 or sent[0]["organizationId"] == "195"
    ## the narrowest setting wins
    with pytest.raises(TransparencyDiscontinuedError):
        eptr.call("idm-qty", **DAY, org_id=195, allow_discontinued=False)


def test_composite_with_org_id_is_stopped(client):
    from eptr2.composite import get_dabi_idm_data

    eptr, sent = client
    with pytest.raises(TransparencyDiscontinuedError):
        get_dabi_idm_data("2026-11-10", "2026-11-10", eptr=eptr, org_id=195)
    assert sent == []


def test_archive_serves_only_rows_from_before_the_change(client, monkeypatch):
    eptr, sent = client
    eptr.archive = True
    with monkeypatch.context() as m:  ## archived while EPİAŞ still served it
        m.setattr(publication, "DISCONTINUED", {})
        eptr.call("idm-qty", **DAY, org_id=195)
    con = sqlite3.connect(eptr.archive_path)
    col = "fetched_at"
    table = next(t for (t,) in con.execute("select name from sqlite_master where type='table'").fetchall()
                 if col in [c[1] for c in con.execute(f"pragma table_info({t})")])

    def fetched(when):
        con.execute(f"update {table} set {col} = ?", (when,))
        con.commit()

    fetched("2026-12-20T10:00:00+00:00")
    assert eptr.call("idm-qty", **DAY, org_id=195)["items"] and len(sent) == 1
    fetched("2027-01-01T10:00:00+00:00")
    with pytest.raises(TransparencyDiscontinuedError):
        eptr.call("idm-qty", **DAY, org_id=195)
    ## a forced request is not stored over or next to real data
    eptr.call("idm-qty", start_date="2026-11-11", end_date="2026-11-11", org_id=195, allow_discontinued=True)
    assert con.execute(f"select count(*) from {table}").fetchone()[0] == 1
    con.close()


def test_fill_stops_at_once(client):
    eptr, sent = client
    s = fill_archive("idm-qty", "2026-10-01", "2026-11-30", eptr=eptr, org_id=195, pause=0)
    assert "no longer serves" in s["stopped"] and len(s["errors"]) == 1 and sent == []


def test_describe_and_schema_carry_it():
    from eptr2.agentic.discovery import describe_call

    assert describe_call("idm-qty")["discontinued"]["when_params"] == ["org_id"]
    assert describe_call("dam-list")["discontinued"]["effect"] == "removed"
    assert "discontinued" not in describe_call("mcp")
