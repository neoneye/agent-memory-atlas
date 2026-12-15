---
title: "termem"
eyebrow: "A session index for five coding tools whose memory is the primer the calling agent writes back"
description: "A Rust CLI and MCP server that indexes Claude Code, Codex, Gemini, opencode and shell sessions by directory and stores agent-written primers and board notes."
root: ../..
page_kind: system
source_name: "leox255/termem"
source_url: https://github.com/leox255/termem
archive_name: "leox255--termem"
revision: 850f553c3ce7d16815d002d3bb877c3c454dab8a
revision_url: https://github.com/leox255/termem/commit/850f553c3ce7d16815d002d3bb877c3c454dab8a
analyzed_at: 2026-12-15
licence: "No licence file in the tree; Cargo.toml declares MIT and the README's License section says MIT"
size: "5,055 lines of Rust in 20 files under src/; the memory is memory.rs (230 lines), board.rs (251) and mcp.rs (632), over the session index in index.rs (595) and five scanners; a React landing page under landing/"
activity: "55 commits from 15 June to 24 November 2026 under one author name, 50 of them in June; version 0.6.4"
tests: "56 Rust test functions, 47 inline in 15 source files and 9 in tests/; two integration tests self-skip without the author's own session data; CI runs cargo test on Ubuntu"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "SQLite session index and board, read path | src/query.rs:44-56, src/memory.rs:86-116, src/board.rs:50-78, src/mcp.rs:143-150 | scope_clause turns here or tree into cwd = ? or cwd = ? OR cwd LIKE '<dir>/%', and recall, search, the FTS5 arm and read_board all append it, defaulting to tree around the dir argument or the server's working directory. Limits: dir and scope are arguments of the reading agent, and scope all drops the clause; save_summary, get_session and resolve by id take no scope; a summary is keyed on session id with no directory, so a shell log's summary joins every directory row that log produced | src/board.rs:162-182, tests/integration.rs:224-284"
  negative_eval: "SQLite session index and board, read path | src/board.rs:162-182, tests/integration.rs:224-284, src/board.rs:207-228 | scope_filters_by_directory posts to /work, /work/sub and /other and asserts a tree read of /work returns two posts and not the /other one; content_fts_finds_body_matches finds a body term under /work and asserts the same term from /other returns nothing; the resolve test asserts a resolved post leaves the default read while include_resolved returns it. Limits: no case covers recall, the path that returns summaries, or a shell session spanning two directories | none"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Two kinds, both written by the calling agent. A primer per session id: a summary of up to 2,000 characters, an unfinished note of up to 600, and tags. A board post per directory: a body, a free-form kind and an optional author. Underneath, one index row per session from five tools' own files"
  storage: "One SQLite file, ~/.termem/index.db or TERMEM_DB, in WAL mode: summaries, board and path_remap survive a schema rebuild; sessions and an FTS5 content table are dropped and rebuilt when the schema version changes"
  retrieval: "recall lists sessions in the directory scope newest first with their primer and a cached, needs_summary or stale state, and a head preview for each uncached one; search runs FTS5 over each session's first 400 messages, then LIKE over title, first prompt, path and id; read_board returns unresolved posts newest first with a since cursor"
  write: "save_summary upserts a primer by session id; post appends a board row under the given directory; both are MCP tools the model calls, after recall tells it which sessions need a primer. termem itself never calls a model"
  update_delete: "A second save_summary overwrites the first with no history; resolve stamps resolved_at on one post by id or on every active post in a scope, and the row stays. Nothing deletes a summary or a post, and a summary whose session file disappears stays in the table, unreachable"
  scoping: "The working directory recorded in each session file, and the directory given to post, as an exact or subtree filter the reading agent picks with dir and scope; scope all removes it. One store per user account"
  integration: "A stdio MCP server, termem mcp, with eight tools; a SKILL.md generated for Claude Code and AGENTS.md or GEMINI.md wrappers for Codex, opencode and Gemini; a Claude Code plugin manifest; a terminal picker and resume command; zsh, bash and PowerShell hooks that log every shell command"
  background: "None. Every read tool refreshes the index first, re-parsing only files whose mtime or size changed"
  trust: "Primers and posts are returned as written with no source, status or check; the primer's state says whether the session changed since it was written, not whether it is right"
  strengths: "No model and no network in the memory layer; staleness of a primer derived from the session's own last-activity time; a token budget on every payload; durable tables kept apart from the rebuildable cache; scope tests that hold a populated directory out"
  risks: "A shell log's primer is recalled in every directory the shell visited; any agent can overwrite any session's primer by id with no history; recall's query never searches primer text; shell commands are logged and indexed verbatim with no redaction; no person-facing surface lists or deletes primers or posts"
