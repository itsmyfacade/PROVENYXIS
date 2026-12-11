"""Create a release manifest from an already-produced artifact.

The default output is explicitly unsigned preview metadata. Production signing
is intentionally not implemented with a repository-held private key.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--download-url", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--channel", choices=("stable", "preview"), required=True)
    parser.add_argument("--platform", choices=("windows", "macos"), required=True)
    parser.add_argument("--architecture", choices=("x64", "arm64"), required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--minimum-updater-version", default="0.1.0")
    parser.add_argument("--release-policy", default="provenyxis-commercial-trust-v1")
    args = parser.parse_args()
    if urlparse(args.download_url).scheme not in {"https", "file"}:
        args.download_url = args.artifact.resolve().as_uri()
    digest = hashlib.sha256(args.artifact.read_bytes()).hexdigest()
    payload = {
        "product": "PROVENYXIS",
        "version": args.version,
        "channel": args.channel,
        "platform": args.platform,
        "architecture": args.architecture,
        "minimum_updater_version": args.minimum_updater_version,
        "published_at": datetime.now(UTC).isoformat(),
        "expires_at": (datetime.now(UTC) + timedelta(days=14)).isoformat(),
        "source_commit": args.source_commit,
        "artifact_url": args.download_url,
        "artifact_name": args.artifact.name,
        "artifact_size": args.artifact.stat().st_size,
        "artifact_sha256": digest,
        "signature": None,
        "authenticity": "unsigned-preview-metadata",
        "release_notes": "Unsigned development preview; installation remains user-controlled.",
        "release_policy": args.release_policy,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "sha256": digest, "bytes": payload["artifact_size"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
