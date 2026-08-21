import pytest
from pydantic import ValidationError
from schema import MasterResume, MatchResult, TailoredResume, TailoredSection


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
    resume = MasterResume(name="Ada", workExp=[{"companyName": "Co", "toDate": "present"}])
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
