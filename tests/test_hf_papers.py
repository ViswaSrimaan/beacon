from __future__ import annotations

import httpx
import respx

from viveka.sources.hf_papers import _HF_DAILY_PAPERS, fetch_hf_papers_items


@respx.mock
async def test_fetch_hf_papers_items_parses_entries() -> None:
    respx.get(_HF_DAILY_PAPERS).mock(return_value=httpx.Response(200, json=[
        {
            "paper": {
                "id": "2601.00001",
                "title": "Rubric-Based Reinforcement Learning for Agents",
                "summary": "We propose a rubric-based reward for agentic post-training.",
                "upvotes": 12,
            },
            "publishedAt": "2026-01-01T00:00:00.000Z",
        }
    ]))

    items = await fetch_hf_papers_items()

    assert len(items) == 1
    assert items[0].url == "https://huggingface.co/papers/2601.00001"
    assert items[0].source == "hf_papers"
    assert items[0].metadata["upvotes"] == 12


@respx.mock
async def test_fetch_hf_papers_items_skips_entries_missing_id() -> None:
    respx.get(_HF_DAILY_PAPERS).mock(return_value=httpx.Response(200, json=[
        {"paper": {"title": "No id paper"}, "publishedAt": "2026-01-01T00:00:00.000Z"},
    ]))

    items = await fetch_hf_papers_items()

    assert items == []
