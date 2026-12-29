# PROVENYXIS Final Implementation Ledger

Canonical ledger for Final Implementation Phase maintenance work. Statuses are evidence-based and distinguish local validation, public deployment validation, CI execution, research execution, and external blockers.

## Cross-platform distribution hardening checkpoint

- `IMPLEMENTED_NOT_EXECUTED`: macOS packaging now uses an onedir `COLLECT` tree inside the canonical `PROVENYXIS.app`; Windows packaging remains one-file and installer-compatible. Native execution of the changed bundle remains remote-only from this Windows host.
- `IMPLEMENTED_NOT_EXECUTED`: `scripts/native_acceptance.py` provides packaged-app TXT/PDF ingestion, retrieval citation lineage, insufficient-evidence, restart persistence, clean process, and external-sentinel assertions. It is wired into the macOS diagnostic workflow, which does not export binaries.
- `VERIFIED`: workflow version resolution is centralized in `scripts/resolve_release_version.py`, with regression coverage for valid branch diagnostics, valid tags, malformed versions, and invalid tag contexts.
- `VERIFIED`: artifact inventories now include an `internal_inventory_sha256` for directory or bundle contents, in addition to the outer artifact digest where applicable.
- `BLOCKED_EXTERNAL`: public release publication remains disabled until an approved private artifact transport and corresponding governance are available. Platform jobs no longer upload desktop binaries as Actions artifacts before final authorization.
- Historical workflow runs and release records below retain their original factual evidence and are not rewritten by this current-state checkpoint.

