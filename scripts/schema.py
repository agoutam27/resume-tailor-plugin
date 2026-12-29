"""Pydantic models for profile, match and tailored resume files."""

import re
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    field_validator,
    model_validator,
)

Text = Annotated[str, Field(min_length=1)]
Year = Annotated[int, Field(strict=True, ge=1900, le=2100)]

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"\+?[0-9]{7,15}")
LINKEDIN_RE = re.compile(r"https://(?:[a-z]{2}\.)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?")
GITHUB_RE = re.compile(r"https://(?:www\.)?github\.com/[A-Za-z0-9-]+/?")
DATE_RE = re.compile(
    r"(?:(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?"
    r"|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\.?,? +)?([0-9]{4}),?",
    re.IGNORECASE | re.ASCII,
)
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def _web_url(value: str) -> str:
    try:
        url = urlsplit(value)
        valid = (
            url.scheme in ("http", "https")
            and url.hostname
            and url.username is None
            and url.port != 0
        )
    except ValueError:
        valid = False
    if not valid or re.search(r"[\s\\\x00-\x1f]", value):
        raise ValueError("Expected an HTTP(S) URL without credentials.")
    return value


WebURL = Annotated[str, AfterValidator(_web_url)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, hide_input_in_errors=True)


def format_dates(start: str | None, end: str | None) -> str:
    """Never infer current employment from a missing date."""
    return " - ".join(date for date in (start, end) if date)


def _date_key(value: str, *, end: bool) -> tuple[int, int]:
    match = DATE_RE.fullmatch(value)
    if not match:
        raise ValueError("Expected a month and year or a bare year.")
    month, year = match.groups()
    # A year alone could mean any month. Reject only provably reversed ranges.
    number = MONTHS.index(month[:3].lower()) + 1 if month else (12 if end else 1)
    return int(year), number


def _check_dates(start: str | None, end: str | None) -> None:
    first = _date_key(start, end=False) if start else None
    last = _date_key(end, end=True) if end and end != "Present" else None
    if first and last and first > last:
        raise ValueError("End date cannot precede start date.")


class Education(Record):
    title: Text
    institution: Text
    fromYear: Year | None = None
    toYear: Year | None = None
    description: str | None = None

    @model_validator(mode="after")
    def check_years(self):
        if self.fromYear and self.toYear and self.toYear < self.fromYear:
            raise ValueError("End year cannot precede start year.")
        return self


class ExperienceRecord(Record):
    fromDate: str | None = None
    toDate: str | None = None
    skillsUsed: list[Text] = Field(default_factory=list)
    bulletPoints: list[Text] = Field(default_factory=list)

    @field_validator("fromDate", "toDate")
    @classmethod
    def clean_date(cls, value):
        if value and value.casefold() == "present":
            return "Present"
        return value or None

    @model_validator(mode="after")
    def check_dates(self):
        _check_dates(self.fromDate, self.toDate)
        return self


class Job(ExperienceRecord):
    companyName: Text
    title: str | None = None
    projects: list[Text] = Field(default_factory=list)


class Project(ExperienceRecord):
    name: Text
    url: WebURL | None = None


class Contact(Record):
    name: Text
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    github: str | None = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        if not value:
            return None
        if not EMAIL_RE.fullmatch(value):
            raise ValueError("Invalid email.")
        return value.lower()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):
        if not value:
            return None
        cleaned = re.sub(r"[\s\-().]", "", value)
        if not PHONE_RE.fullmatch(cleaned):
            raise ValueError("Invalid phone number.")
        return cleaned

    @field_validator("linkedin", "github")
    @classmethod
    def validate_link(cls, value, info):
        pattern = LINKEDIN_RE if info.field_name == "linkedin" else GITHUB_RE
        if value and not pattern.fullmatch(value):
            raise ValueError("Expected an HTTPS profile URL for this service.")
        return value or None


class MasterResume(Contact):
    summaryText: str | None = None
    skills: list[Text] = Field(default_factory=list)
    educations: list[Education] = Field(default_factory=list)
    languages: list[Text] = Field(default_factory=list)
    address: str | None = None
    workExp: list[Job] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)


class SkillsAnalysis(Record):
    matched: list[Text] = Field(default_factory=list)
    missing: list[Text] = Field(default_factory=list)


def _skills(values: list[str]) -> set[str]:
    return {value.casefold() for value in values}


class MatchResult(Record):
    job_title: Text
    job_company: Text
    job_location: str | None = None
    job_url: WebURL | None = None
    job_description: Text
    score: Annotated[int, Field(strict=True, ge=1, le=10)]
    reasoning: Text
    required_skills: list[Text] = Field(default_factory=list)
    skills_analysis: SkillsAnalysis = Field(default_factory=SkillsAnalysis)
    years_experience: Annotated[int | None, Field(strict=True, ge=0, le=60)] = None
    hard_constraints_met: StrictBool | None = None

    @model_validator(mode="after")
    def check_match(self):
        if self.hard_constraints_met is False and self.score > 4:
            raise ValueError("An unmet mandatory constraint caps the score at 4.")
        required = _skills(self.required_skills)
        classified = self.skills_analysis.matched + self.skills_analysis.missing
        if (
            len(required) != len(self.required_skills)
            or len(classified) != len(required)
            or _skills(classified) != required
        ):
            raise ValueError("Classify each required skill exactly once as matched or missing.")
        return self


