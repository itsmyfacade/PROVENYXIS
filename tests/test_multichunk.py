from provenyxis.chunk import chunk_text


def test_long_evidence_is_split_into_stable_overlapping_chunks():
    text = " ".join(f"section-{index}" for index in range(2500))
    chunks = chunk_text(
        text,
        "doc-long",
        "doc-long-v1",
        "long-report.txt",
        "finance",
        "provenyxis-demo",
        "report",
        "public",
    )

    assert len(chunks) > 1
    assert chunks[0].text.startswith("section-0")
    assert chunks[-1].text.endswith("section-2499")
    assert chunks[0].chunk_id != chunks[1].chunk_id