| ID | Scope | Requirement | Implementation | Status | Acceptance command / evidence | Remaining action |
|---|---|---|---|---|---|---|
| FND-01 | 01 | Preserve source history and authorized remote | Git `main`, `origin` | VERIFIED | `git ls-remote origin refs/heads/main` → `8f027373f827aeec50d3df8a6f43bf65a69c1e3a` | None |
| FND-02 | 01 | Python regression and lint | `pyproject.toml`, `tests/` | VERIFIED | `.venv\\Scripts\\python.exe -m pytest -q` → 31 passed; Ruff passed | Recheck in CI |
| FND-03 | 01 | Browser dependency declared and installed reproducibly | `pyproject.toml` `[project.optional-dependencies].browser`, `.github/workflows/ci.yml` | VERIFIED | Run `48265374452`, browser job `148169320180`: `pip install -e ".[dev,documents,browser]"` and Chromium installation succeeded | None |
| FND-04 | 01 | Browser/theme/security CI execution | `.github/workflows/ci.yml` | VERIFIED | Run `48266639846`: Python job `148173629611` and browser job `148173629093` both succeeded; Playwright install, browser, theme, and security steps all executed | None |
| FND-05 | 01 | Safe deployment identity | `src/provenyxis/api.py`, `frontend/app.js`, `tests/test_api.py` | VERIFIED | Local tests and public `GET /build-info` return product `PROVENYXIS`, commit `0c293ef8583773de7764201ae4e6fbe2a422f4a2`, version `0.1.0`, non-sensitive fields | None |
| FND-06 | 01 | Master completion ledger | `docs/FINAL_IMPLEMENTATION_LEDGER.md` | VERIFIED | This ledger | Update after each execution |
| PUB-01 | 01 | Public service health/readiness | Render service | VERIFIED | Public `/health`, `/readiness` return 200 | Continue revision verification |
| PUB-02 | 01 | Public frontend security correction | `frontend/app.js`, `scripts/security_acceptance.py` | VERIFIED | Public Playwright adversarial test passed; no injected element executed | None for current revision |
| PUB-03 | 01 | Public service runs latest source commit | Render configuration | VERIFIED | Public `/build-info` reports commit `8f027373f827aeec50d3df8a6f43bf65a69c1e3a`; `/health` and `/readiness` pass after this push | None for current revision |
| PUB-04 | maintenance | Public repository and distribution readiness | `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `docs/PLATFORM_SUPPORT.md`, `docs/INSTALLATION.md`, `.github/ISSUE_TEMPLATE/`, `LICENSE`, `docs/compliance/CORRESPONDING_SOURCE.md` | PARTIAL | History/current-tree audit found no credentials, private databases, model caches, personal documents or large tracked blobs; AGPL-3.0-only is effective for project-authored material; corresponding-source record and maintainer documentation are present; release remains private and unsigned | Founder must separately authorize repository visibility and resolve PyMuPDF-dev, Tesseract/model/native redistribution, platform signing and public-feed trust decisions |
| SEC-01 | 01 | Dynamic text rendered safely | `frontend/app.js` | VERIFIED | Source scan plus adversarial browser acceptance | Expand upload/path traversal tests |
| SEC-02 | 01 | Public uploads denied | `src/provenyxis/api.py` | VERIFIED | Existing hosted behavior and browser/API checks | None |
| DESK-01 | 01 | Desktop dependency declaration | `pyproject.toml` desktop extra | VERIFIED | `pyinstaller` and `pywebview` declared | Local install/build |
| DESK-02 | 01 | Packaged Windows smoke | `desktop/PROVENYXIS.spec`, `desktop/launcher.py` | VERIFIED | Local PyInstaller build completed; `PROVENYXIS_SMOKE_ONLY=1` packaged executable became healthy on loopback and stopped cleanly | Native GUI acceptance remains separate |
| DESK-03 | 01 | Native Windows GUI acceptance | Desktop runtime | IMPLEMENTED_UNVERIFIED | Not executable in managed headless session | Host GUI acceptance |
| MAC-01 | 01 | macOS build | `.github/workflows/desktop-release.yml`, `.github/workflows/macos-diagnostic.yml`, `desktop/PROVENYXIS.spec` | VERIFIED | Diagnostic run `48399447893`, job `148644782397`: real `macos-15-arm64` runner, native PyInstaller BUNDLE, Info.plist validation, arm64 Mach-O, loopback health smoke, ZIP and checksum artifact | Tagged release publication and graphical macOS acceptance remain separate |
| DOCKER-01 | 01 | Docker runtime | `Dockerfile`, `docker-compose.yml` | VERIFIED | Isolated `docker compose -p provenyxis-execution01 up -d --build`; `/health`, `/readiness`, `/build-info` returned 200; isolated stack stopped cleanly | Full document lifecycle/restart/backup acceptance remains |
| CLEAN-01 | 01 | Clean-checkout reproducibility | README/setup/config | IMPLEMENTED_UNVERIFIED | Disposable clone: declared extras installed; 30 passed, 1 skipped; seeded API browser/theme/security acceptance passed | Resolve or explicitly document the model-related skipped test before full release acceptance |
| LIC-01 | 01 | Dependency/SBOM/license inventory | `scripts/generate_python_sbom.py`, docs, `LICENSE` | PARTIAL | SBOM tooling exists; effective AGPL-3.0-only and attribution records are present; full artifact/native/model/OCR distribution review remains incomplete | Complete notices and model/OCR/native review |
| RES-01 | 02 | Corrected six-strategy research | `scripts/run_corrected_benchmark.py`, research artifacts | PARTIAL | Historical deterministic 5,400 evaluations preserved; exact lineage audit found zero mappings to multiformat evidence | Do not combine incompatible corpora; complete compatible multiformat evaluation only after a valid mapping exists |
| RES-02 | 02 | Corpus/evidence lineage reconciliation | `scripts/audit_corpus_lineage.py` | VERIFIED | `enterprise-multiformat-lineage-audit.json`: 1,500 research chunks vs 1,501 multiformat chunks; 0 exact hash/text mappings; 1,500 explicitly unmapped | Establish a generator-level identity migration only if independently justified |
| RES-03 | 02 | Corrected pretrained evaluation | `scripts/run_corrected_pretrained.py` | PARTIAL | `corrected-pretrained-2000-v2.json`: 1,800 cases × 3 actual pretrained strategies = 5,400 completed, zero failures; enterprise-pretrained database fingerprint captured | Results are corrected enterprise-text evaluation, not multiformat extraction evaluation |
| RES-04 | 02 | Specialized OCR/authorization/insufficiency evaluation | `scripts/run_specialized_evaluations.py` | PARTIAL | 200 controlled OCR scans: CER/WER 0, field/source accuracy 1.0; 150 authorization cases: zero leakage; 150 insufficient cases: no relevant target, generation not evaluated | Run OCR against mapped native multiformat cases when lineage is available |
| INT-01 | 02 | Native document format acceptance | `src/provenyxis/extract.py`, `tests/test_formats.py` | VERIFIED | `pytest tests/test_formats.py tests/test_ocr_actual.py tests/test_multichunk.py -q` → 10 passed | None for current supported formats |
| INT-02 | 02 | Actual OCR runtime and scan extraction | `src/provenyxis/extract.py`, `tests/test_ocr_actual.py` | VERIFIED | Tesseract executable at `C:\Program Files\Tesseract-OCR\tesseract.exe`; 5 OCR tests passed, including scanned/mixed PDF and rotated/noisy images | Corpus-scale OCR research remains limited by lineage |
| INT-03 | 02 | Stable long-document chunking | `src/provenyxis/chunk.py`, `tests/test_multichunk.py` | VERIFIED | Long 2,500-token fixture produced stable overlapping chunks with distinct IDs | Evaluate held-out chunk parameters in later research |
| INT-04 | 02 | Persistent evidence after restart | `scripts/persistence_acceptance.py` | VERIFIED | Native PDF, scanned PDF, and XLSX reopened with all evidence resolved; artifact `phase10-persistence-acceptance.json` | Full backup/restore remains residual infrastructure work |
| FIN-01 | 02 | Source-grounded Finance | `src/provenyxis/business.py`, `src/provenyxis/api.py`, `frontend/index.html`, `frontend/app.js` | VERIFIED | Local API/browser acceptance: extracted Northstar budget 120000, actual 105000, variance -15000, 2 source documents; regression suite passes | Expand reconciliation edge cases |
| LEG-01 | 02 | Source-grounded Legal | `src/provenyxis/business.py`, `src/provenyxis/api.py`, `frontend/index.html`, `frontend/app.js` | VERIFIED | Two versioned agreement fixture returned one added and one removed change with exact version/chunk references; API/browser acceptance passed | Expand clause normalization edge cases |
| UX-01 | 03 | Eleven-view workbench | `frontend/index.html`, `frontend/app.js` | VERIFIED | Local/public browser acceptance passed | Continue functional depth |
| UX-02 | 03 | Theme persistence and responsive shell | `scripts/theme_acceptance.py`, CSS | VERIFIED | Theme acceptance passed with screenshots | Add system appearance-change coverage |
| UX-03 | 03 | Operational overview metrics | `src/provenyxis/api.py`, `frontend/app.js` | VERIFIED | Disposable seeded runtime: `/v1/overview` returned 3 documents, 4 versions, 3 active chunks, 4 jobs; browser assertion verified rendered version/chunk/job metrics | None for current scope |
| UX-04 | 03 | Evidence journey source inspection | `frontend/app.js`, `scripts/browser_acceptance.py` | VERIFIED | Browser acceptance navigated retrieval result → Inspect source → document details and verified readable version/source state | Expand historical/unauthorized evidence fixtures |
| UX-05 | 03 | Structured benchmark laboratory | `src/provenyxis/api.py`, `frontend/app.js` | VERIFIED | Local browser acceptance rendered `corrected-pretrained-2000-v2.json` and completed strategy summaries without raw JSON as the primary view | Add explicit lineage limitation copy in a later product pass |
| UX-06 | 03 | Targeted accessibility and responsive acceptance | `scripts/accessibility_acceptance.py`, `scripts/theme_acceptance.py` | VERIFIED | Local Playwright acceptance passed labels, accessible names, focus visibility, drawer Escape, overflow, reduced-motion media rule, themes and screenshots | Full WCAG audit remains out of scope |
| CI-03 | 03 | Maintained GitHub Actions runtime | `.github/workflows/ci.yml` | VERIFIED | Run `48275775621`: Python job `148205025489` and browser job `148205025949` succeeded; browser, theme, security, and accessibility steps all executed | None for current workflow |
| REL-01 | 04 | Windows release artifact | `.github/workflows/desktop-release.yml`, `desktop/PROVENYXIS.spec` | VERIFIED | Preview.22 workflow `48406234930`, Windows job `148669152561` passed packaging and smoke; published portable ZIP SHA-256 `767e7a81853faca42b7f7ffda0097e0b4541cf901ec632ec334271a28df75c3b`; installer SHA-256 `f6481cb32dcb1d816876b51fb367a66940d6b53ce067aff520c6eb9c26059141` | Native interactive GUI acceptance remains separate |
| REL-02 | 04 | Installer | `desktop/PROVENYXIS.iss`, `.github/workflows/desktop-release.yml` | VERIFIED | Run `48313183608`, Windows job `148335489111`: Inno Setup compile, silent install, installed executable smoke, uninstaller execution and delayed executable removal all passed | Upgrade-from-earlier-installer scenario not available |
| REL-03A | 04 | Cross-platform desktop workflow | `.github/workflows/desktop-release.yml` | VERIFIED | Preview.22 workflow `48406234930`: Windows job `148669152561`, macOS job `148669152015`, and release job `148671011964` all succeeded; release published both platform assets from tag `v0.1.0-preview.22` | Native GUI acceptance remains separate; artifacts are unsigned previews |
| REL-03B | 04 | macOS application | `.github/workflows/desktop-release.yml`, `desktop/PROVENYXIS.spec` | VERIFIED | Preview.22 macOS job `148669152015` ran on the authorized `macos-15` ARM64 runner and passed native PyInstaller BUNDLE, numeric/full version metadata, ICNS/Mach-O checks, health/readiness, real TXT/PDF import, BM25 evidence retrieval, persistence, and fresh extracted-ZIP smoke; published ZIP SHA-256 `5e871a5b4ff76fa49ca029e1ff27033ec4886e2d0d46a967537f6eca26ff530a` | Native graphical GUI acceptance, signing, and notarization remain unverified/unavailable |
| REL-04 | 04 | Release supply-chain records | `scripts/generate_python_sbom.py`, `scripts/generate_third_party_notices.py` | PARTIAL | Hosted Windows job generated and uploaded CycloneDX-style SBOM and notices; downloaded artifact contained 111-package SBOM and notice inventory; native/model/legal review remains open | Complete distribution review and native-binary/model notices |
| REL-05 | 04 | Docker full lifecycle | `Dockerfile`, `docker-compose.yml` | VERIFIED | Isolated project passed build/startup/health/readiness, real upload and BM25 retrieval, restart retrieval, volume backup, new-volume restore, restored retrieval, and clean teardown | None for tested local lifecycle |
| CLEAN-02 | 04 | Model-dependent clean-checkout acceptance | `tests/test_rerank.py`, `src/provenyxis/model_config.py` | VERIFIED | Disposable clean source checkout, explicit project interpreter, `PROVENYXIS_MODEL_CACHE`, `HF_HUB_OFFLINE=1`, and `TRANSFORMERS_OFFLINE=1`: `pytest -q tests/test_rerank.py` → 1 passed; cross-encoder snapshot `233902d25c440f23af6f7d6e94d2946bac0bee0a` used | Keep cache provisioning instructions with future clean-checkout runs |
| REL-03 | 04 | Public release synchronization | Render/GitHub | VERIFIED | Read-only external check: `/build-info` reports `8f027373f827aeec50d3df8a6f43bf65a69c1e3a`; `/health`, `/readiness`, `/ui`, and a real public BM25 retrieval returned 200; About shows AGPL-3.0-only | None for this synchronized revision |
| AUD-01 | 05 | Independent final audit | This ledger and acceptance artifacts | VERIFIED | Execution 05 independent pass: source, release metadata, workflows, local gates, seeded browser/security/theme/accessibility, Docker restart, model clean checkout, public deployment and protected-repository boundary reviewed | None for this audit pass |
| UPD-01 | maintenance | Manifest-driven release discovery and safe staging | `src/provenyxis/updater.py`, `scripts/generate_update_manifest.py` | VERIFIED | `pytest -q tests/test_updater.py` → 12 passed; manifest validation, channel selection, Ed25519 fixture verification, atomic staging, size/hash failure cleanup, expiry, downgrade and preference persistence covered | Production feed and platform signing remain external release prerequisites |
| UPD-02 | maintenance | Operator-safe checksum verification | `scripts/Verify-ProvenyxisRelease.ps1`, `scripts/verify_release_artifact.py`, `docs/UPDATES_AND_RELEASES.md` | VERIFIED | Founder-supplied preview.15 installer sidecar matched SHA-256 `04591e7eee8595ef9c177f89faca31bfc2d25690416c1364228a8b9e988539dd`; PowerShell and Python helpers are literal-path based | None |
| UPD-03 | maintenance | Software Updates settings and public-demo boundary | `frontend/index.html`, `frontend/app.js`, `src/provenyxis/api.py` | VERIFIED | Seeded loopback browser acceptance verified System view controls, disabled public-feed response, preview-channel persistence and screenshot; API regression covers route | Hosted feed remains intentionally unconfigured |
| BRAND-01 | maintenance | Canonical mark reuse for native packaging | `frontend/provenyxis-mark.svg`, `scripts/build_brand_assets.py`, `frontend/provenyxis.ico`, `desktop/PROVENYXIS.spec`, `desktop/PROVENYXIS.iss` | IMPLEMENTED_UNVERIFIED | Asset generator executed locally; ICO and PNG outputs produced from existing SVG geometry | Rebuild packaged executable and inspect icon in a native Windows session |
| DESK-04 | maintenance | Updated packaged executable includes updater/runtime changes | `desktop/PROVENYXIS.spec`, `dist/PROVENYXIS.exe` | VERIFIED | PyInstaller 6.22.3 rebuilt successfully; executable smoke mode reached `GET /health` on loopback with disposable workspace and was terminated cleanly | Native GUI/icon inspection remains separate |
| UPD-04 | maintenance | Adversarial updater safety boundary | `src/provenyxis/updater.py`, `tests/test_updater.py` | VERIFIED | Focused suite covers invalid product/path, stable-preview isolation, signature/key mismatch, expiry, downgrade, wrong target, size/hash mismatch, cancellation cleanup and concurrent staging lock | Native installer failure/restart behavior remains host-specific |
| UPD-05 | maintenance | Controlled signed transition fixture | `scripts/sign_update_manifest.py`, `tests/test_updater.py` | VERIFIED | Ephemeral external Ed25519 fixture signed a `0.1.0-preview.16` manifest; signature verified, artifact staged from a newer version, workspace marker preserved; no key entered repository | This is controlled updater acceptance, not production signing or installer upgrade acceptance |
| REL-06 | maintenance | Versioned build identity for packaged release | `src/provenyxis/build_identity.py`, `.github/workflows/desktop-release.yml`, `tests/test_api.py` | VERIFIED | Tagged workflow `48381618648` wrote tag/commit/timestamp metadata; Windows packaging and executable smoke passed; release tag `v0.1.0-preview.16` resolves to `d7f18c7dcdd3ce638f5933902ca12a02cd4afed3` | None for the Windows preview; public deployment identity remains separately tracked |
| UX-07 | maintenance | Packaged update settings layout and version/channel behavior | `frontend/index.html`, `frontend/app.js`, `frontend/styles.css`, `src/provenyxis/api.py`, `tests/test_api.py` | VERIFIED | Update facts now render as separated rows; packaged identity drives full version; preview builds default to Preview unless explicitly overridden; 15 focused tests, theme acceptance and disposable browser acceptance passed | Native interactive GUI visual inspection remains host-specific |
| BRAND-02 | maintenance | Green provenance mark concepts and packaging assets | `frontend/provenyxis-mark.svg`, `frontend/provenyxis-concept-*.svg`, `scripts/build_brand_assets.py`, `frontend/provenyxis.ico` | IMPLEMENTED_UNVERIFIED | Three original SVG concepts added; concept 01 selected as canonical; generated ICO/PNG inspected locally; rebuilt executable embedded the new icon resource | Native taskbar/shortcut/installer visual inspection remains unverified |
| MAC-01 | maintenance | Independent macOS runner diagnostic | `.github/workflows/macos-diagnostic.yml`, `.github/workflows/desktop-release.yml` | VERIFIED | Diagnostic run `48399447893`, job `148644782397` executed successfully on macOS 15.8.3 arm64; native BUNDLE and runtime smoke passed; artifact `16332639186` uploaded | No signed/notarized claim |

## Current maintenance release checkpoint

- Corrective source commit: `f821cdab568f39a5f5520b9a09a5cfbe972de068`; pushed normally to private `origin/main`; tag `v0.1.0-preview.17` points to the same commit.
- Local validation: 45 pytest tests passed; Ruff, Python compilation, JavaScript syntax, and `git diff --check` passed. Theme acceptance and disposable versioned-fixture browser acceptance passed. Packaged executable smoke reported version `0.1.0-preview.17`, `/health`, `/build-info`, and `/ui` success, then terminated cleanly.
- Hosted CI: `https://github.com/itsmyfacade/PROVENYXIS/actions/runs/48396191675` passed Python and browser jobs, including Playwright, theme, security, and accessibility acceptance.
- Tagged desktop workflow: `https://github.com/itsmyfacade/PROVENYXIS/actions/runs/48396191449`; Windows job `148633119761` passed PyInstaller, packaged smoke, Inno Setup compilation/install smoke, and artifact upload. Release job `148634574427` passed. macOS job `148633119269` was cancelled before steps.
- Published prerelease: `https://github.com/itsmyfacade/PROVENYXIS/releases/tag/v0.1.0-preview.17`.
- Published Windows portable ZIP SHA-256: `421d3aed6e5e607934b53284ed05d56d36437568d98d66a64aa169d07c9ec048`.
- Published Windows installer SHA-256: `8f60eb188e6dce89342282abd6a82a8f8a5eb38e452f4c4f92931363663d2d20`.
- Published update manifest SHA-256: `32abffeac0e27f00511f8ad98459fcf89ab067c62143668b904254c83eb88bfc`; it is explicitly unsigned because production signing/feed infrastructure is not authorized or configured. Automatic installation remains disabled.
- Published SBOM and notices are present; native GUI/icon/taskbar/shortcut inspection remains unverified. The public Render service auto-deployed `f821cdab`, but its public build-info remains `0.1.0`, `local`, `unknown` and its update feed remains intentionally unconfigured.
- MacOS diagnostic run `48399447893` / job `148644782397` passed on macOS 15.8.3 arm64. It validated numeric `CFBundleShortVersionString=0.1.0`, `CFBundleVersion=0.1.0.17`, full `ProvenyxisReleaseVersion=0.1.0-preview.17`, canonical ICNS presence, arm64 Mach-O, loopback health, and uploaded diagnostic artifact `https://github.com/itsmyfacade/PROVENYXIS/actions/runs/48399447893/artifacts/16332639186`.
- Maintenance ledger count after this evidence: 56 requirements — 44 VERIFIED, 4 IMPLEMENTED_UNVERIFIED, 6 PARTIAL, 2 BLOCKED_EXTERNAL, 0 NOT_STARTED, 0 FAILED.

