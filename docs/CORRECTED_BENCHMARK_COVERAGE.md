# Corrected benchmark coverage

This report records the verified coverage of
`data/runtime/corrected-deterministic-2000.json`. It is separate from the
historical pretrained artifact and does not replace it.

## Artifact

- Dataset: `synthetic-provenyxis-enterprise-corrected-v2`
- Artifact: `data/runtime/corrected-deterministic-2000.json`
- SHA-256: `bfdbf3f0f060d3729e639343498d930d8be388e292bbfa9938fad06022e942ad`
- Selected cases: 2,000 (`CASE-00000` through `CASE-01999`)
- Eligible answerable non-OCR cases: 1,800
- OCR-labelled cases: 200, blocked by the deterministic runner
- Completed deterministic evaluations: 5,400
- Failed evaluations: 0
- Elapsed benchmark time: 78.415 seconds

## Selection rule

The runner applies `cases[:max_cases]` in manifest order. With
`--max-cases 2000`, the artifact contains:

| Partition | Selected | Excluded |
|---|---:|---:|
| Development | 1,500 | 0 |
| Validation | 500 | 0 |
| Held-out | 0 | 500 |

The selected set contains 500 direct-evidence, 350 semantic-paraphrase, 350
cross-document, 300 financial-calculation, 250 version-temporal, 200
OCR-dependent, and 50 conflicting-evidence cases. The excluded held-out set
contains 100 conflicting-evidence, 150 insufficient-evidence, 150
authorization, and 100 adversarial cases.

Across the full 2,500-case corrected manifest there are 150 zero-target,
1,300 single-target, and 1,050 two-target cases. The selected artifact contains
1,050 single-target and 950 two-target cases; it contains no zero-target cases.

Consequently, this artifact is not a complete corrected enterprise acceptance
run. It does not evaluate the held-out partition, specialized authorization or
insufficient-evidence behavior, and its OCR cases were reported as blocked.

## Strategy results

| Strategy | Completed | Recall@5 | Precision@5 | Hit@5 | MRR | nDCG@5 |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 1,800 | 0.7175 | 0.195111 | 0.973333 | 0.459454 | 0.467578 |
| Deterministic dense | 1,800 | 0.128889 | 0.035778 | 0.178333 | 0.096722 | 0.091854 |
| Deterministic hybrid | 1,800 | 0.515556 | 0.141778 | 0.705556 | 0.378639 | 0.364931 |

These are corrected deterministic results for the selected development and
validation cases only. They must not be combined with the historical
single-target pretrained artifact as if they were one experiment.

## Evidence lineage boundary

The corrected case identifiers resolve against
`data/runtime/enterprise-pretrained.sqlite3`. They do not resolve against the
document identity namespace in `data/runtime/multiformat-v2.sqlite3`. The
latter must not be described as the evidence source for this artifact without
an explicit, independently verified lineage mapping.

## Reproduction

The verified command was:

```powershell
Set-Location "D:\Desktop\Artificial Intelligence\Projects\PROVENYXIS"
& .\.venv\Scripts\python.exe .\scripts\run_corrected_benchmark.py `
  --mode all `
  --max-cases 2000 `
  --database data\runtime\enterprise-pretrained.sqlite3 `
  --output data\runtime\corrected-deterministic-2000.json `
  --checkpoint-every 50
```

