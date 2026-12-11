from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scripts.release_transaction import PublicationError, publish_verified_draft
from scripts.verify_release_publication import verify


class FakeProvider:
    def __init__(self, root: Path):
        self.root = root
        self.assets: dict[str, bytes] = {}
        self.published = False
        self.created = False
        self.tamper = False
        self.extra = False

    def create_draft(self, tag: str, target_commit: str) -> str:
        assert tag and target_commit
        self.created = True
        return "draft-1"

    def upload(self, release_id: str, asset) -> None:
        self.assets[asset.name] = asset.path.read_bytes()

    def list_assets(self, release_id: str) -> list[dict[str, object]]:
        values = [{"name": name, "size": len(data), "digest": f"sha256:{hashlib.sha256(data).hexdigest()}"} for name, data in self.assets.items()]
        if self.extra:
            values.append({"name": "unexpected.bin", "size": 1, "digest": "sha256:" + "0" * 64})
        return values

    def download_asset(self, release_id: str, name: str) -> bytes:
        data = self.assets[name]
        return data + b"tampered" if self.tamper else data

    def publish(self, release_id: str) -> None:
        self.published = True


def _fixture(tmp_path: Path) -> tuple[Path, list[str]]:
    root = tmp_path / "approved"
    root.mkdir()
    (root / "PROVENYXIS.zip").write_bytes(b"approved bytes")
    (root / "PROVENYXIS.zip.sha256").write_text("approved checksum", encoding="ascii")
    return root, ["PROVENYXIS.zip", "PROVENYXIS.zip.sha256"]


def test_draft_transaction_publishes_only_after_authenticated_verification(tmp_path: Path):
    root, names = _fixture(tmp_path)
    provider = FakeProvider(tmp_path)
    assert publish_verified_draft(provider, tag="v1", target_commit="abc", root=root, names=names, revalidate_authorization=lambda: True) == "draft-1"
    assert provider.published


@pytest.mark.parametrize("failure", ["tamper", "extra", "authorization"])
def test_failed_transaction_never_publishes(tmp_path: Path, failure: str):
    root, names = _fixture(tmp_path)
    provider = FakeProvider(tmp_path)
    if failure == "tamper":
        provider.tamper = True
    if failure == "extra":
        provider.extra = True
    authorized = failure != "authorization"
    with pytest.raises(PublicationError):
        publish_verified_draft(provider, tag="v1", target_commit="abc", root=root, names=names, revalidate_authorization=lambda: authorized)
    assert not provider.published


def test_publication_verifier_rejects_non_draft_or_substituted_bytes(tmp_path: Path):
    root, names = _fixture(tmp_path)
    retrieved = tmp_path / "retrieved"
    retrieved.mkdir()
    for name in names:
        (retrieved / name).write_bytes((root / name).read_bytes())
    metadata = tmp_path / "metadata.json"
    digest = hashlib.sha256((root / names[0]).read_bytes()).hexdigest()
    metadata.write_text(json.dumps({"isDraft": True, "assets": [{"name": names[0], "size": (root / names[0]).stat().st_size, "digest": f"sha256:{digest}"}, {"name": names[1], "size": (root / names[1]).stat().st_size}]}), encoding="utf-8")
    assert verify(metadata, root, retrieved, names) == []
    (retrieved / names[0]).write_bytes(b"substituted")
    assert verify(metadata, root, retrieved, names)
