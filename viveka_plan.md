# Viveka — v1 Build Plan

> An agentic signal-vs-noise filter for the agent-systems / MCP / evals / AI-dev-tools ecosystem.
> Author: Mrityunjay
> Stack: API-based (Claude), Python, GitHub-hosted output, RSS distribution.

---

## 0. Locked Decisions (do not relitigate)

| Axis | Decision |
|---|---|
| **Project name** | Viveka (Sanskrit: discernment, the faculty of separating real from illusory) |
| **Niche** | Agent systems, MCP, evals, AI dev tools (Claude Code, Cursor, Copilot, etc.) |
| **Output** | Markdown digest published weekly to a public GitHub repo |
| **Distribution v1** | Public repo + RSS feed (no email, no site) |
| **Distribution v2** | Static site on GitHub Pages (after v1 ships 4 weekly digests) |
| **LLM** | Claude API (Sonnet for most agents, Haiku for cheap scanning) |
| **Persistence** | SQLite for state (dedup, history), local files for content cache |
| **Schedule** | Weekly digest, ideally Sunday morning IST |
| **Repo name** | `viveka` (verify availability; fall back to `viveka-project` if taken — NOT `viveka-ai`) |
| **License** | MIT (max adoption signal) |

---

## 1. Naming Philosophy

Viveka and its sub-agents follow a single naming scheme drawn from Sanskrit philosophical and literary tradition. Each name maps to the function of the component:

| Component | Name | Sanskrit meaning | Why it fits |
|---|---|---|---|
| **Viveka** | विवेक | Discernment; separating real from illusory | The whole system exists to discern signal from hype |
| **Nyaya** (judge agent) | न्याय | Justice / valid inference; the Indian school of logic | The judge's job is rigorous, principled evaluation |
| **Duta** (scout agent) | दूत | Dispatched messenger / envoy | Scouts are sent out to a source and return with what they found |
| **Lekhaka** (writer agent) | लेखक | Scribe / writer | The writer composes the weekly digest |

Use this scheme in the README's "Naming" section verbatim. Thoughtful naming is rare in open-source AI projects and will draw engagement on its own.

---

## 2. The "Why This Isn't Just Another AI Newsletter" Story

This is the differentiator you tell on LinkedIn. Memorize it.

> Most AI digests amplify whatever's loudest. Viveka does the opposite — its Nyaya judge agent demotes hype reposts and surfaces quiet signals from niche communities. The output has three sections: **Worth Reading**, **Surface Noise** (named and dismissed with reasons), and **Quiet Signals** (gaining traction in specialist circles but not yet mainstream).

Three sections matter because:
- **Worth Reading** = high-quality curated picks (table stakes)
- **Surface Noise** = the *active demotion* nobody else does (your edge)
- **Quiet Signals** = early-detection of trends (your taste signal)

Every digest must have all three or it's not Viveka — it's just another newsletter.

---

## 3. System Architecture

### 3.1 High-level flow

```
       ┌─────────────────────────────────────────────────────────┐
       │                  VIVEKA ORCHESTRATOR                    │
       │  (the main agent loop — runs once per week)             │
       └────────────────────────┬────────────────────────────────┘
                                │
              ┌─────────────────┼─────────────────┐
              ▼                 ▼                 ▼
        ┌──────────┐      ┌──────────┐      ┌──────────┐
        │ Duta     │      │ Duta     │      │ Duta     │   (parallel scout sub-agents)
        │ HN       │      │ arXiv    │      │ GitHub   │
        └────┬─────┘      └────┬─────┘      └────┬─────┘
             │                 │                 │
             └────────┬────────┴─────────────────┘
                      ▼
              ┌────────────────┐
              │ Deduplicator   │   (cluster items reporting same story)
              └───────┬────────┘
                      ▼
              ┌────────────────┐
              │  Nyaya judge   │   (the differentiator — scores each item)
              │  - novelty     │
              │  - depth       │
              │  - signal      │
              │  - hype level  │
              └───────┬────────┘
                      ▼
              ┌────────────────┐
              │ Memory check   │   (already covered in past 4 weeks?)
              └───────┬────────┘
                      ▼
              ┌────────────────┐
              │ Lekhaka writer │   (composes the 3-section digest)
              └───────┬────────┘
                      ▼
              ┌────────────────┐
              │ Publisher      │   (commit to repo, update RSS)
              └────────────────┘
```

### 3.2 Agent responsibilities

