from __future__ import annotations

from dataclasses import dataclass

from .model_config import local_model_path
from .models import RetrievalResult


@dataclass
class CrossEncoderReranker:
    model_id: str = "cross-encoder/ms-marco-MiniLM-L6-v2"
    local_files_only: bool = False

    def __post_init__(self):
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as exc:
            raise RuntimeError("cross-encoder reranking requires the semantic extra") from exc
        model_path = local_model_path(self.model_id) if self.local_files_only else None
        kwargs = {"local_files_only": True} if self.local_files_only and model_path is None else {}
        self.model = CrossEncoder(str(model_path or self.model_id), **kwargs)

    def rerank(self, query: str, candidates: list[RetrievalResult]) -> list[RetrievalResult]:
        if not candidates:
            return []
        scores = self.model.predict([[query, result.chunk.text] for result in candidates])
        ranked = sorted(zip(candidates, scores), key=lambda item: (-float(item[1]), item[0].chunk.chunk_id))
        return [
            RetrievalResult(
                result.chunk,
                float(score),
                result.lexical_score,
                result.dense_score,
                result.rank_explanation + "; cross_encoder_reranked",
            )
            for result, score in ranked
        ]
