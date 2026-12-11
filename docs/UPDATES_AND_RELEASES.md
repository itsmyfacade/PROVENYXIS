# PROVENYXIS updates and release verification

PROVENYXIS uses a manifest-driven update boundary. The application can discover
an update only from an operator-configured HTTPS manifest; it never queries
arbitrary commits and it never stores a GitHub token or an update private key.

## Current preview boundary

The Windows preview.15 installer is unsigned. The local preview may therefore
check and stage a verified artifact, but it will not launch an unsigned
installer automatically. A future production feed must use signed metadata,
an authorized distribution channel, and platform signature verification before
automatic installation is enabled.

The public demo has no update feed configured and remains read-only.

New preview builds default to the Preview channel on first launch. Stable
builds default to Stable. A user-selected channel is persisted locally and
always wins over the release-derived default.

Preview.17 also refreshes the provenance mark family: the canonical green
prism is `frontend/provenyxis-mark.svg`; the three alternatives are retained
as `frontend/provenyxis-concept-01.svg` through `03.svg` for review.

## Manifest fields

`product`, `version`, `release_policy`, `channel`, `platform`, `architecture`,
`minimum_updater_version`, `published_at`, `source_commit`, `artifact_url`,
`artifact_name`, `artifact_size`, and `artifact_sha256` are required. Optional
Ed25519 metadata contains `algorithm`, `key_id`, and a base64 signature over
the canonical JSON payload without the signature field.

The release workflow emits unsigned preview metadata until a Founder-approved
signing-key and distribution arrangement exists. A private signing key must be
provided through the CI secret store or an external release signer; it must not
be committed to this repository.

Production consumers must call `fetch_manifest(..., require_signature=True)` and
stage with `require_signature=True`, an explicit expected release policy, and an
explicit trusted-key map. The updater refuses unsigned metadata before download
staging, rejects unsupported or cross-policy manifests, and binds the persistent
trust checkpoint to the accepted policy. It retains atomic staging, size/hash
checks, expiry checks, channel isolation and downgrade protection. Trusted-key
maps are external configuration so rotation and revocation do not require
embedding private keys or changing application source.

`scripts/sign_update_manifest.py` prepares a signed manifest from a key file
outside the repository. It refuses keys inside the checkout and never prints
key material. This is signing infrastructure, not proof that production trust
has been configured.

## Local verification

PowerShell supports spaces and literal `$` characters in paths by using
`-LiteralPath`:

```powershell
& .\scripts\Verify-ProvenyxisRelease.ps1 `
  -ArtifactPath 'D:\Download$\PROVENYXIS-0.1.0-preview.15-windows-x64-setup.exe' `
  -ChecksumPath 'D:\Download$\PROVENYXIS-0.1.0-preview.15-windows-x64-setup.exe.sha256'
```

The cross-platform equivalent is:

```powershell
& .\.venv\Scripts\python.exe .\scripts\verify_release_artifact.py `
  'D:\Download$\PROVENYXIS-0.1.0-preview.15-windows-x64-setup.exe' `
  --checksum 'D:\Download$\PROVENYXIS-0.1.0-preview.15-windows-x64-setup.exe.sha256'
```

## Preferences and staging

The System view stores the stable/preview channel and automatic-check preference
locally. `provenyxis.updater.UpdatePreferences` writes atomically. Staging uses a
temporary file in the selected update directory, enforces the manifest size,
checks SHA-256, and renames only after verification. Failed or cancelled
downloads remove partial files. Workspace databases and documents are never
removed by the updater.

Installer-managed Windows installations remain installed through the normal
Windows installer/uninstaller. Portable installations require the user to
replace the extracted directory after reviewing the release checksum.

The fail-closed `scripts/release_gate.py` command is the publication boundary.
It requires canonical identity, release identity, an exact artifact inventory,
artifact-bound SBOM and notices, a cryptographically signed update manifest,
independently verified platform signatures and explicit Founder authorization
before returning success. The `--simulation` option is test-only and returns
`SIMULATED_NOT_RELEASE_AUTHORIZED`; it can never authorize publication.

`provenyxis-zero-cost-public-v1` is a documented policy identifier for a
possible future profile. It does not by itself authorize publication. The
profile requires signed release manifests, exact artifact binding, internal
inventory binding, native acceptance, licensing evidence, separate Founder
authorization, and clear disclosure that unsigned Windows binaries and ad-hoc
macOS bundles do not have operating-system publisher trust. The zero-cost
validator never authorizes publication. The current publication workflow and
release gate remain default-deny until a separately reviewed integration is
authorized.

`scripts/verify_release_assets.py` rejects missing, unexpected, stale or
substituted release files before publication. The release workflow uses
per-platform gate invocations and an explicit `gh release create` asset list,
not a recursive artifact wildcard. Diagnostic tag runs use the diagnostic
environment and do not upload desktop artifacts. Manual distribution runs
require the protected release environment and its independently configured
reviewers.

Platform, licensing and Founder evidence must also carry a separately trusted
Ed25519 evidence signature. The release gate uses separate platform,
licensing and Founder public-key scopes, so a valid signature from one role
cannot authorize another role. Presence of a JSON record, a Boolean field or
a test fixture cannot authorize publication.

Production staging also requires a local monotonic update trust checkpoint.
After a signed release is accepted, its version and publication timestamp are
persisted atomically. A replayed or older signed manifest is rejected. This
checkpoint does not replace signature verification, source trust or platform
signature verification.

Trust-state advancement is serialized with an exclusive lock and occurs only
after the artifact has been downloaded and hash-verified. Failed downloads do
not advance the checkpoint, and interrupted or cancelled staging removes its
temporary lock during normal cleanup. The checkpoint is local rollback
protection, not tamper-proof storage: an attacker with unrestricted write
access to the application data directory could replace or delete it, so
platform security and signed manifests remain mandatory.
