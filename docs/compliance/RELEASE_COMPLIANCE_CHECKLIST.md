# Release compliance checklist

- [x] Founder approves AGPL-3.0-only for PROVENYXIS-authored material; distribution modes remain separately gated.
- [ ] PyMuPDF disposition is resolved for each release mode.
- [x] PyMuPDF is removed from the production `documents` and desktop-release dependency set; it remains development-only for fixture generation and historical comparison.
- [ ] Tesseract executable, language data and native libraries are hashed and noticed.
- [ ] Model revisions, hashes, cards and license texts are pinned.
- [ ] Complete Python/JavaScript/Rust/native SBOM is generated.
- [ ] Third-party notices are included in source and each artifact.
- [x] Artifact-level inventory tooling records file hashes, native-file scope and SBOM/notice references.
- [x] Artifact inventories bind extracted bundle contents with a deterministic internal inventory digest in addition to an outer archive digest where applicable.
- [ ] Final ARM64 onedir macOS bundle inventory executed on the changed source revision.
- [ ] Secure private transport for final platform artifacts configured and independently governed.
- [x] A fail-closed release gate reports source identity, artifact, manifest, platform-signing and Founder-approval status.
- [ ] Generated datasets and model caches are excluded from normal source control.
- [ ] Artifact checksums are generated.
- [ ] Security and dependency scans pass.
- [ ] No public deployment or release occurs before explicit approval.
