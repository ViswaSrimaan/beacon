from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from viveka.agents import lekhaka
from viveka.config import LEKHAKA_BLURB_BATCH_SIZE, LINKEDIN_TOP_N
from viveka.models import RawItem, ScoredItem, Verdict


def _scored(title: str, section: str, url: str = "https://example.com/x", composite: float = 8.0) -> ScoredItem:
    raw = RawItem(
        title=title, url=url, source="hn",
        published_at=datetime.now(tz=timezone.utc), summary="a summary",
    )
    return ScoredItem(
        raw=raw, novelty=3, depth=3, signal=3, hype=1,
        composite=composite, judge_reasoning="fallback reasoning", section=section,
    )


def _router(verdicts_json: str, opening_json: str = '{"headline": "h", "dek": "d", "body": "b"}') -> AsyncMock:
    """Routes to the verdict-batch response (array schema) or the opening response (object schema)."""
    def _respond(**kwargs: object) -> dict:
        fmt = kwargs.get("format")
        if isinstance(fmt, dict) and fmt.get("type") == "array":
            return {"message": {"content": verdicts_json}}
        return {"message": {"content": opening_json}}
    return AsyncMock(side_effect=_respond)


async def test_compose_always_links_the_real_url_from_raw_item(monkeypatch: pytest.MonkeyPatch) -> None:
    # This is the core guarantee: the model only ever supplies the hook/mechanism/result/trade-off
    # text. It cannot drop, mangle, or omit the link, because Python writes it from RawItem.url.
    item = _scored("A Modular Agent", "worth_reading", url="https://huggingface.co/papers/2601.00001")
    verdicts = json.dumps([{"index": 0, "hook": "Does a specific thing.", "mechanism": "Via an idea.", "result": "Cuts it by 40%.", "tradeoff": "Costs a specific thing."}])
    monkeypatch.setattr(lekhaka._CLIENT, "chat", _router(verdicts))

    markdown, _, html, _ = await lekhaka.LekhakaAgent().compose([item], [], [], "2026-W37")

    assert "[A Modular Agent](https://huggingface.co/papers/2601.00001)" in markdown
    assert "Does a specific thing." in markdown
    assert "Via an idea." in markdown
    assert "**Result:** Cuts it by 40%." in markdown
    assert "*Trade-off:* Costs a specific thing." in markdown
    # And the same guarantee holds for the HTML page.
    assert "https://huggingface.co/papers/2601.00001" in html
    assert "Cuts it by 40%." in html


async def test_compose_omits_empty_sections() -> None:
    markdown, social_post, html, opening = await lekhaka.LekhakaAgent().compose([], [], [], "2026-W37")

    assert "## Worth Reading" not in markdown
    assert "## Quiet Signals" not in markdown
    assert "## Surface Noise" not in markdown
    assert "# Viveka Weekly Digest — 2026-W37" in markdown
    assert opening.headline == ""
    assert social_post == lekhaka._assemble_linkedin_post("2026-W37", [[], [], []], {})
    assert html  # still a valid (empty-state) page, not an error


async def test_compose_includes_section_subtitle_only_for_present_sections(monkeypatch: pytest.MonkeyPatch) -> None:
    worth = _scored("Worth item", "worth_reading")
    verdicts = json.dumps([{"index": 0, "hook": "h", "mechanism": "m", "result": "r", "tradeoff": "t"}])
    monkeypatch.setattr(lekhaka._CLIENT, "chat", _router(verdicts))

    markdown, *_ = await lekhaka.LekhakaAgent().compose([worth], [], [], "2026-W37")

    assert "The stuff actually worth your fifteen minutes." in markdown
    assert "Not loud yet. Worth knowing before it is." not in markdown
    assert "Loud this week, forgettable by next. Here's why." not in markdown


async def test_compose_includes_only_nonempty_section_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    worth = _scored("Worth item", "worth_reading")
    noise = _scored("Noise item", "surface_noise")
    verdicts = json.dumps([
        {"index": 0, "hook": "wh", "mechanism": "wm", "result": "wr", "tradeoff": "wt"},
        {"index": 1, "hook": "nh", "mechanism": "nm", "result": "nr", "tradeoff": "nt"},
    ])
    monkeypatch.setattr(lekhaka._CLIENT, "chat", _router(verdicts))

    markdown, *_ = await lekhaka.LekhakaAgent().compose([worth], [], [noise], "2026-W37")

    assert "## Worth Reading" in markdown
    assert "## Quiet Signals" not in markdown
    assert "## Surface Noise" in markdown


async def test_compose_includes_tldr_line(monkeypatch: pytest.MonkeyPatch) -> None:
    worth = _scored("Worth item", "worth_reading")
    verdicts = json.dumps([{"index": 0, "hook": "h", "mechanism": "m", "result": "r", "tradeoff": "t"}])
    monkeypatch.setattr(lekhaka._CLIENT, "chat", _router(verdicts))

    markdown, *_ = await lekhaka.LekhakaAgent().compose([worth], [], [], "2026-W37")

    assert "**TL;DR:**" in markdown
    assert "1 items reviewed this week" in markdown


