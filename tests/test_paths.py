"""Tests for shared plugin-root path anchoring (_paths.py)."""

import inspect

import _paths


def test_resolve_user_path_relative_uses_private_storage():
    assert _paths.resolve_user_path("data/x.json") == _paths.DATA_DIR / "x.json"


def test_resolve_user_path_absolute_passthrough(tmp_path):
    external = tmp_path / "elsewhere.json"
    assert _paths.resolve_user_path(external) == external


def test_derived_dirs_anchor_to_plugin_root():
    root = _paths.PLUGIN_ROOT
    assert _paths.DATA_DIR == root.home() / ".resume-tailor" / "data"
    assert _paths.TEMPLATES_DIR == root / "templates"
    assert _paths.SCRIPTS_DIR == root / "scripts"


def test_require_python311_no_raise_and_preserves_message():
    # Does not raise under the current (supported) interpreter.
    _paths.require_python311()
    src = inspect.getsource(_paths.require_python311)
    assert "resume-tailor requires Python 3.11+" in src
    assert ".venv/bin/python" in src


def test_resolve_user_path_from_foreign_cwd_uses_private_storage(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    resolved = _paths.resolve_user_path("data/fixtures/sample.json")
    assert resolved == _paths.DATA_DIR / "fixtures/sample.json"
    assert resolved.is_absolute()


def test_reject_storage_escape(tmp_path, monkeypatch):
    import pytest

    data = tmp_path / "data"
    monkeypatch.setattr(_paths, "DATA_DIR", data)
    with pytest.raises(ValueError):
        _paths.resolve_user_path("data/../elsewhere")
    data.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError):
        _paths.resolve_user_path("data/profile.json")
