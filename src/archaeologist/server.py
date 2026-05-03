from __future__ import annotations

import os
from pathlib import Path

from fastmcp import FastMCP

from archaeologist.tools.find_origin import find_origin as _find_origin

mcp = FastMCP(
    name="archaeologist",
    instructions=(
        "Time-aware code context for AI coding agents. Joins git history with PR and "
        "issue discussions to answer 'why does this code exist?' Pass an absolute "
        "repository path or rely on the ARCHAEOLOGIST_REPO env var."
    ),
)


def _resolve_repo(repo_path: str | None) -> Path:
    raw = repo_path or os.environ.get("ARCHAEOLOGIST_REPO")
    if not raw:
        raise ValueError(
            "no repo_path provided and ARCHAEOLOGIST_REPO is unset. "
            "Pass repo_path explicitly or export ARCHAEOLOGIST_REPO."
        )
    path = Path(raw).expanduser().resolve()
    if not (path / ".git").exists():
        raise ValueError(f"{path} is not a git repository (no .git directory)")
    return path


@mcp.tool
def find_origin(
    file: str,
    line_start: int,
    line_end: int,
    repo_path: str | None = None,
) -> dict:
    """Find the commit(s) that introduced a given range of lines.

    Args:
        file: Path to the file, relative to the repository root.
        line_start: First line of the region (1-indexed, inclusive).
        line_end: Last line of the region (1-indexed, inclusive).
        repo_path: Absolute path to the repo. Defaults to ARCHAEOLOGIST_REPO env var.
    """
    repo = _resolve_repo(repo_path)
    return dict(_find_origin(repo, file, line_start, line_end))


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
