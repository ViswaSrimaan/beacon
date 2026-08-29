from __future__ import annotations

from datetime import datetime, timezone

from viveka.config import LEKHAKA_QUIET_SIGNALS_MAX, LEKHAKA_WORTH_READING_MAX
from viveka.models import RawItem, ScoredItem
from viveka.orchestrator import _split_sections


def _scored(section: str, composite: float) -> ScoredItem:
    raw = RawItem(
        title=f"{section}-{composite}", url="https://example.com", source="hn",
        published_at=datetime.now(tz=timezone.utc), summary="",
    )
    return ScoredItem(
        raw=raw, novelty=1, depth=1, signal=1, hype=1,
        composite=composite, judge_reasoning="", section=section,
    )


def test_split_sections_ranks_worth_reading_by_composite_descending() -> None:
    items = [_scored("worth_reading", c) for c in [3.0, 9.0, 1.0, 5.0]]

    worth, _, _ = _split_sections(items)

    assert [s.composite for s in worth] == [9.0, 5.0, 3.0, 1.0]


def test_split_sections_caps_worth_reading_to_configured_max() -> None:
    items = [_scored("worth_reading", float(i)) for i in range(LEKHAKA_WORTH_READING_MAX + 10)]

    worth, _, _ = _split_sections(items)

    assert len(worth) == LEKHAKA_WORTH_READING_MAX
    # Kept the highest-composite items, not an arbitrary prefix.
    assert min(s.composite for s in worth) > LEKHAKA_WORTH_READING_MAX - 1


def test_split_sections_caps_quiet_signals_independently_of_worth_reading() -> None:
    items = (
        [_scored("worth_reading", 1.0)]
        + [_scored("quiet_signals", float(i)) for i in range(LEKHAKA_QUIET_SIGNALS_MAX + 5)]
    )

    worth, quiet, _ = _split_sections(items)

    assert len(worth) == 1
    assert len(quiet) == LEKHAKA_QUIET_SIGNALS_MAX
