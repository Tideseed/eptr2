"""Schema format 2.2 (responses, date ranges, quirks), the conformance file, and login errors that hide the answer."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import eptr2.main as main
from eptr2 import EPTR2
from eptr2.agentic import conformance, describe_call
from eptr2.agentic.schema import build_schema
from eptr2.cli import main as cli_main
from eptr2.mapping import limits, response

REPO = Path(__file__).resolve().parents[1]
GUIDE = REPO / "docs" / "ai-integration" / "other-languages.md"


@pytest.fixture(scope="module")
def schema():
    return json.loads(json.dumps(build_schema()))


@pytest.fixture(scope="module")
def cases():
    return json.loads(conformance.load_bundled_conformance())


def _check_node(node, where):
    assert node["type"] in {"object", "array", "string", "number", "integer", "boolean"}, where
    for name, field in node.get("fields", {}).items():
        _check_node(field, f"{where}.{name}")
    if node["type"] == "array":
        _check_node(node["items"], where + "[]")


def test_every_call_describes_its_response(schema):
    for key, ep in schema["endpoints"].items():
        res = ep["response"]
        assert res["records"] is None or isinstance(res["records"], str), key
        _check_node(res["record"], key)
        for name, node in res.get("other", {}).items():
            _check_node(node, f"{key}.{name}")
        assert "page" not in res.get("other", {}), key
    ends = schema["endpoints"]
    assert ends["mcp"]["response"]["records"] == "items"
    assert ends["mcp"]["response"]["record"]["fields"]["price"]["type"] == "number"
    assert ends["ren-capacity"]["response"]["records"] == "installedCapacities"
    assert "statisticsDto" in ends["ren-capacity"]["response"]["other"]
    assert ends["basin-list"]["response"] == {"records": "", "record": {"type": "string"}}
    assert ends["page-update-date"]["response"]["records"] is None


def test_overrides_quirks_and_limits_name_real_calls(schema):
    keys = set(schema["endpoints"])
    for table in (response.RESPONSE_OVERRIDES, response.QUIRKS, limits.MAX_RANGE, limits.FIRST_DATE, limits.SAME_YEAR):
        assert set(table) <= keys
    for key, items in response.QUIRKS.items():
        fields = schema["endpoints"][key]["response"]["record"].get("fields", {})
        for quirk in items:
            assert quirk["id"] and quirk["note"] and quirk["eptr2"]
            assert set(quirk.get("fields", [])) <= set(fields), key
        assert schema["endpoints"][key]["quirks"] == items


def test_date_ranges(schema):
    ends = schema["endpoints"]
    for key, ep in ends.items():
        fields = ep["request"]["fields"]
        has_range = any(a in fields and b in fields for a, b in limits._RANGES)
        assert ("date_range" in ep) == has_range, key
        if has_range:
            assert ep["date_range"]["start"] in fields and ep["date_range"]["end"] in fields, key
    assert ends["mcp"]["date_range"]["max"] == {"count": 1, "unit": "year"}
    assert ends["rt-gen"]["date_range"]["max"] == {"count": 3, "unit": "month"}
    assert ends["idm-log"]["date_range"]["max"] == {"count": 7, "unit": "day"}
    assert ends["gen-org"]["date_range"]["max"] is None
    assert ends["ra-meter-volumes-version"]["date_range"]["start"] == "version_start_date"
    assert ends["bi-euas"]["date_range"]["same_calendar_year"] is True
    assert schema["api"]["rate_limit"]["requests_per_minute"] == 80


def test_every_ranged_call_was_checked(schema):
    """The 1 year default is a measurement, not a guess: a new call must be asked first (see limits.py)."""
    ranged = {k for k, ep in schema["endpoints"].items() if "date_range" in ep}
    assert len(ranged) == 172
    assert len(ranged - set(limits.MAX_RANGE)) == 131


def test_describe_call_shows_limits_and_quirks():
    d = describe_call("idm-qty")
    assert d["date_range"]["max"] == {"count": 1, "unit": "year"}
    assert d["quirks"][0]["id"] == "bid_ask_swapped"
    assert "quirks" not in describe_call("mcp")


def test_conformance_file_is_fresh():
    assert conformance.load_bundled_conformance() == conformance.conformance_json(), (
        "stale: run `eptr2 conformance --write`"
    )


def test_conformance_covers_every_call(schema, cases):
    assert {c["key"] for c in cases["requests"]} == set(schema["endpoints"])
    for c in cases["requests"]:
        ep = schema["endpoints"][c["key"]]
        assert c["method"] == ep["call_method"]
        assert c["url"] == schema["api"]["base_url"] + "/" + ep["call_path"]
    kinds = {schema["endpoints"][c["key"]]["response"]["records"] for c in cases["responses"]}
    assert kinds == {"items", "installedCapacities", "", None}


def test_conformance_command(capsys):
    assert cli_main(["conformance"]) == 0
    assert json.loads(capsys.readouterr().out)["requests"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_guides_javascript_client_passes(tmp_path):
    """The example in the guide, run as printed, builds every request of the conformance file."""
    code = re.search(r"```javascript\n(.*?)```", GUIDE.read_text(encoding="utf-8"), re.S).group(1)
    (tmp_path / "client.mjs").write_text(code, encoding="utf-8")
    shutil.copy(REPO / "eptr2_api_schema.json", tmp_path)
    shutil.copy(conformance.bundled_conformance_path(), tmp_path)
    (tmp_path / "check.mjs").write_text(
        """