## Final cross-platform release checkpoint

- Reviewed source commit and tag: `16874151d05616bb0c2a53f4f6870d37d6440f83`; `main`, `origin/main`, and `v0.1.0-preview.22` resolve to the same SHA. The source repository remains private and the worktree is clean.
- Release workflow: `https://github.com/itsmyfacade/PROVENYXIS/actions/runs/48406234930`; Windows job `148669152561`, macOS job `148669152015`, and release job `148671011964` all succeeded.
- Published release: `https://github.com/itsmyfacade/PROVENYXIS/releases/tag/v0.1.0-preview.22`.
- macOS ARM64 ZIP: `https://github.com/itsmyfacade/PROVENYXIS/releases/download/v0.1.0-preview.22/PROVENYXIS-0.1.0-preview.22-macos-arm64.zip`; SHA-256 `5e871a5b4ff76fa49ca029e1ff27033ec4886e2d0d46a967537f6eca26ff530a`.
- Windows portable ZIP SHA-256: `767e7a81853faca42b7f7ffda0097e0b4541cf901ec632ec334271a28df75c3b`; Windows installer SHA-256: `f6481cb32dcb1d816876b51fb367a66940d6b53ce067aff520c6eb9c26059141`.
- The macOS packaged runtime acceptance exercised the native BUNDLE on ARM64, real TXT/PDF ingestion, BM25 retrieval with expected source evidence, persistence, shutdown, and fresh extracted-ZIP startup. No native graphical macOS or Windows GUI pass is claimed because no interactive desktop/screenshots were available.
- The release is unsigned and unnotarized. No Authenticode certificate, Apple signing/notarization credentials, production update trust root, or paid infrastructure was activated. SBOM and third-party notices were published with the release; full legal clearance remains outside this acceptance.
- Final reconciled ledger count: 56 requirements — 45 VERIFIED, 4 IMPLEMENTED_UNVERIFIED, 6 PARTIAL, 1 BLOCKED_EXTERNAL, 0 NOT_STARTED, 0 FAILED. The remaining external blocker is production signing/distribution authorization; GUI rows remain implemented but unverified.

## Public release-readiness checkpoint

