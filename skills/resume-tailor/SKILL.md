---
name: resume-tailor
description: Rules for building a master resume profile, extracting job descriptions, scoring job fit, and tailoring a resume into a PDF. Use whenever the user mentions their resume, a job description, a job posting URL, tailoring, or job fit.
---

# Resume Tailor

You do the reasoning here. Parsing a resume, scoring a job, and tailoring sections are
all done by you, inline in the chat — there is no LLM API call. The Python scripts only
do mechanical work you cannot do yourself: extract text from PDFs, validate JSON against
a schema, and render HTML to PDF.

## File layout

All user data lives under `data/` in the plugin repo (gitignored — it is real PII):

- `data/profile.json` — the master resume (`MasterResume` schema)
- `data/matches/<slug>.json` — one scored job (`MatchResult` schema)
- `data/resumes/<slug>.json` — the tailored resume (`TailoredResume` schema)
- `data/resumes/<slug>.pdf` — the rendered PDF

`<slug>` is `<company>-<title>` lowercased, non-alphanumerics collapsed to `-`
(e.g. `acme-senior-backend-engineer`). "latest" means the most recently modified file in
`data/matches/`.

## Scripts

Invoke scripts through the plugin's own virtualenv interpreter — `.venv/bin/python` below
(`.venv\Scripts\python.exe` on Windows) — not a bare `python`/`python3`. The schema requires
Python 3.11+; a system interpreter that doesn't meet that fails fast with a clear message
instead of installing anything, so fall back to the venv rather than trying other
interpreters on the machine.

Run commands from the plugin root, or with paths that resolve there. Relative `data/` and
`scripts/` paths used by the scripts resolve against the plugin root even when your current
working directory is somewhere else. If the repo has been moved or is reached through a
symlink, prefer absolute paths for both the interpreter and every argument path.

| Command | Purpose |
| --- | --- |
| `.venv/bin/python scripts/parse_document.py <path>` | Print raw text from a PDF or `.txt` file |
| `.venv/bin/python scripts/fetch_job.py <url>` | Print visible text from a job posting URL (static fetch, falls back to a headless-browser render for JS-rendered pages) |
| `.venv/bin/python scripts/validate.py profile\|match\|tailored <path>` | Validate a JSON file; exits non-zero with field-level errors |
| `.venv/bin/python scripts/render_pdf.py --data <json> --out <pdf> [--template html\|latex]` | Render tailored JSON to PDF (LaTeX path also writes `.tex`) |

Always run `validate.py` after writing any JSON file. If it fails, fix the JSON and
re-validate — never leave an invalid file on disk.

Rendering (`render_pdf.py`) and the browser fallback in `fetch_job.py` require Playwright's
Chromium browser. If a script fails fast with `Chromium not found — run .venv/bin/python -m
playwright install chromium`, do not run that install on your own initiative: it is a
~150-300MB download. Tell the user what's missing and ASK first; only run
`.venv/bin/python -m playwright install chromium` after they agree — never auto-download
silently.

LaTeX rendering (`--template latex`) needs `pdflatex` (TeX Live); a missing binary fails
with an install hint and never auto-downloads.

## Schema reference

`MasterResume` (`data/profile.json`):

```
name: str (required, non-empty)
email: str | null          # must match user@domain.tld
phone: str | null          # digits, optional + prefix; punctuation is stripped
linkedin: str | null       # must be https://linkedin.com/in/<username>
summaryText: str | null
skills: [str]
educations: [{title, institution, fromYear: int|null, toYear: int|null, description: str|null}]
languages: [str]
address: str | null
workExp: [{companyName (required), title, fromDate, toDate, skillsUsed: [str],
           projects: [str], bulletPoints: [str]}]
projects: [{name (required), fromDate: str|null, toDate: str|null,
            skillsUsed: [str], bulletPoints: [str]}]
```

`projects` is separate from `workExp[].projects` (which is just a list of project
names mentioned within a job). Top-level `projects` holds full entries for
mention-worthy work outside day-to-day job duties (e.g. an internal tool, an
open-source contribution, a hackathon build) — same shape as a job minus
`companyName`/`title`.

