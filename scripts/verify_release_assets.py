"""Validate the exact allowlisted files that may enter a desktop release."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def _digest(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def expected_assets(version: str) -> set[str]:
    return {
        f"PROVENYXIS-{version}-windows-x64-portable.zip",
        f"PROVENYXIS-{version}-windows-x64-portable.zip.sha256",
        f"PROVENYXIS-{version}-windows-x64-setup.exe",
        f"PROVENYXIS-{version}-windows-x64-setup.exe.sha256",
        f"PROVENYXIS-{version}-macos-arm64.zip",
        f"PROVENYXIS-{version}-macos-arm64.zip.sha256",
        f"PROVENYXIS-{version}-windows-x64-inventory.json",
        f"PROVENYXIS-{version}-macos-arm64-inventory.json",
        "provenyxis-windows-sbom.json",
        "provenyxis-windows-notices.json",
        "provenyxis-macos-sbom.json",
        "provenyxis-macos-notices.json",
        f"PROVENYXIS-{version}-windows-x64-update-manifest.json",
        f"PROVENYXIS-{version}-macos-arm64-update-manifest.json",
        "windows-signature-evidence.json",
        "macos-notarization-evidence.json",
        "windows-installer-signature-evidence.json",
        "windows-licensing-clearance.json",
        "windows-founder-authorization.json",
        "macos-licensing-clearance.json",
        "macos-founder-authorization.json",
    }


def verify(root: Path, version: str, source_commit: str, release_id: str) -> list[str]:
    allowed = expected_assets(version)
    files = {path.name: path for path in root.iterdir() if path.is_file()}
    failures = [f"unexpected asset: {name}" for name in sorted(set(files) - allowed)]
    failures.extend(f"missing required asset: {name}" for name in sorted(allowed - set(files)))
    for name, path in files.items():
        if name.endswith(".sha256"):
            lines = path.read_text(encoding="ascii").split()
            if len(lines) != 2 or len(lines[0]) != 64:
                failures.append(f"invalid checksum record: {name}")
                continue
            target = root / lines[1]
            if not target.is_file():
                failures.append(f"checksum target is missing: {name}")
                continue
            _, digest = _digest(target)
            if digest != lines[0].lower():
                failures.append(f"checksum mismatch: {name}")
    for name in (
        f"PROVENYXIS-{version}-windows-x64-inventory.json",
        f"PROVENYXIS-{version}-macos-arm64-inventory.json",
        "provenyxis-windows-sbom.json",
        "provenyxis-windows-notices.json",
        "provenyxis-macos-sbom.json",
        "provenyxis-macos-notices.json",
    ):
        path = files.get(name)
        if path is None:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            failures.append(f"invalid JSON evidence: {name}")
            continue
        if payload.get("source_commit") != source_commit:
            failures.append(f"source commit mismatch: {name}")
        if payload.get("release_id") != release_id:
            failures.append(f"release identity mismatch: {name}")
    for name in (
        "windows-signature-evidence.json",
        "windows-installer-signature-evidence.json",
        "macos-notarization-evidence.json",
        "windows-licensing-clearance.json",
        "windows-founder-authorization.json",
        "macos-licensing-clearance.json",
        "macos-founder-authorization.json",
    ):
        path = files.get(name)
        if path is None:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            failures.append(f"invalid JSON evidence: {name}")
            continue
        signature = payload.get("evidence_signature")
        if not payload.get("evidence_id") or not payload.get("verified_at") or not isinstance(signature, dict) or signature.get("algorithm") != "ed25519":
            failures.append(f"unauthenticated evidence: {name}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    failures = verify(args.root.resolve(), args.version, args.source_commit, args.release_id)
    payload = {"status": "VERIFIED" if not failures else "BLOCKED_EXTERNAL", "failures": failures}
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