- Current audit revision before this documentation commit: `e7b300eec5d924f58a5d14182b493ced147850a8`; repository and `origin/main` were aligned and the worktree was clean at the start of the audit.
- History/current-tree review found no tracked credential values, private databases, model caches, personal documents, release binaries or large tracked blobs. `.env.example` contains only a placeholder API-key variable and no secret value.
- Added public-maintainer documentation: root `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `docs/PLATFORM_SUPPORT.md`, `docs/INSTALLATION.md`, pull-request template and GitHub issue templates.
- Independent validation after the documentation changes: 45 tests passed; Ruff, compilation, GitHub YAML parsing and `git diff --check` passed.
- Public release remains gated: no governing project license is assigned; Tesseract/OCR assets, model weights/tokenizers, native dependencies and complete transitive redistribution obligations require Founder/legal review. PyMuPDF was removed from production/document and desktop-release extras; it remains development-only. Repository visibility remains private.
- Reconciled ledger count after adding PUB-04: 57 requirements — 45 VERIFIED, 4 IMPLEMENTED_UNVERIFIED, 7 PARTIAL, 1 BLOCKED_EXTERNAL, 0 NOT_STARTED, 0 FAILED.

## Execution 04 checkpoint

- Reviewed source commit: `ef9947c8f4797c0ae5fad6123ba4718ffeecc470`; installer cleanup corrections: `6069f690377674ac2bd3f3b27f9250d6a5cc695b`, `74356a1b2e9bb6f6ce0034fd2e5f4a359962cb66`.
- Hosted prerelease tag: `v0.1.0-preview.15`; release workflow run `48313183608`; Windows job `148335489111` passed; release job `148336659749` passed; macOS job `148335489749` cancelled before steps.
- Hosted Windows artifacts were inspected from the workflow artifact: portable ZIP SHA-256 `331958b0f94b2839e5a3b0c1c557866a9f707be365373d251ef03de64cb6b698`; installer SHA-256 `04591e7eee8595ef9c177f89faca31bfc2d25690416c1364228a8b9e988539dd`; SBOM and notices were present.
- Hosted Windows installation acceptance passed: Inno Setup compile, silent install, installed executable smoke, uninstaller, and delayed executable removal. No earlier installer was available for upgrade testing. The artifact is unsigned; no Authenticode or trusted-publisher claim is made.
- Hosted CI run `48313183806` passed: browser job `148335490270` executed Playwright install, browser, theme, security and accessibility acceptance; Python job `148335490992` passed lint, compile and pytest.
- Local Docker full lifecycle passed with real upload/retrieval, restart retrieval, volume backup, new-volume restore, restored retrieval, and clean teardown.
- Read-only external public check at `https://provenyxis-public-demo.onrender.com`: `/ui`, `/health`, `/readiness`, and `/build-info` returned successfully; `/build-info` reported commit `3e5c2106b1878d7acc36f0049db2939ade1adaa7`; a real BM25 request returned one authorized result whose source filename was `demo_budget.txt`.
- The public GitHub release URL for the Windows-only prerelease is `https://github.com/itsmyfacade/PROVENYXIS/releases/tag/v0.1.0-preview.15`; macOS was intentionally not included because its job was cancelled before execution.

## Execution 05 final audit checkpoint

- Independent local gates passed: Ruff, compilation, 33 pytest tests, seeded browser acceptance, theme acceptance, adversarial security acceptance, and accessibility acceptance.
- Independent Docker rerun passed: isolated build, health, real upload/retrieval, restart persistence, and teardown. The prior isolated backup/restore evidence remains valid and was not overwritten.
- Independent disposable clean-checkout model acceptance passed with the approved local cache provision. The cached model directory and snapshot revision agree with the upstream `cross-encoder/ms-marco-MiniLM-L6-v2` configuration; its upstream config intentionally contains `_name_or_path` `cross-encoder/ms-marco-MiniLM-L-12-v2`.
- Native Windows GUI acceptance was attempted through the available desktop automation helper, but the helper failed to start with `The directory name is invalid (os error 267)`. No GUI pass is claimed; the requirement remains `IMPLEMENTED_UNVERIFIED`.
- Maintenance ledger update: 55 requirements — 42 VERIFIED, 5 IMPLEMENTED_UNVERIFIED, 6 PARTIAL, 2 BLOCKED_EXTERNAL, 0 NOT_STARTED, 0 FAILED. The prior 44-row audit checkpoint is preserved above as historical evidence.

## Maintenance release checkpoint

- Reviewed source commit: `d7f18c7dcdd3ce638f5933902ca12a02cd4afed3`; pushed normally to private `origin/main`; working tree was clean before release tagging.
- Hosted CI run `48381271533` passed: Python and browser jobs succeeded, including Playwright installation, browser, theme, security and accessibility acceptance.
- Tagged desktop workflow `48381618648`: Windows job `148580860016` passed packaging, build identity, SBOM/notices, executable smoke, Inno Setup compilation and installer smoke; release job `148583074198` passed. macOS job `148580859347` was cancelled before steps and produced no artifact.
- Published prerelease: `https://github.com/itsmyfacade/PROVENYXIS/releases/tag/v0.1.0-preview.16`. Windows portable ZIP digest `d8597ca44dddc9c7353d115e3fd945906b7db342dad8c61255d44494b16bc054`; installer digest `479a8a7c5d033431fcee678d2014ef6a795758ad4b66f180fc1e329b4b2995da`.
- The release manifest is explicitly unsigned because no authorized production signing key/feed exists. Ed25519 verification and controlled signed-transition tests are verified fixtures, not production trust infrastructure. Automatic installation remains disabled; verified download/staging is the supported boundary.

## Execution 01 checkpoint

- Current local and remote source revision: `89cd293f21c2c79fe21ce75a3a6991e16e5abedc`.
- Verified local regression: 31 passed.
- Verified local seeded browser/theme/security acceptance; responsive CSS now constrains document overflow on mobile.
- Verified local Windows packaged executable smoke: loopback readiness and clean termination.
- Verified isolated Docker build/start/readiness/build-info/stop acceptance.
- Verified public browser/theme/security acceptance against deployed revision `3f6e262`.
- CI browser failure root cause: the workflow installed `.[dev,documents]` while Playwright was declared separately in the `browser` extra; GitHub log showed `/opt/.../python: No module named playwright`.
- Corrected CI dependency installation in commit `812c29e`; run `48265374452` then exposed a real mobile horizontal-overflow defect. Commit `0ccfead70323344bf0b516fbcb148f476fdab6fb` adds the responsive overflow correction; run `48266639846` passed both Python and browser jobs, including theme and security acceptance.
- Public deployment reports the pushed executable Execution 02 commit `0c293ef8583773de7764201ae4e6fbe2a422f4a2`; the latest remote commit `89cd293` is documentation-only and has not yet been observed publicly. Fresh external browser/theme/security acceptance passed. Source-grounded public Finance and Legal endpoints returned the expected Northstar variance and version changes. Verified public demonstration queries include: budget/actual → `demo_budget.txt`; invoice status → `demo_invoice.csv`; renewal/notice → `demo_agreement.md`.
- Execution 02 evidence: exact lineage audit produced 0/1,500 mappings; corrected pretrained artifact completed 5,400 evaluations across three actual pretrained strategies in 357.268 seconds; specialized artifact completed 200 OCR, 150 authorization, and 150 insufficient-evidence cases.
- Execution 02 source-grounded workflows now use extracted active/versioned evidence, Decimal-style deterministic parsing, exact source references, and explicit human-review boundaries.
- Current external blockers: public Render revision verification remains pending; macOS cancellation reason unavailable through the connector; native GUI, installer and complete clean-checkout acceptance remain unverified.

## Execution 03 checkpoint

- Local source changes add the API-backed `/v1/overview` operational endpoint, readable document/version/benchmark/system rendering, retrieval-result source inspection, URL-hash navigation, and targeted accessibility acceptance.
- Local validation passed: `33 passed`, Ruff, Python compilation, JavaScript syntax, and `git diff --check`.
- Disposable seeded runtime acceptance passed: browser navigation/retrieval/source inspection/Finance/Legal/benchmark assertions, theme persistence, adversarial XSS, accessibility labels/focus/drawer/overflow/reduced-motion checks. Artifacts: `data/runtime/execution03-browser/`.
- Screenshots inspected: `overview-desktop.png`, `overview-mobile.png`, `system-midnight.png`, and `system-graphite-mobile.png`; filenames now match the displayed System route.
- Workflow action references are updated to maintained checkout/setup-python majors; hosted verification is pending the reviewed push.
- Reviewed code commit `82e2c76b68bceddd65424ae07b97341edc71cf2f` and clean-checkout acceptance correction `03df982f78b4f0d52b9b28fe9f1b0a3e1feb0c64` are pushed to `main`.
- Public deployment now reports `03df982f78b4f0d52b9b28fe9f1b0a3e1feb0c64` from `/build-info`; external browser/theme/security/accessibility acceptance passed against `https://provenyxis-public-demo.onrender.com`.
- Hosted CI run `48275775621` passed: Python `148205025489`, browser `148205025949`.

## Distribution licensing cleanup checkpoint

