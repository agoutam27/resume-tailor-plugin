from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from latex import escape_latex
from normalize import normalize_resume

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"


def _render_tex(data: dict) -> str:
    normalized = normalize_resume(data)
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=False)
    env.filters["latex_escape"] = escape_latex
    return env.get_template("resume.tex.j2").render(**normalized)


def test_tex_renders_all_sections(tailored_data):
    tex = _render_tex(tailored_data)
    assert "\\usepackage{titlesec}" in tex
    assert "Ada Lovelace" in tex
    assert "\\section{Summary}" in tex
    assert "\\section{Skills}" in tex
    assert "\\section{Experience}" in tex
    assert "Analytical Co" in tex
    assert "\\section{Education}" in tex


def test_tex_escapes_specials():
    data = {
        "name": "A & B",
        "email": "a@example.com",
        "sections": [{"title": "Summary", "content": "100% fees_2024 $x$"}],
    }
    tex = _render_tex(data)
    assert "A \\& B" in tex
    assert "100\\% fees\\_2024 \\$x\\$" in tex


def test_tex_drops_empty_sections():
    tex = _render_tex({"name": "Ada", "sections": [{"title": "Skills", "items": []}]})
    assert "\\section{Skills}" not in tex
