---
title: "coding-os"
eyebrow: "A coding-agent kernel whose memory is committed Markdown notes that the harness's own writer fills"
description: "A coding-agent operating system for Claude Code and Codex whose memory is committed one-fact notes behind an index, beside a task board and doc search."
root: ../..
page_kind: system
source_name: "kouroshez/coding-os"
source_url: https://github.com/kouroshez/coding-os
archive_name: "kouroshez--coding-os"
revision: b3cd2c623ab471fae67207b6ea3198aaa66cf393
revision_url: https://github.com/kouroshez/coding-os/commit/b3cd2c623ab471fae67207b6ea3198aaa66cf393
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml and NOTICE; no rider. NOTICE credits the bundled Maven Wrapper, and the vendored humanizer skill carries its own NOTICE naming MIT and CC BY-SA 4.0 sources"
size: "124,988 lines of Python in 605 modules and 14,080 lines of shell under src outside src/templates and test directories; the memory surface is a 46-line rule, two hooks of 48 and 32 lines, memory_lint.py (281) and a 126-line Hub route, beside the doc index (453) and doc search (743)"
activity: "3,428 commits on main from 19 April to 3 December 2026 on 156 distinct days, version 0.4.3; 3,400 under the maintainer's name, 27 by bots and one by another contributor. No commit carries an agent co-author trailer; of 1,139 task files, 649 record a Claude session id"
tests: "477 test files with 5,039 test functions outside src/templates and the golden fixtures; 21 cover the memory lint and 7 the two memory hooks"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "doc RAG, cos_doc_search over docs/ indexed into document_chunks; not the .agents/memory notes | src/core/thinking_os/tests/test_doc_search_metadata_filters.py:28-104, :181-197 | test_default_hides_inactive seeds four chunks matching 'audit log', one of them docs/d.md indexed is_active=0 as a superseded ADR, and asserts the default lexical search omits d while returning docs/a.md; test_include_inactive_surfaces_superseded asserts the forensic flag brings d back. The filter is _build_metadata_filter's is_active clause, applied on both arms (src/core/thinking_os/tools/_docs_retrieval.py:63-64, :120, :266), and the indexer sets is_active=0 from a superseded_by header (src/core/thinking_os/doc_indexer.py:183, :366). Limits: only the lexical arm is exercised, and nothing asserts about the memory notes, which no retriever reads | src/core/thinking_os/tests/test_doc_search_metadata_filters.py, src/core/thinking_os/tests/test_doc_indexer_indexing.py"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One Markdown note per fact under .agents/memory with name, description and metadata.type (user, feedback, project, reference), linked once from MEMORY.md or a one-level index-domain.md. Beside it, two other layers the agent reads back: task files with an appended Work Log, and docs indexed as chunks"
  storage: "Plain files committed with the repository; Claude Code's per-machine memory directory is a symlink onto them. Tasks and doc chunks are indexed into one per-project SQLite file, .coding-os/coding-os.db, with FTS5 and optional sentence-transformers vectors"
  retrieval: "None for the notes: Claude Code loads MEMORY.md itself and a hook hands it to Codex once per session; the agent opens a note a line points at. cos_doc_search runs FTS5 or vector search with metadata pre-filters that hide superseded docs; cos_task_search does the same over tasks"
  write: "coding-os writes no note. Claude Code's auto-memory writer lands in the repository through the symlink, and Codex or any other agent edits the files directly under a prose rule. Work Log lines are appended by a PostToolUse hook or cos_work_log_append, capped at 120 characters"
  update_delete: "Edit or delete the file and commit; git is the only history. The rule says a note that disagrees with code is stale and should be fixed or deleted. No status, no supersession, no tombstone. A superseded_by header hides a doc from search; a deleted task file prunes its row and its edit history"
  scoping: "One store per repository, a physical partition shared by every agent and machine that clones it; no key on a note. Doc search defaults its domain filter to the active task's swimlane, a topic filter rather than an isolation boundary"
  integration: "SessionStart hook ensure-agent-memory-link for Claude Code, UserPromptSubmit hook prime-memory-codex for Codex, the cos memory-lint CLI and make target, a read-only Hub Memory tab, and 61 MCP tools of which none names a memory verb"
  background: "None for the notes. Hooks reindex docs and the task board on edit; the memory lint runs in coding-os's own CI through make docs-lint"
  trust: "None on a note: the lint checks structure, and a project or reference note's metadata.verified date only warns when the file is staged and older than 90 days. Truth is left to a person, in the lint's own words"
  strengths: "Uses the harness's own memory writer and loader instead of a second store, so notes are versioned, reviewable in a pull request and shared by Claude and Codex; a lint whose limits are Claude Code's load limits; status words refused in index lines; superseded docs hidden by default and tested"
  risks: "The first session moves a user's machine-local Claude notes into a committed folder; a cloned repository's notes become the harness memory of whoever opens it; nothing records which writer made a note; schema and hook descriptions from the removed database memory remain, announcing a digest nothing emits"
