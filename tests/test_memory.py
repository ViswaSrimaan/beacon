from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from viveka import memory
from viveka.models import RawItem


class _FakeModel:
    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self._vectors = vectors

    def encode(self, texts: list[str], normalize_embeddings: bool = True) -> np.ndarray:
        return np.array([self._vectors[t] for t in texts], dtype=np.float32)


def _item(title: str) -> RawItem:
    return RawItem(
        title=title, url=f"https://example.com/{title}", source="hn",
        published_at=datetime.now(tz=timezone.utc), summary="",
    )


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(memory, "_DB_PATH", tmp_path / "test.db")
    memory._model = None
    yield
    memory._model = None


def test_record_then_filter_drops_recently_seen(monkeypatch: pytest.MonkeyPatch) -> None:
    item = _item("Repeat Story")
    fake = _FakeModel({f"{item.title} ": [1.0, 0.0]})
    monkeypatch.setattr(memory, "_get_model", lambda: fake)

    memory.record_items([item], "2026-W10")
    unseen = memory.filter_unseen([item], "2026-W11")

    assert unseen == []


def test_filter_unseen_keeps_items_outside_lookback(monkeypatch: pytest.MonkeyPatch) -> None:
    item = _item("Old Story")
    fake = _FakeModel({f"{item.title} ": [1.0, 0.0]})
    monkeypatch.setattr(memory, "_get_model", lambda: fake)

    memory.record_items([item], "2026-W01")
    unseen = memory.filter_unseen([item], "2026-W40")

    assert unseen == [item]


def test_lookback_week_strings_rolls_over_year_boundary() -> None:
    weeks = memory._lookback_week_strings("2026-W02", 4)

    assert weeks[0] == "2026-W02"
    assert "2025-W52" in weeks
