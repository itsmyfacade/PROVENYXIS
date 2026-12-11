from __future__ import annotations

import base64
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.resolve_release_version import resolve
from scripts.verify_release_assets import expected_assets, verify


def _write_allowlist(root: Path, version: str, commit: str, release_id: str) -> None:
    evidence_private = Ed25519PrivateKey.generate()
    for name in expected_assets(version):
        path = root / name
        if name.endswith(".sha256"):
            continue
        if name.endswith(".json"):
            payload = {"source_commit": commit, "release_id": release_id}
            if "evidence" in name or "authorization" in name or "clearance" in name:
                payload.update({"evidence_id": name, "verified_at": "2026-12-10T00:00:00Z"})
                payload["evidence_signature"] = {"algorithm": "ed25519", "key_id": "fixture", "value": base64.b64encode(evidence_private.sign(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())).decode()}
            path.write_text(json.dumps(payload), encoding="utf-8")
        else:
            path.write_bytes(b"artifact")
    for name in expected_assets(version):
        if name.endswith(".sha256"):
            target = root / name.removesuffix(".sha256")
            digest = __import__("hashlib").sha256(target.read_bytes()).hexdigest()
            name_path = root / name
            name_path.write_text(f"{digest}  {target.name}", encoding="ascii")


def test_release_assets_accepts_only_complete_allowlist(tmp_path: Path):
    _write_allowlist(tmp_path, "0.1.0-preview.1", "a" * 40, "release-1")
    assert verify(tmp_path, "0.1.0-preview.1", "a" * 40, "release-1") == []


def test_release_assets_rejects_unexpected_and_stale_files(tmp_path: Path):
    _write_allowlist(tmp_path, "0.1.0-preview.1", "a" * 40, "release-1")
    (tmp_path / "unapproved.bin").write_bytes(b"not allowed")
    payload = json.loads((tmp_path / "provenyxis-windows-sbom.json").read_text(encoding="utf-8"))
    payload["release_id"] = "old-release"
    (tmp_path / "provenyxis-windows-sbom.json").write_text(json.dumps(payload), encoding="utf-8")
    failures = verify(tmp_path, "0.1.0-preview.1", "a" * 40, "release-1")
    assert any("unexpected asset" in failure for failure in failures)
    assert any("release identity mismatch" in failure for failure in failures)


def test_release_workflow_consumes_generated_windows_supply_chain_files():
    workflow = (Path(__file__).parents[1] / ".github" / "workflows" / "desktop-release.yml").read_text(encoding="utf-8")
    assert "release/provenyxis-windows-sbom.json" in workflow
    assert "release/provenyxis-windows-notices.json" in workflow
    assert "release/provenyxis-python-sbom.json" not in workflow
    assert "release/THIRD_PARTY_NOTICES.json" not in workflow


def test_release_version_resolution_rejects_branch_and_tag_mismatches():
    assert resolve("branch", "feature/demo", "0.1.0-preview.3") == "0.1.0-preview.3"
    assert resolve("tag", "v0.1.0-preview.3", None) == "0.1.0-preview.3"
    for ref_type, ref_name, diagnostic in (
        ("branch", "feature/demo", "main"),
        ("tag", "0.1.0-preview.3", None),
        ("tag", "v0.1.0", None),
    ):
        try:
            resolve(ref_type, ref_name, diagnostic)
        except ValueError:
            continue
        raise AssertionError("invalid release version context was accepted")


def test_desktop_binary_workflows_fail_closed_before_public_transport():
    root = Path(__file__).parents[1] / ".github" / "workflows"
    desktop_release = (root / "desktop-release.yml").read_text(encoding="utf-8")
    mac_diagnostic = (root / "macos-diagnostic.yml").read_text(encoding="utf-8")
    assert "actions/upload-artifact" not in desktop_release
    assert "actions/upload-artifact" not in mac_diagnostic
    assert "Refuse publication without secure private artifact transport" in desktop_release
