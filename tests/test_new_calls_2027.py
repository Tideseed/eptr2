"""Services EPİAŞ added on 2027-01-01, and answers without content (HTTP 204)."""

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import eptr2.main as main
from eptr2 import EPTR2
from eptr2.mapping.path import get_alias_map, get_call_method, get_path_map, get_total_path
from eptr2.mapping.processing import get_postprocess_function

REPO = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "key,method,path",
    [
        ("kgtp", "POST", "electricity-service/v1/generation/data/dcp"),
        ("dams-active-water", "GET", "electricity-service/v1/dsi/data/active-water"),
        ("storage-capacity", "POST", "electricity-service/v1/electricity-storage/data/hydroelectric-operating-capacity"),
        ("ng-domestic-consumption", "POST", "natural-gas-service/v1/transmission/data/domestic-consumption"),
    ],
)
def test_paths(key, method, path):
    assert (get_call_method(key), get_total_path(key)) == (method, path)


def test_single_record_is_one_row():
    post = get_postprocess_function("dams-active-water")
    df = post({"date": "2027-01-02T00:00:00+03:00", "activeOccupancyRate": 41.2, "activeWaterAmount": 5.0}, key="x")
    assert df.shape == (1, 3)
    assert post({}, key="x").empty


@pytest.mark.parametrize("postprocess", [True, False])
def test_answer_without_content(monkeypatch, postprocess):
    monkeypatch.setattr(main, "transparency_call", lambda *a, **kw: SimpleNamespace(data=b"", status=204))
    eptr = EPTR2.__new__(EPTR2)  ## no __init__: it would log in
    eptr.check_renew_tgt = lambda **kw: None
    eptr.custom_aliases = {}
    eptr.path_map_keys = get_path_map(just_call_keys=True)
    eptr.root_phrase = "https://example.invalid"
    eptr.ssl_verify, eptr.is_test, eptr.recycle_tgt = True, False, False
    eptr.tgt, eptr.tgt_exp = "TGT-FAKE", 9999999999
    eptr.postprocess, eptr.get_raw_response = True, False
    res = eptr.call("dams-active-water", postprocess=postprocess)
    assert res.empty if postprocess else res == {}


def test_docs_name_only_calls_and_functions_that_exist():
    import eptr2.composite as composite

    keys = set(get_path_map(just_call_keys=True)) | set(get_alias_map())
    files = [REPO / "README.md", REPO / "AGENTS.md", REPO / "QUICK_REFERENCE.md"]
    files += [p for d in ("docs/user-guide", "docs/getting-started", "docs/api", "src/eptr2/assets/skills")
              for p in (REPO / d).rglob("*.md")]
    wrong = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        wrong += [(f.name, k) for k in re.findall(r"eptr\.call\(\s*\"([a-z0-9-]+)\"", text) if k not in keys]
        for names in re.findall(r"from eptr2\.composite import (\([^)]*\)|[^\n]+)", text):
            names = re.sub(r"#[^\n]*", "", names)
            wrong += [(f.name, n) for n in re.findall(r"[a-z]\w+", names) if not hasattr(composite, n)]
    assert not wrong
