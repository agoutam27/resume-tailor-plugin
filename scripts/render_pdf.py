"""CLI: render a tailored-resume JSON file to a PDF via Jinja2 + Playwright/Chromium (html) or pdflatex (latex).

Usage: .venv/bin/python scripts/render_pdf.py --data <json-file> --out <pdf-path> [--template html|latex] [--tex-out <tex-path>]
"""

import argparse
import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

sys.path.insert(0, str(Path(__file__).parent))

from _browser import resolve_chromium_executable
from _paths import TEMPLATES_DIR, require_python311, resolve_user_path
from latex import compile_latex_to_pdf, escape_latex
from normalize import normalize_resume


def generate_resume_tex(resume_data: dict, tex_out: str | Path) -> Path:
    normalized = normalize_resume(resume_data)
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=False)
    env.filters["latex_escape"] = escape_latex
    tex_content = env.get_template("resume.tex.j2").render(**normalized)
    tex_path = Path(tex_out)
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    tex_path.write_text(tex_content)
    return tex_path


def generate_resume_pdf(
    resume_data: dict,
    output_path: str | Path,
    template: str = "html",
    tex_out: str | Path | None = None,
) -> Path:
    if template == "latex":
        output_path = Path(output_path)
        default_tex = output_path.with_suffix(".tex")
        tex_path = Path(tex_out) if tex_out else default_tex
        generate_resume_tex(resume_data, tex_path)
        return compile_latex_to_pdf(tex_path, output_path)

    from playwright.sync_api import sync_playwright

    normalized = normalize_resume(resume_data)
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)
    html_content = env.get_template("resume.html").render(**normalized)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    executable = resolve_chromium_executable()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable)
        try:
            page = browser.new_page()
            page.set_content(html_content, wait_until="load")
            page.pdf(path=str(output_path), prefer_css_page_size=True, print_background=True)
        finally:
            browser.close()
    return output_path


def main() -> int:
    require_python311()
    parser = argparse.ArgumentParser(description="Render a tailored resume JSON file to PDF.")
    parser.add_argument("--data", required=True, type=Path, help="path to the tailored JSON")
    parser.add_argument("--out", required=True, type=Path, help="path to write the PDF to")
    parser.add_argument("--template", choices=["html", "latex"], default="html")
    parser.add_argument("--tex-out", type=Path, default=None)
    args = parser.parse_args()

    data_path = resolve_user_path(args.data)
    out_path = resolve_user_path(args.out)

    if not data_path.exists():
        print(f"file not found: {data_path}", file=sys.stderr)
        return 1

    try:
        resume_data = json.loads(data_path.read_text())
    except json.JSONDecodeError as exc:
        data_arg = str(args.data)
        print(f"failed: could not parse {data_arg} as JSON ({exc})", file=sys.stderr)
        print(
            f"check that {data_arg} is valid TailoredResume JSON "
            f"(scripts/validate.py tailored {data_arg})",
            file=sys.stderr,
        )
        return 1

    normalized = normalize_resume(resume_data)
    if not normalized["sections"]:
        print(
            "failed: nothing to render — tailored resume has no populated sections",
            file=sys.stderr,
        )
        return 1

    try:
        out = generate_resume_pdf(
            resume_data, out_path, template=args.template, tex_out=args.tex_out
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
