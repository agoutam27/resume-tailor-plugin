import pytest
from parse_document import extract_text


def test_extract_text_from_pdf(pdf_factory):
    path = pdf_factory(["Ada Lovelace", "Senior Engineer at Analytical Co"])
    text = extract_text(path)
    assert "Ada Lovelace" in text
    assert "Analytical Co" in text


def test_extract_text_from_txt(tmp_path):
    path = tmp_path / "resume.txt"
    path.write_text("Ada Lovelace\nSenior Engineer\n")
    assert extract_text(path) == "Ada Lovelace\nSenior Engineer"


def test_extract_text_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_text(tmp_path / "nope.txt")
