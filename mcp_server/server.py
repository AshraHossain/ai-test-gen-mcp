"""
MCP server — exposes test-generation tools to any MCP-compatible host
(Claude Desktop, claude.ai, custom agents, etc.).

Tools available:
  capture_page_context   — live DOM capture via Playwright
  analyze_coverage       — AI-powered test gap analysis
  generate_playwright    — produce a .spec.ts scaffold
  generate_selenium      — produce a JUnit 5 Java scaffold
  full_pipeline          — capture → analyze → rank → generate (all-in-one)
"""

from fastmcp import FastMCP

from mcp_server.tools.capture_context import capture_context
from mcp_server.tools.suggest_tests import suggest_tests, TestAnalysis
from generator.scenario_ranker import rank_scenarios
from generator.codegen.playwright_ts import build_playwright_spec_from_scenarios
from generator.codegen.selenium_java import build_selenium_java_from_scenarios

mcp = FastMCP(
    "ai-test-gen-mcp",
    instructions=(
        "Context-aware test generation for SDETs. "
        "Feed it a URL and it captures live page state, asks an LLM to "
        "identify regression gaps, ranks the risk surface, and emits "
        "Playwright + Selenium scaffold code ready for human review."
    ),
)


# --------------------------------------------------------------------------- #
# Tool: capture live page context                                                #
# --------------------------------------------------------------------------- #

@mcp.tool()
def capture_page_context(url: str) -> dict:
    """
    Capture live DOM state from a running web application.

    Returns structured page context: inputs, buttons, checkboxes, links,
    headings, forms, visible text, console errors, and network requests.
    Use the result as input to analyze_coverage or full_pipeline.
    """
    return capture_context(url)


# --------------------------------------------------------------------------- #
# Tool: AI-powered coverage analysis                                             #
# --------------------------------------------------------------------------- #

@mcp.tool()
def analyze_coverage(url: str) -> dict:
    """
    Capture page context and run AI analysis to surface test coverage gaps.

    Returns a TestAnalysis with: risk level, coverage gaps, and a prioritised
    list of test scenarios (positive, negative, edge, security, accessibility).
    Scenarios are ranked by production risk before being returned.
    """
    context = capture_context(url)
    analysis: TestAnalysis = suggest_tests(context)
    ranked = rank_scenarios(analysis.scenarios)
    analysis.scenarios = ranked
    return analysis.model_dump()


# --------------------------------------------------------------------------- #
# Tool: generate Playwright TypeScript scaffold                                  #
# --------------------------------------------------------------------------- #

@mcp.tool()
def generate_playwright(url: str) -> str:
    """
    Run the full pipeline and return a Playwright .spec.ts file as a string.

    Captures live context → AI analysis → ranking → TypeScript generation.
    The returned code is ready to save as a .spec.ts file and reviewed by
    a human before adding to the test suite.
    """
    context = capture_context(url)
    analysis = suggest_tests(context)
    ranked = rank_scenarios(analysis.scenarios)
    return build_playwright_spec_from_scenarios(ranked, context)


# --------------------------------------------------------------------------- #
# Tool: generate Selenium Java scaffold                                          #
# --------------------------------------------------------------------------- #

@mcp.tool()
def generate_selenium(url: str) -> str:
    """
    Run the full pipeline and return a JUnit 5 Java class as a string.

    Captures live context → AI analysis → ranking → Java generation.
    The returned code is ready to save as a .java file and reviewed by
    a human before adding to the test suite.
    """
    context = capture_context(url)
    analysis = suggest_tests(context)
    ranked = rank_scenarios(analysis.scenarios)
    return build_selenium_java_from_scenarios(ranked, context)


# --------------------------------------------------------------------------- #
# Tool: all-in-one pipeline                                                      #
# --------------------------------------------------------------------------- #

@mcp.tool()
def full_pipeline(url: str) -> dict:
    """
    Single-call end-to-end pipeline: capture → analyze → rank → generate.

    Returns a dict with keys:
      context       — captured page state
      analysis      — AI risk assessment and scenario list
      playwright_ts — generated Playwright TypeScript code
      selenium_java — generated Selenium Java code
    """
    context = capture_context(url)
    analysis = suggest_tests(context)
    ranked = rank_scenarios(analysis.scenarios)
    analysis.scenarios = ranked

    return {
        "context": {
            "url": context["url"],
            "title": context["title"],
            "capture_method": context["capture_method"],
            "input_count": len(context.get("inputs", [])),
            "button_count": len(context.get("buttons", [])),
            "console_errors": context.get("console_errors", []),
        },
        "analysis": analysis.model_dump(),
        "playwright_ts": build_playwright_spec_from_scenarios(
            ranked, context
        ),
        "selenium_java": build_selenium_java_from_scenarios(
            ranked, context
        ),
    }


if __name__ == "__main__":
    mcp.run()
