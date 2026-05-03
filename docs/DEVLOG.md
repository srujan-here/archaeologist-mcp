# Devlog

> Append-only narrative log. One section per plan day. Do not edit prior entries — write follow-ups in the next entry instead. New entries go at the bottom.

---

## Day 1 — 2026-05-03 — Scaffold + git_ops + first MCP tool

**Goal (from PLAN.md):** Project scaffold, FastMCP "hello world" tool, `git_ops` wrapping `blame`/`log`/`show`. Acceptance: `mcp dev server.py` lists tools; `git_ops.blame()` returns commit SHA for any line.

**What landed**

- Bootstrapped toolchain on a bare machine: installed `uv` 0.11.8 (single-binary, ~/.local/bin), then `uv python install 3.12.13`.
- `uv init --package` produced the project skeleton; `uv add` brought in `fastmcp 3.2.4`, `anthropic 0.97.0`, `pygithub 2.9.1`, `gitpython 3.1.49`, `python-dotenv 1.2.2`. Dev: `pytest 9`, `ruff 0.15`.
- `src/archaeologist/git_ops.py` — typed dataclasses (`BlameEntry`, `CommitDetail`, `ShortCommit`) and three operations: `blame`, `show`, `log_for_file`. All shell out to `git` and parse stdout. `--porcelain` parsing handles the case where a SHA's full header appears once and subsequent occurrences only have the short `<sha> <orig> <final>` line.
- `src/archaeologist/tools/find_origin.py` — pure conversion from blame entries to per-line origin commits + oldest/newest convenience pointers. No I/O of its own.
- `src/archaeologist/server.py` — FastMCP instance with one `@mcp.tool` registered (`find_origin`). Resolves `repo_path` from the tool arg or `ARCHAEOLOGIST_REPO` env. Validates that the path is a git repo (`.git` exists).
- `tests/test_git_ops.py` — four tests against a real git repo built in `tmp_path` with two commits. Verifies attribution, commit detail, file history, and error path. All pass in 0.66s.
- `README.md` skeleton (recruiter-facing — to be polished Day 10), `.env.example`, hardened `.gitignore` for `.env`, `*.sqlite`, `.archaeologist/`, `.DS_Store`.

**Decisions made**

- Use the `git` CLI directly via `subprocess` for `blame`, not GitPython. Faster, deterministic output. Kept GitPython as a dep for future cases where its object model is nicer (e.g., walking trees).
- Tool functions live in their own files under `tools/` and `server.py` only handles registration. Mirrors the pattern in `modelcontextprotocol/servers`.
- `repo_path` is a tool argument first, env-var fallback second. Lets one server instance serve multiple repos.
- No LLM in the test suite. Reasoner tests will be `evals/` (Day 8), run on demand.

**Gotchas hit**

- Bare machine — no Homebrew, no pyenv, no Python ≥ 3.10, no `uv`, no `gh`. Bootstrapped each manually with the user's nod. Worth noting for any agent picking this up on a different machine: do not assume tooling.
- FastMCP 3.x renamed introspection methods. `mcp.get_tools()` (singular: `get_tool`) does not exist; use `await mcp.list_tools()` to enumerate.
- The first `gh` release URL I tried (`v2.84.0`) returned 404. Fetched `releases/latest` first to get the actual current version (`v2.92.0`).
- Initial `Write` of `README.md` failed because `uv init` had already created an empty file — the Write tool requires a Read first when the file exists. Fixed by reading then re-writing.

**Verification**

```bash
uv run pytest                                                       # 4 passed in 0.66s
uv run python -c "import asyncio; from archaeologist.server import mcp;
                  asyncio.run((lambda: print([t.name for t in __import__('asyncio').get_event_loop().run_until_complete(mcp.list_tools())]))())"
# → ['find_origin']
```

**Shipped to GitHub**

- Commit `40e7da5` — "Day 1: scaffold MCP server + git_ops + first tool" (13 files, +2088 lines)
- Repo created public: https://github.com/srujan-here/archaeologist-mcp
- `main` branch tracks `origin/main`

**Up next (Day 2)**

GitHub client. Resolve a commit SHA → its merging PR via `/repos/{owner}/{repo}/commits/{sha}/pulls`. Pull PR body, parse linked issue numbers, fetch issue titles. Extend `find_origin` to include a `pull_request` field. Acceptance: `find_origin("README.md", 1, 1)` against any public repo returns PR # and author.
