# archaeologist-mcp

> Time-aware code context for AI coding agents — *git blame on steroids*. Joins commits, PRs, and issue discussions into a single "why does this code exist?" Context Card that any MCP-aware agent (Claude Code, Cursor, etc.) can call.

**Status:** Day 1 scaffold. See [the build plan](../../.claude/plans/act-as-a-senior-refactored-penguin.md) for the full 2-week roadmap.

## What it does (when complete)

| MCP tool | What it returns |
|----------|-----------------|
| `find_origin(file, line_start, line_end)` | Originating commit(s) — author, date, subject |
| `explain_code(file, line_start, line_end)` | Full Context Card: PR, linked issues, design discussion, risk signals |
| `find_decisions(topic)` | Past PR / issue threads matching a natural-language design question |
| `find_similar_changes(diff)` | Historical PRs that changed similar code + their outcomes (merged / reverted / follow-ups) |
| `nearby_activity(file, days)` | Recent PRs touching this file, by author and team |

Today only `find_origin` is wired up.

## Quick start (local stdio)

```bash
uv sync
export ARCHAEOLOGIST_REPO=/absolute/path/to/some/git/repo
uv run fastmcp dev src/archaeologist/server.py
```

Add to your Claude Code `mcp.json`:

```json
{
  "mcpServers": {
    "archaeologist": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/archaeologist-mcp", "run", "python", "-m", "archaeologist"],
      "env": {
        "ARCHAEOLOGIST_REPO": "/absolute/path/to/repo/you/want/to/explore"
      }
    }
  }
}
```

## Develop

```bash
uv run pytest          # tests
uv run ruff check .    # lint
```

## License

MIT (TBD).
