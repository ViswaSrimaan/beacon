# Contributing to Viveka

Thanks for considering a contribution. Viveka only accepts changes through pull requests from forks — there are no direct-push collaborators besides the maintainer, and `main` is a protected branch (pull request + review required, no force-pushes, no deletions).

## How to contribute

1. **Fork** the repository.
2. **Branch** off `main` in your fork: `git checkout -b your-feature-name`.
3. **Make your change**, following the conventions below.
4. **Test it** — see [Before opening a PR](#before-opening-a-pr).
5. **Open a pull request** against `ViswaSrimaan/viveka:main`, describing what changed and why.

Direct pushes to this repository are disabled for everyone except the maintainer — this is enforced by GitHub branch protection, not just a convention, so a PR is the only path in regardless of any access you might otherwise have.

## Development setup

Requires [Ollama](https://ollama.com) running locally with a model pulled — no API key needed.

```powershell
ollama serve
.venv\Scripts\activate
uv sync --extra dev
```

Run the test suite:

```powershell
pytest
```

Run the pipeline against your own local Ollama model while iterating:

```powershell
viveka run --dry-run --week 2026-W20
```

`--dry-run` skips recording items to memory, so you can re-run the same week repeatedly without cross-week dedup silently filtering your test output down to nothing.

## Project conventions

The full rules live in [`CLAUDE.md`](CLAUDE.md) — read it before making non-trivial changes. The highlights:

- **Type hints everywhere**, functions under 50 lines.
- **Agent naming follows a fixed Sanskrit scheme** (`NyayaAgent`, `DutaAgent`, `LekhakaAgent`). Don't invent a new agent name in a PR without discussing it in an issue first — open a discussion, don't just rename or add on your own judgment.
- **System prompts live in `.md` files** under `src/viveka/agents/prompts/`, never inlined as long strings in Python.
- **Deterministic steps stay plain Python** — `dedup.py`, `memory.py`, `publisher.py`, and `html_renderer.py` must not call an LLM. If your change adds judgment-requiring logic, it belongs in an agent; if it's mechanical, it belongs in one of these.
- **Always pass `encoding="utf-8"`** on any `read_text`/`write_text` touching prompt files — they contain Devanagari text that Windows' default locale encoding corrupts silently.
- **Adding a new source requires updating `README.md`'s source list** in the same PR — don't let the two drift apart.

## What's useful to contribute

- New source scouts (`Duta` subclasses) — a working fetcher, a test with a mocked response, and the README source-list update in one PR.
- Bug fixes, with a test that would have caught the bug.
- Improvements to Nyaya's or Lekhaka's prompts — include a sample before/after digest excerpt in the PR description so the effect is visible, not just asserted.
- Test coverage for anything currently thin.

Please open an issue first for anything that changes the pipeline's shape (new pipeline stages, changing the three-section model, swapping the local-LLM architecture) — these are easy to get wrong in ways that only show up on a real run, and are worth agreeing on before you write the code.

## Before opening a PR

- [ ] `pytest` passes locally.
- [ ] New logic has test coverage — see existing tests under `tests/` for the mocking patterns used for Ollama calls (`unittest.mock.AsyncMock` on `_CLIENT.chat`) and HTTP calls (`respx`).
- [ ] If you added a source, `README.md`'s source list is updated.
- [ ] If you touched a prompt file, you've actually run it against a local model at least once — a prompt that reads correctly isn't the same as one that produces correct structured output from a small model.

## Reporting bugs / requesting features

Open a GitHub issue. Include the command you ran, what you expected, and what actually happened — for pipeline bugs, the `[viveka] ...` log lines from the run are usually the fastest way to pin down which stage misbehaved.
