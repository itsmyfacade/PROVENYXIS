"""Non-authorizing policy model for zero-cost PROVENYXIS distribution profiles."""

from __future__ import annotations

import hashlib
from pathlib import Path

ZERO_COST_POLICY_ID = "provenyxis-zero-cost-public-v1"
COMMERCIAL_TRUST_POLICY_ID = "provenyxis-commercial-trust-v1"
ZERO_COST_CHANNELS = frozenset({"windows-portable", "windows-installer", "macos-adhoc", "source"})


def describe(policy_id: str, platform: str) -> dict[str, object]:
    if policy_id == ZERO_COST_POLICY_ID and platform in {"windows", "macos"}:
        return {
            "policy_id": policy_id,
            "platform": platform,
            "operating_system_trust": "not-provided",
            "requires_signed_manifest": True,
            "requires_licensing_clearance": True,
            "requires_founder_authorization": True,
            "publication_authorized_by_this_module": False,
        }
    if policy_id == COMMERCIAL_TRUST_POLICY_ID and platform in {"windows", "macos"}:
        return {
            "policy_id": policy_id,
            "platform": platform,
            "operating_system_trust": "external-platform-signing-required",
            "requires_signed_manifest": True,
            "requires_licensing_clearance": True,
            "requires_founder_authorization": True,
            "publication_authorized_by_this_module": False,
        }
    raise ValueError(f"unknown release policy or platform: {policy_id}, {platform}")


def validate_disclosure(policy_id: str, platform: str, disclosure: dict[str, object]) -> None:
    expected = describe(policy_id, platform)
    if disclosure.get("policy_id") != expected["policy_id"] or disclosure.get("platform") != platform:
        raise ValueError("distribution disclosure is not bound to the selected policy and platform")
    if disclosure.get("operating_system_trust") != "not-provided" and policy_id == ZERO_COST_POLICY_ID:
        raise ValueError("zero-cost profile cannot claim operating-system publisher trust")
    if disclosure.get("manifest_signature") != "ed25519":
        raise ValueError("zero-cost profile requires an independently verified Ed25519 release manifest")
    if disclosure.get("founder_authorization") is not True:
        raise ValueError("Founder authorization must be an explicit separate decision")


def _digest(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def validate_zero_cost_claim(claim: dict[str, object], *, artifact: Path, inventory: dict[str, object],
                            native_evidence: dict[str, object], licensing_evidence: dict[str, object],
                            founder_evidence: dict[str, object], manifest_verified: bool) -> None:
    """Validate a zero-cost release claim without authorizing publication.

    This validator deliberately proves policy compatibility only. A separate
    protected publication decision remains required by the release workflow.
    """
    required = ("policy_id", "product", "version", "source_commit", "release_id", "platform", "architecture", "channel", "artifact_sha256", "artifact_size", "internal_inventory_sha256", "operating_system_trust")
    missing = [key for key in required if key not in claim]
    if missing:
        raise ValueError(f"zero-cost claim missing fields: {', '.join(missing)}")
    if claim["policy_id"] != ZERO_COST_POLICY_ID:
        raise ValueError("zero-cost policy identity is required")
    if claim["product"] != "PROVENYXIS":
        raise ValueError("zero-cost claim product is not PROVENYXIS")
    if claim["channel"] not in ZERO_COST_CHANNELS:
        raise ValueError("distribution channel is not approved by the zero-cost policy")
    if claim["operating_system_trust"] != "not-provided":
        raise ValueError("zero-cost policy must disclose missing operating-system publisher trust")
    size, digest = _digest(artifact.resolve(strict=True))
    if claim["artifact_sha256"] != digest or claim["artifact_size"] != size:
        raise ValueError("zero-cost claim is not bound to the exact artifact bytes")
    for key in ("product", "version", "source_commit", "release_id", "platform", "architecture"):
        if inventory.get(key) != claim[key]:
            raise ValueError(f"inventory does not match zero-cost claim {key}")
    if inventory.get("artifact_sha256") != digest or inventory.get("artifact_size") != size:
        raise ValueError("inventory is not bound to the exact artifact bytes")
    internal = inventory.get("internal_inventory_sha256")
    if not isinstance(internal, str) or len(internal) != 64 or claim["internal_inventory_sha256"] != internal:
        raise ValueError("internal inventory digest is missing or mismatched")
    if not manifest_verified:
        raise ValueError("trusted release manifest verification is required")
    for label, evidence, role in (("native acceptance", native_evidence, "platform"), ("licensing", licensing_evidence, "licensing"), ("Founder", founder_evidence, "founder")):
        if evidence.get("product") != claim["product"] or evidence.get("version") != claim["version"] or evidence.get("source_commit") != claim["source_commit"] or evidence.get("release_id") != claim["release_id"] or evidence.get("artifact_sha256") != digest or evidence.get("artifact_size") != size:
            raise ValueError(f"{label} evidence is not bound to this release artifact")
        signature = evidence.get("evidence_signature")
        if not isinstance(signature, dict) or signature.get("signer_role") != role:
            raise ValueError(f"{label} evidence has the wrong signer role")
    if native_evidence.get("acceptance_status") != "verified":
        raise ValueError("native acceptance evidence is required")
    if licensing_evidence.get("clearance_status") != "cleared":
        raise ValueError("explicit licensing clearance evidence is required")
    if founder_evidence.get("decision") != "approved":
        raise ValueError("explicit artifact-specific Founder authorization is required")
    if claim.get("publication_authorized_by_this_module") is not False:
        raise ValueError("zero-cost policy validation cannot authorize publication")


def policy_record(claim: dict[str, object]) -> dict[str, object]:
    """Return a disclosure-only record suitable for evidence, never approval."""
    record = dict(claim)
    record["publication_authorized_by_this_module"] = False
    return record
