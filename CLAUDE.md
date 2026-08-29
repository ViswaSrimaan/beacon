# Viveka — Project Rules

## Stack
- Python 3.14.5; managed with uv
- Fall back to 3.13 only if a critical AI library lacks 3.14 wheels — do not fight ecosystem lag silently, flag it
- Local LLM via Ollama (official `ollama` Python SDK) — model `gemma4:latest`, no API key required
- Ollama must be running locally (`ollama serve`) with `gemma4:latest` pulled before running the pipeline
- SQLite for persistence (stdlib `sqlite3`)
- pytest + pytest-asyncio for testing

## Virtual Environment
- The project virtual environment lives at `.venv/` inside the viveka repo root
- **All Python commands must be run inside the virtual environment.**
  - Activate: `.venv\Scripts\activate` (Windows PowerShell) or `source .venv/bin/activate` (bash)
  - Or prefix every command with `uv run` which automatically uses `.venv`
- Never install packages globally. Always `uv add <package>` or `uv pip install <package>` inside the venv.

## Naming
- Agents follow Sanskrit naming — do not invent new names without asking first:
  - `NyayaAgent` — judge
  - `DutaAgent` — scout (base class); subclasses: `HNDuta`, `ArxivDuta`, `GithubTrendingDuta`, `HFPapersDuta`, `RSSBlogDuta`
  - `LekhakaAgent` — writer
- Class names use PascalCase: `NyayaAgent`, not `Nyaya_Agent`

## Conventions
- Type hints everywhere — no untyped function signatures
- Functions < 50 lines; split if longer
- All agent system prompts live in `src/viveka/agents/prompts/` as `.md` files
- Never inline a prompt longer than 5 lines in Python code
- Agent boundaries exchange Pydantic models (`RawItem`, `ScoredItem`, `Digest`, `Verdict`, `Opening`)
- Always pass `encoding="utf-8"` explicitly on `read_text`/`write_text` — prompt files contain Devanagari text, and Windows' default locale encoding (cp1252) either corrupts it silently or raises `UnicodeDecodeError`

## Forbidden
- Do not use LLM agents for deterministic steps — `dedup.py`, `memory.py`, `publisher.py`, and `html_renderer.py` are plain Python
- Do not add sources without updating `README.md`'s source list
- Do not commit `.venv/` — it is gitignored
- `publisher.py` writes the digest file and regenerates `feed.xml` only — it does not run `git commit`/`git push`. Publishing digests to the repo is a manual step unless explicitly asked to automate it.