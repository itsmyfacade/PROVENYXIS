"""Fail-closed draft release transaction primitives.

The provider interface is deliberately small so publication behavior can be
tested without contacting GitHub. A failed transaction leaves the draft
unpublished for explicit recovery and never attempts an automatic retry or
overwrite.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class PublicationError(RuntimeError):
    """A release transaction could not reach a verified publication point."""


@dataclass(frozen=True)
class ApprovedAsset:
    name: str
    path: Path
    size: int
    sha256: str


class ReleaseProvider(Protocol):
    def create_draft(self, tag: str, target_commit: str) -> str: ...

    def upload(self, release_id: str, asset: ApprovedAsset) -> None: ...

    def list_assets(self, release_id: str) -> list[dict[str, object]]: ...

    def download_asset(self, release_id: str, name: str) -> bytes: ...

    def publish(self, release_id: str) -> None: ...


def approved_assets(root: Path, names: list[str]) -> list[ApprovedAsset]:
    if len(names) != len(set(names)):
        raise PublicationError("publication asset list contains duplicates")
    root = root.resolve(strict=True)
    assets: list[ApprovedAsset] = []
    for name in names:
        path = (root / name).resolve(strict=True)
        if path.parent != root or path.name != name or not path.is_file():
            raise PublicationError(f"approved publication asset is invalid: {name}")
        data = path.read_bytes()
        assets.append(ApprovedAsset(name, path, len(data), hashlib.sha256(data).hexdigest()))
    return assets


def _verify_remote_assets(provider: ReleaseProvider, release_id: str, assets: list[ApprovedAsset]) -> None:
    expected = {asset.name: asset for asset in assets}
    remote = provider.list_assets(release_id)
    names = [str(item.get("name", "")) for item in remote]
    if len(names) != len(set(names)):
        raise PublicationError("provider returned duplicate release assets")
    if set(names) != set(expected):
        raise PublicationError("provider release assets do not match the approved allowlist")
    for item in remote:
        name = str(item["name"])
        asset = expected[name]
        if item.get("size") != asset.size:
            raise PublicationError(f"provider size mismatch for {name}")
        remote_digest = item.get("digest")
        if remote_digest and str(remote_digest).removeprefix("sha256:").lower() != asset.sha256:
            raise PublicationError(f"provider digest mismatch for {name}")
        retrieved = provider.download_asset(release_id, name)
        if len(retrieved) != asset.size or hashlib.sha256(retrieved).hexdigest() != asset.sha256:
            raise PublicationError(f"authenticated retrieval mismatch for {name}")


def publish_verified_draft(
    provider: ReleaseProvider,
    *,
    tag: str,
    target_commit: str,
    root: Path,
    names: list[str],
    revalidate_authorization: callable,
) -> str:
    """Publish only after draft upload and authenticated byte verification."""
    assets = approved_assets(root, names)
    release_id = provider.create_draft(tag, target_commit)
    try:
        for asset in assets:
            provider.upload(release_id, asset)
        _verify_remote_assets(provider, release_id, assets)
        if not revalidate_authorization():
            raise PublicationError("release authorization was not valid at publication time")
        provider.publish(release_id)
        return release_id
    except Exception as exc:
        if isinstance(exc, PublicationError):
            raise
        raise PublicationError("draft release transaction failed; draft remains unpublished") from exc
