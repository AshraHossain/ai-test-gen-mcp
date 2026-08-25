# TASK.md — ai-test-gen-mcp

Priority task list. See `PLANNING.md` for architecture context.

## High priority

- [ ] **Add a test suite** — `tests/fixtures/` exists but no test files are
  present. `scripts/run_demo.py --stub` is the current manual smoke path;
  there is no automated pass/fail check yet.
- [ ] **CI integration** — no GitHub Actions workflow runs the demo/test
  suite on push or PR (called out in `README.md` Future Work).

## Medium priority

- [ ] **Real Playwright session capture** — `browser_capture.py` captures a
  single-page snapshot; multi-step flow capture (across navigations) is not
  yet supported.
- [ ] **DOM summarization** — large pages are currently sent to the LLM
  as-is via `prompt_builder.py`; no truncation/summarization step exists for
  pages with very large DOM trees.
- [ ] **Risk scoring by page change history** — `scenario_ranker.py` scores
  purely from priority/risk-area/test-type/name signals today; there is no
  history-aware weighting.

## Low priority / infra

- [x] FastMCP server (`mcp_server/server.py`) exposing 5 tools.
- [x] Claude (primary) / Gemini (fallback) structured analysis in
  `suggest_tests.py`.
- [x] Playwright-based capture with stub fallback when Playwright is absent.
- [x] Playwright TypeScript + Selenium Java codegen.
- [x] Local demo signup app with intentional SDET-catchable bugs.
- [x] **UV migration** — `pyproject.toml` is now the single dependency
  source (`uv.lock` generated, 105 packages resolved); the previous
  `requirements.txt` is archived as `requirements.txt.bak`. It listed
  `flask`, which is not imported anywhere in the codebase (the demo app uses
  stdlib `http.server`) — dropped rather than carried forward. `pyproject.toml`
  previously listed `openai`, also unused; replaced with the packages
  actually imported (`anthropic`, `google-genai`, `playwright`).
- [ ] No Dockerfile in this project — containerization not yet in scope.
