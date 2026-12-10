# Release compliance checklist

- [x] Founder approves AGPL-3.0-only for PROVENYXIS-authored material; distribution modes remain separately gated.
- [ ] PyMuPDF disposition is resolved for each release mode.
- [x] PyMuPDF is removed from the production `documents` and desktop-release dependency set; it remains development-only for fixture generation and historical comparison.
- [ ] Tesseract executable, language data and native libraries are hashed and noticed.
- [ ] Model revisions, hashes, cards and license texts are pinned.
- [ ] Complete Python/JavaScript/Rust/native SBOM is generated.
- [ ] Third-party notices are included in source and each artifact.
- [ ] Generated datasets and model caches are excluded from normal source control.
- [ ] Artifact checksums are generated.
- [ ] Security and dependency scans pass.
- [ ] No public deployment or release occurs before explicit approval.
