---
title: "Kagura Memory Cloud"
eyebrow: "Self-hosted multi-tenant MCP memory on Postgres and Qdrant"
description: "A self-hosted FastAPI MCP server keeping three-layer memories in Postgres and Qdrant, with workspace and context isolation, a revision log, and supersession that shadows."
root: ../..
page_kind: system
source_name: "kagura-ai/memory-cloud"
source_url: https://github.com/kagura-ai/memory-cloud
archive_name: "kagura-ai--memory-cloud"
revision: 001f128de90110402cb51a92b87eb075955c4873
revision_url: https://github.com/kagura-ai/memory-cloud/commit/001f128de90110402cb51a92b87eb075955c4873
analyzed_at: 2026-12-16
licence: "Apache-2.0 (LICENSE); the Claude Code and Codex plugin manifests say MIT"
size: "311,663 lines of Python in backend/src, of which services/memory_service.py is 12,380; a 157,549-line Next.js dashboard beside it"
activity: "1,742 commits on main by 6 contributors, 28 March – 16 December 2026"
tests: "22,818 Python test functions in 1,749 files, 618,165 lines"
capabilities: "bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  bitemporal: "every memory row — a caller-stated event time and event days beside the record clocks, both filterable on recall | backend/src/models/memory.py:586-621; backend/src/utils/observed_at.py:113-130; backend/src/db/qdrant.py:516-582; backend/src/models/memory.py:874-970 | `observed_at` is a generated column over `details.observed_at`, commented as the time the fact held or the event happened, and `event_start`/`event_end` are the event's own days resolved from `details.event_phrase`; `_build_date_filter_conditions` applies `observed_after`/`observed_before` and `event_after`/`event_before` in the same Qdrant filter as `created_after`/`updated_before`, and `memory_revisions` stamps record time per version | backend/tests/db/test_observed_filters.py; the event time is a point the caller supplies, NULL otherwise, and nothing closes it when a later memory supersedes the fact"
  scope_enforced: "workspace, context and (in a private context) user keys on every memory row and Qdrant point, applied as must-conditions on both retrieval arms | backend/src/models/memory.py:253-265; backend/src/db/qdrant.py:608-701, :1043-1048, :1746-1751; backend/src/repositories/memory.py:859-867 | `_build_search_filter` puts `workspace_id` and `context_id` (MatchAny for cross-context recall) into a Qdrant `Filter(must=...)`, adds `user_id` (or the caller's linked accounts) unless the context is shared, and serves both the dense and the BM25 sparse query; both search functions refuse to run without all three keys. The deterministic pinned lane filters `workspace_id` and `context_id` in SQL | shared contexts drop the user predicate by design, so every member reads every member's memories; the supersede-shadowing join is not user-scoped, while writing a `supersedes` edge requires owning both memories"
  audit_log: "a trigger-enforced append-only table of memory operations, including remember, update and forget, for agent-bound credentials and, by setting, for people | backend/src/models/memory_access_event.py:1-21; backend/alembic/versions/e66_1278_memory_access_events.py:86-128; backend/src/services/memory_access_event_writer.py:525-688; backend/src/services/memory_service.py:1922, :2707, :9182 | `memory_access_events` rows carry operation, outcome, memory_id, agent or credential id, session and trace ids, written on an independent session; a BEFORE UPDATE OR DELETE trigger and a BEFORE TRUNCATE trigger raise on anything but a five-column erasure carve-out (`f82_3165_mae_people.py`). `remember`, `update` and `forget` each emit on their success path | people are written only when `MEMORY_ACCESS_EVENTS_PEOPLE` is `denies` or `all`, and `.env.example` leaves it `off`; rows hold ids and hashes, not the changed text; the writer is fail-open with a 0.5 s deadline"
  negative_eval: "an external-tier context's memories must not come back from a trusted-only recall, beside a trusted memory that must | backend/tests/integration/test_recall_trust_tier_filter_e2e.py:161-211; .github/workflows/ci.yml:352-523 | three memories in Postgres (a trusted manual row, an external connector row, and an external manual row that only the context-level check catches); `recall(filters={'trust_tier':'trusted'})` must equal exactly the trusted row and must not contain either external row, and the unfiltered companion case asserts all three return. Runs in the sharded CI integration job, which has Postgres and Qdrant | the search backend is stubbed, so this asserts the hydration predicate, not Qdrant filtering; the cross-workspace and cross-context cases in backend/tests/test_single_collection_isolation.py:257-399 skip without OPENAI_API_KEY, which ci.yml does not set"