| Agent | Role | Model | Tools |
|---|---|---|---|
| **Orchestrator** | Run the weekly pipeline; coordinate sub-agents | Sonnet | All — dispatches sub-agents |
| **Duta (×N)** | Fetch & summarize from one source | Haiku | Web fetch / API client for that source |
| **Deduplicator** | Cluster items that report the same underlying story | Sonnet | Read scout outputs |
| **Nyaya** | Score each cluster on novelty/depth/signal/hype | Sonnet | Read; may web-fetch the original for verification |
| **Memory** | Check vs. past 4 weeks; flag repeats | (Python, not LLM) | SQLite read |
| **Lekhaka** | Compose the 3-section markdown digest | Sonnet | Read scored items |
| **Publisher** | Commit to repo, regenerate RSS | (Python, not LLM) | Git, RSS lib |

> **Design note:** Not every step needs to be an LLM agent. Memory and Publisher are deterministic — keep them as Python code. Use agents *only* where judgment is required. This is a common mistake (everything becomes an agent) that adds cost without value.

### 3.3 Why this is properly agentic (the markers we need to hit)

| Marker | Where it lives in Viveka |
|---|---|
| Multi-step autonomy | Orchestrator decides which Duta agents to dispatch, in what order, retries on failure |
| Tool use | Web fetch, API calls (HN, arXiv, GitHub), Git, RSS |
| Memory / state | SQLite tracking what's been surfaced; embeddings for similarity |
| Multi-agent coordination | Orchestrator + N Duta scouts + Nyaya judge + Lekhaka writer with distinct system prompts |
| Self-correction | If Nyaya's scores look incoherent (all 9/10), trigger re-judge with stricter criteria |
| Evaluation | Manual scoring for first 4 weeks, published in repo (your killer differentiator) |

Six markers. We hit all six. This is what makes Viveka legit on a portfolio.

---

## 4. Source List for v1 (Bounded)

The strict rule: **fewer, better sources beat more, noisier ones.**

### Tier 1 — Aggregators (always pull)
- **Hacker News** front page + filter by "AI/agents/MCP" keyword score
- **arXiv** cs.AI, cs.CL — filter by keywords (agent, MCP, eval, RAG, tool use)
- **GitHub Trending** (daily/weekly) in Python + filter for AI keywords
- **Hugging Face Daily Papers** — community-voted, often catches things before arXiv buzz

### Tier 1 — Official company blogs (always pull, but pre-filter for substance)
- **Anthropic** (RSS) — models, alignment research, Claude Code updates
- **OpenAI** (RSS) — models, research, product launches
- **Google DeepMind** (RSS) — research-heavy, agent/RL output
- **Google Research** (RSS) — broader AI research
- **Meta AI** (RSS) — LLaMA, agent research, open-source models
- **Microsoft Research** (RSS) — substantive, less marketing-heavy
- **IBM Research** (RSS) — agentic AI, enterprise patterns
- **Mistral** (RSS) — open-weight model releases
- **Cohere** (RSS) — enterprise + research blend
- **AI2 (Allen Institute)** (RSS) — strong on evals & openness

> **Critical design note for company-blog Duta agents:** these are the loudest sources. Without filtering, they will flood the pipeline with marketing posts ("we updated our pricing," "new feature in our dashboard"). Each company-blog Duta MUST include a cheap Haiku-powered pre-filter that classifies each post as `[substantive | marketing | mixed]` *before* it reaches Nyaya. Only `substantive` and `mixed` pass through. This is the **two-stage filter pattern**: cheap triage with Haiku, expensive judgment with Sonnet. Talk about this in your LinkedIn writeup — it's a real engineering decision, not boilerplate.

### Tier 2 (curated)
- Simon Willison's blog (RSS)
- Latent Space podcast/newsletter (RSS)
- Lil'Log (Lilian Weng) (RSS)
- The Pragmatic Engineer AI posts (RSS)
- 1-2 niche researcher blogs in the agent space

### Tier 3 (for "quiet signals")
- GitHub repos with growing stars in agent/MCP space (use GitHub Trending API filtered)
- Hacker News *new* (not just front page) — agent-related posts with low score but high comment ratio

Total ≈ 18-20 sources for v1. Add more in v2 once the pipeline is stable.

### Parked for v2 (do not add now)
- DAIR.AI Papers of the Week
- alphaXiv
- Papers With Code
- IEEE Xplore (only if evals show rigor gap)
- Reddit r/MachineLearning, r/LocalLLaMA

---

## 5. Repo Layout

