---
title: "Stratavell"
eyebrow: "A context engine whose journal, summaries and task state outlive the process and reopen by session id"
description: "A Go context engine for long-running agents that keeps every event in SQLite, summarises in the background, and reopens a session's view after restart."
root: ../..
page_kind: system
source_name: "TobiasLogic/stratavell"
source_url: https://github.com/TobiasLogic/stratavell
archive_name: "TobiasLogic--stratavell"
revision: 94bb1a42608a816ccad6389b983367a809048fca
revision_url: https://github.com/TobiasLogic/stratavell/commit/94bb1a42608a816ccad6389b983367a809048fca
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE with a NOTICE, agreeing with both client packages' manifests and LICENSE files; no rider"
size: "16,200 lines of Go outside tests in 47 files, 9,315 of them in engine/; Python and TypeScript HTTP clients; committed benchmark harness and result files under bench/"
activity: "111 commits from 26 to 30 November 2026, 14 of them pull-request merges, under two author names on one GitHub account; no Co-authored-by trailer; version 0.2.1"
tests: "85 Go test functions in 27 files, plus fuzz and benchmark functions; CI runs go test on Linux, macOS and Windows with the race detector on Linux"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "SQLite session store, read path | engine/retrieve.go:151-197, :241-273, :694-711, :754-783, engine/taskstate.go:300-324 | visibility() loads the agent's descendants and grants inside one session, and allows() refuses any row whose session differs and admits another agent's row only when it is shared, a descendant's or granted; the FTS5 query is prefixed with the session's sid token, every symbol, path, id and vector candidate passes allows(), a content-addressed blob is returned only through a blob_refs row of a visible event, and live task items are selected by session_id and owner_agent or scope shared. Limits: the session id is whatever the caller puts in the URL or MCP flag, and one bearer token reaches every session by design | engine/engine_test.go:308-349, :912-989, server/isolation_test.go:88-108"
  negative_eval: "SQLite session store, read path | engine/engine_test.go:308-349, :352-411, :912-989, server/isolation_test.go:88-108, mcp/isolation_test.go:18-82 | TestCrossSessionIsolation stores a secret tool output in session alpha and asserts beta's memory_get_event and GetArtifact by blob hash return not found while alpha's own reads of the same event and hash succeed; the HTTP test asserts another session's summary lineage is 404 and its memory_expand an error, with the owner's lineage returning 200 in the same loop; the subagent test asserts a sibling's event is not found while the parent reads it. Limits: the search half of TestCrossSessionIsolation loops over hits and passes on an empty result | engine/engine_test.go:328-344, server/isolation_test.go:95-105"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "An immutable event (one message or tool result) in a per-agent stream; summary nodes over contiguous event ranges; versioned task items keyed by kind and key with a provenance tag: user directives and constraints, tool-derived file, test and failure items, model-written plans, decisions, rejected approaches, findings and notes"
  storage: "One SQLite file in WAL mode: events, content-addressed blobs, summaries and summary_sources, views per generation, jobs, task_items, grants, FTS5 docs, symbols, paths, an unused-by-default vectors table, and a deletions table"
  retrieval: "memory_search fuses FTS5 BM25 (AND then OR, common terms pruned), a symbol index, a path index and exact ids by reciprocal rank fusion with small reliability, staleness and recency priors; memory_get_event, memory_expand, memory_query and memory_get_artifact return exact originals under a token budget. A vector arm runs only if an SDK caller supplies an Embedder"
  write: "The host appends every message through the SDK, HTTP or a Unix socket; task items are derived at append time from user and tool messages and written by the model through memory_update_task; in passive MCP mode the model archives notes through memory_archive. Summaries are written by a background scheduler, extractive by default"
  update_delete: "Events are never edited. A task item write with the same kind and key appends a new version and sets superseded_by on the old row, or is stored as status conflict when its provenance ranks lower or its expected_version is stale. DeleteSession removes every row of a session and writes a hashed receipt; Agent.Purge nulls event bodies and has no caller in the tree"
  scoping: "Session id on every row and query; agent id with private or shared scope, descendant visibility and explicit grants within a session; one bearer token reaches every session"
  integration: "Go SDK, HTTP API v1 over TCP or a Unix socket, an MCP server over stdio that is passive by default and bound to one session and agent by flags, Python and TypeScript clients, Anthropic, OpenAI-compatible and Ollama request renderers"
  background: "A per-agent FIFO scheduler with round-robin service, rate gates, retries and a stricter retry; jobs are rows, requeued or abandoned at restart, and a finished summary publishes only if its sources are still where it expects them"
  trust: "Provenance tags user, tool, model, system ranked for overwrite; conflicts are stored and shown to the model with a label, not withheld; archived and retrieved text is wrapped and labelled as data, not instructions"
  strengths: "A restart rebuilds the same context byte for byte; summaries publish by compare-and-swap at request boundaries; a cache-aware layout measured against its own ablation; scope checks on every read path including content-addressed blobs and hash prefixes; committed raw benchmark rows that recompute to the published means"
  risks: "Model notes archived through MCP are indexed and labelled as tool observations; no path retracts a pinned user directive; conflicts reach the prompt; Purge has no caller, no test and no receipt; the benchmarks measure one run's compaction, not recall across runs"
