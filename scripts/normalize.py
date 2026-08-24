"""Normalize a tailored-resume dict into the canonical shape the PDF template expects.

Tailored JSON is written by hand or by Claude in chat, so sections arrive in several
shapes: experience jobs may sit under ``jobs``, ``content`` (a list of dicts), or
``items``; skills may be a flat list or a newline-delimited ``content`` string. This
collapses those variants so the template only ever sees one shape per section type.
"""


def normalize_resume(data: dict) -> dict:
    if not isinstance(data, dict):
        data = {}
    sections = []
    for raw in data.get("sections") or []:
        if not isinstance(raw, dict):
            continue
        title = str(raw.get("title") or "").strip()
        kind = title.lower()
        if kind == "experience":
            jobs = _extract_jobs(raw)
            if jobs:
                sections.append({"title": "Experience", "jobs": jobs})
        elif kind == "skills":
            items = _extract_skills(raw)
            if items:
                sections.append({"title": "Skills", "items": items})
        elif kind == "summary":
            text = _extract_summary_text(raw)
            if text:
                sections.append({"title": "Summary", "content": text})
        elif kind == "education":
            items = _extract_education_items(raw)
            if items:
                sections.append({"title": "Education", "items": items})
        elif kind == "projects":
            projects = _extract_projects(raw)
            if projects:
                sections.append({"title": "Projects", "projects": projects})
        else:
            content = raw.get("content")
            items = raw.get("items")
            jobs = raw.get("jobs")
            if isinstance(content, str) and content.strip():
                sections.append({"title": title, "content": content})
            elif isinstance(items, list) and items:
                sections.append({"title": title, "items": [str(i) for i in items]})
            elif isinstance(jobs, list) and jobs:
                sections.append({"title": title, "items": [_as_text(j) for j in jobs]})
            elif isinstance(content, list) and content:
                sections.append({"title": title, "items": [_as_text(c) for c in content]})

    return {
        "name": data.get("name") or "",
        "email": data.get("email") or "",
        "phone": data.get("phone") or "",
        "linkedin": data.get("linkedin") or "",
        "sections": sections,
    }


def _extract_jobs(raw: dict) -> list[dict]:
    candidates = raw.get("jobs")
    if not isinstance(candidates, list):
        for key in ("content", "items"):
            value = raw.get(key)
            if isinstance(value, list) and value and isinstance(value[0], dict):
                candidates = value
                break
    if not isinstance(candidates, list):
        return []
    jobs = []
    for job in candidates:
        if not isinstance(job, dict):
            continue
        jobs.append(
            {
                "title": str(job.get("title") or ""),
                "company": str(job.get("company") or ""),
                "dates": _compose_dates(job),
                "bullets": [str(b) for b in (job.get("bullets") or []) if b],
            }
        )
    return jobs


def _compose_dates(job: dict) -> str:
    """Compose a job's date range, treating an open-ended end as literal "Present"."""
    if "fromDate" not in job and "toDate" not in job:
        return str(job.get("dates") or "")
    start = str(job.get("fromDate") or "")
    end_raw = job.get("toDate")
    if end_raw is None or str(end_raw).strip().lower() == "present":
        end = "Present"
    else:
        end = str(end_raw)
    if start and end:
        return f"{start} - {end}"
    return start or end


def _extract_projects(raw: dict) -> list[dict]:
    candidates = raw.get("projects")
    if not isinstance(candidates, list):
        for key in ("content", "items"):
            value = raw.get(key)
            if isinstance(value, list) and value and isinstance(value[0], dict):
                candidates = value
                break
    if not isinstance(candidates, list):
        return []
    projects = []
    for project in candidates:
        if not isinstance(project, dict):
            continue
        projects.append(
            {
                "name": str(project.get("name") or project.get("title") or ""),
                "dates": str(project.get("dates") or ""),
                "bullets": [str(b) for b in (project.get("bullets") or []) if b],
            }
        )
    return projects


def _skill_label(item) -> str:
    """Extract a skill's display text; dict entries are read by key, never str()-ed."""
    if isinstance(item, dict):
        for key in ("title", "name", "skill"):
            value = item.get(key)
            if value:
                text = str(value).strip()
                if text:
                    return text
        return ""
    return str(item).strip()


def _extract_skills(raw: dict) -> list[str]:
    items = raw.get("items")
    if isinstance(items, list):
        cleaned = [label for item in items if (label := _skill_label(item))]
        if cleaned:
            return cleaned
    content = raw.get("content")
    if isinstance(content, str) and content.strip():
        return [line.strip() for line in content.splitlines() if line.strip()]
    if isinstance(content, list):
        cleaned = [label for item in content if (label := _skill_label(item))]
        if cleaned:
            return cleaned
    return []


def _extract_summary_text(raw: dict) -> str:
    content = raw.get("content")
    items = raw.get("items")
    jobs = raw.get("jobs")
    if isinstance(content, str) and content.strip():
        return content.strip()
    if isinstance(items, list) and items:
        return " ".join(str(i) for i in items).strip()
    if isinstance(jobs, list) and jobs:
        parts = []
        for j in jobs:
            if isinstance(j, dict):
                t = j.get("title", "")
                bullets = j.get("bullets", [])
                if t:
                    parts.append(t)
                parts.extend(str(b) for b in bullets if b)
        return " ".join(parts).strip()
    return ""


def _extract_education_items(raw: dict) -> list[str]:
    items = raw.get("items")
    content = raw.get("content")
    jobs = raw.get("jobs")
    if isinstance(items, list) and items:
        return [str(i).strip() for i in items if str(i).strip()]
    if isinstance(content, str) and content.strip():
        return [content.strip()]
    if isinstance(jobs, list) and jobs:
        edu = []
        for j in jobs:
            if isinstance(j, dict):
                t = j.get("title", "")
                c = j.get("company", "")
                d = j.get("dates", "")
                entry = f"{t} - {c}".strip(" -")
                if d:
                    entry += f" ({d})"
                if entry.strip():
                    edu.append(entry)
        return edu
    return []


def _as_text(value) -> str:
    if isinstance(value, dict):
        title = value.get("title") or value.get("name") or ""
        company = value.get("company") or ""
        return f"{title} - {company}".strip(" -")
    return str(value)
