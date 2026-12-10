---
title: "cc-memory"
eyebrow: "A Claude Code plugin that reconciles every write and forgets by row, so an archived fact can be extracted again"
description: "A Claude Code plugin that reconciles each extracted memory against a project-local SQLite store and forces the next session to read a handoff file."
root: ../..
page_kind: system
source_name: "skymanbp/cc-memory"
source_url: https://github.com/skymanbp/cc-memory
archive_name: "skymanbp--cc-memory"
revision: 27d94246219567ac9db71c32d2bfe8a91efea159
revision_url: https://github.com/skymanbp/cc-memory/commit/27d94246219567ac9db71c32d2bfe8a91efea159
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with pyproject.toml and .claude-plugin/plugin.json; no rider. SECURITY.md asks for private disclosure through GitHub's advisory form"
size: "31,716 lines of Python in 44 modules under cc_memory, standard library only; the memory is core/db.py (3,878 lines), llm/memory_writer.py (750), core/consolidate.py (1,382), core/recall.py (402) and six hook entry points (5,238)"
activity: "176 commits from 10 March to 9 December 2026, 156 by skymanbp, 15 authored as Claude, two by Zhe Zhang and three by dependabot[bot]; version 2.19.0, released 9 December 2026"
tests: "Five script suites under tests/ (16,896 lines) run by tests/run_gates.py with four documentation gates in tools/, on Windows and Linux in CI; tools/falsify_fixes.py reverts registered fixes on a temporary copy and expects a gate to fail"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "the memories table on every read path: FTS search, the SessionStart layers, query-time recall and the MCP tools | cc_memory/core/db.py:3629-3636, :3714-3726, :2108-2200; cc_memory/mcp/server.py:463-491, :588-612 | every memories row carries project_id and every reader filters WHERE project_id = ? AND is_active = 1; memory_get_details adds project_id = ? to an id lookup because memories.id is global to the database file; the MCP gate refuses a project argument that resolves outside the server's own root. A physical partition sits on top, one .ccm/memory.db per project root, and one file holds several projects after a subdirectory database or an adopt-stray import | tests/test_recall.py:205-219, tests/test_surfaces.py:4104-4116"
  negative_eval: "MCP read path and FTS search, asserted with a live control in the same result | tests/test_surfaces.py:411-424, :524-535; tests/test_recall.py:205-219 | memory_get_details is asked for a superseded id, an archived id, a live id and the superseding id, and must return exactly the live and superseding rows with the other two in missing; a sibling project's row containing the query term must be absent from this project's search, which returns this project's own matching rows, while the sibling still finds it. The archived-row case at tests/test_recall.py:221-228 asserts only that the archived id is absent and would pass on an empty result | same files"
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "One self-contained sentence per row with a category from seven, importance 1-5, a topic and tags; plus derived topic summaries, a PROGRESS.md handoff row, a live plan and a ledger of user directives"
  storage: "Project-local SQLite in .ccm/memory.db with an FTS5 trigram index, WAL; PROGRESS.md, PLAN.md and MEMORY.md regenerated beside it; session transcript archives as files"
  retrieval: "FTS5 bm25 with a LIKE fallback, project-filtered and active-only; query-time recall gated by an overlap coefficient of 0.45 and capped at three rows and 1,200 characters; SessionStart layers of directives, topic summaries, importance-5 rows, recent rows and a PROGRESS digest under one character ceiling"
  write: "Haiku extracts from each turn's tool observations in a detached worker after Stop and from a bounded transcript window at PreCompact; manual saves through MCP memory_add, the CLI, the web viewer and the dashboard; all go through one reconcile transaction"
  update_delete: "Reconcile skips an exact active hash, archives and replaces at similarity 0.80 or more (merge) or 0.50 to 0.80 (supersede), else inserts; the extractor may name a shown id to supersede or archive; the CLI, dashboard and consolidation archive by id; nothing hard-deletes a memory row"
  scoping: "project_id on every row and every read; one database per project root; config.json excluded_projects refuses a listed directory on every hook and MCP tool"
  integration: "Claude Code plugin: six hook commands, an MCP server with eight tools, the /cc-mem slash command over a CLI, a loopback web viewer and a Tkinter dashboard"
  background: "Detached observer per Stop; idle reorg every five turns; consolidation spawned at PreCompact and when the backlog reaches 50 rows or seven days with ten new rows: garbage, lexical and LLM dedup, topic summaries, staleness net, LLM obsolescence"
  trust: "No epistemic status: a row is active or archived, and an extracted row is active on write. Stored text is cleaned of private spans and authority markers on write and escaped again on every render"
  strengths: "Read-decide-write reconciliation in one BEGIN IMMEDIATE; archive-then-insert with a lineage link on every rewriting branch; the extractor shown the stored rows and limited to the ids it was shown; snapshot predicates re-asserted in every archiving write; a falsification register that reverts fixes to prove their gates can fail"
  risks: "Every hash lookup and the unique index read active rows only, so text a person archived as wrong is inserted again when extraction next produces it; lexical similarity decides between close conflicting values; topic summaries are written before the obsolescence stage and a topic below three rows keeps its last summary"
