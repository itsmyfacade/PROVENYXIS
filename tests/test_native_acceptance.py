from __future__ import annotations

import pytest

from scripts.native_acceptance import _assert_persisted


def test_native_acceptance_rejects_missing_persistence():
    initial = [{"filename": "native-acceptance.txt", "document_id": "doc-1", "version_id": "ver-1", "chunk_id": "chunk-1", "content_hash": "hash-1"}]
    with pytest.raises(AssertionError, match="citation lineage"):
        _assert_persisted(initial, {"documents": 1}, [], {"documents": 0})


def test_native_acceptance_rejects_document_count_change():
    initial = [{"filename": "native-acceptance.txt", "document_id": "doc-1", "version_id": "ver-1", "chunk_id": "chunk-1", "content_hash": "hash-1"}]
    with pytest.raises(AssertionError, match="document count"):
        _assert_persisted(initial, {"documents": 2}, initial, {"documents": 1})
