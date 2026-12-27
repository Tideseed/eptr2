"""MkDocs hook: serve the machine-readable files next to the docs (see llms.txt).

They are copied into the built site rather than kept under docs/, so there is one copy in the repo.
"""

import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "eptr2_api_schema.json": "src/eptr2/assets/eptr2_api_schema.json",
    "eptr2_conformance.json": "src/eptr2/assets/eptr2_conformance.json",
    "epdbp_api_schema.json": "src/epdbp/assets/epdbp_api_schema.json",
    "AGENTS.md": "AGENTS.md",
}


def on_post_build(config, **kwargs):
    for name, source in FILES.items():
        shutil.copyfile(REPO_ROOT / source, Path(config["site_dir"]) / name)
