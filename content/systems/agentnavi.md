---
title: "AgentNavi"
eyebrow: "A project map with task history for coding agents, where a person's rejection of a derived concept or relation is re-applied after every rebuild"
description: "A local Python engine giving coding agents a three-layer SQLite project map, files to concepts to past tasks, rebuilt each scan under replayed human overlays."
root: ../..
page_kind: system
source_name: "CoaseEdge/AgentNavi"
source_url: https://github.com/CoaseEdge/AgentNavi
archive_name: "CoaseEdge--AgentNavi"
revision: 8f46e5f09581f772104687f6a5aee9eb34512d40
revision_url: https://github.com/CoaseEdge/AgentNavi/commit/8f46e5f09581f772104687f6a5aee9eb34512d40
analyzed_at: 2026-12-19
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml; the DeepSeek Harness plugin's package.json declares MIT with no MIT text in the tree; no rider"
size: "21,117 lines of Python in 64 files under src/agentnavi, a 312 KB bundled MCP App page, 3,537 lines of TypeScript under ui/src and 869 lines of JavaScript in the DeepSeek Harness plugin; 9,062 lines of Python tests in 48 files"
activity: "94 commits from 14 August to 15 September 2026, 70 by Andrewlislin and 24 by CoaseEdge; version 0.3.0, tagged v0.3.0 at the pin"
tests: "238 Python test methods in 43 files and 23 JavaScript cases in three files; ci.yml runs unittest discover on Python 3.11 to 3.13, four MCP contract modules against two MCP SDK ranges, and the UI and plugin suites"
capabilities: "tombstone, scope_enforced, audit_log, negative_eval"
capability_evidence:
  tombstone: "human reject_edge, unmap_file and reject_concept overlays on the derived L2 graph | src/agentnavi/semantic_overlays.py:1019-1070 | a rejection is a semantic_overlays row keyed on the concept key, or on subject, relation and object, logged first to semantic-overlays.jsonl; scan_project rebuilds L2 and then re-applies every overlay, deleting the re-derived edge and marking the re-derived concept inactive | tests/test_replay_benchmark_semantics.py:324-355, :366-383"
  scope_enforced: "project_id on every node, edge, task and event read | src/agentnavi/query.py:92-102 | each row carries project_id and each read in query.py, history_view.py and impact_view.py binds project_id=?; the MCP resolver takes the project from the caller's project_id, then the workspace path, then the only registered project | tests/vla/test_history_view.py:235-253"
  audit_log: "semantic-overlays.jsonl and events.jsonl | src/agentnavi/semantic_overlays.py:96-120 | every correction_upsert and correction_remove, and every session, task-created, task-event and task-closed write, is appended as a JSON line with event id, time and project snapshot before SQLite is touched; no code path opens either file except in append mode | src/agentnavi/eventlog.py:113-143"
  negative_eval: "agentnavi_context candidate and reading-order lists; task-history relations | tests/vla/test_context_navigation.py:604-648 | an absolute-path file mapped onto a concept must be absent from the candidate files and the wire while a stale real file is present in the candidates and absent from the reading order; an L3 edge to another project's file must be dropped from a task's relations, asserted by exact list equality with the one valid edge | tests/vla/test_history_view.py:235-253"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A file, a concept grouping files, or a task with its prompt, final assistant message and the files it read, modified and tested; human corrections to concepts and relations sit in a separate overlay table"
  storage: "One SQLite WAL file holding nodes and edges for three layers, tasks, sessions, events and semantic_overlays, beside two append-only JSONL fact logs, events.jsonl for tasks and semantic-overlays.jsonl for corrections, under ~/.agentnavi"
  retrieval: "SQL LIKE over node labels, keys and data and over task title, prompt and summary, then one-hop expansion from up to five concepts; a rejected concept is penalised six points, not filtered; files whose size, mtime or hash changed are kept out of the reading order"
  write: "No language model. Agent hooks record the prompt, each tool call's paths and command, and the final assistant message; each prompt triggers an incremental scan that rebuilds every L2 edge from paths and imports, plus an optional external provider command"
  update_delete: "No delete for task memory; project remove drops SQLite rows and leaves both JSONL logs. Human accept, reject, rename, alias, merge, map and unmap are overlays replayed after every rebuild; removing one appends correction_remove"
  scoping: "project_id on every row and every read; projects are registered by path, and an MCP caller may name any registered project_id"
  integration: "Claude Code and Codex hooks that inject context at session start and on each prompt; a stdio or loopback HTTP MCP server with read tools and an app-visibility accept or reject tool; a CLI; a DeepSeek Harness plugin"
  background: "None; scans run inside hooks and CLI commands, fail-open, and replay of the overlay log runs at the start of each scan"
  trust: "Layer, source and confidence on every row; an automatic concept-to-concept relation reaches the reading order only with a fresh physical import behind it; human-overlay rows are presented as human decisions"
  strengths: "Derived state that can be deleted and rebuilt, with the human corrections and the task record kept as external append-only logs that replay idempotently; a freshness check that hashes candidate files on read"
  risks: "A rejected concept stays matchable and is shown at confidence 1.00 with source human-overlay, its past tasks attached; captured prompts, commands and replies are never deleted; the overlay log records no actor"
