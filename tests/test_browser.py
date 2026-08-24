"""Tests for scripts/_browser.py Chromium resolution.

All fixtures are synthetic: Playwright's own ``executable_path`` is stubbed and
the browser-cache directories are pointed at empty temp dirs, so these tests
never touch a real browser install or the developer's actual cache.
"""

import contextlib

import pytest
from _browser import resolve_chromium_executable


@contextlib.contextmanager
def _stub_playwright(monkeypatch, executable_path: str):
    """Stub playwright.sync_api.sync_playwright to yield a fake ``p`` whose
    ``chromium.executable_path`` is ``executable_path`` (no driver subprocess)."""

    class FakeChromium:
        pass

    FakeChromium.executable_path = executable_path

    class FakePlaywright:
        chromium = FakeChromium()

    @contextlib.contextmanager
    def fake_sync_playwright():
        yield FakePlaywright()

    monkeypatch.setattr("playwright.sync_api.sync_playwright", fake_sync_playwright)


@pytest.fixture
def empty_cache_dirs(tmp_path):
    """Fresh, empty stand-ins for the real ms-playwright cache directories."""
    dirs = [tmp_path / "cache-a", tmp_path / "cache-b"]
    for cache_dir in dirs:
        cache_dir.mkdir()
    return dirs


def _make_exe(cache_dir, revision_dir_name: str, exe_name: str):
    exe = cache_dir / revision_dir_name / exe_name
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    return exe


def test_returns_expected_path_when_it_exists(monkeypatch, tmp_path):
    expected = tmp_path / "bundled" / "chrome"
    expected.parent.mkdir(parents=True)
    expected.write_bytes(b"")
    _stub_playwright(monkeypatch, str(expected))
    assert resolve_chromium_executable() == str(expected)


def test_raises_with_install_hint_when_unresolved(monkeypatch, tmp_path, empty_cache_dirs):
    monkeypatch.setattr("_browser._BROWSER_CACHE_DIRS", empty_cache_dirs)
    _stub_playwright(monkeypatch, str(tmp_path / "missing" / "chrome"))
    with pytest.raises(RuntimeError, match="playwright install chromium") as excinfo:
        resolve_chromium_executable()
    assert str(excinfo.value).startswith("Chromium not found")


def test_finds_chromium_revision_in_cache_dir(monkeypatch, tmp_path, empty_cache_dirs):
    monkeypatch.setattr("_browser._BROWSER_CACHE_DIRS", empty_cache_dirs)
    _stub_playwright(monkeypatch, str(tmp_path / "missing" / "chrome"))
    exe = _make_exe(empty_cache_dirs[0], "chromium-9999", "chrome-linux/chrome")
    assert resolve_chromium_executable() == str(exe)


def test_finds_headless_shell_build_in_cache_dir(monkeypatch, tmp_path, empty_cache_dirs):
    monkeypatch.setattr("_browser._BROWSER_CACHE_DIRS", empty_cache_dirs)
    _stub_playwright(monkeypatch, str(tmp_path / "missing" / "chrome"))
    exe = _make_exe(
        empty_cache_dirs[1],
        "chromium_headless_shell-9999",
        "chrome-headless-shell-mac-x64/chrome-headless-shell",
    )
    assert resolve_chromium_executable() == str(exe)


def test_newest_revision_wins(monkeypatch, tmp_path, empty_cache_dirs):
    monkeypatch.setattr("_browser._BROWSER_CACHE_DIRS", empty_cache_dirs)
    _stub_playwright(monkeypatch, str(tmp_path / "missing" / "chrome"))
    older = _make_exe(empty_cache_dirs[0], "chromium-8888", "chrome-linux/chrome")
    newer = _make_exe(empty_cache_dirs[0], "chromium-9999", "chrome-linux/chrome")
    resolved = resolve_chromium_executable()
    assert resolved == str(newer)
    assert resolved != str(older)
