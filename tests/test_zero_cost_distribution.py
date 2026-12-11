from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.prepare_release_staging import (
    DIRECTORIES,
    accept_artifact,
    intake_artifact,
    prepare,
    verify_accepted_artifact,
)
from scripts.zero_cost_distribution_policy import (
    ZERO_COST_POLICY_ID,
    describe,
    validate_disclosure,
    validate_zero_cost_claim,
)


def test_zero_cost_policy_discloses_missing_operating_system_trust():
    policy = describe(ZERO_COST_POLICY_ID, "windows")
    assert policy["operating_system_trust"] == "not-provided"
    assert policy["publication_authorized_by_this_module"] is False
    validate_disclosure(
        ZERO_COST_POLICY_ID,
        "windows",
        {"policy_id": ZERO_COST_POLICY_ID, "platform": "windows", "operating_system_trust": "not-provided", "manifest_signature": "ed25519", "founder_authorization": True},
    )


def test_zero_cost_policy_rejects_publisher_trust_claims():
    with pytest.raises(ValueError, match="publisher trust"):
        validate_disclosure(
            ZERO_COST_POLICY_ID,
            "windows",
            {"policy_id": ZERO_COST_POLICY_ID, "platform": "windows", "operating_system_trust": "authenticode-trusted", "manifest_signature": "ed25519", "founder_authorization": True},
        )


def test_release_staging_is_explicit_and_git_excluded(tmp_path: Path):
    root = tmp_path / "release-staging"
    metadata = prepare(root, release_id="preview-0", version="0.1.0-preview.0", source_commit="a" * 40, policy_id=ZERO_COST_POLICY_ID)
    assert set(DIRECTORIES) == {path.name for path in root.iterdir() if path.is_dir()}
    assert json.loads((root / "staging-metadata.json").read_text(encoding="utf-8")) == metadata
    assert (root / ".gitignore").read_text(encoding="utf-8") == "*\n!.gitignore\n"


def test_release_staging_rejects_repository_path():
    with pytest.raises(ValueError, match="outside the repository"):
        prepare(Path(__file__).parents[1] / "release-staging", release_id="x", version="0.1.0-preview.0", source_commit="a" * 40, policy_id=ZERO_COST_POLICY_ID)


def test_release_staging_intake_is_digest_bound_and_refuses_overwrite(tmp_path: Path):
    root = tmp_path / "staging"
    prepare(root, release_id="release-1", version="0.1.0-preview.0", source_commit="a" * 40, policy_id=ZERO_COST_POLICY_ID)
    source = tmp_path / "artifact.zip"
    source.write_bytes(b"candidate")
    record = intake_artifact(root, source, release_id="release-1", version="0.1.0-preview.0", source_commit="a" * 40, policy_id=ZERO_COST_POLICY_ID)
    assert record["artifact_size"] == len(b"candidate")
    with pytest.raises(ValueError, match="duplicate or overwrite"):
        intake_artifact(root, source, release_id="release-1", version="0.1.0-preview.0", source_commit="a" * 40, policy_id=ZERO_COST_POLICY_ID)


def test_zero_cost_claim_rejects_unbound_artifact(tmp_path: Path):
    artifact = tmp_path / "artifact.zip"
    artifact.write_bytes(b"bytes")
    with pytest.raises(ValueError, match="exact artifact bytes"):
        validate_zero_cost_claim(
            {"policy_id": ZERO_COST_POLICY_ID, "product": "PROVENYXIS", "version": "0.1.0-preview.0", "source_commit": "a" * 40, "release_id": "release-1", "platform": "windows", "architecture": "x64", "channel": "windows-portable", "artifact_sha256": "0" * 64, "artifact_size": 5, "internal_inventory_sha256": "1" * 64, "operating_system_trust": "not-provided", "publication_authorized_by_this_module": False},
            artifact=artifact, inventory={}, native_evidence={}, licensing_evidence={}, founder_evidence={}, manifest_verified=True,
        )


def test_staging_acceptance_binds_evidence_and_detects_tampering(tmp_path: Path):
    root = tmp_path / "staging"
    prepare(root, release_id="release-1", version="0.1.0-preview.0", source_commit="a" * 40, policy_id=ZERO_COST_POLICY_ID)
    source = tmp_path / "artifact.zip"
    source.write_bytes(b"candidate")
    intake_artifact(root, source, release_id="release-1", version="0.1.0-preview.0", source_commit="a" * 40, policy_id=ZERO_COST_POLICY_ID)
    associations = {key: key + "-digest" for key in ("internal_inventory_sha256", "sbom_sha256", "notices_sha256", "acceptance_sha256", "licensing_sha256", "manifest_sha256", "authorization_sha256")}
    associations["release_policy_id"] = ZERO_COST_POLICY_ID
    accepted = accept_artifact(root, "artifact.zip", associations=associations)
    assert accepted["status"] == "accepted"
    assert verify_accepted_artifact(root, "artifact.zip")["accepted_artifact_sha256"]
    target = root / "accepted" / "artifact.zip"
    target.chmod(0o600)
    target.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="no longer match"):
        verify_accepted_artifact(root, "artifact.zip")