---

## 1. Executive Summary

AgentNavi is a local Python index that gives a coding agent a map of the
project before it starts reading. Layer 1 holds files, imports and internal
resources, layer 2 groups files into concepts, and layer 3 records each task
an agent ran with the files it read, modified and tested. Hooks for Claude
Code and Codex capture tasks and inject a bounded context block at session
start and on every prompt.

The notable mechanism is the split between derived and corrected state.
Layers 1 and 2 are rebuilt from the repository on each scan. A person's
correction is a row in `semantic_overlays`, appended first to
`semantic-overlays.jsonl`, and re-applied after every rebuild, so a rejected
relation stays rejected through rescans and through deleting the database
(`src/agentnavi/engine.py:13-32`,
`tests/test_replay_benchmark_semantics.py:324-383`). Task history is held the
same way, in `events.jsonl` (`src/agentnavi/eventlog.py:113-143`).

The weakness is that a rejected concept is only demoted. The search path
subtracts six points and does not filter, and the overlay rewrites the rejected
concept at confidence 1.0 with source `human-overlay`. A query that names it
injects it labelled that way, with its past tasks
(`src/agentnavi/query.py:62-65`, `src/agentnavi/semantic_overlays.py:816-826`).
Nothing deletes captured prompts, commands or replies.

Four marks: `tombstone`, `scope_enforced`, `audit_log` and `negative_eval`.
Withheld: `trust_state`, `bitemporal` and `human_review`, with the reasons in
[section 9](#9-reliability-safety-and-trust). No paper is cited in the tree.
The README's 75% token figure is arithmetic over two numbers typed into a test
([section 10](#10-tests-evals-and-benchmarks)).

**Licence.** The DeepSeek Harness plugin declares `"license": "MIT"` in
`integrations/deepseek-harness/package.json:40`, and the tree contains no MIT
text and no licence file beside the plugin. The root `LICENSE` is the
Apache-2.0 text with the appendix placeholder
`Copyright [yyyy] [name of copyright owner]` left as shipped, and
`pyproject.toml:11` agrees with it. No file names a copyright holder beyond
`authors = [{name = "AgentNavi contributors"}]` (`pyproject.toml:12-14`). The
bundled MCP App page carries its third-party notices in
`src/agentnavi/mcp/resources/THIRD_PARTY_NOTICES.txt`. There is no rider about
analysis or training.

## 2. Mental Model

A memory here is one of three things, and only the third is about the past.
A layer-1 row is a fact read from a file: a file node, an import edge, a sheet
or symbol inside a file. A layer-2 row is an inference: a concept named from a
path segment or document title, and edges such as `implemented_by`,
`tested_by` and `depends_on` aggregated from layer-1 imports
(`src/agentnavi/semantics.py:89-113`, `:246-281`). A layer-3 row is a task: the
user's prompt, its status, the agent's last message as a summary, and
`read`, `modified`, `tested` and `searched` edges to files
(`src/agentnavi/tasks.py:486-492`).

Layers 1 and 2 are recomputed, not remembered. Every scan deletes every
layer-2 edge for the project and re-derives them, sets each concept that
has files back to `"active": true`, and marks concepts with no files inactive
(`src/agentnavi/semantics.py:185`, `:204-221`, `:283-303`). An optional
external command can add concepts and relations from stdin JSON, which is where
a model would enter (`src/agentnavi/semantics.py:318-372`).

A person changes layer 2 only through an overlay. `ACTIONS` lists eleven:
create, rename, alias, merge, accept and reject a concept; add, accept and
reject an edge; map and unmap a file (`src/agentnavi/semantic_overlays.py:227-239`).
Each overlay is keyed on the value it is about. The id is a hash of project,
action, subject key, relation and object key, and an opposing decision on the
same slot deletes the earlier row
(`src/agentnavi/semantic_overlays.py:310-374`).

After each rebuild, `apply_semantic_overlays` replays the enabled overlays in
rowid order. Creations run first, then renames, aliases, accepts, concept
rejections and merges, then edge rejections and unmaps, then edge accepts and
maps (`src/agentnavi/semantic_overlays.py:954-1114`). A rejected edge is deleted
again. A rejected concept loses every layer-2 edge and is rewritten with
`active` false, `review_decision` rejected, confidence 1.0 and source
`human-overlay` (`src/agentnavi/semantic_overlays.py:1019-1030`, `:816-826`).

So a concept has no epistemic state of its own. It is active or not, and
"not" means one of three things: no files at the last scan, merged into
another concept, or rejected by a person. Retrieval reads that flag as a
filter on two queries and as a six-point penalty on the main one
([section 6](#6-retrieval-mechanics)).

Layer 3 never changes after the fact. A task is created on a prompt, collects
edges from tool events, and is closed with a status taken from the host's
end-of-turn reason (`src/agentnavi/hooks.py:93-114`). No command edits or
deletes a task ([Recorded searches](#recorded-searches)).

The diagram follows a rejected relation and a rejected concept through the
next scan, because that is where the design holds and where it leaks.

```mermaid
%% caption: A rejected edge is deleted again after every rebuild; a rejected concept is re-derived, marked inactive, and reaches context on a matching query
flowchart TD
  derive["scan: rebuild L2<br/>from paths, imports<br/>and the provider"]
  derive --> review["person rejects in<br/>CLI or MCP App:<br/>reject_edge or<br/>reject_concept"]
  review --> log["append correction_upsert<br/>to the overlay JSONL"]
  log --> row["semantic_overlays row<br/>keyed on subject,<br/>relation, object"]
  row --> rescan{"next scan_project"}
  rescan --> replay["replay JSONL into<br/>SQLite if missing"]
  replay --> rebuild["rebuild sets the<br/>concept active again<br/>and re-derives the edge"]
  rebuild --> apply["apply overlays after<br/>the rebuild commits"]
  apply --> edge["edge deleted again:<br/>gone from neighbours<br/>and reading order"]
  apply --> concept["concept: active false,<br/>edges deleted,<br/>confidence 1.0,<br/>source human-overlay"]
  concept --> query{"query names<br/>the concept?"}
  query -->|"term search"| shown["matched, minus 6;<br/>shown with past tasks<br/>via L3 affects edges"]
  query -->|"empty query"| hidden["filtered out"]
```

## 3. Architecture

AgentNavi is a Python package with a CLI, a hook adapter, an MCP server and an
Obsidian exporter, all over one SQLite file. `Settings.load` puts everything
under `AGENTNAVI_HOME` or `~/.agentnavi`: `agentnavi.db`, `events.jsonl`,
`semantic-overlays.jsonl`, `config.json` and an Obsidian vault
(`src/agentnavi/config.py:58-120`). The indexed repository is never written to
(`src/agentnavi/config.py:41-44`).

The schema is version 4, in WAL mode with foreign keys on
(`src/agentnavi/database.py:13-21`). `nodes` and `edges` carry a `layer` from 1
to 3, a `source` and a `confidence` (`src/agentnavi/database.py:38-70`). A
trigger-maintained projection, `l2_concept_edges`, keeps concept-to-concept
edges in insertion order for indexed reads (`src/agentnavi/database.py:85-155`).
`tasks`, `sessions` and `events` hold the layer-3 record, `semantic_overlays`
the corrections, `applied_log_events` and `applied_overlay_events` the ids
already materialised from each log, and `benchmark_runs` the benchmark results
(`src/agentnavi/database.py:167-273`).

The two JSONL files are the authoritative copy of the two kinds of state a
scan cannot recompute. Every task write calls `append_event`, which writes and
flushes one line, fsyncs it unless `event_log_fsync` is off, and only then opens
the SQLite transaction (`src/agentnavi/eventlog.py:113-143`,
`src/agentnavi/tasks.py:275-317`). Overlays follow the same order through
`_append_overlay_event` (`src/agentnavi/semantic_overlays.py:96-120`,
`:630-690`). Each log line carries a project snapshot so a lost database can be
rebuilt from the logs alone (`src/agentnavi/eventlog.py:90-110`).

Replay is idempotent on event id. The overlay log is replayed automatically at
the start of every scan (`src/agentnavi/engine.py:14-16`); the task log only by
`agentnavi replay l3`, optionally after `reset_layer3`
(`src/agentnavi/eventlog.py:356-414`). `event-log backfill` writes pre-log
SQLite history into the JSONL with deterministic ids
(`src/agentnavi/eventlog.py:500-660`).

Retrieval is SQL substring matching plus graph traversal in Python. There is
no embedding and no full-text index ([section 6](#6-retrieval-mechanics)).

### Deployment and ergonomics

Nothing has to run. The base install is the standard library on Python 3.11
or later; the MCP server is an optional extra loaded only when a server is
created, and the bundled App page is prebuilt
(`src/agentnavi/mcp/server.py:1-4`, `:105-110`). The HTTP transport binds
`127.0.0.1` by default (`src/agentnavi/mcp/server.py:517-520`). No API key is
needed to store anything. `agentnavi integration install` merges the hook
fragment into the user's Codex or Claude Code configuration after copying the
existing file to a `.agentnavi.bak` backup (`src/agentnavi/integrations.py:185-201`). Both logs are line-per-event JSON that a
person can read, check with `event-log verify` and `semantic log verify`, and
replay; the database is disposable by design.

## 4. Essential Implementation Paths

- **Capture.** `ingest_hook` dispatches on the host's event name
  (`src/agentnavi/hooks.py:261-375`). `SessionStart` upserts a session, scans
  and returns context for an empty query (`src/agentnavi/hooks.py:270-280`).
  `UserPromptSubmit` closes any running task as `interrupted`, creates a task
  titled from the prompt's first line, records a `prompt` event with up to
  8,000 characters, scans and returns context for the prompt (`:282-314`).
  `PostToolUse` records paths found in the tool input and output and in the
  shell command, with the command up to 4,000 characters (`:316-334`,
  `:218-244`). `Stop` stores the last assistant message, up to 8,000
  characters, as the summary and closes the task (`:336-358`, `:79-90`).
- **Task state.** `create_task`, `record_event` and `close_task` each append a
  JSONL envelope and then call an `_in_connection` twin that the replayer also
  calls (`src/agentnavi/tasks.py:275-317`, `:505-552`, `:674-721`;
  `src/agentnavi/eventlog.py:263-353`). Closing a task links it with
  `affects` edges to every concept whose files it read, modified or tested
  (`src/agentnavi/tasks.py:89-123`, `:655-663`).
- **Derivation.** `scan_project` replays overlays, scans layer 1, rebuilds
  layer 2, applies extractor role hints and then overlays
  (`src/agentnavi/engine.py:13-32`). The physical scan is incremental on size,
  mtime and extractor signature (`src/agentnavi/scanning.py:116-140`).
- **Correction.** `add_correction` and `remove_correction` write the log and
  the row (`src/agentnavi/semantic_overlays.py:630-747`).
  `list_review_candidates` lists active concepts and concept-to-concept edges
  with no decision, lowest confidence first
  (`src/agentnavi/semantic_overlays.py:1156-1346`), and
  `decide_review_candidate` turns accept or reject into the matching overlay
  (`:1349-1386`). The CLI wraps each in a command that rescans afterwards
  (`src/agentnavi/cli.py:536-551`, `:569-589`, `:616-626`).
- **Retrieval and injection.** `context_data` builds the result that both the
  hook text and the `agentnavi_context` tool use
  (`src/agentnavi/query.py:841-1178`); `format_context` renders the hook text
  (`src/agentnavi/query.py:1180-1263`).
- **MCP.** `create_server` registers `agentnavi_context`, `agentnavi_impact`,
  `agentnavi_history` and `agentnavi_semantic_review` as tools, and
  `agentnavi_visualize` and `agentnavi_review_decide` through the MCP Apps
  extension (`src/agentnavi/mcp/server.py:439-489`).
- **Tests.** The overlay round trip is in
  `tests/test_replay_benchmark_semantics.py:297-410`; the layer-3 rebuild after
  losing the database is at `tests/test_replay_benchmark_semantics.py:152-186`;
  read-path exclusions are in `tests/vla/test_context_navigation.py` and
  `tests/vla/test_history_view.py`.

## 5. Memory Data Model

The scope key is `project_id`, on every table, and a project is a registered
root path (`src/agentnavi/registry.py:69-96`). A hook in an unregistered
directory registers it on the spot (`src/agentnavi/registry.py:175-179`).
There is no user, agent or tenant key; `agent` and `session_key` on tasks and
events say which host and session produced a row
(`src/agentnavi/database.py:167-212`).

Node and edge identity is deterministic: a SHA-1 of project, layer, kind and
key, or of project, layer, endpoints and relation
(`src/agentnavi/database.py:436-442`). Upserts overwrite `label`, `data_json`,
`confidence` and `source` in place (`src/agentnavi/database.py:445-529`), so
derived rows carry no history. `data_json` holds the concept's `active` flag,
aliases, keywords and, after review, `review_decision` and `human_reviewed`.

Provenance is the `source` column: `semantic-heuristic`,
`external-semantic-provider`, `human-overlay`, `task-events`,
`task-event-placeholder` and `task-event-replay`. A task that touches a file the
index has not seen creates a placeholder file node at confidence 0.5
(`src/agentnavi/tasks.py:374-402`).

The only temporal fields are record times: `created_at`, `updated_at` and a
task's `closed_at`. Task history is attached to file nodes by foreign key with
`ON DELETE CASCADE` (`src/agentnavi/database.py:61-63`). A file deleted from the
repository is deleted from `nodes` on the next scan
(`src/agentnavi/scanning.py:163-170`), which by my reading removes every task's
`read` and `modified` edge to it. The `events` rows keep the path, and a full
`replay l3 --reset` would recreate the edges against a placeholder node.

## 6. Retrieval Mechanics

Retrieval is automatic through the hooks and tool-mediated through MCP. Both
go through `context_data` with limits of five concepts, twelve files and five
tasks (`src/agentnavi/query.py:841-849`).

`search_nodes` splits the query into lowercased words and, for Chinese text,
n-grams of two to six characters, keeping eighteen terms longest first
(`src/agentnavi/query.py:19-39`). Each term runs a `LIKE` over node label, key
and `data_json`, 200 rows per term, with no active predicate
(`src/agentnavi/query.py:89-102`). A second pass adds active concepts whose
label, key, alias or keyword occurs inside the whole query (`:108-129`). Scores
weight layer 2 highest, then exact and substring hits on label and key, and
subtract six for an inactive concept (`:42-66`). With an empty query the read
filters inactive concepts outright (`:78-87`, `:864-874`).

`context_data` keeps every concept among the top 40 matches and every concept
mapped to a directly matched file, and takes the first five by match rank
(`src/agentnavi/query.py:853-883`). For each it collects files and up to four
one-hop neighbours, four files each (`:897-944`). Tasks come from a `LIKE` over
title, prompt and summary and from `affects` edges to the selected concepts
(`:946-965`, `:141-176`).

Two checks then trim the reading order without touching the candidate list.
`_fresh_context_paths` compares size and mtime with `file_state` and hashes up
to 1 MiB of candidates with BLAKE2s, so a file edited since the scan is listed
but not recommended (`src/agentnavi/query.py:566-640`).
`_validated_context_chains` drops an automatic concept-to-concept hop unless an
import or reference between two fresh files, one in each concept, supports it.
A `human-overlay` edge passes as a human decision (`:447-563`).

The failure mode that matters is the rejected concept. Its edges are gone, so
it brings no files. Its `affects` edges from past tasks are layer 3, which the
rejection does not delete (`src/agentnavi/semantic_overlays.py:1020-1023`), so a
query matching its label returns it and its tasks. `format_context` prints it as
`label（置信度 1.00，来源 human-overlay）` (`src/agentnavi/query.py:1197-1208`).
I traced this by reading; no test exercises it.

## 7. Write Mechanics

Writes are hot-path and model-free. The hook process for a prompt appends two
log lines with fsync, runs an incremental scan, rebuilds every layer-2 edge of
the project, applies overlays and builds the context before returning
(`src/agentnavi/hooks.py:282-314`). The shipped Claude Code fragment gives that
120 seconds (`integrations/claude/settings.fragment.json`). Indexing errors are
swallowed so the agent is never blocked (`src/agentnavi/hooks.py:247-252`).

There is no extraction prompt and no deduplication beyond deterministic ids. A
task's text is whatever the user typed and whatever the agent said last. Paths
are normalised to project-relative POSIX form and anything outside the root is
dropped (`src/agentnavi/tasks.py:348-371`). Command text and replies are stored
as received: `privacy.py` checks output for absolute paths and does not redact
secrets (`src/agentnavi/privacy.py:59-67`). `SECURITY.md` says so and asks
users to keep keys out of prompts and commands (`SECURITY.md:3`, `:9`).

Deletion has three scopes and none forgets. `project remove` deletes the
project's SQLite rows and the applied-event markers, and its comment says the
JSONL facts are not deleted (`src/agentnavi/registry.py:104-113`).
`replay l3 --reset` empties layer 3 and rebuilds it from the same log
(`src/agentnavi/database.py:537-570`). Removing a correction appends a
`correction_remove` (`src/agentnavi/semantic_overlays.py:718-747`).

Conflicts between corrections resolve by slot: a later rename replaces an
earlier one, and accept and reject on the same concept or edge replace each
other (`src/agentnavi/semantic_overlays.py:333-374`), which the test pins
(`tests/test_replay_benchmark_semantics.py:297-361`).

### Operational cost

The agent blocks on every prompt for a scan. The physical scan touches only
changed files, but the layer-2 rebuild reads every file node and every layer-1
edge of the project each time (`src/agentnavi/semantics.py:166-185`,
`:249-264`). There is no background pass and no model call unless a semantic
command is configured, which then runs on every scan with a 120-second timeout
(`src/agentnavi/semantics.py:363-372`). A new task is retrievable as soon as the
hook returns.

Injection is bounded: five concepts with five neighbours each, the reading
order, five tasks with summaries cut to 120 characters, warnings and three fixed
usage lines (`src/agentnavi/query.py:1180-1263`, `:1244-1245`). It is
regenerated on every prompt and carries the query text, so it changes every
turn. Where it lands in the prompt is the host's choice.

## 8. Agent Integration

The default integration is hooks, so the model does not have to remember to
call anything. `integrations/claude/settings.fragment.json` registers
`agentnavi hook ingest --agent claude` on `SessionStart`, `UserPromptSubmit`,
`PostToolUse`, `PostToolUseFailure`, `Stop` and `SessionEnd`, and
`integrations/codex/hooks.json` does the same for Codex. The DeepSeek Harness
plugin calls the CLI as a subprocess and exposes `agentnavi_context`,
`agentnavi_impact`, `agentnavi_history` and `agentnavi_scan` to the model
(`integrations/deepseek-harness/src/tools.js:31-94`).

The MCP server registers read tools with a read-only annotation
(`src/agentnavi/mcp/server.py:462-489`, `src/agentnavi/mcp/runtime.py:1641-1642`).
The one write, `agentnavi_review_decide`, is registered through the MCP Apps
extension with `visibility=["app"]`, which asks the host to offer it to the
embedded review page and not to the model (`src/agentnavi/mcp/server.py:446-452`).
The page calls it on a button press and then re-lists candidates
(`ui/src/app.ts:19-28`). That path does not rescan, so the decision reaches the
graph at the next scan, which the next prompt's hook runs.

The model's agency over memory is indirect. It writes task history by working,
through the paths in its tool calls and its last message. None of the
model-facing tools writes a concept or a correction. Adapting this to another
host means emitting the same hook JSON keys (`src/agentnavi/hooks.py:53-122`).

## 9. Reliability, Safety, and Trust

**Tombstone: awarded.** A rejection is keyed on the value, not on a record. The
row for `reject_edge` is identified by subject key, relation and object key, and
`reject_concept` by the concept key. The derived rows they act on are recreated
by each scan, and the overlay deletes or deactivates them again
(`src/agentnavi/semantic_overlays.py:310-330`, `:1019-1070`). The committed test
finds a derived `membership depends_on payment` edge, rejects it, rescans,
deletes the database, re-registers the project and rescans, and asserts the
edge is absent each time (`tests/test_replay_benchmark_semantics.py:324-383`).

Three limits on the tombstone. The rebuild commits before the overlays apply, in
a separate transaction, so a concurrent reader can see the re-derived edge
(`src/agentnavi/semantics.py:308`, `src/agentnavi/engine.py:20-23`). The key is
the slug of the concept name, so a provider that names the concept differently
walks past it. And the rejected concept is served on a matching query
([section 6](#6-retrieval-mechanics)).

**Trust state: withheld.** The concept flag `active` with `review_decision` is a
discrete field, and accept, reject, merge and "no files" all set it. The main
read path turns it into a ranking penalty rather than a filter
(`src/agentnavi/query.py:62-65`, `:89-102`), and that is the rubric's line: a
state used for ranking is a score. Edges have no state; a rejected edge is
deleted.

**Bitemporal: withheld.** Rows carry record times only.

**Scope enforced: awarded, with the caller choosing.** Every read binds
`project_id` ([Recorded searches](#recorded-searches)), and a history test
asserts that an edge pointing at another project's file is filtered out of a
task's relations (`tests/vla/test_history_view.py:235-253`). The MCP resolver
takes an explicit `project_id` before the workspace path, so any client can read
any registered project (`src/agentnavi/mcp/project_resolver.py:33-60`). On one
person's machine that is a convenience boundary, not an access control.

**Audit log: awarded.** `semantic-overlays.jsonl` and `events.jsonl` are named,
append-only records of every human correction and every task write. Each line
is written before the database, and neither file is opened except in append
mode (`src/agentnavi/semantic_overlays.py:112-120`,
`src/agentnavi/eventlog.py:135-143`). They record no actor: a correction line
says what and when, not who decided. Neither file is locked, signed or hashed,
and derived layer-2 changes are not logged because they are recomputed.

**Human review: withheld.** Nothing waits. A derived concept or edge is active
and served from the moment a scan creates it; review lists it afterwards and a
decision overrides it (`src/agentnavi/semantic_overlays.py:1200-1263`). The
rubric asks for a memory that waits in a state until someone other than its
producer resolves it. The review surface is real: candidates carry evidence and
the server computes the allowed actions. It is an after-the-fact correction,
which the rubric lists as not a gate.

**Negative eval: awarded**, on the context and history read paths
([section 10](#10-tests-evals-and-benchmarks)).

**Prompt-injection persistence.** A task's summary is the agent's last message
and its title is the user's first line. Both return in later sessions'
context, the summary cut to 120 characters (`src/agentnavi/hooks.py:292-301`,
`:339-357`, `src/agentnavi/query.py:1239-1247`). Nothing marks them as
unverified. The fixed footer tells the model the block is an index and no
substitute for the files (`src/agentnavi/query.py:1255-1261`).

**Data loss and recovery.** The log-first write is the strength. A crash after
the append and before the commit leaves a line the next replay applies, and a
lost database rebuilds from the two logs, which the tests exercise
(`tests/test_replay_benchmark_semantics.py:152-186`). The reverse is the
privacy cost: what a hook captured stays in `events.jsonl` until the user edits
the file by hand.

## 10. Tests, Evals, and Benchmarks

I read the tree statically at the pin. Nothing was installed, built or run, so
nothing here says a test passes.

The suite is large for the size of the code: 238 Python test methods in 43
files and 23 JavaScript cases. Six test directories carry no `__init__.py`
(`tests/benchmark`, `tests/build-verification`, `tests/command-contract`,
`tests/integration`, `tests/integrations`, `tests/mcp`), holding 19 methods. The
CI step is `python -m unittest discover -s tests` (`.github/workflows/ci.yml`),
and of those only `tests.mcp.test_app_resource` is also named explicitly. I did
not run discovery to see whether Python 3.11 collects the rest.

Memory-specific coverage is strongest on durability. The overlay test pins
replacement of a rename by a later rename, an edge rejection that survives a
full rescan and a deleted database, and an accept that restores the edge as
`human-overlay` (`tests/test_replay_benchmark_semantics.py:297-410`). The
layer-3 tests rebuild tasks after deleting the database and backfill legacy
rows (`tests/test_replay_benchmark_semantics.py:152-205`).

The negative assertions that earn the mark are on read paths and are not
vacuous. `test_stale_and_absolute_candidates_never_enter_navigation_wire` maps
an absolute-path file onto a concept and edits a real file. It then asserts the
absolute path is absent from the candidates and the serialised view, while the
edited file is present in the candidates and absent from the reading order
(`tests/vla/test_context_navigation.py:604-648`). The history test asserts by
exact list equality that only the valid edge survives among four, one of them
pointing into another project (`tests/vla/test_history_view.py:235-253`). The
symlink and missing-evidence cases have the same present-here, absent-there
shape (`tests/vla/test_context_navigation.py:238-287`, `:554-573`).

What is not tested: no case rejects a concept and checks the context. The
overlay test asserts on the `edges` table, not on a retrieval result, and no
test names `reject_concept` ([Recorded searches](#recorded-searches)).

The benchmark claim states its limits, and the evidence under it is thin. The README's 75%
figure comes from a test that records 10,000 tokens for a baseline and 2,500
for AgentNavi as constants and asserts the computed reduction is 0.75
(`tests/test_replay_benchmark_semantics.py:256-296`), which the README's
data-boundary note says (`README.md:231-233`). The retrieval half is measured:
recall of three expected files must be 1.0 beside 24 large unrelated documents,
with an estimated-token reduction above 50% against a full scan
(`tests/test_replay_benchmark_semantics.py:207-254`). There is no paper.

## 11. For Your Own Build

### Steal

- **Keep corrections outside the derived store.** A rebuildable index plus a
  separate, value-keyed overlay table re-applied after every rebuild gives a
  tombstone on anything you recompute, and makes deleting the database a repair
  step.
- **Write the log line before the transaction, and replay by event id.** One
  `_in_connection` function called by both the live path and the replayer keeps
  the two from drifting.
- **Re-verify a recommended file on read.** Size, mtime and a bounded hash
  against the scan record cost little and stop the agent being sent to a file
  that changed since indexing.
- **Require physical evidence for an inferred hop.** Letting an inferred
  concept-to-concept relation into the reading order only when a fresh import
  backs it is a cheap brake on graph hallucination.

### Avoid

- **Giving a rejected item the accepted item's rewrite.** If a rejection reuses
  the "human reviewed, confidence 1.0" rewrite an acceptance uses, the rejected
  item looks most trusted to every reader that does not check the flag.
- **A demotion where a filter was meant.** A penalty on one read path and a
  filter on another leaves the state's meaning to whichever path the agent
  takes.
- **Capture with no forget.** An append-only fact log that holds raw prompts
  and shell commands needs a redaction path before it becomes the source of
  truth.

### Fit

This suits one developer who wants a deterministic, inspectable project map
fed by hooks, with no service and no model, and who will occasionally correct
its concept grouping. It is a navigation aid with a task diary, not a store of
facts about the user or the work. Walk away if captured prompts and commands
must be erasable, if several people share one index, or if you want memory the
agent writes on purpose; nothing here lets it.

## 12. Open Questions

- Does `unittest discover -s tests` on Python 3.11 to 3.13 collect the 19 test
  methods in the six directories without `__init__.py`? Running it would settle
  it.
- Do concurrent hook processes interleave lines in `events.jsonl`? The appends
  take no lock, and a prompt line can exceed 8 KB.
- How often does a rejected concept surface in practice? It needs a query that
  matches its label; usage data would tell.
- Is the MIT declaration in the DeepSeek Harness plugin intended, and under
  what text?

## Appendix: File Index

- **Storage and schema:** `src/agentnavi/database.py`, `src/agentnavi/config.py`,
  `src/agentnavi/semantic_relations.py`.
- **Fact logs and replay:** `src/agentnavi/eventlog.py`,
  `src/agentnavi/semantic_overlays.py` (log, overlays, review).
- **Write path:** `src/agentnavi/hooks.py`, `src/agentnavi/tasks.py`,
  `src/agentnavi/registry.py`, `src/agentnavi/scanning.py`.
- **Derivation:** `src/agentnavi/engine.py`, `src/agentnavi/semantics.py`,
  `src/agentnavi/semantic_formats.py`, `src/agentnavi/extractors/`.
- **Retrieval and context:** `src/agentnavi/query.py`,
  `src/agentnavi/history_view.py`, `src/agentnavi/impact_view.py`,
  `src/agentnavi/privacy.py`.
- **MCP and UI:** `src/agentnavi/mcp/server.py`,
  `src/agentnavi/mcp/project_resolver.py`, `src/agentnavi/mcp/runtime.py`,
  `ui/src/app.ts`.
- **Integrations:** `integrations/claude/settings.fragment.json`,
  `integrations/codex/hooks.json`, `integrations/deepseek-harness/src/`.
- **Tests and benchmarks:** `tests/test_replay_benchmark_semantics.py`,
  `tests/vla/test_context_navigation.py`, `tests/vla/test_history_view.py`,
  `tests/contract/test_mcp_semantic_review.py`, `src/agentnavi/benchmark.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E 'DELETE FROM tasks|DELETE FROM events' -- src` — only `src/agentnavi/database.py:543-560`, inside `reset_layer3`, whose one caller is `replay_event_log` with `reset` (`src/agentnavi/eventlog.py:371`); `git grep -n -E 'task_sub\.add_parser' -- src` — start, event, close and list.
- `git grep -n -E 'open\("w"|write_text\(|unlink\(|truncate\(' -- src/agentnavi/eventlog.py src/agentnavi/semantic_overlays.py src/agentnavi/registry.py` — no match; control `git grep -c -E 'open\("a"' -- src/agentnavi/eventlog.py src/agentnavi/semantic_overlays.py` — 1 in each.
- `git grep -n -E 'valid_from|valid_to|valid_at|as_of|bitemporal' -- src` — no match; control `git grep -c -E 'closed_at' -- src/agentnavi/database.py` — 2.
- `git grep -n -i -E 'actor|reviewer|approved_by|decided_by' -- src/agentnavi/semantic_overlays.py src/agentnavi/mcp/server.py` — no match; control `git grep -c -E 'note' -- src/agentnavi/semantic_overlays.py` — 12.
- `git grep -n -E 'reject_concept|review_decision' -- tests` — no match; control `git grep -c -E 'reject' -- tests/test_replay_benchmark_semantics.py` — 4.
- `git grep -n -A3 -E 'FROM (tasks|events|nodes|edges)' -- src/agentnavi/history_view.py src/agentnavi/impact_view.py src/agentnavi/repository_views.py | grep -c project_id` — 38; the `search_nodes` and `context_data` reads in `src/agentnavi/query.py` were read line by line.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|citation|doi\.org' -- ':!*.html' ':!ui/package-lock.json'` — no match, and `git ls-files | grep -i citation` lists nothing; control `git grep -c -i -E 'licen[sc]e' -- pyproject.toml` — 2.
- `git ls-files | grep -i -E '(^|/)(licen[sc]e|copying|notice)'` — `LICENSE` and two third-party notice files; no licence file under `integrations/deepseek-harness/`.

## History

**2026-12-19** — [`8f46e5f09581f772104687f6a5aee9eb34512d40`](https://github.com/CoaseEdge/AgentNavi/commit/8f46e5f09581f772104687f6a5aee9eb34512d40) — first report, at the 0.3.0 release-metadata commit tagged `v0.3.0`, dated 15 September 2026. Four marks: `tombstone`, `scope_enforced`, `audit_log` and `negative_eval`; `trust_state` and `human_review` are withheld with reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, build-time execution in `Makefile` and `src/agentnavi/mcp/setup.py`, unpinned `pyproject.toml` and `requirements-science.txt`, and an `AGENTS.md` addressed to agents, read as data. Read only; nothing installed, built or run.
