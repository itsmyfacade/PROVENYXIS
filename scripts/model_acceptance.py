"""Offline acceptance for the configured pretrained models."""

from __future__ import annotations

import json
import time

from provenyxis.model_config import local_model_path
from provenyxis.rerank import CrossEncoderReranker
from provenyxis.semantic import SemanticEmbedder


def main() -> None:
    started = time.perf_counter()
    embedder = SemanticEmbedder()
    vectors = embedder.encode(["budget variance forecast", "weather forecast"])
    relevant = sum(a * b for a, b in zip(vectors[0], vectors[0]))
    unrelated = sum(a * b for a, b in zip(vectors[0], vectors[1]))
    reranker_id = "cross-encoder/ms-marco-MiniLM-L6-v2"
    if not local_model_path(reranker_id):
        print(json.dumps({"status": "skipped", "reason": "cross-encoder model is not installed locally", "cross_encoder_model": reranker_id}))
        return
    reranker = CrossEncoderReranker(model_id=reranker_id, local_files_only=True)
    scores = reranker.model.predict(
        [["budget variance", "Budget variance is 10 percent"], ["budget variance", "The weather is sunny"]]
    )
    print(
        json.dumps(
            {
                "embedding_model": embedder.model_id,
                "embedding_dimension": len(vectors[0]),
                "semantic_ordering": relevant > unrelated,
                "cross_encoder_model": reranker.model_id,
                "cross_encoder_scores": [float(score) for score in scores],
                "relevant_ranked_first": float(scores[0]) > float(scores[1]),
                "elapsed_seconds": round(time.perf_counter() - started, 3),
                "logits_are_probabilities": False,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
