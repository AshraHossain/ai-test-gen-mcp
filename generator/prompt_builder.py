import json


def build_system_prompt() -> str:
    lines = [
        "You are a senior SDET with deep expertise in:",
        "- Test design: BVA, equivalence partitioning, pairwise testing",
        "- Security testing: OWASP Top 10, auth flows, injection, XSS",
        "- Accessibility: WCAG 2.1 AA, ARIA roles, keyboard navigation",
        "- UI automation: selector strategy, flakiness, assertion design",
        "- Risk-based prioritisation: production incident patterns",
        "",
        "Your mission: analyse live web application context and identify",
        "what is NOT tested — the gaps that cause incidents.",
        "",
        "Rules:",
        "- Reference actual element IDs and selectors from the context",
        "- Prioritise by production-risk, not feature order",
        "- Separate client-side-only validation from server-side gaps",
        "  (the latter are higher risk)",
        "- Flag security concerns even when they look like UX issues",
        "  e.g. button never disabled = CSRF surface increase",
        "- Note accessibility gaps: missing labels, no keyboard trap,",
        "  no focus management after error",
        "- Be specific: 'terms checkbox has no required attribute'",
        "  beats 'test the checkbox'",
        "- Generate sequential IDs: TC-001, TC-002, ...",
        "- Aim for 6-12 scenarios covering the full risk surface",
        "",
        "Scenario type guide:",
        "  positive     - happy path, valid input, success state",
        "  negative     - invalid input, missing required field,",
        "                 constraint violation",
        "  edge         - boundary values, min/max, special chars",
        "  security     - injection, bypass, CSRF, open redirect,",
        "                 client-side-only enforcement",
        "  accessibility - keyboard nav, ARIA, label association,",
        "                  focus management",
    ]
    return "\n".join(lines)


def build_user_prompt(context: dict) -> str:
    safe = {
        "page": {
            "url": context.get("url"),
            "title": context.get("title"),
            "capture_method": context.get("capture_method", "unknown"),
        },
        "forms": context.get("forms", []),
        "inputs": context.get("inputs", []),
        "checkboxes": context.get("checkboxes", []),
        "buttons": context.get("buttons", []),
        "links": context.get("links", []),
        "headings": context.get("headings", []),
        "console_errors": context.get("console_errors", []),
        "visible_text_excerpt": context.get("visible_text", "")[:1200],
    }

    header = [
        "Analyse the following live application context and produce",
        "a structured test analysis.",
        "",
        "APPLICATION CONTEXT (captured from live browser):",
    ]
    footer = [
        "",
        "Deliver:",
        "1. A 2-3 sentence risk summary for this page",
        "2. Overall risk level (critical/high/medium/low)",
        "3. Specific coverage gaps an SDET would need to address",
        "4. Prioritised test scenarios targeting real regression risk",
        "5. Selector hints drawn from the actual DOM IDs above",
        "",
        "Focus on what breaks in production: auth bypasses, missing",
        "validation, misleading UX states, broken redirects.",
    ]

    return (
        "\n".join(header)
        + "\n"
        + json.dumps(safe, indent=2)
        + "\n"
        + "\n".join(footer)
    )