---

## 1. Executive Summary

Stratavell is a Go context engine for long-running agents. It keeps every
message and tool output in an immutable SQLite journal and builds each model
request as a view of it: recent turns verbatim, older ones summarised in the
background, user instructions pinned, and the rest retrievable by id. The view,
the summaries and a versioned task state are rows, so reopening a session id
after a restart rebuilds the same context, and an MCP host that restarts on the
same session reads its earlier archive back. The notable part is the engineering
of that view: publication by compare-and-swap, a cache-aware layout, and scope
checks on every read path. The weak part is the memory inside it: provenance
labels the model can launder, and no way to retract a standing instruction.

The engine never calls the primary model. Its own benchmarks compare
compaction strategies within one generated session; nothing in the tree
measures what a later run gains from an earlier one. The README states that
real coding-task success has not been evaluated, and `docs/limitations.md`
lists the reconstructed baselines and simulated costs.

**Licence.** Apache-2.0 in `LICENSE`, with a `NOTICE` and a generated
`THIRD_PARTY_NOTICES.md` for release binaries; the Python and TypeScript
clients carry the same licence in their manifests and files. Nothing restricts
use. `SECURITY.md` asks for private reports through GitHub's advisory form.

## 2. Mental Model

Three kinds of row outlive the process, and only one of them can turn out to be
false in the way this atlas asks about.

**Events are a record of what happened.** A user message, an assistant message
or one tool result becomes an event with a per-agent sequence number and a
SHA-256 of its canonical JSON (`internal/store/schema.go:44-72`). Events are not
edited. They leave only through `DeleteSession`, or through `Agent.Purge`, which
nulls the body and keeps the id, sequence and hash (`engine/lifecycle.go:163-209`).

**Summaries are derived and replaceable.** A leaf summary covers a contiguous
event range of one agent; a condensed node covers adjacent nodes. Each has a
`state` (`pending`, `published`, `superseded`, `stale`) and a `validation`
field (`internal/store/schema.go:87-110`). These states describe whether a node
still fits the frontier, not whether its text is true. A summary that fails
validation becomes a deterministic pointer node listing the event ids it
covers.

**Task items are claims with an identity.** Each has a `kind`, a `key`, a
`status`, a `provenance` and a `version` (`internal/store/schema.go:157-177`).
Every user message becomes a `directive`, the first one also a `goal`; tool
results produce `file`, `test` and `failure` items; the model writes `plan`,
`decision`, `rejected`, `finding`, `note`, `symbol` and `goal` items through
`memory_update_task` (`engine/taskstate.go:149-239`, `:326-350`). A finding
such as *"parser.go:88 uses < instead of <="* can be wrong, and is the part of
the store this report treats as memory.

A task item moves in one way. A write with the same kind and key either appends
the next version and points the old row's `superseded_by` at it, or is stored
beside it with status `conflict`. It is a conflict when its provenance ranks
below the current holder's (`system` 5, `user` 4, `tool` 3, `model` 2,
`inferred` 1), except for file, test and failure items, or when its
`expected_version` is stale (`engine/taskstate.go:48`, `:93-140`). A conflict
row is not used as the current value for supersession. It is still rendered
into the prompt, tagged *"CONFLICT: disagrees with another entry for the same
key; check provenance"* (`engine/taskstate.go:398-447`).

Nothing retracts a directive or constraint. `UpdateTask` refuses those kinds
from the model (`engine/taskstate.go:50`, `:327-329`), and the only writers are
the append path and `AddConstraint`. The README's example instruction,
*"Never edit vendor/"*, therefore stays pinned for the life of the session, and
a later message relaxing it is pinned beside it rather than over it
(`engine/view.go:422-465`).

