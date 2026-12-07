"""eptr2.archive.fill_archive: backfilling the experimental local archive."""

import json
from datetime import date
from types import SimpleNamespace

import pytest

import eptr2.archive as archive
import eptr2.main as main
from eptr2.archive import archive_info, clear_archive, fill_archive
from eptr2.mapping import settle

import importlib.util
import pathlib

_spec = importlib.util.spec_from_file_location(
    "_local_archive_tests", pathlib.Path(__file__).with_name("test_local_archive.py")
)
_local = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_local)
_client = _local._client
_isolate = _local._isolate  ## autouse fixture: isolated settings and environment

TODAY = date(2026, 12, 7)


@pytest.fixture(autouse=True)
def _today(monkeypatch):
    monkeypatch.setattr(settle, "today_istanbul", lambda: TODAY)


class Transport:
    """Fake EPİAŞ: one record per request unless told otherwise."""

    def __init__(self, items=None, reject_months=False, fail=False, body=None):
        self.items = items
        self.reject_months = reject_months
        self.fail = fail
        self.body = body
        self.bodies = []

    @property
    def n(self):
        return len(self.bodies)

    def __call__(self, *a, **kw):
        body = kw.get("call_body") or {}
        self.bodies.append(body)
        if self.fail:
            raise Exception("Request failed with status code: 500\nboom")
        if self.reject_months and body.get("startDate", "")[:10] != body.get("endDate", "")[:10]:
            raise Exception("Request failed with status code: 400\n{}")
        if self.body is not None:
            return SimpleNamespace(data=self.body, status=200)
        items = [{"date": "2026-01-05T00:00:00+03:00", "x": 1}] if self.items is None else self.items
        return SimpleNamespace(data=json.dumps({"items": items}).encode(), status=200)


def _ranges(t):
    return [(b.get("startDate", "")[:10], b.get("endDate", "")[:10]) for b in t.bodies]


def _setup(monkeypatch, tmp_path, t, **attrs):
    eptr = _client(monkeypatch, t, **attrs)
    return eptr, str(tmp_path / "a.sqlite")


