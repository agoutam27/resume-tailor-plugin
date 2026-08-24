import json

import pytest
from _paths import PLUGIN_ROOT
from pydantic import ValidationError
from schema import (
    Education,
    Job,
    MasterResume,
    MatchResult,
    Project,
    TailoredResume,
    TailoredSection,
)


def _match_result(**overrides):
    base = {
        "job_title": "Backend Engineer",
        "job_company": "Acme",
        "job_description": "Build APIs.",
        "score": 5,
        "reasoning": "Fit.",
    }
    base.update(overrides)
    return base


def _job(company="Co", frm="Nov 2024", to="Aug 2025"):
    return {"companyName": company, "fromDate": frm, "toDate": to}


def test_master_resume_minimal():
    resume = MasterResume(name="Ada Lovelace")
    assert resume.name == "Ada Lovelace"
    assert resume.skills == []
    assert resume.workExp == []


def test_master_resume_full():
    resume = MasterResume(
        name="  Ada Lovelace  ",
        email="ADA@example.com",
        phone="+1 (555) 123-4567",
        linkedin="https://linkedin.com/in/ada-lovelace",
        summaryText="Engineer.",
        skills=["Python", "Analytical Engines"],
        educations=[{"title": "B.Tech", "institution": "NIT", "fromYear": 2013, "toYear": 2017}],
        languages=["English"],
        address="London",
        workExp=[
            {
                "companyName": "Analytical Co",
                "title": "Engineer",
                "fromDate": "Nov 2024",
                "toDate": "Present",
                "bulletPoints": ["Wrote the first algorithm."],
            }
        ],
    )
    assert resume.name == "Ada Lovelace"
    assert resume.email == "ada@example.com"
    assert resume.phone == "+15551234567"
    assert resume.workExp[0].toDate == "Present"


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "   "),
        ("email", "not-an-email"),
        ("phone", "12"),
        ("linkedin", "https://twitter.com/ada"),
    ],
)
def test_master_resume_rejects_bad_fields(field, value):
    with pytest.raises(ValidationError):
        MasterResume(**{"name": "Ada", field: value})


def test_job_rejects_bad_date():
    with pytest.raises(ValidationError):
        MasterResume(name="Ada", workExp=[{"companyName": "Co", "fromDate": "11/2024"}])


def test_job_blank_date_becomes_present():
    resume = MasterResume(
        name="Ada",
        workExp=[{"companyName": "Co", "fromDate": "Nov 2024", "toDate": "present"}],
    )
    assert resume.workExp[0].toDate == "Present"


def test_master_resume_with_projects():
    resume = MasterResume(
        name="Ada",
        projects=[
            {
                "name": "Difference Engine Simulator",
                "fromDate": "Jan 2020",
                "toDate": "Present",
                "skillsUsed": ["Python"],
                "bulletPoints": ["Built a simulator for the Analytical Engine."],
            }
        ],
    )
    assert resume.projects[0].name == "Difference Engine Simulator"
    assert resume.projects[0].toDate == "Present"


def test_project_requires_name():
    with pytest.raises(ValidationError):
        MasterResume(name="Ada", projects=[{"name": "   "}])


def test_project_rejects_bad_date():
    with pytest.raises(ValidationError):
        MasterResume(name="Ada", projects=[{"name": "P", "fromDate": "11/2024"}])


def test_match_result_valid():
    match = MatchResult(
        job_title="Backend Engineer",
        job_company="Acme",
        job_description="Build APIs in Python.",
        score=8,
        reasoning="Strong Python overlap.",
        required_skills=["Python", "Kubernetes"],
        skills_analysis={"matched": ["Python"], "missing": ["Kubernetes"]},
        years_experience=5,
        hard_constraints_met=True,
    )
    assert match.skills_analysis.missing == ["Kubernetes"]