---

## 1. Executive Summary

cc-memory is a Claude Code plugin that keeps one project-local SQLite store
of one-sentence memories. Haiku extracts them from each turn's tool calls and
from the transcript at compaction, every write is reconciled in one
transaction, and the next session is told in a `<system-reminder>` to read a
handoff file before answering. The write path is the notable part: atomic
reconciliation, archive instead of delete on every path, and stored text
escaped on write and again on render. The weakness is that correction is per
row. Every hash lookup reads active rows only, so a fact a person archived as
wrong is inserted again the next time extraction produces it.

Beside the memories sit two stores that are not beliefs: a directive ledger
of what the user asked for, closed only with an evidence string, and a live
plan whose staleness lets the Stop hook refuse to end a turn. The README's
before-and-after runs are two tasks, one run each, with the raw
`stream-json` committed under `demo/captures/`; they demonstrate rather than
measure. No paper is cited in the tree.

## 2. Mental Model

A memory is a row in `memories`: one sentence, a category from seven, an
importance from 1 to 5, a topic, tags, and `is_active`
(`cc_memory/core/db.py:66-78`, `:519`). There is no candidate state. An
extracted row is active on write and is injected or recalled from then on.
The README frames the injection as context the next session should verify;
the store has no field that records doubt.

A row leaves the active set in one way: `is_active = 0`. Four kinds of writer set it.
The reconcile transaction archives the row it merges into or supersedes and
links the new row back to it (`cc_memory/core/db.py:1942-2005`). The
extractor may return `supersedes: <id>` or `{"archive": <id>}`, limited to
ids the prompt showed it (`cc_memory/llm/parse.py:128-142`, `:209-227`). A
person archives by id from the CLI or the dashboard
(`cc_memory/cli/mem.py:1581-1660`, `cc_memory/ui/dashboard.py:1618`).
Consolidation archives garbage, duplicates, old never-injected low-importance
rows, and rows Haiku names as contradicted by a newer one
(`cc_memory/core/consolidate.py:937-981`, `:1007-1101`). Nothing reactivates
a row and nothing hard-deletes one (`cc_memory/core/db.py:183-190`).

```text
extracted / added ──reconcile──▶ active ──merge, supersede──▶ archived, linked
                                   │    ──archive op, CLI,──▶ archived
                                   │      consolidation
same text extracted later ─────────┴──▶ new active row
                                         (archived hash never consulted)
```

The archived row keeps its text and its hash, and no reader consults it. The
hash check inside the write transaction asks only for an active row with the
same hash (`cc_memory/core/db.py:1890-1897`); so does `find_by_hash`
(`:2693-2702`), and the unique index on `(project_id, content_hash)` is
partial, `WHERE is_active = 1` (`:1313-1316`). The extractor is shown only
active rows (`cc_memory/llm/memory_writer.py:365-436`), so it cannot know a
value was rejected either. The `archive` command's own docstring names the
case it was written for, a stored memory that *"turns out to be WRONG"*
(`cc_memory/cli/mem.py:1584-1592`); that archive holds only until the same
sentence is extracted again.

