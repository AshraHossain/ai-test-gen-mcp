"""
Local demo signup app served by Python's built-in HTTP server.
Intentional SDET-catchable bugs are embedded — the AI should surface them.

Known issues for testing:
  1. Submit button is NEVER disabled (even with empty/invalid fields)
  2. Terms checkbox has no required attribute — form submits without it
  3. After success, URL does NOT change (no redirect to /dashboard or /verify)
  4. Password strength beyond length is described but not enforced
  5. No CSRF token — open to cross-site form submission
  6. novalidate attribute disables browser native validation entirely
"""

import http.server
import socketserver
import threading
import os

DEMO_PORT = int(os.getenv("DEMO_PORT", 5000))

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="Create a new account to get started.">
  <title>Create Account</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background: #f3f4f6;
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
    }
    .card {
      background: #fff;
      border-radius: 10px;
      padding: 2rem;
      width: 100%;
      max-width: 420px;
      box-shadow: 0 4px 16px rgba(0,0,0,.08);
    }
    h1 { font-size: 1.5rem; font-weight: 700; margin-bottom: 1.5rem; color: #111827; }
    .field { margin-bottom: 1rem; }
    label {
      display: block;
      font-size: .875rem;
      font-weight: 500;
      color: #374151;
      margin-bottom: .35rem;
    }
    input[type=email],
    input[type=password],
    input[type=text] {
      width: 100%;
      padding: .5rem .75rem;
      border: 1.5px solid #d1d5db;
      border-radius: 6px;
      font-size: 1rem;
      transition: border-color .15s;
      outline: none;
    }
    input:focus { border-color: #6366f1; box-shadow: 0 0 0 3px rgba(99,102,241,.1); }
    .hint { font-size: .78rem; color: #6b7280; margin-top: .25rem; }
    .field-error {
      color: #dc2626;
      font-size: .8rem;
      margin-top: .25rem;
      display: none;
    }
    .checkbox-row {
      display: flex;
      align-items: flex-start;
      gap: .5rem;
      margin-bottom: 1.25rem;
    }
    .checkbox-row input[type=checkbox] { margin-top: .2rem; flex-shrink: 0; }
    .checkbox-row label { font-weight: normal; font-size: .875rem; color: #374151; }
    /* BUG: button is never disabled — should be disabled until form is valid */
    button[type=submit] {
      width: 100%;
      padding: .625rem;
      background: #6366f1;
      color: #fff;
      border: none;
      border-radius: 6px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: background .15s;
    }
    button[type=submit]:hover { background: #4f46e5; }
    .success-banner {
      background: #d1fae5;
      border: 1px solid #6ee7b7;
      border-radius: 6px;
      padding: 1rem;
      margin-top: 1rem;
      display: none;
      font-size: .9rem;
      color: #065f46;
    }
    .footer-link {
      text-align: center;
      margin-top: 1.25rem;
      font-size: .875rem;
      color: #6b7280;
    }
    a { color: #6366f1; text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Create your account</h1>

    <!-- BUG: novalidate disables ALL browser-native validation -->
    <form id="signup-form" novalidate>

      <div class="field">
        <label for="email">Email address</label>
        <input type="email" id="email" name="email"
               placeholder="you@example.com" required
               autocomplete="email">
        <div class="field-error" id="email-error" role="alert">
          Please enter a valid email address.
        </div>
      </div>

      <div class="field">
        <label for="password">Password</label>
        <input type="password" id="password" name="password"
               placeholder="At least 8 characters" required minlength="8"
               autocomplete="new-password">
        <div class="field-error" id="password-error" role="alert">
          Password must be at least 8 characters.
        </div>
        <!-- BUG: hint says strength rules, but only length is enforced in JS -->
        <div class="hint">Must contain uppercase, lowercase, and a number.</div>
      </div>

      <div class="field">
        <label for="confirmPassword">Confirm password</label>
        <input type="password" id="confirmPassword" name="confirmPassword"
               placeholder="Repeat your password" required
               autocomplete="new-password">
        <div class="field-error" id="confirm-error" role="alert">
          Passwords do not match.
        </div>
      </div>

      <!-- BUG: no required attribute — user can submit without accepting terms -->
      <div class="checkbox-row">
        <input type="checkbox" id="terms" name="terms">
        <label for="terms">
          I agree to the <a href="/terms" target="_blank">Terms and Conditions</a>
          and <a href="/privacy" target="_blank">Privacy Policy</a>
        </label>
      </div>

      <button type="submit" id="submit-btn">Create account</button>

      <!-- BUG: no CSRF token in form -->
    </form>

    <!-- BUG: success shows inline — URL never changes to /dashboard or /verify-email -->
    <div class="success-banner" id="success-banner">
      <strong>Account created!</strong>
      Check your inbox to verify your email address before signing in.
    </div>

    <div class="footer-link">
      Already have an account? <a href="/login">Sign in</a>
    </div>
  </div>

  <script>
    const form        = document.getElementById('signup-form');
    const emailEl     = document.getElementById('email');
    const passEl      = document.getElementById('password');
    const confirmEl   = document.getElementById('confirmPassword');
    const termsEl     = document.getElementById('terms');
    const emailErr    = document.getElementById('email-error');
    const passErr     = document.getElementById('password-error');
    const confirmErr  = document.getElementById('confirm-error');

    const emailRegex = /^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/;

    function show(el) { el.style.display = 'block'; }
    function hide(el) { el.style.display = 'none'; }

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      let valid = true;

      if (!emailRegex.test(emailEl.value.trim())) {
        show(emailErr); valid = false;
      } else { hide(emailErr); }

      if (passEl.value.length < 8) {
        show(passErr); valid = false;
      } else { hide(passErr); }

      if (passEl.value !== confirmEl.value) {
        show(confirmErr); valid = false;
      } else { hide(confirmErr); }

      // BUG: terms not checked here — no validation
      // BUG: password strength (uppercase + number) not validated

      if (valid) {
        form.style.display = 'none';
        document.getElementById('success-banner').style.display = 'block';
        // BUG: should be: window.location.href = '/verify-email';
      }
    });
  </script>
</body>
</html>"""


class _SilentHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # suppress request logs during demo


def start_demo_server(port: int = DEMO_PORT):
    socketserver.TCPServer.allow_reuse_address = True
    server = socketserver.TCPServer(("", port), _SilentHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


if __name__ == "__main__":
    print(f"Demo signup app running at http://localhost:{DEMO_PORT}")
    print("Press Ctrl+C to stop.")
    start_demo_server(DEMO_PORT)
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopped.")