Dates in `workExp` must be `"MMM YYYY"` (e.g. `"Nov 2024"`), a bare `"YYYY"`, or
`"Present"`. Anything else fails validation.

`MatchResult` (`data/matches/<slug>.json`):

```
job_title, job_company, job_location, job_url, job_description
score: int 1-10
reasoning: str
required_skills: [str]
skills_analysis: {matched: [str], missing: [str]}
years_experience: int | null
hard_constraints_met: bool | null
```

`TailoredResume` (`data/resumes/<slug>.json`) — a render-ready shape, not the profile shape:

```
name, email, phone, linkedin
sections: [
  {title: "Summary",    content: "..."},
  {title: "Skills",     items: ["Python", "..."]},
  {title: "Experience", jobs: [{title, company, dates, bullets: [str]}]},
  {title: "Projects",   projects: [{name, dates, bullets: [str]}]},
  {title: "Education",  items: ["B.Tech in CS - NIT Jamshedpur (2013 - 2017)"]}
]
```

Section order in the list is the order they appear in the PDF. Omit the "Projects"
section entirely if `data/profile.json`'s top-level `projects` list is empty — don't
write an empty or placeholder section.

## Profile extraction rules

When turning raw resume text into `MasterResume` JSON:

- **Never fabricate.** If a field is not present in the text, use `null` or an empty list.
  Do not infer an email from a name, do not guess dates, do not invent a summary.
- **Preserve original wording** in `summaryText` and `bulletPoints`. Do not rewrite or
  paraphrase at this stage — tailoring happens later, from the original text.
- **Keep every job.** `workExp` must contain ALL work entries in the source, including
  short stints and roles that seem irrelevant. This is the pool tailoring selects from;
  dropping a job here loses it permanently.
- `skillsUsed` per job lists only skills explicitly tied to that role in the text. The
  top-level `skills` list is the flat set of technical skills (languages, frameworks, tools).
- Dates go to `"MMM YYYY"` (`"Nov 2024"`) or `"Present"`. Convert `"11/2024"` and
  `"November 2024"` to `"Nov 2024"`; if only a year is legible, use the bare year.
- `projects` is a list of project names mentioned for that role; empty list if none.
- If multiple resumes are given, merge them: union the skills and educations, dedupe jobs
  by (company, fromDate), and prefer the longer/more detailed bullet set when the same job
  appears twice. Report any conflicts (e.g. two different emails) to the user rather than
  silently picking one.
- After writing, show the user a short summary (name, contact, N jobs, N skills) and invite
  corrections. Ad-hoc edits later ("update my email", "add this certification") follow the
  same rules and must be re-validated.

## Job extraction rules

Dispatch on the argument shape:

- **An existing file path** (`.pdf` or `.txt`) — `.venv/bin/python scripts/parse_document.py <path>`.
- **A URL** (any job board — LinkedIn, Naukri, Indeed, a company careers page, etc.) — try
  each step in order, stopping at the first that yields real job text:
  1. `WebFetch` on the URL. Works for most static or server-rendered pages.
  2. If that comes back with a login wall, an error, or content that's clearly not the
     posting (nav/boilerplate only, no responsibilities/requirements text), run
     `.venv/bin/python scripts/fetch_job.py <url>`. It first tries a plain HTTP static
     fetch; if the page comes back too thin (a sign of a client-rendered single-page app
     whose content only appears after JavaScript runs — common on job boards), it falls
     back to rendering the page with a real headless browser.
  3. If the rendered fallback also fails — its stderr starts with `failed: could not
     fetch` — stop there: tell the user what happened and ask them to paste the job text
     instead. Do not retry, and do not try to work around a CAPTCHA or probe a site's
     internal/private APIs directly; that's bot-detection evasion, not a legitimate
     fallback.
- **Anything else** — treat the argument as pasted job description text.

Extract `job_title`, `job_company`, `job_location`, and `job_description` (the full
requirements/responsibilities text, not a summary). Set `job_url` when the source was a URL.
If title or company cannot be determined, ask the user rather than guessing.

