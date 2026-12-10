from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from functools import lru_cache

from .models import RetrievalResult


@lru_cache(maxsize=100_000)
def terms(text):
    return tuple(re.findall(r"[a-z0-9]+", text.lower()))


def bm25(query, chunks, k1=1.5, b=0.75):
    if not chunks:
        return {}
    bags = [Counter(terms(c.text)) for c in chunks]
    lengths = [sum(x.values()) for x in bags]
    avg = sum(lengths) / len(lengths) or 1
    scores = {}
    for c, bag, length in zip(chunks, bags, lengths):
        score = 0.0
        for term in set(terms(query)):
            df = sum(term in other for other in bags)
            tf = bag[term]
            if not tf:
                continue
            idf = math.log(1 + (len(chunks) - df + 0.5) / (df + 0.5))
            score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / avg))
        if score:
            scores[c.chunk_id] = score
    return scores


@lru_cache(maxsize=100_000)
def vector(text, dims=96):
    v = [0.0] * dims
    for term in terms(text):
        digest = __import__("hashlib").sha256(term.encode()).digest()
        index = int.from_bytes(digest[:4], "big") % dims
        v[index] += 1.0 if digest[4] % 2 else -1.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / norm for x in v)


def dense(query, chunks, embedder=None):
    if embedder is None:
        q = vector(query)
        return {
            c.chunk_id: sum(a * b for a, b in zip(q, vector(c.text))) for c in chunks
        }
    vectors = embedder.encode([query, *(c.text for c in chunks)])
    q = vectors[0]
    return {
        c.chunk_id: sum(a * b for a, b in zip(q, vectors[index + 1]))
        for index, c in enumerate(chunks)
    }


def rrf(rankings, k=60):
    scores = defaultdict(float)
    for ranking in rankings:
        for rank, cid in enumerate(ranking, 1):
            scores[cid] += 1 / (k + rank)
    return dict(scores)


class RetrievalIndex:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.by_id = {chunk.chunk_id: chunk for chunk in self.chunks}
        self.bags = [Counter(terms(chunk.text)) for chunk in self.chunks]
        self.lengths = [sum(bag.values()) for bag in self.bags]
        self.average_length = (
            sum(self.lengths) / len(self.lengths) if self.lengths else 1
        )
        self.document_frequency = Counter(term for bag in self.bags for term in bag)
        self.vectors = {chunk.chunk_id: vector(chunk.text) for chunk in self.chunks}

    def _bm25(self, query):
        scores = {}
        for chunk, bag, length in zip(self.chunks, self.bags, self.lengths):
            score = 0.0
            for term in set(terms(query)):
                frequency = bag[term]
                if not frequency:
                    continue
                df = self.document_frequency[term]
                idf = math.log(1 + (len(self.chunks) - df + 0.5) / (df + 0.5))
                score += (
                    idf
                    * frequency
                    * 2.5
                    / (frequency + 1.5 * (0.25 + 0.75 * length / self.average_length))
                )
            if score:
                scores[chunk.chunk_id] = score
        return scores

    def search(self, query, mode="hybrid", top_k=5):
        lexical = self._bm25(query)
        lexical_rank = [
            cid
            for cid, _ in sorted(lexical.items(), key=lambda item: (-item[1], item[0]))
        ]
        if mode == "bm25":
            combined = lexical
            dense_scores = {}
            dense_rank = []
        elif mode == "dense":
            query_vector = vector(query)
            dense_scores = {
                chunk.chunk_id: sum(
                    a * b for a, b in zip(query_vector, self.vectors[chunk.chunk_id])
                )
                for chunk in self.chunks
            }
            dense_rank = [
                cid
                for cid, _ in sorted(
                    dense_scores.items(), key=lambda item: (-item[1], item[0])
                )
            ]
            combined = dense_scores
        elif mode == "hybrid":
            query_vector = vector(query)
            dense_scores = {
                chunk.chunk_id: sum(
                    a * b for a, b in zip(query_vector, self.vectors[chunk.chunk_id])
                )
                for chunk in self.chunks
            }
            dense_rank = [
                cid
                for cid, _ in sorted(
                    dense_scores.items(), key=lambda item: (-item[1], item[0])
                )
            ]
            combined = rrf([lexical_rank, dense_rank])
        else:
            raise ValueError("mode must be bm25, dense, or hybrid")
        return [
            RetrievalResult(
                self.by_id[cid],
                score,
                lexical.get(cid, 0),
                dense_scores.get(cid, 0),
                f"{mode}; lexical_rank={lexical_rank.index(cid) + 1 if cid in lexical_rank else 'n/a'}; dense_rank={dense_rank.index(cid) + 1 if cid in dense_rank else 'n/a'}",
            )
            for cid, score in sorted(
                combined.items(), key=lambda item: (-item[1], item[0])
            )[:top_k]
        ]


def search(query, chunks, mode="hybrid", top_k=5, embedder=None):
    lex = bm25(query, chunks)
    den = dense(query, chunks, embedder)
    lex_rank = [x for x, _ in sorted(lex.items(), key=lambda x: (-x[1], x[0]))]
    den_rank = [x for x, _ in sorted(den.items(), key=lambda x: (-x[1], x[0]))]
    if mode == "bm25":
        combined = lex
    elif mode == "dense":
        combined = den
    elif mode == "hybrid":
        combined = rrf([lex_rank, den_rank])
    else:
        raise ValueError("mode must be bm25, dense, or hybrid")
    by_id = {c.chunk_id: c for c in chunks}
    rows = []
    for cid, score in sorted(combined.items(), key=lambda x: (-x[1], x[0]))[:top_k]:
        rows.append(
            RetrievalResult(
                by_id[cid],
                score,
                lex.get(cid, 0),
                den.get(cid, 0),
                f"{mode}; lexical_rank={lex_rank.index(cid) + 1 if cid in lex_rank else 'n/a'}; dense_rank={den_rank.index(cid) + 1 if cid in den_rank else 'n/a'}",
            )
        )
    return rows
