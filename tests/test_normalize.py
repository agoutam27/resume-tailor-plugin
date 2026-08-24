"""Tests for normalize_resume shape collapsing (Phase 3 hardening)."""

from normalize import normalize_resume


def _skills_section(items=None, content=None):
    section = {"title": "Skills"}
    if items is not None:
        section["items"] = items
    if content is not None:
        section["content"] = content
    return {"name": "A", "sections": [section]}


def _experience_section(jobs):
    return {"name": "A", "sections": [{"title": "Experience", "jobs": jobs}]}


class TestExtractSkills:
    def test_mixed_dict_and_plain_items_all_extracted(self):
        data = _skills_section(
            items=[{"skill": "Python"}, {"name": "Go"}, {"title": "Rust"}, "plain"]
        )
        result = normalize_resume(data)
        assert result["sections"] == [
            {"title": "Skills", "items": ["Python", "Go", "Rust", "plain"]}
        ]

    def test_content_as_dict_list_extracted_by_key(self):
        data = _skills_section(content=[{"skill": "Python"}, {"name": "Go"}])
        result = normalize_resume(data)
        assert result["sections"] == [{"title": "Skills", "items": ["Python", "Go"]}]

    def test_dict_items_never_rendered_as_repr(self):
        data = _skills_section(items=[{"skill": "Python"}])
        result = normalize_resume(data)
        joined = str(result["sections"])
        assert "'skill': 'Python'" not in joined
        assert "Python" in joined

    def test_string_content_still_splits_lines(self):
        data = _skills_section(content="Python\nGo\n")
        result = normalize_resume(data)
        assert result["sections"] == [{"title": "Skills", "items": ["Python", "Go"]}]


class TestSummaryStrip:
    def test_leading_trailing_whitespace_stripped(self):
        data = {
            "name": "A",
            "sections": [{"title": "Summary", "content": "  \n  Hello world.  \n "}],
        }
        result = normalize_resume(data)
        assert result["sections"] == [{"title": "Summary", "content": "Hello world."}]

    def test_joined_items_stripped(self):
        data = {
            "name": "A",
            "sections": [
                {"title": "Summary", "items": ["  First part.", "Second part.  "]}
            ],
        }
        result = normalize_resume(data)
        assert result["sections"] == [
            {"title": "Summary", "content": "First part. Second part."}
        ]


class TestDatesComposition:
    def test_to_date_none_yields_present(self):
        jobs = [{"title": "Eng", "company": "Co", "fromDate": "Nov 2024", "toDate": None, "bullets": []}]
        result = normalize_resume(_experience_section(jobs))
        assert result["sections"][0]["jobs"][0]["dates"] == "Nov 2024 - Present"

    def test_to_date_present_string_yields_present(self):
        jobs = [
            {"title": "Eng", "company": "Co", "fromDate": "Nov 2024", "toDate": "Present", "bullets": []}
        ]
        result = normalize_resume(_experience_section(jobs))
        assert result["sections"][0]["jobs"][0]["dates"] == "Nov 2024 - Present"

    def test_to_date_case_insensitive_present(self):
        jobs = [
            {"title": "Eng", "company": "Co", "fromDate": "Jan 2020", "toDate": "PRESENT", "bullets": []}
        ]
        result = normalize_resume(_experience_section(jobs))
        assert result["sections"][0]["jobs"][0]["dates"] == "Jan 2020 - Present"

    def test_closed_range_composed_from_both_dates(self):
        jobs = [
            {"title": "Eng", "company": "Co", "fromDate": "Jun 2018", "toDate": "Oct 2024", "bullets": []}
        ]
        result = normalize_resume(_experience_section(jobs))
        assert result["sections"][0]["jobs"][0]["dates"] == "Jun 2018 - Oct 2024"

    def test_from_date_rendered_as_is(self):
        jobs = [
            {"title": "Eng", "company": "Co", "fromDate": "  Nov 2024 ", "toDate": None, "bullets": []}
        ]
        result = normalize_resume(_experience_section(jobs))
        assert result["sections"][0]["jobs"][0]["dates"].startswith("  Nov 2024 ")

    def test_plain_dates_key_still_used_when_no_from_to(self):
        jobs = [{"title": "Eng", "company": "Co", "dates": "2019 - 2021", "bullets": []}]
        result = normalize_resume(_experience_section(jobs))
        assert result["sections"][0]["jobs"][0]["dates"] == "2019 - 2021"


class TestRegressionCurrentShapes:
    """Pin current observable output for the conftest tailored_data shape."""

    def test_tailored_data_normalizes_unchanged(self, tailored_data):
        assert normalize_resume(tailored_data) == {
            "name": "Ada Lovelace",
            "email": "ada@example.com",
            "phone": "+15551234567",
            "linkedin": "https://linkedin.com/in/ada-lovelace",
            "sections": [
                {
                    "title": "Summary",
                    "content": "Engineer focused on analytical computation.",
                },
                {
                    "title": "Skills",
                    "items": ["Python", "Algorithms", "Mathematics", "Notation"],
                },
                {
                    "title": "Experience",
                    "jobs": [
                        {
                            "title": "Engineer",
                            "company": "Analytical Co",
                            "dates": "Nov 2024 - Present",
                            "bullets": [
                                "Wrote the first published algorithm.",
                                "Documented the analytical engine.",
                            ],
                        }
                    ],
                },
                {
                    "title": "Education",
                    "items": ["B.Tech in Computer Science - NIT (2013 - 2017)"],
                },
            ],
        }

    def test_empty_sections_dropped(self):
        data = {"name": "A", "sections": [{"title": "Summary", "content": "   "}]}
        result = normalize_resume(data)
        assert result["sections"] == []
