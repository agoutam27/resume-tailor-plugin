"""Pydantic models for the profile, match result, and tailored resume JSON files."""

import re
from typing import Annotated

from pydantic import BaseModel, Field, field_validator, model_validator

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")
LINKEDIN_RE = re.compile(r"^https://(?:[a-z]{2}\.)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?$")
DATE_RE = re.compile(
    r"^(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?"
    r"|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?,?\s+\d{4}"
    r"|\d{4}"
    r"|present),?$",
    re.IGNORECASE,
)

_MONTH_STARTS = {
    name[:3]: index
    for index, name in enumerate(
        (
            "january",
            "february",
            "march",
            "april",
            "may",
            "june",
            "july",
            "august",
            "september",
            "october",
            "november",
            "december",
        ),
        start=1,
    )
}


def _clean_from_date(v, *, required):
    v = "" if v is None else v.strip()
    if not v:
        if required:
            raise ValueError("fromDate is required: a start date can never be absent.")
        return None
    if v.lower() == "present":
        raise ValueError(
            "fromDate cannot be 'Present': a start date must be a specific month or year."
        )
    if not DATE_RE.match(v):
        raise ValueError(f"Invalid date format: '{v}'. Expected 'MMM YYYY' or 'YYYY'.")
    return v


def _clean_to_date(v):
    if v is None:
        return None
    v = v.strip()
    if not v:
        return None
    if v.lower() == "present":
        return "Present"
    if not DATE_RE.match(v):
        raise ValueError(f"Invalid date format: '{v}'. Expected 'MMM YYYY', 'YYYY', or 'Present'.")
    return v


def _start_sort_key(value):
    """Ordering key (year, month) for a validated date string; bare years sort first."""
    text = value.strip().rstrip(",.")
    month_match = re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{4})", text)
    if month_match:
        month = _MONTH_STARTS.get(month_match.group(1)[:3].lower())
        return None if month is None else (int(month_match.group(2)), month)
    if re.fullmatch(r"\d{4}", text):
        return int(text), 0
    return None


class Education(BaseModel):
    title: str
    institution: str
    fromYear: Annotated[int | None, Field(strict=True, ge=1900, le=2100)] = None
    toYear: Annotated[int | None, Field(strict=True, ge=1900, le=2100)] = None
    description: str | None = None


class Job(BaseModel):
    companyName: str
    title: str | None = None
    fromDate: str | None = None
    toDate: str | None = None
    skillsUsed: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    bulletPoints: list[str] = Field(default_factory=list)

    @field_validator("fromDate")
    @classmethod
    def validate_from_date(cls, v):
        return _clean_from_date(v, required=True)

    @field_validator("toDate")
    @classmethod
    def validate_to_date(cls, v):
        return _clean_to_date(v)


class Project(BaseModel):
    name: str
    fromDate: str | None = None
    toDate: str | None = None
    skillsUsed: list[str] = Field(default_factory=list)
    bulletPoints: list[str] = Field(default_factory=list)

    @field_validator("fromDate")
    @classmethod
    def validate_from_date(cls, v):
        return _clean_from_date(v, required=False)

    @field_validator("toDate")
    @classmethod
    def validate_to_date(cls, v):
        return _clean_to_date(v)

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

    @model_validator(mode="after")
    def validate_open_ended_jobs(self):
        ongoing = [job for job in self.workExp if job.toDate is None or job.toDate == "Present"]
        if len(ongoing) > 1:
            raise ValueError(
                "At most one work experience entry may be open-ended "
                "(toDate absent or 'Present')."
            )
        if len(ongoing) == 1:
            current = _start_sort_key(ongoing[0].fromDate)
            others = [
                key
                for job in self.workExp
                if job is not ongoing[0]
                for key in [_start_sort_key(job.fromDate)]
                if key is not None
            ]
            if current is not None and others and current < max(others):
                raise ValueError(
                    "The open-ended work experience entry must be the most recent one."
                )
        return self


class SkillsAnalysis(BaseModel):
    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    job_title: str
    job_company: str
    job_location: str | None = None
    job_url: str | None = None
    job_description: str
    score: Annotated[int, Field(strict=True, ge=1, le=10)]
    reasoning: str
    required_skills: list[str] = Field(default_factory=list)
    skills_analysis: SkillsAnalysis = Field(default_factory=SkillsAnalysis)
    years_experience: Annotated[int | None, Field(strict=True, ge=0, le=60)] = None
    hard_constraints_met: bool | None = None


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

    @model_validator(mode="after")
    def require_body(self):
        has_body = bool(
            (self.content is not None and self.content.strip())
            or self.items
            or self.jobs
            or self.projects
        )
        if not has_body:
            raise ValueError(
                "Section must have a body: non-empty 'content' "
                "or at least one entry in 'items', 'jobs', or 'projects'."
            )
        return self


class TailoredResume(BaseModel):
    name: str
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    sections: list[TailoredSection] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_sections(self):
        if not self.sections:
            raise ValueError("Tailored resume must contain at least one section.")
        return self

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
