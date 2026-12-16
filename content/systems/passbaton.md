---
title: "passbaton"
eyebrow: "Lifecycle hooks that hand a coding agent's state across sessions and compactions, quoting the repository's own hand-off files before the database"
description: "A hook-driven session handover for Claude Code, Codex and Gemini CLI: one local SQLite per workspace, repo files quoted first, no model on capture."
root: ../..
page_kind: system
source_name: "leesgit/passbaton"
source_url: https://github.com/leesgit/passbaton
archive_name: "leesgit--passbaton"
revision: fc317ea930a33ce1c869f77f06d0c2b050ad59a3
revision_url: https://github.com/leesgit/passbaton/commit/fc317ea930a33ce1c869f77f06d0c2b050ad59a3
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with package.json; no rider"
size: "19,708 lines of TypeScript under src; 7,191 of them (src/tools, src/tools-v2, src/db/database.ts and four utils) are imported by no shipped entry point. The live memory is src/index.ts (2,616 lines) and five hooks (4,638)"
activity: "191 commits by one author from 26 January to 7 November 2026; version 2.10.0; renamed from claude-session-continuity-mcp at 2.0.0"
tests: "685 vitest it and test calls in 63 files; the e2e files spawn the built hooks and throw in CI when dist/ is missing; a Linux CI job mutates one routing boundary and expects red"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "hook injection reads (SessionStart and the per-prompt past-work lookup) | src/hooks/session-start.ts:580-597, :451-462, :512-518, src/hooks/user-prompt-submit.ts:302-395, :616-660 | every row carries project; the hooks derive project from the hook payload's cwd (apps/{name} or the nearest package.json name) and put project = ? in the WHERE before ORDER BY and LIMIT on sessions, memories, solutions and directives. Past-work refuses rows whose project is NULL or empty and searches nothing when the project is unknown. Limits: SessionStart admits project-less memories of type reference or preference; the keyword trigger path admits any project-less memory of importance 5 or more (user-prompt-submit.ts:245); and the MCP tools take project as an optional argument, so memory_search without one reads every project in the workspace database | tests/past-work-isolation-2.8.e2e.test.ts:127-169"
  negative_eval: "UserPromptSubmit past-work injection, on the built hook | tests/past-work-isolation-2.8.e2e.test.ts:107-169 | each negative case seeds only one ineligible bundle (another project's rows with the same wording, newer and ranked higher; an importance-9 unverified fragment; project-less rows) beside eligible rows of the current project, and asserts both that the ineligible text is absent from the past-context block and that the eligible session, memory and solution are present; a further case asks from the other project and asserts the first project's rows stay out. continuity-2.6.e2e.test.ts:332-374 does the same for SessionStart's Key Memories | tests/past-work-isolation-2.8.e2e.test.ts:127-169"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Several row kinds in one SQLite file: a session row per Stop with a rule-picked summary and its provenance, a per-project State row, typed memories (observation, decision, learning, error, pattern), error-to-fix solutions, user directives lifted from short human prompts, tasks, hot paths, and a per-session compaction handover. Declared repository files are quoted, not stored"
  storage: "WORKSPACE_ROOT/.claude/sessions.db via better-sqlite3 in WAL mode, shared by the MCP server and the hooks of all three hosts; FTS5 over memories; 384-dimension multilingual-e5-small vectors in embeddings_v4, computed locally by the MCP server only"
  retrieval: "Hooks: SQL filtered by project, then importance and type, ranked by importance times an exponential age decay times log access count; FTS5 with an IDF gate and a bm25 threshold on prompt keywords. MCP: FTS5 bm25 with LIKE fallback, opt-in cosine over the 100 highest-importance rows, and graph traversal over typed edges"
  write: "Stop hook parses the transcript by rule with no model: summary ladder, feat/fix commits as learning memories, a decision regex whose hits are stored as unverified observations, error-to-fix pairs behind a noise gate. UserPromptSubmit stores directives from short human lines. The agent writes through memory_store, session_end, task and graph tools"
  update_delete: "No MCP verb deletes or edits a memory. SessionStart deletes legacy auto-tracked rows after 3 days and auto-compact rows after 14, and quarantines legacy regex decisions in place. Directives expire after 90 days and are capped at 20 per project"
  scoping: "One database per workspace root (WORKSPACE_ROOT, apps/, an existing sessions.db, or the git root, stopping at the home directory). Inside it, project from cwd on every hook read; the MCP tools take project as an optional argument"
  integration: "Five lifecycle hooks registered by an installer for Claude Code, Codex CLI and Gemini CLI; a 26-tool MCP stdio server with a read-only mode that opens SQLite readonly; two CLIs, passbaton-card and passbaton-search, that never open the database"
  background: "None scheduled. Cleanup and quarantine run inside SessionStart; embeddings are computed lazily by the MCP server"
  trust: "Repository files declared as sources are quoted first with line range and sha1, and the database State is labelled may be stale beneath them. Regex decisions carry an unverified tag that keeps them out of injection; no product path removes it. Directives are re-extracted from their saved context at every injection"
  strengths: "Repository hand-off files outrank the database and an unreadable one is shown as NOT READ; filters placed before LIMIT with populated negative tests and positive controls; a directive gate that re-checks old rows under current rules; a read-only mode enforced by SQLite rather than by tool filtering; decisions and measurements written beside the code"
  risks: "A third of src is an older tool set no entry point loads, including the only memory delete; memory_store writes straight into what SessionStart injects while the regex path is quarantined; the same regex fragments merge untagged into architecture_decisions; no correction verb; any short human line with never, always or must becomes a high-priority directive"
