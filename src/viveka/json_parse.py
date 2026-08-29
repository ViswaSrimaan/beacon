from __future__ import annotations

import json
import re

_JSON_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)
_JSON_OBJECT_RE = re.compile(r"\{[^{}]*\}", re.DOTALL)


def parse_json_array(raw: str, *, label: str) -> list[dict]:
    """Parse a JSON array out of a local model's response, salvaging individual complete
    `{...}` objects if the array itself was cut off by an output-token limit. Never raises —
    worst case returns [] so one bad response doesn't crash the rest of an unattended run."""
    match = _JSON_ARRAY_RE.search(raw)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    salvaged: list[dict] = []
    for obj_match in _JSON_OBJECT_RE.finditer(raw):
        try:
            salvaged.append(json.loads(obj_match.group(0)))
        except json.JSONDecodeError:
            continue
    if not salvaged:
        print(f"[viveka] {label}: response had no parseable objects at all, lost: {raw[:200]!r}")
    return salvaged


def parse_json_object(raw: str, *, label: str) -> dict | None:
    """Parse a single JSON object out of a local model's response. Returns None (never
    raises) if nothing parseable is found, so the caller can fall back gracefully."""
    match = _JSON_OBJECT_RE.search(raw) or re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        print(f"[viveka] {label}: response had no parseable object at all, lost: {raw[:200]!r}")
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        print(f"[viveka] {label}: response looked like JSON but failed to parse, lost: {raw[:200]!r}")
        return None