---

## 1. Executive Summary

coding-os is a Python and shell kernel, the `cos` CLI with an MCP server,
hooks and a local web Hub, that scaffolds Claude Code and Codex projects with
a task board, a code graph and doc search. Its memory is committed Markdown,
one fact per file under `.agents/memory/` behind a `MEMORY.md` index, and
coding-os writes none of it. The notable move is a SessionStart hook that
turns Claude Code's own auto-memory directory into a symlink onto that folder,
so the harness's writer and loader serve a store git versions and every agent
shares. The weakness is that nothing about a note's truth is mechanised: no
status, no retrieval, and a staleness warning only for files being committed.

The design is a retreat. Until 24 October 2026 coding-os ran a SQLite memory
of captured observations and learned patterns with trust tiers, decay, a
digest and fifteen MCP tools
(`docs/tasks/TASK-1074-delete-the-db-backed-agent-memory-tools-hooks-code-hub-page-.md:35`).
Commit
[`a90944be06567a4c7c055b512d838352b3dc136f`](https://github.com/kouroshez/coding-os/commit/a90944be06567a4c7c055b512d838352b3dc136f),
dated that day, deleted it, and migration v55 dropped its tables
(`src/core/thinking_os/_db_migrations_sweeps.py:10-30`). Residue remains: two
tables with no writer, and hook descriptions that still announce a memory
digest. The one mark sits on the doc search layer, which hides a superseded
document by default and has a committed test saying so.

## 2. Mental Model

**A memory is a file, and a file is believed until someone edits it.** The
rule that governs the folder separates four layers and gives each fact one:
code, docs, tasks, and agent memory for *"decisions, failure modes, user
preferences"* that none of the others holds (`src/core/rules/memory.md:11-18`).
It tells the agent to write only what *"a future session cannot recover from
the code, the docs, the board or `git log`"*, and ends with *"Code wins over
memory"*: a note that disagrees with code is stale and should be fixed or
deleted (`:38-42`).

The state machine has three states and no field for any of them. A note is
written, it is indexed by a line in `MEMORY.md` or a one-level sub-index, and
it is loaded with the index at the next session. It stops being believed when a
writer edits or deletes the file. An unindexed note is not loaded, which the
lint treats as an error rather than a state
(`src/core/scripts/memory_lint.py:183-184`). Nothing marks a note as doubted,
superseded or rejected, and the lint's docstring says whether a claim is still
true *"stays a human judgement"* (`:15`).

The doc layer has the one lifecycle in the system. A doc whose header carries
`superseded_by` is indexed with `is_active = 0`, and `cos_doc_search` hides it
unless asked (`src/core/thinking_os/doc_indexer.py:181-183`,
`src/core/thinking_os/tools/_docs_retrieval.py:63-64`). The task layer keeps
progress, not beliefs: a Work Log of one-line entries the next agent inherits
(`src/core/board_os/_mcp_worklog.py:1-5`).

```mermaid
%% caption: coding-os redirects Claude Code's own memory writer into a committed folder and checks only its shape; the one filter on a stale record is in doc search, a different layer
flowchart TD
  cw["Claude Code auto memory<br/>writes a note"]
  cw --> link["ensure-agent-memory-link<br/>harness memory dir<br/>becomes a symlink"]
  link --> store[".agents/memory<br/>one note per fact<br/>MEMORY.md index<br/>committed with the repo"]
  ox["Codex or any agent<br/>edits the files directly"]
  ox --> store
  mig["First session on a machine:<br/>machine-local notes<br/>moved into the repo"]
  mig --> store
  store --> lint{"cos memory-lint<br/>structure only"}
  lint -->|"unindexed, dangling,<br/>status word, over<br/>200 lines or 25 KB"| fail["FAIL in CI"]
  lint -->|"claims"| person["truth left<br/>to a person"]
  store --> load["Next session:<br/>Claude loads the index,<br/>Codex gets it once"]
  load --> open["Agent opens the note<br/>a line points at"]
  open --> fix["Wrong note: edit or<br/>delete the file,<br/>git is the history"]
  fix ~~~ doc
  doc["docs/ header<br/>superseded_by"]
  doc --> idx["Indexed is_active = 0"]
  idx --> search["cos_doc_search<br/>hides it by default"]
```

## 3. Architecture

coding-os is a factory and a runtime. The `cos` CLI scaffolds a project from
YAML and Markdown layers (`src/core/`, `src/adapters/`, `src/templates/`) and
re-renders it on `cos update`. Inside an agent session the runtime is a
FastMCP server (`src/core/thinking_os/server.py`) with 61 `cos_*` tools for
tasks, docs, the code graph, supervision and logs, plus shell hooks registered
in `src/core/hooks/registry.yaml` and per-adapter hooks under
`src/adapters/claude/hooks/` and `src/adapters/codex/hooks/`. The Hub is a
FastAPI and React app on `127.0.0.1:9188`.

Subsystems are modules toggled per project (`src/core/subsystems.yaml`). The
`memory` module owns two hooks, no tools and one rule (`:132-139`); the `lite`
profile disables it with everything else but the kernel (`:38`). `board_os`,
`graph_os`, `thinking_os` and `logging_os` hold the task board, the code graph,
the MCP server with doc search, and the hook log. `src/templates/` holds the
per-stack scaffolds for generated projects and carries no memory code.

State lives in two places. The notes are files in the repository. Tasks, doc
chunks, graph nodes, embeddings and logs share one SQLite file per project,
`.coding-os/coding-os.db`, built by 56 migrations
(`src/core/thinking_os/_db_migrations.py:1947-2349`).

### Deployment and ergonomics

Nothing has to run for the notes to work: they are files the harness reads.
The MCP server, hooks and SQLite file come with `cos init`; embeddings need the
optional `sentence-transformers` extra, and search falls back to FTS5 without
it. No API key is required to store anything. Install is
`uv tool install coding-os` or a `curl … | bash` script; the hooks need Bash 4,
and native Windows is unsupported. The store is human-readable Markdown,
repairable in an editor and diffable in a pull request.

## 4. Essential Implementation Paths

- **Capture.** coding-os has no memory writer. `cos init` seeds an empty
  `MEMORY.md` unless the module is disabled
  (`src/cli/init_command.py:408-413`). On Claude Code, the harness's own
  auto-memory writes notes into `~/.claude/projects/<slug>/memory`, which
  `ensure-agent-memory-link.sh` has made a symlink onto `.agents/memory`
  (`src/adapters/claude/hooks/ensure-agent-memory-link.sh:10-46`). Codex and
  other agents edit the files under the rule (`src/core/rules/memory.md:32-34`).
- **Migration.** On a machine whose harness directory is a real directory, the
  hook moves each file into the repository unless the repository already has
  one of that name, prints that they are now version-controlled, and removes or
  renames the old directory (`ensure-agent-memory-link.sh:32-43`).
- **Context assembly.** Claude Code loads `MEMORY.md` from the linked directory
  itself. `prime-memory-codex.sh` emits the index as `additionalContext` on the
  first prompt of a Codex session and sets a per-panel marker only after the
  payload is encoded (`src/adapters/codex/hooks/prime-memory-codex.sh:17-30`).
- **Check.** `memory_lint.py` resolves every index link and wikilink, refuses a
  note linked twice or never, refuses status words in an index line's rule,
  and fails an index past 200 lines or 25,000 bytes
  (`src/core/scripts/memory_lint.py:42-46`, `:66-84`, `:153-203`). It runs as
  `cos memory-lint` (`src/cli/project_commands.py:46-49`) and inside
  `make docs-lint` in coding-os's own CI (`Makefile:331-332`).
- **Display.** `GET /api/memory` returns the indexes, every note's frontmatter
  and body, and the lint verdict; it is the route's only handler
  (`src/core/web/routes/memory.py:80-126`).
- **Doc search.** `cos_doc_search` (`src/core/thinking_os/_tools_docs.py:17-95`)
  calls `doc_search`, which applies `_build_metadata_filter` to the FTS5 and
  vector arms (`src/core/thinking_os/tools/_docs_retrieval.py:37-67`, `:113-120`,
  `:266`).
- **Task progress.** `capture-work-log.sh` appends a line to the active task's
  Work Log on a Claude Code Write or Edit (`src/core/hooks/capture-work-log.sh:1-9`);
  `cos_work_log_append` does the same on request
  (`src/core/board_os/_mcp_worklog.py:77-129`). On startup the SessionStart
  hook lists in-progress tasks (`src/core/hooks/session-context.sh:232-259`).
- **Tests.** `tests/test_memory_lint.py`, `tests/test_agent_memory_hooks.py`,
  `src/core/thinking_os/tests/test_doc_search_metadata_filters.py`.

## 5. Memory Data Model

```text
.agents/memory/MEMORY.md            "# Memory Index" then "- [Title](slug.md) — rule", one line per note
.agents/memory/index-<domain>.md    one-level sub-index, linked from MEMORY.md
.agents/memory/<slug>.md
  ---
  name, description
  metadata: { type: user | feedback | project | reference, verified: YYYY-MM-DD,
              originSessionId, modified }      # the last two written by Claude Code
  ---
  fact, then **Why:** and **How to apply:**, [[wikilinks]] to other notes
document_chunks(source_path, heading_path, content, domain, layer, ssot, updated_iso, is_active, ...)
tasks(task_id, status, swimlane, file_path, ...) + task_edit_history, task_status_history
```

At the pin the repository's own folder holds 40 notes and one sub-index; 30
are `feedback`, 6 `project` and 4 `reference`, and 29 carry Claude Code's
`originSessionId`, so the harness writer produced most of them. The only
temporal fields are the harness's `modified` and the optional `verified`. No
field names a writer, a source or a status.

Two tables from the removed memory survive with no writer anywhere in the
tree: `memory_audit`, created by migration v7 as an *"append-only audit log"*,
and `session_summaries` (`src/core/thinking_os/_db_migrations.py:290-305`,
`:2043-2053`). v55 dropped `observations` and `learned_patterns` but not these
(`src/core/thinking_os/_db_migrations_sweeps.py:10-21`).

## 6. Retrieval Mechanics

The notes have none. The whole index is loaded at session start, by the
harness for Claude and by a hook for Codex, and the agent opens a note when a
line looks relevant. Ranking is the order of lines in `MEMORY.md`. The rule
tells the agent to reach for the graph and docs first and to treat memory as
*"have I been here before?"* (`src/core/rules/memory.md:20`). Neither the doc
index nor the code graph reads the folder: the graph excludes it by default
(`src/core/graph_os/ingest/base.py:172-174`), and the RAG config lists no such
path (`.coding-os/rag-config.yaml`).

Doc search is the system's retriever. An identifier-shaped query goes to FTS5
first and anything else to vectors first, each falling back to the other
(`src/core/thinking_os/tools/docs.py:159-173`). Metadata pre-filters on
`source_type`, `domain`, `layer`, `updated_iso` and `is_active` narrow the
candidates; `domain` defaults to the active task's swimlane. The vector arm
overfetches from the embedding table and applies the filter at hydration
(`src/core/thinking_os/tools/_docs_retrieval.py:92-120`), so a corpus heavy
with superseded chunks can return fewer hits than asked.

The index size is the token budget. The lint holds it under Claude Code's load
cap, and the Codex dispatcher passes up to about 10,000 tokens of prompt-submit
context in full (`src/adapters/codex/hooks.template.json:176`,
`src/core/schemas/adapter.schema.json:313`).

## 7. Write Mechanics

A note is written synchronously by whichever agent decides to write it, with
the same file tools it uses for code; there is no extraction, deduplication or
model call in coding-os. The rule asks the writer to check for an existing
note and update it, which is prose. A note is visible to Claude Code at its
next session load and to Codex at the next session's first prompt. Nothing
rewrites the folder in the background.

Deletion is a file deletion. The rule's correction is *"fix or delete it"*
(`src/core/rules/memory.md:42`); git keeps the old text, and nothing prevents
an agent from writing the deleted fact again in a later session.

Work Log entries are synchronous appends to the task file, each cut to 120
characters at a word boundary with an ellipsis, then re-synced into SQLite
(`src/core/board_os/_mcp_worklog.py:58-72`, `:126-129`). The cut is visible
in the repository's own task files, where entries end mid-sentence.

### Operational cost

No LLM is called on any memory path. Injection is the whole index once per
session, bounded by the lint at 200 lines or 25 KB; the repository's own index
is 37 lines. For Claude the index sits wherever the harness puts its memory;
for Codex it arrives with the first prompt, after the cached prefix.

## 8. Agent Integration

The agent holds no memory tool. None of the 61 registered `cos_*` tools reads
or writes a note, and the rule says so (`src/core/rules/memory.md:7`). The
agent's whole affordance is its file tools and the index in context.

Integration is per adapter. Claude Code gets the symlink on `startup` and
`resume` (`src/core/hooks/registry.yaml:1268-1287`); Codex gets the index from
a UserPromptSubmit hook once per panel (`:1289-1303`); any other agent is told
to read `MEMORY.md` at the start of a task. The `/retro` command reads the
index and proposes turning a note whose rule keeps being broken into a hook,
rule or gate, applying *"NOTHING without explicit user approval"*
(`src/core/commands/retro.md:7`).

Adapting this to another agent is a matter of finding where that agent keeps
its own memory and linking it, or of delivering the index in a prompt hook.

## 9. Reliability, Safety, and Trust

**The first session moves private notes into a shared folder.** When Claude
Code's memory directory for the repository's path already holds notes, the hook
moves them into `.agents/memory` and prints that they are *"now
version-controlled; review before committing"*
(`src/adapters/claude/hooks/ensure-agent-memory-link.sh:32-43`). Those notes
include `user` memories, which the rule's own taxonomy reserves for
preferences. The rule says never to record personal data
(`src/core/rules/memory.md:42`), and nothing checks a moved note for it.

**A clone's notes become the harness memory of whoever opens it.** The link
points the reader's Claude Code memory at the checkout's committed notes, so
notes written by any contributor load into every session, and the reader's own
harness writes land in a folder they may push. That is the design's purpose,
sharing memory through git, and it makes a pull request that edits
`MEMORY.md` an edit to every collaborator's standing context.

**Nothing records who wrote a note.** The `originSessionId` Claude Code adds
is a session, not a person or an agent, and Codex writes none. Concurrent
agents editing `MEMORY.md` meet in a git merge.

**Residue from the removed memory misleads the operator.** The registry still
describes `session-end` as writing *"per-turn summary + memory enrichment;
idempotent UPSERT on session_summaries"* and shows *"Writing turn summary +
enrichment to memory..."* at every Stop, while the script writes nothing to
the database and its recap helper only counts dispatches
(`src/core/hooks/registry.yaml:725-741`, `src/core/hooks/session-end.sh:81-88`,
`src/core/hooks/_helpers/session_recap.py:41-43`). `session-context` announces
a *"memory digest"* (`registry.yaml:710-720`) and emits none.

**Marks withheld.** `trust_state` came closest twice. The doc chunks'
`is_active` filters on every read, but it has two values derived from a header
at index time, active and superseded, which is a supersession marker and not
an epistemic status. A note's `verified` date only produces a warning, and
only for a staged file (`src/core/scripts/memory_lint.py:238-243`), so the
repository's seven undated project and reference notes lint clean.
`audit_log`: `task_edit_history` records actor-attributed field edits on tasks
(`src/core/board_os/_mcp_edit.py:33-55`), but tasks are a work tracker, and a
pruned task file deletes its history through triggers
(`src/core/board_os/sync.py:286-293`,
`src/core/thinking_os/_db_migrations.py:1741-1756`). `memory_audit` has no
producer. `scope_enforced`: each repository is a physical partition, and the
swimlane `domain` default is a topic filter. `human_review`: a person can
review a note in a pull request, which is editing after the write.

## 10. Tests, Evals, and Benchmarks

The memory tooling is tested as tooling. `tests/test_memory_lint.py` has 21
cases covering the byte cap, one-level sub-indexes, a note linked twice, a
dangling line, status words in the rule but not the title, and the `verified`
window. `tests/test_agent_memory_hooks.py` has 7, including that the link
follows Claude Code's slug rule for paths with dots, that migration does not
overwrite the repository's copy, and that the Codex prime retries after a
failed encode.

The negative assertion is on doc search. A fixture seeds four chunks matching
"audit log", one an ADR indexed inactive; the default search must omit it and
return an active one, and `include_inactive=True` must return it
(`src/core/thinking_os/tests/test_doc_search_metadata_filters.py:28-104`,
`:181-197`). A separate test confirms a `superseded_by` header indexes inactive
(`src/core/thinking_os/tests/test_doc_indexer_indexing.py:172-203`). Only the
lexical arm is exercised.

No memory benchmark is committed. The benchmarks under
`src/core/graph_os/bench/` and `tests/bench/` measure the code graph's token
cost and hot-path latency. No paper is cited for the memory design. I ran
nothing; the counts above are from reading the files.

## 11. For Your Own Build

### Steal

- **Redirect the harness's own memory writer instead of adding a store.**
  A symlink from the agent's memory directory to a committed folder gives
  versioning, review and sharing with no new writer, loader or format.
- **Lint the index against the loader's real limits.** Fail at the line and
  byte cap the harness truncates at, so the newest notes are not silently
  dropped.
- **Refuse status words in an index line.** A one-line rule that says
  "blocked" or "done" goes stale; point at the task that owns the status.
- **Set a delivery marker only after the payload is encoded,** so a failed
  hook retries on the next prompt instead of never delivering.
- **Index a superseded document inactive from its own header,** and test the
  default search against a fixture where the superseded one matches.

### Avoid

- **Migrating machine-local notes into a committed folder** without a check
  for personal data or a review step before the first commit.
- **A freshness date that warns only when the file is staged.** A note that is
  never edited never gets the warning.
- **Leaving hook descriptions and status lines for a deleted subsystem.** The
  operator reads them as what is happening.

### Fit

This suits a team or a single developer who already lives in pull requests and
wants Claude Code and Codex to share a small set of hand-curated lessons per
repository. The memory costs nothing to run and almost nothing to adopt: the
module is four files. It is not a memory system for facts that change, for
recall over hundreds of notes, or for anyone who cannot have personal
preferences end up in a repository. The rest of coding-os is a large workflow
kernel with its own hooks and gates; adopting it for the memory alone would be
carrying a great deal for one symlink.

## 12. Open Questions

- Will the `memory_audit` and `session_summaries` tables, and the registry
  text that still describes a digest and an UPSERT, be removed in a later
  migration?
- Should the link hook scan moved `user` notes, or ask, before they enter a
  version-controlled folder?
- Is a second writer of the same fact meant to be caught anywhere other than
  pull-request review?
- Two repository paths that Claude Code maps to the same project slug would
  share one harness directory; the hook re-points it at each session start.
  Is that case seen in practice?

## Appendix: File Index

- **Memory rule and module:** `src/core/rules/memory.md`,
  `src/core/subsystems.yaml`, `src/cli/init_command.py`.
- **Adapter hooks:** `src/adapters/claude/hooks/ensure-agent-memory-link.sh`,
  `src/adapters/codex/hooks/prime-memory-codex.sh`,
  `src/adapters/codex/hooks.template.json`, `src/core/hooks/registry.yaml`.
- **Lint and display:** `src/core/scripts/memory_lint.py`,
  `src/cli/project_commands.py`, `src/core/web/routes/memory.py`, `Makefile`.
- **Doc search:** `src/core/thinking_os/_tools_docs.py`,
  `src/core/thinking_os/tools/docs.py`,
  `src/core/thinking_os/tools/_docs_retrieval.py`,
  `src/core/thinking_os/doc_indexer.py`, `.coding-os/rag-config.yaml`.
- **Task board:** `src/core/board_os/_mcp_worklog.py`,
  `src/core/board_os/_mcp_edit.py`, `src/core/board_os/sync.py`,
  `src/core/hooks/capture-work-log.sh`, `src/core/hooks/session-context.sh`.
- **Removed memory residue:** `src/core/thinking_os/_db_migrations.py`,
  `src/core/thinking_os/_db_migrations_sweeps.py`,
  `src/core/hooks/session-end.sh`, `src/core/hooks/_helpers/session_recap.py`.
- **Tests:** `tests/test_memory_lint.py`, `tests/test_agent_memory_hooks.py`,
  `src/core/thinking_os/tests/test_doc_search_metadata_filters.py`,
  `src/core/thinking_os/tests/test_doc_indexer_indexing.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'name="cos_(memory|search|learn|recall|remember|digest)' -- src` — no match; control `git grep -c 'name="cos_doc_search"' -- src` — `_tools_docs.py:1`.
- `git grep -n -E 'INSERT (OR [A-Z]+ )?INTO (memory_audit|session_summaries)'` — no match anywhere in the tree; control `git grep -c -E 'INSERT INTO task_edit_history' -- src` — `_mcp_edit.py:1`.
- `git grep -n 'agents/memory' -- .coding-os/rag-config.yaml src/templates/_base/scaffold/.coding-os/rag-config.yaml` — no match; control `git grep -c 'docs/engineering/' -- .coding-os/rag-config.yaml` — 1.
- `git ls-files | grep -i -E 'bench' | grep -v -E '^docs/tasks/'` — the graph_os bench package, `tests/bench/test_micro.py`, `tests/bench/test_token_cost.py`, `src/scripts/bench_sdk_dispatcher.py` and the graph bench doc; none measures memory.
- `grep -n '@router\.' src/core/web/routes/memory.py` — one handler, `@router.get("/api/memory")`.
- `git grep -n -i -E 'tombstone' -- src ':!src/templates'` — two graph_os test comments stating graph symbols are hard-deleted; control `git grep -c -i 'superseded' -- src/core/thinking_os/doc_indexer.py` — 4.
- `git log --format=%B | grep -c -i -E 'co-authored-by: *(claude|codex|.*anthropic|.*openai)'` — 0; control `git log --format=%B | grep -c -i -E 'co-authored-by: *dependabot'` — 25.
- `git grep -h -o -E '^agent_session: [a-z-]*' -- docs/tasks` — 649 `ses-claude`, 481 `ses-system`, one `ses-codex`, six `null`.

## History

**2026-12-15** — [`b3cd2c623ab471fae67207b6ea3198aaa66cf393`](https://github.com/kouroshez/coding-os/commit/b3cd2c623ab471fae67207b6ea3198aaa66cf393) — first report, at the commit closing TASK-1146, dated 3 December 2026, version 0.4.3. One mark, `negative_eval`, on doc search rather than on the memory notes ([section 10](#10-tests-evals-and-benchmarks)); `trust_state` and `audit_log` withheld as near-misses ([section 9](#9-reliability-safety-and-trust)). Screened before reading: build-time execution in the Makefile, `src/cli/setup.py`, four `conftest.py` files and a template `package.json`; nothing executed. Read with `git grep`, `sed` and `git log`; nothing installed, built or run.
