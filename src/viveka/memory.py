from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from viveka.config import EMBEDDING_MODEL, LOOKBACK_WEEKS, SIMILARITY_THRESHOLD
from viveka.models import RawItem

_DB_PATH = Path("viveka.db")
_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS seen_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                title TEXT NOT NULL,
                week TEXT NOT NULL,
                embedding BLOB NOT NULL,
                recorded_at TEXT NOT NULL
            )
            """
        )
        yield conn
        conn.commit()
    finally:
        conn.close()


def filter_unseen(items: list[RawItem], current_week: str) -> list[RawItem]:
    if not items:
        return items
    embeddings = _get_model().encode([f"{i.title} {i.summary}" for i in items], normalize_embeddings=True)
    with _connect() as conn:
        recent = _recent_embeddings(conn, current_week)
    return [item for item, emb in zip(items, embeddings) if not _matches_any(emb, recent)]


def record_items(items: list[RawItem], week: str) -> None:
    if not items:
        return
    embeddings = _get_model().encode([f"{i.title} {i.summary}" for i in items], normalize_embeddings=True)
    now = datetime.now(tz=timezone.utc).isoformat()
    with _connect() as conn:
        conn.executemany(
            "INSERT INTO seen_items (url, title, week, embedding, recorded_at) VALUES (?, ?, ?, ?, ?)",
            [
                (item.url, item.title, week, emb.astype(np.float32).tobytes(), now)
                for item, emb in zip(items, embeddings)
            ],
        )


def forget_week(week: str) -> int:
    """Delete all rows recorded for one week. Useful when re-testing the same week
    repeatedly (e.g. with --dry-run turned off by mistake) without waiting out LOOKBACK_WEEKS."""
    with _connect() as conn:
        cursor = conn.execute("DELETE FROM seen_items WHERE week = ?", (week,))
        return cursor.rowcount


def _recent_embeddings(conn: sqlite3.Connection, current_week: str) -> list[np.ndarray]:
    weeks = _lookback_week_strings(current_week, LOOKBACK_WEEKS)
    placeholders = ",".join("?" for _ in weeks)
    rows = conn.execute(f"SELECT embedding FROM seen_items WHERE week IN ({placeholders})", weeks).fetchall()
    return [np.frombuffer(row[0], dtype=np.float32) for row in rows]


def _matches_any(embedding: np.ndarray, recent: list[np.ndarray]) -> bool:
    return any(float(np.dot(embedding, other)) >= SIMILARITY_THRESHOLD for other in recent)


def _lookback_week_strings(current_week: str, weeks: int) -> list[str]:
    # Approximates 52 weeks/year; fine for a lookback filter, not for exact ISO week math.
    year, week = (int(part) for part in current_week.replace("W", "").split("-"))
    result = []
    for _ in range(weeks + 1):
        result.append(f"{year}-W{week:02d}")
        week -= 1
        if week < 1:
            year -= 1
            week = 52
    return result
