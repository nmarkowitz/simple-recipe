# Repository Guidelines

## Project Structure & Module Organization
This repository is a Python-first scaffold for the Recipe Intelligence & Nutrition Engine. Keep application code in `rine/` and use the root [app.py](app.py) as the Reflex entry point.

Module-level layout is tracked automatically in [ARCHITECTURE.md](ARCHITECTURE.md) (regenerated on commit when `.githooks/pre-commit` is enabled, or via `python3 tools/sync_architecture.py`). Add a one-line module docstring at the top of new Python files so the architecture table stays readable.

**Agent/Codex routing:** If a feature is requested or adjusted and no file is specified, read `ARCHITECTURE.md` first to pick the right modules—avoid starting with a whole-repo search when the table is enough.

- `requirements.txt`: runtime dependencies

Add tests in `tests/` as the project grows. Keep one module per concern and avoid mixing UI, scraping, and persistence logic.

## Build, Test, and Development Commands
Use a virtual environment and install dependencies before running the app:

- `python3 -m venv .venv && source .venv/bin/activate`: create and activate a local environment
- `pip install -r requirements.txt`: install Python packages
- `python -m seleniumbase install playwright`: install the browser driver used by the scraper
- `python -m rine.scraper`: run the demo scraper directly
- `reflex run`: start the local Reflex UI
- `PYTHONPYCACHEPREFIX=/tmp/pycache python3 -m compileall app.py rine`: quick syntax check
- `python3 tools/watch_architecture.py`: watch for file changes and refresh `ARCHITECTURE.md`
- One-time per clone: `git config core.hooksPath .githooks` so commits refresh [ARCHITECTURE.md](ARCHITECTURE.md), mirror Cursor rules into `AGENTS.md` and `.codex/cursor-rules.md`, or run `python3 tools/sync_architecture.py` / `python3 tools/sync_cursor_to_codex.py` manually

## Coding Style & Naming Conventions
Follow standard Python conventions:

- Use 4-space indentation
- Prefer type hints on public functions
- Use `snake_case` for functions, variables, and module names
- Use `PascalCase` for Pydantic models and state classes

Keep functions focused and fail loudly on invalid external responses. When adding selectors or prompts, keep them explicit and easy to audit for token usage.

## Testing Guidelines
Use `pytest` when tests are added. Name files `test_<module>.py` and keep fixtures small and local. Prioritize coverage for scraper fallback behavior, pantry SQL matching, and LLM-output validation. Mock external services such as OpenAI and USDA instead of calling them in tests.

## Commit & Pull Request Guidelines
There is no git history yet, so start with short imperative commits such as `Add USDA lookup helper` or `Wire pantry tab to SQLite`. Pull requests should include a brief summary, test notes, any new environment variables, and screenshots when the Reflex UI changes.

## Security & Configuration
Store secrets in environment variables, not in source. At minimum, use `OPENAI_API_KEY` and `USDA_API_KEY`. Never send raw HTML to the LLM; only pass extracted text content from the scraper.

## Cursor rules (synced for Codex)

The block below is produced from `.cursor/rules/*.mdc` and `.cursorignore` by `tools/sync_cursor_to_codex.py` (via `.githooks/pre-commit` when enabled). Edit the Cursor sources, not the generated text.

<!-- codex-sync:cursor-rules:begin -->
### `rine.mdc`

# Recipe Intelligence & Nutrition Engine (RINE)

Read [AGENTS.md](AGENTS.md) for full commands and PR guidance.

## Feature work — use `ARCHITECTURE.md` first

When the user asks to **add** or **adjust** behavior but does **not** point to a specific file, path, or `@mention`:

1. Open **[ARCHITECTURE.md](ARCHITECTURE.md)** and use the **Overview** plus **Python modules** table to decide which files own that concern (UI/state → `app.py`, scraping → `rine/scraper.py`, LLM extraction → `rine/parser.py`, USDA → `rine/nutrition.py`, pantry/SQLite → `rine/pantry_logic.py`, shared models → `rine/schema.py`, tests → `tests/`, tooling → `tools/`).
2. Read and change **only** those modules (and their direct dependencies if needed). Narrow further using imports and docstrings inside those files.
3. **Do not** begin with repo-wide search, full-tree scans, or broad “explore the codebase” passes when `ARCHITECTURE.md` is sufficient to route the request.

If `ARCHITECTURE.md` is missing or clearly stale for the task, run `python3 tools/sync_architecture.py` after changing Python layout, then route from the updated table.

## Structure

- Application code lives in `rine/`; Reflex entry is root `app.py`.
- Separate concerns: UI in app/state, scraping in `rine/scraper.py`, LLM parsing in `rine/parser.py`, USDA in `rine/nutrition.py`, pantry/SQLite in `rine/pantry_logic.py`, models in `rine/schema.py`.
- Add tests under `tests/` as `test_<module>.py`; mock OpenAI and USDA in tests.

## Python style

- 4-space indent, type hints on public APIs, `snake_case` / `PascalCase` for models and state.
- Fail loudly on bad external responses; keep scraper selectors and LLM prompts explicit and auditable.

## Security

- Secrets only via env vars (e.g. `OPENAI_API_KEY`, `USDA_API_KEY`). Never send raw HTML to the LLM—only scraper-extracted text.

### `.cursorignore`

```
# Keep indexing focused; mirrors common .gitignore entries
.venv/
__pycache__/
.pytest_cache/
.mypy_cache/
.ruff_cache/
```
<!-- codex-sync:cursor-rules:end -->
