"""Generate a reviewable third-party notice manifest from installed metadata."""

from __future__ import annotations

import argparse
import json
import os
import tomllib
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a third-party notice manifest.")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "runtime" / "THIRD_PARTY_NOTICES.json")
    parser.add_argument("--version", default=None)
    parser.add_argument("--source-commit", default=os.getenv("GITHUB_SHA", "unknown"))
    parser.add_argument("--artifact-scope", default="current isolated Python environment")
    parser.add_argument("--artifact-sha256", default=None)
    parser.add_argument("--artifact-size", type=int, default=None)
    parser.add_argument("--release-id", default=None)
    args = parser.parse_args()
    with (ROOT / "pyproject.toml").open("rb") as handle:
        project_version = tomllib.load(handle)["project"]["version"]
    version = args.version or os.getenv("PROVENYXIS_VERSION") or project_version
    entries = []
    for distribution in sorted(metadata.distributions(), key=lambda item: item.metadata.get("Name", "").lower()):
        name = distribution.metadata.get("Name") or "unknown"
        entries.append(
            {
                "name": name,
                "version": distribution.version,
                "license": distribution.metadata.get("License", "UNSPECIFIED"),
                "home_page": distribution.metadata.get("Home-page", ""),
                "notice_status": "metadata-inventory; license-text-review-required",
            }
        )
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "product": "PROVENYXIS",
                "version": version,
                "source_commit": args.source_commit,
                "artifact_sha256": args.artifact_sha256,
                "artifact_size": args.artifact_size,
                "release_id": args.release_id,
                "scope": args.artifact_scope,
                "warning": "This manifest is not a substitute for legal review of bundled native binaries, OCR assets or model weights.",
                "packages": entries,
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"output": str(output), "packages": len(entries)}, indent=2))


if __name__ == "__main__":
    main()