- Reviewed source commit `1eee521da671e293278ad2f2a204e59db9ec1e0f` removed PyMuPDF from the production `documents` extra while retaining it only in `dev` for legacy fixture-generation utilities. Production extraction uses `pypdf`, `pdfplumber`, `pypdfium2`, and Tesseract; no production `fitz` import remains.
- Added a stdlib-only PDF fixture generator for release acceptance, a regression test for the extras boundary, and a Windows PyInstaller archive gate that rejects PyMuPDF/fitz and model-weight entries in the clean release package.
- Corrected SBOM and notice generators so release metadata records the actual application version, source commit, and artifact scope instead of a dependency-loop value.
- Local validation: `46 passed`, Ruff, compilation, workflow YAML parsing, `git diff --check`, and stdlib PDF extraction acceptance passed.
- Tag `v0.1.0-preview.23` was pushed at the reviewed cleanup source. Hosted run `48446998900` completed the Windows archive inventory and macOS ARM64 native BUNDLE/runtime tests successfully, but its release job failed because the artifact download layout differed from the manifest's hardcoded path. Follow-up commit `8a1f79a1d1e1f202fb37178439ff3fcbb5ff8253` changes the release step to locate the downloaded portable ZIP robustly; a new tagged run is required before publication can be accepted.
- Current status remains `PUB-04 PARTIAL` until the corrected release job publishes a verified artifact and the Founder resolves governing-license, model/OCR/native redistribution, and signing decisions.
- Corrected follow-up commit `8a1f79a1d1e1f202fb37178439ff3fcbb5ff8253` fixed the release artifact-path assumption. Tag `v0.1.0-preview.24` at `7b9631b4d46b9391e1b779231d5d9dba8cc75a93` then passed historical CI run `48447644797` and desktop-release run `48447644793`: Windows archive inventory, executable/installer smoke, macOS ARM64 bundle/resource/runtime/persistence/fresh-extraction checks, and release publication all succeeded.
- Preview.24 published assets: macOS ARM64 ZIP `sha256:08a17bc233aed9beab37a1f69cbe1501b0c5bcb7e40f9cc251a2f8f6ebb2d735`; Windows portable ZIP `sha256:a3e243bd662f9c939bf032945ec7764973bec160bfb06072a0cf0409808eaa44`; Windows installer `sha256:cc2e465bb7aa11c882839bf2371bdcd4d1d17ae69639390bd574d5ff9b4464f6`. The release also contains sidecar checksums, update manifest, Python SBOM, third-party notices, and the archive inventory.
- Repository remains private with no governing license selected. Publication readiness is technically prepared but remains conditional on Founder/legal decisions for project licensing, third-party redistribution (including PyMuPDF dev-only exposure, Tesseract/OCR, native libraries and optional model assets), and signing/trust policy.

## AGPL and public-publication readiness checkpoint

- Current baseline before this change: `1a1505cd032d979838f0156db8ac853832661aea`.
- Verified Git history contains one author identity, Oneidy Constanza-Garcia (`itsmyfacade@gmail.com`); this is authorship evidence, not independent legal proof of ownership or authority to license.
- Added `AUTHORS.md`, `COPYRIGHT`, `CITATION.cff`, `TRADEMARKS.md`, and `docs/compliance/AGPL_PUBLICATION_GATE.md`. Updated README, CONTRIBUTING, license-compliance language, and the About surface.
- AGPL-3.0-only is recorded as proposed, not effective. The official unmodified `LICENSE` file and SPDX source headers were intentionally not added pending ownership/publication-authority confirmation.
- Local validation passed: 46 pytest tests, Ruff, Python compilation, JavaScript syntax, and `git diff --check`.
- Current status remains `PUB-04 PARTIAL` and `LIC-01 PARTIAL`: public visibility, governing license, corresponding-source publication, third-party redistribution clearance, and platform signing remain unresolved.
- The post-change disposable host acceptance was attempted and stopped at the pre-existing Legal browser assertion: `at least two document versions are required` from `/v1/legal/analyze`. The snapshot fixture used by `scripts/host_acceptance.py` does not provide two versions for the selected agreement; the assertion was preserved and no browser pass is claimed for this run.
- Hosted verification for source commit `30c3ee2d74630307ccabb92a946fe7c5bbc4a061` passed: historical CI run `48466173791` (Python job `148878651635`, browser job `148878651340`) executed Python, Ruff, compilation, Playwright installation, browser, theme, security and accessibility checks; macOS diagnostic run `48466173568` also succeeded.

## Ownership gate and Legal fixture repair checkpoint

- Reproduced the failed host acceptance against the disposable snapshot. Root cause: the harness copied the pre-migration runtime database, whose first Legal document had one persisted version; the harness did not create the second version required by the browser Legal assertion.
- Added `seed_legal_acceptance_fixture()` to augment only the disposable database with a real second extracted version for the selected Legal document. The assertion remains unchanged and still requires two versions.
- Added regression coverage in `tests/test_host_orchestration.py`: two versions persist and the added clause is present in the extracted evidence.
- Complete host acceptance passed: regression, release tests, model acceptance, browser, connected AEGIS answerable and insufficient-evidence scenarios. Artifact: `data/runtime/acceptance/connected-integration.json`; the host run directory was temporary and is retained only in the local execution record.
- Added `docs/compliance/PUBLICATION_CHECKLIST.md` consolidating ownership, AGPL, Corresponding Source, third-party, security, signing, updater and final acceptance gates.

## Founder authorization and effective AGPL checkpoint

- Founder authorization was received in this execution: PROVENYXIS and its original project-authored code were independently developed by Oneidy Constanza-Garcia, with no reported employer, client, contractor or external-contributor ownership agreement affecting that work. The authorization does not extend to third-party material or the protected AEGIS repository.
- Added the complete, unmodified official GNU AGPLv3 text at `LICENSE`; set `pyproject.toml` license metadata and `CITATION.cff` to `AGPL-3.0-only`; updated `COPYRIGHT`, `AUTHORS.md`, README, CONTRIBUTING, About, compliance records and the publication checklist.
- Added `docs/compliance/CORRESPONDING_SOURCE.md` documenting exact release-source, packaging and network-hosted source-access obligations. Preview.24 remains a private-repository historical release until visibility is separately authorized.
- Added SPDX identifiers to project-authored sources modified in this maintenance line. No third-party or protected AEGIS source was relicensed.
- The official license activation is technically verified by source inspection and the updated regression assertion. Third-party artifact/license clearance, repository visibility, Windows Authenticode, macOS Developer ID/notarization and production updater trust remain open; no public-release claim is made.

## Current publication-preparation validation checkpoint

- Reviewed commit `8f027373f827aeec50d3df8a6f43bf65a69c1e3a` is present on both local `main` and `origin/main`; the working tree is clean.
- Local validation passed: full `pytest` → 48 passed; Ruff, Python compilation, JavaScript syntax, and staged `git diff --check` passed. The official `LICENSE` matched the GNU-hosted AGPL text byte-for-byte; the targeted publication regression passed 6 tests.
- Hosted validation passed: historical CI run `48470229810` completed Python and browser jobs successfully, including Playwright installation, browser, theme, security and accessibility acceptance. macOS diagnostic run `48470229767` also completed successfully on the native runner.
- Read-only public deployment check passed after synchronization: `/health`, `/readiness`, `/build-info`, and `/ui` returned 200; `/build-info` reported commit `8f027373f827aeec50d3df8a6f43bf65a69c1e3a`; a real BM25 query `budget actual` returned source `demo_budget.txt`, document `doc-381dc347d096c6de`, version `doc-381dc347d096-v381dc347d096`, and chunk `fa1abb1948aeb1ded4642514`.
- Current table reconciliation: 56 requirements — 46 VERIFIED, 4 IMPLEMENTED_UNVERIFIED, 6 PARTIAL, 0 BLOCKED_EXTERNAL, 0 NOT_STARTED, 0 FAILED. Historical checkpoint counts above remain unchanged as historical records.

## Public source publication gate checkpoint

- Audited all 24 reachable version tags. Every `v0.1.0-preview.1` through `.24` tag predates the effective `LICENSE`; the current source tree at `main` is licensed, but historical tag-level source grants are not retroactively present.
- Audited the GitHub release listing: nine prereleases currently expose assets (`.4`, `.11`, `.12`, `.15`, `.16`, `.17`, `.21`, `.22`, `.24` as listed in `docs/compliance/PUBLIC_SOURCE_GATE.md`); preview.4 is a legacy-branded withdrawn ZIP, and older binary releases lack the current preview.24 inventory gate.
- Current reachable Git objects contain no tracked databases, credential patterns, private keys, model weights, release binaries, personal documents or disposable AEGIS checkout. Ignored local runtime/cache paths remain excluded.
- Added `docs/compliance/PUBLIC_SOURCE_GATE.md` and an exact deployed-commit source link in the About view. Repository visibility remains private; anonymous Corresponding Source access cannot be verified until visibility is authorized.
- Public source disposition remains **BLOCKED** pending Founder decisions on historical release treatment, visibility, third-party artifact clearance and repository security controls. This is separate from trusted desktop distribution, which remains unsigned/unnotarized.

