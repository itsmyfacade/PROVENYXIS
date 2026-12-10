# Final acceptance matrix

This matrix records evidence from the current sprint. `VERIFIED` means the command or inspection actually ran in this environment.

| ID | Requirement | Implementation / evidence | Result |
|---|---|---|---|
| A01 | Correct path-with-spaces subprocess handling | `scripts/host_acceptance.py` uses `subprocess.run`/`Popen` argument arrays; `tests/test_host_orchestration.py` | VERIFIED; normal-host orchestration passed |
| A02 | Model cache resolution | `src/provenyxis/model_config.py`, `src/provenyxis/semantic.py`, `src/provenyxis/rerank.py` | VERIFIED |
| A03 | Offline MiniLM inference | `scripts/model_acceptance.py` | VERIFIED; 384 dimensions |
| A04 | Offline cross-encoder inference | `scripts/model_acceptance.py`, `tests/test_rerank.py` | VERIFIED; relevant score ranked first |
| A05 | Regression suite | `pytest -q -rs` | VERIFIED; 24 passed, 0 skipped; managed pytest cache warning only |
| A06 | Ruff and AST checks | `ruff check .`, AST script | VERIFIED |
| A07 | Connected AEGIS answerable case | `_disposable-aegis`, host acceptance package | VERIFIED; renamed runner and host run proved the unique source fact reached the five-node graph and final answer with a canonical PROVENYXIS citation |
| A08 | Connected insufficient-evidence case | `scripts/host_acceptance.py` | VERIFIED; renamed runner returned `insufficient_evidence` with five-node trace |
| A09 | Citation resolution | `_disposable-aegis/src/evidence.py` | VERIFIED; host run validated exact PROVENYXIS citation membership and lowercase-hex chunk identifier handling |
| A10 | Eleven workbench views | `frontend/index.html`, `src/provenyxis/api.py`, `src/provenyxis/store.py` | VERIFIED for current API-backed controls; consolidated host browser stage exercised all eleven views |
| A11 | Browser desktop/mobile acceptance | `scripts/browser_acceptance.py` | VERIFIED; consolidated host run passed desktop/mobile, navigation, retrieval, Finance, Legal, Benchmark and System Health with zero console errors |
| A12 | Source-grounded Finance | `src/provenyxis/api.py` | PARTIAL; deterministic arithmetic exists, source validation remains incomplete |
| A13 | Source-grounded Legal | `src/provenyxis/api.py` | PARTIAL; text diff exists, source/version validation remains incomplete |
| A14 | Enterprise research | benchmark scripts and runtime artifacts | IMPLEMENTED_UNVERIFIED at requested scale |
| A15 | Security and authorization | `src/provenyxis/auth.py`, retrieval filters, tests | VERIFIED for current local policy tests; production identity remains limited |
| A16 | Durable processing | `src/provenyxis/worker.py`, staged activation tests | VERIFIED for existing regression coverage; full restart acceptance pending |
| A17 | CI configuration | `.github/workflows/ci.yml`, `.github/workflows/release-quality.yml` | IMPLEMENTED_UNVERIFIED; no remote workflow run |
| A18 | Git release | host Git repository | BLOCKED_EXTERNAL in this session; no remote configured and managed checkout cannot run status |
| A19 | Desktop distribution | no accepted installer artifact | NOT_STARTED |
| A20 | Docker runtime | configuration exists | IMPLEMENTED_UNVERIFIED; runtime not executed here |
| A21 | SBOM and licensing | `scripts/generate_python_sbom.py`, runtime inventory | IMPLEMENTED_UNVERIFIED; inventory is not legal clearance |
| A22 | Public deployment | intentionally not performed | NOT_STARTED |

## Counts

- VERIFIED: 12
- IMPLEMENTED_UNVERIFIED: 6
- PARTIAL: 1
- BLOCKED_EXTERNAL: 1
- NOT_STARTED: 2
- FAILED: 0

The counts intentionally do not treat prepared host scripts, configured workflows or historical artifacts as executed acceptance.
