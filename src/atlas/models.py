from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class SourceReference:
    document_id: str
    version_id: str
    filename: str
    page_number: int | None = None
    slide_number: int | None = None
    sheet_name: str | None = None
    cell_range: str | None = None
    extraction_method: str = "native"


@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    document_id: str
    version_id: str
    text: str
    department: str
    project: str
    document_type: str
    access_policy: str
    source: SourceReference
    content_hash: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RetrievalResult:
    chunk: EvidenceChunk
    score: float
    lexical_score: float
    dense_score: float
    rank_explanation: str

    def as_dict(self) -> dict[str, Any]:
        data = self.chunk.as_dict()
        data.update(
            {
                "score": round(self.score, 6),
                "lexical_score": round(self.lexical_score, 6),
                "dense_score": round(self.dense_score, 6),
                "rank_explanation": self.rank_explanation,
            }
        )
        return data
