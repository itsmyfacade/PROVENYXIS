import math

from provenyxis.evaluate import metrics


def test_metrics_support_multiple_relevant_documents():
    result = metrics(["d2"], ["d1", "d2"], 5)
    assert result["recall"] == 0.5
    assert result["precision"] == 0.2
    assert result["hit"] == 1
    assert result["mrr"] == 1.0
    assert math.isclose(result["ndcg"], 1 / (1 + 1 / math.log2(3)))


def test_metrics_exclude_cases_without_relevant_evidence():
    result = metrics(["d1"], [], 5)
    assert result == {
        "recall": None,
        "precision": None,
        "hit": None,
        "mrr": 0.0,
        "ndcg": None,
    }


def test_metrics_deduplicate_repeated_candidates():
    result = metrics(["d1", "d1", "d2"], ["d1", "d2"], 5)
    assert result["recall"] == 1.0
    assert result["precision"] == 0.4
    assert result["hit"] == 1
    assert result["mrr"] == 1.0