```
viveka/
├── README.md                  # The story + naming + how to read digests
├── LICENSE                    # MIT
├── pyproject.toml             # uv-managed
├── src/viveka/
│   ├── __init__.py
│   ├── orchestrator.py        # Main agent loop
│   ├── agents/
│   │   ├── duta.py            # Scout sub-agents
│   │   ├── nyaya.py           # Judge agent (the differentiator)
│   │   ├── lekhaka.py         # Writer agent
│   │   └── prompts/           # System prompts as .md files
│   │       ├── nyaya.md
│   │       ├── lekhaka.md
│   │       └── duta_hn.md
│   ├── sources/
│   │   ├── hn.py
│   │   ├── arxiv.py
│   │   ├── github.py
│   │   └── rss.py             # Generic RSS reader for blog sources
│   ├── memory.py              # SQLite + embeddings
│   ├── publisher.py           # Git commit + RSS feed gen
│   └── cli.py                 # `viveka run --week 2026-W20`
├── digests/                   # The actual output, version-controlled
│   ├── 2026-W20.md
│   ├── 2026-W21.md
│   └── ...
├── feed.xml                   # Auto-generated RSS, served via GitHub Pages
├── evals/
│   ├── manual_scores.md       # Your weekly judgments
│   └── methodology.md         # How you score (transparency)
├── tests/
└── .github/workflows/
    └── weekly.yml             # GitHub Actions: run pipeline every Sunday
```

---

## 6. Milestone Plan — Weekend-Sized Chunks

Each milestone ends with **something working you can show**. No half-finished pipelines spanning weekends.

### Weekend 1: "The Skeleton Walks"
**Goal:** Manually run a digest end-to-end with ONE source and a fake writer.
- [ ] Initialize repo, README with the story and naming section
- [ ] Build `sources/hn.py` — fetch HN top stories, filter by keywords
- [ ] Stub a Lekhaka that produces a markdown digest from hand-picked items
- [ ] Commit a hand-curated `2026-W20.md` to `digests/`
- [ ] **Deliverable:** A real digest in the repo. Not agentic yet — just plumbing.

### Weekend 2: "First Agent"
**Goal:** Replace the stubbed Lekhaka with a real Claude API call.
- [ ] Wire up Claude API (Sonnet) for the Lekhaka agent
- [ ] Move the writer prompt into `prompts/lekhaka.md`
- [ ] Run end-to-end: HN fetch → Lekhaka → markdown digest
- [ ] **Deliverable:** Second digest, this one LLM-generated. Compare quality.

### Weekend 3: "The Dutas Multiply"
**Goal:** Add arXiv and GitHub sources, run Duta agents in parallel.
- [ ] Build `sources/arxiv.py` and `sources/github.py`
- [ ] Build Duta sub-agents (one per source) using `asyncio.gather` for parallelism
- [ ] Each Duta returns a structured JSON of candidate items
- [ ] Lekhaka now consumes outputs from all Dutas
- [ ] **Deliverable:** Third digest, richer source coverage.

### Weekend 4: "Nyaya"
**Goal:** Build the differentiator — the judge agent that produces 3-section output.
- [ ] Design Nyaya rubric: novelty (1-5), depth (1-5), hype-level (1-5), niche-signal (1-5)
- [ ] Build Nyaya agent with the rubric in its system prompt
- [ ] Build deduplicator (simple: ask LLM to cluster items with same URL or same title-similarity)
- [ ] Update Lekhaka to use 3 sections: Worth Reading, Surface Noise, Quiet Signals
- [ ] **Deliverable:** Fourth digest, the first one with Viveka's actual identity.

### Weekend 5: "Memory & RSS"
**Goal:** Don't repeat past items; ship RSS for distribution.
- [ ] SQLite schema for items already surfaced
- [ ] Add similarity check (embeddings) for "this is the same story as last week"
- [ ] Generate `feed.xml` after each digest
- [ ] Set up GitHub Pages on the repo (just to serve the RSS)
- [ ] **Deliverable:** Fifth digest, subscribable.

### Weekend 6: "Eval Pass + LinkedIn Launch"
**Goal:** Make the project legible to reviewers.
- [ ] Write `evals/methodology.md` — how you score Viveka's picks each week
- [ ] Manually score the 5 digests you've produced
- [ ] Polish README: clear setup, screenshot of a digest, the story, the naming section
- [ ] Write the LinkedIn post (template in §9 below)
- [ ] **Deliverable:** Public launch.

