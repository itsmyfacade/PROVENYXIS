# PROVENYXIS publication checklist

Single gate for public source and binary publication. A checked engineering
item is not legal approval.

## Ownership and license

- [x] Founder confirms the legal copyright holder(s) for project-authored code,
      documentation, brand assets and generated packaging files.
- [x] Founder confirms no employer, client, contractor or contributor claims an
      interest requiring assignment or additional permission.
- [x] Founder authorizes AGPL-3.0-only and approves the copyright notice.
- [x] Add the complete, unmodified official AGPLv3 text as `LICENSE`.
- [x] Add SPDX identifiers only after the license is effective.
- [x] Confirm contributor attribution and contribution terms.

## Source and corresponding source

- [ ] Public source revision matches the published binary source revision.
- [ ] Corresponding Source includes application source, packaging specs,
      workflow/build instructions and applicable configuration templates.
- [ ] No private runtime databases, model caches, personal files, credentials or
      protected AEGIS source are included.
- [ ] Network-hosted modified versions provide the AGPL section 13 source offer
      or access mechanism.

## Third-party distribution

- [ ] Python dependency licenses and notices reviewed.
- [ ] PyMuPDF development-only status documented and its distribution excluded
      unless separately authorized.
- [ ] Tesseract, tessdata, Leptonica and codec redistribution cleared or kept
      external.
- [ ] Native PDF/image/WebView libraries reviewed from actual artifacts.
- [ ] Model revisions, weights, tokenizers, base-model lineage and dataset terms
      reviewed before bundling or first-run download.
- [ ] Fonts, icons and brand assets have documented provenance.
- [ ] SBOM and third-party notices match the release artifacts.

## Security and release trust

- [ ] Repository visibility change separately authorized.
- [ ] Windows executable and installer Authenticode-signed with an authorized
      certificate, or labeled unsigned.
- [ ] macOS Developer ID signing, hardened runtime and notarization verified, or
      artifact labeled unsigned/unnotarized.
- [ ] Release hashes recalculated after signing.
- [ ] Update manifests signed by an authorized production key.
- [ ] Private signing keys remain outside Git and logs.
- [ ] Automatic installation remains disabled until trust and installation gates
      pass.

## Final acceptance

- [ ] Python, browser, security, accessibility and packaging CI passes.
- [ ] Windows installer and portable artifact acceptance passes.
- [ ] macOS ARM64 artifact acceptance passes; other architectures are labeled
      separately.
- [ ] Public download URLs and checksums are verified.
- [ ] Release notes accurately disclose unsigned, preview and model/OCR limits.

Current disposition: **TECHNICALLY PREPARED; NOT AUTHORIZED FOR PUBLIC
PUBLICATION**. Ownership and license activation are complete. Third-party
clearance, repository visibility, platform signing and update-feed trust remain
open.

Historical tag and release exposure is tracked separately in
`docs/compliance/PUBLIC_SOURCE_GATE.md`. The current source line is not treated
as clearing legacy unlicensed-at-tag revisions or unverified binary previews.
