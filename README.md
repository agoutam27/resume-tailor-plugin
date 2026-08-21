# Resume Tailor — Claude Code plugin

A single-user Claude Code plugin for the "tailor my resume to this job" workflow: build a
master profile from your existing resumes, score a job posting against it, and export a
tailored PDF.

Claude does the reasoning — parsing, scoring, and tailoring all happen inline in the chat
session, guided by the rules in `skills/resume-tailor/SKILL.md`. There is no LLM API call
and no API key. The Python scripts only do the mechanical work Claude can't: extracting
text from PDFs, validating JSON against a schema, and rendering HTML to PDF.

## Workflow

```
/setup-profile ~/Documents/resume.pdf          -> data/profile.json
/match-job https://linkedin.com/jobs/view/...  -> data/matches/<slug>.json
/tailor-resume latest                          -> data/resumes/<slug>.json + <slug>.pdf
```

- **`/setup-profile <path(s)>`** — extracts text from one or more resume files and structures
  it into a validated `MasterResume`. Multiple resumes are merged and deduped. After this,
  edits are plain chat ("update my email", "add this certification") — no command needed.
- **`/match-job <linkedin-url | file-path | pasted text>`** — LinkedIn URLs are fetched with
  the built-in `WebFetch` tool, files go through `parse_document.py`, anything else is treated
  as pasted job text. Produces a 1-10 fit score with reasoning and a matched/missing skills split.
- **`/tailor-resume <slug|latest>`** — tailors each section against the saved match under
  strict no-fabrication rules, then renders the PDF.

All personal data lives under `data/`, which is gitignored.

## Install

This repo is a Claude Code plugin marketplace (`.claude-plugin/marketplace.json`) containing
a single plugin, `resume-tailor`. From any Claude Code session:

```
/plugin marketplace add agoutam27/resume-tailor-plugin
/plugin install resume-tailor@resume-tailor-plugin
/reload-plugins
```

Then run the commands from any session. Confirm it loaded with `/plugin list`. The plugin's
scripts run from wherever Claude Code checks out the marketplace repo locally, so keep the
virtualenv below in place there.

To update to the latest version later:

```
/plugin marketplace update resume-tailor-plugin
```

## Python setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### WeasyPrint system dependency

WeasyPrint needs native Pango/cairo/gdk-pixbuf libraries that pip cannot install. If
`import weasyprint` fails with an `OSError` about `libgobject` or `libpango`, install them:

```bash
brew install pango          # macOS
```

On macOS you may also need to point the loader at Homebrew's libs in the shell that runs
the scripts:

```bash
export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib:$DYLD_FALLBACK_LIBRARY_PATH"
```

Everything except PDF rendering works without it — `test_render_pdf.py` skips itself when
WeasyPrint can't be imported.

## Scripts

| Command | Purpose |
| --- | --- |
| `python scripts/parse_document.py <path>` | Print raw text from a PDF or `.txt` file |
| `python scripts/validate.py profile\|match\|tailored <path>` | Validate a JSON file against its schema |
| `python scripts/render_pdf.py --data <json> --out <pdf>` | Render a tailored resume to PDF |

## Tests

```bash
pytest
ruff check .
```
