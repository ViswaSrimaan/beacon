from __future__ import annotations

import asyncio
from pathlib import Path

from viveka.config import LEKHAKA_BLURB_BATCH_SIZE, LINKEDIN_TOP_N, OLLAMA_MODEL, REPO_URL
from viveka.html_renderer import render_html
from viveka.json_parse import parse_json_array, parse_json_object
from viveka.models import Opening, ScoredItem, Verdict
from viveka.ollama_client import CLIENT as _CLIENT
from viveka.ollama_client import SEMAPHORE as _SEMAPHORE

_PROMPT_PATH = Path(__file__).parent / "prompts" / "lekhaka.md"
_OPENING_PROMPT_PATH = Path(__file__).parent / "prompts" / "lekhaka_opening.md"

_VERDICT_RESPONSE_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "index": {"type": "integer"},
            "hook": {"type": "string"},
            "mechanism": {"type": "string"},
            "result": {"type": "string"},
            "tradeoff": {"type": "string"},
        },
        "required": ["index", "hook", "mechanism", "result", "tradeoff"],
    },
}

_OPENING_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "headline": {"type": "string"},
        "dek": {"type": "string"},
        "body": {"type": "string"},
    },
    "required": ["headline", "dek", "body"],
}

_SECTION_HEADINGS = ("Worth Reading", "Quiet Signals", "Surface Noise")
_SECTION_SUBTITLES = (
    "The stuff actually worth your fifteen minutes.",
    "Not loud yet. Worth knowing before it is.",
    "Loud this week, forgettable by next. Here's why.",
)

_PEER_QUESTION = (
    "Seen something this week that Nyaya got wrong — too hyped, too quiet, or missed entirely? "
    f"[Open an issue.]({REPO_URL}/issues)"
)

_EMPTY_OPENING = Opening(headline="", dek="", body="")


class LekhakaAgent:
    def __init__(self) -> None:
        self._system = _PROMPT_PATH.read_text(encoding="utf-8")
        self._opening_system = _OPENING_PROMPT_PATH.read_text(encoding="utf-8")

    async def compose(
        self,
        worth_reading: list[ScoredItem],
        quiet_signals: list[ScoredItem],
        surface_noise: list[ScoredItem],
        week: str,
    ) -> tuple[str, str, str, Opening]:
        """Returns (digest_markdown, linkedin_post_text, html_page, opening)."""
        sections = [worth_reading, quiet_signals, surface_noise]
        all_items = [item for section in sections for item in section]
        verdicts = await self._write_verdicts(all_items)
        opening = await self._write_opening(sections)
        markdown = _assemble_digest(week, sections, verdicts, opening)
        social_post = _assemble_linkedin_post(week, sections, verdicts)
        html = render_html(week, sections, verdicts, opening)
        return markdown, social_post, html, opening

    async def _write_verdicts(self, items: list[ScoredItem]) -> dict[int, Verdict]:
        batches = [
            items[start:start + LEKHAKA_BLURB_BATCH_SIZE]
            for start in range(0, len(items), LEKHAKA_BLURB_BATCH_SIZE)
        ]
        results = await asyncio.gather(*(self._write_batch(b, offset) for offset, b in _with_offsets(batches)))
        verdicts: dict[int, Verdict] = {}
        for batch_verdicts in results:
            verdicts.update(batch_verdicts)
        return verdicts

    async def _write_batch(self, items: list[ScoredItem], offset: int) -> dict[int, Verdict]:
        if not items:
            return {}
        items_text = "\n\n".join(
            f"[{idx}] {s.raw.title}\nSource: {s.raw.source}\nSection: {s.section}\n"
            f"Summary: {s.raw.summary}\nJudge notes: {s.judge_reasoning}"
            for idx, s in enumerate(items)
        )
        async with _SEMAPHORE:
            response = await _CLIENT.chat(
                model=OLLAMA_MODEL,
                messages=[
                    {"role": "system", "content": self._system},
                    {"role": "user", "content": f"Write a hook, mechanism, result, and trade-off for each of these {len(items)} items:\n\n{items_text}"},
                ],
                think=False,
                format=_VERDICT_RESPONSE_SCHEMA,
                options={"num_predict": 4096},
            )
        parsed = parse_json_array(response["message"]["content"], label="Lekhaka batch")
        return {
            offset + p["index"]: Verdict(hook=p["hook"], mechanism=p["mechanism"], result=p["result"], tradeoff=p["tradeoff"])
            for p in parsed
            if isinstance(p.get("index"), int) and 0 <= p["index"] < len(items)
            and all(isinstance(p.get(k), str) for k in ("hook", "mechanism", "result", "tradeoff"))
        }

    async def _write_opening(self, sections: list[list[ScoredItem]]) -> Opening:
        all_items = [item for section in sections for item in section]
        if not all_items:
            return _EMPTY_OPENING
        worth, quiet, noise = (len(s) for s in sections)
        lines = [f"This week: {worth} worth reading, {quiet} quiet signals, {noise} dismissed as noise.", ""]
        idx = 0
        for heading, items in zip(_SECTION_HEADINGS, sections):
            for s in items:
                lines.append(f"[{idx}] {s.raw.title} — {heading}")
                idx += 1

        async with _SEMAPHORE:
            response = await _CLIENT.chat(
                model=OLLAMA_MODEL,
                messages=[
                    {"role": "system", "content": self._opening_system},
                    {"role": "user", "content": "\n".join(lines)},
                ],
                think=False,
                format=_OPENING_RESPONSE_SCHEMA,
                options={"num_predict": 400},
            )
        parsed = parse_json_object(response["message"]["content"], label="Lekhaka opening")
        if parsed is None or not all(isinstance(parsed.get(k), str) for k in ("headline", "dek", "body")):
            return _EMPTY_OPENING
        return Opening(headline=parsed["headline"], dek=parsed["dek"], body=parsed["body"])


