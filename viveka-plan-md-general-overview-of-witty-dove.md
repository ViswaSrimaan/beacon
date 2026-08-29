# Viveka — 3-Week Technical Build Plan

## Context

Viveka is an agentic AI digest pipeline: scout agents (Duta) fetch from ~18 sources, a judge agent (Nyaya) scores each item on novelty/depth/signal/hype, and a writer agent (Lekhaka) composes a 3-section weekly digest (Worth Reading / Surface Noise / Quiet Signals). The original 6-weekend plan is compressed into 3 full calendar weeks by merging every two weekends into one week.

**Current repo state:** Empty — only `viveka_plan.md`, `README.md`, `LICENSE`, `.gitignore` exist. Zero source code.

---

## Stack Decisions

| Axis | Decision | Rationale |
|---|---|---|
| Python | 3.14.5 (pin in pyproject.toml) | Latest stable; fall back to 3.13 only if a critical lib lacks wheels |
| Package manager | `uv` | Fast, lockfile-based, as specified in plan |
| Claude models | Haiku (`claude-haiku-4-5-20251001`) for Duta scouts; Sonnet (`claude-sonnet-4-6`) for Nyaya + Lekhaka | Cost vs. quality tradeoff |
| HTTP | `httpx` (async) | Native async, same interface sync/async |
| Embeddings | `sentence-transformers` with `all-MiniLM-L6-v2` (local) | Zero API cost, 384-dim, cosine sim threshold 0.85 |
| RSS generation | `feedgen` | Lightweight, well-maintained |
| CLI | `click` | Ergonomic, standard |
| Data models | `pydantic` v2 | Typed throughout; agent boundaries exchange Pydantic models |
| Persistence | `sqlite3` (stdlib) | No extra dep; schema below |
| Testing | `pytest` + `pytest-asyncio` | Async test support |

---

## Data Models (Pydantic, used across all agent boundaries)

Defined in `src/viveka/models.py`:

```python
class RawItem(BaseModel):
    title: str
    url: str
    source: str                    # "hn", "arxiv", "github", "anthropic_blog", etc.
    published_at: datetime
    summary: str                   # 200–400 char Haiku-generated summary
    metadata: dict = {}

class ScoredItem(BaseModel):
    raw: RawItem
    novelty: int                   # 1–5
    depth: int                     # 1–5
    signal: int                    # 1–5
    hype: int                      # 1–5 (1=grounded, 5=pure marketing)
    composite: float               # derived: (novelty*1.5 + depth*1.5 + signal) / 4 - hype*0.5
    judge_reasoning: str
    section: Literal["worth_reading", "quiet_signals", "surface_noise"]

class Digest(BaseModel):
    week: str                      # ISO week: "2026-W21"
    worth_reading: list[ScoredItem]
    quiet_signals: list[ScoredItem]
    surface_noise: list[ScoredItem]
    generated_at: datetime
```

**Section assignment from composite score (evaluated in order — first match wins):**
1. `surface_noise`: hype ≥ 4 AND signal < 4 → always surface noise regardless of composite
2. `worth_reading`: composite ≥ 3.0 (catches "loud + substantive": hype ≥ 4 AND signal ≥ 4 lands here)
3. `quiet_signals`: 2.0 ≤ composite < 3.0 AND signal ≥ 3
4. `surface_noise`: composite < 2.0 (catch-all)

---

## SQLite Schema (`src/viveka/memory.py`)

```sql
CREATE TABLE IF NOT EXISTS items (
    id           TEXT PRIMARY KEY,    -- SHA256 of URL
    url          TEXT NOT NULL UNIQUE,
    title        TEXT NOT NULL,
    source       TEXT NOT NULL,
    digest_week  TEXT NOT NULL,
    section      TEXT NOT NULL,
    embedding    BLOB,                -- raw float32 bytes: array.astype(np.float32).tobytes() on write, np.frombuffer(blob, dtype=np.float32) on read
    surfaced_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS digests (
    week                  TEXT PRIMARY KEY,
    generated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    worth_reading_count   INTEGER,
    surface_noise_count   INTEGER,
    quiet_signals_count   INTEGER
);
```

