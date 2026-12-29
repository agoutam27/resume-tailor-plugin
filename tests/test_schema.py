import json

import pytest
from pydantic import ValidationError
from schema import (
    Education,
    Job,
    MasterResume,
    MatchResult,
    Project,
    TailoredResume,
    TailoredSection,
    format_dates,
    validate_against_profile,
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


def test_job_normalizes_explicit_present():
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
        MatchResult(job_title="T", job_company="C", job_description="D", score=score, reasoning="R")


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


# Dates are optional, and only explicit Present denotes ongoing employment.


@pytest.mark.parametrize("missing", [None, "", "   "])
def test_job_unknown_start_date(missing):
    assert Job(companyName="Co", fromDate=missing).fromDate is None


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


@pytest.mark.parametrize(
    "url",
    [
        "https://linkedin.com/in/ada",
        "https://www.linkedin.com/in/ada",
        "https://uk.linkedin.com/in/ada",
    ],
)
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


# Concurrent roles and unknown end dates are distinct and valid.


@pytest.mark.parametrize(
    "work_exp",
    [
        [_job("A", "Nov 2024", "Present"), _job("B", "May 2024", None)],
        [_job("A", "Nov 2024", None), _job("B", "May 2024", "Present")],
        [_job("Old", "May 2024", "Present"), _job("New", "Nov 2024", "Dec 2024")],
    ],
)
def test_work_exp_accepts_overlapping_roles(work_exp):
    resume = MasterResume(name="Ada", workExp=work_exp)
    assert [job.toDate for job in resume.workExp] == [job["toDate"] for job in work_exp]


@pytest.mark.parametrize(
    "work_exp,index,to_date",
    [
        ([_job("Old", "May 2024", "Aug 2024"), _job("New", "Nov 2024", "Present")], 1, "Present"),
        ([_job("Only", "Nov 2024", None)], 0, None),
    ],
)
def test_work_exp_accepts_open_end_arrangements(work_exp, index, to_date):
    resume = MasterResume(name="Ada", workExp=work_exp)
    assert resume.workExp[index].toDate == to_date


def test_work_exp_accepts_all_closed_jobs():
    resume = MasterResume(
        name="Ada",
        workExp=[_job("A", "May 2024", "Aug 2024"), _job("B", "Nov 2024", "Dec 2024")],
    )
    assert len(resume.workExp) == 2


def test_synthetic_profile_preserves_dates():
    data = {
        "name": "Ada",
        "workExp": [
            _job("A", "2020", "Present"),
            _job("B", "2022", "Present"),
            {"companyName": "Unknown"},
        ],
    }
    profile = MasterResume.model_validate(data)
    assert [format_dates(j.fromDate, j.toDate) for j in profile.workExp] == [
        "2020 - Present",
        "2022 - Present",
        "",
    ]
    assert MasterResume.model_validate_json(profile.model_dump_json()) == profile


@pytest.mark.parametrize(
    "start,end",
    [
        ("2024", "2021"),
        ("Dec, 2023", "Oct 2023"),
        ("Present,", None),
        ("2017", "Present,"),
    ],
)
def test_invalid_date_ranges(start, end):
    with pytest.raises(ValidationError):
        Project(name="Demo", fromDate=start, toDate=end)
    with pytest.raises(ValidationError):
        Job(companyName="Demo", fromDate=start, toDate=end)


def test_imprecise_end_year_can_include_start_month():
    assert Job(companyName="Demo", fromDate="Dec 2023", toDate="2023").toDate == "2023"


def test_reversed_education_years():
    with pytest.raises(ValidationError):
        Education(title="BS", institution="College", fromYear=2021, toYear=2020)


@pytest.mark.parametrize(
    "bad",
    [
        {"title": "Work Experience", "jobs": [{"company": "Example"}]},
        {"title": "Selected Projects", "projects": [{"name": "Sample"}]},
        {"title": "Experience", "content": "Engineer"},
        {"title": "Experience", "jobs": [{}]},
        {"title": "Projects", "projects": [{}]},
        {
            "title": "Experience",
            "jobs": [{"company": "Co", "fromDate": "2021", "bulletPoints": ["Built"]}],
        },
        {"title": "Experience", "jobs": [{"company": "Co", "bulletPoints": ["Built"]}]},
        {"title": "Experience", "jobs": [{"company": "Co", "dates": "2024 - 2020"}]},
        {"title": "Summary", "content": "Introduction", "items": ["More"]},
        {"title": "Skills", "items": [" "]},
    ],
)
def test_tailored_rejects_lossy_or_invalid_sections(bad):
    with pytest.raises(ValidationError):
        TailoredResume(name="Ada", sections=[bad])


@pytest.mark.parametrize(
    "bad",
    [
        {"hard_constraints_met": False, "score": 5},
        {"hard_constraints_met": "false"},
        {"required_skills": ["Python"]},
        {
            "required_skills": ["Python", "SQL"],
            "skills_analysis": {"matched": ["Python"], "missing": ["python"]},
        },
        {"required_skills": ["Python"], "skills_analysis": {"matched": ["SQL"]}},
        {
            "required_skills": ["Python", "python"],
            "skills_analysis": {"matched": ["Python", "Python"]},
        },
    ],
)
def test_match_rejects_contradictions(bad):
    with pytest.raises(ValidationError):
        MatchResult(**_match_result(**bad))


def test_match_checks_profile_evidence():
    profile = MasterResume(
        name="Ada",
        skills=["Python"],
        workExp=[
            {
                "companyName": "Example",
                "skillsUsed": ["SQL"],
                "bulletPoints": ["Built JavaScript and C++ tools."],
            }
        ],
    )
    match = MatchResult(
        **_match_result(
            required_skills=["Python", "SQL", "JavaScript", "C++"],
            skills_analysis={"matched": ["python", "sql", "JavaScript", "C++"]},
            hard_constraints_met=False,
            score=4,
        )
    )
    validate_against_profile(match, profile)
    for unsupported in ["Java", "C", "Rust"]:
        bad = MatchResult(
            **_match_result(
                required_skills=[unsupported], skills_analysis={"matched": [unsupported]}
            )
        )
        with pytest.raises(ValueError):
            validate_against_profile(bad, profile)
    missing = MatchResult(
        **_match_result(required_skills=["SQL"], skills_analysis={"missing": ["SQL"]})
    )
    with pytest.raises(ValueError):
        validate_against_profile(missing, profile)


@pytest.mark.parametrize(
    "change",
    [
        {"company": "Other"},
        {"title": "Senior Engineer"},
        {"dates": "2020 - Present"},
        {"bullets": []},
    ],
)
def test_tailored_checks_profile_jobs(change):
    profile = MasterResume(
        name="Ada",
        workExp=[
            {
                "companyName": "Co",
                "title": "Engineer",
                "fromDate": "2020",
                "bulletPoints": ["Built apps."],
            }
        ],
    )
    job = {"company": "Co", "title": "Engineer", "dates": "2020", "bullets": ["Developed apps."]}
    sections = [{"title": "Experience", "jobs": [job]}]
    validate_against_profile(TailoredResume(name="Ada", sections=sections), profile)
    job.update(change)
    with pytest.raises(ValueError):
        validate_against_profile(TailoredResume(name="Ada", sections=sections), profile)


def test_tailored_checks_skills_contacts_projects():
    github = "https://github.com/example"
    project = {"name": "Demo", "url": "https://example.org/"}
    profile = MasterResume(name="Ada", github=github, projects=[project], skills=["SQL"])
    sections = [{"title": "Projects", "projects": [project]}]
    validate_against_profile(TailoredResume(name="Ada", github=github, sections=sections), profile)
    with pytest.raises(ValueError):
        validate_against_profile(TailoredResume(name="Ada", sections=sections), profile)
    for extra in [
        {"title": "Skills", "items": ["Rust"]},
        {"title": "Experience", "jobs": [{"company": "Co"}]},
    ]:
        with pytest.raises(ValueError):
            validate_against_profile(
                TailoredResume(name="Ada", github=github, sections=sections + [extra]), profile
            )
    project["url"] = "https://example.org/changed"
    with pytest.raises(ValueError):
        validate_against_profile(
            TailoredResume(name="Ada", github=github, sections=sections), profile
        )


def test_validate_cli_profile_check_and_redaction(tmp_path, monkeypatch, capsys):
    import validate

    profile = tmp_path / "profile.json"
    match = tmp_path / "match.json"
    match.write_text(
        json.dumps(_match_result(required_skills=["SQL"], skills_analysis={"matched": ["SQL"]}))
    )
    monkeypatch.setattr("sys.argv", ["validate.py", "match", str(match), "--profile", str(profile)])
    profile.write_text('{"name":"Ada","email":"private-invalid"}')
    assert validate.main() == 1
    error = capsys.readouterr().err
    assert "email" in error and "private-invalid" not in error
    profile.write_text('{"name":"Ada"}')
    assert validate.main() == 1
    assert "Matched skills" in capsys.readouterr().err
    profile.write_text('{"name":"Ada","skills":["SQL"]}')
    assert validate.main() == 0


@pytest.mark.parametrize(
    "url",
    [
        "file:///example",
        "https://user:secret@example.org",
        "https://example.org:bad/",
        "https://invalid host/",
        "javascript:alert(1)",
    ],
)
def test_project_rejects_invalid_or_private_links(url):
    with pytest.raises(ValidationError):
        Project(name="Demo", url=url)


def test_valid_hard_constraint_ceiling():
    assert MatchResult(**_match_result(score=4, hard_constraints_met=False)).score == 4


def test_tailored_dates_never_infer_present():
    assert format_dates("2021", None) == "2021"
    assert format_dates(None, "2024") == "2024"
    assert format_dates(None, None) == ""
    assert format_dates("2021", "Present") == "2021 - Present"


def test_education_must_round_trip():
    profile = MasterResume(
        name="Example",
        educations=[
            {"title": "BS", "institution": "College", "toYear": 2018},
            {"title": "MS", "institution": "University"},
        ],
    )
    base = [{"title": "Summary", "content": "Example"}]
    items = ["BS - College (2018)", "MS - University"]
    section = {"title": "Education", "items": items}
    validate_against_profile(TailoredResume(name="Example", sections=base + [section]), profile)
    for extra in ([], [dict(section, items=items[::-1])], [dict(section, items=["PhD - Other"])]):
        with pytest.raises(ValueError):
            validate_against_profile(TailoredResume(name="Example", sections=base + extra), profile)