Which of two conflicting values survives is decided by trigram similarity,
not by meaning. A restatement at 0.80 or more merges, archiving the old row
and keeping its `created_at`; 0.50 to 0.80 supersedes
(`cc_memory/core/textsim.py:60-61`). The merge branch's comment states the
consequence: `shingle_set` *"cannot tell "三十秒" from "六十秒", or "120s"
from "45s""* (`cc_memory/core/db.py:1954-1956`). The newest write wins, and
a later restatement of the old value wins back. Both steps are recoverable
through `supersedes_id`; neither records which value a person chose.

```mermaid
%% caption: every write is reconciled against active rows only; an archived fact has no standing when the same text is extracted again
flowchart TD
  src["Turn observations,<br/>compaction transcript,<br/>memory_add, CLI, viewer"]
  src --> llm["Haiku extractor,<br/>shown up to 24<br/>active rows"]
  llm --> op{"Item returned"}
  op -->|"plain fact"| hash{"Active row with<br/>the same hash?"}
  op -->|"supersedes id"| sup["Archive that id,<br/>insert linked row"]
  op -->|"archive id"| gone["is_active = 0"]
  hash -->|"yes"| skip["Skip, or fold<br/>importance and tags"]
  hash -->|"no"| sim{"Trigram similarity<br/>to active rows"}
  sim -->|"0.80 or more"| merge["Merge: archive old,<br/>insert, keep created_at"]
  sim -->|"0.50 to 0.80"| ss["Supersede: archive old,<br/>insert linked row"]
  sim -->|"below 0.50"| ins["Insert new<br/>active row"]
  merge --> active["Active rows: search,<br/>recall, SessionStart"]
  ss --> active
  ins --> active
  sup --> active
  person["Person: /cc-mem archive,<br/>dashboard; consolidation"] --> gone
  gone --> kept["Archived row kept,<br/>hash never read again"]
  kept -.->|"same sentence<br/>extracted later"| ins
```

## 3. Architecture

The plugin manifest registers six hook commands and one MCP server
(`hooks/hooks.json`, `.claude-plugin/plugin.json`). `UserPromptSubmit`
creates `.ccm/` on first contact and runs query-time recall.
`PostToolUse` writes one observation row per tool call and keeps the plan
anchor. `Stop` spawns a detached observer, runs an idle reorg every five
turns, patches the handoff, kicks consolidation when the backlog is due, and
enforces the plan (`cc_memory/hooks/stop.py:1-35`). `PreCompact` extracts
synchronously within a 120-second timeout and spawns consolidation as an
`async` hook. `SessionStart` injects the layered context and the forced-read
reminder, and spawns a retroactive save for transcripts never saved.

Everything lives in `<project>/.ccm/`: `memory.db` (SQLite, WAL, FTS5 with the
`trigram` tokenizer), `PROGRESS.md`, `PLAN.md`, `MEMORY.md`, per-session
transcript archives, and a `.gitignore` the plugin writes itself. The MCP
server is stdio JSON-RPC with eight tools
(`cc_memory/mcp/server.py:201-313`). The `/cc-mem` command fronts a CLI
(`cc_memory/cli/mem.py`), and there is a loopback web viewer and a Tkinter
dashboard.

The model calls go to the Anthropic Messages API with
`claude-haiku-4-5-20251001`, and a local Ollama model is an opt-in fallback
(`cc_memory/llm/ccl_backend.py:30-35`). The credential is
`ANTHROPIC_API_KEY` or, failing that, the Claude Code OAuth token read from
`~/.claude/.credentials.json` (`cc_memory/core/auth.py:42-60`).

### Deployment and ergonomics

- **What has to run:** Python 3.8 or later and nothing else; `pyproject.toml`
  declares no runtime dependency.
- **Offline:** without a credential, LLM extraction is skipped and logged
  (`cc_memory/hooks/pre_compact.py:213-218`), and so are semantic dedup,
  topic summaries by model and obsolescence. The store then fills only from
  manual saves; the handoff still updates from heuristics.
- **Install:** a Claude Code marketplace install, a local checkout, or a
  standalone installer that copies a flat layout.
- **Repair by hand:** the store is one SQLite file with a read-only
  `/cc-mem sql`. The Markdown files are regenerated from it, so an edit there
  is overwritten.

## 4. Essential Implementation Paths