Memory check: compute cosine similarity between incoming item embedding and all items surfaced in past 4 weeks. If similarity > 0.85 with any past item → skip.

---

## Repo Layout (final state)

```
viveka/
├── CLAUDE.md
├── README.md
├── LICENSE
├── pyproject.toml                   # uv-managed, Python 3.14
├── src/viveka/
│   ├── __init__.py
│   ├── models.py                    # Pydantic models: RawItem, ScoredItem, Digest
│   ├── config.py                    # COMPANY_BLOGS list, keyword lists, thresholds
│   ├── orchestrator.py              # Main weekly pipeline
│   ├── agents/
│   │   ├── duta.py                  # DutaAgent base class + per-source subclasses
│   │   ├── nyaya.py                 # NyayaAgent — judge with self-correction
│   │   ├── lekhaka.py               # LekhakaAgent — 3-section writer
│   │   └── prompts/
│   │       ├── duta_hn.md
│   │       ├── duta_company_blog.md # Haiku pre-filter prompt
│   │       ├── nyaya.md             # Full rubric
│   │       └── lekhaka.md
│   ├── sources/
│   │   ├── hn.py                    # HN Algolia API
│   │   ├── arxiv.py                 # arXiv API
│   │   ├── github_trending.py       # GitHub Trending scrape
│   │   ├── hf_papers.py             # Hugging Face Daily Papers
│   │   └── rss.py                   # Generic RSS reader + Haiku pre-filter
│   ├── memory.py                    # SQLite + embedding dedup
│   ├── publisher.py                 # Git commit + feedgen RSS
│   └── cli.py                       # `viveka run --week 2026-W21`
├── digests/
│   └── 2026-W21.md                  # First real digest (end of Week 1)
├── feed.xml
├── evals/
│   ├── methodology.md
│   └── results.md
├── notes/
│   └── insights.md                  # gitignored; raw material for LinkedIn posts
├── tests/
│   ├── test_sources.py
│   ├── test_nyaya.py
│   └── test_memory.py
└── .github/workflows/
    └── weekly.yml                   # cron: '30 23 * * 6' (Sunday 05:00 IST)
```

---

## Week 1: Foundation + First Real Pipeline (Days 1–7)

**Goal:** Working HN → Lekhaka → digest pipeline; real Claude API calls.

### Day 1–2: Scaffold + HN Source

**Files to create:**
- `CLAUDE.md` — project rules (naming, conventions, forbidden patterns)
- `pyproject.toml` — uv project, Python 3.13, dependencies below
- `src/viveka/__init__.py`
- `src/viveka/models.py` — RawItem, ScoredItem, Digest
- `src/viveka/sources/hn.py`

**pyproject.toml dependencies:**
```toml
[project]
name = "viveka"
version = "0.1.0"
requires-python = ">=3.14"
dependencies = [
    "anthropic>=0.40",
    "httpx>=0.27",
    "feedgen>=1.0",
    "click>=8.1",
    "pydantic>=2.0",
    "sentence-transformers>=3.0",
    "numpy>=1.26",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-asyncio>=0.23", "respx>=0.21"]

[project.scripts]
viveka = "viveka.cli:cli"
```

**Local secrets:** `ANTHROPIC_API_KEY` must be set in the environment before running. For local dev, export it in your shell (`export ANTHROPIC_API_KEY=sk-...`) or create a `.env` file in the repo root and load it with `python-dotenv` added as an optional dev dependency. Never commit `.env` — add it to `.gitignore`.

**HN source (`sources/hn.py`):**
- Endpoint: `https://hn.algolia.com/api/v1/search_by_date?tags=front_page&hitsPerPage=100`
- Filter: title/story_text contains any of: `["agent", "mcp", "eval", "rag", "tool use", "claude", "cursor", "copilot", "llm", "multimodal", "embedding", "langchain", "langgraph", "openai", "gemini", "mistral"]`
- Returns: `list[RawItem]` with summary = first 300 chars of story text or title

### Day 3–4: Lekhaka Agent + CLI + First Digest

**Files to create:**
- `src/viveka/agents/lekhaka.py` — LekhakaAgent
- `src/viveka/agents/prompts/lekhaka.md` — writer system prompt
- `src/viveka/cli.py` — click CLI

