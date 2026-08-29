from __future__ import annotations

import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from viveka.agents import nyaya
from viveka.config import NYAYA_BATCH_SIZE
from viveka.models import RawItem


def _item(title: str) -> RawItem:
    return RawItem(
        title=title, url=f"https://example.com/{title}", source="hn",
        published_at=datetime.now(tz=timezone.utc), summary="a summary",
    )


async def test_judge_parses_json_array_response(monkeypatch: pytest.MonkeyPatch) -> None:
    scores = [
        {"index": 0, "novelty": 4, "depth": 5, "signal": 5, "hype": 1,
         "section": "worth_reading", "reasoning": "Solid technical depth."},
        {"index": 1, "novelty": 1, "depth": 1, "signal": 1, "hype": 5,
         "section": "surface_noise", "reasoning": "Pure marketing copy."},
    ]
    mock_chat = AsyncMock(return_value={"message": {"content": json.dumps(scores)}})
    monkeypatch.setattr(nyaya._CLIENT, "chat", mock_chat)

    items = [_item("A"), _item("B")]
    result = await nyaya.NyayaAgent().judge(items)

    assert len(result) == 2
    assert result[0].section == "worth_reading"
    assert result[0].composite == 4 + 5 + 5 - 1
    assert result[1].section == "surface_noise"


async def test_judge_extracts_json_from_surrounding_prose(monkeypatch: pytest.MonkeyPatch) -> None:
    scores = [{"index": 0, "novelty": 3, "depth": 3, "signal": 3, "hype": 2,
               "section": "quiet_signals", "reasoning": "Niche but real."}]
    wrapped = f"Here is my analysis:\n```json\n{json.dumps(scores)}\n```"
    mock_chat = AsyncMock(return_value={"message": {"content": wrapped}})
    monkeypatch.setattr(nyaya._CLIENT, "chat", mock_chat)

    result = await nyaya.NyayaAgent().judge([_item("A")])

    assert result[0].section == "quiet_signals"


async def test_judge_returns_empty_list_for_no_items() -> None:
    assert await nyaya.NyayaAgent().judge([]) == []


async def test_judge_splits_large_batches_into_multiple_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    total = NYAYA_BATCH_SIZE + 3

    def _response_for_batch(**kwargs: object) -> dict:
        # Each call only ever describes its own batch, indices 0..batch_len-1.
        content = kwargs["messages"][1]["content"]
        n = int(content.split("Score these ")[1].split(" items")[0])
        scores = [
            {"index": i, "novelty": 1, "depth": 1, "signal": 1, "hype": 1,
             "section": "worth_reading", "reasoning": "r"}
            for i in range(n)
        ]
        return {"message": {"content": json.dumps(scores)}}

    mock_chat = AsyncMock(side_effect=_response_for_batch)
    monkeypatch.setattr(nyaya._CLIENT, "chat", mock_chat)

    items = [_item(f"item-{i}") for i in range(total)]
    result = await nyaya.NyayaAgent().judge(items)

    assert mock_chat.await_count == 2
    assert len(result) == total


async def test_judge_salvages_objects_from_truncated_response(monkeypatch: pytest.MonkeyPatch) -> None:
    # Simulates a response cut off mid-array by the token limit: two complete objects,
    # then a third that never closes.
    truncated = (
        '[{"index": 0, "novelty": 4, "depth": 4, "signal": 4, "hype": 1, '
        '"section": "worth_reading", "reasoning": "ok"}, '
        '{"index": 1, "novelty": 2, "depth": 2, "signal": 2, "hype": 3, '
        '"section": "surface_noise", "reasoning": "ok"}, '
        '{"index": 2, "novelty": 3, "depth": 3, "sig'
    )
    mock_chat = AsyncMock(return_value={"message": {"content": truncated}})
    monkeypatch.setattr(nyaya._CLIENT, "chat", mock_chat)

    items = [_item("A"), _item("B"), _item("C")]
    result = await nyaya.NyayaAgent().judge(items)

    assert len(result) == 2
    assert {r.section for r in result} == {"worth_reading", "surface_noise"}


async def test_judge_survives_batch_truncated_before_first_object_closes(monkeypatch: pytest.MonkeyPatch) -> None:
    # Reproduces a real failure: the response gets cut off mid-string inside the very
    # first object, so no complete `{...}` exists at all. This must not crash the run.
    truncated = '[{"index": 0, "novelty": 1, "depth": 1, "signal": 3, "hype": 5, "reasoning": "Pure compil'
    mock_chat = AsyncMock(return_value={"message": {"content": truncated}})
    monkeypatch.setattr(nyaya._CLIENT, "chat", mock_chat)

    result = await nyaya.NyayaAgent().judge([_item("A")])

    assert result == []


async def test_judge_skips_malformed_score_object_without_crashing(monkeypatch: pytest.MonkeyPatch) -> None:
    # A complete JSON object that's missing a required field (or has an invalid section)
    # must be dropped, not crash the batch.
    scores = [
        {"index": 0, "novelty": 3, "depth": 3, "signal": 3, "hype": 2, "reasoning": "missing section"},
        {"index": 1, "novelty": 2, "depth": 2, "signal": 2, "hype": 2,
         "section": "worth_reading", "reasoning": "fine"},
    ]
    mock_chat = AsyncMock(return_value={"message": {"content": json.dumps(scores)}})
    monkeypatch.setattr(nyaya._CLIENT, "chat", mock_chat)

    result = await nyaya.NyayaAgent().judge([_item("A"), _item("B")])

    assert len(result) == 1
    assert result[0].section == "worth_reading"
