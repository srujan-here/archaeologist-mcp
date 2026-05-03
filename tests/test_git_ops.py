from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from archaeologist import git_ops


@pytest.fixture
def fixture_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "demo"
    repo.mkdir()

    def run(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            capture_output=True,
            env={
                "GIT_AUTHOR_NAME": "Alice Archaeo",
                "GIT_AUTHOR_EMAIL": "alice@example.com",
                "GIT_COMMITTER_NAME": "Alice Archaeo",
                "GIT_COMMITTER_EMAIL": "alice@example.com",
                "GIT_AUTHOR_DATE": "2024-01-01T12:00:00Z",
                "GIT_COMMITTER_DATE": "2024-01-01T12:00:00Z",
                "PATH": "/usr/bin:/bin",
                "HOME": str(repo),
            },
        )

    run("init", "-q", "-b", "main")
    run("config", "user.name", "Alice Archaeo")
    run("config", "user.email", "alice@example.com")
    run("config", "commit.gpgsign", "false")

    file = repo / "code.py"
    file.write_text("def hello():\n    return 'world'\n")
    run("add", "code.py")
    run("commit", "-q", "-m", "first: add hello")

    file.write_text("def hello():\n    return 'world'\n\ndef goodbye():\n    return 'bye'\n")
    run("add", "code.py")
    run("commit", "-q", "-m", "second: add goodbye")

    return repo


def test_blame_attributes_lines_to_correct_commits(fixture_repo: Path) -> None:
    entries = git_ops.blame(fixture_repo, "code.py", 1, 5)

    assert len(entries) == 5
    summaries = {e.line: e.summary for e in entries}
    assert summaries[1] == "first: add hello"
    assert summaries[2] == "first: add hello"
    assert summaries[4] == "second: add goodbye"
    assert summaries[5] == "second: add goodbye"
    assert all(e.author == "Alice Archaeo" for e in entries)
    assert all(e.author_email == "alice@example.com" for e in entries)


def test_show_returns_commit_detail(fixture_repo: Path) -> None:
    entries = git_ops.blame(fixture_repo, "code.py", 4, 4)
    sha = entries[0].sha

    detail = git_ops.show(fixture_repo, sha)
    assert detail.sha == sha
    assert detail.subject == "second: add goodbye"
    assert "code.py" in detail.files_changed


def test_log_for_file_returns_history(fixture_repo: Path) -> None:
    history = git_ops.log_for_file(fixture_repo, "code.py")
    assert [c.subject for c in history] == ["second: add goodbye", "first: add hello"]


def test_blame_raises_on_unknown_file(fixture_repo: Path) -> None:
    with pytest.raises(git_ops.GitError):
        git_ops.blame(fixture_repo, "missing.py", 1, 1)
