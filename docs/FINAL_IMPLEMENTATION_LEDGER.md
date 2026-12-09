# PROVENYXIS Final Implementation Ledger

Canonical ledger for Final Implementation Phase, Execution 01 of 05. Statuses are evidence-based and distinguish local validation, public deployment validation, CI execution, and external blockers.

| ID | Scope | Requirement | Implementation | Status | Acceptance command / evidence | Remaining action |
|---|---|---|---|---|---|---|
| FND-01 | 01 | Preserve source history and authorized remote | Git `main`, `origin` | VERIFIED | `git ls-remote origin refs/heads/main` → `4b3cd5b1567aa49730d800b197b85996d1346469` | None |
| FND-02 | 01 | Python regression and lint | `pyproject.toml`, `tests/` | VERIFIED | `.venv\\Scripts\\python.exe -m pytest -q` → 31 passed; Ruff passed | Recheck in CI |
| FND-03 | 01 | Browser dependency declared and installed reproducibly | `pyproject.toml` `[project.optional-dependencies].browser`, `.github/workflows/ci.yml` | IMPLEMENTED_UNVERIFIED | Failed run `48261133828`, browser job `148155030150`: `No module named playwright`; corrected install now includes `.[dev,documents,browser]` | Push and inspect corrected workflow |
| FND-04 | 01 | Browser/theme/security CI execution | `.github/workflows/ci.yml` | IMPLEMENTED_UNVERIFIED | Browser job runs isolated API plus browser, theme, and security scripts; prior run skipped these after dependency failure | Requires new GitHub Actions run |
| FND-05 | 01 | Safe deployment identity | `src/atlas/api.py`, `frontend/app.js`, `tests/test_api.py` | IMPLEMENTED_UNVERIFIED | Local API test passes; `/build-info` fields are non-sensitive | Verify public response after Render deploy |
| FND-06 | 01 | Master completion ledger | `docs/FINAL_IMPLEMENTATION_LEDGER.md` | VERIFIED | This ledger | Update after each execution |
| PUB-01 | 01 | Public service health/readiness | Render service | VERIFIED | Public `/health`, `/readiness` return 200 | Continue revision verification |
| PUB-02 | 01 | Public frontend security correction | `frontend/app.js`, `scripts/security_acceptance.py` | VERIFIED | Public Playwright adversarial test passed; no injected element executed | None for current revision |
| PUB-03 | 01 | Public service runs latest source commit | Render configuration | PARTIAL | Public app reflects `3f6e262`; `/build-info` is 404 for `4b3cd5b` | Render deploy synchronization |
| SEC-01 | 01 | Dynamic text rendered safely | `frontend/app.js` | VERIFIED | Source scan plus adversarial browser acceptance | Expand upload/path traversal tests |
| SEC-02 | 01 | Public uploads denied | `src/atlas/api.py` | VERIFIED | Existing hosted behavior and browser/API checks | None |
| DESK-01 | 01 | Desktop dependency declaration | `pyproject.toml` desktop extra | VERIFIED | `pyinstaller` and `pywebview` declared | Local install/build |
| DESK-02 | 01 | Packaged Windows smoke | `desktop/PROVENYXIS.spec`, `desktop/launcher.py` | IMPLEMENTED_UNVERIFIED | Existing launcher regression passed; local PyInstaller was initially unavailable | Install desktop extra and build |
| DESK-03 | 01 | Native Windows GUI acceptance | Desktop runtime | IMPLEMENTED_UNVERIFIED | Not executable in managed headless session | Host GUI acceptance |
| MAC-01 | 01 | macOS build | `.github/workflows/desktop-release.yml` | BLOCKED_EXTERNAL | Prior macOS job cancelled before steps; connector log access unavailable | Restore Actions authorization and inspect cancellation |
| DOCKER-01 | 01 | Docker runtime | `Dockerfile`, `docker-compose.yml` | IMPLEMENTED_UNVERIFIED | Runtime not yet executed in this execution | Check daemon and run isolated compose |
| CLEAN-01 | 01 | Clean-checkout reproducibility | README/setup/config | NOT_STARTED | No clean checkout executed in this execution | Clone and run documented setup |
| LIC-01 | 01 | Dependency/SBOM/license inventory | `scripts/generate_python_sbom.py`, docs | PARTIAL | SBOM tooling exists; full distribution review incomplete | Complete notices and model/OCR review |
| RES-01 | 02 | Corrected six-strategy research | `scripts/run_corrected_benchmark.py`, research artifacts | PARTIAL | Historical deterministic and pretrained artifacts preserved | Execute corrected pretrained/specialized runs |
| FIN-01 | 02 | Source-grounded Finance | `src/atlas/api.py`, frontend Finance | PARTIAL | Deterministic variance demo exists | Implement document-derived reconciliation |
| LEG-01 | 02 | Source-grounded Legal | `src/atlas/api.py`, frontend Legal | PARTIAL | Deterministic text diff demo exists | Add version/source-backed workflow |
| UX-01 | 03 | Eleven-view workbench | `frontend/index.html`, `frontend/app.js` | VERIFIED | Local/public browser acceptance passed | Continue functional depth |
| UX-02 | 03 | Theme persistence and responsive shell | `scripts/theme_acceptance.py`, CSS | VERIFIED | Theme acceptance passed with screenshots | Add system appearance-change coverage |
| REL-01 | 04 | Windows release artifact | `.github/workflows/desktop-release.yml` | IMPLEMENTED_UNVERIFIED | Historical preview.12 exists; new build not yet produced | Run corrected tagged workflow |
| REL-02 | 04 | Installer | Desktop release tooling | NOT_STARTED | No installer artifact | Select/install maintained installer tooling |
| REL-03 | 04 | Public release synchronization | Render/GitHub | PARTIAL | Git push succeeded; Render latest build identity pending | Reauthorize Render/GitHub connector or use dashboard |
| AUD-01 | 05 | Independent final audit | This ledger and acceptance artifacts | NOT_STARTED | Execution 01 only | Execute after remaining scopes |

## Execution 01 checkpoint

- Current local and remote source revision: `4b3cd5b1567aa49730d800b197b85996d1346469`.
- Verified local regression: 31 passed.
- Verified public browser/theme/security acceptance against deployed revision `3f6e262`.
- CI browser failure root cause: the workflow installed `.[dev,documents]` while Playwright was declared separately in the `browser` extra; GitHub log showed `/opt/.../python: No module named playwright`.
- Current external blockers: GitHub/Render connector OAuth token revoked; macOS cancellation reason unavailable through the connector; native GUI and Docker runtime still require host execution.