---

## 1. Executive Summary

passbaton is a set of lifecycle hooks and an MCP server that carry a coding
agent's working state across sessions and compactions for Claude Code, Codex CLI
and Gemini CLI. All three write one SQLite file per workspace. Nothing on the
capture path calls a model. The notable part is what it distrusts: its own
summaries rank below the repository's hand-off files, which it quotes verbatim
with a line range and a hash. Its own regex-extracted "decisions" are held out
of injection after the author measured them. The weak part is that the
discipline covers the hooks and stops at the MCP surface. An agent's
`memory_store` lands directly in what the next session is told. No tool
corrects or deletes a memory. A third of `src` is an older tool layer that
nothing loads.

**Licence.** MIT, in `LICENSE` and `package.json` alike, with no rider. The
tree honours the grant: sources, tests, CI and the benchmark scorecard are
committed. Most code comments are in Korean, and they carry the design record:
dated measurements on the author's own workspaces and the defect each branch
answers.

## 2. Mental Model

Nothing here is a belief about the world. A memory is a record of what an agent
session did, a rule lifted from what a person typed, or a note an agent chose
to store. Most kinds carry no status at all.

**A session row** is written by the Stop hook every turn. Its `last_work` is
picked by a ladder from commit messages, the assistant's explicit status line,
or a fallback. The branch that produced it is stored beside it as
`summary_source` and `summary_basis` (`src/db/migrate.ts:41-50`). The
per-project State row, `active_context.current_state`, is overwritten only when
this turn wrote or committed files (`src/hooks/session-end.ts:1480-1505`).

**A memory row** is typed and scored by importance. The hooks write two kinds.
`feat`/`fix` commits become `learning` at importance 6. Sentences matching a
decision regex over the last ten assistant messages become `observation` at
importance 2, tagged `unverified` (`src/hooks/session-end.ts:372-377`,
`:489-502`, `:1632-1650`). The comment at `:1632-1636` records why: on one
workspace all 146 such "decisions" were fragments and none was ever read. The
agent writes any type and importance it likes through `memory_store`.

**A directive** is lifted from a short human prompt containing `never`,
`always`, `must`, their Korean equivalents, `rule:`, `important:` or an explicit
`#remember`. A prompt that opens with a harness envelope is skipped
(`src/utils/directive.ts:32-51`, `:94-103`). The stored row keeps the context
it came from. Each injection re-runs the current extractor on that context, so
a rule tightened later applies to old rows without rewriting them
(`:198-209`).

**A declared repository file** is not stored at all. The project lists
`HANDOFF.md`, a plan block or a stop file in `.claude/passbaton.config.json`,
and SessionStart re-reads them every time. It quotes them first and relabels
the database State *"may be stale — the resume card above wins"*
(`src/utils/resume-card.ts:1-19`, `src/hooks/session-start.ts:292-297`).

