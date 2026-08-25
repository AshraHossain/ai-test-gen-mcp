# plugins/

Reserved for SuperClaude Framework plugin extensions for this project (e.g.
alternative LLM providers, additional codegen targets, or CI notifiers
packaged as plugins).

No plugins are defined yet. The natural extension points are:

- **LLM provider** — `mcp_server/tools/suggest_tests.py` currently supports
  Anthropic Claude (primary) and Google Gemini (fallback), selected via
  `LLM_PROVIDER`/API-key presence. A plugin could add another provider
  (e.g. OpenAI, a local model) behind the same `TestAnalysis` contract.
- **Codegen target** — `generator/codegen/` currently emits Playwright
  TypeScript and Selenium Java. A plugin could add another framework (e.g.
  Cypress, WebdriverIO, pytest + Selenium) consuming the same ranked
  `TestScenario` list.
- **Capture backend** — `mcp_server/tools/browser_capture.py` is
  Playwright-only today (with a stub fallback). A plugin could add a
  different capture mechanism (e.g. a browser extension bridge, a recorded
  HAR replay).

See `PLANNING.md` for the exact pipeline these extension points sit inside.
