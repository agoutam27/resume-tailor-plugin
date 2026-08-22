---
description: Build data/profile.json from one or more existing resume files
---

# Setup Profile

Build the master resume profile from the user's existing resume(s).

Arguments — one or more paths to resume PDFs or `.txt` files:

```text
$ARGUMENTS
```

## Dispatch

1. Read the `resume-tailor` skill (`skills/resume-tailor/SKILL.md` in this plugin) and
   follow its **Profile extraction rules** and schema reference exactly.
2. For each path given, run `.venv/bin/python scripts/parse_document.py <path>` to get raw text.
   If no path was given, ask the user for one.
3. Structure the text into `MasterResume` JSON. With multiple resumes, merge and dedupe
   per the skill's merge rules and surface any conflicts.
4. Write `data/profile.json`, then run `.venv/bin/python scripts/validate.py profile data/profile.json`.
   Fix and re-validate until it passes.
5. Show a summary (name, contact, job count, skill count) and invite corrections — later
   edits are plain chat requests, no command needed.