The only status that withholds a memory is the `unverified` tag. It is a
write-time genre: the regex writer sets it, the injection reads exclude it, and
no product path removes it. The README's promotion procedure is hand-editing
the row, and the one place the tree performs it is a test running raw SQL
(`tests/continuity-2.6.e2e.test.ts:684-690`). A memory stops being acted on when
it is deleted by age (legacy noise tags only), falls below the injection
filter, or never.

```mermaid
%% caption: The hooks capture by rule and hold regex decisions out of injection, while the agent's memory_store and the untagged architecture_decisions copy bypass that gate; declared repo files are quoted ahead of everything
flowchart TD
  turn["Stop hook: transcript<br/>read by rule, no model"]
  turn --> sess["sessions row; State<br/>only if this turn<br/>wrote files"]
  turn --> rx["Decision regex over<br/>last 10 assistant texts"]
  rx --> unv["memories: observation,<br/>importance 2,<br/>tag unverified"]
  rx --> arch["project_context.<br/>architecture_decisions,<br/>no tag"]
  unv --> held["Held out of injection;<br/>only raw SQL<br/>promotes it"]
  held ~~~ hum
  hum["Short human line with<br/>never, always, must"]
  hum --> dir["user_directives:<br/>90-day TTL, cap 20"]
  dir ~~~ agent
  agent["MCP memory_store:<br/>agent picks type,<br/>importance, project"]
  agent --> mem["memories row,<br/>no tag"]
  mem ~~~ card
  card["Resume card: declared<br/>repo files re-read,<br/>line range and sha1"]
  card --> start["SessionStart output:<br/>card first, DB State<br/>labelled may be stale"]
  sess --> start
  mem -->|"project = cwd's,<br/>importance 3+"| start
  dir -->|"re-extracted from<br/>saved context"| start
  arch --> mcp["MCP session_start,<br/>compact false:<br/>returned as decisions"]
```

## 3. Architecture

The package ships nine `passbaton` binaries, plus seven v1 aliases, from one
TypeScript build (`package.json` `bin`). `dist/index.js` is the MCP stdio server and also the `install`,
`status` and `config` CLI. Five hook binaries handle SessionStart,
UserPromptSubmit, PostToolUse, PreCompact and Stop. `passbaton-card` and
`passbaton-search` are side-effect-free CLIs that never open the database. The
installer registers the hooks in `~/.claude/settings.json`,
`~/.codex/hooks.json` and `~/.gemini/settings.json` where those directories
exist, and marks each host with an argument rather than trusting the transcript
path (`README.md:394-425`).

**One database per workspace root.** `resolveWorkspaceRoot` takes
`WORKSPACE_ROOT`, else the nearest monorepo with `apps/`, else an existing
`.claude/sessions.db`, else the git root, stopping at both the `HOME` directory
and the account's real profile (`src/utils/workspace.ts:167-190`, `:44-54`).
The server, the hooks and the config CLI share it since 2.9. The comment at
`src/index.ts:99-102` records the defect before that: server and hooks opened
different databases for one session.

**Schema is defined in four places and migrated in one.** The MCP server
creates its tables (`src/index.ts:144-301`), the hooks create a subset, and
`migrateSchema` adds late columns by reading `PRAGMA table_info` instead of
catching ALTER errors (`src/db/migrate.ts:1-19`, `:181-217`). The header
explains the arrangement: a column added to one schema string had no effect on
the others.

**An unreached layer.** `src/tools/` (v4), `src/tools-v2/`,
`src/db/database.ts` and the utils only they import, 7,191 lines, are compiled
and shipped in `dist/` and imported by no binary. That layer holds a
`memory_delete` handler, a feedback tool and a daily `VACUUM INTO` backup into
`~/.claude/backups`. The 26 tools an agent sees are the ones in `src/index.ts`
(`:513-881`).

### Deployment and ergonomics

