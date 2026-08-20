---
description: Score a job posting against data/profile.json and save the match result
---

# Match Job

Score how well the user's profile fits a job posting.

Argument — a LinkedIn URL, a path to a job description PDF/`.txt`, or pasted job text:

```text
$ARGUMENTS
```

## Dispatch

1. Read the `resume-tailor` skill (`skills/resume-tailor/SKILL.md` in this plugin) and
   follow its **Job extraction rules** and **Matching rules** exactly.
2. Get the job text: a `linkedin.com` URL uses the `WebFetch` tool; an existing file path
   uses `python scripts/parse_document.py <path>`; anything else is pasted job text.
3. Load `data/profile.json`. If it is missing, stop and tell the user to run
   `/setup-profile` first.
4. Score fit 1-10 with reasoning, required skills, and matched/missing split per the
   skill's rubric.
5. Write `data/matches/<slug>.json` (slug per the skill), then run
   `python scripts/validate.py match data/matches/<slug>.json`. Fix and re-validate until
   it passes.
6. Print a readable summary and name the slug, so the user can run `/tailor-resume <slug>`.