---

## 1. Executive Summary

termem is a Rust CLI and MCP server that indexes the session files Claude
Code, Codex, Gemini CLI, opencode and its own shell hook already write, by the
directory each session ran in. Its memory is what the calling agent writes
back: a primer per session and short notes on a per-directory board. The
notable part is that termem never calls a model. `recall` marks each session
`cached`, `needs_summary` or `stale` against the session's own last-activity
time, and the agent distils and stores the primer. The weak part is the key:
a primer is stored by session id with no directory. A shell log is one id
across every directory it touched, so its primer surfaces in all of them.

**Licence.** No licence file is in the tree. The grant is asserted twice and
contained nowhere: `Cargo.toml` declares `license = "MIT"` (`Cargo.toml:6`)
and the README ends with a License heading and the word MIT
(`README.md:135-137`). The crate's `include` list ships neither a LICENSE nor
a NOTICE (`Cargo.toml:12-19`). MIT's one condition is that its text travel
with the copies, and there is no text here to carry.

## 2. Mental Model

Two kinds of memory sit on a session index, and the index is not memory.
Session rows are a cache of what five tools recorded. termem drops and rebuilds
them whenever the schema version moves (`src/index.rs:157-198`). Primers and
board posts are durable, created unconditionally and kept across that rebuild
(`src/index.rs:99-142`).

**A primer is a summary of one session, written by an agent.** Its state is
derived on every read and stored nowhere: no primer is `needs_summary`, a
primer whose recorded `source_updated` equals the session's `updated_at` is
`cached`, anything else is `stale` (`src/memory.rs:142-146`). A stale primer is
still returned in full beside the label. The only transition is another
`save_summary`, which overwrites summary, unfinished note and tags in place
(`src/memory.rs:59-68`). A primer never dies. When the session file vanishes
the index row goes and the primer stays, joined to nothing
(`src/index.rs:306-313`, `src/memory.rs:100`).

**A board post is a note about live work in a directory.** It is active until
`resolve` stamps `resolved_at`, after which default reads skip it and the row
stays (`src/board.rs:11-13`, `:102-109`). Nothing in termem decides whether a
primer or a post is true. The agent that recalls it is told to say so when
material comes from another directory, which is prose in a skill
(`plugin/skills/termem/SKILL.md:115-117`).

```mermaid
%% caption: termem derives a primer's state from the session it summarises and hands the writing to the calling agent; the primer is keyed on session id, so a shell log's primer reaches every directory row that log produced
flowchart TD
  files["Session files written<br/>by Claude Code, Codex,<br/>Gemini, opencode, shell"]
  files --> idx["sessions rows:<br/>one per file, or per<br/>directory for a shell log"]
  idx --> recall{"recall dir, scope:<br/>LEFT JOIN summaries<br/>ON session_id"}
  recall -->|"no primer"| needs["needs_summary<br/>head preview + note"]
  recall -->|"source_updated =<br/>updated_at"| cached["cached<br/>primer returned"]
  recall -->|"session moved on"| stale["stale<br/>primer still returned"]
  needs --> agent["Calling agent or<br/>a subagent it spawns"]
  stale --> agent
  agent --> getses["get_session id:<br/>most recently active<br/>row with that id"]
  getses --> save["save_summary id:<br/>upsert, no history,<br/>no directory check"]
  save --> sum["summaries keyed<br/>on session_id only"]
  sum --> recall
  sum -.->|"shell id shared<br/>by /A and /B rows"| leak["Same primer recalled<br/>in /A and in /B"]
  agent --> post["post dir, body"]
  post --> board["board row under<br/>that directory"]
  board --> readb{"read_board dir, scope:<br/>resolved_at IS NULL"}
  readb --> agent
  agent --> resolve["resolve id or scope:<br/>resolved_at stamped,<br/>row kept"]
  resolve --> board
```

## 3. Architecture

One binary. `termem` is a CLI, a ratatui picker, a resume launcher, a shell
hint, and, as `termem mcp`, a newline-delimited JSON-RPC server on stdio
(`src/mcp.rs:15-42`). Everything durable is one SQLite file,
`~/.termem/index.db` or `$TERMEM_DB`, opened in WAL mode with a three-second
busy timeout (`src/index.rs:25-37`, `:82-92`). Each agent's MCP host starts
its own server process against the same file.

