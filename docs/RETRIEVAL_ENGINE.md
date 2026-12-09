# Retrieval engine

BM25 and deterministic dense cosine retrieval run independently. Hybrid mode combines their ranked lists with reciprocal rank fusion. Every result preserves document/version/source metadata. Authorization filtering occurs in the store query before ranking.
