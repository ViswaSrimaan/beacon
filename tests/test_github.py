from __future__ import annotations

import httpx
import respx

from viveka.sources.github import _GITHUB_SEARCH, fetch_github_trending_items


@respx.mock
async def test_fetch_github_trending_items_parses_repos() -> None:
    respx.get(_GITHUB_SEARCH).mock(return_value=httpx.Response(200, json={
        "items": [
            {
                "full_name": "someorg/agent-framework",
                "html_url": "https://github.com/someorg/agent-framework",
                "description": "A framework for building MCP-compatible agents.",
                "stargazers_count": 1234,
                "pushed_at": "2026-08-01T00:00:00Z",
            }
        ]
    }))

    items = await fetch_github_trending_items()

    assert len(items) == 1
    assert items[0].title == "someorg/agent-framework"
    assert items[0].source == "github_trending"
    assert items[0].metadata["stars"] == 1234