### Weekend 7+: Iteration
- Add Tier 2 sources
- Add the static site (Astro or Hugo, point at `digests/`)
- Add the self-correction loop in Nyaya
- Possibly add Cowork integration so non-coders can run it (stretch)
- Add v2 sources (DAIR.AI, alphaXiv, Papers With Code, Reddit feeds)

---

## 7. Tooling Habituation — When to Use What

This is the part you specifically asked for. Below is how to use each Anthropic surface deliberately on this project. Treat this as a discipline, not a suggestion.

### 7.1 Claude Desktop (claude.ai or desktop app, chat-only)

**Use it for: thinking, designing, drafting before building.**

When to reach for it on Viveka:
- Designing Nyaya's rubric (chat through the criteria, push back on yourself)
- Writing system prompts (iterate on them in chat, then save to `prompts/`)
- Brainstorming sources, edge cases, failure modes
- Drafting your LinkedIn post and README story
- Sanity-checking an architecture decision before committing time

**Discipline:** Do not write code in Claude Desktop. The artifact may be tempting but you should not be running the project from chat. Use it as a *thinking partner*, output goes to your notes or to prompts files.

### 7.2 Claude Code (CLI / terminal)

**Use it for: the actual building, file editing, running tests, debugging.**

This is where 80% of Viveka's lifetime hours will live. Set it up properly:

- Install: follow `docs.claude.com` (verify the install command — it changes)
- In your `viveka/` repo, create `CLAUDE.md` immediately. Start with:
  ```markdown
  # Viveka — Project Rules

  ## Stack
  - Python 3.14 (Windows install via Windows Store install manager); managed with uv
  - Note: if a critical AI library lacks 3.14 wheels, pin to 3.13 for this project — don't fight ecosystem lag
  - Claude API via the official SDK
  - SQLite for persistence
  - pytest for testing

  ## Naming
  - Agents follow Sanskrit naming: NyayaAgent (judge), DutaAgent (scout), LekhakaAgent (writer)
  - Class names use PascalCase: NyayaAgent, not Nyaya_Agent
  - Do not invent new agent names; if a new agent is needed, ask first

  ## Conventions
  - Type hints everywhere
  - Functions <50 lines; split if longer
  - All agent system prompts live in src/viveka/agents/prompts/ as .md files
  - Never inline a prompt longer than 5 lines in Python code

  ## Forbidden
  - Do not write Python code for steps that don't need judgment (memory, publisher are deterministic Python)
  - Do not add sources without updating README's source list
  ```
- Use `/plan` mode when starting any non-trivial feature. Let Claude Code propose, you accept or revise *before* it edits.
- Use sub-agents (built-in Explore, Plan) — they trigger automatically once you've used Claude Code a few times. You don't have to invoke them manually.

**Habit:** at the start of each weekend session, open Claude Code in the repo, `/plan` what you'll build this session, then execute. End-of-session: commit and push.

### 7.3 Custom Sub-Agents in Claude Code

Once you're past Weekend 3, you'll have repeating sub-tasks where custom sub-agents shine. Two worth building for this project:

**`prompt-reviewer` sub-agent:** Reviews the agent system prompts in `prompts/` for clarity, conflicts, and missing edge cases. Lives in `.claude/agents/prompt-reviewer.md`. Description: "Use when reviewing or editing any agent system prompt file in src/viveka/agents/prompts/". Tools: Read, Grep.

**`digest-qa` sub-agent:** After each digest is generated, runs through it and checks: are the 3 sections present? Does each "Surface Noise" entry have a reason? Are citations present? Useful both during dev and as a pre-publish check. Tools: Read.

This is when sub-agents earn their keep — repeated, specialized review tasks.

### 7.4 Cowork (Claude Desktop, agent mode on local files)

**Use it for: the operational/curation work around Viveka — not for building Viveka itself.**

Cowork is a desktop agent that operates on local folders. It is *not* a code editor and *not* the right tool to build Viveka (Claude Code is). But there are real uses:

- **Source curation:** "Look through this folder of bookmarks I've saved over 3 months and identify which RSS feeds should be added to Viveka's source list." Cowork reads files, you point it at a folder.
- **Digest review pre-publish:** "Read this week's digest in `digests/2026-W22.md` and check if any of the 'Worth Reading' items are paywalled, broken links, or have clickbait titles. Suggest edits."
- **Eval scoring assistance:** "Compare these 4 weekly digests in the `digests/` folder. Which week had the strongest Quiet Signals section? Score each digest on a 1-10 for novelty."
- **Generate the static site (v2):** Point Cowork at the `digests/` folder and ask it to scaffold a basic Astro/Hugo site that renders them.

