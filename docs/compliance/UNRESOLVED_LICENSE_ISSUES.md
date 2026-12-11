# Unresolved license and distribution issues

1. The PROVENYXIS-authored project material is licensed under AGPL-3.0-only and the source repository is public by Founder authorization. Public desktop binary distribution remains unapproved.
2. PyMuPDF is no longer a production/document or desktop-release dependency, but remains in the development extra for fixture generation and historical comparison. Development-environment redistribution still requires an AGPL-versus-commercial licensing decision.
3. The installed Tesseract Windows package and language data require artifact-level provenance and notice review.
4. Model revisions, hashes, base lineage and dataset terms are not yet pinned for release.
5. Transitive Python, JavaScript, native, Docker and future Rust/desktop dependencies are not yet represented in a complete SBOM.
6. No public release, installer, Docker image, model pack or hosted service is approved by this inventory.

## Current artifact-level evidence status

- `VERIFIED`: `scripts/generate_distribution_inventory.py` hashes every non-symlink file in a concrete artifact or extracted bundle and records a deterministic `internal_inventory_sha256`. File-level inventory does not imply legal clearance.
- `IMPLEMENTED_NOT_EXECUTED`: the Windows executable inventory path and the macOS `.app` bundle inventory path are available to release jobs, but the changed macOS onedir bundle requires a fresh ARM64 runner execution before its final inventory is accepted.
- `BLOCKED_EXTERNAL`: authentic Tesseract and language-data provenance, model revision and license records, native library notices, and complete transitive redistribution review still require Founder or legal review.
- `BLOCKED_EXTERNAL`: public binary distribution remains disabled until platform signing, notarization, governance, authorization, and approved private artifact transport are available.
- `BLOCKED_EXTERNAL`: Inno Setup 7.1.1 is retained for local functional tests only. NSIS 3.13 is the selected zero-cost installer and was compiled and functionally accepted locally. Final redistribution still requires review of the NSIS license, bundled components and any application dependencies present in the final artifact. This is not legal clearance.
- `IMPLEMENTED_NOT_EXECUTED`: the non-authorizing zero-cost policy model and external private staging layout are implemented locally. They do not change the release gate or authorize publication.
