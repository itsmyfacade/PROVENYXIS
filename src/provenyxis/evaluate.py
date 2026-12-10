from __future__ import annotations

import math

from .retrieval import RetrievalIndex


def metrics(ranked, relevant, k=5):
    relevant = set(relevant)
    # Retrieval results represent evidence identities.  De-duplicate candidates
    # before truncating so repeated IDs cannot inflate recall, precision, or hit.
    unique_ranked = list(dict.fromkeys(ranked))
    top = unique_ranked[:k]
    hits = sum(x in relevant for x in top)
    if not relevant:
        return {
            "recall": None,
            "precision": None,
            "hit": None,
            "mrr": 0.0,
            "ndcg": None,
        }
    rr = next((1 / i for i, x in enumerate(unique_ranked, 1) if x in relevant), 0.0)
    dcg = sum((x in relevant) / math.log2(i + 2) for i, x in enumerate(top))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    return {
        "recall": hits / len(relevant),
        "precision": hits / k,
        "hit": int(hits > 0),
        "mrr": rr,
        "ndcg": dcg / ideal if ideal else 0.0,
    }


def evaluate(cases, chunks, mode="hybrid", top_k=5):
    rows = []
    index = RetrievalIndex(chunks)
    for case in cases:
        got = [r.chunk.document_id for r in index.search(case["question"], mode, top_k)]
        row = metrics(got, case["relevant_document_ids"], top_k)
        row.update({"case_id": case["case_id"], "mode": mode})
        rows.append(row)
    return rows
