"""Generate a machine-readable Python runtime inventory for release review."""

from __future__ import annotations

import argparse
import json
from importlib import metadata
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a CycloneDX SBOM for the current Python environment.")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "runtime" / "python-runtime-sbom.json")
    args = parser.parse_args()
    packages = []
    for distribution in sorted(metadata.distributions(), key=lambda item: item.metadata.get("Name", "").lower()):
        name = distribution.metadata.get("Name") or "unknown"
        version = distribution.version
        packages.append(
            {
                "type": "library",
                "bom-ref": f"pkg:pypi/{name.lower().replace(' ', '-') }@{version}",
                "name": name,
                "version": version,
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
        "metadata": {"component": {"type": "application", "name": "PROVENYXIS", "version": "0.1.0"}},
        "components": packages,
        "properties": [{"name": "scope", "value": "current isolated Python environment"},
                       {"name": "warning", "value": "Review native binaries, model assets and licenses separately."}],
    }
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"output": str(output), "packages": len(packages), "format": "CycloneDX 1.5"}, indent=2))


if __name__ == "__main__":
    main()
