# Benchmark results

The checked-in runner uses deterministic synthetic fixtures and is not a production accuracy claim.

The current smoke benchmark contains one finance case and reports hybrid retrieval metrics from the actual SQLite index. Run it with:

```powershell
.venv\Scripts\python.exe scripts\generate_fixtures.py
.venv\Scripts\python.exe scripts\run_benchmark.py
```

The output is written to `data/runtime/benchmark.json`. Larger evaluation manifests are intentionally not claimed until generated with independently reviewed ground truth.

## Preserved enterprise pretrained artifact

The normal-host run produced `data/runtime/enterprise-pretrained-2000.json`.
Its SHA-256 is:

`d3f6bf28e315cdf02689ce31fd5157c529aace6aefb0974463eff8e71813c503`

It contains 2,000 completed cases over three pretrained strategies (dense,
hybrid RRF, and hybrid plus cross-encoder reranking), 1,459 public benchmark
chunks, and 377.775 seconds of recorded runtime. The artifact is preserved as
historical evidence; it has not been overwritten by the audit.

The 1,459 count is an authorization-scope count, not an ingestion-failure
count. The source manifest and benchmark database contain 1,500 active
documents: 1,459 public and 41 restricted. The benchmark explicitly selects
`active_chunks(access_policy="public")`.

The artifact uses the legacy `data/synthetic/enterprise/evaluation_cases.json`
manifest, which has one relevant document per case. That explains
`Recall@5 = Hit@5` and `Precision@5 = Recall@5 / 5` in this result. The
corrected `enterprise-corrected-v2` manifest has 150 zero-target, 1,300
single-target, and 1,050 two-target cases across development (1,500),
validation (500), and held-out (500) partitions. It is not silently substituted
into the historical artifact.

The audit is recorded at `data/runtime/enterprise-pretrained-2000-audit.json`.
The reported p50 values are component-scoped: query embedding occurs before
the dense, hybrid, and rerank timers, and reranking measures prediction over
25 fused candidates. They are therefore not equivalent end-to-end timings and
must not be used to claim that hybrid is intrinsically faster than dense.

The remaining six-strategy / 12,500-evaluation acceptance workload is not
complete. The historical artifact covers 6,000 pretrained strategy evaluations;
lexical, deterministic baselines, OCR, authorization, and insufficiency
evaluations require separate compatible execution and artifacts.

## Corrected deterministic enterprise artifact

The Founder-run corrected deterministic artifact was inspected without rerun:
`data/runtime/corrected-deterministic-2000.json`. Its SHA-256 is
`bfdbf3f0f060d3729e639343498d930d8be388e292bbfa9938fad06022e942ad`.
It contains 2,000 manifest-prefix cases, 1,800 eligible answerable non-OCR
cases, 200 OCR-labelled cases reported as blocked, and 5,400 completed
evaluations across BM25, deterministic dense, and deterministic hybrid. The
run completed in 78.415 seconds with zero failed strategy evaluations.

The `--max-cases 2000` selection is manifest-order truncation: all 1,500
development and 500 validation cases are selected, while all 500 held-out
cases are excluded. The selected set contains no zero-target, authorization,
or insufficiency cases. Exact coverage is recorded in
`docs/CORRECTED_BENCHMARK_COVERAGE.md`; this result is not full corrected
enterprise acceptance and is not combined with the historical pretrained
artifact.

## Corrected-runner execution boundary

`scripts/run_corrected_benchmark.py` now emits stage progress, writes atomic
JSON checkpoints, records per-case metric rows while running, reports durable
failure details, supports bounded smoke runs with `--max-cases`, and can reuse
an existing database with `--database` instead of re-ingesting the corpus.

The corrected V2 target IDs are compatible with
`data/runtime/enterprise-pretrained.sqlite3` but not with
`data/runtime/multiformat-v2.sqlite3`; the latter contains a different
multiformat identity namespace. A three-case smoke against the compatible
enterprise database completed 9 deterministic strategy evaluations in 0.29
seconds. This is a smoke artifact, not an enterprise result.
# Phase 08 pretrained development experiment

The first integrated pretrained experiment ran on the 150-case development
partition using the cached MiniLM model and MS MARCO cross-encoder. It is not an
enterprise result and must not be generalized to the held-out partitions.

| Strategy | Recall@5 | Precision@5 | Hit@5 | MRR | nDCG | p50 latency |
|---|---:|---:|---:|---:|---:|---:|
| MiniLM dense | 0.9400 | 0.1880 | 0.9400 | 0.8188 | 0.8493 | 3.2 ms |
| MiniLM hybrid RRF | 0.9667 | 0.1933 | 0.9667 | 0.9363 | 0.9440 | 0.6 ms |
| MiniLM hybrid + cross-encoder | 0.9667 | 0.1933 | 0.9667 | 0.9667 | 0.9667 | 130.2 ms |

All three strategies attempted and completed 150 cases. The result shows the
reranker tradeoff in this development run: improved rank quality at higher
per-query latency. Full corrected enterprise evaluation remains pending.