```mermaid
%% caption: Stratavell's write paths into one SQLite session, the two outcomes of a task-item write, and what a later run reads back after a restart
flowchart TD
  subgraph writers["Writers into one session"]
    direction TB
    u["User message:<br/>directive pinned,<br/>first is also a goal"]
    t["Tool result:<br/>file, test and<br/>failure items"]
    m["memory_update_task:<br/>plan, decision,<br/>finding, note"]
    ar["MCP memory_archive:<br/>model note stored<br/>as a tool result"]
    u ~~~ t ~~~ m ~~~ ar
  end
  writers --> j["Immutable journal<br/>rows keyed by session,<br/>agent and seq"]
  j --> put{"putTask: same<br/>kind and key held?"}
  put -->|"rank equal or higher"| sup["New version;<br/>old row superseded_by"]
  put -->|"rank lower or<br/>stale version"| conf["Row kept with<br/>status conflict"]
  j --> bg["Background leaf and<br/>condense summaries"]
  bg --> pub{"Sources still<br/>at the frontier?"}
  pub -->|"yes"| dag["Published in a<br/>new view generation"]
  pub -->|"no"| stale["Marked stale,<br/>never rendered"]
  sup --> re["Restart: OpenSession<br/>same id reloads view,<br/>items and jobs"]
  conf --> re
  dag --> re
  re --> ctx["Next request: summaries,<br/>pinned directives, task<br/>state, conflicts labelled"]
  re --> srch["memory_search: sid token<br/>and visibility per row;<br/>archived notes ranked as<br/>tool observations"]
  srch ~~~ del
  del["DeleteSession: rows<br/>removed, hashed receipt<br/>in deletions"]
```

## 3. Architecture

A Go module with no cgo, 16,200 lines of Go outside tests. `engine` is the SDK (journal, views, masking, summary
DAG, scheduler, assembler, task state, retrieval, memory tools, deletion,
verification); `internal/store` holds one writer connection and a read pool
over pure-Go SQLite; `summarize` provides an extractive summarizer and an LLM
one; `server`, `mcp` and `cmd/stratavell` expose it (`docs/architecture.md`).
The engine imports none of the adapters or servers.

Everything durable is one SQLite file: the schema is a single migration
(`internal/store/schema.go:9-255`). The engine reopens state lazily. Opening the
engine requeues jobs left `running` and abandons any past `max_attempts`
(`engine/engine.go:168-175`). Opening a session reads its stored policy
(`engine/engine.go:189-241`). Opening an agent loads the newest view generation,
its frontier summaries and every event past the boundary, then rebuilds queued
jobs from the current view or marks them abandoned (`engine/view.go:33-125`,
`engine/sched.go:493-540`).

What does not survive a restart: the scheduler's in-memory queue (rebuilt from
`jobs`), the token calibration ratio, which a fresh `tokens.NewCalibrator()`
replaces, and the per-turn retrieval loop state (`engine/engine.go:374-394`).

### Deployment and ergonomics

One static binary, a Docker image, or `go install`. `stratavell serve --db
demo.db` listens on `127.0.0.1:7077` and refuses a non-loopback address without
a bearer token; `stratavell mcp` serves stdio. No API key, embedding model or
external database is needed: the default summarizer is extractive
(`cmd/stratavell/main.go:180-181`). The store is SQLite, inspectable with
`stratavell inspect`, `show`, `search` and `verify`, which re-hashes every event
and checks summary lineage. One process per database file.

## 4. Essential Implementation Paths

- **Capture.** `Agent.Append` validates tool pairing, infers a content type,
  computes a log digest, symbols, paths and a preview, writes blobs, the event,
  path and symbol rows and task items in one transaction, then queues indexing
  (`engine/append.go:131`). Indexing is a background goroutine; search waits up
  to 250 ms for it.
- **Task state.** `extractTaskState` derives items from user and tool events;
  `putTask` decides supersession or conflict (`engine/taskstate.go:93-140`,
  `:149-239`).
- **Consolidation.** Leaf jobs cover the oldest raw events outside the recent
  window; condense jobs merge runs of frontier nodes. `publishReady` appends a
  leaf only if it starts at `boundary + 1`, upgrades a pointer only over the
  exact same range, and condenses only an unchanged run of nodes, marking
  anything else stale (`engine/view.go:295-350`). `commitView` writes the new
  generation and the state changes in one transaction (`engine/view.go:206-245`).
