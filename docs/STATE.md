# Current State

> Last updated: 2026-05-03 (after Day 1)
> Update this file at the end of every plan day. It is meant to be *replaced*, not appended to. Append day-by-day narrative to [DEVLOG.md](DEVLOG.md) instead.

## Sprint position

- **Days complete:** 1 of 10
- **Days remaining:** 9
- **Next day:** **Day 2** — GitHub client (commit SHA → PR resolution + linked issues)
- **Sprint goal date:** ~2026-05-17 (10 working days from start)

## What works today (verified)

- `git_ops.blame(repo, file, l1, l2)` returns one `BlameEntry` per line with author, email, timestamp, summary, content. Parses `git blame --porcelain` correctly, including the case where a SHA has been seen before and only its short header repeats.
- `git_ops.show(repo, sha)` returns a `CommitDetail` with subject, body, files changed.
- `git_ops.log_for_file(repo, file, limit)` returns `ShortCommit` history with `--follow`.
- `git_ops.remote_url(repo)` returns the origin URL or `None`.
- `find_origin(file, line_start, line_end, repo_path?)` MCP tool — wired in `server.py`, returns one origin per line plus oldest/newest convenience pointers. `repo_path` falls back to `ARCHAEOLOGIST_REPO` env var.
- 4 pytest cases pass against a fixture git repo created in `tmp_path`. No network or LLM dependencies in tests.
- FastMCP server lists `find_origin` correctly under both stdio and the introspection check in `CLAUDE.md`.

## What's still broken / not yet built

- **PR resolution is missing.** `find_origin` returns the *commit* SHA, but it cannot yet name the PR that introduced the commit, nor the issues that PR linked to. That's Day 2's job.
- **No LLM reasoner yet.** The Day-4 `explain_code` tool that reasons over PR threads with Claude does not exist.
- **No index.** The SQLite + sqlite-vec store and `indexer.py` script are not built.
- **No semantic search.** `find_decisions` and `find_similar_changes` are placeholders in the plan only.
- **No deployment.** No Dockerfile, no Railway config, no live URL.
- **No evals.** No `evals/dataset.jsonl` and no `evals/run.py`.
- **No README polish.** Current README is a placeholder skeleton.

## Open blockers

- None right now.
- **Future blocker to anticipate:** Day 4 will need `ANTHROPIC_API_KEY` set in `.env`. Day 2-3 will need `GITHUB_TOKEN` for the GitHub API (works without one against public repos but with low rate limits).

## How to verify "Day 1 done" yourself

```bash
cd /Users/shipsy/Desktop/my_ai_agents/archaeologist-mcp
uv run pytest                           # expect 4 passed
uv run python -c "
import asyncio; from archaeologist.server import mcp
async def f(): print([t.name for t in await mcp.list_tools()])
asyncio.run(f())
"                                       # expect ['find_origin']
```

## Pointers

- **Code:** [src/archaeologist/](../src/archaeologist/)
- **Tests:** [tests/](../tests/)
- **Plan:** [PLAN.md](PLAN.md)
- **Architecture:** [ARCHITECTURE.md](ARCHITECTURE.md)
- **Devlog:** [DEVLOG.md](DEVLOG.md)
- **GitHub:** https://github.com/srujan-here/archaeologist-mcp
