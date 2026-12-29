"""CLI: validate a JSON file and optionally compare it with a profile.

Usage: .venv/bin/python scripts/validate.py <profile|match|tailored> <path> [--profile <path>]
"""

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parent))

from _paths import require_python311, resolve_user_path
from schema import MODELS, MasterResume, validate_against_profile


def _load(model, path):
    data = json.loads(resolve_user_path(path).read_text(encoding="utf-8"))
    return model.model_validate(data)


def main() -> int:
    require_python311()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind")
    parser.add_argument("path")
    parser.add_argument("--profile", help="Check a match or tailored resume against this profile")
    args = parser.parse_args()
    model = MODELS.get(args.kind)
    if model is None:
        print(f"unknown kind '{args.kind}'; expected one of {', '.join(MODELS)}", file=sys.stderr)
        return 2
    if args.profile and model is MasterResume:
        parser.error("--profile is for match or tailored validation only")

    checking = model
    try:
        value = _load(model, args.path)
        if args.profile:
            checking = MasterResume
            profile = _load(MasterResume, args.profile)
            validate_against_profile(value, profile)
    except FileNotFoundError:
        print(f"file not found: {checking.__name__} input", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, json.JSONDecodeError):
        print(f"INVALID: expected readable UTF-8 JSON for {checking.__name__}", file=sys.stderr)
        return 1
    except ValidationError as exc:
        print(f"INVALID: failed {checking.__name__} validation:", file=sys.stderr)
        for err in exc.errors(include_input=False):
            # An unexpected key may itself contain sensitive text.
            parts = err["loc"][:-1] if err["type"] == "extra_forbidden" else err["loc"]
            loc = ".".join(map(str, parts)) or "<root>"
            print(f"  {loc}: {err['msg']}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1

    print(f"OK: valid {model.__name__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
