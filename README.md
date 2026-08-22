# Resume Tailor — Claude Code plugin

A single-user Claude Code plugin for the "tailor my resume to this job" workflow: build a
master profile from your existing resumes, score a job posting against it, and export a
tailored PDF.

Claude does the reasoning — parsing, scoring, and tailoring all happen inline in the chat
session, guided by the rules in `skills/resume-tailor/SKILL.md`. There is no LLM API call
and no API key. The Python scripts only do the mechanical work Claude can't: extracting
text from PDFs, fetching job postings, validating JSON against a schema, and rendering HTML
to PDF.

## Requirements

This plugin runs Python scripts on your machine, so — unlike most Claude Code plugins —
it needs local setup beyond installing the plugin itself:

- **Claude Code**, with the built-in `WebFetch` tool available (used to fetch job posting
  URLs).
- **Python 3.11+**. Older versions will fail fast with a clear error rather than a cryptic
  one — see [Python setup](#python-setup).
- **Python packages**: `pdfplumber`, `weasyprint`, `jinja2`, `pydantic` (installed via pip,
  see below).
- **WeasyPrint's native libraries** (Pango, cairo, gdk-pixbuf) — required only for
  rendering the final PDF; not a pip package, see
  [WeasyPrint system dependency](#weasyprint-system-dependency).
- **Optional — `requests` + Playwright with a Chromium download** — only needed if
  `/match-job` is given a URL from a job board that WebFetch can't read directly (e.g. a
  client-rendered single-page app). See [Job-fetching dependency](#job-fetching-dependency).

## Workflow

```
/setup-profile ~/Documents/resume.pdf          -> data/profile.json
/match-job https://example-job-board.com/...   -> data/matches/<slug>.json
/tailor-resume latest                          -> data/resumes/<slug>.json + <slug>.pdf
```

- **`/setup-profile <path(s)>`** — extracts text from one or more resume files and structures
  it into a validated `MasterResume`. Multiple resumes are merged and deduped. After this,
  edits are plain chat ("update my email", "add this certification") — no command needed.
- **`/match-job <job-url | file-path | pasted text>`** — job URLs from any board are fetched
  with `WebFetch` first, falling back to `fetch_job.py`'s headless-browser render for
  client-rendered pages; files go through `parse_document.py`; anything else is treated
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

Requires Python 3.11 or later — check with `python3 --version` first. If your default
`python3` is older, install a newer one (e.g. `brew install python@3.11` on macOS,
`apt install python3.11` on Debian/Ubuntu, or from python.org on Windows) and substitute it
for `python3` below.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Claude Code runs the plugin's scripts from wherever it checked out this repo locally
(shown in [Install](#install)), always through `.venv/bin/python` (`.venv\Scripts\python.exe`
on Windows) rather than a bare `python`/`python3` — that's what guarantees the 3.11+
requirement above is actually met, regardless of what else is on your system PATH. Keep the
virtualenv in place there; it isn't something you activate once and forget.

### WeasyPrint system dependency

WeasyPrint needs native Pango/cairo/gdk-pixbuf libraries that pip cannot install. If
`import weasyprint` fails with an `OSError` about `libgobject` or `libpango`, install them:

```bash
brew install pango                                    # macOS
sudo apt install libpango-1.0-0 libpangocairo-1.0-0    # Debian/Ubuntu
sudo dnf install pango                                 # Fedora
```

On macOS you may also need to point the loader at Homebrew's libs in the shell that runs
the scripts:

```bash
export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib:$DYLD_FALLBACK_LIBRARY_PATH"
```

On Windows, install the GTK3 runtime libraries (WeasyPrint's docs link an installer) so the
same native libraries are on `PATH`.

Everything except PDF rendering works without it — `test_render_pdf.py` skips itself when
WeasyPrint can't be imported.

### Job-fetching dependency

`/match-job` reads most job posting URLs with Claude Code's built-in `WebFetch` tool — no
extra setup needed. Some job boards render the posting client-side in JavaScript (WebFetch
then sees an empty page shell), in which case the skill falls back to `scripts/fetch_job.py`,
which needs a real headless browser:

```bash
pip install -e ".[fetch]"
playwright install chromium   # one-time ~150-300MB browser download
```

If this extra isn't installed, `/match-job` still works for any URL WebFetch can read
directly — it just can't fall back for client-rendered pages, and will ask you to paste the
job text instead.

## Scripts

| Command | Purpose |
| --- | --- |
| `.venv/bin/python scripts/parse_document.py <path>` | Print raw text from a PDF or `.txt` file |
| `.venv/bin/python scripts/fetch_job.py <url>` | Print visible text from a job posting URL, falling back to a headless-browser render if needed |
| `.venv/bin/python scripts/validate.py profile\|match\|tailored <path>` | Validate a JSON file against its schema |
| `.venv/bin/python scripts/render_pdf.py --data <json> --out <pdf>` | Render a tailored resume to PDF |

## Tests

With the virtualenv activated (`source .venv/bin/activate`):

```bash
pytest
ruff check .
```

Or without activating it: `.venv/bin/python -m pytest` / `.venv/bin/python -m ruff check .`.
