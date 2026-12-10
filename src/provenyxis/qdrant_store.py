from __future__ import annotations


class QdrantVectorStore:
    """Optional local Qdrant adapter for persistent semantic vectors."""

    def __init__(
        self, path: str = "data/runtime/qdrant", collection: str = "provenyxis_chunks"
    ):
        try:
            from qdrant_client import QdrantClient
        except ImportError as exc:
            raise RuntimeError(
                "Qdrant storage requires the optional semantic extra"
            ) from exc
        self.client = QdrantClient(path=path)
        self.collection = collection

    def upsert(self, points):
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, vector, limit=5, query_filter=None):
        return self.client.query_points(
            collection_name=self.collection,
            query=vector,
            limit=limit,
            query_filter=query_filter,
        ).points