Nothing has to run but Node 22 or newer and the host CLI. Storage is a local
file and needs no key. The MCP server downloads `Xenova/multilingual-e5-small`
into `~/.cache/transformers` on first use for semantic search; the hooks never
load it. Install is `npm i -g passbaton`, whose postinstall registers the hooks.
The store is SQLite and repairable with any client, which is also the
documented way to correct a memory. `PASSBATON_READONLY=1` exposes only the
read tools and opens the file with SQLite's `readonly` flag, so a missed write
path fails instead of writing (`src/index.ts:121-141`, `:2507-2513`).

## 4. Essential Implementation Paths

- **Capture (Stop).** `src/hooks/session-end.ts` `main` takes a per-key stop
  lock (`:680`, `src/utils/stop-lock.ts:92`). It parses the transcript per host
  (Codex and Gemini lines normalised, `:395-399`) and picks the summary
  (`pickSummary`, `:722`, `:1225`). It inserts the session row with an atomic
  `INSERT ... WHERE NOT EXISTS` inside one transaction (`:1338-1402`). It then
  writes State only on evidence of work (`:1480-1505`), solutions behind a
  noise gate (`:1517-1593`), decisions and commits as memories (`:1620-1650`),
  and merges decisions into `project_context` (`:1597-1617`).
- **Capture (prompt).** `src/hooks/user-prompt-submit.ts`
  `extractAndSaveDirectives` upserts directives, prunes those older than 90
  days and keeps 20 per project (`:444-500`). `markTurnStart` records the turn
  boundary the Stop hook uses to tell this turn's file writes from earlier ones
  (`:39-92`).
- **Capture (tools).** `src/hooks/post-tool-use.ts` records Edit/Write paths in
  `hot_paths` and `session_files`, halving counts older than seven days
  (`:220-240`, `:285-299`).
- **Compaction.** `src/hooks/pre-compact.ts` stores the last human request per
  session with the last transcript uuid it saw (`:154-190`). SessionStart with
  `source=compact` shows it only if no conversation follows that uuid
  (`src/utils/compact-id.ts:86`), so a row from an earlier compaction is never
  presented as current.
- **Injection (start).** `src/hooks/session-start.ts` `loadContext` (`:194`)
  builds the resume card, the State line (`selectState`, `:136`), three recent
  sessions with loop runs filtered before `LIMIT` (`:451-462`), revalidated
  directives (`:512-522`), tasks, five Key Memories (`:580-630`), a red-build
  warning and hot files, all under a 2,000-token estimate (`:109`).
- **Injection (prompt).** The same hook file answers "last time …" prompts with
  `searchPastWork` (`:302-395`). Other prompts with two or more rare keywords go
  to `searchTriggeredMemories`, FTS5 with a bm25 cut at -2 (`:225-265`).
- **MCP.** `handleTool` in `src/index.ts:885`: `memory_store` (`:1708`),
  `memory_search` (`:1759`), `memory_get` (`:1912`), `memory_related` (`:1950`),
  `graph_connect` and `graph_explore` (`:2124`, `:2151`), `session_start` and
  `session_end` (`:889`, `:1017`). Three MCP prompts assemble context for hosts
  that use them (`:2325`, `:2437`, `:2470`).
- **Tests.** `tests/*.test.ts`, run by vitest with `pool: 'forks'` because the
  native addon crashed worker threads at exit (`vitest.config.ts:8-15`).

## 5. Memory Data Model

`memories` holds `content`, `memory_type`, `tags` (a JSON array as text),
`project` (nullable), `importance` 1-10, `created_at`, `accessed_at`,
`access_count` and `metadata` (`src/index.ts:210-221`). FTS5 mirrors content and
tags by trigger (`:228-247`). `memory_relations` holds typed directed edges,
`contradicts` among them, with no foreign key (`:251-259`). `embeddings_v4` is
keyed on `(entity_type, entity_id)` for memories, sessions and solutions, also
without a foreign key (`:266-275`).

`sessions` is one row per Stop, not per session, carrying the host's
`session_id` and `prompt_id`, the human `user_intent`, file evidence split by
how it was observed, `run_origin`, `routed_from` and the summary provenance
columns (`src/db/migrate.ts:27-55`). `active_context` is one row per project
and every writer updates only the columns it has (`src/utils/active-context.ts:30`).
`compact_handover`, `session_turns`, `session_roots` and `session_route` are
per-session working tables pruned after two to fourteen days.