- **Turn capture.** `cc_memory/hooks/post_tool_use.py` inserts observations
  (`MemoryDB.insert_observation`, `cc_memory/core/db.py:2705`). At `Stop`,
  `_maybe_spawn_observer` launches `stop.py --observe` detached
  (`cc_memory/hooks/stop.py:338`), and `_observer_evaluate` sends the rows
  above a durable per-project watermark to Haiku and writes the result
  through `upsert_batch` (`:415`, `:556`).
- **Compaction capture.** `cc_memory/hooks/pre_compact.py` loads a bounded
  transcript window, extracts in `_extract_via_llm` (`:197-275`), writes through `upsert_batch`
  (`:715`), then rewrites `PROGRESS.md` whole from the `progress` row.
- **Retroactive save.** `retroactive_save` at SessionStart extracts
  transcripts with no complete `sessions` row
  (`cc_memory/hooks/session_start.py:1685`, `:1797`).
- **Manual writes.** MCP `memory_add` (`cc_memory/mcp/server.py:615-648`),
  CLI `add` (`cc_memory/cli/mem.py:1263`), viewer `POST /api/memory`
  (`cc_memory/ui/web_viewer.py:987-1020`) and the dashboard all call
  `upsert_smart`.
- **Reconcile.** `upsert_smart` cleans the text and topic and passes policy
  into `MemoryDB.reconcile_upsert`, which runs hash check, candidate scan
  (topic first, then category, then other categories at the high band only),
  and the branch write in one `BEGIN IMMEDIATE`
  (`cc_memory/llm/memory_writer.py:247-332`, `cc_memory/core/db.py:1846-2040`).
- **Extractor operations.** `existing_for` chooses up to 24 active rows and
  3,000 characters to show the model (`cc_memory/llm/memory_writer.py:358-436`);
  `normalize_memories` drops any operation naming an id not shown
  (`cc_memory/llm/parse.py:209-227`); `_apply_archive` and `_apply_supersede`
  re-check the target is still this project's and active
  (`cc_memory/llm/memory_writer.py:439-512`).
- **Consolidation.** `run_consolidation` runs garbage cleanup, lexical and LLM
  dedup, topic assignment, topic summaries, the staleness net, LLM
  obsolescence and a final archive pass, in that order
  (`cc_memory/core/consolidate.py:1333-1370`).
- **Retrieval.** `search_fts` and `_match_fts` (`cc_memory/core/db.py:3613-3730`);
  `select_recalls` (`cc_memory/core/recall.py:328-371`), called from
  `cc_memory/hooks/user_prompt.py:271-306`; `build_context` for SessionStart
  (`cc_memory/hooks/session_start.py:896`).
- **Archive surfaces.** `archive_obsolete` and `archive_if_unchanged`
  (`cc_memory/core/db.py:2520-2650`, `:2262`).
- **Tests.** `tests/smoke_test.py`, `tests/test_surfaces.py`,
  `tests/test_recall.py`, `tests/test_directive_enforcement.py`,
  `tests/test_plan_carryover.py`, run by `tests/run_gates.py`.

## 5. Memory Data Model

`memories` carries `project_id`, `session_id`, `category`, `content`,
`importance`, `tags`, `topic`, `created_at`, `updated_at`, `is_active`, and
from migrations `content_hash`, `supersedes_id`, `last_referenced_at` and
`recall_count` (`cc_memory/core/db.py:66-78`, `:130-336`). The
hash is the first 16 hex digits of a SHA-256 over the stripped, lower-cased
text (`:2680-2682`), so it folds case and surrounding whitespace and nothing
else.

`supersedes_id` holds links in both directions. A supersede or merge writes
it on the new row, pointing back at the row replaced (`:1805-1844`).
`archive_obsolete` with a canonical id writes it on the archived row,
pointing forward to its replacement, under `COALESCE` so an existing link
wins (`:2524-2531`, `:2583-2589`). A walk from any row therefore mixes
"replaces" and "replaced by". A cycle guard archives without a link any row
already on the canonical's chain (`:2610-2631`), and a forward fact lost to
`COALESCE` is recorded only in the log (`:2632-2645`).

Time is record time only: `created_at`, `updated_at`, and
`last_referenced_at` for the last injection. A merge carries the archived
row's `created_at` forward so restating a fact does not reset its decay
clock (`:1985-1992`). Nothing records when a fact was true.

