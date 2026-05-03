# Codebase Archaeologist — 2-Week Resume Flagship

## Context

**Why this project, why now.** You're targeting an AI Engineer role at a startup with a 1-2 week build budget. Hiring managers at AI startups in 2026 are flooded with "I built a chatbot" portfolios. The signal they actually look for: *can this person ship a deployed agent that solves a real engineering pain, with evals, on the modern stack (MCP, agent loops, tool use)?*

**The pain.** Engineers waste 30-50% of their time figuring out *why* code exists — git blame is shallow (gives author/commit), but the actual decision lives in PR descriptions, linked issues, design docs, and Slack threads. Existing "AI code Q&A" tools (Cursor chat, Copilot Workspace, Sourcegraph Cody) are RAG-over-files; they answer *what* the code does, not *why* it was written this way. **There is no good MCP-native tool for time-aware code context.**

**The strategic angle.** MCP is the hottest infra of 2026 (10K+ public servers, 97M+ monthly Anthropic SDK downloads, every major harness ships it). Building a polished MCP server with a clear novel use case + evals + a deployed remote endpoint is a near-perfect resume artifact for AI startup hiring: it touches agent loops, tool use, retrieval, evals, and deployment in one project, and is small enough to actually finish.

**The intended outcome.** Within 2 weeks: an open-source MCP server (Python) + CLI, deployed remote endpoint, eval results published, demo video, README polished for inbound recruiter clicks. Resume bullet form: *"Built and shipped an MCP server (X GitHub stars) that gives coding agents time-aware code context by joining git history, PRs, and issue discussions; measured Y% improvement in agent answer quality on Z-question eval set."*

---

## What you're building

**Name (working):** `archaeologist-mcp` (rename if it grows on you)

**One-line pitch:** *"git blame on steroids for AI agents — joins commits, PRs, issues, and discussions into a single 'why does this exist?' context card."*

**Core MCP tools the server exposes:**

| Tool | Input | Output |
|------|-------|--------|
| `explain_code(file, line_start, line_end)` | code region | full context card (origin PR, decisions, linked issues, risk signals) |
| `find_origin(file, line_start, line_end)` | code region | introducing PR + author + date + linked issue |
| `find_decisions(topic, repo)` | natural-language topic | matching design discussions across PRs/issues |
| `find_similar_changes(diff)` | candidate diff | past PRs that changed similar code + what happened (merged/reverted/follow-ups) |
| `nearby_activity(file, days=90)` | path | recent PRs touching this file, by author and team |

**Output format — the "Context Card":**

```
## Why does this exist?
Introduced in PR #1234 (2024-08-15) by @alice
Linked issue: #1102 ("crash when user_id is null")
Original incident: INC-456

## Design decisions
- PR #1234 thread: "considered default value but rejected because..."
- Related ADR (if found): docs/adr/0042-null-handling.md

## Recent activity (90d)
- 3 PRs touched this file: @bob (auth, 2x), @carol (perf, 1x)
- 1 of those was reverted (#1456)

## Risk signals
- 4 critical-path tests cover this region
- Called by 12 other modules
- Last related incident: INC-789 (78 days ago)
```

**What makes it agent-shaped (not just a CLI):** the LLM in the MCP server doesn't just template these fields — it *reasons* over messy PR threads, dedupes, ranks relevance, and writes a coherent narrative. That's the agent loop. Without an LLM in the middle this is a SQL query; with one, it's the artifact.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Claude Code / Cursor / any MCP-aware agent         │
└──────────────────┬──────────────────────────────────┘
                   │ MCP (stdio or HTTP)
                   ▼
┌─────────────────────────────────────────────────────┐
│  archaeologist-mcp (FastMCP, Python 3.11+)          │
│  ┌──────────┐ ┌──────────┐ ┌──────────────┐         │
│  │ Tools    │ │ Indexer  │ │ LLM reasoner │         │
│  │ (5 above)│ │ (SQLite) │ │ (Claude 4.7) │         │
│  └─────┬────┘ └─────┬────┘ └──────┬───────┘         │
└────────┼──────────┼──────────────┼──────────────────┘
         │          │              │
         ▼          ▼              ▼
   git CLI     GitHub API    Anthropic API
   (local)    (PyGithub)    (with prompt caching)
                  + Linear / Slack adapters (stretch)
