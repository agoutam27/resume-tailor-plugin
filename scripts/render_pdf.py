"""CLI: render a validated tailored resume via Playwright/Chromium or pdflatex.

Usage: .venv/bin/python scripts/render_pdf.py --data <json-file> --out <pdf-path> [--profile <profile-json>] [--template html|latex] [--tex-out <tex-path>]
"""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from jinja2 import Environment, FileSystemLoader

sys.path.insert(0, str(Path(__file__).parent))

from _browser import resolve_chromium_executable
from _paths import TEMPLATES_DIR, require_python311, resolve_user_path
from latex import compile_latex_to_pdf, escape_latex
from normalize import normalize_resume
from schema import MasterResume


def _write_private(path: Path, content: bytes) -> None:
    """Use the destination filesystem so replacement is atomic."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as staging:
        temp = Path(staging) / "output"
        temp.write_bytes(content)
        temp.chmod(0o600)
        temp.replace(path)


def _tex_bytes(normalized: dict) -> bytes:
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=False)
    env.filters["latex_escape"] = escape_latex
    return env.get_template("resume.tex.j2").render(**normalized).encode("utf-8")


def generate_resume_tex(resume_data: dict, tex_out: str | Path) -> Path:
    tex_path = resolve_user_path(tex_out)
    _write_private(tex_path, _tex_bytes(normalize_resume(resume_data)))
    return tex_path


def _html_pdf(normalized: dict) -> bytes:
    from playwright.sync_api import Error, sync_playwright

    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)
    html = env.get_template("resume.html").render(**normalized)
    try:
        executable = resolve_chromium_executable()
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=executable)
            try:
                page = browser.new_page(java_script_enabled=False, offline=True)
                page.set_content(html, wait_until="load")
                return page.pdf(prefer_css_page_size=True, print_background=True)
            finally:
                browser.close()
    except Error:
        raise RuntimeError("failed: Chromium could not render the resume") from None


def generate_resume_pdf(
    resume_data: dict,
    output_path: str | Path,
    template: str = "html",
    tex_out: str | Path | None = None,
    profile: MasterResume | None = None,
) -> Path:
    normalized = normalize_resume(resume_data, profile)
    out = resolve_user_path(output_path)
    if out.suffix.lower() != ".pdf":
        raise RuntimeError("failed: --out must end in .pdf")
    if template == "latex":
        tex = resolve_user_path(tex_out) if tex_out else out.with_suffix(".tex")
        if tex.suffix.lower() != ".tex":
            raise RuntimeError("failed: --tex-out must end in .tex")
        # Publish neither output until compilation has completed successfully.
        out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with TemporaryDirectory(dir=out.parent) as staging:
            source = Path(staging) / "resume.tex"
            source.write_bytes(_tex_bytes(normalized))
            pdf = compile_latex_to_pdf(source, source.with_suffix(".pdf"))
            _write_private(tex, source.read_bytes())
            pdf.replace(out)
    elif template == "html" and tex_out is None:
        pdf_bytes = _html_pdf(normalized)
        if not pdf_bytes.startswith(b"%PDF-"):
            raise RuntimeError("failed: Chromium did not return a PDF")
        _write_private(out, pdf_bytes)
    else:
        raise RuntimeError("failed: --tex-out requires --template latex")
    return out


def main() -> int:
    require_python311()
    parser = argparse.ArgumentParser(description="Render a tailored resume JSON file to PDF.")
    parser.add_argument("--data", required=True, type=Path, help="path to the tailored JSON")
    parser.add_argument("--profile", type=Path, help="cross-check against this master profile")
    parser.add_argument("--out", required=True, type=Path, help="path to write the PDF to")
    parser.add_argument("--template", choices=["html", "latex"], default="html")
    parser.add_argument("--tex-out", type=Path, default=None)
    args = parser.parse_args()

    try:
        data_path = resolve_user_path(args.data)
        if not data_path.is_file():
            print(f"file not found: {data_path}", file=sys.stderr)
            return 1
        resume_data = json.loads(data_path.read_text(encoding="utf-8"))
        profile = None
        if args.profile:
            profile = MasterResume.model_validate_json(resolve_user_path(args.profile).read_bytes())
        out = generate_resume_pdf(
            resume_data, args.out, template=args.template, tex_out=args.tex_out, profile=profile
        )
    except json.JSONDecodeError as exc:
        print(f"failed: could not parse {args.data} as JSON ({exc})", file=sys.stderr)
        print(
            f"check that {args.data} is valid TailoredResume JSON "
            f"(scripts/validate.py tailored {args.data})",
            file=sys.stderr,
        )
        return 1
    except ValueError:
        print(
            "failed: invalid resume, path or profile mismatch, run scripts/validate.py",
            file=sys.stderr,
        )
        return 1
    except OSError:
        print("failed: could not read input or write output", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
