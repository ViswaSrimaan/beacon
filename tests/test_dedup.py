from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pytest

from viveka import dedup
from viveka.models import RawItem


class _FakeModel:
    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self._vectors = vectors

    def encode(self, texts: list[str], normalize_embeddings: bool = True) -> np.ndarray:
        return np.array([self._vectors[t] for t in texts], dtype=np.float32)


def _item(title: str, summary: str = "") -> RawItem:
    return RawItem(
        title=title, url=f"https://example.com/{title}", source="hn",
        published_at=datetime.now(tz=timezone.utc), summary=summary,
    )


@pytest.fixture(autouse=True)
def _reset_model_cache() -> None:
    dedup._model = None
    yield
    dedup._model = None


def test_dedupe_keeps_dissimilar_items(monkeypatch: pytest.MonkeyPatch) -> None:
    a, b = _item("A"), _item("B")
    fake = _FakeModel({f"{a.title} {a.summary}": [1.0, 0.0], f"{b.title} {b.summary}": [0.0, 1.0]})
    monkeypatch.setattr(dedup, "_get_model", lambda: fake)

    result = dedup.dedupe([a, b])

    assert result == [a, b]


def test_dedupe_drops_near_duplicate(monkeypatch: pytest.MonkeyPatch) -> None:
    a, b = _item("A"), _item("A copy")
    fake = _FakeModel({f"{a.title} {a.summary}": [1.0, 0.0], f"{b.title} {b.summary}": [0.99, 0.01]})
    monkeypatch.setattr(dedup, "_get_model", lambda: fake)

    result = dedup.dedupe([a, b])

    assert result == [a]


def test_dedupe_single_item_skips_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail() -> None:
        raise AssertionError("should not load model for a single item")
    monkeypatch.setattr(dedup, "_get_model", _fail)

    only = _item("A")
    assert dedup.dedupe([only]) == [only]
