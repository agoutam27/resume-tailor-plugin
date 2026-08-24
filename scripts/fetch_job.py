"""CLI: fetch a job posting URL and print its visible page text.

Usage: .venv/bin/python scripts/fetch_job.py <url>

Tries a plain HTTP GET first, which is enough for static or server-rendered
pages. Many job boards (e.g. Naukri) are client-rendered single-page apps
where the job description loads via an API call after the page's JavaScript
runs, so a plain GET only returns an empty shell. When the static fetch comes
back too thin, this falls back to rendering the page with a real headless
browser (Playwright) so that JavaScript actually executes.

Requires the `requests` package for the static path (`pip install -e ".[fetch]"`)
and Playwright's Chromium browser for the rendered fallback
(`.venv/bin/python -m playwright install chromium`, a one-time download).

If a site still returns nothing usable (e.g. it's behind a login wall or a
CAPTCHA), both paths raise and the caller should fall back to asking the user
to paste the job text — don't try to route around anti-bot protections such
as CAPTCHAs or undocumented internal APIs.
"""

import re
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from _browser import resolve_chromium_executable
from _paths import require_python311

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# Below this many characters of stripped text, treat a static fetch as a JS-app
# shell rather than a real page and fall back to a browser render.
MIN_STATIC_TEXT_CHARS = 800


def _strip_html(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    html = unescape(html)
    return re.sub(r"\s+", " ", html).strip()


def fetch_static(url: str) -> str:
    try:
        import requests
    except ImportError as e:
        raise RuntimeError(
            "The 'requests' package is required. Install it with: pip install -e \".[fetch]\""
        ) from e

    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
    resp.raise_for_status()
    return _strip_html(resp.text)


def fetch_rendered(url: str) -> str:
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RuntimeError(
            "The 'playwright' package is required. Install it with: "
            'pip install -e "." && playwright install chromium'
        ) from e

    executable = resolve_chromium_executable()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=executable)
        try:
            context = browser.new_context(
                user_agent=USER_AGENT, viewport={"width": 1280, "height": 900}
            )
            page = context.new_page()
            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
            except PlaywrightTimeoutError:
                pass  # background requests (analytics, polling) can keep a page from going idle
            page.wait_for_timeout(2000)
            return page.inner_text("body")
        finally:
            browser.close()


def fetch_job_text(url: str) -> str:
    try:
        text = fetch_static(url)
    except (RuntimeError, OSError):
        # RuntimeError: 'requests' isn't installed. OSError: requests.RequestException
        # (connection errors, timeouts, HTTP errors) all subclass OSError.
        text = ""
    if len(text) >= MIN_STATIC_TEXT_CHARS:
        return text
    return fetch_rendered(url)


def main() -> int:
    require_python311()
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <url>", file=sys.stderr)
        return 2

    url = sys.argv[1]
    try:
        text = fetch_job_text(url)
    except Exception as cause:  # noqa: BLE001 — broad by E1 contract (Chromium/network/Playwright)
        print(f"failed: could not fetch {url} ({cause})", file=sys.stderr)
        print("paste the job posting text instead", file=sys.stderr)
        return 1

    if not text.strip():
        print(f"no text could be extracted from {url}", file=sys.stderr)
        return 1

    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
