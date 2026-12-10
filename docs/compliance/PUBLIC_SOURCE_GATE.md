# Public source publication gate

This is an engineering publication record, not legal advice. The Founder has
authorized source visibility; desktop binary distribution remains separately
restricted.

## Current source disposition

**SOURCE PUBLICATION VERIFIED.** Historical binary distribution and remaining
security-hardening controls are separate gates.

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

The GitHub API previously listed nine prereleases: `.4`, `.11`,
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

This link resolves for anonymous users because the repository is public. Keep
the deployed commit aligned with a publicly reachable source revision and
retain the source/build instructions required by AGPL section 13 for
applicable modified network-hosted code.

## GitHub control evidence

Verified through the authorized GitHub connector:

- Repository is public by Founder authorization.
- Default branch is `main`.
- Current account has admin, maintain, push and pull permissions.
- GitHub detects AGPL-3.0 (`agpl-3.0`) on the current repository.
- `SECURITY.md`, issue templates, PR template and contributor guidance exist.

Verified through the GitHub API: main branch protection, required Python and
browser checks, secret scanning, push protection and Dependabot security
updates. CodeQL is merged and its workflow has passed on the protected PR.
Dependency-review enforcement and private vulnerability reporting remain
separate settings to confirm.

## Founder decisions still required

1. Confirm dependency-review as a required status check after its first
   successful run and protected-branch configuration.
2. Confirm private vulnerability reporting in repository Security settings.
3. Confirm third-party artifact redistribution clearance before advertising
   desktop downloads publicly.

## Boundary with desktop trust

Public source readiness does not establish trusted desktop distribution.
Windows Authenticode, macOS Developer ID/notarization, signed update-feed
metadata and public artifact redistribution remain separate gates.