The scanners read `~/.claude/projects`, `~/.codex/sessions`,
`~/.gemini/tmp`, opencode's SQLite database and `~/.termem/shell`, each
overridable or disabled by a `TERMEM_*` variable (`src/scan/mod.rs:83-92`).
The shell hooks append `<epoch>\t<cwd>\t<command>` for every command to a
per-shell log (`src/shellhook.rs:23-25`, `:50-55`).

### Deployment and ergonomics

Nothing runs besides the binary, installed by `cargo install`, `npx
@termem/cli` or a release download. It works offline and needs no API key:
`Cargo.toml` names no HTTP client, and every model call is the calling
agent's. The store is a SQLite file a person can open with `sqlite3`, and
that is the only way a person reaches primers or posts. The CLI's subcommands
are index, relink, ls, resume, tui, init, mcp and hint, and none of them
lists, edits or deletes a primer or a board post (`src/main.rs:21-39`).

## 4. Essential Implementation Paths

- **Index refresh.** `Index::refresh` stats every candidate file, re-parses
  in parallel only those whose `(mtime, size)` changed, replaces their rows
  and FTS bodies in one transaction, and deletes rows for files that vanished
  (`src/index.rs:221-321`). Every MCP read tool calls it first
  (`src/mcp.rs:101-104`). A file that re-parses to nothing keeps its old rows
  (`:271-277`).
- **Recall.** `tool_recall` → `memory::recall`: `sessions LEFT JOIN
  summaries` with the scope clause, an optional LIKE over title, first prompt
  and path, newest first, `max_sessions` default 5
  (`src/mcp.rs:204-247`, `src/memory.rs:86-159`). Each uncached row gets a
  `head` of up to eight messages capped at 1,200 characters
  (`src/mcp.rs:249-264`), and the reply's `note` tells the agent to delegate
  primer writing to a cheap subagent (`:236-245`).
- **Primer write.** `tool_save_summary` clips summary to 2,000 and unfinished
  to 600 characters (`src/mcp.rs:350-392`); `memory::save_summary` copies the
  session's `file_mtime`, `file_size` and `updated_at` from the first matching
  row and upserts on `session_id` (`src/memory.rs:42-70`). An unknown id is
  stored with zeros and `known_session: false`.
- **Transcript read.** `tool_get_session` resolves the id through
  `query::find_one`: exact id, then id prefix, then a fuzzy match across the
  whole machine, each the most recently active row (`src/query.rs:122-148`).
  Digest mode keeps head and tail of each message to about 600 characters and
  caps a page at 24,000 (`src/mcp.rs:266-346`).
- **Board.** `board::post`, `board::read` and `board::resolve` /
  `resolve_scope` (`src/board.rs:32-121`), behind the `post`, `read_board`
  and `resolve` tools (`src/mcp.rs:394-458`).
- **Folder moves.** `termem relink <old> <new>` records a rule in
  `path_remap`, rewrites cached session and board directories exact-or-subtree
  now, and applies the rule on every later re-parse (`src/index.rs:331-364`,
  `:403-415`). Primers follow by session id.
