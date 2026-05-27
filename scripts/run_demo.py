"""
End-to-end demo pipeline.

  python scripts/run_demo.py                  # launches local demo app
  python scripts/run_demo.py --url <url>      # analyse any live URL
  python scripts/run_demo.py --stub           # skip Playwright, use stub data

Flow:
  1. Start local demo signup app (unless --url given)
  2. Capture live page context via Playwright (or stub fallback)
  3. Send structured context to LLM for test analysis
  4. Rank scenarios by production risk
  5. Generate Playwright .spec.ts and Selenium JUnit 5 Java files
  6. Print SDET report to console
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

# Windows terminals default to cp1252; force UTF-8 so Unicode report chars work.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv

load_dotenv()

# Ensure project root is on sys.path when run directly
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


# --------------------------------------------------------------------------- #
# CLI                                                                            #
# --------------------------------------------------------------------------- #

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="AI-assisted test generation demo"
    )
    p.add_argument(
        "--url",
        default=None,
        help="Target URL to analyse (default: launches local demo app)",
    )
    p.add_argument(
        "--stub",
        action="store_true",
        help="Use stub context data instead of live Playwright capture",
    )
    p.add_argument(
        "--out",
        default="examples",
        help="Output directory for generated files (default: examples/)",
    )
    return p.parse_args()


# --------------------------------------------------------------------------- #
# Main                                                                           #
# --------------------------------------------------------------------------- #

def main() -> None:
    args = _parse_args()

    # ── Step 1: resolve target URL ──────────────────────────────────────── #
    demo_server = None
    if args.url:
        url = args.url
    else:
        port = int(os.getenv("DEMO_PORT", 5000))
        _print_step("Starting local demo app", f"http://localhost:{port}")
        from demo.signup_app import start_demo_server
        demo_server = start_demo_server(port)
        time.sleep(0.4)
        url = f"http://localhost:{port}"

    # ── Step 2: capture page context ───────────────────────────────────── #
    _print_step("Capturing page context", url)

    if args.stub:
        from mcp_server.tools.browser_capture import _stub_context
        context = _stub_context(url)
    else:
        from mcp_server.tools.capture_context import capture_context
        context = capture_context(url)

    method = context.get("capture_method", "unknown")
    n_in = len(context.get("inputs", []))
    n_cb = len(context.get("checkboxes", []))
    n_btn = len(context.get("buttons", []))
    n_lnk = len(context.get("links", []))
    n_err = len(context.get("console_errors", []))

    _print_detail(
        f"via {method}: {n_in} inputs, {n_cb} checkboxes, "
        f"{n_btn} buttons, {n_lnk} links, {n_err} console error(s)"
    )

    # ── Step 3: AI analysis ────────────────────────────────────────────── #
    _print_step("Running AI analysis", "")
    from mcp_server.tools.suggest_tests import suggest_tests
    try:
        analysis = suggest_tests(context)
    except RuntimeError as exc:
        _abort(str(exc))
    _print_detail(
        f"{len(analysis.scenarios)} scenarios | "
        f"risk: {analysis.risk_level.upper()}"
    )

    # ── Step 4: rank scenarios ─────────────────────────────────────────── #
    from generator.scenario_ranker import rank_scenarios
    ranked = rank_scenarios(analysis.scenarios)

    # ── Step 5: generate code ──────────────────────────────────────────── #
    _print_step("Generating test scaffolds", "")
    from generator.codegen.playwright_ts import (
        build_playwright_spec_from_scenarios,
    )
    from generator.codegen.selenium_java import (
        build_selenium_java_from_scenarios,
    )

    pw_code = build_playwright_spec_from_scenarios(ranked, context)
    se_code = build_selenium_java_from_scenarios(ranked, context)

    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)
    ts_path = out_dir / "generated-playwright.spec.ts"
    java_path = out_dir / "generated-selenium-test.java"
    ts_path.write_text(pw_code, encoding="utf-8")
    java_path.write_text(se_code, encoding="utf-8")

    # ── Step 6: print report ───────────────────────────────────────────── #
    _print_report(url, context, analysis, ranked, ts_path, java_path)

    if demo_server:
        demo_server.shutdown()


# --------------------------------------------------------------------------- #
# Report formatting                                                              #
# --------------------------------------------------------------------------- #

_W = 68

_PRIORITY_ICON = {
    "critical": "●",
    "high": "◆",
    "medium": "■",
    "low": "○",
}

_TYPE_TAG = {
    "positive": "[+]",
    "negative": "[-]",
    "edge": "[~]",
    "security": "[!]",
    "accessibility": "[a]",
}


def _print_report(
    url: str,
    context: dict,
    analysis,
    ranked: list,
    ts_path: Path,
    java_path: Path,
) -> None:
    n_in = len(context.get("inputs", []))
    n_cb = len(context.get("checkboxes", []))
    n_btn = len(context.get("buttons", []))
    n_lnk = len(context.get("links", []))
    n_err = len(context.get("console_errors", []))
    icon = _PRIORITY_ICON.get(analysis.risk_level, "?")

    _hr("═")
    _centre("AI-Assisted Test Generation Report")
    _hr("═")
    print()
    _kv("Target", url)
    _kv("Page", context.get("title", "—"))
    _kv(
        "Context",
        f"{n_in} inputs  {n_cb} checkboxes  "
        f"{n_btn} buttons  {n_lnk} links  "
        f"{n_err} console error(s)",
    )
    _kv("Risk Level", f"{icon} {analysis.risk_level.upper()}")
    print()
    _wrap(analysis.summary)
    print()

    _hr("─")
    _section("Coverage Gaps")
    _hr("─")
    for gap in analysis.coverage_gaps:
        print(f"  • {gap}")
    print()

    _hr("─")
    _section(f"Test Scenarios  ({len(ranked)} total, highest risk first)")
    _hr("─")
    for s in ranked:
        icon_p = _PRIORITY_ICON.get(s.priority, "?")
        tag = _TYPE_TAG.get(s.test_type, "[?]")
        pri = s.priority.upper().ljust(8)
        print(f"  {icon_p} {pri}  {tag}  {s.name}")
    print()

    if analysis.suggested_assertions:
        _hr("─")
        _section("Key Assertions to Verify")
        _hr("─")
        for a in analysis.suggested_assertions:
            print(f"  ✓ {a}")
        print()

    _hr("─")
    _section("Generated Files")
    _hr("─")
    print(f"  ✓  {ts_path}   ({len(ranked)} test cases)")
    print(f"  ✓  {java_path}   ({len(ranked)} test cases)")
    print()

    _hr("─")
    _section("Review Note")
    _hr("─")
    print(
        "  These are SDET starting points. Verify selectors, fix TODOs,\n"
        "  and review assertions before adding to your suite."
    )
    print()
    _hr("═")
    print()


# --------------------------------------------------------------------------- #
# Console helpers                                                                #
# --------------------------------------------------------------------------- #

def _hr(char: str = "─") -> None:
    print(char * _W)


def _centre(text: str) -> None:
    print(text.center(_W))


def _section(text: str) -> None:
    print(f"  {text}")


def _kv(key: str, value: str) -> None:
    print(f"  {key:<12}  {value}")


def _wrap(text: str, indent: int = 2) -> None:
    prefix = " " * indent
    words = text.split()
    line: list[str] = []
    col = indent
    for word in words:
        if col + len(word) + 1 > _W:
            print(prefix + " ".join(line))
            line = [word]
            col = indent + len(word)
        else:
            line.append(word)
            col += len(word) + 1
    if line:
        print(prefix + " ".join(line))


def _print_step(label: str, detail: str) -> None:
    suffix = f"  {detail}" if detail else ""
    print(f"\n→ {label}{suffix}")


def _print_detail(msg: str) -> None:
    print(f"  {msg}")


def _abort(msg: str) -> None:
    print(f"\n  ERROR: {msg}\n")
    sys.exit(1)


if __name__ == "__main__":
    main()