## Historical release disposition checkpoint

- Mapped all nine published prereleases to exact source tag commits and assets. All nine are conservatively classified `WITHDRAWAL_REQUIRED`; no historical binary is classified `CLEARED_FOR_PUBLIC_DOWNLOAD` because complete artifact-level redistribution evidence is absent.
- Added `docs/compliance/HISTORICAL_RELEASE_DISPOSITION.md` with the exact non-destructive withdrawal list and preserved-tag plan. No release, asset, tag or commit was modified.
- Added `docs/compliance/PUBLIC_REPOSITORY_CONTROLS.md` and `.github/dependabot.yml`. Branch protection, required checks, secret scanning, push protection and dependency-alert settings remain NOT VERIFIED through the available connector and require direct Founder confirmation.

## Historical artifact withdrawal execution checkpoint

- Founder authorization was executed non-destructively on 2026-12-10 for
  `v0.1.0-preview.4`, `.11`, `.12`, `.15`, `.16`, `.17`, `.21`, `.22` and
  `.24`.
- A private archive outside the repository captured all 52 existing release
  assets, the nine release metadata records, checksums, manifests, SBOMs and
  notices. Archive verification matched every GitHub-reported asset size and
  SHA-256 digest; all ZIP assets passed structural validation. No archive file
  is committed, uploaded as a workflow artifact or placed in public storage.
- All nine affected GitHub releases were converted to draft state with their
  52 assets retained. Anonymous checks against every retained asset returned
  HTTP 404. No release asset was deleted.
- Remote tag verification preserved every affected tag and its original commit
  identity. No Git tag, commit, branch history or repository visibility was
  changed.
- The current source-level publication gate remains separate from historical
  binary withdrawal: the repository is still private, and direct Founder
  verification of repository security settings and eventual visibility remains
  required.

## Public-source launch preparation checkpoint

- Before the visibility change, the release workflow was audited and its
  automatic release publication on `v*` tag pushes was disabled. Tag pushes
  may still build validation artifacts, but cannot publish a GitHub release.
  Publication now requires manual workflow dispatch with
  `publish_release=true`, the approved repository variable
  `PROVENYXIS_PUBLIC_BINARY_RELEASES=approved`, and both platform jobs passing.
- Workflow-level permissions are read-only; release-job write permission is
  scoped to the release job.
- The source repository remains private pending the final public checks and
  GitHub security-setting verification authorized by the Founder.

## Public source launch checkpoint

- The Founder-authorized repository visibility change is now reflected by
  GitHub as public. Anonymous verification returned the exact main commit
  `d1ce9791d5d55018af7348ab382e48e5ff591a2c`, all 24 historical tags, the
  AGPL license, README, SECURITY policy and Corresponding Source record.
- Anonymous release listing exposes no releases. Representative URLs for the
  retained draft assets returned HTTP 404, consistent with the full prior
  52-asset anonymous check. No historical binary was republished.
- Secret scanning, push protection, Dependabot security updates and main
  branch protection were enabled and verified through the GitHub API. Required
  checks are `python` and `browser`; one pull-request approval, conversation
  resolution, linear history, and no force-push/deletion are enforced.
- Added a least-privilege CodeQL Python workflow. Its protected-branch merge
  and first public execution remain pending; this is not labeled VERIFIED yet.
- The hosted demo reports the same source commit and passes health/readiness,
  but its build metadata still reports `build_id=local` and
  `build_timestamp=unknown`; this remains a deployment-observability
  limitation, not a source-publication blocker.

## Trusted distribution and dependency-review checkpoint

- Revalidated merged main at `af456f4c2e41a6df87a1f13bdd0b7d3a8c27e3d4`.
  PR #5 is merged and CodeQL is present on main. No merge or governance change
  was performed in this execution.
- Added `.github/workflows/dependency-review.yml` using the official
  `actions/dependency-review-action` v5.0.1 pinned to immutable commit
  `bbc44d14a204704ccc493733616cd1e93a0321ec`. It runs only for pull requests
  targeting `main`, requests read-only contents and pull-request permissions,
  fails on newly introduced moderate-or-higher runtime vulnerabilities, and
  performs license checks without treating them as legal clearance.
- Public/private documentation was reconciled. Historical checkpoint entries
  remain historical; current public-source status is recorded as verified.
- Windows Authenticode, macOS Developer ID/notarization, artifact-level legal
  clearance, production updater trust and native graphical acceptance remain
  separate unresolved gates.

## Trusted desktop distribution readiness checkpoint

- Synchronized local main to merged commit `33dc7de1a111b74e9466a4cebd63e6fcc9a0b269` and created the dedicated `desktop-distribution-readiness` implementation branch.
- Added strict updater verification: production callers can require an Ed25519 manifest signature and trusted-key map before artifact staging. Existing atomic staging, expiry, channel, downgrade, size and SHA-256 checks remain enforced.
- Added `scripts/generate_distribution_inventory.py` for concrete artifact file hashes and native-file classification, plus `scripts/release_gate.py`, which fails closed unless artifact, inventory, SBOM, notices, signed manifest, platform signatures and Founder authorization are present.
- Added Windows Authenticode and macOS nested-code signing/notarization command infrastructure. No production certificate, Developer ID identity or private key is stored in the repository.
- Fresh PyInstaller build and exact `dist/PROVENYXIS.exe` smoke test passed. Embedded metadata reports PROVENYXIS Evidence Retrieval, version `0.1.0-preview.17` and the Founder attribution.
- Generated a CycloneDX 1.5 Python environment SBOM with 108 package entries, a 108-entry notice inventory and a concrete Windows executable inventory. These are engineering inventories, not legal clearance.
- Current release gate status is `BLOCKED_EXTERNAL`: Windows Authenticode, macOS notarization, signed production update metadata, artifact-level licensing clearance and Founder release authorization remain required before public binary distribution.

## Release pipeline integration and native acceptance checkpoint

- `IMPLEMENTED_NOT_EXECUTED`: Created local branch `release-pipeline-native-acceptance` from main `d0d8f240b12120e463c7a7df1c717860d51d78bf`. No commit, push or PR was created.
- `VERIFIED`: Added `scripts/verify_release_assets.py` with an explicit cross-platform asset allowlist, checksum validation, source-commit binding and release-identity binding. Added per-platform SBOM, notice and inventory generation inputs.
- `VERIFIED`: Updated the release workflow to separate diagnostic and manual distribution environments, suppress artifact uploads on tag-triggered diagnostics, require protected manual execution, invoke the release gate independently for Windows and macOS, and publish only an explicit release asset list.
- `VERIFIED`: Added draft-first publication transaction primitives and provider-verification tests. The workflow now verifies tag target, refuses existing-release overwrite, uploads only the explicit allowlist without clobbering, verifies draft metadata and authenticated retrieved bytes, revalidates authorization, and exposes visibility only after successful verification. Failed transactions leave the draft unpublished for recovery.
- `VERIFIED`: Production updater defaults require signed manifests and trusted keys. Explicit insecure test mode is required for unsigned fixtures, production staging requires an atomic persistent and serialized trust checkpoint, and accepted version/publication timestamps reject replay. Failed downloads do not advance state, retries remain possible, and corrupted state fails safely. Focused tests cover missing signatures, forged signatures, unknown keys, hash/size mismatch, target mismatch, downgrade, replay, retry, corruption and concurrent advancement guards.
- `IMPLEMENTED_NOT_EXECUTED`: Release evidence now uses separate platform, licensing and Founder signer-role scopes and rejects cross-purpose evidence substitution. The workflow expects three protected public-key secrets. Real production evidence remains external.
- `VERIFIED`: Focused release, asset and updater suite passed with 27 tests. The full regression suite passed with 68 tests. Ruff, compilation, workflow YAML and diff checks passed after the trust-boundary corrections.
- `VERIFIED`: Fresh Windows PyInstaller build completed. Archive inspection found no bundled PyMuPDF, OCR model or restricted model-extension assets. Fresh packaged executable health smoke passed. Disposable persistence acceptance preserved 3 documents across restart and resolved evidence.
- `VERIFIED`: Final working-tree rebuild completed with PyInstaller 6.22.3. The final executable was 303,263,381 bytes with SHA-256 `5012813d686cd8cbd1b877f098d388f471fbbdbd9a8f7bd975c8dab203f23236`. Its internal smoke health check passed and exited 0. Final Inno Setup installer compilation succeeded with SHA-256 `a98625ff89b2b3e39c27671a8b9c34eabbc1589c93390235609f6301e3d87e52`; installed-copy smoke exited 0, uninstallation exited 0, and the external workspace sentinel remained. Both artifacts are unsigned local test artifacts.
- `VERIFIED`: Inno Setup 7.1.1 was available locally. A fresh unsigned installer compiled successfully, installed into a disposable directory, produced an uninstaller, and uninstalled with exit 0. An external workspace sentinel was preserved. The installer was `NotSigned`, so this is functional acceptance only, not trusted distribution acceptance. Existing-installation upgrade acceptance was not executed.
- `BLOCKED_EXTERNAL`: macOS ARM64 native execution, Developer ID signing, notarization, stapling and Gatekeeper acceptance require the hosted macOS runner and external Apple identity.
- `BLOCKED_EXTERNAL`: Production Authenticode, signed update manifests, artifact-level licensing clearance, protected environment reviewer configuration and Founder distribution authorization remain unavailable. No public binary distribution is authorized.

