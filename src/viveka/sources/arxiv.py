from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import httpx

from viveka.config import ARXIV_CATEGORIES, ARXIV_KEYWORDS, ARXIV_MAX_RESULTS
from viveka.models import RawItem

_ARXIV_API = "https://export.arxiv.org/api/query"
_NS = {"atom": "http://www.w3.org/2005/Atom"}


def _build_query() -> str:
    cats = " OR ".join(f"cat:{c}" for c in ARXIV_CATEGORIES)
    kws = " OR ".join(f'ti:"{k}" OR abs:"{k}"' for k in ARXIV_KEYWORDS)
    return f"({cats}) AND ({kws})"


async def fetch_arxiv_items() -> list[RawItem]:
    params = {
        "search_query": _build_query(),
        "max_results": ARXIV_MAX_RESULTS,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.get(_ARXIV_API, params=params)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    items: list[RawItem] = []
    for entry in root.findall("atom:entry", _NS):
        title_el = entry.find("atom:title", _NS)
        id_el = entry.find("atom:id", _NS)
        summary_el = entry.find("atom:summary", _NS)
        published_el = entry.find("atom:published", _NS)
        if title_el is None or id_el is None:
            continue
        title = (title_el.text or "").strip().replace("\n", " ")
        url = (id_el.text or "").strip()
        abstract = (summary_el.text or "").strip().replace("\n", " ") if summary_el is not None else ""
        pub_str = (published_el.text or "").strip() if published_el is not None else ""
        try:
            published_at = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
        except ValueError:
            published_at = datetime.now(tz=timezone.utc)
        items.append(RawItem(
            title=title,
            url=url,
            source="arxiv",
            published_at=published_at,
            summary=abstract[:300],
        ))
    return items
