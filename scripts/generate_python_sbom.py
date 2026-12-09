"""Generate a machine-readable Python runtime inventory for release review."""

from __future__ import annotations

import json
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).parents[1]


def main() -> None:
    packages = []
    for distribution in sorted(metadata.distributions(), key=lambda item: item.metadata.get("Name", "").lower()):
        packages.append(
            {
                "name": distribution.metadata.get("Name"),
                "version": distribution.version,
                "license": distribution.metadata.get("License", ""),
                "home_page": distribution.metadata.get("Home-page", ""),
            }
        )
    artifact = {
        "format": "ATLAS-PYTHON-INVENTORY-1",
        "scope": "current isolated Python environment",
        "warning": "This is an inventory, not legal clearance or a complete native-binary SBOM.",
        "packages": packages,
    }
    output = ROOT / "data" / "runtime" / "python-runtime-inventory.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"output": str(output), "packages": len(packages)}, indent=2))


if __name__ == "__main__":
    main()