stack_storage: "postgres, qdrant, lancedb"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory row with three layers (summary, context_summary, content plus details JSON), a free type string, importance and confidence floats, tags, source_type, delivery_mode (on_recall, always, on_trigger), a working or persistent lifecycle, a version number, and an optional event time and event days"
  storage: "Postgres holds the rows, a memory_revisions log of prior values, and a neural_memory_edges table; Qdrant holds one collection per embedding model with a dense vector and a Sudachi-tokenized BM25 sparse vector per memory, isolated by payload; an embedded LanceDB backend is a preview alternative"
  retrieval: "recall fuses normalized dense and BM25 scores 60/40 by default (RRF optional), hydrates from Postgres, drops superseded memories, folds judge-verified older versions under the later one, optionally reranks, and filters on record time and event time; load_pinned is an unranked SQL scan of always memories; explore walks the edge graph"
  write: "Explicit: the agent calls remember or update_memory over MCP, or REST. The row and its revision commit with embedding_status pending before the call returns; embedding and the Qdrant upsert run in a background task with a 30-second retry sweep"
  update_delete: "update_memory overwrites in place and logs the prior values; supersedes edges shadow an older memory out of default recall; forget soft-deletes, removes the Qdrant point and can be restored, and a daily sweep hard-deletes soft-deleted rows after 30 days. Maintenance deletes duplicate merges, expired stored turns and, opt-in, over-capacity Free workspaces. No tombstone keyed on content"
  scoping: "workspace_id, context_id and user_id on every row and point, all three required on the search path; shared contexts drop the user predicate; a supersedes edge needs both memories to be the caller's own; agent-bound keys add subtractive per-context and per-type bindings"
  integration: "Streamable-HTTP MCP server with 73 tools, a REST API, a Next.js dashboard, and Claude Code and Codex plugins whose hooks fetch tool guardrails stored as memories"
  background: "Embedding sweep every 30 seconds, hourly edge decay, a daily hard-delete sweep of soft-deleted rows, an orphan-vector sweep, and either the opt-in LLM Sleep Maintenance (dedup merge, re-evaluation, consolidation, optional supersede apply, all undoable) or, when SLEEP_ENABLED is unset, a legacy daily task that only promotes working memories by rule"
  trust: "A context-level trust_tier stamped external only by connector provisioning, excluded by an opt-in recall filter and always by the bootstrap lanes; supersede suggestions optionally labelled by an LLM judge, accepted only by the owner of both memories; contradicts edges annotate and hide nothing"
  strengths: "Isolation keys required on every search call and asserted by tests; one chokepoint per predicate (pinned, guardrail, resource-owned) shared by readers and every automated pass; supersede suggestions with a judge verdict, an accept verb and a similarity-keyed dismissal; a per-memory revision log with session rollback; append-only audit enforced in SQL"
  risks: "The pinned lane ignores supersedes edges; the audit table records people only when a setting is raised and operation history only on entitled plans; the judge is off by default, so suggestions rest on cosine 0.85; the scope-boundary tests with positive controls skip in CI"
---

## 1. Executive Summary

Kagura Memory Cloud is a self-hosted, multi-tenant memory server for AI agents:
FastAPI over Postgres and Qdrant, exposed as a Streamable-HTTP MCP server, a
REST API and a Next.js dashboard. What is notable is boundary discipline and
correction that shadows instead of deleting. What is weak is the pinned lane
injected every turn, which ignores supersession, and an audit trail that
records people only when an operator asks it to.

A memory is a three-layer row (summary, context summary, full content) that
the agent writes explicitly with `remember` and finds with hybrid
dense-plus-BM25 `recall`. Every edit bumps a version and logs the overwritten
values, so any version can be read back and a session's writes rolled back. A
memory may carry an event time and event days, filterable beside its record
time.

Every search call must carry workspace, context and user keys. Predicates such
as "pinned", "tool guardrail" and "resource-owned" are defined once and reused
by the reader and by every automated pass. A server-detected near-duplicate
surfaces as a supersession suggestion; an optional LLM judge labels the pair,
and recall folds a verified older version under the later one. The agent
accepts a suggestion only when it owns both memories, or dismisses it, and the
dismissal reopens only if the similarity moves.

The judge is off by default, so out of the box a suggestion rests on cosine
0.85 alone. No maintenance pass deletes a memory for being stale or
unsurfaced: the scheduled deletions purge rows already forgotten, merge
duplicates under Sleep, expire stored turns, and carry out account erasures.

Four marks: `bitemporal`, `scope_enforced`, `audit_log` and `negative_eval`.
Section 9 names the three withheld and why.

**Licence.** The plugin manifests contradict the licence file. `LICENSE` grants
Apache-2.0, copyright Kagura AI, Inc., and `CONTRIBUTING.md:304` takes
contributions under it, while `.claude-plugin/plugin.json:11` and
`plugins/kagura-memory/.codex-plugin/plugin.json:11` declare MIT for the
plugin, whose directory holds no licence file of its own. A reader taking the
plugin alone has two grants and the text of one.

`server.json` points at a hosted endpoint, `memory.kagura-ai.com`; this report
covers only the code in the tree.

## 2. Mental Model

A memory is what an agent or person chose to store. It becomes a belief the
moment `remember` commits the row with `scope='working'` and
`embedding_status='pending'`, together with a `created` revision
(`backend/src/services/memory_service.py:1505-1515`, `:1841-1845`). It becomes
findable by `recall` once a background task has embedded it and upserted the
Qdrant point; `reference` by id works at once. It becomes `persistent` when a
promotion rule fires, or immediately when written with `delivery_mode='always'`,
which also puts it in the pinned lane loaded every turn (`:1873-1876`). A
context owner can also let clients store whole conversation turns, which are
kept out of the automated passes (`backend/src/services/turn_store.py:1-25`).

**Supersession hides and does not delete.** A `supersedes` edge from a later
memory to an earlier one removes the earlier one from recall's candidate pool
before the top-k slice, provided the superseding memory is not soft-deleted
(`memory_service.py:4946-5067`). Deleting the edge or the superseder restores
it, and `include_superseded=true` returns it. Writing the edge, by
`create_edge`, `update_edge` or `remember(supersedes=...)`, requires both
memories to be the caller's own (`backend/src/services/edge_service.py:205-234`).
A `contradicts` edge never hides anything; both sides are annotated for the
caller to arbitrate.

**The server proposes, an optional judge labels, and the agent decides.** At
embedding time the nearest same-context neighbour at cosine 0.85 or more is
stored in a server-only `supersede_candidate` column (`memory_service.py:9845-9864`,
`:10243`). With `SUPERSEDE_VERIFY_MODE=llm` the threshold drops to 0.75 and an
LLM judge labels the pair `supersedes`, `parallel` or `unclear`, with a
confidence and a reason, keyed on fingerprints of both texts
(`backend/src/services/supersede_verify.py:1-58`). A `parallel` pair is kept and
not surfaced. A verified `supersedes` pair folds the earlier version under the
later one in recall, listed in `folded` rather than returned
(`memory_service.py:5069`, `backend/src/services/supersede_fold.py:88-130`).

