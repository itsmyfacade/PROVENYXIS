# Public source publication gate

This is an engineering publication record, not legal advice. The repository
must remain private until the Founder separately authorizes visibility.

## Current source disposition

**BLOCKED pending historical-release withdrawal approval and repository-control
decisions.**

Current `main` at `93794297289bd2b706d5329cc667c31a17d2b026` contains the
effective AGPL-3.0-only license, attribution records, publication checklist,
Corresponding Source record and no tracked credentials, private databases,
model caches, personal documents or protected AEGIS checkout. The current
source tree is technically prepared for public review.

The source-publication gate is not yet clear because the reachable history
contains 24 release tags created before `LICENSE` was added. Every tag
`v0.1.0-preview.1` through `v0.1.0-preview.24` lacks a tracked `LICENSE` file.
Those historical source revisions therefore do not themselves carry the
current explicit license grant. They must remain historical records, but the
public release policy must identify `main` and future licensed tags as the
supported source line. The exact asset disposition is recorded in
`HISTORICAL_RELEASE_DISPOSITION.md`.

## Historical refs and releases

All 24 tags are reachable from `main`. Representative legacy identity:

- `v0.1.0-preview.1`–`.4`: ATLAS-branded source history; preview.4 has an
  `ATLAS-v0.1.0-preview.4-windows-x64-portable.zip` release asset.
- `v0.1.0-preview.5`–`.14`: PROVENYXIS migration-era source history; no
  release asset was found for every tag in the current GitHub release listing.
- `v0.1.0-preview.15`–`.17`: Windows installer/portable previews.
- `v0.1.0-preview.18`–`.20`: tags exist; no GitHub release was found in the
  current release listing.
- `v0.1.0-preview.21`: Windows installer/portable preview.
- `v0.1.0-preview.22`: Windows and macOS ARM64 preview.
- `v0.1.0-preview.23`: tag exists; no GitHub release was found.
- `v0.1.0-preview.24`: Windows and macOS ARM64 preview with checksums, update
  manifest, archive inventory, Python SBOM and third-party notices.

The GitHub API currently lists nine published prereleases: `.4`, `.11`,
`.12`, `.15`, `.16`, `.17`, `.21`, `.22` and `.24`. Existing releases and
tags must not be deleted or rewritten without explicit Founder approval.

## Historical asset disposition

- Preview.4 is an unverified legacy ATLAS binary and is not cleared as a new
  public download under the current PROVENYXIS publication policy.
- Preview.11 and `.12` provide portable Windows ZIPs without the later
  archive-inventory gate and should remain historical/unverified.
- Preview.15–`.17` provide Windows artifacts; preview.21 provides Windows
  artifacts; preview.22 and `.24` provide Windows plus macOS ARM64 artifacts.
- Preview.24 is the only listed release with the later archive inventory and
  current SBOM/notices package. Even it remains unsigned and its third-party
  artifact clearance is not a legal approval.

No release asset was classified as a trusted or production distribution. The
current source audit found no tracked private runtime database, model cache,
credential, personal document, private key or protected AEGIS checkout.

## Hosted AGPL source access

The hosted demo reports its deployed commit through `/build-info`. The About
view now creates a source link from that validated 40-character commit to:

`https://github.com/itsmyfacade/PROVENYXIS/tree/<deployed-commit>`

This link will resolve for anonymous users only after the repository is made
public. Until then it must not be represented as public Corresponding Source
access. After visibility authorization, verify the link anonymously against the
exact deployed commit and retain the source/build instructions required by
AGPL section 13 for applicable modified network-hosted code.

## GitHub control evidence

Verified through the authorized GitHub connector:

- Repository remains private.
- Default branch is `main`.
- Current account has admin, maintain, push and pull permissions.
- GitHub detects AGPL-3.0 (`agpl-3.0`) on the current repository.
- `SECURITY.md`, issue templates, PR template and contributor guidance exist.

Not verified through the available read-only connector: branch protection or
rulesets, secret-scanning status, push-protection status, dependency-alert
status and vulnerability-alert status. Documented controls must not be called
enabled until confirmed in repository settings.

## Founder decisions still required

1. Authorize repository visibility change from private to public.
2. Decide whether historical unsigned/unlicensed-at-tag source and legacy
   binary releases remain visible, are marked as withdrawn/historical, or are
   handled by another Founder-approved policy. Do not delete them in this
   execution.
3. Confirm third-party artifact redistribution clearance before advertising
   desktop downloads publicly.
4. Enable and verify GitHub branch protection/rulesets, secret scanning,
   push protection and dependency alerts after visibility change if desired.

## Boundary with desktop trust

Public source readiness does not establish trusted desktop distribution.
Windows Authenticode, macOS Developer ID/notarization, signed update-feed
metadata and public artifact redistribution remain separate gates.
