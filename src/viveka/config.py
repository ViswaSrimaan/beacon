HN_KEYWORDS: list[str] = [
    "agent", "mcp", "eval", "rag", "tool use", "claude", "cursor",
    "copilot", "llm", "multimodal", "embedding", "langchain",
    "langgraph", "openai", "gemini", "mistral", "agentic",
]

COMPANY_BLOGS: list[tuple[str, str]] = [
    # Anthropic and Meta AI dropped: no working public RSS feed found as of 2026-08-27
    # (both blogs are JS-rendered with no static feed path resolving). Re-check periodically.
    ("OpenAI", "https://openai.com/blog/rss.xml"),
    ("Google DeepMind", "https://deepmind.google/blog/rss.xml"),
    ("Microsoft Research", "https://www.microsoft.com/en-us/research/feed/"),
    ("Mistral", "https://mistral.ai/news/rss"),
    ("AI2", "https://allenai.org/blog?format=rss"),
]

ARXIV_KEYWORDS: list[str] = [
    "agent", "mcp", "evaluation", "rag", "tool use", "multi-agent", "retrieval",
]
ARXIV_CATEGORIES: list[str] = ["cs.AI", "cs.CL"]
ARXIV_MAX_RESULTS: int = 20

GITHUB_SEARCH_KEYWORDS: list[str] = [
    # GitHub's search API rejects queries with more than 5 AND/OR/NOT operators,
    # so this list is capped at 6 terms (5 ORs).
    "agent", "mcp", "agentic", "\"tool use\"", "rag", "multi-agent",
]
GITHUB_MAX_RESULTS: int = 15

# Most recent N items per RSS feed. A weekly digest doesn't need a feed's full 20-item
# backlog, and every extra item costs one more local-model classify call.
RSS_MAX_ITEMS_PER_FEED: int = 5

SIMILARITY_THRESHOLD: float = 0.85
LOOKBACK_WEEKS: int = 4
EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

# Nyaya scores items in batches rather than one giant call: a single response covering
# 100+ items would exceed a reasonable output token budget for a local model and truncate mid-JSON.
NYAYA_BATCH_SIZE: int = 12

# How many Ollama calls (RSS classify, Nyaya batches) may run concurrently. A local model
# under concurrent load can contend for RAM/GPU, so this is a small bound, not full parallelism.
OLLAMA_CONCURRENCY: int = 3

OLLAMA_MODEL: str = "gemma4:latest"
OLLAMA_HOST: str = "http://localhost:11434"

# Lekhaka writes a curated newsletter, not an exhaustive list. Handing it 100+ scored items
# in one prompt made it abandon the required template entirely in favor of a freeform
# summary, so each section is ranked by Nyaya's composite score and capped before it reaches Lekhaka.
LEKHAKA_WORTH_READING_MAX: int = 10
LEKHAKA_QUIET_SIGNALS_MAX: int = 15
LEKHAKA_SURFACE_NOISE_MAX: int = 15

# Lekhaka writes a hook/mechanism/result/trade-off per item (structured JSON); the document
# itself (headers, links, byline) is assembled deterministically in Python so a dropped or
# hallucinated link is structurally impossible. Batched for the same truncation-safety
# reason as Nyaya — kept small because each item is now a real paragraph (4 sentences,
# ~4x the length of the original single-sentence verdict), so the same num_predict
# ceiling holds far fewer items.
LEKHAKA_BLURB_BATCH_SIZE: int = 6

REPO_URL: str = "https://github.com/ViswaSrimaan/viveka"

# The LinkedIn-ready post pulls the top N items by composite score across all sections
# (no Viveka-internal section labels) rather than mirroring the full digest.
LINKEDIN_TOP_N: int = 8