- **Assembly.** `Agent.Assemble` publishes ready results under the agent lock,
  measures the parts, starts a masking epoch at the aggressive threshold, runs
  the emergency ladder at the emergency threshold, and builds the message list
  with cache breakpoints (`engine/assemble.go:118`, `:408-494`).
- **Retrieval.** `Search` gathers FTS5, symbol, path, id and optional vector
  candidates under `visibility`, then fuses them (`engine/retrieve.go:213-273`,
  `engine/extend.go:130-166`).
- **Deletion.** `DeleteSession` runs sixteen `DELETE` statements for a session,
  garbage-collects orphan blobs and writes a `deletions` row
  (`engine/lifecycle.go:100-153`); the CLI vacuums afterwards by default
  (`cmd/stratavell/main.go:428-459`).
- **Integration.** Nine memory tools (`engine/tools.go:17-28`), handled in
  `handleTool` (`engine/tools.go:121-252`); the MCP server adds
  `memory_archive` in passive mode (`mcp/mcp.go:56-66`, `:160-192`).

## 5. Memory Data Model

Every row carries `session_id`. Events, summaries, paths, symbols and docs also
carry `agent_id`; events and docs carry `scope` (`private` or `shared`);
`grants` lists event ids handed to an agent (`internal/store/schema.go:179-186`).
Task items carry `owner_agent` and `scope`. Sessions have a `project` column
that no read path filters on.

Provenance is explicit. A task item's `provenance` is set by the writer, never
by the caller: the append path stamps `user` or `tool`, `UpdateTask` stamps
`model`, and subagent completion stamps `system` (`engine/taskstate.go:336`,
`engine/multiagent.go:141-189`). `inferred` is ranked and documented in the
rendered note, and no writer produces it.

Time is one clock. Events have `ts`; summaries and task items `created_at`.
Nothing records when a decision or finding was true as distinct from when it
was written.

Versions are kept. A superseded task item stays in the table with
`superseded_by` set; `liveTaskItems` and `memory_get_task_state` return only
rows with `superseded_by IS NULL` (`engine/taskstate.go:300-324`), so the
history is readable with SQL and not through a tool.

## 6. Retrieval Mechanics

Retrieval is tool-mediated. The model calls `memory_search`, which runs an
AND query over FTS5 with porter stemming, then an OR query when fewer than 12
chunks match, after dropping terms present in more than 5% of chunks. Symbol,
path and exact-id lists join it, and reciprocal rank fusion with k = 60 merges
them (`engine/extend.go:130-166`). The priors are small: a candidate with
reliability 2 is multiplied by 0.97 and one below by 0.94, a file read whose
file was written later by 0.9, and the agent's own recent events rise by up to
3%.

Reliability comes from the event's role: user and tool rows are 3, assistant
rows 1 (`engine/index.go:289-299`). Each hit is labelled `tool observation`,
`user message`, `assistant message (model-generated)` or `derived summary`
(`engine/retrieve.go:445-456`). Results are snippets with ids under a token
budget, and an identical request repeated while its result is still in context
is answered with a pointer to it (`engine/tools.go:61-108`).

Evidence also arrives without a call. Once anything has been summarised or
masked, `refreshEvidence` searches with the latest user message as the query
and injects the top hits not already in context, with their provenance labels,
after the last cache breakpoint (`engine/lifecycle.go:15-75`). Every block is
wrapped as archived data.

## 7. Write Mechanics

The host appends every message; the agent blocks only on the transaction. A
small event appends in under a millisecond with `fsync` per commit, by the
project's own measurement; a 160 KB log took about 36 ms
(`docs/limitations.md`). Indexing is asynchronous, so a new event is
searchable within the 250 ms the search waits.

Summaries are deferred. Background compaction starts at 75% of effective
capacity and aims for 55%; nothing is summarised until the agent has called
`assemble` at least once, so a passive MCP host gets no summaries
(`CHANGELOG.md`, v0.2.0). A finished summary appears at the next `Assemble`,
never mid-request. No pass rewrites the whole store: jobs cover the oldest raw
range or the oldest run of frontier nodes.

