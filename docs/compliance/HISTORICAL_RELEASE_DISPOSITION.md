# Historical release disposition

This record preserves historical provenance without deleting releases, tags or
commits. It is an engineering and publication-control record, not legal advice.
The Founder policy treats preview.1 through preview.24 as historical
development revisions, not supported public releases.

## Disposition rule

An artifact is **CLEARED_FOR_PUBLIC_DOWNLOAD** only when its exact source
revision, archive contents, dependency provenance, applicable notices and
redistribution permissions are verified. Otherwise it is
**WITHDRAWAL_REQUIRED** for public-download purposes. Withdrawal here means
remove the downloadable asset from public release presentation after explicit
Founder approval; it does not mean delete a tag, rewrite history or erase
provenance.

## Existing published releases

| Release | Source commit | Assets | Licensing/artifact evidence | Release-note status | Disposition |
|---|---|---|---|---|---|
| `v0.1.0-preview.4` | `23f3a3f6f8f504a4dd84a6b7abf5113ec5f5d669` | `ATLAS-v0.1.0-preview.4-windows-x64-portable.zip` and `.sha256` | Legacy ATLAS binary; no current archive inventory, SBOM, notices or artifact-level review | Changelog link points to the old `AEGIS-ATLAS` repository and does not disclose unsigned/historical status | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.11` | `6c4e66611bcbe039c0d2cbe9863d7d422eab8586` | Windows portable ZIP and `.sha256` | No current archive inventory, SBOM, notices or complete artifact review | Changelog-only note; unsigned/historical status absent | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.12` | `2258924fd86e7af4417c34bb541aac9b4ee63fd8` | Windows portable ZIP and `.sha256` | No current archive inventory, SBOM, notices or complete artifact review | Changelog-only note; unsigned/historical status absent | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.15` | `86bf060b40956c68dd26d6c4760f91aeb95dce96` | Windows portable ZIP, installer, sidecars, Python SBOM and notices | Packaging/install smoke evidence exists; no complete historical artifact redistribution clearance; unsigned | Changelog-only note; unsigned preview limitations absent | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.16` | `d7f18c7dcdd3ce638f5933902ca12a02cd4afed3` | Windows portable ZIP, installer, sidecars, update manifest, Python SBOM and notices | Controlled updater fixtures passed; production trust feed and Authenticode absent; artifact-level clearance incomplete | Changelog-only note; unsigned/update limitations absent | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.17` | `f821cdab568f39a5f5520b9a09a5cfbe972de068` | Windows portable ZIP, installer, sidecars, update manifest, Python SBOM and notices | Windows packaging/install smoke passed; unsigned; complete historical artifact clearance not established | Changelog-only note; unsigned preview limitations absent | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.21` | `d17d18e80759de07bb20754a242d0b9cee42d3ba` | Windows portable ZIP, installer, sidecars, update manifest, Python SBOM and notices | Windows acceptance evidence exists; unsigned; complete artifact/native dependency clearance not established | Changelog-only note; unsigned preview limitations absent | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.22` | `16874151d05616bb0c2a53f4f6870d37d6440f83` | Windows and macOS ARM64 ZIPs, sidecars, Windows installer, update manifest, SBOM and notices | Native runtime evidence exists; unsigned/unnotarized; complete third-party artifact clearance not established | Changelog-only note; unsigned/unnotarized status absent | **WITHDRAWAL_REQUIRED** |
| `v0.1.0-preview.24` | `7b9631b4d46b9391e1b779231d5d9dba8cc75a93` | Windows and macOS ARM64 ZIPs, sidecars, Windows installer, update manifest, archive inventory, SBOM and notices | Strongest evidence: archive gate and native runtime checks passed; still unsigned/unnotarized and third-party redistribution clearance remains incomplete | Changelog-only note; unsigned/unnotarized and historical-only status absent | **WITHDRAWAL_REQUIRED** |

No published release is classified as cleared. This is conservative and does
not assert that every binary is unlawful; it records that the evidence needed
for public-download clearance is incomplete.

## Tags without published releases

Tags `v0.1.0-preview.1`–`.3`, `.5`–`.10`, `.13`–`.14`, `.18`–`.20` and `.23`
are retained Git history without a currently listed GitHub release asset. They
still predate the effective `LICENSE` and must be treated as historical source
revisions, not supported licensed release lines.

## Executed non-destructive withdrawal

The Founder-approved withdrawal was executed on 2026-12-10 without deleting
any release asset, release tag or Git commit.

1. All 52 assets from the nine listed prereleases were copied to a private
   archive outside the repository. Each archive record includes the release
   metadata, original asset name, expected size, GitHub SHA-256 digest and
   locally calculated SHA-256 digest. All 52 size and digest comparisons
   matched, and every ZIP asset passed structural validation.
2. Each of the nine GitHub releases was converted to draft state. The 52
   assets remain retained on GitHub but are not anonymously downloadable.
3. Anonymous HTTP checks against every retained draft asset returned HTTP 404.
4. Remote Git tag refs remain present and resolve to the original source
   commits listed above. No tag, commit or repository-visibility change was
   made.
5. The private archive contains `archive-verification.json` and one
   `release-metadata.json` per affected release. The archive location is kept
   out of this repository and is reported only through the private execution
   handoff.

The affected release pages now use GitHub's draft/untagged presentation rather
than public release pages. Historical provenance is retained, but the assets
are not designated or presented as supported public downloads.
