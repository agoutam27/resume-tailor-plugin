"""Validate and atomically save profile, match and tailored records from standard input.

Usage: .venv/bin/python scripts/store.py profile|match|tailored|resolve|migrate [argument]
"""

import argparse
import os
import re
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path

from _paths import DATA_DIR, require_python311
from pydantic import ValidationError
from schema import MODELS, MasterResume, MatchResult, validate_against_profile

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _check_storage(*, create=False):
    for directory in (DATA_DIR.parent, DATA_DIR, DATA_DIR / "matches", DATA_DIR / "resumes"):
        if directory.is_symlink():
            raise ValueError("Refusing a linked storage directory.")
        if not create:
            continue
        directory.mkdir(mode=0o700, exist_ok=True)
        if os.name == "posix":
            directory.chmod(0o700)


def resolve_match(slug: str) -> Path:
    _check_storage()
    matches = DATA_DIR / "matches"
    if slug == "latest":
        candidates = (
            p
            for p in matches.glob("*.json")
            if p.is_file() and not p.is_symlink() and SLUG.fullmatch(p.stem)
        )
        path = max(candidates, key=lambda p: (p.stat().st_mtime_ns, p.name), default=None)
    elif SLUG.fullmatch(slug) and len(slug) <= 160:
        path = matches / f"{slug}.json"
    else:
        raise ValueError("Invalid match slug.")
    if path is None or path.is_symlink() or not path.is_file():
        raise ValueError("No matching job. Run /resume-tailor:match-job first.")
    return path


def _new_match(value: MatchResult) -> Path:
    label = unicodedata.normalize("NFKD", f"{value.job_company}-{value.job_title}")
    text = label.encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", text)[:120].strip("-") or "job"
    slug = base if base != "latest" else "job-latest"
    index = 1
    while any(
        os.path.lexists(DATA_DIR / folder / (slug + ext))
        for folder, ext in (
            ("matches", ".json"),
            ("resumes", ".json"),
            ("resumes", ".pdf"),
            ("resumes", ".tex"),
        )
    ):
        index += 1
        slug = f"{base}-{index}"
    return DATA_DIR / "matches" / (slug + ".json")


def save(kind: str, payload: bytes, slug: str = "") -> Path:
    value = MODELS[kind].model_validate_json(payload)
    _check_storage()
    dest = DATA_DIR / "profile.json"
    if dest.is_symlink():
        raise ValueError("Refusing a linked profile.")
    if kind != "profile":
        if not dest.is_file():
            raise ValueError("Run /resume-tailor:setup-profile first.")
        profile = MasterResume.model_validate_json(dest.read_bytes())
        validate_against_profile(value, profile)
        if kind == "match":
            dest = _new_match(value)
        else:
            match = resolve_match(slug)
            validate_against_profile(MatchResult.model_validate_json(match.read_bytes()), profile)
            dest = DATA_DIR / "resumes" / match.name

    _check_storage(create=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / "record.json"
        staged.write_text(
            value.model_dump_json(indent=2, exclude_none=True) + "\n", encoding="utf-8"
        )
        staged.chmod(0o600)
        if kind == "match":
            os.link(staged, dest)  # Never replace an unrelated match, even on a race.
        else:
            staged.replace(dest)
    return dest


def migrate(source: Path) -> Path:
    """Copy existing records once, preserving the originals and all historical exports."""
    source = source.expanduser().resolve()
    if not (source / "profile.json").is_file() or source == DATA_DIR.resolve():
        raise ValueError("Select a legacy data directory containing profile.json.")
    if DATA_DIR.is_symlink() or DATA_DIR.parent.is_symlink() or DATA_DIR.exists():
        raise ValueError("Destination already exists. No records were changed.")
    DATA_DIR.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DATA_DIR.parent) as tmp:
        staged = Path(tmp) / "data"
        staged.mkdir(mode=0o700)
        for folder, suffixes in (
            ("", {".json"}),
            ("matches", {".json"}),
            ("resumes", {".json", ".pdf", ".tex"}),
        ):
            src = source / folder
            if src.is_symlink():
                raise ValueError("Legacy directory contains a symbolic link.")
            (staged / folder).mkdir(mode=0o700, exist_ok=True)
            if folder and not src.exists():
                continue
            files = src.iterdir() if folder else [src / "profile.json"]
            for file in files:
                if file.is_symlink():
                    raise ValueError("Legacy data contains a symbolic link.")
                if file.is_file() and file.suffix in suffixes:
                    copied = staged / folder / file.name
                    shutil.copy2(file, copied)
                    copied.chmod(0o600)
        staged.rename(DATA_DIR)
    return DATA_DIR


def main() -> int:
    require_python311()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=[*MODELS, "resolve", "migrate"])
    parser.add_argument("argument", nargs="?")
    args = parser.parse_args()
    if (args.action in ("resolve", "migrate", "tailored")) != bool(args.argument):
        parser.error("Only resolve, migrate and tailored take one required argument.")
    try:
        if args.action == "resolve":
            print(resolve_match(args.argument))
        elif args.action == "migrate":
            print(migrate(Path(args.argument)))
        else:
            print(save(args.action, sys.stdin.buffer.read(), args.argument))
    except ValidationError as exc:
        for err in exc.errors(include_input=False):
            loc = err["loc"][:-1] if err["type"] == "extra_forbidden" else err["loc"]
            print("INVALID:", ".".join(map(str, loc)) or "record", err["type"], file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    except OSError:
        print("Could not access private storage. Check paths and permissions.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
