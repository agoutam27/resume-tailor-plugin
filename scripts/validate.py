"""CLI: validate a JSON file against one of the schema models.

Usage: .venv/bin/python scripts/validate.py <profile|match|tailored> <path>
"""

import json
import sys
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parent))

from _paths import require_python311, resolve_user_path
from schema import MODELS


def main() -> int:
    require_python311()
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} <{'|'.join(MODELS)}> <path>", file=sys.stderr)
        return 2

    kind, path = sys.argv[1], resolve_user_path(sys.argv[2])
    model = MODELS.get(kind)
    if model is None:
        print(f"unknown kind '{kind}'; expected one of {', '.join(MODELS)}", file=sys.stderr)
        return 2
    if not path.exists():
        print(f"file not found: {path}", file=sys.stderr)
        return 1

    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        print(f"INVALID: {path} is not valid JSON: {e}", file=sys.stderr)
        return 1

    try:
        model.model_validate(data)
    except ValidationError as e:
        print(f"INVALID: {path} failed {model.__name__} validation:", file=sys.stderr)
        for err in e.errors():
            loc = ".".join(str(p) for p in err["loc"]) or "<root>"
            print(f"  {loc}: {err['msg']}", file=sys.stderr)
        return 1

    print(f"OK: {path} is a valid {model.__name__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
