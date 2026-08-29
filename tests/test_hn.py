from __future__ import annotations

import httpx
import respx

from viveka.sources.hn import _HN_ALGOLIA, fetch_hn_items


@respx.mock
async def test_fetch_hn_items_filters_by_keyword() -> None:
    respx.get(_HN_ALGOLIA).mock(return_value=httpx.Response(200, json={
        "hits": [
            {"title": "Show HN: my new agentic MCP server", "objectID": "1", "created_at_i": 1700000000},
            {"title": "Ask HN: best pizza in town", "objectID": "2", "created_at_i": 1700000000},
        ]
    }))

    items = await fetch_hn_items()

    assert len(items) == 1
    assert items[0].title == "Show HN: my new agentic MCP server"
    assert items[0].source == "hn"


@respx.mock
async def test_fetch_hn_items_uses_story_url_when_present() -> None:
    respx.get(_HN_ALGOLIA).mock(return_value=httpx.Response(200, json={
        "hits": [
            {"title": "New LLM agent framework", "url": "https://example.com/post", "objectID": "3"},
        ]
    }))

    items = await fetch_hn_items()

    assert items[0].url == "https://example.com/post"