**LekhakaAgent:** Calls `claude-sonnet-4-6` with the list of scored items and produces the 3-section markdown digest. At Week 1 there's no Nyaya yet — pass raw items directly with a simplified prompt that just produces "Worth Reading."

**CLI:**
```
viveka run --week 2026-W21   # run full pipeline for given week
viveka run                   # use current ISO week
```

**Deliverable:** `digests/2026-W21.md` committed to repo.

### Day 5–7: arXiv + RSS Sources + DutaAgent Base

**Files to create:**
- `src/viveka/sources/arxiv.py`
- `src/viveka/sources/rss.py`
- `src/viveka/agents/duta.py` — DutaAgent base class

**arXiv source (`sources/arxiv.py`):**
- Endpoint: `https://export.arxiv.org/api/query?search_query=cat:cs.AI+OR+cat:cs.CL+AND+...&max_results=50&sortBy=submittedDate`
- Keywords: `agent, mcp, evaluation, rag, tool use, multi-agent, retrieval`
- Haiku summarizes abstract → 200-char summary in RawItem

**RSS source (`sources/rss.py`):**
- Uses `httpx` to fetch feed XML, `xml.etree.ElementTree` to parse (no extra dep)
- Company blog URLs defined in `src/viveka/config.py` as a list
- Haiku pre-filter: classify each post `[substantive | marketing | mixed]`
- Only `substantive` and `mixed` pass to the next stage
- Haiku prompt lives in `agents/prompts/duta_company_blog.md`

**DutaAgent:**
```python
class DutaAgent:
    async def fetch(self) -> list[RawItem]: ...  # override per source
    async def run(self) -> list[RawItem]: ...     # fetch + summarize
```

---

## Week 2: Multi-Source + Nyaya Judge (Days 8–14)

**Goal:** All Tier 1 sources running in parallel; Nyaya produces the 3-section split.

### Day 8–9: GitHub + HF Sources + Deduplicator

**Files to create:**
- `src/viveka/sources/github_trending.py`
- `src/viveka/sources/hf_papers.py`
- Add deduplication logic to `src/viveka/memory.py` (pre-memory, URL-hash first pass)

**GitHub Trending (`sources/github_trending.py`):**
- Scrape `https://github.com/trending/python?since=weekly` with `httpx`
- Filter repos: description contains AI keywords
- Return: title = "repo_name", url = GitHub URL, summary = description + star count

**HF Daily Papers (`sources/hf_papers.py`):**
- Endpoint: `https://huggingface.co/api/daily_papers?date=YYYY-MM-DD`
- Returns JSON list of papers with title, abstract, upvotes
- Filter: upvotes ≥ 5 OR title matches keywords
- Haiku summarizes abstract

**Pre-memory dedup (fast pass before embeddings):**
- URL SHA256 → check against existing items in SQLite
- Exact duplicate? Skip immediately.
- Title similarity (Levenshtein ratio > 0.9)? Flag for embedding check.

### Day 10–11: Nyaya Judge Agent

**Files to create:**
- `src/viveka/agents/nyaya.py` — NyayaAgent
- `src/viveka/agents/prompts/nyaya.md` — scoring rubric

**Nyaya rubric in `prompts/nyaya.md`:**
```
Score each item on four dimensions (1–5 each):
- novelty: Is this new information not yet widely reported?
- depth: Does it have technical substance, original research, or novel insight?
- signal: Relevance specifically to agent systems, MCP, evals, AI dev tools?
- hype: 1=grounded technical, 5=pure marketing or social media noise

Rules:
1. At least 25% of items MUST score hype ≥ 4 (or you are being too lenient).
2. At least 20% of items MUST have composite < 2.0.
3. Distinguish "loud AND substantive" from "loud AND shallow".
   A major model release = high signal + low hype. A pricing post = low signal + high hype.

Return JSON array, one object per item.
```

**Self-correction loop in NyayaAgent:**
```python
scores = await judge_batch(items)
if sum(1 for s in scores if s.composite < 2.0) < len(items) * 0.2:
    scores = await judge_batch(items, strict=True)  # re-run with stricter prompt suffix
```

