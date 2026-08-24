"""Shared path anchoring and interpreter guard for the plugin's scripts.

All plugin-owned locations derive from PLUGIN_ROOT so scripts behave
identically regardless of the current working directory. User-supplied
relative paths are resolved against PLUGIN_ROOT; absolute paths pass
through unchanged.
"""

import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PLUGIN_ROOT / "data"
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
    """Anchor relative user paths to PLUGIN_ROOT; keep absolute paths as given."""
    path = Path(p)
    return path if path.is_absolute() else PLUGIN_ROOT / path