Acceptance is `create_edge(edge_type='supersedes')` or
`update_memory(accept_supersede_candidate=true)`, refused unless the caller
owns both memories (`backend/src/services/supersede_acceptance.py:136-155`).
Rejection is `update_memory(dismiss_supersede_candidate=true)`, stored as
`{"dismissed": {memory_id, similarity, dismissed_at}}`. The detector re-proposes
the pair only if the recomputed similarity moves by 0.02 or more
(`backend/src/services/supersede_dismissal.py:45-121`), so a mechanical reindex
does not resurrect it and a content edit does.

With `SLEEP_SUPERSEDE_APPLY_ENABLED=true`, Sleep turns a verified suggestion
between two of the run user's own memories into a link that does not hide: the
earlier memory stays in the pool, annotated `superseded_by`
(`backend/src/services/sleep/supersede_apply.py:1-33`,
`backend/src/models/memory.py:1441-1458`).

**Three ways a memory stops.** `forget` soft-deletes, removes the Qdrant point
and writes a `forgotten` revision; it can be restored, and a daily sweep
hard-deletes the row 30 days later. Sleep, when enabled, merges near-duplicates
as soft deletes that `rollback_sleep_run` can restore. `rollback_session`
reverses a session's writes from the revision log. Scheduled deletion beyond
these covers stored turns past their context's retention, accounts in
erasure, and, behind `CAPACITY_PURGE_ENABLED`, Free workspaces over capacity
for 30 days; the consolidation paths promote and never archive (section 7).

Trust is a property of the context, not of the memory. A context provisioned
for an external connector is stamped `trust_tier='external'`, and a recall
filter can exclude it. Nothing inside a context distinguishes a verified memory
from a guessed one.

```mermaid
%% caption: how a Kagura memory becomes recallable, how a later one supersedes it, and how it stops
flowchart TD
    W["remember / update_memory<br/>(MCP or REST)"] --> P["row and revision committed:<br/>working, embedding pending"]
    P --> E["background embed and<br/>Qdrant upsert,<br/>30 s retry sweep"]
    E --> R["recallable:<br/>hybrid recall, explore"]
    E --> K{"nearest same-context<br/>neighbour at 0.85,<br/>or 0.75 with the judge?"}
    K --> J{"LLM judge on?"}
    J -- "off or unclear" --> C["candidate surfaced<br/>on recall, unverified"]
    J -- "parallel" --> Q["stored, not surfaced"]
    J -- "supersedes, verified" --> V["recall folds the<br/>earlier version"]
    C --> A{"agent decides"}
    V --> A
    A -- "accept, owns both" --> S["earlier memory shadowed<br/>from default recall"]
    A -- "dismiss" --> D["dismissal on the pair,<br/>reopens if similarity<br/>moves 0.02"]
    V -- "Sleep apply, opt-in" --> L["marked link:<br/>earlier stays visible,<br/>annotated superseded_by"]
    W -- "supersedes=old_id" --> S
    W -- "delivery_mode always" --> PIN["pinned: load_pinned<br/>every turn, supersedes<br/>edges not applied"]
    R --> F["forget: soft delete,<br/>point removed, restorable"]
    F --> H["hard delete after 30 days"]
```

## 3. Architecture

The backend is one FastAPI process (`backend/src/api/main.py`) that serves REST,
the MCP transport (`backend/src/mcp_server/`) and an in-process APScheduler
that runs on whichever process holds the leader lock
(`backend/src/tasks/__init__.py:80-96`). Postgres holds memories, revisions,
contexts, workspaces, members, API keys, edges, audit tables and Sleep reports,
defined by 226 Alembic migrations. Qdrant holds one collection per embedding
model, `kagura_memories` for the default, with a dense vector and a BM25 sparse
vector per point, isolated by payload filters rather than by collection
(`backend/src/db/qdrant.py:1-10`, `:364-374`). Redis carries sessions and
caches. Embeddings come from OpenAI or a self-hosted Ollama or vLLM endpoint;
rerankers from Voyage, Cohere or a self-hosted model.

`KAGURA_VECTOR_BACKEND=lance` swaps Qdrant for an embedded LanceDB store, marked
preview and single-process in its own header (`backend/src/db/lance_store.py:1-30`).
Japanese text is tokenized by Sudachi on both the write and the query side, with
synonym expansion, because the BM25 arm is a sparse vector the application
builds itself.

The memory jobs are the embedding sweep every 30 seconds
(`backend/src/tasks/embedding_tasks.py:312-321`), edge weight decay every hour,
the daily soft-delete purge at 04:00 UTC, an orphan-vector sweep at 04:30 and a
drain for deferred point deletes (`backend/src/tasks/neural_tasks.py:543-608`).
Beside them runs either the legacy consolidation at 03:00 UTC, when
`SLEEP_ENABLED` is not `true`, or Sleep Maintenance at 02:00 UTC, when it is
(`backend/src/tasks/sleep_tasks.py:351-370`).

### Deployment and ergonomics

`./setup.sh` and `docker-compose.yml` stand up the API, Postgres, Qdrant and
Redis, with the dashboard, MinIO for files and ClamAV beside them. A memory
needs an embedding provider to become recallable, though a self-hosted one
satisfies it, and the row itself commits without one. The store is readable by
SQL and through the dashboard. A wrong memory is fixed with `update_memory`, a
supersedes edge, `forget`, or a session rollback. This is four core services
and a scheduler, sized for a team rather than a laptop.