def test_whole_months_then_rerun_needs_no_network_or_login(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("mcp", "2026-01-01", "2026-03-31", eptr=eptr, path=path)
    assert _ranges(t) == [("2026-01-01", "2026-01-31"), ("2026-02-01", "2026-02-28"), ("2026-03-01", "2026-03-31")]
    assert (s["stored"], s["requests"], s["stopped"]) == (3, 3, None)
    renewals = eptr.renewals
    s = fill_archive("ptf", "2026-01-01", "2026-03-31", eptr=eptr, path=path)  ## alias
    assert (t.n, eptr.renewals, s["archived"], s["requests"]) == (3, renewals, 3, 0)
    ## The archived months answer ordinary calls of the same months.
    eptr.call("mcp", start_date="2026-02-01", end_date="2026-02-28", archive=True, archive_path=path)
    assert t.n == 3


def test_partial_months_go_by_day(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    fill_archive("mcp", "2026-01-30", "2026-03-02", eptr=eptr, path=path)
    assert _ranges(t) == [
        ("2026-01-30", "2026-01-30"),
        ("2026-01-31", "2026-01-31"),
        ("2026-02-01", "2026-02-28"),
        ("2026-03-01", "2026-03-01"),
        ("2026-03-02", "2026-03-02"),
    ]


def test_by_day(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("mcp", "2026-01-01", "2026-01-03", eptr=eptr, path=path, by="day")
    assert s["stored"] == 3 and len(set(_ranges(t))) == 3


def test_settle_window_is_not_fetched(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    ## mcp settles 2 days after its end date: on 2026-12-07, up to 2026-12-05
    s = fill_archive("mcp", "2026-11-01", "2026-12-31", eptr=eptr, path=path)
    assert _ranges(t)[0] == ("2026-11-01", "2026-11-30")
    assert _ranges(t)[1:] == [(f"2026-12-0{d}", f"2026-12-0{d}") for d in range(1, 6)]
    assert (s["stored"], s["not_settled"]) == (6, 26)
    ## Month-rule calls are not split: the whole month waits
    t2 = Transport()
    eptr2_, _ = _setup(monkeypatch, tmp_path, t2)
    s = fill_archive("uevm", "2026-10-01", "2026-10-31", eptr=eptr2_, path=path)
    assert (t2.n, s["not_settled"]) == (0, 1)


def test_empty_requests_are_recorded_and_skipped(monkeypatch, tmp_path):
    t = Transport(items=[])
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("idm-qty", "2026-01-01", "2026-02-28", eptr=eptr, path=path, org_id=123)
    assert (s["empty"], s["requests"]) == (2, 2)
    assert archive_info(path)["calls"]["idm-qty"]["empty_checked"] == 2
    ## Empty responses are still not archived: an ordinary call fetches again
    eptr.call("idm-qty", start_date="2026-01-01", end_date="2026-01-31", org_id=123, archive=True, archive_path=path)
    assert t.n == 3
    s = fill_archive("idm-qty", "2026-01-01", "2026-02-28", eptr=eptr, path=path, org_id=123)
    assert (s["empty"], s["requests"], t.n) == (2, 0, 3)
    ## Another organization is another request
    s = fill_archive("idm-qty", "2026-01-01", "2026-01-31", eptr=eptr, path=path, org_id=456)
    assert s["requests"] == 1
    s = fill_archive("idm-qty", "2026-01-01", "2026-02-28", eptr=eptr, path=path, org_id=123, recheck_empty=True)
    assert s["requests"] == 2
    assert clear_archive(path, call_key="idm-qty") == 0
    assert archive_info(path)["calls"] == {}


def test_rejected_month_switches_to_days(monkeypatch, tmp_path):
    t = Transport(reject_months=True)
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("mcp", "2026-01-01", "2026-02-28", eptr=eptr, path=path)
    assert s["stored"] == 31 + 28 and s["failed"] == 0
    ## one rejected month, then days only
    assert t.n == 1 + 31 + 28
    assert _ranges(t)[0] == ("2026-01-01", "2026-01-31")


def test_idm_log_defaults_to_days(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    fill_archive("idm-log", "2026-01-01", "2026-01-02", eptr=eptr, path=path)
    assert t.n == 2


def test_consecutive_failures_stop_the_run(monkeypatch, tmp_path):
    t = Transport(fail=True)
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("mcp", "2026-01-01", "2026-12-01", eptr=eptr, path=path, max_errors=3)
    assert (t.n, s["failed"]) == (3, 3)
    assert s["stopped"] == "3 consecutive failed requests"
    assert s["errors"][0].startswith("2026-01-01..2026-01-31: Request failed with status code: 500")


def test_non_json_body_is_a_failure(monkeypatch, tmp_path):
    t = Transport(body=b"<html>firewall</html>")
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("mcp", "2026-01-01", "2026-01-31", eptr=eptr, path=path)
    assert s["failed"] == 1 and s["stored"] == 0
    assert archive_info(path)["rows"] == 0


def test_overwrite_refetches_and_environment_cannot_force_it(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    fill_archive("mcp", "2026-01-01", "2026-01-31", eptr=eptr, path=path)
    monkeypatch.setenv("EPTR2_ARCHIVE_OVERWRITE", "1")
    s = fill_archive("mcp", "2026-01-01", "2026-01-31", eptr=eptr, path=path)
    assert (t.n, s["archived"]) == (1, 1)
    s = fill_archive("mcp", "2026-01-01", "2026-01-31", eptr=eptr, path=path, overwrite=True)
    assert (t.n, s["stored"]) == (2, 1)


def test_client_archive_settings_do_not_matter(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t, archive=False)
    s = fill_archive("mcp", "2026-01-01", "2026-01-31", eptr=eptr, path=path)
    assert s["stored"] == 1 and archive_info(path)["rows"] == 1


def test_single_date_and_period_calls(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("rt-gen-bulk", "2026-01-01", "2026-01-03", eptr=eptr, path=path, pp_ids=[1])
    assert s["stored"] == 3
    with pytest.raises(ValueError, match="only be filled by day"):
        fill_archive("rt-gen-bulk", "2026-01-01", "2026-01-03", eptr=eptr, path=path, by="month", pp_ids=[1])
    n = t.n
    s = fill_archive("dam-clearing-org-list", "2026-01-15", "2026-03-10", eptr=eptr, path=path)
    assert (s["stored"], t.n - n) == (3, 3)
    assert [b.get("period", "")[:10] for b in t.bodies[n:]] == ["2026-01-01", "2026-02-01", "2026-03-01"]


@pytest.mark.parametrize(
    "key, kwargs, message",
    [
        ("pp-list", {}, "no date parameter"),
        ("page-update-date", {}, "never archived"),
        ("supply-demand", {}, "cannot be filled by date"),
        ("mcp", {"date": "2026-01-01"}, "sets"),
        ("mcp", {"archive_overwrite": True}, "sets"),
        ("mcp", {"by": "week"}, "by must be"),
    ],
)
def test_rejected_before_any_request(monkeypatch, tmp_path, key, kwargs, message):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    with pytest.raises(ValueError, match=message):
        fill_archive(key, "2026-01-01", "2026-01-31", eptr=eptr, path=path, **kwargs)
    assert t.n == 0 and eptr.renewals == 0


def test_start_after_end(monkeypatch, tmp_path):
    eptr, path = _setup(monkeypatch, tmp_path, Transport())
    with pytest.raises(ValueError, match="after"):
        fill_archive("mcp", "2026-02-01", "2026-01-01", eptr=eptr, path=path)


def test_interrupt_returns_the_summary(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    seen = []

    def progress(label, outcome):
        seen.append((label, outcome))
        if len(seen) == 2:
            raise KeyboardInterrupt

    s = fill_archive("mcp", "2026-01-01", "2026-06-30", eptr=eptr, path=path, progress=progress)
    assert s["stopped"] == "interrupted" and s["stored"] == 2
    assert seen[0] == ("2026-01-01..2026-01-31", "stored")
    ## Resume: the two months are archived
    s = fill_archive("mcp", "2026-01-01", "2026-06-30", eptr=eptr, path=path)
    assert (s["archived"], s["stored"]) == (2, 4)


def test_probe_option_is_reserved():
    assert "_archive_probe" in main.RESERVED_CALL_OPTIONS
    assert archive.DAY_ONLY_CALLS == frozenset({"idm-log"})


def test_request_limit_then_continue(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("mcp", "2026-01-01", "2026-06-30", eptr=eptr, path=path, max_requests=4)
    assert (t.n, s["stored"]) == (4, 4) and s["stopped"].startswith("request limit (4)")
    s = fill_archive("mcp", "2026-01-01", "2026-06-30", eptr=eptr, path=path, max_requests=4)
    assert (t.n, s["archived"], s["stored"], s["stopped"]) == (6, 4, 2, None)


## --- CLI and MCP surfaces ---------------------------------------------------


def _cli(capsys, *argv):
    from eptr2 import cli

    code = cli.main(list(argv))
    out = capsys.readouterr()
    return code, out.out, out.err


def test_cli_fill_info_clear(monkeypatch, tmp_path, capsys):
    import eptr2 as eptr2_pkg

    t = Transport()
    eptr = _client(monkeypatch, t)
    monkeypatch.setattr(eptr2_pkg, "EPTR2", lambda **kw: eptr)
    path = str(tmp_path / "cli.sqlite")

    code, out, err = _cli(
        capsys, "archive", "fill", "ptf", "--start-date", "2026-01-01", "--end-date", "2026-02-28",
        "--path", path, "--no-dotenv",
    )
    summary = json.loads(out)
    assert code == 0 and (summary["call_key"], summary["stored"]) == ("mcp", 2)
    assert "mcp 2026-01-01..2026-01-31: stored" in err

    code, out, _ = _cli(
        capsys, "archive", "fill", "idm-qty", "--start-date", "2026-01-01", "--end-date", "2026-01-31",
        "--path", path, "-p", "org_id=123", "--max-requests", "0",
    )
    assert code == 1 and json.loads(out)["stopped"].startswith("request limit")

    code, out, _ = _cli(capsys, "archive", "info", "--path", path, "--format", "json")
    assert code == 0 and json.loads(out)["calls"]["mcp"]["rows"] == 2
    code, out, _ = _cli(capsys, "archive", "info", "--path", path)
    assert code == 0 and "mcp" in out and "2026-02-28" in out

    code, _, err = _cli(capsys, "archive", "clear", "--path", path)
    assert code == 2 and "--all" in err
    code, out, _ = _cli(capsys, "archive", "clear", "--path", path, "--call-key", "mcp")
    assert code == 0 and json.loads(out) == {"deleted": 2}


@pytest.mark.parametrize(
    "argv, message",
    [
        (("archive", "fill", "nope-key"), "Unknown call key"),
        (("archive", "fill", "pp-list"), "no date parameter"),
        (("archive", "fill", "mcp", "-p", "bad"), "expected key=value"),
    ],
)
def test_cli_fill_rejects_before_login(monkeypatch, capsys, argv, message):
    import eptr2 as eptr2_pkg

    def no_client(**kw):
        raise AssertionError("client created")

    monkeypatch.setattr(eptr2_pkg, "EPTR2", no_client)
    code, out, err = _cli(capsys, *argv, "--start-date", "2026-01-01", "--end-date", "2026-01-02")
    assert code == 2 and out == "" and message in err


def test_cli_call_archive_flags(monkeypatch, tmp_path, capsys):
    import eptr2 as eptr2_pkg

    t = Transport()
    eptr = _client(monkeypatch, t)
    monkeypatch.setattr(eptr2_pkg, "EPTR2", lambda **kw: eptr)
    path = str(tmp_path / "call.sqlite")
    argv = ("call", "mcp", "--start-date", "2026-01-05", "--end-date", "2026-01-05", "--archive", "--archive-path", path)
    assert _cli(capsys, *argv)[0] == 0
    assert _cli(capsys, *argv)[0] == 0
    assert t.n == 1
    assert _cli(capsys, *argv, "--archive-overwrite")[0] == 0
    assert t.n == 2


def test_mcp_archive_info_needs_no_credentials(monkeypatch, tmp_path):
    from eptr2.mcp import server

    if not server.MCP_AVAILABLE:
        pytest.skip("fastmcp is not installed")

    def no_client():
        raise AssertionError("client created")

    monkeypatch.setattr(server, "_get_eptr_client", no_client)
    out = json.loads(server.get_eptr2_archive_info(str(tmp_path / "none.sqlite")))
    assert out["exists"] is False and out["calls"] == {}
    out = json.loads(server.fill_eptr2_archive("pp-list", "2026-01-01", "2026-01-02"))
    assert "no date parameter" in out["error"]
    out = json.loads(server.fill_eptr2_archive("nope-key", "2026-01-01", "2026-01-02"))
    assert "Unknown call key" in out["error"]


def test_numbers_as_text_share_a_row(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    fill_archive("dam-clearing", "2026-01-01", "2026-01-31", eptr=eptr, path=path, org_id="123")
    eptr.call("dam-clearing", start_date="2026-01-01", end_date="2026-01-31", org_id=123, archive=True, archive_path=path)
    assert t.n == 1
    assert archive.canonical_body({"a": "123", "b": ["7", "x"], "c": "0123", "d": "0", "e": True}) == {
        "a": 123, "b": [7, "x"], "c": "0123", "d": 0, "e": True
    }


def test_start_date_calls_go_by_day_unless_monthly_lists(monkeypatch, tmp_path):
    t = Transport()
    eptr, path = _setup(monkeypatch, tmp_path, t)
    s = fill_archive("interim-mcp", "2026-01-01", "2026-01-03", eptr=eptr, path=path)
    assert s["stored"] == 3
    with pytest.raises(ValueError, match="only be filled by day"):
        fill_archive("interim-mcp", "2026-01-01", "2026-01-03", eptr=eptr, path=path, by="month")
    n = t.n
    s = fill_archive("uevcb-list-bulk", "2026-01-10", "2026-02-20", eptr=eptr, path=path, org_ids=[1])
    assert (s["stored"], t.n - n) == (2, 2)
    assert [b.get("startDate", "")[:10] for b in t.bodies[n:]] == ["2026-01-01", "2026-02-01"]


def test_empty_record_made_inside_a_window_does_not_count(monkeypatch, tmp_path):
    t = Transport(items=[])
    eptr, path = _setup(monkeypatch, tmp_path, t)
    monkeypatch.setattr(archive, "fetched_day_istanbul", lambda dt: TODAY)  ## records are made "today"
    ## A fill on 2026-12-07 with a 0-day default records 2026-12-06 as empty
    archive.set_archive(settle_days=0)
    s = fill_archive("smp", "2026-12-06", "2026-12-06", eptr=eptr, path=path)
    assert s["empty"] == 1
    archive.set_archive(settle_days=None)
    ## Under the default 2-day window that record was made too early: on 2026-12-09
    ## the day is requested again
    monkeypatch.setattr(settle, "today_istanbul", lambda: date(2026, 12, 9))
    s = fill_archive("smp", "2026-12-06", "2026-12-06", eptr=eptr, path=path)
    assert (s["requests"], t.n) == (1, 2)


def test_unknown_key(monkeypatch, tmp_path):
    eptr, path = _setup(monkeypatch, tmp_path, Transport())
    with pytest.raises(ValueError, match="Unknown call key 'nope'"):
        fill_archive("nope", "2026-01-01", "2026-01-02", eptr=eptr, path=path)
