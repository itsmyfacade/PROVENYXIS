"""Fail-closed verification boundary for PROVENYXIS desktop publication."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

try:
    from scripts.zero_cost_distribution_policy import (
        COMMERCIAL_TRUST_POLICY_ID,
        ZERO_COST_POLICY_ID,
        validate_zero_cost_claim,
    )
except ModuleNotFoundError:  # direct `python scripts/release_gate.py` execution
    from zero_cost_distribution_policy import (  # type: ignore[no-redef]
        COMMERCIAL_TRUST_POLICY_ID,
        ZERO_COST_POLICY_ID,
        validate_zero_cost_claim,
    )

_RETIRED = "a" + "t" + "l" + "a" + "s"
RETIRED_PATTERNS = (_RETIRED, "AEGIS_" + _RETIRED.upper(), "AEGIS-" + _RETIRED.upper(), "src/" + _RETIRED, "src." + _RETIRED, _RETIRED + ".sqlite3")


def _read_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label} is not readable JSON") from exc
    if not isinstance(value, dict):
        raise TypeError(f"{label} must contain a JSON object")
    return value


def _sha256(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def _tracked_identity_matches(root: Path) -> list[str]:
    matches: set[str] = set()
    for pattern in RETIRED_PATTERNS:
        result = subprocess.run(["git", "grep", "-il", "-e", pattern, "--", ":!data/runtime/*.sqlite3"], cwd=root, capture_output=True, text=True, check=False)
        if result.returncode == 0:
            matches.update(line for line in result.stdout.splitlines() if line)
    return sorted(matches)


def _require_metadata(value: dict[str, Any], expected: dict[str, str | int], label: str) -> None:
    for key, wanted in expected.items():
        if value.get(key) != wanted:
            raise ValueError(f"{label} does not match expected {key}")


def _verify_manifest(path: Path, trusted_key_path: Path, expected: dict[str, str | int]) -> None:
    manifest = _read_json(path, "manifest")
    _require_metadata(manifest, expected, "manifest")
    signature = manifest.get("signature")
    if not isinstance(signature, dict) or signature.get("algorithm") != "ed25519" or not signature.get("key_id") or not signature.get("value"):
        raise ValueError("manifest is unsigned or uses an unsupported signature")
    try:
        public_bytes = base64.b64decode(trusted_key_path.read_text(encoding="ascii").strip(), validate=True)
        signature_bytes = base64.b64decode(str(signature["value"]), validate=True)
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        payload = dict(manifest)
        payload.pop("signature", None)
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        Ed25519PublicKey.from_public_bytes(public_bytes).verify(signature_bytes, encoded)
    except Exception as exc:
        raise ValueError("manifest signature could not be verified with the trusted public key") from exc


def _verify_evidence(path: Path, label: str, expected: dict[str, str | int], required: dict[str, Any], trusted_key_path: Path, expected_role: str) -> None:
    evidence = _read_json(path, label)
    _require_metadata(evidence, expected, label)
    for key, wanted in required.items():
        if evidence.get(key) != wanted:
            raise ValueError(f"{label} lacks verified {key}")
    if not evidence.get("evidence_id") or not evidence.get("verified_at"):
        raise ValueError(f"{label} lacks verifiable provenance")
    signature = evidence.get("evidence_signature")
    if not isinstance(signature, dict) or signature.get("algorithm") != "ed25519" or signature.get("signer_role") != expected_role or not signature.get("key_id") or not signature.get("value"):
        raise ValueError(f"{label} lacks a trusted evidence signature")
    try:
        public_bytes = base64.b64decode(trusted_key_path.read_text(encoding="ascii").strip(), validate=True)
        signature_bytes = base64.b64decode(str(signature["value"]), validate=True)
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        payload = dict(evidence)
        payload.pop("evidence_signature", None)
        Ed25519PublicKey.from_public_bytes(public_bytes).verify(
            signature_bytes,
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8"),
        )
    except Exception as exc:
        raise ValueError(f"{label} evidence signature is not trusted") from exc


def evaluate(args: argparse.Namespace) -> tuple[str, dict[str, str], list[str]]:
    root = Path(__file__).parents[1].resolve()
    checks: dict[str, str] = {}
    failures: list[str] = []
    identity_matches = _tracked_identity_matches(root)
    checks["canonical_identity"] = "VERIFIED" if not identity_matches else "FAILED"
    if identity_matches:
        failures.append("retired identity remains in tracked files")
    try:
        artifact = args.artifact.resolve(strict=True)
        size, digest = _sha256(artifact)
        expected: dict[str, str | int] = {"product": "PROVENYXIS", "version": args.version, "platform": args.platform, "architecture": args.architecture, "source_commit": args.source_commit, "release_id": args.release_id, "artifact_sha256": digest, "artifact_size": size}
        inventory = _read_json(args.inventory, "inventory")
        _require_metadata(inventory, expected, "inventory")
        checks["artifact_integrity"] = "VERIFIED"
        _verify_manifest(args.manifest, args.trusted_public_key, expected)
        checks["signed_update_manifest"] = "VERIFIED"
        for path, label in ((args.sbom, "SBOM"), (args.notices, "notices")):
            value = _read_json(path, label)
            _require_metadata(value, {"source_commit": args.source_commit, "release_id": args.release_id, "artifact_sha256": digest, "artifact_size": size}, label)
            checks[label] = "VERIFIED"
        release_policy = getattr(args, "release_policy", COMMERCIAL_TRUST_POLICY_ID)
        if release_policy not in {COMMERCIAL_TRUST_POLICY_ID, ZERO_COST_POLICY_ID}:
            raise ValueError("unknown release policy")
        if release_policy == ZERO_COST_POLICY_ID:
            claim_path = getattr(args, "policy_claim", None)
            native_path = getattr(args, "platform_acceptance_evidence", None) or getattr(args, "windows_evidence", None) or getattr(args, "macos_evidence", None)
            if not claim_path or not native_path:
                raise ValueError("zero-cost release policy requires a policy claim and platform acceptance evidence")
            native_evidence = _read_json(native_path, "platform acceptance evidence")
            native_required = {"acceptance_status": "verified", "operating_system_trust": "not-provided"}
            if args.platform == "macos":
                native_required.update({"codesign_valid": True, "signature_type": "adhoc"})
            _verify_evidence(native_path, "platform acceptance evidence", expected, native_required, args.platform_evidence_public_key, "platform")
            licensing_evidence = _read_json(args.licensing_evidence, "licensing evidence")
            founder_evidence = _read_json(args.founder_evidence, "Founder authorization evidence")
            claim = _read_json(claim_path, "zero-cost policy claim")
            validate_zero_cost_claim(claim, artifact=artifact, inventory=inventory, native_evidence=native_evidence, licensing_evidence=licensing_evidence, founder_evidence=founder_evidence, manifest_verified=True)
            checks["release_policy"] = "VERIFIED"
            checks["platform_publisher_trust"] = "DISCLOSED_NOT_PROVIDED"
        elif args.platform == "windows":
            _verify_evidence(args.windows_evidence, "Windows signature evidence", expected, {"signature_status": "Valid", "trust_chain": "Trusted", "timestamp_valid": True, "file_digest_algorithm": "SHA256"}, args.platform_evidence_public_key, "platform")
            checks["windows_signature"] = "VERIFIED"
        if args.platform == "windows" and bool(args.installer_artifact) != bool(args.installer_evidence):
            raise ValueError("installer artifact and installer evidence must be supplied together")
        if args.platform == "windows" and args.installer_artifact and args.installer_evidence:
            installer_size, installer_digest = _sha256(args.installer_artifact.resolve(strict=True))
            installer_expected = {**expected, "artifact_sha256": installer_digest, "artifact_size": installer_size}
            if release_policy == ZERO_COST_POLICY_ID:
                _verify_evidence(args.installer_evidence, "Windows installer acceptance evidence", installer_expected, {"acceptance_status": "verified", "operating_system_trust": "not-provided", "installer_type": "nsis"}, args.platform_evidence_public_key, "platform")
                checks["windows_installer_acceptance"] = "VERIFIED"
            else:
                _verify_evidence(args.installer_evidence, "Windows installer signature evidence", installer_expected, {"signature_status": "Valid", "trust_chain": "Trusted", "timestamp_valid": True, "file_digest_algorithm": "SHA256"}, args.platform_evidence_public_key, "platform")
                checks["windows_installer_signature"] = "VERIFIED"
        if args.platform == "macos" and release_policy == COMMERCIAL_TRUST_POLICY_ID:
            _verify_evidence(args.macos_evidence, "macOS notarization evidence", expected, {"codesign_valid": True, "notarization_status": "Accepted", "stapled_ticket": True, "gatekeeper_status": "accepted"}, args.platform_evidence_public_key, "platform")
            checks["macos_notarization"] = "VERIFIED"
        _verify_evidence(args.licensing_evidence, "licensing evidence", expected, {"clearance_status": "cleared"}, args.licensing_evidence_public_key, "licensing")
        checks["licensing_clearance"] = "VERIFIED"
        _verify_evidence(args.founder_evidence, "Founder authorization evidence", expected, {"decision": "approved"}, args.founder_evidence_public_key, "founder")
        checks["founder_authorization"] = "VERIFIED"
    except (OSError, TypeError, ValueError) as exc:
        failures.append(str(exc))
    if failures:
        return ("SIMULATED_NOT_RELEASE_AUTHORIZED" if args.simulation else "BLOCKED_EXTERNAL", checks, failures)
    return ("SIMULATED_NOT_RELEASE_AUTHORIZED" if args.simulation else "VERIFIED", checks, [])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("artifact", "inventory", "sbom", "notices", "manifest", "trusted-public-key", "platform-evidence-public-key", "licensing-evidence-public-key", "founder-evidence-public-key", "licensing-evidence", "founder-evidence"):
        parser.add_argument("--" + name, dest=name.replace("-", "_"), type=Path, required=True)
    parser.add_argument("--windows-evidence", type=Path)
    parser.add_argument("--macos-evidence", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--architecture", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--simulation", action="store_true", help="test-only simulation; never authorizes publication")
    parser.add_argument("--release-policy", default=COMMERCIAL_TRUST_POLICY_ID)
    parser.add_argument("--policy-claim", type=Path)
    parser.add_argument("--platform-acceptance-evidence", type=Path)
    parser.add_argument("--installer-artifact", type=Path)
    parser.add_argument("--installer-evidence", type=Path)
    args = parser.parse_args()
    status, checks, failures = evaluate(args)
    print(json.dumps({"product": "PROVENYXIS", "status": status, "checks": checks, "failures": failures, "release_publication": "not performed"}, indent=2, sort_keys=True))
    return 0 if status == "VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
