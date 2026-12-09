from __future__ import annotations

from dataclasses import dataclass

from .model_config import local_model_path


@dataclass
class SemanticEmbedder:
    """Optional Sentence Transformer provider; never silently falls back."""

    model_id: str = "sentence-transformers/all-MiniLM-L6-v2"

    def __post_init__(self):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "semantic retrieval requires the optional semantic extra"
            ) from exc
        model_path = local_model_path(self.model_id)
        self.model = SentenceTransformer(str(model_path or self.model_id), local_files_only=model_path is not None)
        dimension_method = getattr(self.model, "get_embedding_dimension", None)
        self.dimension = int(dimension_method() if dimension_method else self.model.get_sentence_embedding_dimension())

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vectors.tolist()
