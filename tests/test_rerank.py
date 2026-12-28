import pytest

from provenyxis.model_config import local_model_path
from provenyxis.rerank import CrossEncoderReranker


def test_cross_encoder_reranks_real_pairs():
    if not local_model_path("cross-encoder/ms-marco-MiniLM-L6-v2"):
        pytest.skip("offline cross-encoder assets are not present in this clean checkout")
    reranker = CrossEncoderReranker(local_files_only=True)
    assert float(reranker.model.predict([["budget variance", "Budget variance is 10 percent"]])[0]) > float(
        reranker.model.predict([["budget variance", "The weather is sunny"]])[0]
    )