def test_match_result_defaults_skills_analysis():
    match = MatchResult(
        job_title="Backend Engineer",
        job_company="Acme",
        job_description="Build APIs.",
        score=5,
        reasoning="Partial fit.",
    )
    assert match.skills_analysis.matched == []
    assert match.years_experience is None


@pytest.mark.parametrize("score", [0, 11, -3])
def test_match_result_rejects_out_of_range_score(score):
    with pytest.raises(ValidationError):
        MatchResult(
            job_title="T", job_company="C", job_description="D", score=score, reasoning="R"
        )


def test_match_result_requires_job_fields():
    with pytest.raises(ValidationError):
        MatchResult(score=7, reasoning="R")


def test_tailored_resume_valid():
    tailored = TailoredResume(
        name="Ada Lovelace",
        email="ada@example.com",
        sections=[
            {"title": "Summary", "content": "Engineer."},
            {"title": "Skills", "items": ["Python"]},
            {
                "title": "Experience",
                "jobs": [
                    {
                        "title": "Engineer",
                        "company": "Analytical Co",
                        "dates": "Nov 2024 - Present",
                        "bullets": ["Wrote the first algorithm."],
                    }
                ],
            },
        ],
    )
    assert tailored.sections[2].jobs[0].company == "Analytical Co"


def test_tailored_resume_rejects_empty_name():
    with pytest.raises(ValidationError):
        TailoredResume(name="  ")


def test_tailored_section_with_projects():
    section = TailoredSection(
        title="Projects",
        projects=[
            {
                "name": "Difference Engine Simulator",
                "dates": "Jan 2020 - Present",
                "bullets": ["Built a simulator."],
            }
        ],
    )
    assert section.projects[0].name == "Difference Engine Simulator"


# --- T1: strict int fields ---------------------------------------------------


@pytest.mark.parametrize("bad", [True, False, "8", 8.0, 0, 11])
def test_match_result_rejects_non_strict_int_score(bad):
    with pytest.raises(ValidationError):
        MatchResult(**_match_result(score=bad))


@pytest.mark.parametrize("score", [1, 10])
def test_match_result_accepts_score_boundaries(score):
    assert MatchResult(**_match_result(score=score)).score == score


@pytest.mark.parametrize("bad", [True, False, "5", -1, 61])
def test_match_result_rejects_bad_years_experience(bad):
    with pytest.raises(ValidationError):
        MatchResult(**_match_result(years_experience=bad))


@pytest.mark.parametrize("years", [0, 60, None])
def test_match_result_accepts_years_experience_edges(years):
    assert MatchResult(**_match_result(years_experience=years)).years_experience == years


@pytest.mark.parametrize("field", ["fromYear", "toYear"])
@pytest.mark.parametrize("bad", [True, False, "2013", 2013.0, 1899, 2101])
def test_education_rejects_bad_years(field, bad):
    with pytest.raises(ValidationError):
        Education(title="B.Tech", institution="NIT", **{field: bad})


@pytest.mark.parametrize("field", ["fromYear", "toYear"])
@pytest.mark.parametrize("year", [1900, 2100, None])
def test_education_accepts_year_edges(field, year):
    edu = Education(title="B.Tech", institution="NIT", **{field: year})
    assert getattr(edu, field) == year


# --- T2: amended date grammar (fromDate required, toDate nullable) -----------


@pytest.mark.parametrize("missing", [None, "", "   "])
def test_job_from_date_is_required(missing):
    with pytest.raises(ValidationError):
        Job(companyName="Co", fromDate=missing)


def test_job_rejects_present_as_from_date():
    with pytest.raises(ValidationError):
        Job(companyName="Co", fromDate="present")


@pytest.mark.parametrize("blank", [None, "", "   "])
def test_job_blank_to_date_becomes_none(blank):
    assert Job(companyName="Co", fromDate="Nov 2024", toDate=blank).toDate is None


@pytest.mark.parametrize("raw", ["present", "PRESENT", "Present"])
def test_job_to_date_present_normalized(raw):
    assert Job(companyName="Co", fromDate="Nov 2024", toDate=raw).toDate == "Present"


