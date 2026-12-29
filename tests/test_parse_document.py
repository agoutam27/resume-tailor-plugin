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


def test_cli_relative_unicode_input(tmp_path, monkeypatch, capsys):
    import parse_document

    monkeypatch.chdir(tmp_path)
    (tmp_path / "my résumé.txt").write_text("José 東京", encoding="utf-8-sig")
    monkeypatch.setattr(parse_document.sys, "argv", ["parse_document.py", "my résumé.txt"])
    assert parse_document.main() == 0
    assert capsys.readouterr().out.strip() == "José 東京"


@pytest.mark.parametrize("name", ["unsupported.docx", "invalid.txt"])
def test_cli_unsupported_document(tmp_path, name, monkeypatch, capsys):
    import parse_document

    path = tmp_path / name
    path.write_bytes(b"\xff\xfe")
    monkeypatch.setattr(parse_document.sys, "argv", ["parse_document.py", str(path)])
    assert parse_document.main() == 1
    result = capsys.readouterr()
    assert not result.out and "UTF-8" in result.err
