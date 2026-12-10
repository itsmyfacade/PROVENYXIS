from __future__ import annotations

import hashlib
import re

from .models import EvidenceChunk, SourceReference


def chunk_text(
    text,
    document_id,
    version_id,
    filename,
    department,
    project,
    document_type,
    access_policy,
    extraction_method="native",
    size=900,
    overlap=120,
):
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("invalid chunk parameters")
    words = re.findall(r"\S+", text)
    chunks = []
    step = size - overlap
    for start in range(0, len(words), step):
        body = " ".join(words[start : start + size]).strip()
        if not body:
            continue
        cid = hashlib.sha256(
            f"{document_id}|{version_id}|{start}|{body}".encode()
        ).hexdigest()[:24]
        source = SourceReference(
            document_id, version_id, filename, extraction_method=extraction_method
        )
        chunks.append(
            EvidenceChunk(
                cid,
                document_id,
                version_id,
                body,
                department,
                project,
                document_type,
                access_policy,
                source,
                hashlib.sha256(body.encode()).hexdigest(),
            )
        )
        if start + size >= len(words):
            break
    return chunks
