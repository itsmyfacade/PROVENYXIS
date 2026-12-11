from __future__ import annotations

import base64
import hashlib
import json
from argparse import Namespace
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.release_gate import evaluate
from scripts.zero_cost_distribution_policy import ZERO_COST_POLICY_ID


def _fixture(tmp_path: Path, *, platform: str = "windows", zero_cost: bool = False) -> tuple[Namespace, dict[str, Path]]:
    artifact = tmp_path / "PROVENYXIS-preview.exe"
    artifact.write_bytes(b"release artifact")
    size = artifact.stat().st_size
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    expected = {"product": "PROVENYXIS", "version": "0.1.0-preview.1", "platform": platform, "architecture": "arm64" if platform == "macos" else "x64", "source_commit": "a" * 40, "release_id": "release-1", "artifact_sha256": digest, "artifact_size": size}
    private = Ed25519PrivateKey.generate()
    payload = dict(expected)
    payload.update({"channel": "preview", "signature": {}})
    payload["signature"] = {"algorithm": "ed25519", "key_id": "fixture", "value": base64.b64encode(private.sign(json.dumps({k: v for k, v in payload.items() if k != "signature"}, sort_keys=True, separators=(",", ":")).encode())).decode()}
    paths = {"artifact": artifact}
    inventory_value = {**expected, "internal_inventory_sha256": "i" * 64}
    for name, value in (("inventory", inventory_value), ("sbom", {**expected}), ("notices", {**expected})):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        paths[name] = path
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    paths["manifest"] = manifest
    key = tmp_path / "public.key"
    key.write_text(base64.b64encode(private.public_key().public_bytes_raw()).decode(), encoding="ascii")
    paths["trusted_public_key"] = key
    evidence_keys = {}
    for role in ("platform", "licensing", "founder"):
        evidence_private = Ed25519PrivateKey.generate()
        evidence_key = tmp_path / f"{role}-evidence-public.key"
        evidence_key.write_text(base64.b64encode(evidence_private.public_key().public_bytes_raw()).decode(), encoding="ascii")
        evidence_keys[role] = evidence_private
        paths[f"{role}_evidence_public_key"] = evidence_key
    for name, extra in (
        ("windows_evidence", {"signature_status": "Valid", "trust_chain": "Trusted", "timestamp_valid": True, "file_digest_algorithm": "SHA256"}),
        ("macos_evidence", {"codesign_valid": True, "notarization_status": "Accepted", "stapled_ticket": True, "gatekeeper_status": "accepted"}),
        ("licensing_evidence", {"clearance_status": "cleared"}),
        ("founder_evidence", {"decision": "approved"}),
    ):
        if zero_cost and name in {"windows_evidence", "macos_evidence"}:
            extra = {"acceptance_status": "verified", "operating_system_trust": "not-provided"}
            if platform == "macos":
                extra.update({"codesign_valid": True, "signature_type": "adhoc"})
            if platform == "windows":
                extra["installer_type"] = "nsis"
        path = tmp_path / f"{name}.json"
        role = "platform" if name in {"windows_evidence", "macos_evidence"} else "licensing" if name == "licensing_evidence" else "founder"
        evidence = {**expected, **extra, "evidence_id": name, "verified_at": "2026-12-10T00:00:00Z"}
        evidence["evidence_signature"] = {"algorithm": "ed25519", "signer_role": role, "key_id": f"fixture-{role}", "value": base64.b64encode(evidence_keys[role].sign(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode())).decode()}
        path.write_text(json.dumps(evidence), encoding="utf-8")
        paths[name] = path
    args = Namespace(**paths, version=expected["version"], platform=platform, architecture=expected["architecture"], source_commit=expected["source_commit"], release_id=expected["release_id"], simulation=False, release_policy=ZERO_COST_POLICY_ID if zero_cost else "provenyxis-commercial-trust-v1", installer_artifact=None, installer_evidence=None)
    if zero_cost:
        claim = {**expected, "policy_id": ZERO_COST_POLICY_ID, "channel": "macos-adhoc" if platform == "macos" else "windows-portable", "internal_inventory_sha256": "i" * 64, "operating_system_trust": "not-provided", "publication_authorized_by_this_module": False}
        claim_path = tmp_path / "zero-cost-claim.json"
        claim_path.write_text(json.dumps(claim), encoding="utf-8")
        paths["policy_claim"] = claim_path
        args.policy_claim = claim_path
        args.platform_acceptance_evidence = paths["macos_evidence"] if platform == "macos" else paths["windows_evidence"]
    return args, paths


def test_release_gate_requires_real_evidence_and_rejects_simulation_as_authorization(tmp_path: Path):
    args, _ = _fixture(tmp_path)
    status, checks, failures = evaluate(args)
    assert status == "VERIFIED", (checks, failures)
    args.simulation = True
    status, _, _ = evaluate(args)
    assert status == "SIMULATED_NOT_RELEASE_AUTHORIZED"


