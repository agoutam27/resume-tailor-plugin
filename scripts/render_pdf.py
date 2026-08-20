"""CLI: render a tailored-resume JSON file to a PDF via Jinja2 + WeasyPrint.

Usage: python scripts/render_pdf.py --data <json-file> --out <pdf-path>
"""

import argparse
import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

sys.path.insert(0, str(Path(__file__).parent))

from normalize import normalize_resume

TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


def generate_resume_pdf(resume_data: dict, output_path: str | Path) -> Path:
    from weasyprint import HTML

    normalized = normalize_resume(resume_data)
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=True)
    html_content = env.get_template("resume.html").render(**normalized)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html_content).write_pdf(str(output_path))
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a tailored resume JSON file to PDF.")
    parser.add_argument("--data", required=True, type=Path, help="path to the tailored JSON")
    parser.add_argument("--out", required=True, type=Path, help="path to write the PDF to")
    args = parser.parse_args()

    if not args.data.exists():
        print(f"file not found: {args.data}", file=sys.stderr)
        return 1

    resume_data = json.loads(args.data.read_text())
    out = generate_resume_pdf(resume_data, args.out)
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
