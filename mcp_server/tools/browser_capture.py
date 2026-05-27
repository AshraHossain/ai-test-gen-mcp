"""
Real Playwright-based page context capture.
Falls back to a representative stub when Playwright is not installed.
"""

import asyncio
import sys


# --------------------------------------------------------------------------- #
# Public API                                                                    #
# --------------------------------------------------------------------------- #

def capture_page_context(url: str) -> dict:
    """Capture live DOM state from *url* using Playwright (sync entry point)."""
    try:
        return asyncio.run(_capture_async(url))
    except ImportError:
        return _stub_context(url)


# --------------------------------------------------------------------------- #
# Playwright capture                                                             #
# --------------------------------------------------------------------------- #

async def _capture_async(url: str) -> dict:
    from playwright.async_api import async_playwright  # noqa: PLC0415

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        console_errors: list[str] = []
        network_requests: list[dict] = []

        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on(
            "request",
            lambda r: network_requests.append({"url": r.url, "method": r.method})
            if not r.url.startswith("data:")
            else None,
        )

        try:
            await page.goto(url, wait_until="networkidle", timeout=12000)
        except Exception:
            await page.goto(url, timeout=15000)

        # SPAs (Angular/React/Vue) render after networkidle fires.
        # Wait up to 8 s for interactive elements; fall back gracefully.
        # Angular adds [_nghost-*] or [ng-version] attrs after hydration.
        try:
            await page.wait_for_selector(
                "input, button[type='submit'], form, [formcontrolname]",
                timeout=8000,
            )
        except Exception:
            # No form found — could be a listing/nav-only page.
            # Give Angular an extra moment to settle before extracting.
            try:
                await page.wait_for_timeout(2000)
            except Exception:
                pass

        page_url = page.url
        page_title = await page.title()

        dom = await page.evaluate(_DOM_EXTRACTOR_JS)
        await browser.close()

    return {
        "url": page_url,
        "title": page_title,
        "inputs": dom["inputs"],
        "buttons": dom["buttons"],
        "checkboxes": dom["checkboxes"],
        "links": dom["links"],
        "headings": dom["headings"],
        "forms": dom["forms"],
        "visible_text": dom["visibleText"],
        "console_errors": console_errors,
        "network_requests": network_requests,
        "capture_method": "playwright",
    }


# --------------------------------------------------------------------------- #
# JavaScript injected into the page to extract DOM state                        #
# --------------------------------------------------------------------------- #

_DOM_EXTRACTOR_JS = """() => {
  const getLabel = (el) => {
    if (el.id) {
      const lbl = document.querySelector('label[for="' + el.id + '"]');
      if (lbl) return lbl.textContent.trim();
    }
    return el.getAttribute('aria-label') || el.placeholder || null;
  };

  const toSelector = (el) => {
    if (el.id) return '#' + el.id;
    if (el.name) return '[name="' + el.name + '"]';
    if (el.getAttribute('data-testid'))
      return '[data-testid="' + el.getAttribute('data-testid') + '"]';
    return el.tagName.toLowerCase();
  };

  return {
    inputs: [...document.querySelectorAll(
      'input:not([type=hidden]), textarea, select')].map(el => ({
      tag: el.tagName.toLowerCase(),
      type: el.getAttribute('type') || 'text',
      id: el.id || null,
      name: el.name || null,
      placeholder: el.placeholder || null,
      required: el.required,
      minlength: el.getAttribute('minlength'),
      maxlength: el.getAttribute('maxlength'),
      autocomplete: el.getAttribute('autocomplete'),
      label: getLabel(el),
      selector: toSelector(el),
    })).filter(el => el.type !== 'checkbox'),

    checkboxes: [...document.querySelectorAll('input[type="checkbox"]')].map(el => ({
      id: el.id || null,
      name: el.name || null,
      required: el.required,
      checked: el.checked,
      label: getLabel(el),
      selector: toSelector(el),
    })),

    buttons: [...document.querySelectorAll(
      'button, input[type="submit"], [role="button"]')].map(el => ({
      text: (el.textContent || el.value || '').trim(),
      type: el.getAttribute('type') || 'button',
      id: el.id || null,
      disabled: el.disabled,
      selector: toSelector(el),
    })),

    links: [...document.querySelectorAll('a[href]')]
      .map(el => ({ text: el.textContent.trim(), href: el.getAttribute('href') }))
      .filter(l => l.text),

    headings: [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(el => ({
      level: el.tagName.toLowerCase(),
      text: el.textContent.trim(),
    })),

    forms: [...document.querySelectorAll('form')].map(f => ({
      id: f.id || null,
      action: f.getAttribute('action'),
      method: (f.getAttribute('method') || 'get').toUpperCase(),
      novalidate: f.hasAttribute('novalidate'),
    })),

    visibleText: document.body.innerText.substring(0, 3000),
  };
}"""


# --------------------------------------------------------------------------- #
# Stub fallback (Playwright not installed)                                       #
# --------------------------------------------------------------------------- #

def _stub_context(url: str) -> dict:
    return {
        "url": url,
        "title": "Create Account",
        "inputs": [
            {
                "tag": "input", "type": "email", "id": "email", "name": "email",
                "placeholder": "you@example.com", "required": True,
                "minlength": None, "maxlength": None,
                "label": "Email address", "selector": "#email",
            },
            {
                "tag": "input", "type": "password", "id": "password", "name": "password",
                "placeholder": "At least 8 characters", "required": True,
                "minlength": "8", "maxlength": None,
                "label": "Password", "selector": "#password",
            },
            {
                "tag": "input", "type": "password", "id": "confirmPassword",
                "name": "confirmPassword", "placeholder": "Repeat your password",
                "required": True, "minlength": None, "maxlength": None,
                "label": "Confirm password", "selector": "#confirmPassword",
            },
        ],
        "checkboxes": [
            {
                "id": "terms", "name": "terms", "required": False,
                "checked": False, "label": "I agree to the Terms and Conditions",
                "selector": "#terms",
            }
        ],
        "buttons": [
            {
                "text": "Create account", "type": "submit", "id": "submit-btn",
                "disabled": False, "selector": "#submit-btn",
            }
        ],
        "links": [
            {"text": "Terms and Conditions", "href": "/terms"},
            {"text": "Privacy Policy", "href": "/privacy"},
            {"text": "Sign in", "href": "/login"},
        ],
        "headings": [{"level": "h1", "text": "Create your account"}],
        "forms": [
            {"id": "signup-form", "action": None, "method": "GET", "novalidate": True}
        ],
        "visible_text": (
            "Create your account\nEmail address\nPassword\n"
            "At least 8 characters\nMust contain uppercase, lowercase, and a number.\n"
            "Confirm password\nI agree to the Terms and Conditions and Privacy Policy\n"
            "Create account\nAlready have an account? Sign in"
        ),
        "console_errors": [],
        "network_requests": [],
        "capture_method": "stub",
    }