Scope is `project`, a string derived from the hook's `cwd` or passed to an MCP
tool. Provenance is strongest on session rows and absent on memories:
`metadata` is written only by the quarantine. Time is `created_at` alone; there
is no validity interval. The `contradicts` edge is never read as a filter.

## 6. Retrieval Mechanics

**SessionStart is filter, then score.** Key Memories select the current
project's rows, plus project-less rows of type `reference` or `preference`, at
importance 3 or more, excluding `unverified` and unquarantined auto-extracted
decisions, then take 30 by importance (`src/hooks/session-start.ts:580-597`).
Each is scored `importance × exp(-rate × age days) × log2(access_count + 2)`,
with a per-type rate from 0.0001 for references to 0.01 for errors, and the top
five are shown at 80 characters (`:599-630`).

**The prompt paths differ from each other.** Past-work reuses SessionStart's
eligibility minus the project-less allowance, filters in the WHERE clause
before LIMIT, and returns nothing when the project is unknown
(`src/hooks/user-prompt-submit.ts:282-300`, `:302-395`). The keyword trigger
admits `project = ? OR project IS NULL` at importance 5 or more and filters
only the `auto-tracked` tag (`:244-257`). An auto-extracted fragment is
importance 2, so the threshold keeps it out. A project-less `learning` that
SessionStart would withhold can still reach the prompt.

**The MCP search is wider and agent-steered.** `memory_search` runs FTS5 with
bm25 and falls back to LIKE (`src/index.ts:1797-1876`). It reads no tag except
the requested ones, so `unverified` rows are returned; the comment at
`src/hooks/session-start.ts:78-79` makes that deliberate. With
`semantic: true` it scores only the 100 highest-importance rows by cosine and
drops anything at 0.3 or below (`src/index.ts:1774-1795`). A low-importance
memory outside that window is unreachable by meaning however close it is.
Only `memory_store` and `solution_record` compute an embedding
(`src/index.ts:1741`, `:1465`). The hooks' commit learnings and solutions have
none, so the vector arm never returns them.

The `pattern` type that `memory_store` advertises is in no injection filter's
type list (`src/hooks/session-start.ts:586`,
`src/hooks/user-prompt-submit.ts:294`). It is reachable through
`memory_search` and the keyword trigger only. The project-less types that
SessionStart admits, `reference` and `preference`, are not in `memory_store`'s
schema enum (`src/index.ts:771`), although the handler stores whatever
string arrives.

## 7. Write Mechanics

Every hook write is synchronous and local, with no model and no network. The
Stop hook's cost is one streamed transcript read and a handful of statements
in one transaction. A new memory is retrievable by the next SessionStart or
prompt. Embeddings are computed by the MCP server only: asynchronously after
`memory_store` with two retries (`src/index.ts:365-383`), and lazily for
sessions at search time (`:1150-1166`). The Stop hook's placeholder for
pre-computing them is an empty block (`src/hooks/session-end.ts:1654-1665`).

Deduplication is exact text per project for memories and solutions, and a
ten-second window or the host's turn id for sessions (`:1366-1402`). No pass
rewrites the whole store. SessionStart's cleanup touches legacy noise tags
whose writer was removed in 1.10 (`src/hooks/post-tool-use.ts:311`), and the
quarantine converts each legacy row once, keeping its original type and
importance in `metadata.quarantine` (`src/hooks/session-start.ts:68-106`).

The asymmetry is in who gets gated. The hook's regex output is demoted and
withheld. The agent's own `memory_store` inserts the row as given, untagged,
at the importance it chose (`src/index.ts:1725-1736`). With a project and
importance 3 or more, it is in the next session's Key Memories. The regex
fragments also merge untagged, up to 20, into
`project_context.architecture_decisions` (`src/hooks/session-end.ts:1597-1617`).
`session_start` returns that list as `architectureDecisions` when the agent
passes `compact: false` (`src/index.ts:990-995`).

Directive capture is broad by construction. A line pattern stores the whole
line of any human prompt under 300 characters containing `never`, `always` or
`must` as a high-priority directive (`src/utils/directive.ts:94-103`,
`:142-186`). The sentence rules reject questions, fragments and markup, not
statements of fact. "The build must have failed" passes them. The injection
side re-runs the same rules, so it agrees rather than corrects.

