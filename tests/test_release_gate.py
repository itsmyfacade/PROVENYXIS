from __future__ import annotations

import base64
import hashlib
import json
from argparse import Namespace
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.release_gate import evaluate


def _fixture(tmp_path: Path) -> tuple[Namespace, dict[str, Path]]:
    artifact = tmp_path / "PROVENYXIS-preview.exe"
    artifact.write_bytes(b"release artifact")
    size = artifact.stat().st_size
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    expected = {"product": "PROVENYXIS", "version": "0.1.0-preview.1", "platform": "windows", "architecture": "x64", "source_commit": "a" * 40, "release_id": "release-1", "artifact_sha256": digest, "artifact_size": size}
    private = Ed25519PrivateKey.generate()
    payload = dict(expected)
    payload.update({"channel": "preview", "signature": {}})
    payload["signature"] = {"algorithm": "ed25519", "key_id": "fixture", "value": base64.b64encode(private.sign(json.dumps({k: v for k, v in payload.items() if k != "signature"}, sort_keys=True, separators=(",", ":")).encode())).decode()}
    paths = {"artifact": artifact}
    for name, value in (("inventory", expected), ("sbom", {**expected}), ("notices", {**expected})):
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
        path = tmp_path / f"{name}.json"
        role = "platform" if name in {"windows_evidence", "macos_evidence"} else "licensing" if name == "licensing_evidence" else "founder"
        evidence = {**expected, **extra, "evidence_id": name, "verified_at": "2026-12-10T00:00:00Z"}
        evidence["evidence_signature"] = {"algorithm": "ed25519", "signer_role": role, "key_id": f"fixture-{role}", "value": base64.b64encode(evidence_keys[role].sign(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode())).decode()}
        path.write_text(json.dumps(evidence), encoding="utf-8")
        paths[name] = path
    args = Namespace(**paths, version=expected["version"], platform="windows", architecture="x64", source_commit=expected["source_commit"], release_id=expected["release_id"], simulation=False, installer_artifact=None, installer_evidence=None)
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
