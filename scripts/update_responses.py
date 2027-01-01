#!/usr/bin/env python3
"""Regenerate src/eptr2/assets/epias_responses.json from EPİAŞ's Swagger files.

The file describes what each call returns (where the records are, field names, types and
descriptions). `eptr2 schema` copies it into the machine-readable schema. Run from the repo root:

    python scripts/update_responses.py                 # download the files
    python scripts/update_responses.py --from DIR      # DIR/<service>.json, already downloaded
    eptr2 schema

No credentials needed. What the live API returned differently is corrected in
eptr2.mapping.response (RESPONSE_OVERRIDES), not here.
"""

import argparse
import json
import sys
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

OUT = REPO_ROOT / "src" / "eptr2" / "assets" / "epias_responses.json"
SWAGGER_URL = "https://seffaflik.epias.com.tr/{service}/technical/en/swagger.json"
SERVICES = ("electricity-service", "natural-gas-service", "reporting-service")


def load(service: str, folder: str | None) -> dict:
    if folder:
        return json.loads((Path(folder) / f"{service}.json").read_text(encoding="utf-8"))
    with urllib.request.urlopen(SWAGGER_URL.format(service=service), timeout=60) as res:
        return json.load(res)


def describe(node: dict, definitions: dict, seen: tuple = ()) -> dict:
    """One Swagger schema node as {type, format?, desc?, fields? | items?}."""
    out = {}
    ref = node.get("$ref")
    if ref:
        name = ref.split("/")[-1]
        if name in seen:
            return {"type": "object"}
        out = describe(definitions.get(name, {}), definitions, seen + (name,))
        out.pop("desc", None)
    else:
        out["type"] = node.get("type", "object")
        if node.get("format"):
            out["format"] = node["format"]
        if node.get("properties"):
            out["fields"] = {k: describe(v, definitions, seen) for k, v in node["properties"].items()}
        if out["type"] == "array":
            out["items"] = describe(node.get("items", {}), definitions, seen)
    desc = " ".join((node.get("description") or "").split())
    ## "${VALUE_DATA_ID}": a placeholder EPİAŞ left unfilled
    if desc and not desc.startswith("${"):
        out["desc"] = desc
    return out


def response_of(top: dict) -> dict:
    """{records, record, other} of a described response body.

    records: the key holding the list of records; "" when the body itself is the list;
    None when the body is one object without a list.
    """
    if top["type"] == "array":
        return {"records": "", "record": top["items"]}
    fields = top.get("fields", {})
    lists = [k for k, v in fields.items() if v["type"] == "array"]
    key = "items" if "items" in lists else (lists[0] if len(lists) == 1 else None)
    if key is None:
        return {"records": None, "record": {"type": "object", "fields": fields}}
    out = {"records": key, "record": fields[key]["items"]}
    ## `page` only echoes the paging of the request, the same in every call
    other = {k: v for k, v in fields.items() if k not in (key, "page")}
    if other:
        out["other"] = other
    return out


def main() -> int:
    from eptr2.mapping.help import get_call_help
    from eptr2.mapping.path import get_path_map
    from eptr2.mapping.publication import DISCONTINUED

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="folder", help="folder with <service>.json files")
    args = parser.parse_args()

    specs = {s: load(s, args.folder) for s in SERVICES}
    ## EPİAŞ removed these from its Swagger files; their last known responses are kept
    known = json.loads(OUT.read_text(encoding="utf-8"))["calls"]
    calls, missing = {}, []
    for key in sorted(get_path_map(just_call_keys=True)):
        h = get_call_help(key)
        service, path = h["call_path"].split("/", 1)
        op = specs.get(service, {}).get("paths", {}).get("/" + path, {}).get(h["call_method"].lower())
        node = ((op or {}).get("responses", {}).get("200") or {}).get("schema")
        if node is None and DISCONTINUED.get(key, {}).get("effect") == "removed" and key in known:
            calls[key] = known[key]
            continue
        if node is None:
            missing.append(key)
            continue
        calls[key] = response_of(describe(node, specs[service]["definitions"]))
    data = {
        "source": {s: specs[s]["info"]["version"] for s in SERVICES},
        "calls": calls,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(calls)} calls -> {OUT} ({OUT.stat().st_size // 1024} KB)")
    if missing:
        print("No response in the Swagger files: " + ", ".join(missing), file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