import { readFileSync } from "node:fs";
import { deepStrictEqual as same, rejects, throws } from "node:assert";
import { build, call, records, refusal } from "./client.mjs";
const c = JSON.parse(readFileSync("eptr2_conformance.json", "utf8"));
for (const { key, params, method, url, body } of c.requests) same(build(key, params), { key, method, url, body });
for (const { key, response, records: want } of c.responses) same(records(key, response), want);
throws(() => build("ptf", { start_date: "2026-01-05", end_date: "2026-01-05", ppID: 1 }), /does not accept/);
throws(() => build("ptf", { start_date: "2026-01-05" }), /needs 'end_date'/);

// Discontinued requests are refused before they are sent; an empty answer has no body.
const { endpoints } = JSON.parse(readFileSync("eptr2_api_schema.json", "utf8"));
const day = { start_date: "2026-01-05", end_date: "2026-01-05" };
let sent = 0;
globalThis.fetch = async () => { sent++; return new Response(null, { status: 204 }); };
for (const [key, e] of Object.entries(endpoints)) {
  same(refusal(key) !== null, Boolean(e.discontinued && !e.discontinued.when_params), key);
}
await rejects(call("T", "idm-qty", { ...day, org_id: 1 }), /whole market/);
await rejects(call("T", "basin-list"), /removed 'basin-list'/);
same(sent, 0);
same(await call("T", "idm-qty", day), []);
same(sent, 1);
console.log(c.requests.length);
""",
        encoding="utf-8",
    )
    run = subprocess.run(["node", "check.mjs"], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert int(run.stdout) == len(json.loads(conformance.load_bundled_conformance())["requests"])


@pytest.mark.parametrize("status, data", [(500, b"cannot cast [password=hunter2]"), (401, b"hunter2"), (200, b"<html>hunter2")])
def test_login_errors_never_show_the_answer(monkeypatch, status, data):
    class Http:
        def __init__(self, *a, **k):
            pass

        def request(self, *a, **k):
            return SimpleNamespace(status=status, data=data)

    monkeypatch.setattr(main.urllib3, "PoolManager", Http)
    eptr = EPTR2.__new__(EPTR2)
    eptr.__dict__.update(username="u", password="hunter2", is_test=True, ssl_verify=True, recycle_tgt=False)
    with pytest.raises(Exception) as e:
        eptr.get_tgt()
    assert "hunter2" not in str(e.value)
    if status != 200:
        assert str(e.value).startswith(f"Request failed with status code: {status}")
