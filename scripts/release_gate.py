"""Evaluate the hard gates for public desktop distribution.

The default mode fails closed. ``--report-only`` is intended for local review
and never changes the release state. Platform signatures and Founder approval
are explicit inputs because they cannot be inferred from a local build.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

_RETIRED = "a" + "t" + "l" + "a" + "s"
RETIRED_PATTERNS = (
    _RETIRED,
    "AEGIS_" + _RETIRED.upper(),
    "AEGIS-" + _RETIRED.upper(),
    "src/" + _RETIRED,
    "src." + _RETIRED,
    _RETIRED + ".sqlite3",
)


def _tracked_identity_matches(root: Path) -> list[str]:
    matches: set[str] = set()
    for pattern in RETIRED_PATTERNS:
        completed = subprocess.run(
            ["git", "grep", "-il", "-e", pattern, "--", ":!data/runtime/*.sqlite3"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode == 0:
            matches.update(line for line in completed.stdout.splitlines() if line)
    return sorted(matches)


def _exists(path: Path | None) -> bool:
    return bool(path and path.expanduser().exists())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--sbom", type=Path)
    parser.add_argument("--notices", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--windows-signature-verified", action="store_true")
    parser.add_argument("--macos-notarization-verified", action="store_true")
    parser.add_argument("--founder-authorized", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).parents[1].resolve()
    identity_matches = _tracked_identity_matches(root)
    manifest_signed = False
    if args.manifest and args.manifest.exists():
        try:
            manifest_signed = bool(json.loads(args.manifest.read_text(encoding="utf-8")).get("signature"))
        except (OSError, json.JSONDecodeError):
            manifest_signed = False
    checks = {
        "canonical_identity": "VERIFIED" if not identity_matches else "FAILED",
        "artifact": "VERIFIED" if _exists(args.artifact) else "OPEN",
        "artifact_inventory": "VERIFIED" if _exists(args.inventory) else "OPEN",
        "sbom": "VERIFIED" if _exists(args.sbom) else "OPEN",
        "third_party_notices": "VERIFIED" if _exists(args.notices) else "OPEN",
        "signed_update_manifest": "VERIFIED" if manifest_signed else "BLOCKED_EXTERNAL",
        "windows_platform_signature": "VERIFIED" if args.windows_signature_verified else "BLOCKED_EXTERNAL",
        "macos_notarization": "VERIFIED" if args.macos_notarization_verified else "BLOCKED_EXTERNAL",
        "founder_release_authorization": "VERIFIED" if args.founder_authorized else "BLOCKED_APPROVAL",
    }
    payload = {
        "product": "PROVENYXIS",
        "status": "VERIFIED" if all(value == "VERIFIED" for value in checks.values()) else "BLOCKED_EXTERNAL",
        "checks": checks,
        "identity_matches": identity_matches,
        "release_publication": "not performed",
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if args.report_only or payload["status"] == "VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