@pytest.mark.parametrize(
    "value",
    ["Nov 2024", "nov 2024", "NOVEMBER 2024", "sept. 2024", "Nov 2024,", "2024"],
)
def test_job_accepts_relaxed_date_grammar(value):
    job = Job(companyName="Co", fromDate=value, toDate="Aug 2025")
    assert job.fromDate == value


@pytest.mark.parametrize("bad", ["11/2024", "2024-11", "garbage"])
def test_job_rejects_bad_date_grammar(bad):
    with pytest.raises(ValidationError):
        Job(companyName="Co", fromDate=bad)


def test_project_keeps_dates_optional():
    project = Project(name="P")
    assert project.fromDate is None
    assert project.toDate is None


# --- T3: https-only LinkedIn with optional country subdomain -----------------


@pytest.mark.parametrize("url", [
    "https://linkedin.com/in/ada",
    "https://www.linkedin.com/in/ada",
    "https://uk.linkedin.com/in/ada",
])
def test_linkedin_accepts_https_forms(url):
    assert MasterResume(name="Ada", linkedin=url).linkedin == url


# --- T4: tailored sections must carry a body ---------------------------------


@pytest.mark.parametrize(
    "kwargs",
    [{}, {"content": "   "}, {"items": []}, {"jobs": []}, {"projects": []}],
)
def test_tailored_section_requires_body(kwargs):
    with pytest.raises(ValidationError):
        TailoredSection(title="Summary", **kwargs)


@pytest.mark.parametrize("sections", [[], None])
def test_tailored_resume_requires_at_least_one_section(sections):
    kwargs = {} if sections is None else {"sections": sections}
    with pytest.raises(ValidationError):
        TailoredResume(name="Ada", **kwargs)


# --- Amendment: at most one open-ended workExp job, and it must be latest ----


@pytest.mark.parametrize("work_exp", [
    [_job("A", "Nov 2024", "Present"), _job("B", "May 2024", None)],
    [_job("A", "Nov 2024", None), _job("B", "May 2024", "Present")],
    [_job("Old", "May 2024", "Present"), _job("New", "Nov 2024", "Dec 2024")],
])
def test_work_exp_rejects_bad_open_end_arrangements(work_exp):
    with pytest.raises(ValidationError):
        MasterResume(name="Ada", workExp=work_exp)


@pytest.mark.parametrize("work_exp,index,to_date", [
    ([_job("Old", "May 2024", "Aug 2024"), _job("New", "Nov 2024", "Present")], 1, "Present"),
    ([_job("Only", "Nov 2024", None)], 0, None),
])
def test_work_exp_accepts_open_end_arrangements(work_exp, index, to_date):
    resume = MasterResume(name="Ada", workExp=work_exp)
    assert resume.workExp[index].toDate == to_date


def test_work_exp_accepts_all_closed_jobs():
    resume = MasterResume(
        name="Ada",
        workExp=[_job("A", "May 2024", "Aug 2024"), _job("B", "Nov 2024", "Dec 2024")],
    )
    assert len(resume.workExp) == 2


# --- D12 regression: local profile data survives the hardened schema ---------


def test_local_profile_dates_survive_hardening():
    profile_path = PLUGIN_ROOT / "data" / "profile.json"
    if not profile_path.exists():
        pytest.skip("local data absent")
    profile = json.loads(profile_path.read_text())
    structured_dates = [
        value
        for job in profile.get("workExp", [])
        for value in (job["fromDate"], job.get("toDate"))
        if value is not None
    ]
    structured_dates += [
        edu[field]
        for edu in profile.get("educations", [])
        for field in ("fromYear", "toYear")
        if edu.get(field) is not None
    ]
    assert len(structured_dates) >= 6
    resume = MasterResume.model_validate(profile)
    assert [job.fromDate for job in resume.workExp] == [
        job["fromDate"] for job in profile["workExp"]
    ]
