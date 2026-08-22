import fetch_job
import pytest
from fetch_job import _strip_html, fetch_job_text


def test_strip_html_removes_script_and_style_tags():
    html = "<html><head><style>.a{color:red}</style></head>" "<body><script>evil()</script>" "<p>Hello   world</p></body></html>"
    assert _strip_html(html) == "Hello world"


def test_strip_html_collapses_whitespace_and_entities():
    html = "<div>Line one</div>\n\n<div>Line&nbsp;two</div>"
    assert _strip_html(html) == "Line one Line two"


def test_fetch_job_text_uses_static_result_when_long_enough(monkeypatch):
    long_text = "x" * (fetch_job.MIN_STATIC_TEXT_CHARS + 1)
    monkeypatch.setattr(fetch_job, "fetch_static", lambda url: long_text)
    monkeypatch.setattr(
        fetch_job, "fetch_rendered", lambda url: pytest.fail("should not render when static is enough")
    )
    assert fetch_job_text("https://example.com") == long_text


def test_fetch_job_text_falls_back_when_static_is_thin(monkeypatch):
    monkeypatch.setattr(fetch_job, "fetch_static", lambda url: "short shell text")
    monkeypatch.setattr(fetch_job, "fetch_rendered", lambda url: "rendered job description")
    assert fetch_job_text("https://example.com") == "rendered job description"


def test_fetch_job_text_falls_back_when_static_fetch_fails(monkeypatch):
    def raise_connection_error(url):
        raise OSError("connection refused")

    monkeypatch.setattr(fetch_job, "fetch_static", raise_connection_error)
    monkeypatch.setattr(fetch_job, "fetch_rendered", lambda url: "rendered job description")
    assert fetch_job_text("https://example.com") == "rendered job description"


def test_fetch_static_requires_requests(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "requests", None)
    with pytest.raises(RuntimeError, match="requests"):
        fetch_job.fetch_static("https://example.com")
