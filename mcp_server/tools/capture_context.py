from mcp_server.tools.browser_capture import capture_page_context


def capture_context(url: str = "http://localhost:5000") -> dict:
    """Capture live page context via Playwright (stub fallback if absent)."""
    return capture_page_context(url)