## 8. Agent Integration

Context arrives without a call. SessionStart prints the resume card, State,
recent sessions, directives, tasks, Key Memories, warnings and hot files. On
Codex and Gemini everything goes out as a single JSON object, because a second
object makes the host drop both (`src/hooks/user-prompt-submit.ts:607-609`).
UserPromptSubmit adds a past-context or triggered-context block when the prompt
calls for one. PreCompact stores the handover and SessionStart(`compact`)
re-presents the last human request as *"a request, not a result"*.

The agent has 26 MCP tools: session, project, task, solution, verify, memory
and graph groups (`src/index.ts:513-881`). It can store, search, link and read
memories, and write a session summary that overwrites State without the Stop
hook's evidence check (`src/index.ts:1017-1075`). It cannot delete or edit a
memory, and neither can a person except through SQLite. The read-only mode is
the supported way to give a second agent the same ledger: the tool list is
filtered, `readOnlyHint` is set, and SQLite itself refuses writes.

Routing lets a session opened at a monorepo root select a sub-project with a
declared slash command at the start of the prompt. The selection is
per-session, and its card is re-sent only when it changes (`README.md:236-300`).

## 9. Reliability, Safety, and Trust

**Repository files outrank the database.** This is the design's central trust
decision, and it is enforced in output order and wording rather than in a
field. A source that cannot be read is shown as `NOT READ`. The real path must
stay inside the project, only text extensions are read, and names that usually
hold secrets are refused even when declared (`src/utils/resume-card.ts:13-19`,
`:210-212`). `passbaton-card` writes an immutable snapshot whose metadata says
`claims: card-file-created-only`: proof of what the card held, not that anyone
read it (`README.md:187-215`).

**Scope.** Hook reads apply `project = ?` before ranking, with populated tests
(section 10). The boundary has three openings. Project-less memories of two
types reach every project's SessionStart. Any project-less memory at importance
5 or more can reach the keyword trigger. The MCP tools take a project argument
the agent supplies or omits. Project names come from directory or
`package.json` names, so two sub-packages sharing a `name` share a project.

**Trust state — withheld.** `unverified` excludes a row from all three hook
read paths, but it is fixed at write time. No reachable code removes it, and
the MCP search returns it unlabelled. It has the shape of
[`mentedb`](../mentedb/)'s ghost-memory tag: set by one writer and read as a
filter, with no transition, it is a genre. The quarantine's preserved
`from_type` and `from_importance` are a promotion design with no promoter.

**Tombstone — withheld.** Nothing records a rejected value. A deleted directive
or memory is re-captured the next time the same words appear. The decision
index the README recommends keeps an *Excluded* table in the user's
repository, and passbaton reads only the block the project names; it does not
enforce the exclusion (`README.md:332-359`).

**Audit log — withheld.** The injection ledger records every fragment a hook
emitted, its source ids, bytes, offset and hash, measured on the body actually
printed (`src/utils/inject-ledger.ts:1-25`). That is the retrieval half of the
[append-only memory audit](../../patterns/append-only-memory-audit/), it is off
by default, and the log rotates at 5 MB with one generation kept
(`src/utils/hook-trace.ts:46`, `:61`). No record of memory mutations exists.

**Human review — withheld.** Directives come only from human-typed prompts,
and harness envelopes are refused, which is a source check, not a review.
Nothing waits for a person.

**Deletion.** The only memory deletes are the two legacy-tag sweeps in
SessionStart. Nothing removes a memory a person wants gone, and the backup and
restore code is in the unreached layer.

## 10. Tests, Evals, and Benchmarks

I ran nothing. The suite is 685 vitest `it` and `test` calls in 63 files. The e2e files spawn
the built hook binaries against temporary workspaces, and they skip locally
without `dist/` but throw under `CI` (`tests/past-work-isolation-2.8.e2e.test.ts:21-22`).
CI builds before testing on three operating systems and two Node versions, then
packs the tarball and installs it into a temporary prefix
(`.github/workflows/ci.yml:29-60`).

