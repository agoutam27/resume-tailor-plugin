# Resume Tailor for Claude Code

Create a reusable resume profile, compare it with a job posting and export a tailored PDF.
Claude extracts and rewrites text in the chat session. Python handles document parsing,
job retrieval, validation, local storage and PDF generation.

## Install

These instructions target 0.2.0. Use the GitHub commands once the default branch contains
that version. To test a local checkout, replace the GitHub repository below with its absolute path.

```text
/plugin marketplace add agoutam27/resume-tailor-plugin
/plugin install resume-tailor@resume-tailor-plugin
/reload-plugins
```

### Python setup

Run `/resume-tailor:setup-profile` with no argument to get the installed plugin root and
setup instructions. Use the printed absolute path for PLUGIN below. Use Python 3.11 or newer.
The virtual environment persists across plugin updates. The last command downloads Chromium
for PDF rendering and JavaScript postings. Skip it if you only need text extraction and matching
against text or static pages.

macOS or Linux, using Bash

```bash
PLUGIN="/absolute/path/to/installed/plugin"
PY="$HOME/.resume-tailor/.venv/bin/python"
python3 -m venv "$HOME/.resume-tailor/.venv"
"$PY" -m pip install "$PLUGIN"
"$PY" -m playwright install chromium
```

Windows, using PowerShell

```powershell
$Plugin = "C:\path\to\installed\plugin"
$Py = "$HOME\.resume-tailor\.venv\Scripts\python.exe"
py -3.11 -m venv "$HOME\.resume-tailor\.venv"
& $Py -m pip install $Plugin
& $Py -m playwright install chromium
```

To update, run `/plugin marketplace update resume-tailor-plugin`,
`/plugin update resume-tailor@resume-tailor-plugin` and `/reload-plugins`. Use the new
plugin path to repeat the pip and browser installation commands if dependencies changed.

### Moving existing profiles

Before saving your first profile in 0.2.0, copy any existing 0.1.0 data to the new location.
Preserve a backup before updating a cached installation. From Bash, using the variables above:

```bash
"$PY" "$PLUGIN/scripts/store.py" migrate "/absolute/path/to/old/plugin/data"
"$PY" "$PLUGIN/scripts/validate.py" profile data/profile.json
```

Migration copies the profile, saved matches and JSON, PDF and TeX exports without deleting
the originals. It refuses to replace an existing destination. It preserves old JSON as-is.
Review validation errors before editing an older profile. Regenerate incompatible matches
and tailored files from the verified profile. No automatic migration or upload occurs.

## Use

```text
/resume-tailor:setup-profile "/path/to/resume.pdf"
/resume-tailor:match-job "/path/to/job.txt"
/resume-tailor:tailor-resume latest
```

1. **Setup** accepts one or more text-based PDFs or UTF-8 text files. Confirm conflicts and
   check dates, overlapping roles and contact details. Ask Claude to update a field later.
2. **Match** accepts a public HTTP(S) URL, a document or pasted text. Check the score,
   required skills and missing skills. A failed mandatory requirement caps the score at four.
   The returned slug identifies this match. Repeated job titles get distinct filenames.
3. **Tailor** accepts a slug or `latest` (most recently modified match). It checks the
   tailored data against the profile and renders with Chromium. Review wording, dates,
   metrics, links and layout before sending. Code cannot establish the truth of rewritten
   claims or determine the meaning of every skill mention.

The URL helper permits public addresses on ports 80 and 443. It checks redirects and
browser requests and does not use an authenticated browser. Heuristics favor English
postings. Paste the job text when a board requires login, blocks retrieval, uses unsupported
requests or returns a page without the actual job. Do not include credentials in URLs.

## Privacy and deletion

Only process documents you are entitled to share with your configured Claude provider.
Claude receives resume and posting text. Chat history, tool logs and shell history may
retain inputs. The scripts do not require a separate model API key. Fetching a URL contacts
the posting site and may contact public sites serving its resources. HTML PDF rendering
uses an offline browser context.

The plugin stores unencrypted records in `~/.resume-tailor/data/` for the current OS user.
This location is shared across projects. It contains `profile.json`, `matches/<slug>.json`
and `resumes/<slug>.json` plus PDF and optional TeX exports. Keep it out of shared
folders. Use an account with private home-directory permissions. Uninstalling the plugin
leaves this directory in place. To delete records, remove the desired files there and any
legacy originals or backups. Review your provider's retention settings separately.
Never share a working-directory archive containing personal files.

## Script reference

Run scripts using the installed interpreter and absolute script paths. Logical paths starting
with `data/` map to the private directory. Document inputs resolve from the caller's working
directory. Use absolute paths for other files. The helper package installs dependencies only.

| Script and arguments | Purpose |
| --- | --- |
| `parse_document.py PATH` | Extract PDF or UTF-8 text |
| `fetch_job.py URL` | Retrieve a public posting, rendering a thin page if necessary |
| `store.py profile`, `store.py match`, `store.py tailored SLUG` | Validate JSON from stdin before replacing a record and print its path |
| `store.py resolve SLUG` | Find a saved match, including `latest` |
| `validate.py KIND PATH [--profile PATH]` | Check profile, match or tailored JSON. Supply the profile for cross-checks |
| `render_pdf.py --profile PATH --data PATH --out PATH [--template html\|latex]` | Render a checked tailored resume |

For LaTeX, install TeX Live with `pdflatex`, `titlesec`, `enumitem`, `fullpage` and
`sourcesanspro`. Debian/Ubuntu packages include `texlive-latex-extra` and
`texlive-fonts-extra`. Select LaTeX when invoking the tailoring command. Successful
compilation writes a TeX file next to the PDF unless `--tex-out` specifies another location.
Use HTML for characters unsupported by your LaTeX fonts.

## Development

From a clean checkout, use an isolated environment and synthetic data.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install ".[dev]"
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest -q -rs
.venv/bin/python -m ruff check .
claude plugin validate .
claude plugin validate .claude-plugin/plugin.json
```

The optional LaTeX integration test needs TeX Live. CI exercises both renderers and
checks history for credentials. Inspect the staged diff for personal data and author
metadata before publishing. Automated scanning cannot identify every private detail.

## License

[MIT](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for the adapted LaTeX template.
