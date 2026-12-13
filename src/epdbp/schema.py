"""Machine-readable description of the epdbp requests, for clients in other languages.

``python -m epdbp.schema`` writes ``src/epdbp/assets/epdbp_api_schema.json``.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

from epdbp.spec import API, CALLS, DATE_FORMAT, END_OF_DAY_FORMAT, PARAMS

SCHEMA_FORMAT_VERSION = "1.0"
SCHEMA_PATH = Path(__file__).parent / "assets" / "epdbp_api_schema.json"


def build_schema() -> dict:
    from eptr2 import __version__

    endpoints = {}
    for key, call in CALLS.items():
        ep = copy.deepcopy(call)
        ep["fields"] = {p: PARAMS[p]["label"] for p in call["required"] + call["optional"]}
        endpoints[key] = ep
    return {
        "schema_format_version": SCHEMA_FORMAT_VERSION,
        "library": "epdbp (shipped with eptr2)",
        "library_version": __version__,
        "api": {**copy.deepcopy(API), "date_format_sent": DATE_FORMAT, "end_of_day_format": END_OF_DAY_FORMAT},
        "parameters": copy.deepcopy(PARAMS),
        "endpoint_count": len(endpoints),
        "endpoints": endpoints,
    }


def write_schema(path: Path = SCHEMA_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(build_schema(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    print(f"Written {write_schema()}")