## Cross-platform hardening final validation checkpoint

- `VERIFIED`: The disposable source-host acceptance run exercised the existing Playwright browser suite against a temporary database and local API. Desktop and mobile views, navigation, retrieval, Finance, Legal, Benchmark and System Health passed with zero browser console errors. Connected answerable and insufficient-evidence checks also passed in the disposable acceptance copy.
- `VERIFIED`: Synthetic Windows upgrade persistence acceptance used `0.1.0-preview.1` and `0.1.0-preview.2` installers. Installed executable metadata changed, initial acceptance ingested and recorded two documents, post-upgrade `--verify-only` retrieved the original document, version and chunk identities without re-ingestion, the workspace and external sentinel persisted, and uninstall removed the installed executable. This is synthetic mechanics evidence, not historical production upgrade evidence.
- `VERIFIED`: Distribution inventories now include non-followed symlink records and include those records in the deterministic internal inventory digest. Symlink targets are recorded without extraction or arbitrary path traversal.
- `BLOCKED_EXTERNAL`: The updated macOS onedir bundle and native acceptance harness remain implemented and ready for the ARM64 diagnostic workflow, but that remote execution was not dispatched in this assignment. Developer ID signing, notarization, stapling and Gatekeeper acceptance remain external.
- `BLOCKED_EXTERNAL`: Public publication remains disabled until an approved private artifact transport, final artifact-level licensing clearance, production platform signing evidence, protected release governance and Founder authorization are available.

## Zero-cost distribution readiness checkpoint

- `VERIFIED`: The native acceptance harness now separates initial ingestion from restart verification. Restart checks retrieve the original document, version and chunk identities without re-ingestion, compare document counts, repeat insufficient-evidence behavior, require graceful process exit, and preserve the external sentinel.
- `VERIFIED`: ZIP inventories inspect actual members without extraction, reject traversal, absolute paths, backslash ambiguity, duplicate case-insensitive names, unsafe symlink targets and excessive expansion, and bind member records to the outer archive digest.
- `VERIFIED`: `scripts/zero_cost_distribution_policy.py` is integrated with `scripts/release_gate.py` as the explicit `provenyxis-zero-cost-public-v1` profile. It requires policy identity, exact artifact and internal-inventory binding, signed manifest verification, native acceptance evidence, licensing evidence and artifact-specific Founder evidence. It reports missing operating-system publisher trust and can never authorize publication. The commercial trust path remains separate.
- `VERIFIED`: `scripts/prepare_release_staging.py` now supports digest-bound artifact intake, duplicate and overwrite refusal, evidence association at acceptance, and rehash verification of accepted bytes. Disposable intake, acceptance and tamper-detection tests passed. No external artifact was staged or published.
- `VERIFIED`: `desktop/PROVENYXIS.nsi` is the canonical per-user NSIS installer definition and the desktop release workflow searches only for an existing NSIS 3.x compiler. Installed NSIS 3.13 at `C:\Program Files (x86)\NSIS\makensis.exe` matched the executable extracted from the official SourceForge archive. The compiler SHA-256 is `4ec390d0f96f9728507fbc2f4e91311dd90bfc6c8ddfe2159357b3651ae151c0`; the official archive SHA-256 is `ba63dffc4410ee89193e1cb5a41989991bd77c61068da17e3156d136b7b0b3d8`. A fresh unsigned installer compiled successfully and passed disposable installation, native acceptance, uninstallation and sentinel preservation.
- `VERIFIED`: Synthetic NSIS upgrade acceptance installed `0.1.0-preview.1`, upgraded it in place to `0.1.0-preview.2`, verified executable and uninstall-registration version changes, retrieved the original TXT/PDF identities without re-ingestion, preserved the workspace and external sentinel, and uninstalled cleanly. A separate controlled Inno-to-NSIS migration test also preserved the workspace and original evidence. Neither test is historical production upgrade acceptance.
- `VERIFIED`: Updater manifests and persistent trust state now bind accepted releases to an explicit commercial or zero-cost release policy. Cross-policy manifests and trust-state transitions are rejected. The focused updater suite passed 16 tests after this change.
- `VERIFIED`: Fresh source installation in a disposable virtual environment installed the project with its declared documents and desktop extras, imported the application, and served `/health` successfully. A fresh `pip-audit 2.10.1` scan found no advisory for the project package; it reported 12 advisories in development-only `pip 25.0.1`, which is not bundled in the desktop artifact and remains a tooling-maintenance warning.
- `VERIFIED`: Fresh PyInstaller build produced `dist/PROVENYXIS.exe` with SHA-256 `d7a4489013a422a26bd819760213bb68f233b952ac682de7c728dd2e63159bd0`, and persistence-aware native acceptance passed for TXT/PDF ingestion, retrieval, citations, restart without re-ingestion, sentinel preservation and graceful shutdown. The disposable portable ZIP inventory was bound to outer SHA-256 `9103b3d7705bab79749094b1b73ed1959aac7b86c921b1552f848b8973f3aeb8` and internal inventory SHA-256 `2065536d9a3fa74646831e5bd5b18624ede90aac7105694d992123150c555279`.
- `VERIFIED`: Final validation passed with 95 tests and one host-dependent skip. Ruff, Python compilation, YAML validation across six workflows, actionlint v1.7.12, diff validation and secret-pattern scanning passed. The revised macOS workflow was not dispatched; changed-bundle ARM64 execution remains pending.

## Founder UX acceptance remediation checkpoint

- `VERIFIED`: Document uploads now require explicit project and department classification. Existing project values are migrated into a persistent project registry, ordinary legacy records remain intact, and authorized classification changes preserve document, version, chunk, and content identities.
- `VERIFIED`: Document listing applies the server-side access policy, while project and department selectors are populated from authorized persistent data. Library sorting is labeled and deterministic for Name, Project, and Updated.
- `VERIFIED`: Search starts empty, reports the active scope, exposes only configured retrieval strategies, and explains unavailable semantic or reranking dependencies. Finance and Legal workflows use selected authorized records and display source-linked evidence or insufficient-evidence guidance.
- `VERIFIED`: Version History displays chronological versions with active-version state. Benchmark Lab is explicitly a read-only artifact viewer when evaluation artifacts are unavailable. About displays the actual build version and source revision alongside the Founder-approved product credit and license information.
- `VERIFIED`: Disposable host acceptance passed with browser coverage for overview, navigation, retrieval, Finance, Legal, Benchmark, and System Health, including desktop and mobile screenshots. The release candidate staging directory remained outside the repository and public distribution remains disabled.
- `BLOCKED_EXTERNAL`: Connected production identity, native release-candidate distribution, and any benchmark execution requiring unavailable external model services remain outside this remediation. No AEGIS source was changed.

## Founder application control acceptance checkpoint

## Packaged startup dependency isolation checkpoint

