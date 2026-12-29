from email.message import Message
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import fetch_job
import pytest
from fetch_job import _strip_html, fetch_job_text

URL = "https://careers.example.org/team"
JOB = "Platform Engineer at Example Co. Responsibilities include developing Python applications and APIs."


def test_strip_html_removes_script_and_style_tags():
    html = (
        "<html><head><style>.a{color:red}</style></head><body><script>evil()</script>"
        "<p>Hello   world</p><div hidden><div>junk</div>noise</div>"
        '<span style="display: none">hidden</span></body></html>'
    )
    assert _strip_html(html) == "Hello world"


def test_strip_html_collapses_whitespace_and_entities():
    html = "<div>Line one</div>\n\n<div>Line&nbsp;two</div>"
    assert _strip_html(html) == "Line one Line two"


def response(html):
    headers = Message()
    headers["Content-Type"] = "text/html; charset=utf-8"
    return URL, headers, html.encode()


def test_fetch_job_text_uses_static_result_when_long_enough(monkeypatch):
    long_text = JOB * 10
    monkeypatch.setattr(fetch_job, "_download", lambda url: response(long_text))
    monkeypatch.setattr(fetch_job, "fetch_rendered", lambda url: pytest.fail("unexpected browser"))
    assert fetch_job_text(URL) == long_text


@pytest.mark.parametrize(
    "text",
    [
        "short shell",
        "links and navigation " * 80,
        "Search jobs Explore skills Courses Careers " * 20,
    ],
)
def test_thin_or_boilerplate_page_falls_back(monkeypatch, text):
    monkeypatch.setattr(fetch_job, "_download", lambda url: response(text))
    monkeypatch.setattr(fetch_job, "fetch_rendered", lambda url: JOB)
    assert fetch_job_text(URL) == JOB


def test_login_wall_stops_without_automated_retry(monkeypatch):
    monkeypatch.setattr(
        fetch_job, "_download", lambda url: response("Sign in to continue " + JOB * 10)
    )
    monkeypatch.setattr(fetch_job, "fetch_rendered", lambda url: pytest.fail("unexpected browser"))
    with pytest.raises(ValueError):
        fetch_job_text(URL)


@pytest.mark.parametrize(
    "url",
    [
        "file:///example.txt",
        "http://user:secret@example.org",
        "ftp://example.com",
        "http://127.0.0.1",
        "https://[::1]",
        "http://192.168.1.1",
        "http://169.254.169.254",
        "http://[::ffff:127.0.0.1]",
        "http://10.1.0.3",
        "https://example.org:22",
    ],
)
def test_rejects_non_public_and_unsupported_urls(monkeypatch, url):
    monkeypatch.setattr(fetch_job.socket, "create_connection", lambda *a: pytest.fail("connected"))
    with pytest.raises(ValueError):
        fetch_job_text(url)


def test_mixed_public_and_private_dns_is_rejected(monkeypatch):
    monkeypatch.setattr(
        fetch_job.socket,
        "getaddrinfo",
        lambda *a, **kw: [(("8.8.8.8", 443),), (("127.0.0.1", 443),)],
    )
    with pytest.raises(ValueError, match="Non-public"):
        fetch_job._public_ip("careers.example.org", 443)


def test_numeric_address_pinned_while_tls_uses_original_hostname(monkeypatch):
    monkeypatch.setattr(fetch_job, "_public_ip", lambda *a: "8.8.8.8")
    connect = Mock()
    tls = Mock()
    monkeypatch.setattr(fetch_job.socket, "create_connection", connect)
    monkeypatch.setattr(fetch_job.ssl, "create_default_context", lambda: tls)
    fetch_job._PublicConnection("careers.example.org", 443, True).connect()
    connect.assert_called_once_with(("8.8.8.8", 443), 8)
    tls.wrap_socket.assert_called_once_with(
        connect.return_value, server_hostname="careers.example.org"
    )


@pytest.mark.parametrize("status", [404, 403, 500, 302])
def test_http_failures_or_redirect_to_private_host(monkeypatch, status):
    conn = MagicMock()
    reply = conn.getresponse.return_value.__enter__.return_value
    reply.status = status
    reply.getheader.return_value = "http://127.0.0.1/private"
    real_connection = fetch_job._PublicConnection

    def connection(host, port, secure):
        if host == "careers.example.org":
            return conn
        return real_connection(host, port, secure)

    monkeypatch.setattr(fetch_job, "_PublicConnection", connection)
    monkeypatch.setattr(fetch_job.socket, "create_connection", lambda *a: pytest.fail("connected"))
    with pytest.raises(ValueError):
        fetch_job_text(URL)
    assert conn.close.called


def test_private_browser_subrequest_aborted(monkeypatch):
    monkeypatch.setattr(fetch_job.socket, "create_connection", lambda *a: pytest.fail("connected"))
    route = Mock(
        request=SimpleNamespace(method="GET", resource_type="fetch", url="http://127.0.0.1/")
    )
    fetch_job._fulfill(route)
    route.abort.assert_called_once()
    route.fulfill.assert_not_called()


def test_cli_redacts_url_and_exception(monkeypatch, capsys):
    monkeypatch.setattr(fetch_job.sys, "argv", ["fetch_job.py", URL + "?token=private"])
    monkeypatch.setattr(fetch_job, "_download", Mock(side_effect=OSError("private message")))
    assert fetch_job.main() == 1
    err = capsys.readouterr().err
    assert "private" not in err and "paste the job" in err


def test_offline_browser_renders_scripted_job(monkeypatch):
    try:
        fetch_job.resolve_chromium_executable()
    except RuntimeError:
        pytest.skip("Chromium unavailable")

    def download(url):
        if url == URL:
            return response('<body><script src="/job.js"></script></body>')
        if url == "https://careers.example.org/job.js":
            _, headers, body = response(f'document.body.innerText="{JOB}";')
            headers.replace_header("Content-Type", "text/javascript")
            return url, headers, body
        raise ValueError("unexpected URL")

    monkeypatch.setattr(fetch_job, "_download", download)
    assert fetch_job_text(URL) == JOB
