"""Tests for shared plugin-root path anchoring (_paths.py)."""

import inspect

import _paths


def test_resolve_user_path_relative_joins_plugin_root():
    assert _paths.resolve_user_path("data/x.json") == _paths.PLUGIN_ROOT / "data/x.json"


def test_resolve_user_path_absolute_passthrough(tmp_path):
    external = tmp_path / "elsewhere.json"
    assert _paths.resolve_user_path(external) == external


def test_derived_dirs_anchor_to_plugin_root():
    root = _paths.PLUGIN_ROOT
    assert _paths.DATA_DIR == root / "data"
    assert _paths.TEMPLATES_DIR == root / "templates"
    assert _paths.SCRIPTS_DIR == root / "scripts"


def test_require_python311_no_raise_and_preserves_message():
    # Does not raise under the current (supported) interpreter.
    _paths.require_python311()
    src = inspect.getsource(_paths.require_python311)
    assert "resume-tailor requires Python 3.11+" in src
    assert ".venv/bin/python" in src


def test_resolve_user_path_from_foreign_cwd_anchors_to_plugin_root(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    resolved = _paths.resolve_user_path("data/fixtures/sample.json")
    assert resolved == _paths.PLUGIN_ROOT / "data/fixtures/sample.json"
    assert resolved.is_absolute()
