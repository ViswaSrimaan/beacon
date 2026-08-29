from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from feedgen.feed import FeedGenerator

from viveka.config import REPO_URL
from viveka.models import Digest

_DIGESTS_DIR = Path("digests")
_FEED_PATH = Path("feed.xml")


def write_digest(digest: Digest) -> Path:
    _DIGESTS_DIR.mkdir(exist_ok=True)
    out_path = _DIGESTS_DIR / f"{digest.week}.md"
    out_path.write_text(digest.markdown, encoding="utf-8")
    return out_path


def write_social_post(digest: Digest) -> Path:
    _DIGESTS_DIR.mkdir(exist_ok=True)
    out_path = _DIGESTS_DIR / f"{digest.week}.linkedin.txt"
    out_path.write_text(digest.social_post, encoding="utf-8")
    return out_path


def write_html(digest: Digest) -> Path:
    _DIGESTS_DIR.mkdir(exist_ok=True)
    out_path = _DIGESTS_DIR / f"{digest.week}.html"
    out_path.write_text(digest.html, encoding="utf-8")
    return out_path


def regenerate_feed() -> Path:
    fg = FeedGenerator()
    fg.title("Viveka Weekly Digest")
    fg.link(href=REPO_URL, rel="alternate")
    fg.description("Signal over noise in agent systems, MCP, evals, and AI dev tools.")

    for digest_path in sorted(_DIGESTS_DIR.glob("*.md"), reverse=True):
        _add_feed_entry(fg, digest_path)

    fg.rss_file(str(_FEED_PATH))
    return _FEED_PATH


def _add_feed_entry(fg: FeedGenerator, digest_path: Path) -> None:
    fe = fg.add_entry()
    fe.id(digest_path.stem)
    fe.title(f"Viveka Weekly Digest — {digest_path.stem}")
    fe.link(href=f"{REPO_URL}/blob/main/digests/{digest_path.name}")
    fe.description(digest_path.read_text(encoding="utf-8")[:500])
    fe.published(datetime.now(tz=timezone.utc))
