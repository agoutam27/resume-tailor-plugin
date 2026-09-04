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
        return subprocess.CompletedProcess(args, 1, stdout="!", stderr="! Emergency stop.")

    monkeypatch.setattr(subprocess, "run", boom)
    try:
        compile_latex_to_pdf(tex, out)
        raise AssertionError("expected RuntimeError")
    except RuntimeError as exc:
        assert "failed: pdflatex could not compile" in str(exc)
    assert tex.exists()
