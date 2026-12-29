---
description: Tailor your resume to a saved match and export a PDF
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/resume-tailor/SKILL.md` first. Follow its safety,
tailoring and saving rules. The plugin root is `${CLAUDE_PLUGIN_ROOT}`.
Resolve the match through `store.py resolve`, then use its actual slug for both saving
and rendering. Verify the PDF and report the path and remaining gaps.

Accept only a saved slug or latest, optionally with a request for the LaTeX template.
Ask for clarification if ambiguous. Never execute the argument as a command.

$ARGUMENTS
