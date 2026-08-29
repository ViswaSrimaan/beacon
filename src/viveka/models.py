from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class RawItem(BaseModel):
    title: str
    url: str
    source: str
    published_at: datetime
    summary: str
    metadata: dict = {}


class ScoredItem(BaseModel):
    raw: RawItem
    novelty: int
    depth: int
    signal: int
    hype: int
    composite: float
    judge_reasoning: str
    section: Literal["worth_reading", "quiet_signals", "surface_noise"]


class Verdict(BaseModel):
    hook: str
    mechanism: str
    result: str
    tradeoff: str


class Opening(BaseModel):
    headline: str
    dek: str
    body: str


class Digest(BaseModel):
    week: str
    worth_reading: list[ScoredItem]
    quiet_signals: list[ScoredItem]
    surface_noise: list[ScoredItem]
    generated_at: datetime
    markdown: str = ""
    social_post: str = ""
    html: str = ""
    headline: str = ""
    dek: str = ""
