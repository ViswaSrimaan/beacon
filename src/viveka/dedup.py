from __future__ import annotations

import numpy as np
from sentence_transformers import SentenceTransformer

from viveka.config import EMBEDDING_MODEL, SIMILARITY_THRESHOLD
from viveka.models import RawItem

_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def dedupe(items: list[RawItem]) -> list[RawItem]:
    if len(items) <= 1:
        return items
    model = _get_model()
    texts = [f"{i.title} {i.summary}" for i in items]
    embeddings = model.encode(texts, normalize_embeddings=True)

    kept: list[RawItem] = []
    kept_embeddings: list[np.ndarray] = []
    for item, embedding in zip(items, embeddings):
        if _is_duplicate(embedding, kept_embeddings):
            continue
        kept.append(item)
        kept_embeddings.append(embedding)
    return kept


def _is_duplicate(embedding: np.ndarray, kept_embeddings: list[np.ndarray]) -> bool:
    return any(float(np.dot(embedding, other)) >= SIMILARITY_THRESHOLD for other in kept_embeddings)
