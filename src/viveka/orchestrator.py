from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from viveka import dedup, memory, publisher
from viveka.agents.duta import ArxivDuta, DutaAgent, GithubTrendingDuta, HFPapersDuta, HNDuta, RSSBlogDuta
from viveka.agents.lekhaka import LekhakaAgent
from viveka.agents.nyaya import NyayaAgent
from viveka.config import (
    COMPANY_BLOGS,
    LEKHAKA_QUIET_SIGNALS_MAX,
    LEKHAKA_SURFACE_NOISE_MAX,
    LEKHAKA_WORTH_READING_MAX,
    LOOKBACK_WEEKS,
)
from viveka.models import Digest, RawItem, ScoredItem


def _build_dutas() -> list[DutaAgent]:
    dutas: list[DutaAgent] = [HNDuta(), ArxivDuta(), GithubTrendingDuta(), HFPapersDuta()]
    dutas += [RSSBlogDuta(name, url) for name, url in COMPANY_BLOGS]
    return dutas


async def _fetch_all() -> list[RawItem]:
    dutas = _build_dutas()
    results = await asyncio.gather(*(d.run() for d in dutas), return_exceptions=True)
    items: list[RawItem] = []
    for duta, result in zip(dutas, results):
        if isinstance(result, BaseException):
            print(f"[viveka] {type(duta).__name__} failed: {result}")
            continue
        items.extend(result)
    return items


def _ranked(scored: list[ScoredItem], section: str, limit: int) -> list[ScoredItem]:
    matches = [s for s in scored if s.section == section]
    matches.sort(key=lambda s: s.composite, reverse=True)
    return matches[:limit]


def _split_sections(scored: list[ScoredItem]) -> tuple[list[ScoredItem], list[ScoredItem], list[ScoredItem]]:
    worth = _ranked(scored, "worth_reading", LEKHAKA_WORTH_READING_MAX)
    quiet = _ranked(scored, "quiet_signals", LEKHAKA_QUIET_SIGNALS_MAX)
    noise = _ranked(scored, "surface_noise", LEKHAKA_SURFACE_NOISE_MAX)
    return worth, quiet, noise


async def run_pipeline(week: str, dry_run: bool = False) -> Digest | None:
    raw_items = await _fetch_all()
    print(f"[viveka] {len(raw_items)} raw items fetched.")
    if not raw_items:
        return None

    deduped = dedup.dedupe(raw_items)
    print(f"[viveka] {len(deduped)} items after dedup.")

    unseen = memory.filter_unseen(deduped, week)
    print(f"[viveka] {len(unseen)} items after memory filter (unseen in last {LOOKBACK_WEEKS} weeks).")
    if not unseen:
        return None

    scored = await NyayaAgent().judge(unseen)
    section_counts = {
        s: len([item for item in scored if item.section == s])
        for s in ("worth_reading", "quiet_signals", "surface_noise")
    }
    print(f"[viveka] Nyaya scored: {section_counts}")

    worth, quiet, noise = _split_sections(scored)
    print(f"[viveka] Sending to Lekhaka (ranked, capped): {len(worth)} worth_reading, "
          f"{len(quiet)} quiet_signals, {len(noise)} surface_noise.")

    markdown, social_post, html, opening = await LekhakaAgent().compose(worth, quiet, noise, week)

    digest = Digest(
        week=week,
        worth_reading=worth,
        quiet_signals=quiet,
        surface_noise=noise,
        generated_at=datetime.now(tz=timezone.utc),
        markdown=markdown,
        social_post=social_post,
        html=html,
        headline=opening.headline,
        dek=opening.dek,
    )

    publisher.write_digest(digest)
    publisher.write_social_post(digest)
    publisher.write_html(digest)
    publisher.regenerate_feed()
    if dry_run:
        print("[viveka] --dry-run: not recording items to memory.")
    else:
        memory.record_items(deduped, week)

    return digest
