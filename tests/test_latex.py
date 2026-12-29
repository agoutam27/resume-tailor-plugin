from latex import compile_latex_to_pdf, escape_latex, resolve_pdflatex


def test_escape_latex_specials():
    assert escape_latex("100% & fees_2024 {a} $x$ #1 ~ ^ \\ <tag>") == (
        "100\\% \\& fees\\_2024 \\{a\\} \\$x\\$ \\#1 \\textasciitilde{} "
        "\\textasciicircum{} \\textbackslash{} \\textless{}tag\\textgreater{}"
    )


def test_escape_latex_none_and_empty():
    assert escape_latex(None) == ""
    assert escape_latex("") == ""


def test_resolve_pdflatex_missing(monkeypatch):
    import shutil

    monkeypatch.setattr(shutil, "which", lambda _: None)
    try:
        resolve_pdflatex()
        raise AssertionError("expected RuntimeError")
    except RuntimeError as exc:
        assert str(exc).startswith("failed: pdflatex not found")


def test_compile_failure_keeps_tex_and_raises(tmp_path, monkeypatch):
    import subprocess

    import latex

    tex = tmp_path / "resume.tex"
    tex.write_text("bad content")
    out = tmp_path / "resume.pdf"

    monkeypatch.setattr(latex, "resolve_pdflatex", lambda engine="pdflatex": "/usr/bin/pdflatex")

    def boom(*args, **kwargs):
        raise subprocess.CalledProcessError(1, args, output="private data")

    monkeypatch.setattr(subprocess, "run", boom)
    try:
        compile_latex_to_pdf(tex, out)
        raise AssertionError("expected RuntimeError")
    except RuntimeError as exc:
        assert "failed: pdflatex could not compile" in str(exc)
    assert tex.exists()


def test_timeout_preserves_previous_pdf_and_removes_auxiliary_files(tmp_path, monkeypatch):
    import subprocess
    from pathlib import Path

    import latex
    import pytest

    def timeout(*args, **kwargs):
        Path(kwargs["cwd"], "resume.log").write_text("private output")
        raise subprocess.TimeoutExpired(args, 120)

    monkeypatch.setattr(latex, "resolve_pdflatex", lambda engine: "pdflatex")
    monkeypatch.setattr(subprocess, "run", timeout)
    source = tmp_path / "source.tex"
    source.write_text("private content")
    out = tmp_path / "out.pdf"
    out.write_bytes(b"%PDF-previous")
    with pytest.raises(RuntimeError, match="timed out"):
        compile_latex_to_pdf(source, out)
    assert out.read_bytes() == b"%PDF-previous"
    assert set(tmp_path.iterdir()) == {out, source}


def test_success_requires_fresh_output(tmp_path, monkeypatch):
    import subprocess

    import latex
    import pytest

    monkeypatch.setattr(latex, "resolve_pdflatex", lambda engine: "pdflatex")
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 0))
    source = tmp_path / "resume.tex"
    source.write_text("private content")
    out = tmp_path / "resume.pdf"
    out.write_bytes(b"%PDF-previous")
    with pytest.raises(RuntimeError, match="no PDF produced"):
        compile_latex_to_pdf(source, out)
    assert out.read_bytes() == b"%PDF-previous"
