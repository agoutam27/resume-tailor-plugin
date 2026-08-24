"""E1 contract tests: uniform CLI exit codes and verbatim error strings.

Exit-code table across all four CLIs (fetch_job, parse_document, validate,
render_pdf): usage errors exit 2, failures exit 1, happy paths exit 0. The
CLIs are invoked via subprocess so the real process exit code is observable.

The E1 error strings are asserted verbatim:
- fetch_job rendered-fallback failure prints two stderr lines:
    failed: could not fetch <url> (<cause>)
    paste the job posting text instead
- parse_document corrupt/scanned PDF prints one stderr line:
    failed: could not extract text — file may be corrupt or a scanned image;
    ask user for a text-based PDF or paste the text
"""

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
FETCH_JOB = SCRIPTS_DIR / "fetch_job.py"
PARSE_DOCUMENT = SCRIPTS_DIR / "parse_document.py"
VALIDATE = SCRIPTS_DIR / "validate.py"
RENDER_PDF = SCRIPTS_DIR / "render_pdf.py"

# Port 9 (discard) on loopback: connection refused instantly, no network needed.
UNREACHABLE_URL = "http://127.0.0.1:9/job"

CORRUPT_PDF_MSG = (
    "failed: could not extract text — file may be corrupt or a scanned image; "
    "ask user for a text-based PDF or paste the text"
)