```

**Why this shape:**
- **FastMCP 3.0** (Feb 2026, 100K+ downloads) — fastest MCP server scaffold; supports both stdio (local) and HTTP (remote) transports from one codebase.
- **Local stdio first** — git operations need a local checkout; this also means zero auth friction for the demo.
- **HTTP transport for the deployed endpoint** — for repos you've pre-indexed (use the demo repo), so reviewers can hit a live URL without cloning anything.
- **SQLite + sqlite-vec** — single-file index of PR/issue text + embeddings. No external vector DB. Trivial to deploy.
- **Claude Opus 4.7 with prompt caching** — system prompt + tool catalog cached, per-query cost stays low. (Use the `claude-api` skill when you wire this up — it'll enforce caching patterns.)
- **A separate `indexer.py`** runs once per repo to crawl GitHub history into SQLite; the MCP server reads from the index at query time.

---

## Critical files to create

```
archaeologist-mcp/
├── README.md                  # the front door — recruiters will read this
├── pyproject.toml             # uv-managed
├── src/archaeologist/
│   ├── server.py              # FastMCP server, registers the 5 tools
│   ├── tools/
│   │   ├── explain_code.py    # the flagship tool — full context card
│   │   ├── find_origin.py     # git blame + PR resolution
│   │   ├── find_decisions.py  # semantic search over PR/issue text
│   │   ├── find_similar.py    # diff embedding + nearest neighbors
│   │   └── nearby_activity.py # SQL aggregation
│   ├── indexer.py             # one-shot: crawl repo → SQLite
│   ├── git_ops.py             # thin wrapper over `git` CLI
│   ├── github_client.py       # PyGithub wrapper, cached
│   ├── reasoner.py            # Claude calls with prompt caching
│   └── store.py               # SQLite + sqlite-vec helpers
├── evals/
│   ├── dataset.jsonl          # 30 hand-labeled (file, lines) → expected facts
│   ├── run.py                 # runs all 5 tools against dataset, scores
│   └── results.md             # latest eval results — link from README
├── examples/
│   └── demo.gif               # 30-sec recording of Claude Code using it
├── deploy/
│   ├── Dockerfile             # for Railway
│   └── wrangler.toml          # for Cloudflare Workers (HTTP transport)
└── .github/workflows/
    └── ci.yml                 # tests + eval run on every PR