Four other stores sit beside it. `topics` holds one derived summary per
topic. `progress` is one row per project, overwritten, behind `PROGRESS.md`,
and `plan_active` is the live plan with a revision counter
(`:198-233`). `directives` is the user-intent ledger, keyed by slug, with
`times_stated`, `source` and a status of `active`, `blocked`, `done`,
`superseded` or `dropped` (`:358-381`, `:3569-3586`). `adopted_rows` records
where each row imported from a stray database came from (`:466-480`).

`memories.id` is global to the file and one file can hold several projects,
so every id lookup on a user-facing surface checks `project_id` as well
(`cc_memory/mcp/server.py:598-603`, `cc_memory/cli/mem.py:1606-1622`).

## 6. Retrieval Mechanics

Three channels reach the model, all lexical and all filtered on `project_id`
and `is_active = 1`.

**SessionStart injection.** `build_context` assembles six layers under one
16,000-character allocation: directives 0.10, topic summaries 0.25,
importance-5 rows 0.20, recent rows 0.20, a PROGRESS digest 0.15 and a footer
0.10 (`cc_memory/hooks/session_start.py:89-110`). A separate ceiling on the
final string keeps it under Claude Code's cap on a hook's
`additionalContext`, so the forced reminder, appended last, survives
(`:110-130`). A resume or fork injects the ledger only. Injected rows get
`last_referenced_at`.

**Query-time recall.** On each prompt, `is_query_like` refuses short or
content-free prompts, `build_query` quotes up to eight terms and ORs them,
and `search_fts` returns 20 bm25-ranked candidates. `select_recalls` keeps
rows whose overlap coefficient with the prompt's content words is at least
0.45, up to three rows and 1,200 characters, and skips rows already shown
this session (`cc_memory/core/recall.py:105-143`, `:294-371`). The
coefficient divides by the smaller shingle set, so a short memory wholly
inside a long prompt scores high; the docstring gives the calibration, 9 of
12 on-topic prompts fired and 0 of 10 off-topic.

**MCP search.** `memory_search` returns 80-character snippets and
`memory_get_details` the full active rows by id
(`cc_memory/mcp/server.py:570-612`).

The FTS index uses `trigram`, so a one- or two-character query matches
nothing in the index; every empty match falls through to a `LIKE` scan
instead of reporting no result (`cc_memory/core/db.py:3639-3664`). A query
that strips to empty returns nothing rather than every row (`:3693-3705`).
There is no vector arm and no reranker.

## 7. Write Mechanics

Writes happen in four places: after every turn (observer), at compaction,
at session start for unsaved transcripts, and by hand. The model writes
directly through `memory_add`, with an importance it chooses; an importance
of 5 puts the row in the critical layer of every later SessionStart
(`cc_memory/core/db.py:527`, `:2176-2186`).

Every write passes `clean_for_storage`, which strips `<private>` spans,
failing closed on an unterminated tag, and neutralises authority markers
such as `<system-reminder>` (`cc_memory/core/privacy.py:526`). Rows under 10
characters are dropped. Reconciliation then decides skip, reinforce, merge,
supersede or insert as in section 2. An exact-hash restatement folds new
importance or tags into the existing row through `update_memory`, outside
the reconcile transaction (`cc_memory/llm/memory_writer.py:185-245`); the
README lists that as an open item.

Since v2.18.0 the extractor sees the stored rows its input is about and may
correct them: `supersedes` archives the named row and inserts a linked one,
`archive` retires a row with a reason that goes to the log only
(`cc_memory/llm/memory_writer.py:450-465`). The reason is not stored on the
row.

Consolidation is the background rewrite. Its LLM obsolescence stage shows
Haiku the oldest and newest eight rows of each category and archives a named
stale row only when its replacement has the higher id
(`cc_memory/core/consolidate.py:1007-1083`). Every archiving write re-asserts
the predicate its verdict was computed on: content unchanged, still
never-injected, importance still at or below 2 (`cc_memory/core/db.py:2533-2550`).

### Operational cost

- **Blocking:** the Stop hook pays one cursor read and a `Popen`; the Haiku
  call runs in the detached worker. PreCompact extraction blocks compaction,
  bounded by the 120-second timeout. Consolidation runs as an async hook or
  a detached process.
