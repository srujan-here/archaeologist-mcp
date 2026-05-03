# Architecture

> Stable across days. Update this when a structural decision changes — not for routine code additions.

## One-paragraph shape

An MCP server (FastMCP, Python) exposes a small set of tools to any MCP-aware agent (Claude Code, Cursor, etc.). Tools answer questions about *why* code exists by combining three data sources: the local git repo (via the `git` CLI), the GitHub API (via PyGithub), and a local SQLite index of crawled PRs/issues with a `sqlite-vec` column for semantic search. A Claude-powered reasoner sits on top to turn raw search results into a coherent "Context Card."

```
┌──────────────────────────────────────────────────────┐
│  MCP-aware agent (Claude Code, Cursor, ...)          │
└────────────────────┬─────────────────────────────────┘
                     │ MCP (stdio dev / HTTP deploy)
                     ▼
┌──────────────────────────────────────────────────────┐
│  archaeologist-mcp (FastMCP)                         │
│  src/archaeologist/                                  │
│  ├─ server.py         registers MCP tools            │
│  ├─ tools/            one file per tool              │
│  ├─ git_ops.py        local git CLI wrapper          │
│  ├─ github_client.py  PyGithub wrapper [Day 2]       │
│  ├─ store.py          SQLite + sqlite-vec [Day 3+]   │
│  ├─ indexer.py        one-shot repo crawler [Day 3]  │
│  └─ reasoner.py       Claude calls + caching [Day 4] │
└──────────────────────────────────────────────────────┘
        │              │                │
        ▼              ▼                ▼
   git CLI       GitHub REST       Anthropic API
   (local)       (PyGithub)        (Opus 4.7 + cache)
```

## Module responsibilities

| Module | Status | What it does | What it does NOT do |
|--------|--------|--------------|---------------------|
| `git_ops.py` | ✅ Day 1 | Shell out to `git blame --porcelain`, `git show`, `git log --follow`. Parse stdout into typed dataclasses. | Hit GitHub. Reason. Persist. |
| `tools/find_origin.py` | ✅ Day 1 | Convert blame entries into per-line origin commits + oldest/newest pointers. | Resolve commits to PRs (that's Day 2). |
| `server.py` | ✅ Day 1 | Instantiate FastMCP, register tools with `@mcp.tool`, resolve `repo_path` from arg or `ARCHAEOLOGIST_REPO` env. | Hold business logic. |
| `github_client.py` | 🔜 Day 2 | Resolve commit SHA → PR via `/repos/{owner}/{repo}/commits/{sha}/pulls`. Fetch PR body + linked issue numbers. Cache responses. | Talk to git locally. Reason. |
| `tools/find_origin.py` (extended) | 🔜 Day 2 | Add `pull_request: {number, title, url, author}` and `linked_issues: [...]` to the result. | — |
| `store.py` | 🔜 Day 3 | Open `.archaeologist/index.sqlite`, manage schema migrations, expose typed query helpers. | Crawl. |
| `indexer.py` | 🔜 Day 3 | One-shot CLI: walk last N PRs/issues of a repo via the GitHub client, write rows to the store. Resumable. | Serve MCP requests. |
| `reasoner.py` | 🔜 Day 4 | Wrap Anthropic SDK calls. Cache the system prompt + tool catalog as `cache_control` blocks. One function per "card section." | Hold business logic. Talk to git or GitHub. |
| `tools/explain_code.py` | 🔜 Day 4 | Compose `find_origin` + GitHub PR/issue fetches + `nearby_activity` outputs, hand them to `reasoner` with a structured prompt, return the Context Card. | — |
| `tools/nearby_activity.py` | 🔜 Day 5 | Pure SQL aggregation against the index — recent PRs touching a path, grouped by author/team. | Reason. |
| `tools/find_decisions.py` | 🔜 Day 6 | Embed query, k-NN against `sqlite-vec` column over PR/issue bodies, optional re-rank. | — |
| `tools/find_similar.py` | 🔜 Day 7 | Embed candidate diff, find historical PRs with similar diff embeddings, summarize their outcomes (merged / reverted / follow-ups). | — |

## Key design decisions and the reasoning

1. **Shell out to `git` instead of using GitPython for blame.** `git blame --porcelain` is ~3× faster on large files and has a stable, parseable format. GitPython is kept as a dependency for cases where its object model is more ergonomic, but is not used yet.
2. **One file per MCP tool under `tools/`, registered in `server.py`.** Keeps `server.py` short and lets each tool own its types and prompt. Pattern copied from `modelcontextprotocol/servers` reference implementations.
3. **`repo_path` is a tool argument with `ARCHAEOLOGIST_REPO` env fallback.** Lets a single server instance serve multiple repos when the agent specifies, but stays one-line easy for the common single-repo case.
4. **Local SQLite + sqlite-vec — no external vector DB.** The index is single-file, easy to ship in a Docker image, and small enough to keep entirely in memory at query time. Trades scale (won't handle a 1M-PR monorepo) for deploy simplicity. Acceptable because the demo target is single-repo.
5. **Claude Opus 4.7 with prompt caching.** System prompt + tool catalog go in cached blocks; per-query cost stays low (~$0.001-0.005 typical). Use the `claude-api` skill in build sessions to enforce caching patterns.
6. **No LLM in the test suite.** Tests exercise `git_ops`, parsing, SQL — all deterministic. The reasoner has separate `evals/` (Day 8) that *do* call the API, but evals are run on demand, not on every `pytest`.
7. **Per-day commits straight to `main`, no PRs.** The repo is single-author and the commit graph is a deliberate part of the resume signal (one square per day for 10 days). PRs would be ceremony without value here.

## What is *not* part of this architecture

- No queue / worker. Everything is synchronous request/response inside the MCP tool call.
- No multi-tenant isolation. The deployed HTTP endpoint serves a single pre-indexed demo repo.
- No incremental indexing. The Day-3 indexer is one-shot; re-running it overwrites. Adding incremental crawl is post-Day-10 work.
- No auth on the deployed endpoint (Day 9). It's a demo. Production hardening is out of scope.
