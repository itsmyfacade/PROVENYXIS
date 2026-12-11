"""Inventory a concrete PROVENYXIS distribution artifact without guessing licenses."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
from pathlib import Path

NATIVE_SUFFIXES = frozenset({".app", ".bin", ".dylib", ".dll", ".exe", ".pyd", ".so"})
ARCHIVE_SUFFIXES = frozenset({".dmg", ".msi", ".pkg", ".tar", ".gz", ".zip"})


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _kind(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in NATIVE_SUFFIXES:
        return "native"
    if suffix in ARCHIVE_SUFFIXES:
        return "archive"
    return "data"


def _files(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    return sorted(path for path in root.rglob("*") if path.is_file() and not path.is_symlink())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True, help="File or extracted distribution directory")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--product", default="PROVENYXIS")
    parser.add_argument("--version", required=True)
    parser.add_argument("--platform", choices=("windows", "macos"), required=True)
    parser.add_argument("--architecture", choices=("x64", "arm64"), required=True)
    parser.add_argument("--source-commit", default=os.getenv("GITHUB_SHA", "unknown"))
    parser.add_argument("--release-id", default=None)
    parser.add_argument("--sbom", type=Path, action="append", default=[])
    parser.add_argument("--notices", type=Path, action="append", default=[])
    args = parser.parse_args()

    artifact = args.artifact.expanduser().resolve()
    if not artifact.exists():
        raise SystemExit(f"artifact does not exist: {artifact}")
    files = _files(artifact)
    base = artifact.parent if artifact.is_file() else artifact
    entries = [
        {
            "path": str(path.relative_to(base)).replace("\\", "/"),
            "size": path.stat().st_size,
            "sha256": _digest(path),
            "kind": _kind(path),
        }
        for path in files
    ]
    payload = {
        "product": args.product,
        "version": args.version,
        "platform": args.platform,
        "architecture": args.architecture,
        "source_commit": args.source_commit,
        "release_id": args.release_id,
        "artifact_sha256": _digest(artifact) if artifact.is_file() else None,
        "artifact_size": artifact.stat().st_size if artifact.is_file() else None,
        "artifact": {
            "path": str(artifact),
            "size": artifact.stat().st_size if artifact.is_file() else None,
            "sha256": _digest(artifact) if artifact.is_file() else None,
        },
        "files": entries,
        "native_file_count": sum(item["kind"] == "native" for item in entries),
        "sbom_references": [str(path.resolve()) for path in args.sbom],
        "notice_references": [str(path.resolve()) for path in args.notices],
        "review_status": "engineering-inventory; legal-and-native-review-required",
        "host": {"system": platform.system(), "machine": platform.machine()},
    }
    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "files": len(entries), "native_files": payload["native_file_count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
