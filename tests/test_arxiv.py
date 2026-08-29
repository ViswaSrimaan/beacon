from __future__ import annotations

import httpx
import respx

from viveka.sources.arxiv import _ARXIV_API, fetch_arxiv_items

_ATOM_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2601.00001v1</id>
    <title>A Study of Multi-Agent Tool Use</title>
    <summary>We study how agents coordinate tool use in retrieval settings.</summary>
    <published>2026-01-01T00:00:00Z</published>
  </entry>
</feed>
"""


@respx.mock
async def test_fetch_arxiv_items_parses_atom_entries() -> None:
    respx.get(_ARXIV_API).mock(return_value=httpx.Response(200, text=_ATOM_FEED))

    items = await fetch_arxiv_items()

    assert len(items) == 1
    assert items[0].title == "A Study of Multi-Agent Tool Use"
    assert items[0].source == "arxiv"
    assert items[0].url == "http://arxiv.org/abs/2601.00001v1"
