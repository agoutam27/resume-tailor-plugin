"""Shared Chromium-executable resolution for Playwright, used by fetch_job.py and
render_pdf.py.
"""

from pathlib import Path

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
    "chrome-mac/headless_shell",
    "chrome-headless-shell-mac-x64/chrome-headless-shell",
    "chrome-headless-shell-mac-arm64/chrome-headless-shell",
    "chrome-linux/headless_shell",
]


def resolve_chromium_executable() -> str:
    """Return a usable Chromium executable path, or raise if none can be found."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        expected = p.chromium.executable_path
        if expected and Path(expected).exists():
            return expected

    for cache_dir in _BROWSER_CACHE_DIRS:
        if not cache_dir.exists():
            continue
        # `chromium*` also matches `chromium_headless_shell-*` revision dirs.
        for revision_dir in sorted(cache_dir.glob("chromium*"), reverse=True):
            for exe_name in _CHROMIUM_EXE_NAMES:
                candidate = revision_dir / exe_name
                if candidate.exists():
                    return str(candidate)
    raise RuntimeError(
        "Chromium not found — run `.venv/bin/python -m playwright install chromium` "
        "(asks before downloading)"
    )
