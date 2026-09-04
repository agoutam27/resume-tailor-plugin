import json
import re
import sys
from pathlib import Path

import pytest
from _browser import resolve_chromium_executable
from jinja2 import Environment, FileSystemLoader
from normalize import normalize_resume
from render_pdf import generate_resume_pdf, main

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"

ALL_CONTACTS = {
    "email": "ada@example.com",
    "phone": "+15551234567",
    "linkedin": "https://linkedin.com/in/ada-lovelace",
}


def _render_contact_html(data: dict) -> str:
    """Render the template directly (no Playwright) and return the contact div's text."""
    normalized = normalize_resume(data)
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)
    html = env.get_template("resume.html").render(**normalized)
    match = re.search(r'<div class="contact">(.*?)</div>', html, re.DOTALL)
    assert match is not None, "contact div missing from rendered HTML"
    return " ".join(match.group(1).split())


def test_contact_joins_all_present():
    html = _render_contact_html({"name": "Ada", **ALL_CONTACTS, "sections": []})
    assert html == "ada@example.com | +15551234567 | https://linkedin.com/in/ada-lovelace"


def test_contact_drops_missing_email_without_leading_separator():
    data = {"name": "Ada", "email": None, **{k: v for k, v in ALL_CONTACTS.items() if k != "email"}, "sections": []}
    html = _render_contact_html(data)
    assert html == "+15551234567 | https://linkedin.com/in/ada-lovelace"


def test_contact_drops_whitespace_only_email():
    data = {"name": "Ada", "email": "   ", **{k: v for k, v in ALL_CONTACTS.items() if k != "email"}, "sections": []}
    html = _render_contact_html(data)
    assert html == "+15551234567 | https://linkedin.com/in/ada-lovelace"


def test_contact_email_only():
    data = {"name": "Ada", "email": ALL_CONTACTS["email"], "phone": None, "linkedin": None, "sections": []}
    html = _render_contact_html(data)
    assert html == "ada@example.com"


def test_contact_all_empty_renders_nothing():
    data = {"name": "Ada", "email": None, "phone": "", "linkedin": "   ", "sections": []}
    html = _render_contact_html(data)
    assert html == ""


def test_main_returns_1_when_resume_has_no_populated_sections(tmp_path, capsys, monkeypatch):
    data_file = tmp_path / "empty.json"
    data_file.write_text(json.dumps({"name": "Ada", "sections": [{"title": "Skills", "items": []}]}))
    out_pdf = tmp_path / "out.pdf"
    monkeypatch.setattr(sys, "argv", ["render_pdf.py", "--data", str(data_file), "--out", str(out_pdf)])

    rc = main()

    assert rc == 1
    err = capsys.readouterr().err
    assert "failed: nothing to render — tailored resume has no populated sections" in err


def test_main_reports_invalid_json_with_two_line_contract(tmp_path, capsys, monkeypatch):
    bad_content = "{not json"
    data_file = tmp_path / "bad.json"
    data_file.write_text(bad_content)
    out_pdf = tmp_path / "out.pdf"
    monkeypatch.setattr(sys, "argv", ["render_pdf.py", "--data", str(data_file), "--out", str(out_pdf)])
    try:
        json.loads(bad_content)
        pytest.fail("fixture content unexpectedly valid JSON")
    except json.JSONDecodeError as exc:
        cause = str(exc)

    rc = main()

    assert rc == 1
    lines = [line for line in capsys.readouterr().err.strip().splitlines() if line]
    assert len(lines) == 2
    assert lines[0] == f"failed: could not parse {data_file} as JSON ({cause})"
    assert lines[1] == f"check that {data_file} is valid TailoredResume JSON (scripts/validate.py tailored {data_file})"


def test_main_missing_data_file_keeps_friendly_message(tmp_path, capsys, monkeypatch):
    missing = tmp_path / "nope.json"
    monkeypatch.setattr(sys, "argv", ["render_pdf.py", "--data", str(missing), "--out", str(tmp_path / "out.pdf")])

    rc = main()

    assert rc == 1
    assert f"file not found: {missing}" in capsys.readouterr().err