**The negative cases are built to fail.**
`tests/past-work-isolation-2.8.e2e.test.ts` seeds one ineligible bundle at a
time, newer and ranked higher than the eligible rows, so a filter applied after
LIMIT would leak. Each case asserts the ineligible text absent and the eligible
session, memory and solution present (`:46-51`, `:117-143`). The header states
the reason for the positive control: an implementation that outputs nothing
must go red (`:8`). `continuity-2.6.e2e.test.ts:332-374` checks SessionStart the
same way, with a NULL-tags human decision as the counter-case to a
`NOT LIKE` on NULL.

**Mutation in CI.** `scripts/mutation-boundary.mjs` swaps the routing
containment check for the earlier lower-cased `startsWith`, expects the
boundary test red, restores it and expects green, on Linux only.

**Benchmark.** `tests/continuity-bench/` holds a scorecard comparing 1.13.2 with
1.15.0 on seven synthetic transcripts, re-verified by SELECT against two bench
databases. It measures capture quality (summary pollution, solution noise),
not recall. No paper is cited in the tree.

Missing: a test that an agent-written memory is subject to any gate, a test of
the MCP `memory_search` scope, and any test of the semantic path's
100-row window.

## 11. For Your Own Build

### Steal

- **Quote the hand-off file, do not summarise it.** Re-read declared files at
  every start, show line range and hash, print `NOT READ` for a failure, and
  label your own summary as subordinate.
- **Put the eligibility predicate in the WHERE, before LIMIT,** and test it with
  ineligible rows that are newer and better ranked, plus a positive control.
- **Re-check stored rows under current rules at read time.** Keep the source
  context with each extracted directive and re-run the extractor on it, so a
  tightened rule cleans old rows without a migration.
- **Quarantine in place, keeping what you changed.** Append tags and save the
  original type and importance, so a person can reverse it exactly.
- **Enforce read-only at the storage layer.** Open SQLite `readonly` for the
  second agent, not only a filtered tool list.
- **Write State only on evidence of work this turn.** A question-only turn
  should not overwrite what the last working turn recorded.

### Avoid

- **Gating the extractor and not the agent.** If rule output is quarantined,
  the agent's own write tool needs the same status or the same filter.
- **Writing one extraction to two stores and tagging one.** The copy without
  the tag is the one that leaks.
- **A promotion path that is raw SQL.** Ship the verb, off the agent's
  surface, or the status is permanent in practice.
- **A semantic search over the top N by importance.** Cap after scoring, or
  the vector arm cannot find what the importance ranking buried.
- **Keeping a superseded tool layer in the build.** It holds the only delete,
  and a reader of the source cannot tell which `memory_store` is live.

### Fit

This suits one developer, or a small team on one machine, running two or three
coding CLIs against the same repositories who wants the next session to start
where the last one stopped. It suits best when the real hand-off already lives
in repository files. Its value is continuity of work state, not accumulated
knowledge. Anyone who needs to correct or forget a fact, separate users, or
trust what an agent stored should look elsewhere or add those layers first.
The workspace-root database and the read-only second agent make it a reasonable
base for a multi-agent loop on one checkout.

## 12. Open Questions

- Does `new Float32Array(buffer.buffer)` without `byteOffset` in
  `memory_search`, `solution_find` and `memory_related`
  (`src/index.ts:1498`, `:1790`, `:2005`, `:2018`) decode correctly?
  `search_sessions` passes the offset (`:1156`). If better-sqlite3 ever returns
  a pooled Buffer, the length check in `cosineSimilarity` returns 0 and
  semantic search silently finds nothing.
- Is `src/tools*/` kept for a planned `MCP_V2_ONLY` mode? `package.json` has a
  `start:v2` script setting that variable, and no source file reads it.
- Should `memory_store` tag agent writes, or should SessionStart require a tag
  the agent cannot set?
- Is the README's `~/.claude/sessions.db` (`README.md:1038`) meant to describe
  the workspace-root path the code uses?

## Appendix: File Index

- **Storage and schema:** `src/index.ts` (tables, `:144-301`),
  `src/db/migrate.ts`, `src/db/bootstrap.ts`, `src/utils/workspace.ts`,
  `src/utils/active-context.ts`.
