"""Local sentence-transformers embeddings (no API cost)."""
from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME)


def embed_texts(texts: list[str]) -> np.ndarray:
    # normalized so inner product == cosine similarity
    return get_model().encode(texts, normalize_embeddings=True).astype("float32")
