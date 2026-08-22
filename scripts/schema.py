"""Pydantic models for the profile, match result, and tailored resume JSON files."""

import re
import sys

if sys.version_info < (3, 11):  # noqa: UP036 — guards against running under an unsupported interpreter
    raise SystemExit(
        f"resume-tailor requires Python 3.11+, found {sys.version.split()[0]}.\n"
        "Run scripts through the project's virtualenv, e.g. .venv/bin/python "
        "(.venv\\Scripts\\python.exe on Windows) — see README.md > Python setup."
    )

from pydantic import BaseModel, Field, field_validator

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")
LINKEDIN_RE = re.compile(r"^https?://(www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+/?$")
DATE_RE = re.compile(
    r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}$"
    r"|^\d{4}$"
    r"|^[Pp]resent$"
    r"|^[Jj]anuary\s+\d{4}$"
    r"|^[Ff]ebruary\s+\d{4}$"
    r"|^[Mm]arch\s+\d{4}$"
    r"|^[Aa]pril\s+\d{4}$"
    r"|^[Mm]ay\s+\d{4}$"
    r"|^[Jj]une\s+\d{4}$"
    r"|^[Jj]uly\s+\d{4}$"
    r"|^[Aa]ugust\s+\d{4}$"
    r"|^[Ss]eptember\s+\d{4}$"
    r"|^[Oo]ctober\s+\d{4}$"
    r"|^[Nn]ovember\s+\d{4}$"
    r"|^[Dd]ecember\s+\d{4}$"
)


def _validate_date(v):
    if v is None:
        return v
    v = v.strip()
    if not v or v.lower() == "present":
        return "Present"
    if not DATE_RE.match(v):
        raise ValueError(f"Invalid date format: '{v}'. Expected 'MMM YYYY' or 'YYYY' or 'Present'.")
    return v


class Education(BaseModel):
    title: str
    institution: str
    fromYear: int | None = None
    toYear: int | None = None
    description: str | None = None


class Job(BaseModel):
    companyName: str
    title: str | None = None
    fromDate: str | None = None
    toDate: str | None = None
    skillsUsed: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    bulletPoints: list[str] = Field(default_factory=list)

    @field_validator("fromDate", "toDate")
    @classmethod
    def validate_date(cls, v):
        return _validate_date(v)


class Project(BaseModel):
    name: str
    fromDate: str | None = None
    toDate: str | None = None
    skillsUsed: list[str] = Field(default_factory=list)
    bulletPoints: list[str] = Field(default_factory=list)

    @field_validator("fromDate", "toDate")
    @classmethod
    def validate_date(cls, v):
        return _validate_date(v)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError("Project name is required and cannot be empty.")
        return v.strip()


class MasterResume(BaseModel):
    name: str
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    summaryText: str | None = None
    skills: list[str] = Field(default_factory=list)
    educations: list[Education] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    address: str | None = None
    workExp: list[Job] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v:
            return None
        if not EMAIL_RE.match(v):
            raise ValueError(f"Invalid email: '{v}'")
        return v.lower()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v:
            return None
        cleaned = re.sub(r"[\s\-\(\)\.]", "", v)
        if not PHONE_RE.match(cleaned):
            raise ValueError(f"Invalid phone: '{v}'. Expected digits with optional + prefix.")
        return cleaned

    @field_validator("linkedin")
    @classmethod
    def validate_linkedin(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v:
            return None
        if not LINKEDIN_RE.match(v):
            raise ValueError(
                f"Invalid LinkedIn URL: '{v}'. Expected 'https://linkedin.com/in/username'."
            )
        return v

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError("Name is required and cannot be empty.")
        return v.strip()


class SkillsAnalysis(BaseModel):
    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    job_title: str
    job_company: str
    job_location: str | None = None
    job_url: str | None = None
    job_description: str
    score: int
    reasoning: str
    required_skills: list[str] = Field(default_factory=list)
    skills_analysis: SkillsAnalysis = Field(default_factory=SkillsAnalysis)
    years_experience: int | None = None
    hard_constraints_met: bool | None = None

    @field_validator("score")
    @classmethod
    def validate_score(cls, v):
        if not 1 <= v <= 10:
            raise ValueError(f"Score must be between 1 and 10, got {v}.")
        return v


class TailoredJob(BaseModel):
    title: str = ""
    company: str = ""
    dates: str = ""
    bullets: list[str] = Field(default_factory=list)


class TailoredProject(BaseModel):
    name: str = ""
    dates: str = ""
    bullets: list[str] = Field(default_factory=list)


class TailoredSection(BaseModel):
    title: str
    content: str | None = None
    items: list[str] | None = None
    jobs: list[TailoredJob] | None = None
    projects: list[TailoredProject] | None = None


class TailoredResume(BaseModel):
    name: str
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    sections: list[TailoredSection] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError("Name is required and cannot be empty.")
        return v.strip()


MODELS = {
    "profile": MasterResume,
    "match": MatchResult,
    "tailored": TailoredResume,
}
