"""Only validated canonical fields can reach either renderer."""

import pytest
from normalize import normalize_resume
from pydantic import ValidationError


@pytest.mark.parametrize(
    "section",
    [
        {"title": "Skills", "items": [{"name": "Python"}]},
        {"title": "Skills", "content": "Python\nGo"},
        {"title": "Skills", "items": ["Python"], "content": "Go"},
        {"title": "Summary", "items": ["Hello"]},
        {"title": "Summary", "content": "  "},
        {"title": "Experience", "content": "Engineer"},
        {"title": "Work Experience", "jobs": [{"company": "Example", "dates": "2021"}]},
        {"title": "Selected Projects", "projects": [{"name": "Example"}]},
        {"title": "Experience", "jobs": [{"company": "Example", "fromDate": "2021"}]},
        {"title": "Experience", "jobs": [{"company": "Example", "bulletPoints": ["Worked"]}]},
    ],
)
def test_invalid_section_cannot_silently_disappear(section):
    data = {"name": "Ada", "sections": [{"title": "Education", "items": ["BS"]}, section]}
    with pytest.raises(ValidationError):
        normalize_resume(data)


@pytest.mark.parametrize("dates", ["", "Nov 2024", "Nov 2024 - Present", "2019 - 2021"])
def test_no_present_without_evidence(dates):
    job = {"company": "Co", "title": "Engineer"}
    if dates:
        job["dates"] = dates
    result = normalize_resume({"name": "Ada", "sections": [{"title": "Experience", "jobs": [job]}]})
    assert result["sections"][0]["jobs"][0]["dates"] == dates


def test_canonical_data_unchanged(tailored_data):
    assert normalize_resume(tailored_data) == tailored_data


def test_use_validated_contact_and_summary():
    data = {
        "name": "Ada",
        "phone": "+1 (555) 123-4567",
        "sections": [{"title": "Summary", "content": "  Hello world.   "}],
    }
    normalized = normalize_resume(data)
    assert normalized["phone"] == "+15551234567"
    assert normalized["sections"] == [{"title": "Summary", "content": "Hello world."}]
