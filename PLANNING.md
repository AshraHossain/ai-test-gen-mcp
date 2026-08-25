# PLANNING.md — ai-test-gen-mcp

## What this is

`ai-test-gen-mcp` is a Model Context Protocol (MCP) server that exposes
context-aware regression-test generation to any MCP-compatible host (Claude
Desktop, claude.ai, custom agents). Given a URL, it captures live page state,
asks an LLM to identify testing gaps, ranks the resulting scenarios by
production risk, and emits reviewable Playwright TypeScript and Selenium
Java scaffold code. It augments SDET workflows — it does not replace human
test design; every generated file is meant to be reviewed before it enters a
suite.

## Architecture

```
capture_page_context(url)        mcp_server/tools/capture_context.py
        │                          → mcp_server/tools/browser_capture.py
        ▼                        (Playwright async capture; stub fallback
   page context dict              when Playwright is not installed)
        │
        ▼
suggest_tests(context)           mcp_server/tools/suggest_tests.py
        │                        Claude (tool_use) primary, Gemini fallback
        ▼
   TestAnalysis (risk_level, scenarios, coverage_gaps)
        │
        ▼
rank_scenarios(scenarios)        generator/scenario_ranker.py
        │                        additive score: priority base + risk-area
        ▼                        boost + test-type boost + name-signal boost
   ranked TestScenario[]
        │
        ├──▶ build_playwright_spec_from_scenarios()   generator/codegen/playwright_ts.py
        └──▶ build_selenium_java_from_scenarios()     generator/codegen/selenium_java.py
```

The MCP server (`mcp_server/server.py`, built on `fastmcp`) exposes five
tools that compose this pipeline: `capture_page_context`,
`analyze_coverage`, `generate_playwright`, `generate_selenium`, and
`full_pipeline` (capture → analyze → rank → generate in one call).

### Module responsibilities

| Module | Path | Purpose |
|---|---|---|
| `server` | `mcp_server/server.py` | FastMCP server definition; wires the five public tools to the pipeline functions below. |
| `capture_context` | `mcp_server/tools/capture_context.py` | Thin entry point that calls `browser_capture.capture_page_context`. |
| `browser_capture` | `mcp_server/tools/browser_capture.py` | Real Playwright-based DOM capture (async, headless Chromium). Falls back to a representative stub context when Playwright is not installed (`ImportError` caught at the call site). |
| `suggest_tests` | `mcp_server/tools/suggest_tests.py` | AI analysis. Prefers Anthropic Claude (structured `tool_use` output via the `report_test_analysis` tool schema); falls back to Google Gemini (JSON-mode prompt + retry/model-fallback ladder) when `ANTHROPIC_API_KEY` is absent. Defines the `TestScenario`/`TestAnalysis` Pydantic models shared across the pipeline. |
| `prompt_builder` | `generator/prompt_builder.py` | Builds the system prompt (SDET persona: BVA, OWASP Top 10, WCAG 2.1 AA, risk-based prioritisation) and the per-page user prompt from captured context. |
| `scenario_ranker` | `generator/scenario_ranker.py` | Risk-weighted ranking: additive score from priority base + risk-area boost (`authentication`/`security`/`payment` weighted highest) + test-type boost + name-signal boost. Higher score runs first. |
| `codegen/playwright_ts` | `generator/codegen/playwright_ts.py` | Turns ranked `TestScenario` objects into a typed Playwright `.spec.ts` file — one `test()` per scenario inside a `describe` group, steps interpreted to Playwright actions. |
| `codegen/selenium_java` | `generator/codegen/selenium_java.py` | Same transform targeting a JUnit 5 + Selenium WebDriver Java class (one `@Test` method per scenario). |
| `resources/*` | `mcp_server/resources/` | Pydantic MCP resource models — `UIState`/`UIElement` (ui_state.py), plus DOM snapshot and action-history resource shapes for exposing capture context as MCP resources. |
| `demo/signup_app.py` | `demo/` | Local demo target served by Python's stdlib `http.server` (no framework). Deliberately seeded with SDET-catchable bugs (submit button never disabled, no CSRF token, checkbox without `required`, no post-submit redirect, `novalidate` disabling native validation) so the generated tests have real gaps to surface. |
| `scripts/run_demo.py` | `scripts/` | End-to-end CLI demo: starts the local app (or targets `--url`), runs capture → analyze → rank → generate, prints an SDET report. Supports `--stub` to skip Playwright/LLM calls entirely. |

### LLM provider selection

`suggest_tests()` reads `LLM_PROVIDER` (default `anthropic`) and the
corresponding API key from the environment (loaded via `python-dotenv`):

- `anthropic` + `ANTHROPIC_API_KEY` set → Claude, model from `MODEL_NAME` or
  `claude-sonnet-4-6` default, forced into `report_test_analysis` tool use
  (`tool_choice: {"type": "any"}`) so the response is always structured.
- Otherwise, if `GOOGLE_API_KEY` is set → Gemini, model from `MODEL_NAME` or
  `gemini-2.5-flash` default, JSON-mode response parsed against the same
  schema, with a transient-error retry ladder that falls back through
  `gemini-2.5-flash` → `gemini-2.0-flash` → `gemini-1.5-flash`.
- Neither key present → `RuntimeError` at call time (no test double is
  substituted; unlike `browser_capture`, there is no LLM stub path).

## Key design constraints

- **Live model + browser calls, not simulated** — unlike AgentCI's
  deterministic `pseudoScore` gates, this project genuinely calls Playwright
  and an LLM provider. Reproducibility comes from the `--stub` demo flag and
  the Playwright-absent fallback, not from a hash function.
- **Structured output is enforced at the API boundary** — the Claude path
  uses forced `tool_use`; the Gemini path uses `response_mime_type:
  application/json` plus a schema-hint string. Both paths parse into the
  same `TestAnalysis` Pydantic model so `generator/` never needs to know
  which provider ran.
- **Generated code is a scaffold, not a finished suite** — `codegen/*.py`
  interprets scenario `steps`/`expected_result` text into Playwright/Selenium
  actions heuristically (regex-based); output is meant for human review
  before merging, per the project's stated goal of augmenting, not
  replacing, SDET judgement.
- **`.env` holds live credentials** — `ANTHROPIC_API_KEY`/`GOOGLE_API_KEY`
  live only in `.env` (gitignored, never committed — see `.env.example` for
  the template). Never hardcode a key or print its value.

## Next steps (not yet done)

- `tests/` exists with a `fixtures/` subdirectory but currently has no test
  files — no automated test suite yet (`scripts/run_demo.py --stub` is the
  current manual smoke path).
- Real Playwright session capture beyond the single-page snapshot (e.g.
  multi-step flow capture).
- DOM summarization for large pages before sending context to the LLM.
- Risk scoring by page change history (see `README.md` Future Work).
- CI integration for pull requests.
- See `plugins/README.md` for the reserved extension point.