def _with_offsets(batches: list[list[ScoredItem]]) -> list[tuple[int, list[ScoredItem]]]:
    result = []
    offset = 0
    for batch in batches:
        result.append((offset, batch))
        offset += len(batch)
    return result


def _tldr(sections: list[list[ScoredItem]]) -> str:
    worth, quiet, noise = (len(s) for s in sections)
    total = worth + quiet + noise
    return (
        f"**TL;DR:** {total} items reviewed this week — {worth} worth your time, "
        f"{quiet} early quiet signals, {noise} flagged and dismissed as hype."
    )


def _item_line(s: ScoredItem, verdict: Verdict | None) -> list[str]:
    header = f"**[{s.raw.title}]({s.raw.url})** — *{s.raw.source}*"
    if verdict is not None:
        body = f"{verdict.hook} {verdict.mechanism} **Result:** {verdict.result} *Trade-off:* {verdict.tradeoff}"
    else:
        body = s.judge_reasoning or "No summary available."
    return ["", header, body]


def _assemble_digest(
    week: str,
    sections: list[list[ScoredItem]],
    verdicts: dict[int, Verdict],
    opening: Opening,
) -> str:
    parts = [f"# Viveka Weekly Digest — {week}", "", "> Signal over noise in agent systems, MCP, evals, and AI dev tools."]
    if opening.body:
        parts += ["", opening.body]
    parts += ["", _tldr(sections)]
    idx = 0
    for heading, subtitle, items in zip(_SECTION_HEADINGS, _SECTION_SUBTITLES, sections):
        if items:
            parts += ["", f"## {heading}", f"*{subtitle}*"]
        for s in items:
            parts += _item_line(s, verdicts.get(idx))
            idx += 1
    parts += ["", "---", _PEER_QUESTION, "", "*Generated by Viveka · [RSS](../feed.xml)*"]
    return "\n".join(parts)


def _assemble_linkedin_post(week: str, sections: list[list[ScoredItem]], verdicts: dict[int, Verdict]) -> str:
    all_items = [item for section in sections for item in section]
    ranked = sorted(enumerate(all_items), key=lambda pair: pair[1].composite, reverse=True)[:LINKEDIN_TOP_N]

    parts = ["This week in agent systems, MCP, evals & AI dev tools:", ""]
    for idx, s in ranked:
        verdict = verdicts.get(idx)
        text = f"{verdict.hook} {verdict.result}" if verdict is not None else (s.judge_reasoning or "")
        parts += [f"→ {text}", s.raw.url, ""]
    parts += [
        "Curated by Viveka — weekly signal, minus the hype.",
        f"Full digest: {REPO_URL}/blob/main/digests/{week}.md",
    ]
    return "\n".join(parts)