The model writes task items through `memory_update_task` with a free-text
`status`; the default is `open`. In passive MCP mode it archives notes,
findings and decisions with `memory_archive`, which appends a synthetic
assistant tool call and a tool result carrying the note
(`mcp/mcp.go:160-192`). That second event has the tool role, so the index
stores it at reliability 3 and search labels it `tool observation`, the label
the task-state note calls *"tool (verified observation)"*. A model's own note
from an earlier run therefore comes back ranked and labelled as a tool's output.

### Operational cost

Per turn the engine adds a fixed engine notice, the published summaries,
pinned instructions and a task-state snapshot, all inside a budget it enforces.
The summaries and snapshot sit in the cached prefix and change only when the
frontier changes; task-state changes and evidence go in the last user message,
after the final breakpoint (`engine/assemble.go:476-493`). The project's
ablation puts the cost of the other order at $11.25 against $5.50 per
generated 64k session, with cache hit rates of 50.3% and 77.8%.

## 8. Agent Integration

Full integration routes every request through `assemble`: the host sends the
rendered body to its provider, reports usage, and appends the reply. The Go
`agentloop.Step` does one such turn. Over HTTP the same loop is under
`/v1/sessions/{sid}/agents/{aid}/` (`server/server.go:84-109`).

Passive integration is the MCP server. It is bound to one session and agent by
flags, defaulting to session `default`, agent `mcp` and passive mode
(`cmd/stratavell/main.go:252-254`), and it cannot see or compact the host's
context. Its cross-run memory is the archive: a host restarted on the same
session and database searches what it archived before.

Subagents get a protected handoff brief, not the parent transcript. Children
see their own events, shared items and grants; parents see descendants';
siblings see nothing of each other's (`engine/multiagent.go:28-97`).
`Complete` records findings as shared model items and grants the parent the
child's evidence.

## 9. Reliability, Safety, and Trust

**Scope.** Every read path checks the session and the agent. The FTS5 query
carries a hashed session token, and every candidate passes `allows`, which
refuses a foreign session and admits another agent's row only when shared, a
descendant's or granted (`engine/retrieve.go:151-197`, `:241-273`). Blobs are
content-addressed across sessions, and `visibleBlob` returns one only through a
`blob_refs` row of a visible event in the caller's session
(`engine/retrieve.go:754-783`). A refused id gets the same not-found answer as a
missing one. `memory_get_summary_lineage` lacked the check for summary ids
until commit `0b3acbd7a34ee733f62d4fafacdeb8b40976e5b5` on 28 November 2026,
and three committed tests pin it.

**Authentication.** A bearer token, when set, reaches every session; there are
no per-session credentials, which `SECURITY.md` states as the threat model.
The session id in the URL is the scope.

**Provenance.** The task-item rank stops a model write from overwriting a user
directive, and tool output never creates a constraint
(`engine/engine_test.go:514-553`). The archive path above is the gap: a
model-authored note is ranked and labelled as a tool observation.

**Trust state, withheld.** `status = 'conflict'` is a discrete stored state,
and two reads exclude it when choosing the current version
(`engine/taskstate.go:103`, `:276`). The read that builds the prompt does not:
`liveTaskItems` has no status predicate, and `renderTaskState` prints the
conflict with a warning (`engine/taskstate.go:300-324`, `:429-431`). The model
is told the row disagrees and is shown it anyway, so nothing is withheld from
being acted on.

**Audit log, withheld.** `DeleteSession` writes a `deletions` row with a
truncated hash of the session id and the counts removed
(`engine/lifecycle.go:145-147`), a receipt that keeps no content. It is the only
writer of that table. `Purge` deletes index rows and nulls bodies with no
receipt, summary state changes overwrite in place
(`engine/view.go:224-236`), and a superseding task write is an `UPDATE` of
`superseded_by`. Purge has no caller and no test in the tree, and
`docs/architecture.md` calls both removals *"explicit and logged"*.

**Human review, tombstone, bitemporal, withheld.** No state waits for a person.
`rejected` is a kind of model note (*"Rejected approaches"*), not a record
that blocks re-assertion of a value. No field holds valid time.

**Durability.** `TestCrashRecovery` kills a child process at three points
mid-run and checks the reopened store, `Verify` re-hashes events, and
`TestDeterministicReplayAfterRestart` closes the engine and asserts the
reopened agent assembles the identical request (`engine/engine_test.go:482-511`).
The crash test is skipped under `-short`, so the macOS and Windows CI jobs do
not run it.

## 10. Tests, Evals, and Benchmarks

