"""CLI: fetch a job posting URL and print its visible page text.

Usage: python scripts/fetch_job.py <url>

Tries a plain HTTP GET first, which is enough for static or server-rendered
pages. Many job boards (e.g. Naukri) are client-rendered single-page apps
where the job description loads via an API call after the page's JavaScript
runs, so a plain GET only returns an empty shell. When the static fetch comes
back too thin, this falls back to rendering the page with a real headless
browser (Playwright) so that JavaScript actually executes.

Requires the optional `fetch` dependency group:

    pip install -e ".[fetch]"
    playwright install chromium   # one-time browser download

If a site still returns nothing usable (e.g. it's behind a login wall or a
CAPTCHA), both paths raise and the caller should fall back to asking the user
to paste the job text — don't try to route around anti-bot protections such
as CAPTCHAs or undocumented internal APIs.
"""

import re
import subprocess
import sys
from pathlib import Path

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# Below this many characters of stripped text, treat a static fetch as a JS-app
# shell rather than a real page and fall back to a browser render.
MIN_STATIC_TEXT_CHARS = 800

# Browser cache locations Playwright uses per OS, checked when the currently
# installed `playwright` package's own `executable_path` doesn't exist on disk
# (this happens when the cache holds a browser revision from a different
# Playwright install, e.g. one made via npx).
_BROWSER_CACHE_DIRS = [
    Path.home() / "Library" / "Caches" / "ms-playwright",  # macOS
    Path.home() / ".cache" / "ms-playwright",  # Linux
    Path.home() / "AppData" / "Local" / "ms-playwright",  # Windows
]

_CHROMIUM_EXE_NAMES = [
    "chrome-mac-x64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing",
    "chrome-mac/Chromium.app/Contents/MacOS/Chromium",
    "chrome-linux/chrome",
    "chrome-win/chrome.exe",
]


def _strip_html(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    html = html.replace("&nbsp;", " ")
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


def _resolve_chromium_executable() -> str | None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        expected = p.chromium.executable_path
        if expected and Path(expected).exists():
            return expected

    for cache_dir in _BROWSER_CACHE_DIRS:
        if not cache_dir.exists():
            continue
        for revision_dir in sorted(cache_dir.glob("chromium-*"), reverse=True):
            for exe_name in _CHROMIUM_EXE_NAMES:
                candidate = revision_dir / exe_name
                if candidate.exists():
                    return str(candidate)
    return None


def fetch_rendered(url: str) -> str:
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RuntimeError(
            "The 'playwright' package is required. Install it with: "
            'pip install -e ".[fetch]" && playwright install chromium'
        ) from e

    executable = _resolve_chromium_executable()
    if executable is None:
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
        executable = _resolve_chromium_executable()
    if executable is None:
        raise RuntimeError(
            "No Playwright Chromium build found. Run: playwright install chromium"
        )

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
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <url>", file=sys.stderr)
        return 2

    url = sys.argv[1]
    text = fetch_job_text(url)

    if not text.strip():
        print(f"no text could be extracted from {url}", file=sys.stderr)
        return 1

    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
