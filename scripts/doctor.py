"""Bounded PROVENYXIS environment diagnostics; never installs or changes the host."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from provenyxis.model_config import model_environment

ROOT = Path(__file__).resolve().parents[1]


def find_tesseract():
    candidates = [
        shutil.which("tesseract"),
        os.getenv("PROVENYXIS_TESSERACT_CMD"),
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    ]
    return next((candidate for candidate in candidates if candidate and Path(candidate).exists()), None)


def command_status(command: list[str], cwd: Path | None = None) -> dict:
    try:
        result = subprocess.run(
            command,
            cwd=cwd or ROOT,
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "detail": str(exc)}
    output = (result.stdout or result.stderr).strip().splitlines()
    return {"ok": result.returncode == 0, "detail": output[-1] if output else ""}


def main() -> int:
    checks = {
        "python": {"ok": True, "detail": sys.executable, "version": sys.version.split()[0]},
        "virtualenv": {"ok": sys.prefix != sys.base_prefix, "detail": sys.prefix},
        "sqlite": {"ok": True, "detail": "stdlib"},
        "qdrant_package": {"ok": importlib.util.find_spec("qdrant_client") is not None},
        "sentence_transformers_package": {
            "ok": importlib.util.find_spec("sentence_transformers") is not None
        },
        "model_cache": model_environment(),
        "tesseract": {"ok": find_tesseract() is not None, "detail": find_tesseract() or "not found"},
        "docker": command_status(["docker", "info", "--format", "{{.ServerVersion}}"]),
        "git_worktree": command_status(["git", "status", "--short"]),
        "api_import": command_status([sys.executable, "-c", "from provenyxis.api import app; print(app.title)"] .copy()),
        "disk_free_bytes": {"ok": True, "detail": shutil.disk_usage(ROOT).free},
    }
    print(json.dumps(checks, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
