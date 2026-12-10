# Contributing to PROVENYXIS

PROVENYXIS is an independent document-intelligence and evidence-retrieval project. Contributions must preserve source provenance, authorization boundaries, reproducibility and the distinction between verified behavior and planned capability.

The proposed project license is AGPL-3.0-only, but it is not effective until
copyright ownership and publication authority are confirmed and the official
license text is added. Contributions must not include third-party code or
assets whose terms are incompatible with the eventual project license. No
contributor license agreement is currently requested; contributors must have
the right to submit their changes and should retain relevant attribution.

## Before opening a change

1. Create an isolated Python 3.12+ environment.
2. Install the relevant declared extras, for example `.[dev,documents]`.
3. Do not commit credentials, `.env` files, runtime databases, personal documents, model caches, generated binaries or disposable checkouts.
4. For extractors and retrieval changes, add an independent fixture and preserve native/OCR/inferred metadata distinctions.

## Required checks

```powershell
.\.venv\Scripts\python.exe -m ruff check src tests scripts
.\.venv\Scripts\python.exe -m compileall -q src
.\.venv\Scripts\python.exe -m pytest -q
git diff --check
```

Run browser, security, theme, accessibility, Docker or packaging checks when the change affects those surfaces. Do not replace a required runtime, browser, installer or native-platform check with a unit-test-only claim.

## Research and data rules

- Never tune or relabel held-out evaluation data.
- Preserve historical artifacts and their hashes.
- Do not commit `data/runtime`, private workspaces, model weights or source documents.
- Report synthetic/example data accurately and do not present retrieval metrics as answer accuracy.

## Pull requests

Describe the behavior changed, commands executed, artifacts inspected, platform scope and any remaining limitation. If a check could not run, state why and use `IMPLEMENTED_UNVERIFIED`, `PARTIAL` or `BLOCKED_EXTERNAL` in the acceptance ledger as appropriate.
