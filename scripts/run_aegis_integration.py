from __future__ import annotations

import importlib.util
from pathlib import Path

from provenyxis.client import ProvenyxisClient

AEGIS = Path(
    r"D:\Desktop\Artificial Intelligence\Projects\RAG AI Evidence-Grounded Intelligence System\AEGIS"
)


def load_evidence_record():
    path = AEGIS / "src" / "schemas.py"
    spec = importlib.util.spec_from_file_location("aegis_contracts", path)
    if not spec or not spec.loader:
        raise RuntimeError(f"unable to load AEGIS schema: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.EvidenceRecord


def main():
    evidence_record = load_evidence_record()
    response = ProvenyxisClient("http://127.0.0.1:8100").retrieve(
        "budget actual spend", top_k=3
    )
    mapped = [
        evidence_record(
            evidence_id=f"PROVENYXIS-{item['chunk_id']}",
            source_type="document",
            source_id=item["source"]["filename"],
            excerpt=item["text"],
            metadata={
                "provenyxis_chunk_id": item["chunk_id"],
                "document_id": item["document_id"],
                "version_id": item["version_id"],
            },
        )
        for item in response["results"]
    ]
    print(
        {
            "retrieved": len(response["results"]),
            "mapped": len(mapped),
            "source_type": mapped[0].source_type if mapped else None,
        }
    )


if __name__ == "__main__":
    main()
