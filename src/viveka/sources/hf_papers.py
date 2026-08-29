from __future__ import annotations

from datetime import datetime, timezone

import httpx

from viveka.models import RawItem

_HF_DAILY_PAPERS = "https://huggingface.co/api/daily_papers"


def _parse_published(value: str | None) -> datetime:
    if not value:
        return datetime.now(tz=timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(tz=timezone.utc)


async def fetch_hf_papers_items() -> list[RawItem]:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(_HF_DAILY_PAPERS)
        resp.raise_for_status()

    items: list[RawItem] = []
    for entry in resp.json():
        paper = entry.get("paper", {})
        title = paper.get("title", "")
        paper_id = paper.get("id", "")
        if not title or not paper_id:
            continue
        items.append(RawItem(
            title=title,
            url=f"https://huggingface.co/papers/{paper_id}",
            source="hf_papers",
            published_at=_parse_published(entry.get("publishedAt")),
            summary=(paper.get("summary") or "")[:300],
            metadata={"upvotes": paper.get("upvotes", 0)},
        ))
    return items
