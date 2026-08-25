# AI-Assisted Test Generation with MCP

Context-aware regression test suggestion tool for SDETs and QA engineers.

## Overview
This project uses Model Context Protocol (MCP) to expose live application context to an LLM, then generates:
- regression-focused test ideas
- Playwright starter tests
- Selenium Java starter tests

The goal is to augment SDET workflows, not replace human test design.

## Problem
Traditional record-and-replay tools capture actions, but they do not explain what is missing from coverage.

## Solution
This project captures structured UI context, action history, and visible page state, then asks an LLM to:
- identify regression gaps
- suggest negative and validation tests
- generate reviewable scaffold code

## Architecture
- `mcp_server/`: MCP tools and resources
- `generator/`: prompt building, scenario ranking, code generation
- `examples/`: generated output samples
- `docs/`: architecture and flow

## Demo
1. Capture page context
2. Build LLM prompt
3. Generate missing test ideas
4. Emit Playwright and Selenium scaffold code

## Why this matters
Playwright and Selenium can automate execution, but context-aware AI can help testers discover what they have not yet tested.

## Framework

ai-test-gen-mcp follows the SuperClaude Framework project structure:

- [`PLANNING.md`](PLANNING.md) — architecture, module responsibilities, and
  key design constraints (source of truth, kept in sync with `CLAUDE.md`)
- [`TASK.md`](TASK.md) — priority-ordered task list
- [`plugins/`](plugins/README.md) — reserved extension point for additional
  LLM providers, codegen targets, or capture backends
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — development setup and contribution
  workflow

## Getting Started

Dependencies are managed with [uv](https://docs.astral.sh/uv/).

```bash
# Install dependencies
uv sync
uv run playwright install chromium

# Configure your LLM API key
cp .env.example .env
# edit .env — set ANTHROPIC_API_KEY (recommended) or GOOGLE_API_KEY

# Run the end-to-end demo (local signup app → capture → analyze → generate)
uv run python scripts/run_demo.py

# Or run without Playwright/LLM calls (no API key needed)
uv run python scripts/run_demo.py --stub

# Run the MCP server
uv run python -m mcp_server.server
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full development workflow.

## Future work
- Real Playwright session capture
- DOM summarization
- Risk scoring by page change history
- CI integration for pull requests

## License

Proprietary. See [LICENSE](LICENSE). All rights reserved.