**Discipline:** treat Cowork as a *coworker for the editorial work around Viveka*, not for engineering. Building Viveka = Claude Code. Curating/reviewing/operating Viveka = Cowork.

### 7.5 Decision matrix

| Task | Tool |
|---|---|
| Designing Nyaya's rubric | Claude Desktop (chat) |
| Writing a Python function | Claude Code |
| Refactoring across files | Claude Code |
| Debugging a failing test | Claude Code |
| Reviewing a system prompt file | Claude Code with `prompt-reviewer` sub-agent |
| Choosing which new sources to add | Cowork (point at your bookmarks/saved folder) |
| Pre-publish QA on a digest | Cowork or Claude Code with `digest-qa` sub-agent |
| Drafting the LinkedIn post | Claude Desktop |
| Writing eval scores in markdown | Cowork (operates on your local `evals/` folder) |
| Researching "should I use library X or Y?" | Claude Desktop (chat) |

---

## 8. Evaluation Strategy (Your Killer Differentiator)

Nobody publishes evals on side projects. You will. This single decision puts you ahead of 95% of portfolio projects.

### 8.1 What to measure

For each weekly digest, manually score:
- **Hit rate:** Of the "Worth Reading" picks, how many did you actually click and read? (target: >70%)
- **Substance score:** For each pick you read, rate 1-5: was it worth your time?
- **Surprise rate:** What fraction of "Quiet Signals" were new to you? (target: >50%)
- **Hype-call accuracy:** Track items in "Surface Noise" — a month later, were they actually as forgettable as Nyaya claimed?

### 8.2 How to publish

Create `evals/results.md` and update weekly. Example structure:

```markdown
## Week of 2026-W20

| Metric | Score |
|---|---|
| Hit rate | 4/5 (80%) |
| Avg substance | 3.8 / 5 |
| Surprise rate | 2/3 (67%) |
| Notes | Quiet Signals caught the new MCP eval library early — that was good. |
```

### 8.3 The meta-eval

After 4 weeks, write `evals/methodology.md` and a short post-mortem reflecting on what the eval revealed about Viveka's blind spots. This document is what you link in your LinkedIn post.

---

## 9. LinkedIn Story Strategy

### 9.1 The principle: post insights, not progress

Don't post weekly build logs. Post a small number of high-quality insights, each anchored to Viveka but valuable to anyone who never reads the repo. The project is the *evidence* you thought about the topic — not the *subject* of the post.

**Weak (progress):**
> "This weekend I built Nyaya, the judge agent for Viveka! Here's a screenshot."

**Strong (insight):**
> "Spent the weekend trying to make an LLM judge demote hype. It kept scoring everything 4/5. The fix wasn't a stricter prompt — it was forcing *relative* scoring ('give exactly two of these ten items a 1/5') instead of absolute. Absolute scoring rewards LLMs for being agreeable. Relative scoring forces a distribution."

Same weekend, same code. The first one nobody saves. The second one gets shared.

### 9.2 The 5-post cadence

Plan five posts across the 6-weekend build. No daily/weekly logs.

| # | When | Topic | Hook |
|---|---|---|---|
| 1 | After Weekend 1 | Problem framing — "Why I'm building this" | "Every AI digest amplifies whatever's loudest. I'm building one that does the opposite." |
| 2 | After Weekend 3 | Multi-agent design lesson | E.g., "I thought I needed 6 sub-agents. I only needed 2. Here's how I cut my architecture in half." |
| 3 | After Weekend 4 | Hardest engineering insight from Nyaya | E.g., "When your LLM judge is too generous, don't make the prompt stricter — give it a budget." |
| 4 | After Weekend 5 | Tooling lesson — when to use which Claude surface | E.g., "Claude Desktop vs Claude Code vs Cowork: the rule I landed on after a month." |
| 5 | After Weekend 6 | **Launch post** (template in §9.4) | Evals are the headline. |

### 9.3 Capturing raw material during the build

You won't have insight-worthy posts in Weekends 1-2. That's fine. But you *should* capture observations in real time so post #2-4 aren't manufactured from memory.

