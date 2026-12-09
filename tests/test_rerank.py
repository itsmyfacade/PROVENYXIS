from atlas.model_config import model_cache_root
from atlas.rerank import CrossEncoderReranker


def test_cross_encoder_reranks_real_pairs():
    assert model_cache_root().exists(), "ATLAS model cache is required for model-enabled acceptance"
    reranker = CrossEncoderReranker(local_files_only=True)
    assert float(reranker.model.predict([["budget variance", "Budget variance is 10 percent"]])[0]) > float(
        reranker.model.predict([["budget variance", "The weather is sunny"]])[0]
    )