## 4. Essential Implementation Paths

**Write.** `handle_remember` (`backend/src/mcp_server/tools/memory.py:336`)
calls `MemoryService.remember` (`backend/src/services/memory_service.py:1433-1525`).
`_prepare_remember` (`:1566`) resolves and authorizes the context, checks the
count and daily quotas against the context's workspace, caps content at 1 MB
(`:1738-1750`), validates `details` including `observed_at` and the event
phrase (`:1799-1802`), and builds the row. `remember` commits it with a
`created` revision (`:1505-1515`). `_finish_remember` (`:1887`) creates declared
links and a `supersedes` edge if asked, schedules embedding, emits the audit
event (`:1922`), and returns advisory write-lint hints.

**Embed.** `process_pending_embedding` (`:11998`) builds the point with
`build_memory_point` (`:11656`), upserts it, marks the row `success`, and runs
`_create_knn_seed_edges` (`:10589`). That runs `_detect_supersede_candidate`
(`:10243`), which calls the judge when it is on and stores the suggestion.

**Recall.** `MemoryService.recall` (`:7430-8042`) checks agent bindings, runs
`SearchService.hybrid_search` (`backend/src/services/search_service.py:207`),
and hydrates from Postgres with `deleted_at IS NULL` and the trust and source
filters (`memory_service.py:6238`). It applies supersede shadowing (`:7811`),
the judge-verified fold (`:7822`), the optional reinforce rerank and graph
boost, builds responses, commits, and records access statistics. Association
learning on the returned set runs only with
`RECALL_ASSOCIATION_LEARNING_ENABLED=true`, off by default (`:7995-8020`;
`backend/src/config/settings.py:1418-1419`).

**Pinned and guardrails.** `load_pinned` (`:8043-8153`) reads
`MemoryRepository.list_pinned` (`backend/src/repositories/memory.py:833-899`), an
indexed SQL scan ordered by importance. `load_guardrails` (`memory_service.py:8189`)
reads rows carrying `details.tool_trigger` for the client hook; its session
index lane joins `supersedes` edges (`repositories/memory.py:779-831`).

**Forget.** `MemoryService.forget` (`memory_service.py:8892-9210`), by id,
authorizes for write, refuses a guardrail to a non-editor, soft-deletes with a
`forgotten` revision (`:8489-8530`), and deletes the Qdrant point after the
commit. By query, it runs a recall with `include_superseded=true` and
soft-deletes every result, refusing when the search degraded to keyword-only
(`:9061-9110`).

**Sleep.** `SleepOrchestrator` (`backend/src/services/sleep/orchestrator.py:205-245`)
runs edge discovery, dedup merge, three retention purges, importance
re-evaluation, consolidation and, when switched on, supersede apply. Each
records `sleep_actions` rows that `backend/src/services/sleep/undo.py` reverses.

**MCP registry.** `backend/src/mcp_server/tools/__init__.py:480-567` maps the 73
tool names to handlers.

## 5. Memory Data Model

| Field | Notes |
| --- | --- |
| `user_id`, `workspace_id`, `context_id` | the three isolation keys, mirrored into the Qdrant payload |
| `summary`, `context_summary`, `content`, `details` | the three layers; only the first two are normalized for search |
| `type`, `tags`, `importance`, `confidence` | caller-supplied; `confidence` is a float with a range CHECK |
| `scope` | `working` or `persistent`, a promotion lifecycle, not an isolation key |
| `delivery_mode` | `on_recall`, `always` (pinned), `on_trigger` |
| `source_type`, `source` | provenance class, with server-only `connector`; `source` marks a stored turn |
| `supersede_candidate` | server-only JSON: a suggestion with an optional judge verdict, or a dismissal |
| `version` | starts at 1, moves on each edit of a versioned field |
| `observed_at`, `event_start`, `event_end` | generated from `details`: the event time and the event's own days |
| `access_count`, `reference_count` | surfacing versus deliberate fetch, kept apart |
| `created_at`, `updated_at`, `deleted_at`, `deleted_by` | record time; `updated_at` moves only on an edit path |

The model is `backend/src/models/memory.py:210-873`. Generated columns extract
`trigger_from` and `trigger_until` for time memories, `location_lat` and
`location_lon` for geo memories, and the event time and days, each with a
partial index. Every enum-like column is a CHECK derived from a Python tuple,
and a test pins the literal against the migration.

`memory_revisions` (`:874-970`) holds one row per `created`, `updated`,
`forgotten` or `restored` event, with the overwritten values of the changed
fields in `prior`, the actor, the verified agent and session, and the time.
Version K is the live row with every later `prior` applied, which
`list_revisions` and `reference(version=...)` serve. Rows cascade when the
memory is hard-deleted.

Edges live in `neural_memory_edges` with `edge_type` (including `supersedes` and
`contradicts`), `weight`, `confidence`, `origin` (`hebbian`, `semantic`,
`declared`) and metadata. A declared edge outranks a machine one on upsert. The
repository refuses any edge whose endpoints are not live memories in the edge's
own workspace and context (`backend/src/repositories/neural_edge.py:219-274`).

Time has two axes. `observed_at` is commented as the time the fact held or the
event happened, and `event_start`/`event_end` as the event's days; both come
only from the caller (`backend/src/utils/observed_at.py:113-130`). Record time
is `created_at`, `updated_at` and each revision's `at`. `trigger_from` and
`trigger_until` are a delivery window for reminders, not validity.

## 6. Retrieval Mechanics

