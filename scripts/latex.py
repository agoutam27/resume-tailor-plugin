"""LaTeX helpers: text escaping and pdflatex compilation for resume rendering.

Usage: .venv/bin/python scripts/render_pdf.py --data <json> --out <pdf> --template latex
"""

import shutil
import subprocess
from pathlib import Path

PDFLATEX_MISSING_MSG = (
    "failed: pdflatex not found — install TeX Live "
    "(macOS: brew install --cask mactex-no-gui; "
    "Debian/Ubuntu: sudo apt install texlive-latex-extra texlive-fonts-extra)"
)

_ESCAPES = {
    "\\": "\\textbackslash{}",
    "&": "\\&",
    "%": "\\%",
    "$": "\\$",
    "#": "\\#",
    "_": "\\_",
    "{": "\\{",
    "}": "\\}",
    "~": "\\textasciitilde{}",
    "^": "\\textasciicircum{}",
    "<": "\\textless{}",
    ">": "\\textgreater{}",
}


def escape_latex(text: str | None) -> str:
    """Escape user text for safe interpolation into the .tex template."""
    if not text:
        return ""
    return "".join(_ESCAPES.get(ch, ch) for ch in str(text))


def resolve_pdflatex(engine: str = "pdflatex") -> str:
    """Return the engine executable path or raise with an install hint."""
    found = shutil.which(engine)
    if found:
        return found
    raise RuntimeError(PDFLATEX_MISSING_MSG)


def compile_latex_to_pdf(
    tex_path: Path, out_pdf: Path, engine: str = "pdflatex", timeout: int = 120
) -> Path:
    """Compile tex_path to out_pdf with two pdflatex passes. Keeps .tex on failure."""
    exe = resolve_pdflatex(engine)
    tex_path = Path(tex_path)
    out_pdf = Path(out_pdf)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        proc = subprocess.run(
            [exe, "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
            cwd=str(tex_path.parent),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
            raise RuntimeError(
                f"failed: pdflatex could not compile {tex_path} ({' '.join(tail)})"
            )
    generated = tex_path.with_suffix(".pdf")
    if generated.resolve() != out_pdf.resolve():
        out_pdf.write_bytes(generated.read_bytes())
    if not out_pdf.exists() or out_pdf.stat().st_size == 0:
        raise RuntimeError(f"failed: pdflatex could not compile {tex_path} (no PDF produced)")
    return out_pdf
