# Contributing to ai-test-gen-mcp

ai-test-gen-mcp follows the SuperClaude Framework project structure used
across this portfolio. Before making changes, read
[`PLANNING.md`](PLANNING.md) for the architecture (capture → analyze → rank
→ generate pipeline, module responsibilities, LLM provider selection, and
key design constraints) and [`TASK.md`](TASK.md) for the current priority
list.

## Development Setup

Dependencies are managed with [uv](https://docs.astral.sh/uv/); there is no
`requirements.txt` in active use (the old one is kept as
`requirements.txt.bak` for reference).

```bash
# Install dependencies (creates/updates .venv from pyproject.toml + uv.lock)
uv sync

# Install Playwright's browser binary (first run only)
uv run playwright install chromium

# Copy the env template and add your API key
cp .env.example .env
# then edit .env — set ANTHROPIC_API_KEY (recommended) or GOOGLE_API_KEY

# Run the end-to-end demo (starts the local demo app, runs the full pipeline)
uv run python scripts/run_demo.py

# Run the demo against any live URL
uv run python scripts/run_demo.py --url https://example.com

# Run without Playwright/LLM calls (stub context, no API key needed)
uv run python scripts/run_demo.py --stub

# Run the MCP server directly
uv run python -m mcp_server.server
```

No automated test suite is configured yet (`tests/fixtures/` exists but has
no test files) — `scripts/run_demo.py --stub` is the current smoke path.
Treat a clean stub run, plus a clean `--url` run against the local demo app
when you have an API key available, as the minimum bar before opening a PR.

## Lint

```bash
uv run flake8
```

Configuration is in `.flake8` (max line length 100; `.venv`, `__pycache__`,
`.git`, `examples` excluded).

## Project Structure

| Path | Purpose |
|---|---|
| `mcp_server/server.py` | FastMCP server — the 5 public tools |
| `mcp_server/tools/browser_capture.py` | Playwright capture (stub fallback) |
| `mcp_server/tools/suggest_tests.py` | Claude/Gemini structured analysis |
| `generator/scenario_ranker.py` | Risk-weighted scenario ranking |
| `generator/codegen/` | Playwright TS + Selenium Java codegen |
| `demo/signup_app.py` | Local demo target with seeded bugs |
| `scripts/run_demo.py` | End-to-end CLI demo |
| `plugins/` | Reserved extension point — see [`plugins/README.md`](plugins/README.md) |

See [`PLANNING.md`](PLANNING.md) for the authoritative architecture
reference — keep it (and `CLAUDE.md`) in sync with any structural change.

## Conventions

- Python 3.10+, `uv` for dependency management, `fastmcp` for the MCP
  server, Pydantic models for all structured data crossing a boundary
  (capture context, `TestAnalysis`/`TestScenario`, MCP resources).
- Never commit `.env` or print/log an API key value — see `.env.example`
  for the variable list.
- Generated Playwright/Selenium output is a reviewable scaffold, not a
  finished suite — keep `codegen/` transforms conservative and readable
  rather than trying to eliminate human review.
- Commit messages follow Conventional Commits, scoped to the project:
  `type(ai-test-gen-mcp): description` (e.g.
  `feat(ai-test-gen-mcp): add Cypress codegen target`).

## License

Proprietary — see [LICENSE](LICENSE). Contributions are accepted under the
same terms as the rest of the repository.