**Agency-posted listings**: some postings are placed by a staffing/recruiting agency on
behalf of an undisclosed employer (the ad names the agency, not the company). Set
`job_company` to `"<Agency name> (client undisclosed)"` rather than guessing the real
employer or using the agency name alone.

## Matching rules

Load `data/profile.json` first. If it does not exist, stop and tell the user to run
`/setup-profile` — do not score against an empty profile.

Score fit 1-10:

- **9-10** — meets essentially every requirement; the candidate's core experience is a
  direct match for the role's primary responsibilities and seniority.
- **7-8** — strong match; has the main required skills and enough years, missing only
  secondary or nice-to-have items.
- **5-6** — plausible match; overlapping skills but a real gap in a required area,
  seniority, or domain.
- **3-4** — weak; only peripheral overlap, most required skills absent.
- **1-2** — wrong role or wrong field entirely.

`required_skills` is what the posting actually asks for. Split it:
`skills_analysis.matched` are required skills evidenced anywhere in the profile
(top-level `skills` or any job's `skillsUsed`/`bulletPoints`);
`skills_analysis.missing` are the rest. A skill counts as matched only when the profile
actually shows it — do not credit an adjacent skill as the required one, note it in the
reasoning instead.

`years_experience` is what the posting requires, not what the candidate has.

**Hard constraints** are the disqualifying, non-negotiable requirements: work
authorization / visa status, a required degree or license, on-site location when the
candidate cannot relocate, and any explicit minimum years. Set `hard_constraints_met` to
false if any are clearly unmet, true if all stated ones are met, `null` if the posting
states none or they cannot be judged from the profile. An unmet hard constraint should
cap the score at 4 regardless of skill overlap.

`reasoning` is 2-4 sentences: the strongest fit signal, the biggest gap, and the hard
constraint verdict.

Print a readable summary (score, matched vs missing skills, reasoning) after writing.

## Tailoring rules

Load both `data/profile.json` and the chosen `data/matches/<slug>.json`. Tailor each
section against that job, then write `data/resumes/<slug>.json`.

**Summary** — 3-4 sentences emphasizing the experience most relevant to this job. You may
synthesize new wording, but only from what the profile actually contains. No new
employers, titles, technologies, or metrics.

**Skills** — select 8-12 skills from the profile's existing skill pool, ordered by
relevance to the posting. Never add a skill the candidate does not have, and do not
rename a skill into the posting's term unless it is the same thing. Keep them as short
names.

**Experience** — the strictest section:

1. Keep the EXACT title, company, and dates from the profile. Never adjust a date to
   close a gap or inflate a title.
2. Return one entry for every job in the profile, in the same order. Do not omit, merge,
   reorder, or invent jobs.
3. Select the most relevant bullets per job, keeping at least 2-3 where the source has them.
4. Rephrase selected bullets to emphasize relevance to the target job. You may split,
   merge, or reword — but every bullet must be traceable to that same source job.
5. Never fabricate responsibilities, technologies, scope, or metrics. If the source bullet
   has no number, the tailored bullet has no number.

Format `dates` as `"Nov 2024 - Present"` from the job's `fromDate`/`toDate`.

**Projects** — only include this section if `profile.projects` is non-empty. Return one
entry for every profile project, in the same order; don't omit or invent one. Format
`dates` the same way as Experience (`"Jan 2020 - Present"`, or blank if both dates are
null). Select and rephrase bullets under the same no-fabrication rules as Experience.

**Education** — reformat each entry as a clean single line, e.g.
`"B.Tech in Computer Science - NIT Jamshedpur (2013 - 2017)"`. No re-ranking, no additions.

After validating, render:

```
.venv/bin/python scripts/render_pdf.py --data data/resumes/<slug>.json --out data/resumes/<slug>.pdf
```

After a successful render, stderr lines like `Task was destroyed but it is pending!` or
`TargetClosedError` are harmless asyncio teardown noise from Playwright — ignore them as
long as the PDF file exists.

Report the PDF path, and call out anything the user should review — notably skills the
match flagged as missing, since those are gaps the tailored resume cannot paper over.
