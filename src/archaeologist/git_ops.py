from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BlameEntry:
    sha: str
    author: str
    author_email: str
    author_time: int
    summary: str
    line: int
    content: str


@dataclass(frozen=True)
class CommitDetail:
    sha: str
    author: str
    author_email: str
    author_time: int
    subject: str
    body: str
    files_changed: tuple[str, ...]


@dataclass(frozen=True)
class ShortCommit:
    sha: str
    author: str
    author_time: int
    subject: str


class GitError(RuntimeError):
    pass


def _run(repo_path: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo_path), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def blame(repo_path: Path, file: str, line_start: int, line_end: int) -> list[BlameEntry]:
    raw = _run(
        repo_path,
        "blame",
        "--porcelain",
        f"-L{line_start},{line_end}",
        "HEAD",
        "--",
        file,
    )
    return _parse_porcelain(raw)


def _parse_porcelain(raw: str) -> list[BlameEntry]:
    entries: list[BlameEntry] = []
    headers_by_sha: dict[str, dict[str, str]] = {}
    current_sha: str | None = None
    current_line: int | None = None

    for line in raw.splitlines():
        if line.startswith("\t"):
            if current_sha is None or current_line is None:
                continue
            h = headers_by_sha.get(current_sha, {})
            entries.append(
                BlameEntry(
                    sha=current_sha,
                    author=h.get("author", "?"),
                    author_email=h.get("author-mail", "").strip("<>"),
                    author_time=int(h.get("author-time", "0")),
                    summary=h.get("summary", ""),
                    line=current_line,
                    content=line[1:],
                )
            )
            current_sha = None
            current_line = None
            continue

        parts = line.split(" ")
        if len(parts) >= 3 and len(parts[0]) == 40 and parts[1].isdigit() and parts[2].isdigit():
            current_sha = parts[0]
            current_line = int(parts[2])
            headers_by_sha.setdefault(current_sha, {})
            continue

        if current_sha is None:
            continue
        key, _, value = line.partition(" ")
        if key:
            headers_by_sha[current_sha][key] = value

    return entries


def show(repo_path: Path, sha: str) -> CommitDetail:
    sep = "\x1f"
    fmt = sep.join(["%H", "%an", "%ae", "%at", "%s", "%b"])
    raw = _run(repo_path, "show", "--no-patch", f"--pretty=format:{fmt}", sha)
    parts = raw.split(sep, 5)
    if len(parts) < 6:
        raise GitError(f"unexpected show output for {sha}")
    sha_out, author, email, ts, subject, body = parts
    files_raw = _run(repo_path, "show", "--name-only", "--pretty=format:", sha)
    files = tuple(f.strip() for f in files_raw.splitlines() if f.strip())
    return CommitDetail(
        sha=sha_out,
        author=author,
        author_email=email,
        author_time=int(ts),
        subject=subject,
        body=body.strip(),
        files_changed=files,
    )


def log_for_file(repo_path: Path, file: str, limit: int = 20) -> list[ShortCommit]:
    sep = "\x1f"
    rec = "\x1e"
    fmt = sep.join(["%H", "%an", "%at", "%s"]) + rec
    raw = _run(
        repo_path,
        "log",
        f"-{limit}",
        "--follow",
        f"--pretty=format:{fmt}",
        "--",
        file,
    )
    commits: list[ShortCommit] = []
    for record in raw.split(rec):
        record = record.strip()
        if not record:
            continue
        parts = record.split(sep)
        if len(parts) < 4:
            continue
        commits.append(
            ShortCommit(
                sha=parts[0],
                author=parts[1],
                author_time=int(parts[2]),
                subject=parts[3],
            )
        )
    return commits


def remote_url(repo_path: Path, remote: str = "origin") -> str | None:
    try:
        return _run(repo_path, "remote", "get-url", remote).strip() or None
    except GitError:
        return None
