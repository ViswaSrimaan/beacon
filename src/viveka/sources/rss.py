from __future__ import annotations

import asyncio
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import httpx

from viveka.config import OLLAMA_MODEL, RSS_MAX_ITEMS_PER_FEED
from viveka.models import RawItem
from viveka.ollama_client import CLIENT as _CLIENT
from viveka.ollama_client import SEMAPHORE as _SEMAPHORE

_PROMPT_PATH = Path(__file__).parent.parent / "agents" / "prompts" / "duta_company_blog.md"
_SYSTEM_PROMPT = _PROMPT_PATH.read_text(encoding="utf-8")


def _parse_pub_date(date_str: str | None) -> datetime:
    if not date_str:
        return datetime.now(tz=timezone.utc)
    try:
        return parsedate_to_datetime(date_str).astimezone(timezone.utc)
    except Exception:
        return datetime.now(tz=timezone.utc)


async def _classify(title: str, description: str) -> str:
    async with _SEMAPHORE:
        response = await _CLIENT.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"Title: {title}\n\nDescription: {description[:500]}"},
            ],
            think=False,
            options={"num_predict": 10},
        )
    return response["message"]["content"].strip().lower()


def _parse_entry(item_el: ET.Element) -> tuple[str, str, str, datetime] | None:
    title_el = item_el.find("title")
    link_el = item_el.find("link")
    desc_el = item_el.find("description")
    pub_el = item_el.find("pubDate")
    if title_el is None or link_el is None:
        return None
    title = (title_el.text or "").strip()
    url = (link_el.text or "").strip()
    description = (desc_el.text or "").strip() if desc_el is not None else ""
    pub_date = _parse_pub_date(pub_el.text if pub_el is not None else None)
    return title, url, description, pub_date


async def fetch_rss_items(source_name: str, feed_url: str) -> list[RawItem]:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(feed_url, follow_redirects=True)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    channel = root.find("channel")
    if channel is None:
        return []

    parsed = [
        entry for item_el in channel.findall("item")[:RSS_MAX_ITEMS_PER_FEED]
        if (entry := _parse_entry(item_el)) is not None
    ]
    print(f"[viveka] {source_name}: classifying {len(parsed)} items...")
    classifications = await asyncio.gather(*(_classify(title, desc) for title, _, desc, _ in parsed))

    return [
        RawItem(
            title=title, url=url, source=source_name.lower().replace(" ", "_"),
            published_at=pub_date, summary=description[:300],
        )
        for (title, url, description, pub_date), classification in zip(parsed, classifications)
        if classification != "marketing"
    ]
