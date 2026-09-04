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
- **Python packages**: `pdfplumber`, `jinja2`, `pydantic`, `playwright` (installed via pip,
  see below).
- **Playwright's Chromium browser** — a one-time download used both to render the final PDF
  and, when needed, to fetch client-rendered job postings. See
  [Playwright browser setup](#playwright-browser-setup).
- **Optional — `requests`** — lets `/match-job` try a fast plain HTTP fetch for job URLs
  before falling back to the Chromium render. Not required; without it every fallback fetch
  just goes straight to Chromium.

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

### Playwright browser setup

PDF rendering (`render_pdf.py`) and the job-fetch fallback (`fetch_job.py`) both drive a
real headless Chromium via Playwright. After `pip install -e ".[dev]"` installs the
`playwright` package, do a one-time browser download:

```bash
playwright install chromium   # one-time ~150-300MB browser download
```

Without this, `render_pdf.py` fails outright (PDF rendering has no fallback), and
`/match-job` still works for any URL Claude Code's built-in `WebFetch` tool can read
directly — it just can't fall back for client-rendered job boards, and will ask you to
paste the job text instead.

Optionally, `pip install -e ".[fetch]"` adds `requests` so `/match-job` can try a fast plain
HTTP fetch before falling back to Chromium.

### LaTeX template setup

The default template is HTML (Chromium). For the Rezume-style LaTeX template:

```bash
# macOS:
brew install --cask mactex-no-gui
# Debian/Ubuntu:
sudo apt install texlive-latex-extra texlive-fonts-extra
which pdflatex   # must print a path before rendering
```

Render with:

```bash
.venv/bin/python scripts/render_pdf.py --data data/resumes/<slug>.json --out data/resumes/<slug>.pdf --template latex
```

The LaTeX path always writes the intermediate `.tex` next to the PDF
(`--tex-out <path>` overrides the location).

## Scripts

| Command | Purpose |
| --- | --- |
| `.venv/bin/python scripts/parse_document.py <path>` | Print raw text from a PDF or `.txt` file |
| `.venv/bin/python scripts/fetch_job.py <url>` | Print visible text from a job posting URL, falling back to a headless-browser render if needed |
| `.venv/bin/python scripts/validate.py profile\|match\|tailored <path>` | Validate a JSON file against its schema |
| `.venv/bin/python scripts/render_pdf.py --data <json> --out <pdf> [--template html\|latex]` | Render a tailored resume to PDF (LaTeX path also writes `.tex`) |

## Tests

With the virtualenv activated (`source .venv/bin/activate`):

```bash
pytest
ruff check .
```

Or without activating it: `.venv/bin/python -m pytest` / `.venv/bin/python -m ruff check .`.
