from __future__ import annotations

import asyncio
import time
from pathlib import Path

from viveka.config import NYAYA_BATCH_SIZE, OLLAMA_MODEL
from viveka.json_parse import parse_json_array
from viveka.models import RawItem, ScoredItem
from viveka.ollama_client import CLIENT as _CLIENT
from viveka.ollama_client import SEMAPHORE as _SEMAPHORE

_PROMPT_PATH = Path(__file__).parent / "prompts" / "nyaya.md"

# Constrains generation to this shape via Ollama's structured-output support, so the model
# can't drift into markdown fences or chain-of-thought prose around the JSON.
_RESPONSE_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "index": {"type": "integer"},
            "novelty": {"type": "integer"},
            "depth": {"type": "integer"},
            "signal": {"type": "integer"},
            "hype": {"type": "integer"},
            "section": {"type": "string", "enum": ["worth_reading", "quiet_signals", "surface_noise"]},
            "reasoning": {"type": "string"},
        },
        "required": ["index", "novelty", "depth", "signal", "hype", "section", "reasoning"],
    },
}


class NyayaAgent:
    def __init__(self) -> None:
        self._system = _PROMPT_PATH.read_text(encoding="utf-8")

    async def judge(self, items: list[RawItem]) -> list[ScoredItem]:
        batches = [items[start:start + NYAYA_BATCH_SIZE] for start in range(0, len(items), NYAYA_BATCH_SIZE)]
        total = len(batches)
        print(f"[viveka] Nyaya: scoring {len(items)} items across {total} batches...")
        started = time.monotonic()
        scored: list[ScoredItem] = []
        tasks = [asyncio.create_task(self._judge_batch(b)) for b in batches]
        for done, task in enumerate(asyncio.as_completed(tasks), start=1):
            result = await task
            scored.extend(result)
            elapsed = time.monotonic() - started
            print(f"[viveka] Nyaya: batch {done}/{total} done ({elapsed:.0f}s elapsed, {len(scored)} items scored so far)")
        return scored

    async def _judge_batch(self, items: list[RawItem]) -> list[ScoredItem]:
        if not items:
            return []
        items_text = "\n\n".join(
            f"[{idx}] {i.title}\nSource: {i.source}\nSummary: {i.summary}"
            for idx, i in enumerate(items)
        )
        async with _SEMAPHORE:
            response = await _CLIENT.chat(
                model=OLLAMA_MODEL,
                messages=[
                    {"role": "system", "content": self._system},
                    {"role": "user", "content": f"Score these {len(items)} items:\n\n{items_text}"},
                ],
                think=False,
                format=_RESPONSE_SCHEMA,
                options={"num_predict": 4096},
            )
        scores = parse_json_array(response["message"]["content"], label="Nyaya batch")
        if len(scores) < len(items):
            print(f"[viveka] Nyaya batch: only {len(scores)}/{len(items)} items scored (response likely truncated).")
        result: list[ScoredItem] = []
        for s in scores:
            if not isinstance(s.get("index"), int) or not (0 <= s["index"] < len(items)):
                continue
            try:
                result.append(_to_scored_item(items[s["index"]], s))
            except (KeyError, TypeError, ValueError) as exc:
                print(f"[viveka] Nyaya batch: dropped one malformed score object ({exc}).")
        return result


def _to_scored_item(raw: RawItem, score: dict) -> ScoredItem:
    novelty, depth, signal, hype = score["novelty"], score["depth"], score["signal"], score["hype"]
    return ScoredItem(
        raw=raw,
        novelty=novelty,
        depth=depth,
        signal=signal,
        hype=hype,
        composite=float(novelty + depth + signal - hype),
        judge_reasoning=score.get("reasoning", ""),
        section=score["section"],
    )
