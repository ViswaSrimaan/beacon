from __future__ import annotations

from datetime import datetime, timezone

import httpx

from viveka.config import HN_KEYWORDS
from viveka.models import RawItem

_HN_ALGOLIA = "https://hn.algolia.com/api/v1/search_by_date"


def _matches(text: str) -> bool:
    t = text.lower()
    return any(kw in t for kw in HN_KEYWORDS)


async def fetch_hn_items() -> list[RawItem]:
    params = {"tags": "front_page", "hitsPerPage": 100}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(_HN_ALGOLIA, params=params)
        resp.raise_for_status()

    items: list[RawItem] = []
    for hit in resp.json()["hits"]:
        title = hit.get("title", "")
        body = hit.get("story_text") or ""
        if not _matches(title + " " + body):
            continue
        url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit['objectID']}"
        summary = body[:300] if body else title
        ts = hit.get("created_at_i")
        published_at = (
            datetime.fromtimestamp(ts, tz=timezone.utc) if ts
            else datetime.now(tz=timezone.utc)
        )
        items.append(RawItem(
            title=title,
            url=url,
            source="hn",
            published_at=published_at,
            summary=summary,
        ))
    return items
