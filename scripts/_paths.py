"""Keep private records outside the versioned plugin installation."""

import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path.home() / ".resume-tailor" / "data"
TEMPLATES_DIR = PLUGIN_ROOT / "templates"
SCRIPTS_DIR = PLUGIN_ROOT / "scripts"


def require_python311() -> None:
    """Fail fast when running under an unsupported Python interpreter."""
    if sys.version_info < (3, 11):  # noqa: UP036 — guards against running under an unsupported interpreter
        raise SystemExit(
            f"resume-tailor requires Python 3.11+, found {sys.version.split()[0]}.\n"
            "Run scripts through the project's virtualenv, e.g. .venv/bin/python "
            "(.venv\\Scripts\\python.exe on Windows) — see README.md > Python setup."
        )


def resolve_user_path(p: str | Path) -> Path:
    """Map logical data/ paths to private storage. Keep explicit absolute paths."""
    path = Path(p).expanduser()
    if path.is_absolute():
        return path
    if path.parts[:1] == ("data",):
        if DATA_DIR.parent.is_symlink() or DATA_DIR.is_symlink():
            raise ValueError("Refusing linked private storage.")
        target = DATA_DIR.joinpath(*path.parts[1:])
        if ".." in path.parts or not target.resolve().is_relative_to(DATA_DIR.resolve()):
            raise ValueError("Invalid data path.")
        return target
    return PLUGIN_ROOT / path