`recall` is hybrid by default. The dense arm and the BM25 sparse arm each query
Qdrant under the same isolation filter, and `_merge_results` normalizes each
arm to its top hit and fuses them 0.6 and 0.4
(`backend/src/services/search_service.py:796-880`). `HYBRID_FUSION=rrf` or a
context setting switches to reciprocal rank fusion (`:113-138`, `:906-928`).
The raw cosine is carried beside the fused score, so the service can tell a
strong match from the least-bad one. If the dense arm fails, a hybrid search
degrades to keyword-only and says so in the response.

Filters on the same Qdrant query cover type, scope, tags, importance, location,
`created_after`/`updated_before` and the event axes `observed_after`/`observed_before`
and `event_after`/`event_before` (`backend/src/db/qdrant.py:516-582`). A row
with no event time never matches an event filter.

With neural memory enabled the pool is over-fetched at four times `k`
(`backend/src/services/memory_service.py:7657`). After hydration, shadowing
and the fold, a per-context reinforce rerank may reorder by adoption and
feedback, and a graph boost, off by default, multiplies by a bounded
co-activation term. Rerankers are plan-gated. A context can switch on a user
facts lane that returns a few `fact` memories unrelated in wording to the
query (`backend/src/services/user_facts_lane.py:1-35`).

`load_pinned` is the deterministic counterpart: every `always` memory in the
context, ordered by importance, capped, with the true total reported so a
truncation is never silent. `explore` spreads activation over the edge graph
and serves the relations recall leaves out.

The main failure mode is one the design accepts. Memories are whatever the agent
wrote, so recall quality rests on how the agent crafted `summary` and `tags`.
The write-lint hints exist for that reason and never block.

## 7. Write Mechanics

Writes are explicit and synchronous to Postgres. The agent does not wait on an
embedding: the row commits, the call returns, and a task embeds it. The lag
before `recall` can find a new memory is one embedding call and one upsert,
roughly a second, plus one judge call when the judge is on. A failed embedding
is retried by the 30-second sweep up to a bounded count. No LLM call sits on
the write path; `dedupe="check"` adds one embedding call to find the neighbour.

**Deduplication is advisory at write time and automatic only under Sleep.**
`remember(dedupe="check")` returns a near-duplicate to the caller as a decision
and stores nothing, and the default `suggest` stores the row and the supersede
suggestion (`memory_service.py:1670-1680`). Sleep's dedup phase clusters the
run user's own rows by cosine and asks an LLM to judge merge versus keep-both,
soft-deleting losers and recording `supersedes` edges. With the LLM off it
auto-merges only at similarity 0.98 or more
(`backend/src/services/sleep/dedup_merge.py:1-15`, `:194`).

**Consolidation promotes and deletes nothing.** When `SLEEP_ENABLED` is not
`true`, `consolidation_task` runs daily over users with a `graph_memory` row,
in id-ordered pages, and promotes working memories by four access, importance
and age rules (`backend/src/tasks/neural_tasks.py:160-296`). Sleep's
consolidation phase runs the same rules, with an LLM judge for borderline rows
behind `sleep_consolidation_judge_enabled`, off by default
(`backend/src/services/sleep/consolidation.py:1-20`). `.env.example` leaves
`SLEEP_ENABLED` unset; the production example under `terraform/` sets it
`true`.

**Every edit is versioned.** `update_memory` and the REST PATCH take an
optional `expected_version`, bump `version` when a versioned field changes,
and write the prior values in the same transaction
(`backend/src/services/memory_versions.py:1-12`, `:210-290`). The same writer
records a workspace operation-history row when the workspace's plan includes
that feature.

**Pins are the agent's to set.** `delivery_mode='always'` is a `remember`
argument, and one shared predicate exempts a pinned row from every automated
pass (`backend/src/models/memory.py:1055-1072`).

### Operational cost

- Write: one Postgres commit on the request; embedding deferred by seconds.
- Read: every recall records access statistics after its commit, in their own
  sessions, so reads are writes; association learning on the graph is opt-in.
- Background: Sleep, when enabled, is LLM-judged per context on a plan-limited
  set of contexts, with per-phase budgets and cost logging. The judge, when on,
  is capped per workspace per day and logs every billed call.
- Injection: `load_pinned` and the bootstrap call are bounded by caps and a
  character budget, and report truncation.

## 8. Agent Integration

The MCP server exposes 73 tools, among them `remember`, `remember_batch`,
`update_memory`, `recall`, `load_pinned`, `load_guardrails`, `forget`,
`reference`, `list_revisions`, `explore`, `create_edge`, `rollback_session`,
`rollback_sleep_run` and `get_agent_bootstrap`. The tool descriptions carry the
operating instructions, such as replacing an outdated fact with
`supersedes=<old_memory_id>` (`backend/src/mcp_server/tools/_definitions.py:60`)
and passing `trust_tier='trusted'` to exclude external contexts
(`backend/src/mcp_server/tools/guide.py:265`).

The Claude Code plugin (`.claude-plugin/`, `claude-hooks/hooks.json`,
`claude-skills/`) and its Codex twin (`plugins/kagura-memory/`) add skills for
session start, recall, remember and setup, and a hook script that fetches
guardrail memories and can block a tool call. Guardrails can be authored only
with a user credential at context editor level or above
(`memory_service.py:1308-1352`), so an agent-bound key cannot plant one. The
plugin's configuration asks for a user API key (`.claude-plugin/plugin.json:27-31`).

The agent has full authority over its own memories. It writes, pins,
supersedes, dismisses, deletes, including by semantic query, and rolls back its
own sessions.

## 9. Reliability, Safety, and Trust