### Day 12–14: Orchestrator + Full 3-Section Pipeline

**Files to create:**
- `src/viveka/orchestrator.py` — main pipeline
- Update `src/viveka/agents/lekhaka.py` — consume ScoredItem list, produce 3 sections
- Update `src/viveka/agents/prompts/lekhaka.md` — 3-section output format

**Orchestrator flow:**
```python
async def run_pipeline(week: str) -> Digest:
    # 1. Parallel Duta fetch (return_exceptions=True so one failed source doesn't abort the pipeline)
    raw_results = await asyncio.gather(
        HNDuta().run(),
        ArxivDuta().run(),
        GithubTrendingDuta().run(),
        HFPapersDuta().run(),
        *[RSSBlogDuta(name, url).run() for name, url in COMPANY_BLOGS],
        return_exceptions=True,
    )
    all_items = [
        item
        for batch in raw_results
        if not isinstance(batch, Exception)
        for item in batch
    ]
    # Log any source failures without halting
    for result in raw_results:
        if isinstance(result, Exception):
            logger.error("Source fetch failed: %s", result)

    # 2. Pre-dedup (URL hash)
    unique_items = dedup_by_url(all_items)

    # 3. Memory check (embedding similarity vs. past 4 weeks)
    novel_items = memory.filter_seen(unique_items)

    # 4. Nyaya judge
    scored_items = await NyayaAgent().score(novel_items)

    # 5. Lekhaka write
    digest = await LekhakaAgent().compose(scored_items, week)

    return digest
```

**Deliverable:** Full 3-section digest with all Tier 1 sources.

---

## Week 3: Memory, RSS, Automation, Launch (Days 15–21)

**Goal:** Subscribable RSS + automated weekly run + public launch with evals.

### Day 15–16: Memory Layer (Embedding Dedup)

**File to complete:** `src/viveka/memory.py`

**Embedding similarity check:**
```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

def embed(text: str) -> np.ndarray:
    return model.encode(text, normalize_embeddings=True)

def filter_seen(items: list[RawItem], lookback_weeks: int = 4) -> list[RawItem]:
    past = load_embeddings_from_last_n_weeks(lookback_weeks)
    novel = []
    for item in items:
        emb = embed(item.title + " " + item.summary[:200])
        similarities = past @ emb  # dot product on normalized vectors = cosine sim
        if similarities.max() < 0.85:
            novel.append(item)
    return novel

def record(digest: Digest) -> None:
    # INSERT all items with their embeddings into SQLite
```

### Day 17–18: Publisher (Git + RSS)

**File to create:** `src/viveka/publisher.py`

**RSS generation with feedgen:**
```python
from feedgen.feed import FeedGenerator

def generate_rss(digests_dir: Path, output: Path) -> None:
    fg = FeedGenerator()
    fg.id("https://github.com/viswasrimaan/viveka")
    fg.title("Viveka — Signal vs Noise in Agent Systems")
    fg.link(href="https://github.com/viswasrimaan/viveka", rel="alternate")
    fg.description("Weekly agentic digest: Worth Reading, Surface Noise, Quiet Signals")
    for digest_file in sorted(digests_dir.glob("*.md"), reverse=True)[:10]:
        fe = fg.add_entry()
        fe.id(digest_file.stem)
        fe.title(digest_file.stem)
        fe.link(href=f"https://github.com/viswasrimaan/viveka/blob/main/digests/{digest_file.name}")
        fe.content(digest_file.read_text(), type="text")
    fg.rss_file(str(output))
```

**Git commit in publisher.py** uses `subprocess.run(["git", "add", ...], check=True)` — never uses gitpython to avoid extra dep.

### Day 19: GitHub Actions

**File to create:** `.github/workflows/weekly.yml`

