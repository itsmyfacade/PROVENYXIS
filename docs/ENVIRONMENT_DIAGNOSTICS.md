# PROVENYXIS environment diagnostics

## Host and runtime

- Target: `D:\Desktop\Artificial Intelligence\Projects\PROVENYXIS`
- Canonical validation runtime: isolated Python 3.12.10 environment.
- Python 3.14 is installed but is not used for PROVENYXIS validation.
- The Python launcher reports no registered installations; absolute interpreter paths are required.

## Git

The target `.git/config` declares `core.bare=false`, `HEAD` points to an unborn
`master` branch, and `.git/index` is absent. `git rev-parse` reports a work tree,
but `git status --short` fails with `this operation must be run in a work tree`.
A fresh no-commit control repository behaves normally. No metadata repair was attempted.

## OCR

- `pytesseract` binding: installed.
- `tesseract.exe`: available at `C:\Program Files\Tesseract-OCR\tesseract.exe` but not on PATH.
- `winget`: unavailable in the managed shell; no installation was performed by PROVENYXIS.
- Actual OCR is verified through PNG, JPEG, rotated, noisy, scanned-PDF and mixed-PDF tests.

PROVENYXIS now discovers the standard Windows installation or accepts
`PROVENYXIS_TESSERACT_CMD`. Verify with `& 'C:\Path\To\tesseract.exe' --version`.

## Semantic model

The isolated runtime loaded `sentence-transformers/all-MiniLM-L6-v2`, produced
384-dimensional normalized embeddings, and completed a paraphrase similarity check.
With `HF_HOME` pointed at the PROVENYXIS `.local\models\hf-cache`, it also loaded
`cross-encoder/ms-marco-MiniLM-L6-v2` and returned higher scores for relevant
than unrelated passages. The cache location must be configured explicitly.

Development-only diagnostics, model assets, acceptance evidence, disposable
workspaces, private release staging, logs, and migration manifests are kept
under the ignored repository-local `.local` directory. Installed applications
must continue to use their explicit user-data workspace configuration rather
than writing into the installation directory.

## Docker

Compose configuration is available, but Docker engine access fails on
`npipe:////./pipe/dockerDesktopLinuxEngine` with permission denied. No runtime
success is claimed.