- `VERIFIED`: The Founder-reported diagnostic.6 startup failure was reproduced at the source boundary: `src/provenyxis/api.py` imported the excluded `route_home_diagnostics` module and registered a Route Home endpoint. The standard API no longer imports or registers that module, and the existing Route Home research files remain preserved but excluded.
- `VERIFIED`: An isolated PROVENYXIS-only snapshot physically absent the Route Home research passed API import, application initialization, `126` repository regression tests with one host-dependent skip, Ruff, non-writing Python compilation and JavaScript syntax validation. The snapshot packaged module inventory contains no Route Home module or route.
- `VERIFIED`: Diagnostic.7 was built from the isolated snapshot with PyInstaller 6.22.3. The executable is `306360971` bytes with SHA-256 `E58932D896596134768659E00D7E4B94208D7726B568137B4B05DEB267242C6E`. Its ordinary launcher path became healthy at `/health`, returned the diagnostic.7 build identity, served the reviewed UI, and the bounded smoke path exited naturally with code 0 and no remaining process.
- `VERIFIED`: Packaged browser acceptance was bound to diagnostic.7 PID `37620` and its loopback port. Contextual onboarding, import, retrieval, Finance, Legal with two versions, Benchmark empty state, workspace settings, project-control absence and About motion passed. No Route Home UI or endpoint was exposed.
- `IMPLEMENTED_NOT_EXECUTED`: Native GUI visual acceptance remains separate. The executable's backend and ordinary launcher initialization are verified, but interactive window behavior and native window close were not independently exercised in this headless environment.

- `VERIFIED`: `src/provenyxis/workspaces.py` provides an idempotent local workspace registry with stable opaque identifiers, legacy single-workspace migration, validated names, atomic registry writes, active and primary state, duplicate protection, and confirmation-gated deletion constrained to managed paths.
- `VERIFIED`: Workspace API endpoints support listing, creation, rename, activation, primary designation, and permanent deletion. Activation replaces the live store with the selected workspace database, preventing ordinary cross-workspace document queries from using the previous store.
- `VERIFIED`: The System view exposes workspace controls and the sidebar identifies the active workspace. Destructive deletion requires typing the exact workspace name, refuses deletion of the final workspace, selects a safe replacement, and does not remove original external source documents.
- `VERIFIED`: First-launch onboarding is an application-level browser experience with Continue, Back, Skip, Finish, Escape, replay from Settings, reduced-motion-compatible styling, and local completion persistence. The browser harness explicitly skips it for disposable regression runs.
- `VERIFIED`: Focused lifecycle tests passed and disposable host acceptance passed after these controls were added. Native desktop workspace switching and native startup splash timing remain separate manual acceptance items.
- `IMPLEMENTED_NOT_EXECUTED`: Native earliest-boot splash feedback and cold versus warm startup timing were not changed in this pass. The current launcher records startup diagnostics and waits for backend readiness before opening the native window, but no native graphical splash evidence is claimed.

## Real-data and format integration checkpoint

- `VERIFIED`: Local extraction now declares TXT, Markdown, CSV, PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, PNG, JPG, JPEG, TIFF, BMP, WEBP, RTF, ODT, ODS and ODP. DOCX and OpenDocument content use structured XML extraction. Legacy Office files use an installed LibreOffice headless conversion boundary with actionable failures.
- `VERIFIED`: Multi-file selection imports each selected file sequentially, disables duplicate submission, reports current file progress, preserves per-file failures, and refreshes the active workspace after completion.
- `VERIFIED`: Format mechanics passed focused tests. The supplied public-record corpus was not found in Downloads or the project area, so NASA corpus ingestion, OCR results and real-data financial acceptance remain blocked pending its exact path.
- `VERIFIED`: Diagnostic.9 was built from the final isolated snapshot with PyInstaller 6.22.3. It is `306367581` bytes with SHA-256 `447BB4FA795D6011F6A5637FDF2474EB0A2EA9FB07E33CD086C76D92756386FE`, embeds version `0.1.0-ux-diagnostic.9`, passed standalone smoke startup and packaged browser acceptance, and contains no Route Home modules.

## Real public-record corpus acceptance checkpoint

- `VERIFIED`: `D:\Download$\PROVENYXIS_Public_Records_Corpus.zip` passed ZIP integrity testing (`zipfile.testzip() = None`) with archive SHA-256 `35660ebbbd424728e4d281b869d8b3a7c4c107b45209ac23a17f6a4744913802`. The 11 current-format import files were extracted into disposable external storage; the guide and checksum were excluded, and the three legacy Office files were tested separately.
- `VERIFIED`: Current-format extraction passed for DOCX, XLSX, TXT, searchable PDF, PPTX, CSV, JPEG, scanned PDF and PNG. Extraction methods were `native-docx`, `native-xlsx`, `native`, `native-pdf`, `native-pptx`, `ocr-image`, and `ocr-pdf`. OCR confidence was 90.21 for the emergency JPEG, 93.77 for the STEM PNG, and 93.40 for the scanned PDF. The OCR output recovered the $450,000,000 emergency designation, $58,000,000 National Space Grant allocation, and $3,907,600,000 Science proposal.
- `VERIFIED`: Legacy `.doc`, `.xls`, and `.ppt` extraction passed separately through LibreOffice 26.8.0.3. `.doc` used text export, `.xls` used CSV export, and `.ppt` used PPTX conversion followed by native slide extraction. The Windows console launcher is used so conversion completion and failures are observable.
- `VERIFIED`: Real ingestion persisted 9 logical documents, 9 active evidence chunks and 10 processing jobs in the isolated workspace. BM25, deterministic dense and hybrid retrieval returned source-linked document, version, chunk and extraction-method citations. Targeted retrieval linked the budget totals to `NASA_FY2026_Budget_Briefing.pptx`, emergency funding to `NASA_Exploration_Emergency.jpg`, STEM funding to `NASA_STEM_Appropriations.png`, and the Science proposal to `NASA_Science_Proposal_Scanned.pdf`.
- `VERIFIED`: Finance now recognizes the supplied budget-authority comparison and calculated FY 2025 enacted `24,838.3M`, FY 2026 requested `18,809.1M`, decrease `6,029.2M`, and `24.3%`. The result remains explicitly marked as budget authority, not actual expenditure, and human review remains required. The corpus contains no evidence of actual FY 2026 spending.
- `VERIFIED`: The two appropriations DOCX files were stored as two versions of one logical research document. Deterministic comparison returned one added and one removed change and explicitly classifies the result as legislative research revision comparison, not executed contract analysis. Workspace A and Workspace B isolated their documents; primary deletion was rejected and non-primary deletion succeeded.
- `VERIFIED`: Intended-source validation after the real-data, model and Pillow mitigation corrections passed `130` tests with `1` skip, Ruff, compilation, JavaScript syntax, secret scan and diff validation. The semantic and cross-encoder models loaded offline from the external pinned cache. BM25, semantic, hybrid and rerank retrieval all returned source-linked citations against the real corpus. Diagnostic.12 remains preserved as the pre-mitigation artifact. Diagnostic.13 packaged standalone, mode-I TIFF rejection, browser, and reranking acceptance passed. Diagnostic.13 is `306373000` bytes with SHA-256 `3FC8D8D38CF909C270A13EF63B488D2EAE45AB338E02834130C67F01D8CE1D36`, version `0.1.0-ux-diagnostic.13`, unsigned, and exited cleanly. No Route Home module names were present in its archive.
- `VERIFIED`: The canonical model identifier is `cross-encoder/ms-marco-MiniLM-L6-v2`, pinned to Hugging Face revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`. The model card identifies Apache-2.0 licensing. Local `model.safetensors` SHA-256 is `821D1AA69520101D6E0737F78A042AE25B19E5CB9160701909D10434F4AEB0AE`. The model is stored outside Git under the external PROVENYXIS model directory.
- `IMPLEMENTED_NOT_EXECUTED`: `pip-audit 2.10.1` reports Pillow `13.0.0` affected by CVE-2026-137940. The official advisory lists no patched version. Application reachability review found no ImageMath invocation. A narrow mode-I TIFF rejection was added at the OCR boundary and covered by regression testing. Residual dependency risk remains until an upstream Pillow fix is available.
- `VERIFIED`: The final UX consolidation source gate passed 133 PROVENYXIS tests with 1 documented skip, Ruff, compilation, JavaScript syntax, secret scan, and diff validation. The visible navigation is Overview, Documents, Search, Analysis, Settings, and Help & About. Legacy evidence, processing, comparison, benchmark, and version functions remain contextual rather than primary destinations. Diagnostic.15 was packaged from source revision `80939e59992b897777672722514915a50535c46a`, reported version `0.1.0-ux-diagnostic.15`, and passed standalone packaged acceptance plus process-bound browser acceptance. The artifact is unsigned and private.
- Final targeted product corrections remain uncommitted pending Founder review. The reviewed source now applies the blue and orange product palette, refined onboarding spotlight, automatic document processing activity, lifecycle-managed departments, and validated `.pvp` workspace snapshots with source-byte preservation and archive integrity checks. Diagnostic.20 was built privately from this dirty source snapshot and passed packaged browser, accessibility, theme, standalone readiness, offline model discovery, and served-asset hash checks. The full intended regression remains open because one historical updater fixture is expired as of the current date.
