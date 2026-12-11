"""Inventory a concrete PROVENYXIS distribution artifact without guessing licenses."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import stat
import zipfile
from pathlib import Path, PurePosixPath

NATIVE_SUFFIXES = frozenset({".app", ".bin", ".dylib", ".dll", ".exe", ".pyd", ".so"})
ARCHIVE_SUFFIXES = frozenset({".dmg", ".msi", ".pkg", ".tar", ".gz", ".zip"})
MAX_ARCHIVE_MEMBERS = 10000
MAX_ARCHIVE_BYTES = 2 * 1024 * 1024 * 1024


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


def _symlinks(root: Path) -> list[Path]:
    if root.is_file():
        return []
    return sorted(path for path in root.rglob("*") if path.is_symlink())


def _inventory_digest(entries: list[dict[str, object]]) -> str:
    canonical = json.dumps(entries, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _safe_archive_name(name: str, seen: set[str]) -> str:
    if not name or "\\" in name or name.startswith("/"):
        raise ValueError(f"unsafe archive member path: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError(f"unsafe archive member path: {name!r}")
    normalized = path.as_posix()
    folded = normalized.casefold()
    if folded in seen:
        raise ValueError(f"duplicate or case-insensitive archive member path: {normalized}")
    seen.add(folded)
    return normalized


def _archive_entries(artifact: Path) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    seen: set[str] = set()
    total_size = 0
    with zipfile.ZipFile(artifact) as archive:
        members = archive.infolist()
        if len(members) > MAX_ARCHIVE_MEMBERS:
            raise ValueError("archive contains too many members")
        for info in members:
            if info.is_dir():
                continue
            name = _safe_archive_name(info.filename, seen)
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                target = archive.read(info).decode("utf-8")
                if "\\" in target or target.startswith(("/", "\\")) or any(part == ".." for part in PurePosixPath(target).parts):
                    raise ValueError(f"unsafe archive symlink target: {name}")
                entries.append({"path": name, "target": target, "kind": "symlink"})
                continue
            total_size += info.file_size
            if total_size > MAX_ARCHIVE_BYTES:
                raise ValueError("archive expands beyond the inventory safety limit")
            digest = hashlib.sha256()
            with archive.open(info) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            entries.append({"path": name, "size": info.file_size, "sha256": digest.hexdigest(), "kind": _kind(Path(name))})
    return entries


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
    if artifact.is_file() and artifact.suffix.lower() == ".zip":
        entries = _archive_entries(artifact)
        symlink_entries = [entry for entry in entries if entry["kind"] == "symlink"]
        file_entries = [entry for entry in entries if entry["kind"] != "symlink"]
        artifact_type = "zip-archive"
    else:
        files = _files(artifact)
        symlinks = _symlinks(artifact)
        base = artifact.parent if artifact.is_file() else artifact
        file_entries = [
            {
                "path": str(path.relative_to(base)).replace("\\", "/"),
                "size": path.stat().st_size,
                "sha256": _digest(path),
                "kind": _kind(path),
            }
            for path in files
        ]
        symlink_entries = [
            {
                "path": str(path.relative_to(base)).replace("\\", "/"),
                "target": os.readlink(path),
                "kind": "symlink",
            }
            for path in symlinks
        ]
        entries = file_entries + symlink_entries
        artifact_type = "directory" if artifact.is_dir() else "file"
    entries.sort(key=lambda item: str(item["path"]))
    file_entries.sort(key=lambda item: str(item["path"]))
    symlink_entries.sort(key=lambda item: str(item["path"]))
    inventory_digest = _inventory_digest(entries)
    artifact_digest = _digest(artifact) if artifact.is_file() else None
    artifact_size = artifact.stat().st_size if artifact.is_file() else None
    payload = {
        "product": args.product,
        "version": args.version,
        "platform": args.platform,
        "architecture": args.architecture,
        "source_commit": args.source_commit,
        "release_id": args.release_id,
        "inventory_format_version": 2,
        "artifact_type": artifact_type,
        "artifact_sha256": artifact_digest,
        "artifact_size": artifact_size,
        "internal_inventory_sha256": inventory_digest,
        "artifact": {
            "path": str(artifact),
            "size": artifact_size,
            "sha256": artifact_digest,
            "internal_inventory_sha256": inventory_digest,
        },
        "files": file_entries,
        "symlinks": symlink_entries,
        "symlink_count": len(symlink_entries),
        "archive_member_count": len(entries) if artifact_type == "zip-archive" else None,
        "native_file_count": sum(item["kind"] == "native" for item in file_entries),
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