- **Lag:** a fact from a turn is retrievable after that turn's detached
  observer call returns, an estimate of seconds after the turn ends; facts
  from the transcript alone wait for compaction or the next SessionStart.
- **Whole-store passes:** consolidation reads every active row for lexical
  dedup (capped at 1,500 rows pairwise), LLM dedup, topic summaries (one call
  per topic with three or more rows) and the staleness net. It runs when 50
  rows are written since the last run, or seven days pass with ten new rows
  (`cc_memory/core/consolidate.py:262`, `:1154-1175`).
- **Per turn:** at most 1,200 characters of recall per prompt, and one
  SessionStart block under the hook cap. The recall block arrives as that
  prompt's `UserPromptSubmit` context, so it does not alter the session's
  opening injection.

## 8. Agent Integration

Capture, injection and consolidation run from hooks with no agent action.
The agent holds eight MCP tools: search, details, add, stats, topics, recent,
and read or regenerate the handoff (`cc_memory/mcp/server.py:201-313`).
`memory_add` is the only memory write on that surface; no tool archives.
The `/cc-mem` command runs the CLI, including `archive`, `directive-add` and
`directive-close`, through the agent's shell.

The handoff is the integration's centre. `_build_forced_reminder` emits a
`<system-reminder>` that demands a Read of `.ccm/PROGRESS.md` and an
acknowledgement sentence (`cc_memory/hooks/session_start.py:733-791`), and
`/cc-mem inject-usage` checks the transcript for that sentence. The plugin
writes the same authority marker it strips from stored text as a forgery
(`cc_memory/core/privacy.py:384`).

The Stop hook can return `{"decision": "block"}` when a captured plan sits
unrefined, edits pile up without a drift check, or an active directive goes
untouched for its idle threshold, with an escape budget and a kill switch,
`CC_MEMORY_PLAN_ENFORCE=0` (`cc_memory/hooks/stop.py:20-23`).

Porting to another agent means replacing six Claude Code hook contracts and
the transcript reader; the store, the writer and the recall core are plain
Python with no host dependency.

## 9. Reliability, Safety, and Trust

**Correction does not survive re-extraction.** A person archives a wrong
memory by id. The row keeps its hash, and the next extraction of the same
sentence finds no active match and inserts it, active and injectable
(`cc_memory/core/db.py:1890-1897`, `:2012-2023`). A paraphrase fares the
same through the similarity scan, which reads active rows only. The
extractor cannot help: it is shown active rows only, and the archived row
records no reason (`cc_memory/llm/memory_writer.py:365-436`, `:450-465`).

**Similarity decides conflicts.** Two values for one attribute in near-equal
wording merge, and the newer replaces the older, whichever is right
(`cc_memory/core/db.py:1942-1992`). The old row is archived and linked, so
the history is recoverable through `/cc-mem supersedes`; the decision is not
reviewable, because nothing marks it as one.

**Derived layers lag the rows.** Topic summaries are written at stage 5 of
consolidation and obsolescence archives at stage 7, so a fact archived as
contradicted stays in its topic's summary until the next run
(`cc_memory/core/consolidate.py:1349-1361`). A topic whose active rows fall
below three is skipped and keeps its last summary; `merge_topic_variant`'s
docstring says consolidation *"never removes vanished ones"*
(`cc_memory/core/db.py:2410-2413`). Topic summaries take the largest share
of the SessionStart injection.

**Untrusted input becomes active memory.** The observer reads tool inputs
and outputs, and the `PostToolUse` matcher includes `WebFetch` and
`WebSearch` (`hooks/hooks.json`). A fetched page's claim can be extracted
and injected next session as an ordinary memory. Marker neutralisation stops
a forged `<system-reminder>`; it does not stop a false sentence.

**Boundaries that hold.** `excluded_projects` is checked before the project
path is anchored, on every hook and MCP tool, and an unreadable `config.json`
excludes everything (`cc_memory/mcp/server.py:440-462`,
`cc_memory/core/modes.py:180-201`). The MCP server
refuses a `project` argument outside its own root, so a model prompted from
project A cannot plant a row in B (`:463-491`).

