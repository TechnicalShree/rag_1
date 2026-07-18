"""Cross-encoder re-ranking of retrieved chunks."""
from functools import lru_cache

from sentence_transformers import CrossEncoder

MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoder:
    return CrossEncoder(MODEL_NAME)


def rerank(question: str, chunks: list[dict], top_n: int) -> list[dict]:
    if not chunks:
        return []
    scores = get_reranker().predict([(question, c["text"]) for c in chunks])
    ranked = sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)
    return [{**c, "score": float(s)} for c, s in ranked[:top_n]]
