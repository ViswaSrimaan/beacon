<p align="center">
  <img src="viveka-logo-300.jpg" alt="Viveka logo" width="96">
</p>

<h1 align="center">Viveka</h1>

<p align="center">An agentic weekly digest of the agent-systems / MCP / evals / AI-dev-tools ecosystem — signal over noise, running entirely on a local LLM via <a href="https://ollama.com">Ollama</a>.</p>

Most AI digests amplify whatever's loudest. Viveka's judge agent actively demotes hype and surfaces early, quiet signals instead — every digest is split into three sections:

- **Worth Reading** — curated picks worth your time
- **Quiet Signals** — real traction in specialist circles, not yet mainstream
- **Surface Noise** — hype demoted, with the specific reason named

## How it works

![Viveka pipeline: five sources feed Duta scouts, which dedupe and memory-filter into Nyaya the judge, which sections items for Lekhaka the writer, which outputs a digest, LinkedIn post, HTML page, and RSS feed](viveka-workflow.png)

One `viveka run` call moves through five stages, each with a distinct, single-purpose agent (or, where no judgment is needed, plain deterministic Python):

1. **Duta (scouts) fetch, concurrently.** Five source fetchers run in parallel via `asyncio.gather` — Hacker News, arXiv, GitHub (repo search sorted by stars, since GitHub has no real Trending API), Hugging Face Daily Papers, and five company blogs. RSS items pass an extra local-LLM classify pass first, so marketing posts never even reach the judge.
2. **Dedup and memory filter — both deterministic, no LLM.** Every item is embedded with a local sentence-transformer and checked two ways: against everything else fetched *this run* (catches five sources reporting the same story), and against everything published in the *last 4 weeks* (catches this week rehashing last week). Nothing here calls a model — cosine similarity is cheap and reliable, so it isn't wasted on an LLM.
3. **Nyaya (judge) scores what survives.** A local model rates each item on novelty, depth, signal, and hype, computes a composite score, and — critically — sorts it into a section rather than just ranking it. This is the actual differentiator: most digests either include an item or silently drop it. Nyaya explicitly *names* the items it's dismissing as hype (Surface Noise, with the reason stated), and separately calls out the ones with real but not-yet-mainstream traction (Quiet Signals) — so demoted items are visible and justified, not vanished.
4. **Lekhaka (writer) composes, twice.** First it writes a hook / mechanism / result / trade-off for each surviving item (ranked, capped per section so it can't collapse into a wall of text). Then, once, it writes an opening — headline, dek, body — for the issue as a whole, looking at every item's title together to name the actual theme of the week rather than a generic "here's this week's AI news."
5. **One generation pass, four outputs.** The same structured data is deterministically assembled into a Markdown digest (the archival source of record, committed to the repo), an RSS feed entry, a LinkedIn-ready plain-text post (no jargon, no markdown syntax, top items ranked by score), and a standalone HTML page with the full designed layout. No re-authoring per channel.

**Why this holds up as more than "just another AI newsletter":**

- **No API key, no per-token cost.** Every LLM call — classification, judging, writing — runs against a local Ollama model. The entire pipeline can run offline except for fetching sources.
- **Hype is demoted, not deleted.** A reader can see *what* got excluded and *why*, which is the actual signal-over-noise claim most digests only assert.
- **Judgment is structured, not prose.** Nyaya's scores and Lekhaka's verdicts are constrained by JSON schemas, not "please output valid JSON" hoping in a comment — this is what makes a small local model reliable enough to run unattended weekly, rather than truncating mid-response.
- **Memory is boring on purpose.** Cross-week dedup is plain embedding similarity in SQLite, not another LLM call asking "have I seen this before?" — cheaper, deterministic, and it can't hallucinate a duplicate.

## Naming

Viveka (विवेक, "discernment") and its agents follow Sanskrit naming, each mapped to the agent's function:

| Agent | Sanskrit | Meaning | Role |
|---|---|---|---|
| **Nyaya** | न्याय | Valid inference / justice | Judges each item — novelty, depth, signal, hype — and sorts it into a section |
| **Duta** | दूत | Messenger / envoy | Scouts a single source and returns candidate items |
| **Lekhaka** | लेखक | Scribe | Composes the digest, LinkedIn post, and HTML page from Nyaya's scored, sectioned items |

## Sources

**Aggregators**
- Hacker News (front page, keyword-filtered)
- arXiv (`cs.AI`, `cs.CL`, keyword-filtered)
- GitHub (Search API, keyword-filtered — GitHub has no official Trending API, so this is the closest stable equivalent)
- Hugging Face Daily Papers

**Company blogs** (pre-filtered by a local-LLM marketing/substantive classifier before reaching Nyaya)
- OpenAI, Google DeepMind, Microsoft Research, Mistral, AI2
- Anthropic and Meta AI are not currently included — neither publishes a working public RSS feed as of 2026-08-27; re-check periodically

## Running it

Requires [Ollama](https://ollama.com) running locally with a model pulled — no API key needed. Set the model tag in `src/viveka/config.py` (`OLLAMA_MODEL`).

```powershell
ollama serve                    # if not already running
.venv\Scripts\activate
uv sync --extra dev
viveka run                      # writes digests/<current-ISO-week>.{md,linkedin.txt,html} and feed.xml
viveka run --week 2026-W20      # target a specific week filename
viveka run --dry-run            # write files without recording items to memory — safe to re-run while iterating
```

Each run writes four files: `digests/<week>.md` (the archival digest, GitHub-flavored Markdown), `digests/<week>.linkedin.txt` (plain text, no markdown, ready to paste), `digests/<week>.html` (a standalone designed page), and a regenerated `feed.xml` at the repo root. Cross-week duplicate detection uses a local SQLite store (`viveka.db`, gitignored) with sentence-transformer embeddings.

## Stack

Python 3.14, `uv`, Ollama (local LLM, no API key), `httpx`, `pydantic`, `sentence-transformers` (dedup + memory), `feedgen` (RSS), `click` (CLI), SQLite (persistence). See `CLAUDE.md` for project conventions.

## License

MIT
