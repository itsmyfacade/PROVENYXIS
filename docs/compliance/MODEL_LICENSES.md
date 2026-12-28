# PROVENYXIS model license review

| Model | Observed use | Model-card license | Current distribution status |
|---|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` | 384-dimensional semantic embeddings | Apache-2.0 | Local cached execution verified; redistribution not approved until revision/hash and notices are recorded |
| `cross-encoder/ms-marco-MiniLM-L6-v2` | Candidate reranking | Apache-2.0 | Pinned revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`; local execution verified; external model cache; redistribution remains unapproved |

Model license does not by itself resolve base-model lineage, training-data
terms, tokenizer rights, attribution, or redistribution obligations.

Required before model-pack release: pin immutable revisions, record file hashes,
preserve model-card/license text, review base-model and dataset terms, and decide
between bundled weights, first-run download, or a user-supplied model path.
