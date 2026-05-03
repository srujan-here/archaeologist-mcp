from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict

from archaeologist import git_ops


class OriginCommit(TypedDict):
    sha: str
    short_sha: str
    author: str
    author_email: str
    authored_at: str
    subject: str


class OriginResult(TypedDict):
    file: str
    line_start: int
    line_end: int
    line_origins: list[OriginCommit]
    oldest_commit: OriginCommit
    newest_commit: OriginCommit


def find_origin(repo_path: Path, file: str, line_start: int, line_end: int) -> OriginResult:
    """Identify the commit(s) that introduced the given lines, via `git blame`.

    Returns one entry per line plus oldest/newest convenience pointers. PR
    resolution lands on Day 2 once the GitHub client is wired in.
    """
    entries = git_ops.blame(repo_path, file, line_start, line_end)
    if not entries:
        raise ValueError(f"no blame entries returned for {file}:{line_start}-{line_end}")

    seen: dict[str, OriginCommit] = {}
    line_origins: list[OriginCommit] = []
    for entry in entries:
        commit = seen.setdefault(
            entry.sha,
            OriginCommit(
                sha=entry.sha,
                short_sha=entry.sha[:8],
                author=entry.author,
                author_email=entry.author_email,
                authored_at=datetime.fromtimestamp(entry.author_time, tz=timezone.utc).isoformat(),
                subject=entry.summary,
            ),
        )
        line_origins.append(commit)

    by_time = sorted(seen.values(), key=lambda c: c["authored_at"])
    return OriginResult(
        file=file,
        line_start=line_start,
        line_end=line_end,
        line_origins=line_origins,
        oldest_commit=by_time[0],
        newest_commit=by_time[-1],
    )