def run_cli(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


@pytest.mark.parametrize(
    ("script", "args", "make_input", "expected_exit", "stderr_parts", "stdout_parts"),
    [
        # --- fetch_job -------------------------------------------------------
        (FETCH_JOB, (), None, 2, ["usage:"], []),
        (FETCH_JOB, ("a", "b"), None, 2, ["usage:"], []),
        (
            FETCH_JOB,
            (UNREACHABLE_URL,),
            None,
            1,
            ["failed: could not fetch " + UNREACHABLE_URL + " (", "paste the job posting text instead"],
            [],
        ),
        # --- parse_document --------------------------------------------------
        (PARSE_DOCUMENT, (), None, 2, ["usage:"], []),
        (PARSE_DOCUMENT, ("/nonexistent/p5_missing.pdf",), None, 1, ["file not found:"], []),
        (
            PARSE_DOCUMENT,
            ("GARBAGE_PDF",),
            "garbage_pdf",
            1,
            [CORRUPT_PDF_MSG],
            [],
        ),
        (
            PARSE_DOCUMENT,
            ("HELLO_TXT",),
            "hello_txt",
            0,
            [],
            ["hello tailored resume"],
        ),
        # --- validate --------------------------------------------------------
        (VALIDATE, ("profile",), None, 2, ["usage:"], []),
        (VALIDATE, ("bogus", "whatever.json"), None, 2, ["unknown kind 'bogus'"], []),
        (
            VALIDATE,
            ("profile", "/nonexistent/p5_profile.json"),
            None,
            1,
            ["file not found:"],
            [],
        ),
        (VALIDATE, ("profile", "BAD_JSON"), "bad_json", 1, ["INVALID:"], []),
        (VALIDATE, ("profile", "GOOD_JSON"), "good_json", 0, [], ["OK:"]),
        # --- render_pdf (usage row only; no Chromium dependency) -------------
        (RENDER_PDF, (), None, 2, ["usage:"], []),
    ],
)
def test_cli_exit_code_table(
    script, args, make_input, expected_exit, stderr_parts, stdout_parts, tmp_path
):
    """Parametrized exit-code contract across all four CLIs."""
    resolved = []
    for arg in args:
        if arg == "GARBAGE_PDF":
            p = tmp_path / "corrupt.pdf"
            p.write_bytes(b"this is definitely not a pdf \x00\xff\xfe")
        elif arg == "HELLO_TXT":
            p = tmp_path / "hello.txt"
            p.write_text("hello tailored resume\n")
        elif arg == "BAD_JSON":
            p = tmp_path / "bad.json"
            p.write_text("not json at all")
        elif arg == "GOOD_JSON":
            p = tmp_path / "good.json"
            p.write_text('{"name": "Test User", "skills": ["python"]}')
        else:
            p = arg
        if isinstance(p, Path):
            resolved.append(str(p))
        else:
            resolved.append(p)

    result = run_cli(script, *resolved)

    assert result.returncode == expected_exit, (
        f"{script.name} {resolved}: exit={result.returncode}\n"
        f"stderr:\n{result.stderr}\nstdout:\n{result.stdout}"
    )
    for part in stderr_parts:
        assert part in result.stderr, f"missing {part!r} in stderr:\n{result.stderr}"
    for part in stdout_parts:
        assert part in result.stdout, f"missing {part!r} in stdout:\n{result.stdout}"


def test_fetch_job_unreachable_url_prints_exact_two_line_contract():
    """Rendered-fallback failure: contract lines present, exit 1 (subprocess).

    Physical line count is only asserted in-process: a browser/network cause may
    itself span multiple lines, and Playwright teardown can append stderr noise.
    """
    result = run_cli(FETCH_JOB, UNREACHABLE_URL)

    assert result.returncode == 1
    assert result.stderr.startswith(f"failed: could not fetch {UNREACHABLE_URL} (")
    assert "paste the job posting text instead" in result.stderr


def test_parse_document_corrupt_pdf_prints_exact_single_line_contract(tmp_path):
    """Corrupt-PDF failure: exact single stderr line, no traceback, exit 1."""
    corrupt = tmp_path / "corrupt.pdf"
    corrupt.write_bytes(b"\x25\x50\x44\x46 broken \x00\x01\x02")

    result = run_cli(PARSE_DOCUMENT, str(corrupt))

    assert result.returncode == 1
    assert CORRUPT_PDF_MSG in result.stderr
    assert "Traceback" not in result.stderr


# ---------------------------------------------------------------------------
# In-process unit tests (deterministic; no network, no browser).
# ---------------------------------------------------------------------------


def test_strip_html_decodes_all_entities():
    import html

    import fetch_job

    cases = {
        "Tom &amp; Jerry": "Tom & Jerry",
        "it&#39;s": "it's",
        "&lt;script&gt;": "<script>",
        "a&nbsp;b": "a b",
        "<p>A &amp; B&#39;s &lt;tag&gt;</p>": "A & B's <tag>",
    }
    for raw, expected in cases.items():
        assert fetch_job._strip_html(raw) == expected, f"_strip_html({raw!r})"
    # sanity: html.unescape agrees with our expectations
    assert html.unescape("&amp;&#39;&lt;") == "&'<"


def test_fetch_job_static_below_threshold_still_falls_back_to_rendered(monkeypatch):
    """Static→rendered fallback ORDER is unchanged: thin static text still renders."""
    import fetch_job

    calls = []

    def fake_static(url):
        calls.append("static")
        return "too short"  # < MIN_STATIC_TEXT_CHARS

    def fake_rendered(url):
        calls.append("rendered")
        return "rendered body text"

    monkeypatch.setattr(fetch_job, "fetch_static", fake_static)
    monkeypatch.setattr(fetch_job, "fetch_rendered", fake_rendered)
    assert fetch_job.fetch_job_text("http://example.com/job") == "rendered body text"
    assert calls == ["static", "rendered"]
    assert fetch_job.MIN_STATIC_TEXT_CHARS == 800


def test_fetch_job_main_rendered_fallback_failure_contract(monkeypatch, capsys):
    """main() catches rendered-fallback failure and prints the two-line contract."""
    import fetch_job

    def boom(url):
        raise RuntimeError("Chromium not found — run `.venv/bin/python -m playwright install chromium`")

    monkeypatch.setattr(fetch_job, "fetch_static", lambda url: "")
    monkeypatch.setattr(fetch_job, "fetch_rendered", boom)
    monkeypatch.setattr(sys, "argv", ["fetch_job.py", "http://example.com/job"])

    rc = fetch_job.main()

    err = capsys.readouterr().err
    assert rc == 1
    lines = err.splitlines()
    assert len(lines) == 2
    assert lines[0] == (
        "failed: could not fetch http://example.com/job "
        "(Chromium not found — run `.venv/bin/python -m playwright install chromium`)"
    )
    assert lines[1] == "paste the job posting text instead"


def test_fetch_job_main_usage_error_still_exit_2(monkeypatch, capsys):
    import fetch_job

    monkeypatch.setattr(sys, "argv", ["fetch_job.py"])
    assert fetch_job.main() == 2
    assert "usage:" in capsys.readouterr().err


def test_parse_document_main_corrupt_pdf_contract_in_process(tmp_path, capsys):
    """In-process mirror of the corrupt-PDF contract (no subprocess overhead)."""
    import parse_document

    corrupt = tmp_path / "corrupt.pdf"
    corrupt.write_bytes(b"garbage bytes, not a pdf")

    original = sys.argv
    sys.argv = ["parse_document.py", str(corrupt)]
    try:
        rc = parse_document.main()
    finally:
        sys.argv = original

    err = capsys.readouterr().err
    assert rc == 1
    assert CORRUPT_PDF_MSG in err
    assert "Traceback" not in err


def test_parse_document_main_missing_file_characterization(tmp_path, capsys):
    """Missing-file path keeps its friendly message and exit 1 (characterization)."""
    import parse_document

    missing = tmp_path / "nope.pdf"
    original = sys.argv
    sys.argv = ["parse_document.py", str(missing)]
    try:
        rc = parse_document.main()
    finally:
        sys.argv = original

    err = capsys.readouterr().err
    assert rc == 1
    assert f"file not found: {missing}" in err
