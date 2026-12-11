"""Create a private, Git-excluded Founder-controlled release staging layout."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

DIRECTORIES = ("unverified", "accepted", "inventories", "sbom", "notices", "acceptance", "licensing", "authorization", "manifests", "publication-records")


def prepare(root: Path, *, release_id: str, version: str, source_commit: str, policy_id: str) -> dict[str, object]:
    root = root.expanduser().resolve()
    repository = Path(__file__).parents[1].resolve()
    try:
        root.relative_to(repository)
    except ValueError:
        pass
    else:
        raise ValueError("release staging must be outside the repository")
    if root.exists() and root.is_symlink():
        raise ValueError("release staging root must not be a symlink")
    root.mkdir(parents=True, exist_ok=True)
    for name in DIRECTORIES:
        path = root / name
        if path.exists() and path.is_symlink():
            raise ValueError(f"staging directory must not be a symlink: {name}")
        path.mkdir(exist_ok=True)
    (root / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")
    metadata = {
        "format": 1,
        "product": "PROVENYXIS",
        "release_id": release_id,
        "version": version,
        "source_commit": source_commit,
        "release_policy_id": policy_id,
        "status": "unverified",
        "publication": "disabled-until-founder-authorization",
    }
    (root / "staging-metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return metadata


def _file_digest(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def intake_artifact(root: Path, artifact: Path, *, release_id: str, version: str, source_commit: str, policy_id: str) -> dict[str, object]:
    """Copy one exact artifact into unverified staging and record its digest.

    Intake never overwrites an existing candidate and never follows a source
    symlink. Acceptance remains a separate, human-controlled transition.
    """
    root = root.expanduser().resolve()
    source = artifact.expanduser()
    if source.is_symlink():
        raise ValueError("artifact intake rejects symlink sources")
    source = source.resolve(strict=True)
    if not source.is_file():
        raise ValueError("artifact intake requires a regular file")
    name = source.name
    if name in {"", ".", ".."} or Path(name).name != name:
        raise ValueError("artifact name is unsafe")
    metadata_path = root / "staging-metadata.json"
    if not metadata_path.is_file():
        raise ValueError("staging metadata is required before artifact intake")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("release_id") != release_id or metadata.get("version") != version or metadata.get("source_commit") != source_commit or metadata.get("release_policy_id") != policy_id:
        raise ValueError("artifact intake does not match staging release metadata")
    target = root / "unverified" / name
    record = target.with_suffix(target.suffix + ".json")
    if target.exists() or record.exists():
        raise ValueError("staging refuses duplicate or overwrite of an artifact candidate")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    size, digest = _file_digest(target)
    os.chmod(target, 0o600)
    payload = {"format": 1, "product": "PROVENYXIS", "release_id": release_id, "version": version, "source_commit": source_commit, "policy_id": policy_id, "artifact_name": name, "artifact_size": size, "artifact_sha256": digest, "status": "unverified"}
    record.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def accept_artifact(root: Path, artifact_name: str, *, associations: dict[str, str]) -> dict[str, object]:
    """Promote an unchanged intake candidate with digest-bound evidence references."""
    root = root.expanduser().resolve()
    source = root / "unverified" / artifact_name
    record_path = source.with_suffix(source.suffix + ".json")
    if not source.is_file() or source.is_symlink() or not record_path.is_file():
        raise ValueError("an unverified artifact record is required before acceptance")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    size, digest = _file_digest(source)
    if record.get("artifact_size") != size or record.get("artifact_sha256") != digest:
        raise ValueError("artifact changed after intake")
    required = ("internal_inventory_sha256", "sbom_sha256", "notices_sha256", "acceptance_sha256", "licensing_sha256", "manifest_sha256", "authorization_sha256", "release_policy_id")
    missing = [key for key in required if not associations.get(key)]
    if missing:
        raise ValueError(f"accepted artifact is missing evidence associations: {', '.join(missing)}")
    target = root / "accepted" / artifact_name
    accepted_record = target.with_suffix(target.suffix + ".json")
    if target.exists() or accepted_record.exists():
        raise ValueError("accepted staging refuses overwrite")
    shutil.copyfile(source, target)
    os.chmod(target, 0o400)
    payload = {**record, **associations, "status": "accepted", "accepted_artifact_sha256": digest, "accepted_artifact_size": size}
    accepted_record.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def verify_accepted_artifact(root: Path, artifact_name: str) -> dict[str, object]:
    root = root.expanduser().resolve()
    target = root / "accepted" / artifact_name
    record_path = target.with_suffix(target.suffix + ".json")
    if not target.is_file() or not record_path.is_file():
        raise ValueError("accepted artifact record is missing")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    size, digest = _file_digest(target)
    if record.get("accepted_artifact_size") != size or record.get("accepted_artifact_sha256") != digest:
        raise ValueError("accepted artifact bytes no longer match the accepted record")
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--policy-id", required=True)
    parser.add_argument("--artifact", type=Path)
    args = parser.parse_args()
    metadata = prepare(args.root, release_id=args.release_id, version=args.version, source_commit=args.source_commit, policy_id=args.policy_id)
    if args.artifact:
        metadata["artifact"] = intake_artifact(args.root, args.artifact, release_id=args.release_id, version=args.version, source_commit=args.source_commit, policy_id=args.policy_id)
    print(json.dumps(metadata, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
