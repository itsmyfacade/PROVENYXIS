"""Resolve non-sensitive runtime build identity for source and packaged apps."""

from __future__ import annotations

import json
import os
from pathlib import Path


def build_identity(default_version: str = "0.1.0") -> dict[str, str]:
    values = {
        "product": "PROVENYXIS",
        "version": os.getenv("PROVENYXIS_VERSION", default_version),
        "commit": os.getenv("RENDER_GIT_COMMIT", os.getenv("PROVENYXIS_COMMIT", "unknown")),
        "build_id": os.getenv("PROVENYXIS_BUILD_ID", "local"),
        "build_timestamp": os.getenv("PROVENYXIS_BUILD_TIMESTAMP", "unknown"),
    }
    path = os.getenv("PROVENYXIS_BUILD_INFO_PATH", "")
    if not path:
        frontend = Path(os.getenv("ATLAS_FRONTEND_DIR", Path(__file__).parents[2] / "frontend"))
        path = str(frontend / "build-info.json")
    try:
        packaged = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        packaged = {}
    for key in values:
        if key not in os.environ and packaged.get(key):
            values[key] = str(packaged[key])
    return values