**Deletion.** Nothing removes a memory row. An archived fact stays in
`memory.db` as plaintext with its hash; the only ways to keep text out of
the store are `<private>` tags and project exclusion.

**Concurrency.** Reconcile, directive upserts and plan updates each take
`BEGIN IMMEDIATE` or a revision check; the comments record the races each
closed, with measured before-and-after counts.

## 10. Tests, Evals, and Benchmarks

I read the suites; I ran none of them. The five suites are scripts with
their own assertion helpers, run as subprocesses by `tests/run_gates.py`
alongside compile, version, citation, claim-count and coverage gates. CI
runs them on Windows with Python 3.13 and on Linux with 3.11 and 3.13
(`.github/workflows/gates.yml:32-69`). `tools/falsify_fixes.py` reverts each
registered fix on a temporary copy and expects its gate to fail.

Negative assertions that hold on a populated result:

- `tests/test_surfaces.py:411-424`, `:524-535`: a superseded row, an archived
  row, a live row and the superseding row are requested by id over real MCP
  stdio; the result must be exactly the live and superseding rows, with the
  other two reported missing.
- `tests/test_recall.py:205-219`: a sibling project's row containing the
  query term must not appear in this project's search, which returns this
  project's own matching rows, and the sibling still finds it.
- `tests/test_surfaces.py:4104-4116`: `memory_add` naming another project is
  refused and that project's database ends with no active row.

`tests/test_recall.py:221-228` asserts an archived row's id is absent from a
search and does not assert the search still returns anything, so it would
pass on an empty result.

Missing: no test archives a memory and then feeds the same sentence back
through extraction or `upsert_smart`, which is the case section 9 opens
with. No retrieval-quality benchmark is committed; the README's measured
numbers are before-and-after figures from the CHANGELOG's fixes. No paper is
cited.

## 11. For Your Own Build

### Steal

- **Read, decide and write in one transaction.** Take the write lock before
  the duplicate check, so two savers of one sentence cannot both insert.
- **Archive before insert, and link.** With a partial unique index on
  active hashes, archiving first keeps every interleaving legal and leaves the
  replaced text walkable.
- **Show the extractor the stored rows, and bound what it may name.** An
  update or archive operation that cites an id the prompt did not show is
  dropped before it reaches the writer.
- **Re-assert the verdict's predicate in the write.** A judgement computed
  before a network round-trip archives only rows still matching what was
  judged.
- **Obsolescence flows forward by id.** A model may archive a row only in
  favour of a newer one, compared on insertion order rather than a clock.

### Avoid

- **A dedup key scoped to live rows.** It makes archiving temporary for
  anything the pipeline extracts again. The hash already exists; one lookup
  over archived rows a person retired would turn it into a refusal.
- **Lexical similarity as the arbiter between values.** Near-equal wording
  is where a wrong correction looks most like a restatement.
- **A derived summary refreshed before the stage that retires its sources.**
- **One link column for both directions.** A lineage walk should not need to
  know which writer set each hop.

### Fit

This suits one developer working in Claude Code on one repository who wants
a session to resume where the last one stopped, accepts Haiku calls on their
own credential, and will rarely correct a memory. The engineering budget
went into integrity under concurrency, escaping and a handoff that is read.
Walk away if corrections must hold, if several people share the store, or if
memories must be deletable: archive by id is the only verb, and extraction
can bring the text back.

## 12. Open Questions

- How often an archived sentence is extracted again in real use; the
  `inject-usage` and `supersedes` commands could show it on a live store.
- Whether Claude follows the forced Read in practice beyond the committed
  demo; `/cc-mem inject-usage` measures it, and no result is committed.
- Whether the 15 commits authored as Claude were agent sessions directed by
  the maintainer, and how review of them worked.
- How the overlap-coefficient floor of 0.45 behaves on stores of thousands of
  rows; the calibration in the docstring uses 22 prompts.

## Appendix: File Index

- **Storage and schema:** `cc_memory/core/db.py` (`SCHEMA_SQL`,
  `_MIGRATIONS`, `MemoryDB`, `reconcile_upsert`, `supersede_memory`,
  `archive_obsolete`, `archive_if_unchanged`, `search_fts`,
  `compute_content_hash`, `_ensure_active_hash_unique`).
