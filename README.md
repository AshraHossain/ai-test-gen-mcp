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
- `mcp-server/`: MCP tools and resources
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

## Future work
- Real Playwright session capture
- DOM summarization
- Risk scoring by page change history
- CI integration for pull requests