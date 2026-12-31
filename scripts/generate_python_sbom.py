"""Generate a machine-readable Python runtime inventory for release review."""

from __future__ import annotations

import argparse
import json
import os
import tomllib
from importlib import metadata
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a CycloneDX SBOM for the current Python environment.")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "runtime" / "python-runtime-sbom.json")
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
    packages = []
    for distribution in sorted(metadata.distributions(), key=lambda item: item.metadata.get("Name", "").lower()):
        name = distribution.metadata.get("Name") or "unknown"
        package_version = distribution.version
        packages.append(
            {
                "type": "library",
                "bom-ref": f"pkg:pypi/{name.lower().replace(' ', '-') }@{package_version}",
                "name": name,
                "version": package_version,
                "licenses": ([{"license": {"name": distribution.metadata.get("License")}}]
                             if distribution.metadata.get("License") else []),
                "externalReferences": ([{"type": "website", "url": distribution.metadata.get("Home-page")}]
                                       if distribution.metadata.get("Home-page") else []),
            }
        )
    artifact = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid4()}",
        "version": 1,
        "product": "PROVENYXIS",
        "source_commit": args.source_commit,
        "artifact_sha256": args.artifact_sha256,
        "artifact_size": args.artifact_size,
        "release_id": args.release_id,
        "metadata": {"component": {"type": "application", "name": "PROVENYXIS", "version": version}},
        "components": packages,
        "properties": [
            {"name": "scope", "value": args.artifact_scope},
            {"name": "source_commit", "value": args.source_commit},
            *([{"name": "artifact_sha256", "value": args.artifact_sha256}] if args.artifact_sha256 else []),
            *([{"name": "artifact_size", "value": str(args.artifact_size)}] if args.artifact_size is not None else []),
            *(
                [
                    {"name": "pillow_backport_commit", "value": os.environ["PROVENYXIS_PILLOW_BACKPORT_COMMIT"]},
                    {"name": "pillow_backport_source_sha256", "value": os.environ["PROVENYXIS_PILLOW_SOURCE_SHA256"]},
                    {"name": "pillow_backport_patch_sha256", "value": os.environ["PROVENYXIS_PILLOW_PATCH_SHA256"]},
                ]
                if os.environ.get("PROVENYXIS_PILLOW_BACKPORT_COMMIT")
                and os.environ.get("PROVENYXIS_PILLOW_SOURCE_SHA256")
                and os.environ.get("PROVENYXIS_PILLOW_PATCH_SHA256")
                else []
            ),
            {"name": "warning", "value": "Review native binaries, model assets and licenses separately."},
        ],
    }
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"output": str(output), "packages": len(packages), "format": "CycloneDX 1.5"}, indent=2))


if __name__ == "__main__":
    main()