- **Write path:** `cc_memory/llm/memory_writer.py` (`upsert_smart`,
  `upsert_batch`, `existing_for`, `_apply_archive`, `_apply_supersede`),
  `cc_memory/llm/parse.py` (`build_extraction_prompt`, `normalize_memories`),
  `cc_memory/core/textsim.py`, `cc_memory/core/privacy.py`,
  `cc_memory/llm/ccl_backend.py`, `cc_memory/core/auth.py`.
- **Hooks:** `hooks/hooks.json`, `cc_memory/hooks/stop.py`,
  `cc_memory/hooks/pre_compact.py`, `cc_memory/hooks/session_start.py`,
  `cc_memory/hooks/user_prompt.py`, `cc_memory/hooks/post_tool_use.py`,
  `cc_memory/hooks/consolidate_async.py`.
- **Retrieval:** `cc_memory/core/recall.py`.
- **Background:** `cc_memory/core/consolidate.py`, `cc_memory/core/idle.py`.
- **Surfaces:** `cc_memory/mcp/server.py`, `cc_memory/cli/mem.py`,
  `cc_memory/ui/web_viewer.py`, `cc_memory/ui/dashboard.py`,
  `commands/cc-mem.md`.
- **Tests:** `tests/run_gates.py`, `tests/test_recall.py`,
  `tests/test_surfaces.py`, `tests/smoke_test.py`, `tools/falsify_fixes.py`.

### Recorded searches

Run from the tree root at the pinned revision with `git grep`. Each pattern
was first checked against a term it ought to match.

- `git grep -n 'content_hash' -- cc_memory` — every read of the column
  filters `is_active = 1`: `core/db.py:1894`, `:2698`, `:1284-1294` and the
  partial index at `:1313-1316`, and `core/adopt.py:482`, `:804`.
- `git grep -n -i -E 'tombstone|reject|blocklist|denylist|forbidden' -- cc_memory` —
  the plan slot's tombstone row, the obsolescence guard's log line and
  unrelated parser text; nothing keyed on a memory's value.
- `git grep -n -E 'DELETE FROM' -- cc_memory` — `topics` (`core/db.py:2426`),
  `sessions` (`:2461`) and `observations` (`:2863`, `:2888`); the only
  `DELETE FROM memories` text is in two comments in `ui/dashboard.py`.
- `git grep -n -E 'SET is_active *= *1|is_active=1' -- cc_memory` — SELECT
  predicates and the dashboard's default query; no UPDATE reactivates a row.
- `git grep -n -E 'DELETE FROM topics|upsert_topic\(|UPDATE topics' -- cc_memory` —
  one writer, `core/consolidate.py:908`, one deleter for renamed variants,
  `core/db.py:2426`, and the adopt path's version bump.
- `git grep -n -E 'valid_from|valid_to|valid_until|event_time|occurred_at|valid_at'` —
  no match; control `git grep -c 'created_at' cc_memory/core/db.py` returns 32.
- `git grep -n -i -E 'audit|event_log' -- cc_memory` — comments and the
  obsolescence prompt; no mutation log table.
- `git grep -n -i -E 'pending|approve' -- cc_memory` — the adopt command's
  pending exit and the plan's pending refinement; no memory review state.
- `git grep -n -E '\.update_memory\(' -- cc_memory` — one caller,
  `llm/memory_writer.py:241`, folding importance and tags.
- `git grep -c -i 'arxiv'` — no match; `git ls-files | grep -i citation`
  returns only `tools/citation_check.py`.

## History

**2026-12-10** — [`27d94246219567ac9db71c32d2bfe8a91efea159`](https://github.com/skymanbp/cc-memory/commit/27d94246219567ac9db71c32d2bfe8a91efea159) — first report, at the v2.19.0 release commit dated 9 December 2026. Two marks, `scope_enforced` and `negative_eval`; `tombstone` withheld because every hash lookup reads active rows only ([section 9](#9-reliability-safety-and-trust)). Screened before reading: four auto-run surfaces, the Claude Code plugin manifest and `hooks/hooks.json`, and one dependency file inside the cooldown; the hooks were read as data. Read only; nothing installed, built or run.
