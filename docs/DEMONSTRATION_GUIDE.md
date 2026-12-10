# PROVENYXIS / AEGIS product demonstration guide

This is an independent synthetic product demonstration using fictional enterprise data.

## Start

From the PROVENYXIS root, use the project virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
$env:PROVENYXIS_DB_PATH = "data/runtime/provenyxis.sqlite3"
python -m uvicorn src.provenyxis.api:app --host 127.0.0.1 --port 8100
```

In a second terminal:

```powershell
python scripts/run_investigation.py --mode provenyxis --question "What evidence explains the budget variance?"
python scripts/run_investigation.py --mode connected --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001
```

For standalone AEGIS, run the same connected command without `--url` only after the disposable AEGIS environment is available. The command reports the five node names, evidence count, citations and final status.

## Demonstration sequence

1. Open `http://127.0.0.1:8100/ui` and show Overview and Document Library.
2. Run the PROVENYXIS retrieval command with `--mode provenyxis`; point out stable chunk, document, version and filename provenance.
3. Open Retrieval Lab and compare BM25, dense and hybrid. Treat scores as ranking signals, not probabilities.
4. Run the connected command and show `supervisor`, `document_research`, `operations_analysis`, `investigation_synthesis`, and `evidence_verification` in the returned trace.
5. Run a deliberately insufficient query and show `insufficient_evidence`; do not force a conclusion.

## Verified boundaries

The deterministic local provider is offline-safe. Hosted LLM generation, pretrained reranking, OCR quality, Docker runtime and remote CI are not implied by this runbook unless their commands are executed successfully in the current environment.