**Isolation is enforced where it is cheapest to get wrong.** Both search
functions refuse to run without all three keys and UUID-validate them
(`backend/src/db/qdrant.py:1043-1055`, `:1746-1758`). Cross-context recall passes
an explicit list. The supersede suggestion is re-checked against the source
memory's workspace and context before its target's summary is shown.

**Shadowing reaches the team; authorship stays with the owner.** The shadowing
join is not scoped to the calling user, so one member's correction hides a
stale fact for every reader of a shared context
(`memory_service.py:5000-5006`). The edge that does it can be written only over
two memories the caller owns, which `ensure_supersedes_owned` checks before
every write path and every acceptance (`backend/src/services/edge_service.py:205-234`).
Sleep's dedup and supersede apply act only on the run user's own rows.

**The pinned lane is outside supersession.** `list_pinned` filters on
workspace, context, pin, liveness and optionally trust, and has no edge join
(`backend/src/repositories/memory.py:859-886`). A pinned memory that a later
one supersedes is injected every turn by `load_pinned` and the bootstrap call.
The guardrail index lane beside it applies the same join recall does
(`:779-831`), so the two per-turn lanes disagree.

**A judge decides what folds.** With the judge on, a `supersedes` verdict at
the confidence floor (0.7 by default) hides the earlier version from the result
rows without an edge. The verdict is tied to both texts and reopens on an edit,
the folded ids ride on the response, and the judge never writes an edge
(`backend/src/services/supersede_verify.py:54-58`).

**Trust is provenance, stamped once.** The one writer of `trust_tier` is
connector provisioning (`backend/src/services/connector_provisioning.py:367`).
Recall excludes external contexts only when asked; the bootstrap lanes always do.

**Delete semantics.** `forget` removes the vector after its commit and the row
after 30 days, and Sleep soft deletes are restorable until the same sweep.
Revision rows go with the row. Nothing stops the same content being remembered
again.

Capability marks:

- `bitemporal` — awarded. The event time and event days are caller-stated and
  separate from the record clocks, and recall filters on both axes in one
  Qdrant filter. The event time is a point, not an interval, and nothing closes
  it when the fact is superseded.
- `scope_enforced` — awarded; evidence above and in section 6.
- `audit_log` — awarded. `memory_access_events` rows record operation, memory
  id, principal, session and outcome, and SQL triggers refuse update, delete
  and truncate. People are recorded only when `MEMORY_ACCESS_EVENTS_PEOPLE` is
  raised from its `off` default, and their successful writes only at `all`. `memory_revisions` records every principal's
  edits with prior values but is not trigger-protected, and
  `workspace_operation_history`, which is, records only on entitled plans.
- `negative_eval` — awarded; evidence in section 10.
- `tombstone` — withheld. The dismissal record is keyed on a pair of memory ids
  and suppresses a suggestion, not a value, and a `parallel` verdict is keyed on
  two texts. `forget` and every Sleep deletion key on the row, and the row is
  purged after 30 days.
- `trust_state` — withheld. `trust_tier` is a fixed provenance class on the
  container, written once at provisioning, with no transition and no per-memory
  state. `confidence` is a float that no read filters on, and the judge's
  verdict describes a pair of memories, not whether either may be acted on.
- `human_review` — withheld. No memory waits for a person. Supersede
  acceptance, dismissal, pinning, session rollback and Sleep rollback are verbs
  on the agent's own tool surface.

## 10. Tests, Evals, and Benchmarks

I installed, built and ran nothing for this report; everything below is from
reading the tests and CI workflows at the pin.

**The negative case.** `test_trusted_filter_excludes_all_external_context_rows`
(`backend/tests/integration/test_recall_trust_tier_filter_e2e.py:161-187`) seeds
a trusted manual memory, an external connector memory and an external manual
memory. It asserts a trusted-only recall returns exactly the first and neither
of the others; the companion case asserts all three return without the filter
(`:190-211`). The search backend is stubbed, so it asserts the hydration
predicate against real Postgres rows. It runs in the sharded CI integration job,
which has Postgres and Qdrant (`.github/workflows/ci.yml:352-523`).

**The fold, against Postgres.** `test_three_versions_recall_as_the_newest_with_the_others_folded`
(`backend/tests/integration/test_2123_recall_fold_chain_db.py:181-222`) writes
three versions of one fact and an unrelated memory, stubs the neighbour query
and the judge, and asserts the result rows equal exactly the latest version and
the unrelated memory, with the two earlier versions listed only under `folded`.

**Scope, with positive controls, locally only.** `test_cross_workspace_isolation`
and `test_cross_context_isolation_within_same_workspace`
(`backend/tests/test_single_collection_isolation.py:257-399`) write in two
scopes and assert the caller's own memory is present and the other absent. They
need an `OPENAI_API_KEY`, which `ci.yml` does not set, so they skip there
(`:218-223`).

**Shadowing and ownership.** `backend/tests/services/test_supersede_shadowing.py`
asserts a superseded memory leaves the pool while an unrelated one stays
(`:51-68`), and that a Sleep-applied link keeps its earlier memory
(`:173-206`), against a mocked edge query. `test_2313_supersedes_edge_owner_db.py`
asserts the owner boundary over an author matrix on Postgres.

**Evals.** `backend/tests/eval/` is a retrieval regression harness with a
leakage gate, placebo arms, and CI contracts over nightly live runs
(`backend/tests/eval/README.md`). One contract, `update.stale_only_zero`, bounds
at zero the runs where a judged merge deletes the current fact. The README calls
its numbers drift signals, not a quality claim. Twenty-four result files are
committed under `results/`. `docs/search-quality-benchmark.md` reports P@1 as
85/96 on a 129-memory Japanese set.