85 Go test functions in 27 files, plus fuzz and benchmark functions. The
memory-relevant ones: cross-session isolation for events, blobs and hash
prefixes (`engine/engine_test.go:308-349`, `engine/retrieval_test.go:186-230`),
summary lineage and expansion across sessions and siblings over the engine,
HTTP and MCP (`engine/engine_test.go:912-1032`,
`server/isolation_test.go:88-108`, `mcp/isolation_test.go:18-82`), subagent
visibility (`:352-411`), deletion completeness with a check that another
session survives (`:672-698`), and restart replay. Most negative cases carry a
positive control on the same fixture; the search loop in
`TestCrossSessionIsolation` does not and passes on an empty result.

No test calls `Purge` or `UpdateTask`, or exercises a task-item conflict.

The benchmark harness under `bench/` replays generated 300-turn coding sessions
against eight strategies and eleven ablations with a simulated Anthropic cache.
I recomputed the 64k component-matched means from
`bench/results/2026-11-30/matched64k/runs.jsonl` with my own script:
Stratavell $5.50 ± 0.27, async progressive summaries with retrieval
$13.48 ± 0.25, sync with retrieval $11.52 ± 0.58, matching the README. Every
figure measures one session's compaction; none measures recall in a later run.

Two LOCA-bench agent studies are committed with protocols frozen before the
runs (`bench/review/protocol-agent-loca-v2.md`). In v2, 13 runs passed among
60, split 3, 4, 3 and 3 across trim, trim with files, compact and Stratavell
with export; every McNemar p-value was 1, and the write-up calls the comparison
inconclusive (`docs/agent-test-v2.md`).
No paper of the project's own is in the tree or linked from the README;
`docs/research/README.md` records which published work each mechanism came
from.

## 11. For Your Own Build

### Steal

- **Publish background results by compare-and-swap at the request boundary.**
  A leaf appends only at `boundary + 1`, a condense only over an unchanged run,
  everything else is stale; a running request never changes.
- **Persist the view generation, not just the data.** Storing the frontier per
  generation is what makes a reopened session assemble the same bytes.
- **Rank provenance for overwrite and store the loser.** A lower-ranked write
  becomes a conflict row rather than a silent overwrite or a silent drop.
- **Scope content-addressed storage by reference.** Deduplicate blobs globally,
  resolve them only through a reference row the caller can see, and answer
  refusals exactly like misses.
- **Put what changes every turn after the last cache breakpoint,** and measure
  the alternative layout as an ablation.

### Avoid

- **Storing a model's note through the tool-result path.** The role decides
  the label and the ranking; give self-authored notes their own role.
- **Rendering a conflict into the prompt.** A labelled disagreement is still in
  the context the model acts on; filter it, or show only the holder.
- **Pinning every user message with no retraction verb.** Standing
  instructions need a way to end.
- **A retention verb with no caller and no receipt** while the documentation
  says removals are logged.

### Fit

This is a context engine whose durable store happens to make it a memory. It
suits a team that owns its agent loop, wants predictable cost and exact
recovery within long tasks, and will reopen the same session id across process
restarts. As a cross-project memory it is thin: no extraction across sessions,
no correction of a finding except by writing the same key again, and scope that
is whatever id the caller names. A multi-tenant service needs its own
authentication in front. A store of facts about a user is a different design
from this one.

## 12. Open Questions

- Should `memory_archive` content carry a provenance of its own, so a later
  search does not label it a tool observation?
- Is `Agent.Purge` meant to reach the HTTP API or CLI, and will it write a
  `deletions` row?
- Is there a planned way for a user to retract a pinned directive, or to
  resolve a conflict row?
- Does anyone run one session id across many host runs in practice, and how
  does the pinned-directive budget behave there?

## Appendix: File Index

- **Storage and schema:** `internal/store/schema.go`, `internal/store/store.go`,
  `internal/store/blob.go`, `docs/schema.md`.
- **Write path:** `engine/append.go`, `engine/taskstate.go`, `engine/index.go`,
  `mcp/mcp.go` (`archive`).
- **Retrieval:** `engine/retrieve.go`, `engine/extend.go`, `engine/query.go`,
  `engine/tools.go`.
- **Context assembly:** `engine/assemble.go`, `engine/view.go`,
  `engine/render.go`, `engine/emergency.go`, `engine/lifecycle.go`
  (`refreshEvidence`).
