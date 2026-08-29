from __future__ import annotations

from unittest.mock import AsyncMock

import httpx
import pytest
import respx

from viveka.sources import rss

_FEED_URL = "https://example.com/feed.xml"
_RSS_FEED = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <item>
      <title>We raised a new pricing tier</title>
      <link>https://example.com/pricing</link>
      <description>Marketing update about pricing.</description>
      <pubDate>Mon, 01 Jun 2026 00:00:00 GMT</pubDate>
    </item>
    <item>
      <title>New agent architecture with tool-use benchmarks</title>
      <link>https://example.com/research</link>
      <description>Detailed benchmark results for our new agent architecture.</description>
      <pubDate>Tue, 02 Jun 2026 00:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""


@respx.mock
async def test_fetch_rss_items_drops_marketing_classified_items(monkeypatch: pytest.MonkeyPatch) -> None:
    respx.get(_FEED_URL).mock(return_value=httpx.Response(200, text=_RSS_FEED))

    def _respond(**kwargs: object) -> dict:
        content = kwargs["messages"][1]["content"]
        label = "marketing" if "pricing tier" in content else "substantive"
        return {"message": {"content": label}}

    mock_chat = AsyncMock(side_effect=_respond)
    monkeypatch.setattr(rss._CLIENT, "chat", mock_chat)

    items = await rss.fetch_rss_items("Example Co", _FEED_URL)

    assert len(items) == 1
    assert items[0].title == "New agent architecture with tool-use benchmarks"
    assert items[0].source == "example_co"
