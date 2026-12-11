"""Verify a provider's uploaded release metadata and retrieved bytes."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def verify(metadata_path: Path, approved_root: Path, retrieved_root: Path, names: list[str]) -> list[str]:
    failures: list[str] = []
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        remote = metadata["assets"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        return [f"invalid provider release metadata: {exc}"]
    if not isinstance(remote, list):
        return ["provider release assets are not a list"]
    if not metadata.get("isDraft", False):
        failures.append("provider release was not left in draft state during verification")
    expected = set(names)
    actual = [item.get("name") for item in remote if isinstance(item, dict)]
    if len(actual) != len(set(actual)):
        failures.append("provider returned duplicate assets")
    if set(actual) != expected:
        failures.append("provider asset names do not match the explicit allowlist")
    for name in names:
        local = approved_root / name
        retrieved = retrieved_root / name
        if not local.is_file() or not retrieved.is_file():
            failures.append(f"missing approved or retrieved asset: {name}")
            continue
        local_bytes = local.read_bytes()
        retrieved_bytes = retrieved.read_bytes()
        digest = hashlib.sha256(local_bytes).hexdigest()
        remote_item = next((item for item in remote if isinstance(item, dict) and item.get("name") == name), None)
        if remote_item is None:
            continue
        if remote_item.get("size") != len(local_bytes):
            failures.append(f"provider size mismatch: {name}")
        provider_digest = remote_item.get("digest")
        if provider_digest and str(provider_digest).removeprefix("sha256:").lower() != digest:
            failures.append(f"provider digest mismatch: {name}")
        if retrieved_bytes != local_bytes:
            failures.append(f"authenticated retrieval mismatch: {name}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--approved-root", type=Path, required=True)
    parser.add_argument("--retrieved-root", type=Path, required=True)
    parser.add_argument("--asset", action="append", dest="assets", required=True)
    args = parser.parse_args()
    failures = verify(args.metadata, args.approved_root, args.retrieved_root, args.assets)
    result = {"status": "VERIFIED" if not failures else "BLOCKED_EXTERNAL", "failures": failures}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