- **Background work:** `engine/sched.go`, `engine/plan.go`, `engine/summary.go`,
  `summarize/summarize.go`.
- **Lifecycle and deletion:** `engine/engine.go`, `engine/lifecycle.go`,
  `cmd/stratavell/main.go`.
- **API and MCP:** `server/server.go`, `mcp/mcp.go`, `docs/openapi.yaml`.
- **Tests and benchmarks:** `engine/engine_test.go`, `engine/retrieval_test.go`,
  `engine/crash_test.go`, `server/isolation_test.go`,
  `mcp/isolation_test.go`, `bench/`, `docs/benchmarks.md`,
  `docs/agent-test-v2.md`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -i -E 'tombstone|blocklist|denylist' -- '*.go'` — no match; control `git grep -n -i -E 'superseded_by' -- '*.go'` — 6 lines.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until|as_of|effective_at' -- '*.go'` — no match; control `created_at` — 31 lines.
- `git grep -n -i -E 'approve|approval|pending_review|needs_review' -- '*.go'` — no match; control `conflict` — 21 lines.
- `git grep -n 'INSERT INTO deletions' -- '*.go'` — one writer, `engine/lifecycle.go:147`.
- `git grep -n -E '\.Purge\(' -- '*.go'` — no match, tests included; control `git grep -n -E '\.DeleteSession\(' -- '*.go'` — `cmd/stratavell/main.go:446`, `server/server.go:201` and tests.
- `git grep -n 'ProvInferred' -- '*.go'` — the constant and the rank map only (`engine/taskstate.go:44`, `:48`).
- `git grep -n 'kindDirective' -- '*.go'` — one writer, `engine/taskstate.go:188`; the rest are reads.
- `git grep -n 'insertTaskItem(' -- '*.go'` — the definition only (`engine/taskstate.go:86`); `insertTaskItemSession` is the live writer.
- `git grep -n "status != 'conflict'" -- '*.go'` — `engine/taskstate.go:103`, `:276`; `liveTaskItems` at `:300-324` has no status predicate.
- `git grep -n -i 'embedder' -- cmd server mcp` — no match; control `git grep -n -i 'Summarizer' -- cmd` — 28 lines.
- `git grep -n -w 'project' -- engine server mcp` — the column is written and read into the `Session` struct (`engine/engine.go:185-232`) and accepted by the HTTP request type (`server/server.go:170`); no query filters on it.
- `git grep -n -E 'statusConflict|ErrVersionConflict' -- '*_test.go'` — no match; control the same pattern outside tests — 10 lines. `git grep -n -E 'UpdateTask|memory_update_task' -- '*_test.go'` — one line, a tool-name list (`engine/retrieval_test.go:557`).
- `git grep -n -E 'OpenSession' -- bench` — one call, `bench/strategies.go:155`, opening session `bench` once per run on a fresh database file; `git grep -n -i -E 'reopen|restart' -- bench` — LOCA protocol prose only. No harness under `bench/` reopens a session in a second run.
- `git ls-files | grep -c -i 'citation'` — 0; `git grep -n -i -E 'bibtex|@article|@misc|citation' -- README.md docs` — two lines in research notes about other papers; the project's own paper is not in the tree.
- `git ls-files | grep -c -E '_test\.go$'` — 27; `git ls-files | grep -c -E '^bench/'` — 572.
- `git log --format=%B | grep -c -i 'co-authored-by'` — 0; control `git log --format=%B | grep -c -i 'merge pull request'` — 14.

## History

**2026-12-15** — [`94bb1a42608a816ccad6389b983367a809048fca`](https://github.com/TobiasLogic/stratavell/commit/94bb1a42608a816ccad6389b983367a809048fca) — first report, at a README commit dated 30 November 2026, after the v0.2.1 release the same day. Admitted because the journal, summaries and model-written task items persist in SQLite and a session reopened after a restart, or an MCP host restarted on the same session, reads them back. Two marks, `scope_enforced` and `negative_eval`. The history is 111 commits over five days: 39 on 26 November, the first adding 11,670 lines in 38 files at 09:48 and the next 2,943 lines twelve minutes later, then 14 merged pull requests; no commit carries a co-author trailer. Screened before reading: `server.json` is an MCP manifest, `clients/typescript/package.json` runs at build time. Read with `git grep` and `sed`; nothing installed, built or run. I recomputed the benchmark means from committed rows with my own script.