async def test_compose_includes_opening_headline_dek_and_body(monkeypatch: pytest.MonkeyPatch) -> None:
    worth = _scored("Worth item", "worth_reading")
    verdicts = json.dumps([{"index": 0, "hook": "h", "mechanism": "m", "result": "r", "tradeoff": "t"}])
    opening_json = json.dumps({"headline": "The Actual Theme", "dek": "A sharper subtitle.", "body": "This week's tension, spelled out."})
    monkeypatch.setattr(lekhaka._CLIENT, "chat", _router(verdicts, opening_json))

    markdown, _, html, opening = await lekhaka.LekhakaAgent().compose([worth], [], [], "2026-W37")

    assert opening.headline == "The Actual Theme"
    assert opening.dek == "A sharper subtitle."
    assert "This week's tension, spelled out." in markdown
    assert "The Actual Theme" in html
    assert "A sharper subtitle." in html


async def test_compose_falls_back_to_judge_reasoning_when_verdict_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    # Simulates a truncated/empty response for this item's batch: no verdict comes back at all.
    item = _scored("No verdict item", "worth_reading")
    monkeypatch.setattr(lekhaka._CLIENT, "chat", _router("[]"))

    markdown, *_ = await lekhaka.LekhakaAgent().compose([item], [], [], "2026-W37")

    assert "fallback reasoning" in markdown


async def test_write_verdicts_batches_and_offsets_indices_correctly(monkeypatch: pytest.MonkeyPatch) -> None:
    total = LEKHAKA_BLURB_BATCH_SIZE + 4
    items = [_scored(f"item-{i}", "worth_reading") for i in range(total)]

    def _respond(**kwargs: object) -> dict:
        fmt = kwargs.get("format")
        if not (isinstance(fmt, dict) and fmt.get("type") == "array"):
            return {"message": {"content": '{"headline": "h", "dek": "d", "body": "b"}'}}
        content = kwargs["messages"][1]["content"]
        # Recover each item's global number from its own title text ("item-N") so the
        # expected verdict is identifiable regardless of which batch it landed in.
        titles = re.findall(r"item-(\d+)", content)
        return {"message": {"content": json.dumps(
            [{"index": i, "hook": f"hook-{n}", "mechanism": f"mech-{n}", "result": f"result-{n}", "tradeoff": f"tradeoff-{n}"} for i, n in enumerate(titles)]
        )}}

    mock_chat = AsyncMock(side_effect=_respond)
    monkeypatch.setattr(lekhaka._CLIENT, "chat", mock_chat)

    markdown, *_ = await lekhaka.LekhakaAgent().compose(items, [], [], "2026-W37")

    assert mock_chat.await_count == 3  # 2 verdict batches + 1 opening call
    for i in range(total):
        assert f"hook-{i}" in markdown
        assert f"mech-{i}" in markdown
        assert f"result-{i}" in markdown
        assert f"tradeoff-{i}" in markdown


def test_assemble_linkedin_post_has_no_section_labels() -> None:
    items = [_scored(f"item-{i}", "surface_noise", url=f"https://example.com/{i}", composite=float(i)) for i in range(3)]
    verdicts = {i: Verdict(hook=f"hook-{i}", mechanism=f"mech-{i}", result=f"result-{i}", tradeoff=f"tradeoff-{i}") for i in range(3)}

    post = lekhaka._assemble_linkedin_post("2026-W37", [[], [], items], verdicts)

    assert "Worth Reading" not in post
    assert "Quiet Signals" not in post
    assert "Surface Noise" not in post
    assert "Trade-off" not in post  # trade-off clauses are digest-only, not part of the social copy


def test_assemble_linkedin_post_takes_top_n_by_composite_across_all_sections() -> None:
    worth = [_scored(f"w{i}", "worth_reading", url=f"https://example.com/w{i}", composite=100.0 + i) for i in range(3)]
    noise = [_scored(f"n{i}", "surface_noise", url=f"https://example.com/n{i}", composite=float(i)) for i in range(20)]
    verdicts = {
        idx: Verdict(hook=f"hook-{s.raw.title}", mechanism="mech", result="result", tradeoff="tradeoff")
        for idx, s in enumerate(worth + noise)
    }

    post = lekhaka._assemble_linkedin_post("2026-W37", [worth, [], noise], verdicts)

    assert post.count("→") == LINKEDIN_TOP_N
    for item in worth:
        assert item.raw.url in post  # highest-composite items always make the cut


def test_assemble_linkedin_post_includes_real_urls_and_sign_off() -> None:
    item = _scored("A Modular Agent", "worth_reading", url="https://huggingface.co/papers/2601.00001")
    verdicts = {0: Verdict(hook="Does a specific thing.", mechanism="Via a mechanism.", result="Cuts it by 40%.", tradeoff="tradeoff")}

    post = lekhaka._assemble_linkedin_post("2026-W37", [[item], [], []], verdicts)

    assert "https://huggingface.co/papers/2601.00001" in post
    assert "Does a specific thing." in post
    assert "Cuts it by 40%." in post
    assert "Curated by Viveka" in post
    assert "2026-W37.md" in post