- **Tests.** Inline in each module and in `tests/integration.rs` and
  `tests/mcp.rs`; [section 10](#10-tests-evals-and-benchmarks).

## 5. Memory Data Model

```text
summaries(session_id PK, summary, unfinished, tags JSON, source_mtime,
          source_size, source_updated, created_at, updated_at)
board(id PK, cwd, author, kind DEFAULT 'note', body, created_at, resolved_at)
path_remap(old_path PK, new_path, created_at)
sessions(key PK, file_path, id, source, cwd, title, first_prompt, last_prompt,
         model, git_branch, started_at, updated_at, msg_count, bypass,
         file_mtime, file_size)          -- rebuildable cache
content_fts USING fts5(session_id UNINDEXED, body, porter unicode61)
```

(`src/index.rs:102-195`.) The scope key is `cwd`, which lives on `sessions`
and `board` and not on `summaries`. A primer has no directory, no author, no
source tool and no record of which transcript it was written from. `tags` are
written and never read: `git grep` finds the column only in the schema and
the upsert. `created_at` is set once and never returned; `updated_at` is
record time. There is no validity time and no version.

The session key explains the shell case. A Claude or Codex file is one row; a
Gemini or opencode file is one row per session id; a shell log is one row per
directory, every row carrying the log's file stem as `id`
(`src/index.rs:442-449`, `src/scan/shell.rs:15-18`, `:78-102`).

## 6. Retrieval Mechanics

Retrieval is lexical and filtered before it is ranked. `search` runs the FTS5
arm first, with each alphanumeric token quoted and ANDed so no FTS operator
passes through, ordered by `rank`; metadata LIKE matches fill the remaining
slots, deduplicated by id (`src/query.rs:152-250`). The FTS body is a
session's first 400 messages, cut at 200,000 characters
(`src/index.rs:18-20`, `:417-438`), so the end of a long session is reachable
only through `get_session`. Every result carries `"score": 1.0`
(`src/mcp.rs:197`).

`recall` does not search primers. Its `query` argument filters sessions by
title, first prompt and directory only (`src/memory.rs:103-115`), so a primer
that mentions `auth flow` is not found by `recall(query="auth flow")` unless
the session's title or opening prompt also does.

Payload size is bounded per item, not per call: `max_sessions` and the board's
`limit` are taken as given (`src/mcp.rs:208`, `:412`). At the default five
sessions a recall carries at most about 13,000 characters of primer text.

## 7. Write Mechanics

Writes are synchronous single statements on the MCP server's thread and are
readable by the next call from any process. termem writes nothing on its own
initiative. A primer exists only if an agent called `save_summary`, which the
`recall` note and the skill ask it to do for sessions *"plausibly relevant to
the task at hand"* (`plugin/skills/termem/SKILL.md:57-62`).

**An overwrite loses the previous primer.** `ON CONFLICT(session_id) DO
UPDATE` replaces summary, unfinished note and tags (`src/memory.rs:59-68`).
Two agents distilling the same session race and the later one wins. There is
no deduplication, conflict check or quality check, and nothing verifies that
the caller read the session it is summarising.

**The staleness baseline comes from an arbitrary row.** `save_summary` reads
`file_mtime, file_size, updated_at FROM sessions WHERE id = ?1 LIMIT 1`
(`src/memory.rs:49-55`). For a shell log that is any one of its directory
rows, so whether the primer reads as `cached` in the directory it was written
for depends on which row SQLite returned.

Board writes append. `resolve` without an id clears every active post in the
scope, and `scope: "all"` clears the machine's board in one call
(`src/mcp.rs:448-458`, `src/board.rs:113-121`).

## 8. Agent Integration

The MCP surface is eight tools: `search`, `recall`, `get_session`,
`save_summary`, `post`, `read_board`, `resolve` and `stats`
(`src/mcp.rs:106-116`, `:481-592`). `termem init claude` prints the bundled
`SKILL.md`, and `init codex|opencode|gemini|pi` wraps the same body as
`AGENTS.md` or `GEMINI.md` with a one-line registration hint
(`src/wrappers.rs:1-53`). Injection is pull only: nothing runs at session
start, and the agent orients by calling `recall` and `read_board` when the
skill's trigger text fires.

The model holds every verb. It chooses the directory and scope it reads, the
session id it overwrites, the directory it posts under and the posts it
resolves. The skill asks it to use `scope: "all"` only when the user asks
(`plugin/skills/termem/SKILL.md:111-114`), and the `recall` schema repeats
that (`src/mcp.rs:506`); the handler accepts it from anyone.

The skill names pi.dev among the tools whose sessions are indexed
(`plugin/skills/termem/SKILL.md:9-11`, `:20-22`). `Source` has five variants
and no scanner for pi (`src/model.rs:3-12`); `init pi` only prints a wrapper.

## 9. Reliability, Safety, and Trust

**A shell session's primer crosses directories.** The shell scanner emits one
row per directory under one id (`src/scan/shell.rs:78-102`), and
`read_shell` returns only the commands run in that row's directory
(`src/transcript.rs:262-282`). `get_session(id)` resolves the id to the most
recently active row (`src/query.rs:133-148`), so an agent asked to summarise
the `/A` entry may read the `/B` commands. Whatever it writes is stored under
the id and joined by `recall` to both rows (`src/memory.rs:100`). A `tree`
recall in `/A` then returns a primer about `/B`, with `stale` beside it at
best. Claude, Codex, Gemini and opencode ids are per session and do not
split this way.

**Any agent can rewrite any directory's memory.** `save_summary` takes an id
and no directory, and `post` takes any `dir` (`src/mcp.rs:361-401`). An agent
working in one repository, or one following an instruction it read in a
transcript, can replace the primer every later agent in another repository
receives as orientation, and the previous text is gone. Nothing records who
wrote a primer.

**Shell commands are indexed verbatim.** The hooks log every command line,
including any token passed on it (`src/shellhook.rs:23-25`, `:50-55`). Those
lines become session titles, first prompts and FTS bodies, and `get_session`
returns them to the model. `git grep` finds no redaction, secret or scrub
logic in `src/`. [deja-vu](../deja-vu/) redacts while it builds its index.

**Forgetting has no verb.** No tool or subcommand deletes a primer or a post.
Deleting a transcript removes its index row and leaves its primer in
`summaries`, unreturned but on disk.

**Concurrency is SQLite's.** Several MCP servers share one file under WAL and a
busy timeout; a refresh is one transaction. A refresh that finds a file
mid-write keeps the old rows rather than wiping them (`src/index.rs:271-277`).

## 10. Tests, Evals, and Benchmarks

I ran nothing. The suite as committed:

- **Primer state.** `staleness_follows_session_updated_at` inserts a session,
  asserts `needs_summary`, saves, asserts `cached`, moves `updated_at` and
  asserts `stale` (`src/memory.rs:201-229`). This is the mechanism the report
  credits, and it is pinned.
- **Board.** Round trip, directory scope, since cursor, kind filter, resolve
  and scope-wide resolve (`src/board.rs:149-250`). The scope test posts to
  `/work`, `/work/sub` and `/other`, asserts the tree read has two posts and
  that `/other`'s is absent (`:162-182`), so it fails against a filter that
  admits everything and against one that returns nothing.
- **Search scope.** `content_fts_finds_body_matches` finds `pgbouncer` under
  `/work` and asserts the same query from `/other` is empty
  (`tests/integration.rs:224-284`), with the positive in the same test.
- **MCP.** Three end-to-end tests spawn the binary with every source disabled
  (`tests/mcp.rs:12-54`). `save_summary_then_recall_is_cached` asserts that the
  save returns `ok` and that recall returns an empty list, since no sessions
  exist; despite its name it does not reach the `cached` state
  (`tests/mcp.rs:87-108`).
- **Self-skipping.** `indexes_and_finds_this_build_session` and
  `resolves_codex_sessions_for_compstack_with_titles` read the author's own
  home directory and return early when its data is absent
  (`tests/integration.rs:25-31`, `:286-291`). On a machine with Codex data but
  not that project, the second fails.

Missing: any case on `recall` across directories, a shell session spanning
two directories with a primer, an overwrite of another directory's primer,
and `recall` with a query matching only primer text. No benchmark or paper is
in the tree, and the README makes no retrieval-quality claim.

## 11. For Your Own Build

### Steal

- **Keep the memory layer model-free and tell the caller what to distil.**
  Return each candidate with a `needs_summary` or `stale` label and a bounded
  preview, and let the agent that already holds a model write the primer.
- **Derive staleness from the source's own activity time,** per logical
  session rather than per file, so a primer is flagged the moment its session
  moves on.
- **Separate the rebuildable cache from what agents wrote.** Drop and rebuild
  the index freely; never let a schema bump touch the durable tables.
- **Budget every payload in the tool, and say what was cut.** Middle
  truncation, a page budget with a cursor, and a clip note in the reply.
- **Record a folder move as a rule** applied on every re-parse, not only as a
  one-off rewrite of cached rows.

### Avoid

- **A summary keyed on an identifier that is not one-to-one with the scope.**
  Store the scope key on the summary itself, or key on the row the reader
  filters, so a join cannot widen it.
- **An overwrite verb with no author and no prior version** on memory that
  every later agent reads first.
- **A query argument on a memory read that does not search the memory.**
- **Logging every shell command into an agent-readable index without
  redaction.**

### Fit

termem suits one developer who moves between coding agents in the same
repositories and wants each new session to start from what the last one did,
at no model cost of its own. It assumes the developer trusts every agent on
the machine equally, since each can read every directory with one argument
and rewrite any primer. It is not a store of facts: nothing in it can be
corrected except by overwrite. Teams, shared machines and anyone who keeps
secrets on the command line should not adopt it as it stands, or should leave the shell hook off.

## 12. Open Questions

- Which working directory does each host give the MCP server process, and so
  what does `recall` with no `dir` read under Claude Code's user-scope
  registration, Codex and Gemini?
- Is the shell id's span across directories intended for primers, or should
  `summaries` key on the session row?
- Are `tags` meant to feed `recall` or `search`?
- Will a person-facing command list, edit or delete primers and posts?

## Appendix: File Index

- **Storage/schema:** `src/index.rs` (`ensure_schema`, `refresh`, `relink`,
  `upsert`, `session_key`), `src/model.rs`.
- **Write path:** `src/memory.rs` (`save_summary`), `src/board.rs` (`post`,
  `resolve`, `resolve_scope`), `src/mcp.rs` (`tool_save_summary`,
  `tool_post`, `tool_resolve`).
- **Retrieval path:** `src/memory.rs` (`recall`, `SummaryState`),
  `src/query.rs` (`scope_clause`, `query`, `search`, `fts_search`,
  `find_one`), `src/board.rs` (`read`), `src/transcript.rs`.
- **Capture:** `src/scan/{claude,codex,gemini,opencode,shell}.rs`,
  `src/shellhook.rs`.
- **MCP and agent wrappers:** `src/mcp.rs`, `src/wrappers.rs`,
  `plugin/skills/termem/SKILL.md`, `plugin/.claude-plugin/plugin.json`,
  `.claude-plugin/marketplace.json`, `server.json`.
- **Tests:** `src/memory.rs`, `src/board.rs`, `src/index.rs` test modules,
  `tests/integration.rs`, `tests/mcp.rs`.

### Recorded searches

Run with `git grep` and `git ls-files` from the tree root at the pinned
revision. Each pattern was first run against a term it ought to match.

- `git grep -n -i -E 'DELETE FROM (summaries|board|path_remap)'` — no match; control `git grep -c -E 'DELETE FROM sessions' -- src` — 2 in `src/index.rs`.
- `git grep -n -i -E 'reqwest|hyper|ureq|TcpStream|openai|anthropic' -- src Cargo.toml` — no match; control `git grep -c -i -E 'rusqlite' -- Cargo.toml` — 1.
- `git ls-files | grep -i -E 'security'` — no match, so no SECURITY.md at the root, in `.github` or anywhere; control `git ls-files | grep -c -i -E 'readme'` — 3.
- `git ls-files | grep -i -E '(^|/)(licen[sc]e|copying|notice)'` — no licence file; `git grep -n -i -E '^licen[sc]e *=' -- '*.toml'` — `Cargo.toml:6`.
- `git grep -n -i -E 'redact|secret|scrub' -- src` — no redaction logic; control `git grep -c -i -E 'escape_like' -- src` — matches in three files.
- `git grep -n 'tags' -- src` — the schema, the tool argument and the upsert only (`src/index.rs:107`, `src/mcp.rs:365-382`, `:534`, `src/memory.rs:47-67`); no read.
- `git grep -n -i -E 'summar|board' -- src/main.rs src/tui.rs` — a help string, the relink report and a hint comment; no command reads or changes a primer or post.
- `git grep -n -i -E 'embedding|vector|cosine' -- src` — one doc comment on shell quoting; control `git grep -c -i 'fts5' -- src` — matches.
- `git grep -n -i -E 'approv|pending|review' -- src` — only Codex's approval policy and a preview pane; no review state.
- `git grep -n -i -E 'valid_(from|to|until)|expires|ttl' -- src` — no match; control `git grep -c 'resolved_at' -- src/board.rs` — 9.
- `git grep -n -i 'audit' -- src` — no match.
- `git grep -n -E 'memory::recall|recall\(conn' -- src tests` — the MCP handler and the three calls in one inline test; no other test reaches recall.
- `git grep -n -i -E 'pi\.dev|"pi"' -- src plugin README.md` — the skill's two mentions and the wrapper list in `src/wrappers.rs`; no scanner.

## History

**2026-12-15** — [`850f553c3ce7d16815d002d3bb877c3c454dab8a`](https://github.com/leox255/termem/commit/850f553c3ce7d16815d002d3bb877c3c454dab8a) — first report, at the 0.6.4 release commit dated 24 November 2026, which updates the bundled SQLite. Admitted because agents write primers and board posts that later sessions in the same directory read back through `recall` and `read_board`. Two marks, `scope_enforced` and `negative_eval`, with the shell-id join as the scope mark's limit ([section 9](#9-reliability-safety-and-trust)). Screened before reading: `.claude-plugin/marketplace.json` and `server.json` are auto-run surfaces, and one dependency surface is unpinned. Read with `git grep` and `sed`; nothing installed, built or run.
