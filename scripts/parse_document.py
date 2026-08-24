"""CLI: extract raw text from a PDF or plain-text file and print it to stdout.

Usage: python scripts/parse_document.py <path>
"""

import sys
from pathlib import Path

from _paths import resolve_user_path


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        import pdfplumber

        with pdfplumber.open(str(path)) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n\n".join(pages).strip()
    return path.read_text(errors="replace").strip()


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <path-to-pdf-or-txt>", file=sys.stderr)
        return 2

    path = resolve_user_path(sys.argv[1])
    if not path.exists():
        print(f"file not found: {path}", file=sys.stderr)
        return 1

    text = extract_text(path)
    if not text:
        print(f"no text could be extracted from {path}", file=sys.stderr)
        return 1

    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
