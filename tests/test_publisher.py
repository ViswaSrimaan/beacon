from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from viveka import publisher
from viveka.models import Digest


@pytest.fixture(autouse=True)
def _isolated_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(publisher, "_DIGESTS_DIR", tmp_path / "digests")
    monkeypatch.setattr(publisher, "_FEED_PATH", tmp_path / "feed.xml")


def _digest(week: str) -> Digest:
    return Digest(
        week=week, worth_reading=[], quiet_signals=[], surface_noise=[],
        generated_at=datetime.now(tz=timezone.utc), markdown=f"# Digest {week}",
        social_post=f"LinkedIn post for {week}", html=f"<html>{week}</html>",
    )


def test_write_digest_creates_file() -> None:
    out_path = publisher.write_digest(_digest("2026-W20"))

    assert out_path.exists()
    assert out_path.read_text(encoding="utf-8") == "# Digest 2026-W20"


def test_write_social_post_creates_linkedin_file() -> None:
    out_path = publisher.write_social_post(_digest("2026-W20"))

    assert out_path.name == "2026-W20.linkedin.txt"
    assert out_path.read_text(encoding="utf-8") == "LinkedIn post for 2026-W20"


def test_write_html_creates_html_file() -> None:
    out_path = publisher.write_html(_digest("2026-W20"))

    assert out_path.name == "2026-W20.html"
    assert out_path.read_text(encoding="utf-8") == "<html>2026-W20</html>"


def test_regenerate_feed_includes_written_digests() -> None:
    publisher.write_digest(_digest("2026-W20"))
    publisher.write_digest(_digest("2026-W21"))

    feed_path = publisher.regenerate_feed()

    assert feed_path.exists()
    content = feed_path.read_text(encoding="utf-8")
    assert "2026-W20" in content
    assert "2026-W21" in content
