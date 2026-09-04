---
description: Tailor the profile to a saved match and render a PDF resume
---

# Tailor Resume

Tailor the master profile to a previously scored job and export a PDF.

Argument — a match slug, or `latest` for the most recent match:

```text
$ARGUMENTS
```

## Dispatch

1. Read the `resume-tailor` skill (`skills/resume-tailor/SKILL.md` in this plugin) and
   follow its **Tailoring rules** exactly — especially the Experience rules about keeping
   exact titles/companies/dates and never fabricating.
2. Resolve the slug (`latest` = most recently modified file in `data/matches/`) and load
   both `data/profile.json` and `data/matches/<slug>.json`. If either is missing, say which
   command to run first.
3. Tailor Summary, Skills, Experience, Projects, and Education into the `TailoredResume`
   shape (Projects only when `data/profile.json`'s top-level `projects` list is non-empty).
4. Write `data/resumes/<slug>.json`, then run
   `.venv/bin/python scripts/validate.py tailored data/resumes/<slug>.json`. Fix and re-validate
   until it passes.
5. Render (default HTML):
   `.venv/bin/python scripts/render_pdf.py --data data/resumes/<slug>.json --out data/resumes/<slug>.pdf`
   For the LaTeX template, add `--template latex` (writes `data/resumes/<slug>.tex` too).
6. Report the PDF path and flag the match's missing skills as gaps worth reviewing.
