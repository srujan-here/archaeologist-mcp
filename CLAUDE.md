# Project context for AI agents

> If you are an AI assistant (Claude Code, Cursor, ChatGPT, etc.) opening this repo, **read this file first**. It tells you what's going on and where to look next so the human doesn't have to re-explain everything.

## What this project is

`archaeologist-mcp` — an open-source MCP (Model Context Protocol) server that gives AI coding agents *time-aware* code context. Given a file + line range, it answers **"why does this code exist?"** by joining git blame, PR descriptions, linked issues, and (eventually) Slack/Linear discussions into a single Context Card.

It is being built as a 2-week resume flagship project to land an AI Engineer role at an AI startup. Distribution and polish (README, demo video, awesome-mcp-servers PR) are part of the build, not an afterthought.

## Read these files in this order before doing any work

1. **[docs/STATE.md](docs/STATE.md)** — current sprint state. Which day is done, what's next, any open blockers. **Always start here.**
2. **[docs/PLAN.md](docs/PLAN.md)** — the full 2-week roadmap (Day 1-10). The source of truth for scope and acceptance criteria per day.
3. **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** — module map, key design decisions, why the stack looks the way it does.
4. **[docs/DEVLOG.md](docs/DEVLOG.md)** — chronological log of what was built each day, decisions made, gotchas hit. Append-only.

The README.md is the *public* front door (recruiters, awesome-mcp-servers visitors). It's intentionally short and demo-focused. Do not put internal context there.

## Tech stack (authoritative)

- **Python 3.12** managed by **uv** (≥ 0.11). Do NOT switch to pip/poetry/conda.
- **FastMCP 3.2.x** for the MCP server. Stdio transport for local, HTTP transport for remote deploy.
- **Anthropic SDK** with prompt caching for the LLM reasoner. Model: `claude-opus-4-7`.
- **PyGithub** for GitHub API. **GitPython** is also installed but `git_ops.py` mostly shells out to the `git` CLI for speed.
- **SQLite + sqlite-vec** (added Day 6) for the index and vector search. No external vector DB.
- **Voyage AI** `voyage-3-lite` for embeddings (added Day 6).

## How to run things

```bash
uv sync                              # install deps
uv run pytest                        # run tests
uv run ruff check .                  # lint
ARCHAEOLOGIST_REPO=/path/to/repo \
  uv run fastmcp dev src/archaeologist/server.py    # local stdio dev
```

To verify the MCP server registers tools without actually starting it:

```bash
uv run python -c "
import asyncio
from archaeologist.server import mcp
async def show():
    for t in await mcp.list_tools():
        print(t.name, '-', (t.description or '').splitlines()[0])
asyncio.run(show())
"
```

## Workflow rules (non-negotiable)

These are the human's stated preferences. Follow them or ask first.

1. **Commit message style.** Clean conventional commits. **No `Co-Authored-By: Claude ...` footer. No `🤖 Generated with [Claude Code]` footer.** The human wants commits to look like they wrote them. The author/committer fields use `Putta Srujan <93040995+srujan-here@users.noreply.github.com>` (configured locally — do not change).
2. **Daily push cadence.** One commit per plan day, pushed straight to `main`. No PRs to self. Pattern: end of Day N → `git add -A && git commit -m "Day N: <summary>" && git push`.
3. **Update STATE.md and DEVLOG.md at the end of every day.** STATE.md gets *replaced* with the new state. DEVLOG.md gets a new section appended (never edit prior days). Both happen in the same commit as the day's code.
4. **If you fall behind, cut from the stretch list in PLAN.md (Linear/Slack adapters, Cloudflare Workers, `find_similar_changes`).** Do NOT cut: evals (Day 8), deployment (Day 9), demo video (Day 10).
5. **Confirm before risky actions.** `gh repo delete`, `git push --force`, dropping the SQLite index, rotating the GitHub token — always pause and ask the human first.

## Things that are deliberately not in this repo

- The human's personal memory (preferences, identity, prior conversations) lives at `~/.claude/projects/-Users-shipsy-Desktop-my-ai-agents/memory/` on their machine. That's intentional — it's their machine, not the project.
- A `.env` file with real secrets. Use `.env.example` as the template; the human supplies their own `ANTHROPIC_API_KEY` and `GITHUB_TOKEN` locally.

## When in doubt

If the human's request seems to conflict with what's written here or in `docs/`, **ask before changing course**. The plan is calibrated to a 2-week window for a specific resume goal — drift is the main risk.
