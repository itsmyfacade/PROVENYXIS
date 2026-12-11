"""Safe, manifest-driven update discovery and staging for PROVENYXIS.

The updater deliberately stops at staging.  Installation is delegated to the
platform installer and is never performed from an unsigned or untrusted
artifact.  This keeps the local desktop useful today while leaving room for a
future signed distribution feed without weakening the release boundary.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import platform as host_platform
import re
import tempfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from typing import Any
from urllib.parse import unquote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from packaging.version import InvalidVersion, Version

PRODUCT = "PROVENYXIS"
COMMERCIAL_TRUST_POLICY_ID = "provenyxis-commercial-trust-v1"
ZERO_COST_POLICY_ID = "provenyxis-zero-cost-public-v1"
SUPPORTED_POLICIES = frozenset({COMMERCIAL_TRUST_POLICY_ID, ZERO_COST_POLICY_ID})
SUPPORTED_CHANNELS = frozenset({"stable", "preview"})
SUPPORTED_PLATFORMS = frozenset({"windows", "macos"})
SUPPORTED_ARCHITECTURES = frozenset({"x64", "arm64"})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_MANIFEST_BYTES = 256 * 1024
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024 * 1024


class UpdateError(ValueError):
    """A safe, user-displayable updater validation or staging error."""


class _HttpsRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        if urlparse(newurl).scheme != "https":
            raise UpdateError("update redirect left HTTPS")
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def _open_https(request: Request, timeout: float):
    return build_opener(_HttpsRedirectHandler()).open(request, timeout=timeout)


def _version(value: str) -> Version:
    try:
        return Version(value)
    except InvalidVersion as exc:
        raise UpdateError(f"invalid version: {value!r}") from exc


def _iso_timestamp(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise UpdateError("published_at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise UpdateError("published_at must include a timezone")
    return parsed.astimezone(UTC).isoformat()


@dataclass(frozen=True)
class UpdateManifest:
    product: str
    version: str
    channel: str
    platform: str
    architecture: str
    minimum_updater_version: str
    published_at: str
    source_commit: str
    artifact_url: str
    artifact_name: str
    artifact_size: int
    artifact_sha256: str
    signature: dict[str, str] | None = None
    expires_at: str | None = None
    release_notes: str | None = None
    release_policy: str = COMMERCIAL_TRUST_POLICY_ID

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> UpdateManifest:
        required = (
            "product", "version", "channel", "platform", "architecture",
            "minimum_updater_version", "published_at", "source_commit",
            "artifact_url", "artifact_name", "artifact_size", "artifact_sha256",
        )
        missing = [key for key in required if key not in payload]
        if missing:
            raise UpdateError(f"manifest missing fields: {', '.join(missing)}")
        if payload["product"] != PRODUCT:
            raise UpdateError("manifest product does not match PROVENYXIS")
        if payload["channel"] not in SUPPORTED_CHANNELS:
            raise UpdateError("unsupported release channel")
        if payload["platform"] not in SUPPORTED_PLATFORMS:
            raise UpdateError("unsupported release platform")
        if payload["architecture"] not in SUPPORTED_ARCHITECTURES:
            raise UpdateError("unsupported release architecture")
        release_policy = str(payload.get("release_policy", COMMERCIAL_TRUST_POLICY_ID))
        if release_policy not in SUPPORTED_POLICIES:
            raise UpdateError("unsupported release policy")
        _version(str(payload["version"]))
        _version(str(payload["minimum_updater_version"]))
        published_at = _iso_timestamp(str(payload["published_at"]))
        expires_at = payload.get("expires_at")
        if expires_at is not None:
            expires_at = _iso_timestamp(str(expires_at))
            if datetime.fromisoformat(expires_at) <= datetime.fromisoformat(published_at):
                raise UpdateError("expires_at must be later than published_at")
        size = payload["artifact_size"]
        if not isinstance(size, int) or size <= 0 or size > MAX_ARTIFACT_BYTES:
            raise UpdateError("artifact_size is outside the safe range")
        digest = str(payload["artifact_sha256"]).lower()
        if not SHA256_RE.fullmatch(digest):
            raise UpdateError("artifact_sha256 must be a 64-character SHA-256 digest")
        url = str(payload["artifact_url"])
        parsed = urlparse(url)
        if parsed.scheme not in {"https", "file"}:
            raise UpdateError("artifact_url must use HTTPS or a controlled file URL")
        if not str(payload["artifact_name"]) or Path(str(payload["artifact_name"])).name != str(payload["artifact_name"]):
            raise UpdateError("artifact_name must be a filename, not a path")
        signature = payload.get("signature")
        if signature is not None:
            if not isinstance(signature, dict) or signature.get("algorithm") != "ed25519":
                raise UpdateError("signature must use the supported ed25519 format")
            if not signature.get("key_id") or not signature.get("value"):
                raise UpdateError("signature requires key_id and value")
        return cls(
            product=PRODUCT,
            version=str(payload["version"]),
            channel=str(payload["channel"]),
            platform=str(payload["platform"]),
            architecture=str(payload["architecture"]),
            minimum_updater_version=str(payload["minimum_updater_version"]),
            published_at=published_at,
            source_commit=str(payload["source_commit"]),
            artifact_url=url,
            artifact_name=str(payload["artifact_name"]),
            artifact_size=size,
            artifact_sha256=digest,
            signature={str(k): str(v) for k, v in signature.items()} if signature else None,
            expires_at=expires_at,
            release_notes=str(payload["release_notes"]) if payload.get("release_notes") is not None else None,
            release_policy=release_policy,
        )

    def payload_bytes(self) -> bytes:
        payload = asdict(self)
        payload.pop("signature", None)
        return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")

    def verify_signature(self, trusted_keys: dict[str, bytes | str]) -> bool:
        if not self.signature:
            return False
        key_id = self.signature["key_id"]
        key = trusted_keys.get(key_id)
        if key is None:
            return False
        if isinstance(key, str):
            key = base64.b64decode(key)
        try:
            from cryptography.exceptions import InvalidSignature
            from cryptography.hazmat.primitives.asymmetric.ed25519 import (
                Ed25519PublicKey,
            )

            Ed25519PublicKey.from_public_bytes(key).verify(
                base64.b64decode(self.signature["value"]), self.payload_bytes()
            )
            return True
        except (InvalidSignature, ValueError, TypeError, UnicodeDecodeError):
            return False

    def is_newer_than(self, current: str, channel: str | None = None) -> bool:
        if channel and channel not in SUPPORTED_CHANNELS:
            raise UpdateError("unsupported release channel")
        if channel == "stable" and Version(self.version).is_prerelease:
            return False
        if channel and self.channel != channel:
            return False
        if self.is_expired():
            return False
        return _version(self.version) > _version(current)

    def is_expired(self, now: datetime | None = None) -> bool:
        return bool(self.expires_at and datetime.fromisoformat(self.expires_at) <= (now or datetime.now(UTC)))

    def matches_target(self, platform_name: str, architecture: str) -> bool:
        return self.platform == platform_name and self.architecture == architecture


@dataclass
class UpdateTrustState:
    """Local monotonic checkpoint for already accepted signed releases.

    The checkpoint is not an authority source. The manifest signature remains
    the authority, while this state prevents a valid older signed manifest
    from being replayed after it has already been accepted.
    """

    last_version: str | None = None
    last_published_at: str | None = None
    last_source_commit: str | None = None
    policy_id: str | None = None

    def validate_candidate(self, manifest: UpdateManifest) -> None:
        if self.policy_id and self.policy_id != manifest.release_policy:
            raise UpdateError("update release policy does not match the accepted policy")
        if self.last_published_at and datetime.fromisoformat(manifest.published_at) <= datetime.fromisoformat(self.last_published_at):
            raise UpdateError("update manifest is a replay or is not newer than the accepted release")
        if self.last_version and _version(manifest.version) <= _version(self.last_version):
            raise UpdateError("update is not newer than the accepted release")

    def accept(self, manifest: UpdateManifest) -> None:
        self.last_version = manifest.version
        self.last_published_at = manifest.published_at
        self.last_source_commit = manifest.source_commit
        self.policy_id = manifest.release_policy


def load_manifest_bytes(data: bytes, *, require_signature: bool = True, allow_insecure_test_mode: bool = False, expected_policy: str = COMMERCIAL_TRUST_POLICY_ID) -> UpdateManifest:
    if not require_signature and not allow_insecure_test_mode:
        raise UpdateError("unsigned manifest parsing is restricted to explicit test mode")
    if len(data) > MAX_MANIFEST_BYTES:
        raise UpdateError("manifest exceeds the safe size limit")
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdateError("manifest is not valid UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise UpdateError("manifest root must be an object")
    manifest = UpdateManifest.from_dict(payload)
    if manifest.release_policy != expected_policy:
        raise UpdateError("update release policy does not match the configured updater policy")
    if require_signature and manifest.signature is None:
        raise UpdateError("signed update metadata is required")
    return manifest


def fetch_manifest(url: str, timeout: float = 10.0, *, require_signature: bool = True, allow_insecure_test_mode: bool = False, expected_policy: str = COMMERCIAL_TRUST_POLICY_ID) -> UpdateManifest:
    if not require_signature and not allow_insecure_test_mode:
        raise UpdateError("unsigned manifest fetching is restricted to explicit test mode")
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise UpdateError("network update feeds must use HTTPS")
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "PROVENYXIS-Updater/1"})
    with _open_https(request, timeout) as response:
        return load_manifest_bytes(response.read(MAX_MANIFEST_BYTES + 1), require_signature=require_signature, allow_insecure_test_mode=allow_insecure_test_mode, expected_policy=expected_policy)


def stage_artifact(
    manifest: UpdateManifest,
    destination: Path,
    timeout: float = 30.0,
    cancel_event: Event | None = None,
    current_version: str | None = None,
    channel: str | None = None,
    trusted_keys: dict[str, bytes | str] | None = None,
    require_signature: bool = True,
    trust_state_path: Path | None = None,
    allow_insecure_test_mode: bool = False,
    expected_policy: str = COMMERCIAL_TRUST_POLICY_ID,
) -> Path:
    """Download and atomically stage an artifact after size/hash verification."""
    if not require_signature and not allow_insecure_test_mode:
        raise UpdateError("unsigned artifact staging is restricted to explicit test mode")
    if manifest.release_policy != expected_policy:
        raise UpdateError("update release policy does not match the configured updater policy")
    destination = destination.expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    if require_signature and (not trusted_keys or not manifest.verify_signature(trusted_keys)):
        raise UpdateError("trusted update signature verification failed")
    trust_state = load_trust_state(trust_state_path) if trust_state_path else None
    if require_signature and current_version is not None and trust_state is None:
        raise UpdateError("persistent update trust state is required for production staging")
    if trust_state:
        trust_state.validate_candidate(manifest)
    trust_lock = None
    if trust_state_path:
        trust_state_path.parent.mkdir(parents=True, exist_ok=True)
        trust_lock = trust_state_path.with_suffix(trust_state_path.suffix + ".lock")
        try:
            lock_fd = os.open(trust_lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(lock_fd)
        except FileExistsError as exc:
            raise UpdateError("another update is already advancing trust state") from exc
    target = destination / manifest.artifact_name
    if target.parent != destination:
        raise UpdateError("artifact name escapes staging directory")
    if current_version is not None and not manifest.is_newer_than(current_version, channel):
        raise UpdateError("update is not newer than the installed version or is stale")
    lock = destination / ".provenyxis-update.lock"
    try:
        lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise UpdateError("another update is already being staged") from exc
    os.close(lock_fd)
    fd, temp_name = tempfile.mkstemp(prefix=".provenyxis-update-", suffix=".part", dir=destination)
    temp = Path(temp_name)
    digest = hashlib.sha256()
    count = 0
    try:
        parsed = urlparse(manifest.artifact_url)
        with os.fdopen(fd, "wb") as output:
            if parsed.scheme == "file":
                source = Path(unquote(parsed.path.lstrip("/"))) if os.name == "nt" and parsed.path.startswith("/") and len(parsed.path) > 2 and parsed.path[2] == ":" else Path(unquote(parsed.path))
                stream = source.open("rb")
            else:
                stream = _open_https(Request(manifest.artifact_url, headers={"User-Agent": "PROVENYXIS-Updater/1"}), timeout)
            with stream:
                while True:
                    if cancel_event and cancel_event.is_set():
                        raise UpdateError("update download cancelled")
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    count += len(chunk)
                    if count > manifest.artifact_size or count > MAX_ARTIFACT_BYTES:
                        raise UpdateError("download exceeds the manifest size")
                    digest.update(chunk)
                    output.write(chunk)
        if count != manifest.artifact_size:
            raise UpdateError(f"download size mismatch: expected {manifest.artifact_size}, got {count}")
        if digest.hexdigest() != manifest.artifact_sha256:
            raise UpdateError("download SHA-256 does not match the manifest")
        os.replace(temp, target)
        if trust_state and trust_state_path:
            trust_state.accept(manifest)
            save_trust_state(trust_state_path, trust_state)
        return target
    except Exception:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    finally:
        lock.unlink(missing_ok=True)
        if trust_lock:
            trust_lock.unlink(missing_ok=True)


def host_target() -> tuple[str, str]:
    system = host_platform.system().lower()
    platform_name = "windows" if system == "windows" else "macos" if system == "darwin" else system
    machine = host_platform.machine().lower()
    architecture = "arm64" if "arm" in machine or "aarch" in machine else "x64"
    return platform_name, architecture


def automatic_install_allowed(*, platform_name: str, authenticode_verified: bool = False, signature_verified: bool = False) -> bool:
    """Return whether an installer may be launched automatically."""
    if platform_name == "windows":
        return authenticode_verified
    return signature_verified


@dataclass
class UpdatePreferences:
    channel: str = "stable"
    automatic_checks: bool = True
    check_interval_hours: int = 24

    def validate(self) -> None:
        if self.channel not in SUPPORTED_CHANNELS:
            raise UpdateError("unsupported update channel")
        if not 1 <= int(self.check_interval_hours) <= 168:
            raise UpdateError("check interval must be between 1 and 168 hours")


def load_preferences(path: Path) -> UpdatePreferences:
    if not path.exists():
        return UpdatePreferences()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        prefs = UpdatePreferences(**{key: data[key] for key in ("channel", "automatic_checks", "check_interval_hours") if key in data})
        prefs.validate()
        return prefs
    except (OSError, json.JSONDecodeError, TypeError, ValueError, UpdateError) as exc:
        raise UpdateError(f"invalid update preferences: {exc}") from exc


def save_preferences(path: Path, preferences: UpdatePreferences) -> None:
    preferences.validate()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(asdict(preferences), indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def load_trust_state(path: Path | None) -> UpdateTrustState:
    if path is None or not path.exists():
        return UpdateTrustState()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise UpdateError("trust state must contain a JSON object")
        state = UpdateTrustState(
            last_version=data.get("last_version"),
            last_published_at=data.get("last_published_at"),
            last_source_commit=data.get("last_source_commit"),
            policy_id=data.get("policy_id"),
        )
        if state.last_published_at:
            state.last_published_at = _iso_timestamp(str(state.last_published_at))
        if state.last_version:
            _version(str(state.last_version))
        return state
    except (OSError, json.JSONDecodeError, TypeError, ValueError, UpdateError) as exc:
        raise UpdateError(f"invalid update trust state: {exc}") from exc


def save_trust_state(path: Path, state: UpdateTrustState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(asdict(state), indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)
