"""Sign an update manifest with an externally-held Ed25519 private key.

This utility is intentionally not wired to a repository secret or default key.
The caller must provide a key file outside the repository, such as protected CI
secret materialized only for the signing step.
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from provenyxis.updater import UpdateError, load_manifest_bytes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--private-key-file", type=Path, required=True)
    parser.add_argument("--key-id", required=True)
    args = parser.parse_args()
    repo_root = Path(__file__).parents[1].resolve()
    key_path = args.private_key_file.expanduser().resolve()
    if repo_root in key_path.parents:
        raise SystemExit("refusing a private signing key located inside the repository")
    try:
        manifest = load_manifest_bytes(args.manifest.read_bytes(), require_signature=False)
        private = Ed25519PrivateKey.from_private_bytes(key_path.read_bytes())
    except (OSError, UpdateError, ValueError) as exc:
        raise SystemExit(f"cannot sign manifest: {exc}") from exc
    payload = json.loads(manifest.payload_bytes().decode("utf-8"))
    payload["signature"] = {"algorithm": "ed25519", "key_id": args.key_id, "value": base64.b64encode(private.sign(manifest.payload_bytes())).decode("ascii")}
    temporary = args.manifest.with_suffix(args.manifest.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(args.manifest)
    print(json.dumps({"manifest": str(args.manifest), "key_id": args.key_id, "signed": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
