from __future__ import annotations

import asyncio

import ollama

from viveka.config import OLLAMA_CONCURRENCY, OLLAMA_HOST

CLIENT = ollama.AsyncClient(host=OLLAMA_HOST)
SEMAPHORE = asyncio.Semaphore(OLLAMA_CONCURRENCY)
