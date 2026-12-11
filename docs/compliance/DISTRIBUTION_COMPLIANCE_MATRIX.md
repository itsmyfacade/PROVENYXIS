# Distribution compliance matrix

| Mode | Current status | Primary unresolved issue |
|---|---|---|
| Private local development | APPROVED WITH OBLIGATIONS | Preserve notices and model provenance |
| Public source repository | VERIFIED WITH OBLIGATIONS | AGPL-3.0-only, public corresponding-source records and source controls are present; artifact-level obligations remain separate |
| Public browser demo | REQUIRES FOUNDER DECISION | Tesseract installation, model/asset distribution mode and governing project license |
| Windows installer | PARTIAL / BLOCKED_EXTERNAL | Metadata, inventory, updater gate and executable smoke are implemented; Authenticode, installer acceptance and redistribution decisions remain |
| macOS/Linux installers | MACOS PREPARATION / LINUX NOT STARTED | macOS bundle and signing scripts are prepared; native runner, Developer ID, notarization and installation acceptance remain |
| Docker redistribution | BLOCKED FOR RELEASE | PyMuPDF, base image, native libraries and notices |
| Hosted commercial service | REQUIRES LEGAL REVIEW | Full transitive/native inventory |
| AEGIS integration | IMPLEMENTATION-SCOPED | Separate repository ownership and notices |