- **Write path:** `src/hooks/session-end.ts`, `src/hooks/user-prompt-submit.ts`
  (`extractAndSaveDirectives`, `markTurnStart`), `src/hooks/post-tool-use.ts`,
  `src/hooks/pre-compact.ts`, `src/utils/directive.ts`,
  `src/utils/summary-pick.ts`, `src/utils/stop-lock.ts`.
- **Retrieval and injection:** `src/hooks/session-start.ts`,
  `src/hooks/user-prompt-submit.ts` (`searchPastWork`,
  `searchTriggeredMemories`), `src/utils/resume-card.ts`,
  `src/utils/compact-id.ts`, `src/utils/routing.ts`.
- **MCP and CLI:** `src/index.ts` (`handleTool`, prompts, read-only mode),
  `src/cli-card.ts`, `src/cli-search.ts`, `src/hooks/install.ts`.
- **Diagnostics:** `src/utils/inject-ledger.ts`, `src/utils/hook-trace.ts`,
  `src/utils/resume-event.ts`.
- **Tests:** `tests/past-work-isolation-2.8.e2e.test.ts`,
  `tests/continuity-2.6.e2e.test.ts`, `scripts/mutation-boundary.mjs`,
  `tests/continuity-bench/`.
- **Not read beyond imports and grep:** `src/tools/`, `src/tools-v2/`,
  `src/db/database.ts`, `src/utils/auto-context.ts`; the routing, worktree and
  workspace-writes utilities; `src/hooks/install.ts` past its registration
  table; `docs/`.

### Recorded searches

Run from the checkout root at the pin. Each pattern was first run against a
term it ought to match.

- `git grep -n -E "from ['\"]\.\.?/(tools|tools-v2)/"` — no match; control `git grep -c -E "from ['\"]\./(context|memory)\.js" -- src/tools-v2/index.ts` — 2.
- `git grep -n -E "db/database\.js" -- src ':!src/tools' ':!src/tools-v2' ':!src/utils/auto-context.ts'` — no match; the importers of `database.ts` are the unreached layer only.
- `git grep -n -E "name: 'memory_(delete|update|forget)'|case 'memory_(delete|update|forget)'" -- src/index.ts` — no match; control `git grep -n -E "case 'memory_(store|get)'" -- src/index.ts` — `:1708`, `:1912`.
- `git grep -n 'unverified' -- src ':!src/tools' ':!src/tools-v2'` — 13 hits: two writers (`session-end.ts:1640`, `session-start.ts:89-90`), `NOT LIKE` filters and comments; none removes the tag. The only removal is `tests/continuity-2.6.e2e.test.ts:686`.
- `git grep -n -E "json_remove|DELETE FROM memories" -- src/hooks src/index.ts src/utils` — `session-start.ts:72` and `:101` only, both by legacy tag and age.
- `git grep -n -E "storeEmbeddingWithRetry\(" -- src/index.ts` — the definition and two callers, `memory_store` (`:1741`) and `solution_record` (`:1465`); no hook computes an embedding.
- `git grep -n -E "valid_from|valid_to|valid_at|invalid_at" -- src` — no match; control `git grep -c "created_at" -- src/index.ts` — 25.
- `git grep -n -E "tombstone|rejected_values|blocklist|suppress" -- src ':!src/tools' ':!src/tools-v2'` — one hit, a coverage string about duplicate suppression (`session-end.ts:1186`).
- `git grep -n "MCP_V2_ONLY"` — `package.json:29` only.
- `git grep -n -i -E "arxiv|bibtex|@article|@misc|CITATION|doi\.org"` — no match.

## History

**2026-12-15** — [`fc317ea930a33ce1c869f77f06d0c2b050ad59a3`](https://github.com/leesgit/passbaton/commit/fc317ea930a33ce1c869f77f06d0c2b050ad59a3) — first report, at fc317ea (the 2.10.0 version commit, dated 7 November 2026). Two marks, `scope_enforced` and `negative_eval`; `trust_state`, `tombstone`, `audit_log` and `human_review` withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, two build-time execution points and one unpinned surface, all in `package.json`, nothing inside the cooldown. Read only; nothing installed, built or run.