**Hosted results.** The README reports LoCoMo at 84.2% strict on 472 questions
and a DolphinBench run at 455/600, both developer-run. The DolphinBench figure
recomputes from the per-persona counts in the submission's method note, and the
submission's pull request upstream is open, unreviewed; the README says it was
not held out. No result file for either is committed to this repository.

**Not covered.** No test asserts that a superseded pinned memory leaves
`load_pinned`. No paper describes the system; source comments cite background
papers only.

## 11. For Your Own Build

### Steal

- **Make every isolation key a required argument of the search function, and
  refuse to run without it.** The check belongs where the filter is built, not in
  the route.
- **Define each lane predicate once and use it on both sides.** The reader
  selects with `pinned_predicate()` and every automated pass excludes with its
  complement, so "maintenance never removes a pin" is one line.
- **Propose supersession on write, let the writer accept or reject, and key the
  rejection on the pair and the similarity.** A reindex that reproduces the score
  stays suppressed, and a real edit earns a fresh judgement.
- **Key a judge's verdict on fingerprints of both texts.** An edit to either
  memory invalidates the verdict instead of leaving a stale label in force.
- **Shadow instead of deleting, behind a liveness join, and require the writer
  to own both ends.** Deleting the superseder restores the old fact, and no
  member can hide another's memory.
- **Log prior values per edit in the write's own transaction.** Version
  reads and session rollback come from one table.

### Avoid

- **A correction mechanism that skips one injection lane.** The lane loaded
  every turn is the one that most needs the filter, and here the lane beside it
  has the join.
- **An audit population defined by credential type or by plan.** A trail that
  exists for one kind of key, or one tier, answers "who changed this" only
  there.
- **A model verdict that hides rows without a trace.** The fold here is
  reversible and lists what it folded; the same move without that list would
  be silent loss.

### Fit

This suits a team or a product running agents against shared project knowledge,
with an operator willing to run Postgres, Qdrant, Redis and an embedding
provider, and to decide deliberately on Sleep, the judge and the audit level.
The engineering is dense and self-aware: comments name the incident each guard
came from. A single developer wanting local memory will find four services and
a scheduler more than the problem needs, and the LanceDB backend is a preview.
Anyone needing memories verified before an agent acts on them will find
provenance by context and no review gate.

## 12. Open Questions

- Does the hosted service run with `SUPERSEDE_VERIFY_MODE=llm`, and with
  `SLEEP_SUPERSEDE_APPLY_ENABLED`?
- Should `list_pinned` join `supersedes` edges as the guardrail index does, or
  is a pinned memory meant to be exempt from supersession?
- How many deployments raise `MEMORY_ACCESS_EVENTS_PEOPLE`, the setting that
  puts user-key writes in the append-only table?
- Is `memory_revisions` meant to stay outside the append-only triggers its
  sibling tables carry?

## Appendix: File Index

- **Schema:** `backend/src/models/memory.py` (`Memory`, `MemoryRevision`,
  `NeuralMemoryEdge`, the lane predicates), `backend/src/models/memory_access_event.py`,
  `backend/src/models/sleep.py`, `backend/src/models/auth.py` (`Context.trust_tier`),
  `backend/alembic/versions/e66_1278_memory_access_events.py`,
  `backend/alembic/versions/f84_3166_audit_append_only.py`.
- **Write:** `backend/src/services/memory_service.py` (`remember`, `update_memory`,
  `process_pending_embedding`, `_create_knn_seed_edges`, `_detect_supersede_candidate`),
  `backend/src/services/memory_versions.py`, `backend/src/services/supersede_verify.py`,
  `backend/src/services/supersede_dismissal.py`, `backend/src/services/supersede_acceptance.py`,
  `backend/src/utils/observed_at.py`, `backend/src/services/turn_store.py`.
- **Retrieval:** `backend/src/services/search_service.py`, `backend/src/db/qdrant.py`,
  `backend/src/db/lance_store.py`, `backend/src/repositories/memory.py`,
  `backend/src/services/supersede_fold.py`, `backend/src/services/user_facts_lane.py`.
- **Correction and deletion:** `memory_service.py` (`forget`,
  `_apply_supersede_shadowing`, `_apply_supersede_fold`), `backend/src/services/edge_service.py`,
  `backend/src/repositories/neural_edge.py`, `backend/src/services/session_rollback.py`,
  `backend/src/tasks/neural_tasks.py`.
- **Background:** `backend/src/services/sleep/`, `backend/src/tasks/`.
- **MCP and plugin:** `backend/src/mcp_server/tools/`, `.claude-plugin/`,
  `claude-hooks/hooks.json`, `plugins/kagura-memory/`.
- **Audit:** `backend/src/services/memory_access_event_writer.py`,
  `backend/src/services/operation_history_writer.py`.
- **Tests:** `backend/tests/integration/test_recall_trust_tier_filter_e2e.py`,
  `backend/tests/integration/test_2123_recall_fold_chain_db.py`,
  `backend/tests/integration/test_2313_supersedes_edge_owner_db.py`,
  `backend/tests/test_single_collection_isolation.py`,
  `backend/tests/services/test_supersede_shadowing.py`,
  `backend/tests/db/test_observed_filters.py`,
  `backend/tests/eval/`, `.github/workflows/ci.yml`.

### Recorded searches

Checked against the checkout at the pinned revision, from `backend/` unless
noted.

