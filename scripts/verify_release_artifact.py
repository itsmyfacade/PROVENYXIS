"""Cross-platform release-artifact verification helper."""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--checksum", type=Path)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args()
    digest = hashlib.sha256(args.artifact.read_bytes()).hexdigest()
    expected = args.expected_sha256.lower() if args.expected_sha256 else None
    if args.checksum:
        match = re.search(r"([0-9a-fA-F]{64})\s+(.+)$", args.checksum.read_text(encoding="utf-8").strip())
        if not match:
            raise SystemExit("invalid checksum sidecar")
        expected = match.group(1).lower()
        if Path(match.group(2).strip().lstrip("*\\/")).name != args.artifact.name:
            raise SystemExit("checksum sidecar filename does not match artifact")
    if not expected:
        raise SystemExit("provide --checksum or --expected-sha256")
    print(f"artifact={args.artifact}")
    print(f"sha256={digest}")
    if digest != expected:
        raise SystemExit("SHA-256 mismatch")
    print("VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