class TailoredRecord(Record):
    dates: str = ""
    bullets: list[Text] = Field(default_factory=list)

    @field_validator("dates")
    @classmethod
    def validate_dates(cls, value):
        start, sep, end = value.partition(" - ")
        if sep and not end:
            raise ValueError("Incomplete date range.")
        if value and value != "Present":
            _check_dates(start, end)
        return value


class TailoredJob(TailoredRecord):
    title: str = ""
    company: Text


class TailoredProject(TailoredRecord):
    name: Text
    url: WebURL | None = None


class TailoredSection(Record):
    title: Literal["Summary", "Skills", "Experience", "Projects", "Education"]
    content: Text | None = None
    items: list[Text] | None = None
    jobs: list[TailoredJob] | None = None
    projects: list[TailoredProject] | None = None

    @model_validator(mode="after")
    def require_body(self):
        expected = {
            "Summary": "content",
            "Skills": "items",
            "Experience": "jobs",
            "Projects": "projects",
            "Education": "items",
        }[self.title]
        actual = {
            k for k in ("content", "items", "jobs", "projects") if getattr(self, k) is not None
        }
        if actual != {expected} or not getattr(self, expected):
            raise ValueError(f"{self.title} requires only a non-empty {expected} body.")
        return self


class TailoredResume(Contact):
    sections: list[TailoredSection] = Field(min_length=1)

    @model_validator(mode="after")
    def check_unique(self):
        if len({s.title for s in self.sections}) != len(self.sections):
            raise ValueError("Duplicate section titles.")
        return self


def validate_against_profile(value: MatchResult | TailoredResume, profile: MasterResume) -> None:
    """Check structural claims. Reworded summaries and bullets still require human review."""
    records = [*profile.workExp, *profile.projects]
    known = _skills(profile.skills)
    for record in records:
        known.update(_skills(record.skillsUsed))
    bullets = [bullet.casefold() for record in records for bullet in record.bulletPoints]

    def evidenced(skill: str) -> bool:
        if skill in known:
            return True
        # Match whole names, not Java in JavaScript or C in C++.
        pattern = re.compile(r"(?<![\w+#.])" + re.escape(skill) + r"(?![\w+#]|\.\w)")
        return any(pattern.search(bullet) for bullet in bullets)

    if isinstance(value, MatchResult):
        if any(not evidenced(s) for s in _skills(value.skills_analysis.matched)):
            raise ValueError("Matched skills must be supported by the profile.")
        if known.intersection(_skills(value.skills_analysis.missing)):
            raise ValueError("Missing skills cannot include explicitly listed profile skills.")
        return

    for field in Contact.model_fields:
        if getattr(value, field) != getattr(profile, field):
            raise ValueError(f"Contact field {field} differs from the profile.")
    sections = {s.title: s for s in value.sections}
    education = []
    for entry in profile.educations:
        years = " - ".join(str(y) for y in (entry.fromYear, entry.toYear) if y is not None)
        line = f"{entry.title} - {entry.institution}"
        education.append(f"{line} ({years})" if years else line)
    if education != (sections["Education"].items if "Education" in sections else []):
        raise ValueError("Keep each education title, institution and known years in order.")
    if "Skills" in sections and any(not evidenced(s) for s in _skills(sections["Skills"].items)):
        raise ValueError("Tailored skills must be supported by the profile.")
    jobs = sections["Experience"].jobs if "Experience" in sections else []
    projects = sections["Projects"].projects if "Projects" in sections else []
    if len(jobs) != len(profile.workExp) or len(projects) != len(profile.projects):
        raise ValueError("Keep every profile job and project exactly once.")
    for job, source in zip(jobs, profile.workExp):
        if (job.title, job.company) != (source.title or "", source.companyName):
            raise ValueError("Job titles, employers and order must match the profile.")
    for project, source in zip(projects, profile.projects):
        if (project.name, project.url) != (source.name, source.url):
            raise ValueError("Project names, URLs and order must match the profile.")
    for item, source in zip([*jobs, *projects], records):
        if item.dates != format_dates(source.fromDate, source.toDate):
            raise ValueError("Dates must match the profile.")
        if bool(item.bullets) != bool(source.bulletPoints):
            raise ValueError("Include bullets exactly where the source has them.")


MODELS = {
    "profile": MasterResume,
    "match": MatchResult,
    "tailored": TailoredResume,
}