@pytest.mark.parametrize("field", ["signature", "artifact_sha256", "artifact_size", "source_commit"])
def test_release_gate_rejects_tampered_manifest_or_artifact_binding(tmp_path: Path, field: str):
    args, paths = _fixture(tmp_path)
    payload = json.loads(paths["manifest"].read_text(encoding="utf-8"))
    if field == "signature":
        payload["signature"]["value"] = base64.b64encode(b"forged").decode()
    elif field == "artifact_sha256":
        payload[field] = "0" * 64
    elif field == "artifact_size":
        payload[field] += 1
    else:
        payload[field] = "b" * 40
    paths["manifest"].write_text(json.dumps(payload), encoding="utf-8")
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


@pytest.mark.parametrize("name", ["trusted_public_key", "platform_evidence_public_key", "licensing_evidence_public_key", "founder_evidence_public_key", "windows_evidence", "licensing_evidence", "founder_evidence"])
def test_release_gate_rejects_missing_or_untrusted_release_evidence(tmp_path: Path, name: str):
    args, paths = _fixture(tmp_path)
    paths[name].unlink()
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_release_gate_rejects_cross_purpose_evidence_signature(tmp_path: Path):
    args, paths = _fixture(tmp_path)
    payload = json.loads(paths["founder_evidence"].read_text(encoding="utf-8"))
    payload["evidence_signature"]["signer_role"] = "licensing"
    paths["founder_evidence"].write_text(json.dumps(payload), encoding="utf-8")
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_zero_cost_macos_accepts_verified_adhoc_evidence_without_notarization(tmp_path: Path):
    args, _ = _fixture(tmp_path, platform="macos", zero_cost=True)
    status, checks, failures = evaluate(args)
    assert status == "VERIFIED", (checks, failures)
    assert checks["platform_publisher_trust"] == "DISCLOSED_NOT_PROVIDED"
    assert "macos_notarization" not in checks


@pytest.mark.parametrize("mutation", ["missing", "invalid"])
def test_zero_cost_macos_rejects_missing_or_invalid_adhoc_evidence(tmp_path: Path, mutation: str):
    args, paths = _fixture(tmp_path, platform="macos", zero_cost=True)
    if mutation == "missing":
        paths["macos_evidence"].unlink()
    else:
        evidence = json.loads(paths["macos_evidence"].read_text(encoding="utf-8"))
        evidence["signature_type"] = "developer-id"
        paths["macos_evidence"].write_text(json.dumps(evidence), encoding="utf-8")
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_commercial_macos_still_requires_notarization(tmp_path: Path):
    args, paths = _fixture(tmp_path, platform="macos")
    paths["macos_evidence"].unlink()
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_zero_cost_windows_installer_uses_own_artifact_specific_acceptance(tmp_path: Path):
    args, paths = _fixture(tmp_path, zero_cost=True)
    args.policy_claim.write_text(json.dumps({**json.loads(args.policy_claim.read_text()), "channel": "windows-installer"}), encoding="utf-8")
    args.installer_artifact = paths["artifact"]
    args.installer_evidence = paths["windows_evidence"]
    status, checks, failures = evaluate(args)
    assert status == "VERIFIED", (checks, failures)
    assert checks["windows_installer_acceptance"] == "VERIFIED"


def test_zero_cost_windows_rejects_cross_artifact_installer_evidence(tmp_path: Path):
    args, paths = _fixture(tmp_path, zero_cost=True)
    args.installer_artifact = tmp_path / "different-installer.exe"
    args.installer_artifact.write_bytes(b"different installer bytes")
    args.installer_evidence = paths["windows_evidence"]
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_zero_cost_windows_rejects_missing_installer_evidence(tmp_path: Path):
    args, paths = _fixture(tmp_path, zero_cost=True)
    args.installer_artifact = paths["artifact"]
    args.installer_evidence = None
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_commercial_windows_installer_still_requires_authenticode(tmp_path: Path):
    args, paths = _fixture(tmp_path)
    args.installer_artifact = paths["artifact"]
    args.installer_evidence = paths["licensing_evidence"]
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_unknown_release_policy_fails_closed(tmp_path: Path):
    args, _ = _fixture(tmp_path)
    args.release_policy = "provenyxis-unknown-v1"
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures


def test_zero_cost_release_requires_founder_authorization(tmp_path: Path):
    args, paths = _fixture(tmp_path, zero_cost=True)
    paths["founder_evidence"].unlink()
    status, _, failures = evaluate(args)
    assert status == "BLOCKED_EXTERNAL"
    assert failures