def test_generate_resume_pdf(tailored_data, tmp_path):
    pytest.importorskip(
        "playwright",
        reason="Playwright is required for PDF rendering — see README (pip install -e '.')",
    )
    if resolve_chromium_executable() is None:
        pytest.skip("Playwright's Chromium build isn't installed — run: playwright install chromium")
    out = generate_resume_pdf(tailored_data, tmp_path / "nested" / "resume.pdf")
    assert out.exists()
    assert out.stat().st_size > 0
    assert out.read_bytes().startswith(b"%PDF")


def test_normalize_keeps_section_shapes(tailored_data):
    normalized = normalize_resume(tailored_data)
    titles = [s["title"] for s in normalized["sections"]]
    assert titles == ["Summary", "Skills", "Experience", "Education"]
    assert normalized["sections"][2]["jobs"][0]["company"] == "Analytical Co"


def test_normalize_handles_jobs_under_content():
    data = {
        "name": "Ada",
        "sections": [
            {
                "title": "Experience",
                "content": [{"title": "Engineer", "company": "Co", "bullets": ["Did work."]}],
            }
        ],
    }
    normalized = normalize_resume(data)
    assert normalized["sections"][0]["jobs"][0]["title"] == "Engineer"


def test_normalize_drops_empty_sections():
    normalized = normalize_resume({"name": "Ada", "sections": [{"title": "Skills", "items": []}]})
    assert normalized["sections"] == []


def test_normalize_includes_nonempty_projects():
    data = {
        "name": "Ada",
        "sections": [
            {
                "title": "Projects",
                "projects": [
                    {
                        "name": "Difference Engine Simulator",
                        "dates": "Jan 2020 - Present",
                        "bullets": ["Built a simulator for the Analytical Engine."],
                    }
                ],
            }
        ],
    }
    normalized = normalize_resume(data)
    assert normalized["sections"][0]["title"] == "Projects"
    assert normalized["sections"][0]["projects"][0]["name"] == "Difference Engine Simulator"


def test_normalize_drops_empty_projects_section():
    normalized = normalize_resume(
        {"name": "Ada", "sections": [{"title": "Projects", "projects": []}]}
    )
    assert normalized["sections"] == []


def test_generate_resume_tex_writes_file(tailored_data, tmp_path):
    from render_pdf import generate_resume_tex

    tex = generate_resume_tex(tailored_data, tmp_path / "resume.tex")
    assert tex.exists()
    text = tex.read_text()
    assert "\\documentclass" in text
    assert "Ada Lovelace" in text


def test_generate_resume_pdf_latex_calls_compile(tailored_data, tmp_path, monkeypatch):
    import render_pdf

    calls = {}

    def fake_compile(tex_path, out_pdf, engine="pdflatex", timeout=120):
        calls["tex"] = Path(tex_path)
        Path(out_pdf).write_bytes(b"%PDF-fake")
        return Path(out_pdf)

    monkeypatch.setattr(render_pdf, "compile_latex_to_pdf", fake_compile)
    out = tmp_path / "resume.pdf"
    result = render_pdf.generate_resume_pdf(tailored_data, out, template="latex")
    assert result == out
    assert out.read_bytes().startswith(b"%PDF")
    assert calls["tex"].with_suffix(".tex").exists()


def test_main_latex_missing_engine_reports_install_hint(tmp_path, capsys, monkeypatch):
    import latex
    import render_pdf

    data_file = tmp_path / "r.json"
    data_file.write_text(
        json.dumps({"name": "Ada", "sections": [{"title": "Summary", "content": "Hi"}]})
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "render_pdf.py",
            "--data",
            str(data_file),
            "--out",
            str(tmp_path / "r.pdf"),
            "--template",
            "latex",
        ],
    )
    monkeypatch.setattr(
        latex,
        "resolve_pdflatex",
        lambda engine="pdflatex": (_ for _ in ()).throw(
            RuntimeError("failed: pdflatex not found — install TeX Live")
        ),
    )
    rc = render_pdf.main()
    assert rc == 1
    assert "failed: pdflatex not found" in capsys.readouterr().err
