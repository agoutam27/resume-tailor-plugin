"""CLI: extract raw text from a PDF or plain-text file and print it to stdout.

Usage: .venv/bin/python scripts/parse_document.py <path>
"""

import sys
from pathlib import Path

from _paths import require_python311


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        import pdfplumber

        with pdfplumber.open(str(path)) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n\n".join(pages).strip()
    if path.suffix.lower() != ".txt":
        raise ValueError("Expected PDF or UTF-8 text")
    return path.read_text(encoding="utf-8-sig").strip()


def main() -> int:
    require_python311()
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <path-to-pdf-or-txt>", file=sys.stderr)
        return 2

    path = Path(sys.argv[1]).expanduser()
    if not path.is_file():
        print(f"file not found: {path}", file=sys.stderr)
        return 1

    if path.suffix.lower() not in {".pdf", ".txt"}:
        print("unsupported format — use a text-based PDF or UTF-8 .txt file", file=sys.stderr)
        return 1
    try:
        text = extract_text(path)
    except UnicodeDecodeError:
        print("failed: save the document as UTF-8 text", file=sys.stderr)
        return 1
    except Exception:  # noqa: BLE001 — any pdfplumber/pdfminer failure maps to the friendly line
        print(
            "failed: could not extract text — file may be corrupt or a scanned image; "
            "ask user for a text-based PDF or paste the text",
            file=sys.stderr,
        )
        return 1

    if not text:
        print(f"no text could be extracted from {path}", file=sys.stderr)
        return 1

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