```

---

## Existing utilities to lean on (don't reinvent)

- **fastmcp** (`pip install fastmcp`) — server scaffolding, tool registration decorator. Read the official tutorial first: https://modelcontextprotocol.io/docs/develop/build-server
- **PyGithub** — GitHub REST + GraphQL client, handles rate limiting.
- **gitpython** OR shell out to `git` directly — `git` is faster for blame/log; gitpython is nicer for parsing.
- **sqlite-vec** — vector extension for SQLite, no separate vector DB needed.
- **voyageai `voyage-3-lite`** for embeddings — cheaper and better than OpenAI's small model on code.
- **Anthropic Python SDK with prompt caching** — system prompt + tool catalog go in cached blocks; per-query cost drops 10x. (Use the `claude-api` skill in your build session — it enforces caching patterns.)
- **modelcontextprotocol/servers** repo (https://github.com/modelcontextprotocol/servers) — read 2-3 reference servers (e.g., `git`, `github`) to copy structural patterns.
- **awesome-mcp-servers** (punkpeye) — the directory you'll PR yourself into for distribution.

---

## Day-by-day plan (10 working days)

**Week 1 — make the core work end-to-end on one repo**

| Day | Goal | Done when |
|-----|------|-----------|
| 1 | Project scaffold, FastMCP "hello world" tool, git_ops wrapping `blame`/`log`/`show` | `mcp dev server.py` lists tools; `git_ops.blame()` returns commit SHA for any line |
| 2 | GitHub client: resolve commit SHA → PR, fetch PR body + linked issues | `find_origin("README.md", 1, 1)` returns PR # and author for any public repo you've pointed at |
| 3 | Indexer v1: crawl last 500 PRs of one target repo into SQLite | One-shot `archaeologist index <repo>` populates `prs`, `issues`, `commits` tables |
| 4 | `explain_code` tool wired to Claude Opus 4.7 with prompt caching, raw context card output | Tool returns a structured card on a known line in your demo repo |
| 5 | First polish pass: prompt tuning so output is consistent and concise; add `nearby_activity` (pure SQL) | Card is recruiter-presentable; demo screenshot worth keeping |

**Week 2 — make it impressive and shippable**

| Day | Goal | Done when |
|-----|------|-----------|
| 6 | Embeddings + sqlite-vec: index PR/issue bodies; implement `find_decisions` | Semantic query "why do we mock the database in tests?" returns the right PR thread |
| 7 | `find_similar_changes`: embed the candidate diff, find nearest historical PRs, summarize outcomes | Tool flags reverted/follow-up'd PRs as "risk" |
| 8 | Eval dataset (30 examples from 2-3 popular OSS repos) + `evals/run.py` scorer; first results.md | You can show "% of context cards that name the correct introducing PR" and similar metrics |
| 9 | Deploy: Dockerfile → Railway for HTTP transport, pre-indexed against demo repo. Live URL works. | `mcp.archaeologist.dev` (or whatever) responds to MCP HTTP requests |
| 10 | README polish + 30-second demo gif/video + blog post draft + submit to awesome-mcp-servers + HN/X/Reddit launch posts | First external star/comment lands |

**Cuts if you fall behind:** drop Linear/Slack adapters (stretch only), drop Cloudflare Workers deploy (Railway is enough), drop `find_similar_changes` (keep 4 tools instead of 5). Do NOT cut: evals, deployment, demo video.

---

## Distribution — how it actually gets seen

The project is only useful for your resume if recruiters and engineers see it. Treat distribution as part of the build, not an afterthought.

1. **README is the landing page.** First 200 words must include: what it is, 30-sec demo gif, install line, eval table. Recruiters spend <10 seconds — they need to understand value at a glance. Reference: https://www.dataexpert.io/blog/ultimate-guide-ai-engineering-portfolios
2. **PR into awesome-mcp-servers** — instant credibility + traffic.
3. **30-second demo video** — Claude Code asking "why does this auth middleware exist?" → context card with PR + incident link. Embed in README, post to X.
4. **Launch post on HN ("Show HN: ...") + r/ClaudeAI + r/LocalLLaMA + AI Engineer Slack/Discord communities.** Time the launch for a Tuesday-Thursday morning PT.
5. **Resume bullet template**: *"Shipped open-source MCP server (~~X~~ GitHub stars, used by ~~Y~~ developers) that gives AI coding agents time-aware code context. Built on FastMCP + Claude 4.7; eval shows ~~Z~~% improvement in agent context-grounding accuracy vs. baseline RAG."*
6. **For reference outreach:** when you DM AI engineers / founders with "would you take a look", lead with the live demo URL, not the repo. People click demos, they skim repos.

---

## Verification — how you'll know it works

End-to-end smoke test (run before claiming "done"):

1. **Local stdio path:**
   ```bash
   uv pip install -e .
   archaeologist index https://github.com/anthropics/anthropic-sdk-python
   # configure Claude Code to use the MCP server (mcp.json)
   # ask Claude Code: "use archaeologist to explain why src/anthropic/_client.py:142-160 exists"
   ```
   Expect: Claude calls `explain_code`, returns a card naming the right PR and author.

2. **Remote HTTP path:**
   ```bash
   curl -X POST https://your-deployed-url/mcp \
     -d '{"method":"tools/call","params":{"name":"find_origin",...}}'
   ```
   Expect: same data over HTTP transport.

3. **Eval pass:**
   ```bash
   python evals/run.py --dataset evals/dataset.jsonl
   ```
   Expect: results.md updated; `find_origin` accuracy ≥ 80% on the labeled set (this should be near-100% — it's mostly deterministic git+API). `explain_code` quality (LLM-judge or manual): ≥ 70% rated "useful".

4. **Demo recording:** Record yourself asking Claude Code 3 different "why does this exist?" questions on a real public repo, with the agent calling your MCP. If the recording is impressive, you're done. If it's underwhelming, the prompt or output format needs another pass — *do not ship until the demo is the thing you'd want to show a hiring manager*.

---

## What this gives you on your resume

- ✅ **Agent loop** — LLM reasoning over multi-tool outputs, not just RAG.
- ✅ **MCP** — the hottest 2026 protocol; you've shipped a server, not just used one.
- ✅ **Evals** — quantified results in the README; signals production discipline.
- ✅ **Deployed** — live HTTP endpoint a reviewer can hit without setup.
- ✅ **Niche framing** — "code archaeology" is a memorable, novel angle; not "another chatbot."
- ✅ **Open source** — GitHub stars + awesome-list inclusion = inbound signal.
- ✅ **Stack breadth** — Python (server) + TS (optional landing page on Vercel) + SQL + LLM ops + DevOps.

**Stretch goals if you finish early:**
1. VS Code extension that surfaces context cards inline on hover (TS — uses your stack breadth).
2. GitHub App that auto-comments context cards on PRs touching unfamiliar code.
3. "Onboarding mode" — given a new-hire's target ticket, generate a personalized learning path through the codebase.

---

## Sources backing the strategy

- [DataCamp — Top 10 AI Agent Projects to Build in 2026](https://www.datacamp.com/blog/top-ai-agent-projects)
- [DataExpert — Ultimate Guide to AI Engineering Portfolios](https://www.dataexpert.io/blog/ultimate-guide-ai-engineering-portfolios) — recruiters spend <10s on resumes, 80% more time on GitHub demos
- [Markaicode — Build 5 AI Portfolio Projects That Get Interviews in 2026](https://markaicode.com/ai-portfolio-projects-recruiters/)
- [Apigene — How to Build, Deploy, and Scale a Python MCP Server (2026)](https://apigene.ai/blog/python-mcp-server) — FastMCP 3.0 reference
- [Builder.io — The Best MCP Servers for Developers in 2026](https://www.builder.io/blog/best-mcp-servers-2026)
- [The Nuanced Perspective — The AI Agent Stack in 2026](https://thenuancedperspective.substack.com/p/the-ai-agent-stack-in-2026) — MCP/A2A layered architecture
- [Red Hat Developer — Building effective AI agents with MCP](https://developers.redhat.com/articles/2026/01/08/building-effective-ai-agents-mcp)
- [punkpeye/awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers) — distribution target
- [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) — reference implementations to study
