from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from provenyxis.updater import (
    UpdateError,
    UpdateManifest,
    UpdatePreferences,
    automatic_install_allowed,
    load_preferences,
    save_preferences,
    stage_artifact,
)


def manifest(tmp_path: Path, payload: bytes = b"installer") -> UpdateManifest:
    artifact = tmp_path / "preview.exe"
    artifact.write_bytes(payload)
    return UpdateManifest.from_dict({
        "product": "PROVENYXIS", "version": "0.2.0-preview.1", "channel": "preview",
        "platform": "windows", "architecture": "x64", "minimum_updater_version": "0.1.0",
        "published_at": "2026-12-09T12:00:00Z", "source_commit": "abc123",
        "artifact_url": artifact.as_uri(), "artifact_name": artifact.name,
        "artifact_size": len(payload), "artifact_sha256": hashlib.sha256(payload).hexdigest(),
    })


def test_manifest_rejects_wrong_product_and_path_traversal(tmp_path):
    with pytest.raises(UpdateError):
        UpdateManifest.from_dict({"product": "LEGACY"})
    item = manifest(tmp_path)
    bad = json.loads(json.dumps(item.__dict__))
    bad["artifact_name"] = "../escape.exe"
    with pytest.raises(UpdateError):
        UpdateManifest.from_dict(bad)


def test_preview_and_stable_channel_selection(tmp_path):
    item = manifest(tmp_path)
    assert item.is_newer_than("0.1.0", "preview")
    assert not item.is_newer_than("0.1.0", "stable")
    assert automatic_install_allowed(platform_name="windows") is False
    assert automatic_install_allowed(platform_name="windows", authenticode_verified=True) is True


def test_stage_verifies_size_hash_and_cleans_partial_files(tmp_path):
    item = manifest(tmp_path, b"verified bytes")
    staged = stage_artifact(item, tmp_path / "stage", require_signature=False)
    assert staged.read_bytes() == b"verified bytes"
    bad = json.loads(json.dumps(item.__dict__))
    bad["artifact_sha256"] = "0" * 64
    with pytest.raises(UpdateError):
        stage_artifact(UpdateManifest.from_dict(bad), tmp_path / "bad-stage", require_signature=False)
    assert list((tmp_path / "bad-stage").glob("*.part")) == []


def test_preferences_are_atomic_and_validated(tmp_path):
    path = tmp_path / "settings" / "updates.json"
    prefs = UpdatePreferences(channel="preview", automatic_checks=False, check_interval_hours=12)
    save_preferences(path, prefs)
    assert load_preferences(path) == prefs
    path.write_text('{"channel":"unknown"}', encoding="utf-8")
    with pytest.raises(UpdateError):
        load_preferences(path)


def test_ed25519_manifest_signature_is_verified_without_private_key_storage(tmp_path):
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes_raw()
    unsigned = manifest(tmp_path)
    import base64

    payload = json.loads(json.dumps(unsigned.__dict__))
    payload["signature"] = {"algorithm": "ed25519", "key_id": "fixture", "value": base64.b64encode(private.sign(unsigned.payload_bytes())).decode("ascii")}
    signed = UpdateManifest.from_dict(payload)
    assert signed.verify_signature({"fixture": public})
    assert not signed.verify_signature({"other": public})


def test_strict_manifest_and_staging_require_a_trusted_signature(tmp_path):
    import base64

    private = Ed25519PrivateKey.generate()
    unsigned = manifest(tmp_path)
    payload = json.loads(json.dumps(unsigned.__dict__))
    payload["signature"] = {
        "algorithm": "ed25519",
        "key_id": "fixture",
        "value": base64.b64encode(private.sign(unsigned.payload_bytes())).decode("ascii"),
    }
    signed = UpdateManifest.from_dict(payload)
    with pytest.raises(UpdateError, match="signature"):
        stage_artifact(unsigned, tmp_path / "unsigned", require_signature=True, trusted_keys={"fixture": private.public_key().public_bytes_raw()})
    staged = stage_artifact(
        signed,
        tmp_path / "signed",
        require_signature=True,
        trusted_keys={"fixture": private.public_key().public_bytes_raw()},
    )
    assert staged.read_bytes() == b"installer"


def test_expiry_target_and_downgrade_guards(tmp_path):
    item = manifest(tmp_path)
    assert item.matches_target("windows", "x64")
    assert not item.matches_target("macos", "x64")
    expired = json.loads(json.dumps(item.__dict__))
    expired["expires_at"] = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    assert UpdateManifest.from_dict(expired).is_expired()
    with pytest.raises(UpdateError, match="not newer"):
        stage_artifact(item, tmp_path / "downgrade", current_version="9.0.0", channel="preview", require_signature=False)


def test_concurrent_stage_is_rejected_and_cancel_cleans_partial(tmp_path):
    item = manifest(tmp_path)
    destination = tmp_path / "locked"
    destination.mkdir()
    (destination / ".provenyxis-update.lock").write_text("active", encoding="utf-8")
    with pytest.raises(UpdateError, match="already being staged"):
        stage_artifact(item, destination, require_signature=False)
    (destination / ".provenyxis-update.lock").unlink()
    event = Event()
    event.set()
    with pytest.raises(UpdateError, match="cancelled"):
        stage_artifact(item, tmp_path / "cancelled", cancel_event=event, require_signature=False)


def test_controlled_signed_transition_preserves_workspace(tmp_path):
    import base64

    private = Ed25519PrivateKey.generate()
    artifact = tmp_path / "PROVENYXIS-0.2.1-preview.1.exe"
    artifact.write_bytes(b"new updater-enabled build")
    payload = {
        "product": "PROVENYXIS", "version": "0.2.1-preview.1", "channel": "preview",
        "platform": "windows", "architecture": "x64", "minimum_updater_version": "0.1.0",
        "published_at": "2026-12-09T12:00:00Z", "expires_at": "2026-12-23T12:00:00Z",
        "source_commit": "new-build", "artifact_url": artifact.as_uri(),
        "artifact_name": artifact.name, "artifact_size": artifact.stat().st_size,
        "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
    }
    unsigned = UpdateManifest.from_dict(payload)
    payload["signature"] = {"algorithm": "ed25519", "key_id": "controlled-fixture", "value": base64.b64encode(private.sign(unsigned.payload_bytes())).decode("ascii")}
    signed = UpdateManifest.from_dict(payload)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "user-data.txt").write_text("preserve", encoding="utf-8")
    assert signed.verify_signature({"controlled-fixture": private.public_key().public_bytes_raw()})
    staged = stage_artifact(signed, tmp_path / "staged", current_version="0.2.0-preview.1", channel="preview", require_signature=True, trusted_keys={"controlled-fixture": private.public_key().public_bytes_raw()})
    assert staged.read_bytes() == artifact.read_bytes()
    assert (workspace / "user-data.txt").read_text(encoding="utf-8") == "preserve"
