"""LaTeX helpers: text escaping and pdflatex compilation for resume rendering.

Usage: .venv/bin/python scripts/render_pdf.py --data <json> --out <pdf> --template latex
"""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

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
    """Compile a private copy so stale PDFs and auxiliary files cannot escape."""
    exe = resolve_pdflatex(engine)
    out_pdf = Path(out_pdf)
    out_pdf.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_pdf.parent) as workdir:
        source = Path(workdir) / "resume.tex"
        shutil.copyfile(tex_path, source)
        try:
            for _ in range(2):
                subprocess.run(
                    [
                        exe,
                        "-no-shell-escape",
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        source.name,
                    ],
                    cwd=workdir,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=timeout,
                    check=True,
                )
        except subprocess.TimeoutExpired:
            raise RuntimeError("failed: pdflatex timed out") from None
        except subprocess.CalledProcessError:
            raise RuntimeError("failed: pdflatex could not compile the resume") from None

        generated = source.with_suffix(".pdf")
        if not generated.is_file() or not generated.read_bytes().startswith(b"%PDF-"):
            raise RuntimeError("failed: pdflatex could not compile the resume (no PDF produced)")
        generated.chmod(0o600)
        generated.replace(out_pdf)
    return out_pdf
