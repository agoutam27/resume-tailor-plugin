import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import store
from _paths import SCRIPTS_DIR
from pydantic import ValidationError


@pytest.fixture
def private(tmp_path, monkeypatch):
    root = tmp_path / "home" / "data"
    monkeypatch.setattr(store, "DATA_DIR", root)
    return root


PROFILE = {"name": "Example", "skills": ["SQL"], "workExp": [{"companyName": "Acme"}]}
MATCH = {
    "job_title": "Engineer",
    "job_company": "Acme",
    "score": 6,
    "reasoning": "Uses SQL",
    "required_skills": ["SQL"],
    "skills_analysis": {"matched": ["SQL"]},
    "job_description": "Requires SQL",
}
RESUME = {"name": "Example", "sections": [{"title": "Experience", "jobs": [{"company": "Acme"}]}]}


def save(kind, data, slug=""):
    return store.save(kind, json.dumps(data).encode(), slug)


def test_store_preserves_previous_files_and_duplicate_titles(private):
    profile = save("profile", PROFILE)
    previous = profile.read_bytes()
    with pytest.raises(ValidationError):
        save("profile", {"name": ""})
    assert profile.read_bytes() == previous
    first = save("match", MATCH)
    second = save("match", MATCH)
    assert first.stem == "acme-engineer"
    assert second.stem == "acme-engineer-2"
    os.utime(first, (1, 1))
    assert store.resolve_match("latest") == second
    resume = save("tailored", RESUME, second.stem)
    assert resume == private / "resumes" / second.name
    with pytest.raises(ValueError):
        save("tailored", dict(RESUME, name="Someone else"), second.stem)
    assert json.loads(resume.read_bytes())["name"] == "Example"
    if os.name == "posix":
        assert all((p.stat().st_mode & 0o077) == 0 for p in (private, profile, first, resume))


def test_store_rejects_missing_or_untrusted_match(private):
    with pytest.raises(ValueError):
        save("match", MATCH)
    save("profile", PROFILE)
    for arg in ("latest", "../profile", "/tmp", "a.b", "unknown"):
        with pytest.raises(ValueError):
            save("tailored", RESUME, arg)
    with pytest.raises(ValueError):
        save("match", dict(MATCH, required_skills=["Rust"], skills_analysis={"matched": ["Rust"]}))


def test_migration_is_explicit_preserves_originals_and_mtime(private, tmp_path):
    old = tmp_path / "old"
    (old / "matches").mkdir(parents=True)
    (old / "profile.json").write_text(json.dumps(PROFILE))
    job = old / "matches" / "job.json"
    job.write_text(json.dumps(MATCH))
    os.utime(job, (1, 1))
    store.migrate(old)
    assert store.resolve_match("latest").stat().st_mtime == 1
    assert (private / "profile.json").read_bytes() == (old / "profile.json").read_bytes()
    with pytest.raises(ValueError):
        store.migrate(old)


def test_foreign_directory_workflow(tmp_path):
    home = tmp_path / "Private Home"
    home.mkdir()
    caller = tmp_path / "unrelated"
    caller.mkdir()
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))

    def run(script, *args, data=None):
        result = subprocess.run(
            [sys.executable, SCRIPTS_DIR / script, *args],
            check=False,
            env=env,
            cwd=caller,
            input=json.dumps(data),
            text=True,
            capture_output=True,
        )
        assert result.returncode == 0, result.stderr
        return Path(result.stdout.strip())

    profile = run("store.py", "profile", data=PROFILE)
    job = run("store.py", "match", data=MATCH)
    assert run("store.py", "resolve", "latest") == job
    resume = run("store.py", "tailored", job.stem, data=RESUME)
    assert profile == home / ".resume-tailor" / "data" / "profile.json"
    run("validate.py", "tailored", str(resume), "--profile", "data/profile.json")
    assert not list(caller.iterdir())


def test_read_before_setup_does_not_block_migration(private):
    with pytest.raises(ValueError):
        store.resolve_match("latest")
    with pytest.raises(ValueError):
        save("match", MATCH)
    assert not private.exists()
