from __future__ import annotations

from datetime import datetime, timezone

import httpx

from viveka.config import GITHUB_MAX_RESULTS, GITHUB_SEARCH_KEYWORDS
from viveka.models import RawItem

_GITHUB_SEARCH = "https://api.github.com/search/repositories"


def _build_query() -> str:
    keyword_clause = " OR ".join(GITHUB_SEARCH_KEYWORDS)
    return f"({keyword_clause}) in:name,description,topics"


def _parse_pushed_at(value: str | None) -> datetime:
    if not value:
        return datetime.now(tz=timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


async def fetch_github_trending_items() -> list[RawItem]:
    params = {
        "q": _build_query(),
        "sort": "stars",
        "order": "desc",
        "per_page": GITHUB_MAX_RESULTS,
    }
    headers = {"Accept": "application/vnd.github+json"}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(_GITHUB_SEARCH, params=params, headers=headers)
        resp.raise_for_status()

    items: list[RawItem] = []
    for repo in resp.json().get("items", []):
        items.append(RawItem(
            title=repo["full_name"],
            url=repo["html_url"],
            source="github_trending",
            published_at=_parse_pushed_at(repo.get("pushed_at")),
            summary=(repo.get("description") or "")[:300],
            metadata={"stars": repo.get("stargazers_count", 0)},
        ))
    return items