- `sed -n 833,899p src/repositories/memory.py | grep -ci supersed` and `sed -n 8043,8153p src/services/memory_service.py | grep -ci supersed` — 0 and 0: no supersede handling in `list_pinned` or `load_pinned`. Positive control: `sed -n 779,832p src/repositories/memory.py | grep -ci supersed` — 9, in `list_session_index`.
- `rg -n '_apply_supersede_shadowing\(' src | grep -v 'def '` — three callers: `memory_service.py:7811` and `:7866` in `recall`, and `user_facts_lane.py:341`.
- `rg -n 'trust_tier\s*=\s*CONTEXT_TRUST_TIER|\.trust_tier\s*=[^=]' src --type py` — one writer, `connector_provisioning.py:367`.
- `rg -n 'awaiting|pending_review|needs_review|approve' src/models/memory.py src/services/memory_service.py` — no match. Positive control: `rg -c 'supersede_candidate' src/models/memory.py` — 3.
- `rg -n -i 'rejected_(value|fact|content)|suppress(ion|ed)_(hash|digest|value)|do_not_remember|never_remember' src` — no match. Positive control: `rg -n 'def build_tombstone' src` — `supersede_dismissal.py:48`.
- `sed -n 160,296p src/tasks/neural_tasks.py | grep -c -E 'delete\(|delete_memory|deleted_at'` — 0: `consolidation_task` deletes nothing. Positive control: `sed -n 328,400p src/tasks/neural_tasks.py | grep -c -E 'delete\('` — 1, in `cleanup_deleted_memories_task`.
- `rg -n 'SLEEP_ENABLED' ../.env.example ../docker-compose.yml` — only four commented `PLAN_*_SLEEP_ENABLED_CONTEXTS_LIMIT` lines; `SLEEP_ENABLED=true` appears in `terraform/single-server/.env.prod.example:262`.
- `rg -n 'pytest' ../.github/workflows/ci.yml` — the unit job at `:203` ignores `tests/integration`; the integration shards at `:519-522` run it with Postgres and Qdrant.
- `rg -n 'OPENAI_API_KEY' ../.github/workflows/ci.yml` — no match, so the isolation tests' `_NEEDS_OPENAI` marker skips them in CI. Positive control: `rg -n 'OPENAI_API_KEY' tests/test_single_collection_isolation.py` — two lines.
- `rg -n 'observed_at|event_end' src/services/edge_service.py src/services/supersede_acceptance.py src/services/sleep/supersede_apply.py` — no match: accepting or applying a supersession leaves the event time untouched. Positive control: `rg -c 'observed_at' src/services/memory_service.py` — 62.
- `rg -c -i supersed tests/services/test_load_pinned_service.py tests/integration/test_load_pinned_repo.py` — no output. Positive control: `rg -c -i supersed tests/integration/test_load_guardrails_repo.py` — 4.
- `rg -n 'emit_memory_access_event\(' src/services/memory_service.py | grep -v def` — nine emit sites; person rows return before any write while `MEMORY_ACCESS_EVENTS_PEOPLE` is `off`, and keep only denials and exports at `denies` (`memory_access_event_writer.py:684-688`).
- `git ls-files | grep -i -E 'locomo|longmemeval|dolphin'`, from the repository root — no match. Positive control: `git ls-files | grep -i -E 'search-quality'` — `docs/search-quality-benchmark.md`.
- `grep -rliE 'arxiv|bibtex|@article|@misc|doi\.org' . --exclude-dir=.git --exclude-dir=node_modules`, from the repository root — `backend/src/neural/` citing background papers and `docs/chunking-guide.md`; no `CITATION.cff`.

## History

**2026-12-16** — [`001f128de90110402cb51a92b87eb075955c4873`](https://github.com/kagura-ai/memory-cloud/commit/001f128de90110402cb51a92b87eb075955c4873) — head of `main`, the v0.206.0 release commit dated 16 December 2026, 743 commits on. Marks rose from three to four: `bitemporal` on the event-time columns added on 26 October 2026, filtered beside record time ([section 5](#5-memory-data-model)). Upstream removed the legacy task's hard delete of unsurfaced working memories on 27 November 2026, taking the 100-row cap and the unaudited delete with it; required ownership of both ends of a `supersedes` edge on 29 October; and made recall's association learning opt-in. New: a supersede judge and fold, a revision log with session rollback, and person audit rows behind a setting. The pinned lane ignores supersession as before. Screened: 5 auto-run surfaces, 12 build-time execution points (`Makefile` and 11 `conftest.py`), 4 dependency files inside the cooldown, 1 floating range with a lockfile; `CLAUDE.md` read as data. Nothing installed, built or run.

**2026-11-02** — [`adefcff416b1459a0fb3e729e9867d09c548bb6d`](https://github.com/kagura-ai/memory-cloud/commit/adefcff416b1459a0fb3e729e9867d09c548bb6d) — re-screened at the same pin with plugins below the checkout root followed. The screen had not counted 1 auto-run surface, 5 in all: hooks registered in `claude-hooks/hooks.json` on SessionStart, PreToolUse, PostToolUse and PostToolUseFailure. The hook files were read at the pin as data; nothing was installed or run, and no mark changes.

**2026-09-30** — [`adefcff416b1459a0fb3e729e9867d09c548bb6d`](https://github.com/kagura-ai/memory-cloud/commit/adefcff416b1459a0fb3e729e9867d09c548bb6d) — first reading, at the head of `main`, the v0.82.0 release commit dated 28 September 2026. Three marks: `scope_enforced`, `audit_log`, `negative_eval`. Screened before reading: four auto-run surfaces (`.claude-plugin/`, `.claude/settings.json` with formatter, secret-guard and memory-sync hooks, `.github/copilot-instructions.md`, `server.json`), nine build-time execution points (`Makefile` and eight `conftest.py`), four dependency files inside the cooldown, every file in a depth-1 clone dating to the tip, one unpinned surface (`frontend/package.json`, lockfile present), and `CLAUDE.md` recorded as data. Read with `grep`, `sed` and `rg`; nothing installed, built or run.