```yaml
name: Weekly Digest
on:
  schedule:
    - cron: '30 23 * * 6'   # Sunday 05:00 IST = Saturday 23:30 UTC
  workflow_dispatch:          # manual override

jobs:
  digest:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          token: ${{ secrets.GITHUB_TOKEN }}
      - uses: astral-sh/setup-uv@v3
      - run: uv sync
      - run: uv run viveka run
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
      - run: |
          git config user.name "viveka-bot"
          git config user.email "bot@viveka"
          git add digests/ feed.xml evals/results.md
          git diff --staged --quiet || git commit -m "digest: $(date +%Y-W%V)"
          git push
        # NOTE: If main has branch protection rules requiring PRs, the push above will fail.
        # Either disable branch protection for the bot, or replace GITHUB_TOKEN with a
        # PAT stored as a repo secret (e.g. secrets.BOT_PAT) that has bypass permissions.
```

### Day 20: Evals + README Polish

**Files to create/update:**
- `evals/methodology.md` — scoring criteria, what each metric means
- `evals/results.md` — week-by-week table (fill in Week 1 digest manually)
- `README.md` — full story: naming section, architecture, setup, how to subscribe

**README must include:**
1. The differentiator story (§2 of viveka_plan.md verbatim)
2. Sanskrit naming table (Viveka, Nyaya, Duta, Lekhaka)
3. Architecture diagram (ASCII from viveka_plan.md §3.1)
4. Setup: `uv sync && export ANTHROPIC_API_KEY=... && viveka run`
5. Source list (Tier 1/2/3)
6. Link to `evals/methodology.md`
7. RSS subscription instructions

### Day 21: Custom Claude Code Sub-Agents + Final Polish

**Files to create:**
- `.claude/agents/prompt-reviewer.md` — reviews prompts in `agents/prompts/` for clarity
- `.claude/agents/digest-qa.md` — checks each digest for 3 sections, reasons in Surface Noise, citations

**Tests to write (priority order):**
1. `tests/test_sources.py` — mock HTTP, verify HN/arXiv keyword filter logic
2. `tests/test_nyaya.py` — verify self-correction triggers when < 20% items score low
3. `tests/test_memory.py` — verify embedding similarity threshold correctly filters dupes

**Deliverable:** Public launch commit. `viveka` CLI works. RSS live. Eval scores published.

---

## Critical Files (ordered by build sequence)

| Build order | File | What it enables |
|---|---|---|
| 1 | `pyproject.toml` | Project exists |
| 2 | `CLAUDE.md` | Code discipline enforced |
| 3 | `src/viveka/models.py` | All agents share a type contract |
| 4 | `src/viveka/sources/hn.py` | First data |
| 5 | `src/viveka/agents/prompts/lekhaka.md` | Writer prompt |
| 6 | `src/viveka/agents/lekhaka.py` | First real Claude call |
| 7 | `src/viveka/cli.py` | Runnable |
| 8 | `src/viveka/sources/arxiv.py` + `rss.py` | Source expansion |
| 9 | `src/viveka/agents/prompts/nyaya.md` | Judge rubric |
| 10 | `src/viveka/agents/nyaya.py` | The differentiator |
| 11 | `src/viveka/orchestrator.py` | Full pipeline |
| 12 | `src/viveka/memory.py` | Dedup + history |
| 13 | `src/viveka/publisher.py` | RSS + git |
| 14 | `.github/workflows/weekly.yml` | Automation |

---

## Key Failure Modes to Guard Against (from plan §10)

1. **Nyaya yes-man:** Self-correction loop in `NyayaAgent` (see Day 10–11) forces redistribution.
2. **Hype-bias inversion:** Nyaya prompt explicitly distinguishes "loud + substantive" from "loud + shallow." Major model releases = low hype, high signal.
3. **Agent inflation:** Memory and Publisher are deterministic Python, not LLM agents. Deduplicator is a function, not an agent.
4. **Source lock-in:** No Tier 2 sources until Week 3 evals show coverage gaps.
5. **Skipping weeks:** GitHub Actions cron runs even without manual review.

---

## Verification

End-to-end test after each week:

**Week 1:** `uv run viveka run --week 2026-W21` → `digests/2026-W21.md` exists with HN items.

**Week 2:** Same command → digest has all 3 sections, items from multiple sources, Nyaya scores in metadata.

**Week 3:** `uv run viveka run` → digest + `feed.xml` updated, git commit made. Run `pytest tests/` all green.