Create `notes/insights.md` in the repo (gitignored or kept private until you're ready). Every time you hit a non-obvious decision or solve a non-obvious problem, write 3-5 lines about it immediately. By Weekend 3 you'll have 10-15 raw observations, of which 1-2 will be post-worthy.

### 9.4 The launch post template (Weekend 6)

Don't post before Weekend 3. The first three weekends are plumbing — nothing yet earns attention.

```
I built Viveka — an open-source agentic system that produces weekly
digests of the agent-systems, MCP, evals, and AI-dev-tools ecosystem.

Most AI digests amplify whatever's loudest. Viveka does the opposite.

Viveka is the Sanskrit word for discernment — the faculty of separating
real from illusory. The project and its agents follow that tradition:

- Duta (दूत, "messenger") agents scout each source in parallel —
  arXiv, HN, GitHub, Hugging Face Daily Papers, and official blogs
  from Anthropic, OpenAI, DeepMind, Meta, IBM, and others
- A two-stage filter: Haiku triages company blogs to strip marketing
  noise before the expensive Sonnet judge ever sees it
- Nyaya (न्याय, "valid inference") — the judge agent — scores each
  surviving item on novelty, depth, and hype-level using a
  relative-scoring rubric
- Lekhaka (लेखक, "scribe") — the writer agent — composes a digest
  with three sections:
  → Worth Reading (curated picks)
  → Surface Noise (hype, named and dismissed with reasons)
  → Quiet Signals (early traction in specialist circles)

I also published evaluation results for the first 5 weekly digests —
something almost no AI side project does. The methodology and scores
are in the repo.

Built with Claude (Sonnet for judgment agents, Haiku for cheap scouts
and triage), SQLite for memory, GitHub Actions for the weekly run,
and RSS for distribution.

Repo: [link]
Latest digest: [link]
Eval methodology: [link]

Subscribe via RSS if it's useful to you.
```

### 9.5 What to actively avoid

- **No code screenshots** as the centerpiece of any post. Code screenshots signal "look at me coding," not "look at me thinking." Show prompts or architecture diagrams instead.
- **No struggle parade.** "Today I spent 4 hours fighting asyncio" makes you look junior. If you struggled, post the *lesson* once you've resolved it.
- **No tutorial reposts.** Don't explain what a sub-agent is. The reader already knows or can Google.
- **No emoji-heavy hype-log style.** "🚀 Day 5: shipped feature X! 🔥" → working harder for less effect than posting nothing.

---

## 10. Failure Modes to Watch For

I'm naming these now so you can recognize them when they happen.

1. **Nyaya Becomes a Yes-Man.** If everything scores 4/5, the judge isn't doing its job. Fix: include explicit "what would make this a 1/5?" examples in the prompt. Force the prompt to demand at least one low score per batch.

2. **Hype-Bias Inversion.** Demoting hype is good. *Always* demoting whatever's popular becomes its own bias. Don't dismiss Anthropic/OpenAI announcements just because they're loud — sometimes the loud thing is also the important thing. Nyaya's prompt must distinguish "loud and shallow" from "loud and substantive."

3. **Source Lock-In.** You'll be tempted to keep adding sources. Resist past Tier 2 until evals show coverage gaps. More sources = more noise.

4. **Agent Inflation.** "Let me add a sub-agent for X." Apply the test from Layer 3: does it need its own context, tools, or persona? If not, it's a function, not an agent.

5. **Skipping Weeks.** The single biggest failure mode for a weekly project is missing a week, then two, then it dies. Defense: GitHub Actions cron the pipeline. Even if you don't review the output that week, it ships. You can always add a manual override commit later.

6. **Shipping Without the Story.** A repo full of digests with a one-line README will die. The README is the front door. Spend a full session on it before you launch. The naming section (§1) is part of the story.

---

## 11. First Action

Do not start building yet. Do this first, in Claude Desktop:

1. **Read this plan twice.** Make sure you actually want to build it.
2. **Check repo name availability** — `github.com/yourusername/viveka`. If taken, use `viveka-project` or `project-viveka`. NOT `viveka-ai`.
3. **Verify the Sanskrit transliterations** — Nyaya, Duta, Lekhaka — with a dictionary or someone who reads Sanskrit. Confirm meanings before they go into public code.
4. **Validate the niche feels real to you.** Open HN right now, scroll for 10 minutes, mentally apply the 3-section split (Worth Reading / Surface Noise / Quiet Signals) to what you see. Does the split feel natural and useful? If yes, the niche is right. If no, tell me what felt off.
5. **Schedule Weekend 1.** Block a calendar slot. Unscheduled side projects don't ship.

Once those are done, come back and we start Weekend 1 with Claude Code in the repo.

---

*This plan is v1. Expect to revise it after Weekend 4 when you actually see Nyaya's behavior on real data. Plans that survive contact with the system are usually plans that were under-thought.*