from __future__ import annotations

from datetime import datetime, timezone

from viveka.html_renderer import render_html
from viveka.models import Opening, RawItem, ScoredItem, Verdict


def _scored(title: str, section: str, url: str = "https://example.com/x") -> ScoredItem:
    raw = RawItem(
        title=title, url=url, source="hn",
        published_at=datetime.now(tz=timezone.utc), summary="a summary",
    )
    return ScoredItem(
        raw=raw, novelty=3, depth=3, signal=3, hype=1,
        composite=8.0, judge_reasoning="fallback reasoning", section=section,
    )


def _opening() -> Opening:
    return Opening(headline="The Actual Theme", dek="A sharper subtitle.", body="The framing paragraph.")


def test_render_html_links_the_real_url_and_escapes_content() -> None:
    item = _scored("A <script>bad</script> Title", "worth_reading", url="https://example.com/a&b")
    verdicts = {0: Verdict(hook="Does a thing.", mechanism="Via an idea.", result="Cuts it by 40%.", tradeoff="Costs something.")}

    html = render_html("2026-W37", [[item], [], []], verdicts, _opening())

    assert 'href="https://example.com/a&amp;b"' in html
    assert "<script>bad</script>" not in html  # never let item content inject raw markup
    assert "&lt;script&gt;bad&lt;/script&gt;" in html
    assert "Does a thing." in html
    assert "Cuts it by 40%." in html


def test_render_html_includes_opening_headline_dek_and_body() -> None:
    html = render_html("2026-W37", [[], [], []], {}, _opening())

    assert "The Actual Theme" in html
    assert "A sharper subtitle." in html
    assert "The framing paragraph." in html


def test_render_html_omits_opening_blocks_when_empty() -> None:
    html = render_html("2026-W37", [[], [], []], {}, Opening(headline="", dek="", body=""))

    assert "Viveka Weekly Digest" in html  # falls back to a default headline
    assert html.count('style="font: italic 500 19px') == 0  # no dek paragraph rendered


def test_render_html_bar_reflects_item_counts() -> None:
    worth = [_scored(f"w{i}", "worth_reading") for i in range(3)]
    noise = [_scored(f"n{i}", "surface_noise") for i in range(2)]

    html = render_html("2026-W37", [worth, [], noise], {}, _opening())

    assert "3 Worth Reading" in html
    assert "0 Quiet Signals" in html
    assert "2 Surface Noise" in html


def test_render_html_produces_valid_self_contained_page() -> None:
    html = render_html("2026-W37", [[], [], []], {}, _opening())

    assert html.startswith("<!doctype html>")
    assert html.rstrip().endswith("</html>")
    assert "fonts.googleapis.com" in html  # only external dependency, matches the design reference
