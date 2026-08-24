import pytest
from _browser import resolve_chromium_executable
from normalize import normalize_resume
from render_pdf import generate_resume_pdf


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
