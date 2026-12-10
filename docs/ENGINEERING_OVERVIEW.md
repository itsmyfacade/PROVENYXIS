# PROVENYXIS Engineering Overview

## Three-sentence introduction
PROVENYXIS is an independent document-intelligence engine that preserves source provenance from ingestion through retrieval. It combines versioned document metadata, deterministic extraction, BM25, local dense vectors and reciprocal-rank fusion behind a typed API. It complements AEGIS by supplying ranked evidence while AEGIS owns investigation reasoning and final evidence verification.

## Product demonstration
1. Start PROVENYXIS with `python -m uvicorn src.provenyxis.api:app --host 127.0.0.1 --port 8100`.
2. Open `http://127.0.0.1:8100/ui` and show Overview and Document Library.
3. Run `python scripts/run_investigation.py --mode provenyxis --question "What evidence explains the budget variance?"`.
4. Compare `bm25`, `dense` and `hybrid` in Retrieval Lab; describe scores as ranking signals, not probabilities.
5. Run `python scripts/run_investigation.py --mode connected --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001`.
6. Explain the five-node trace and the returned stable chunk/document/version/source fields.

## Honest boundary
The CPU-safe core does not claim OCR quality, production authentication, durable queues, Qdrant, cross-encoder reranking or live LLM generation unless those dependencies are present and the corresponding validation command succeeds. The connected demonstration preserves AEGIS evidence validation; it does not silently fall back to local evidence when PROVENYXIS is unavailable.
