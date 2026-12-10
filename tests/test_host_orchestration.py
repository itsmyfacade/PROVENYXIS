"""Host-orchestration regression coverage.

SPDX-License-Identifier: AGPL-3.0-only
Copyright © 2026 Oneidy Constanza-Garcia
"""

import os
import sys

from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore
from scripts.host_acceptance import run_stage, seed_legal_acceptance_fixture


def test_argument_array_preserves_spaces_and_quotes(tmp_path):
    question = 'Why did "the partner" receive HTTP 403 after deployment?'
    result = run_stage(
        "argument-boundary",
        [sys.executable, "-c", "import sys; print(sys.argv[1])", question],
        os.environ.copy(),
        tmp_path,
        tmp_path,
        10,
    )
    assert result["exit_code"] == 0
    assert question in (tmp_path / "argument-boundary.stdout.log").read_text(encoding="utf-8")


def test_legal_host_fixture_persists_two_versions(tmp_path):
    database = tmp_path / "host.sqlite3"
    store = ProvenyxisStore(database)
    first = ingest_bytes(
        store,
        "legal_contract.md",
        b"# Agreement\nRenewal date: 2030-06-30. Notice period: 60 days.\n",
        "legal",
        "northstar",
        "host-fixture",
        "public",
        "host-legal",
    )
    document_id = seed_legal_acceptance_fixture(database)
    versions = store.list_versions(document_id)
    assert document_id == first["document_id"]
    assert len(versions) == 2
    assert any("Audit clause added" in chunk["text"] for chunk in store.document_chunks(document_id, "public"))
