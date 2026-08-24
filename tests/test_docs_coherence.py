"""Docs-coherence checks: docstring Usage lines match the real invocation, and
SKILL.md documents the Chromium install-consent step.

Exactly two machine-checkable assertions, per the hardening plan's cap.
"""

from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
REPO_ROOT = SCRIPTS_DIR.parent


def _usage_lines() -> list[tuple[str, str]]:
    """Return (relative-file, line) pairs for every line starting with 'Usage:'."""
    found = []
    for script in sorted(SCRIPTS_DIR.glob("*.py")):
        for line in script.read_text().splitlines():
            if line.startswith("Usage:"):
                found.append((script.name, line))
    return found


def test_usage_lines_use_venv_python():
    """Every module-docstring Usage: line must invoke the plugin venv interpreter.

    Claude Code runs these scripts through `.venv/bin/python` (see README), so a
    bare `python` in a Usage line tells the reader to run them wrong.
    """
    bad = [(name, line) for name, line in _usage_lines() if not line.startswith("Usage: .venv/bin/python")]
    assert not bad, f"Usage lines not starting with '.venv/bin/python': {bad}"


def test_skill_md_documents_chromium_consent():
    """SKILL.md must contain the exact chromium install hint from scripts/_browser.py,
    proving the ask-before-download consent step is documented."""
    skill_text = (REPO_ROOT / "skills" / "resume-tailor" / "SKILL.md").read_text()
    assert "playwright install chromium" in skill_text, (
        "SKILL.md missing the chromium install hint 'playwright install chromium' "
        "(consent step for the ~150-300MB download)"
    )
