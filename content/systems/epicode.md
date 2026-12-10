---
title: "Epicode"
eyebrow: "A per-user memory service whose four time columns are filled from one clock"
description: "A Rust multi-tenant memory service: SQLite per user, BM25, HNSW and a 4D label-and-era graph ranking, with supersede-on-write and validity columns one clock fills."
root: ../..
page_kind: system
source_name: "sunormesky-max/epicode"
source_url: https://github.com/sunormesky-max/epicode
archive_name: "sunormesky-max--epicode"
revision: 3aa5faeb5d781d1becb09332b20b3d2419c6f8b4
revision_url: https://github.com/sunormesky-max/epicode/commit/3aa5faeb5d781d1becb09332b20b3d2419c6f8b4
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with backend/Cargo.toml, guard/Cargo.toml and the Python and TypeScript SDK manifests; no rider. The S1 ranking harness behind the published 4D verdict was moved to a private repository"
size: "46,421 lines of Rust in backend/src and backend/tests; the memory path is engine/gateway.rs (1,707 lines), engine/scheduler/api.rs (1,235), engine/search_engine.rs (2,079), engine/storage.rs (2,672), domain/space4.rs (1,515) and the REST handlers in bin/cloud/memory.rs (3,576)"
activity: "458 commits from 10 June to 10 December 2026, 252 under the maintainer's two accounts, 66 more from a local identity, 85 by Dependabot and 51 release commits by github-actions[bot]; version 3.0.1"
tests: "396 Rust test attributes in 55 files, run by cargo test --all-targets in CI, plus 18 TypeScript, JavaScript and Python test files; none run here"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the scheduler's default-search governance backfill, and the 4D ranking's label and as_of slicing | backend/src/engine/scheduler/tests.rs:682-746, backend/src/domain/space4_search.rs:230-302 | backfill_default_respects_governance_dedup_and_the_limit hands backfill_default seven candidates including a quarantined and an expired payload and asserts the page equals exactly [7, 3, 9]; diffusion_never_promotes_an_off_label_cell docks an off-label cell onto the seed and asserts the hits equal exactly [kg]; as_of_slices_before_ranking asserts a query anchored before the late cell returns exactly [early]. Limits: the backfill case calls the helper with literal payloads rather than a store, and no case covers the hybrid path's knowledge-graph expansion, ctx_load, or an as_of read of a superseded memory | backend/src/engine/scheduler/tests.rs:683, backend/src/domain/space4_search.rs:231, :280"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A text memory of at most 2,000 characters with labels, a 1,024-dimension bge-m3 embedding, importance, access count, a memory class and four time fields, placed as a tetrahedron in a 3D space and mirrored as a 5-cell in a 4D space whose fourth axis is log-compressed time"
  storage: "One SQLite file per user under data/users/<user_id>/, tables tetrahedrons, relations, concepts, recall_log, outcome_event and tetrahedrons_archive; content field-encrypted with AES-256-GCM when a master key is set; HNSW, BM25 and the 4D mirror rebuilt in process"
  retrieval: "Four modes: hybrid BM25 and HNSW with rerank, cluster boost and two-hop knowledge-graph expansion; exact; semantic; and space4, a label bridge, as_of slice and personalised PageRank over the vertex-sharing graph, with hybrid filling the tail. Space4 is the account default only with EPICODE_SPACE4_LIVE=1"
  write: "Synchronous REST or MCP create: content-hash dedup, optional LLM label classification, embedding, then a top-1 neighbour check that supersedes above 0.92 cosine (0.985 for dialogue) or marks a contradiction on eight trigger phrases between 0.75 and 0.92"
  update_delete: "Forget sets valid_to and importance 0.01; restore clears both time stamps; delete purges row, edges and indexes; supersede and TTL set valid_to; rows older than 90 days past valid_to move to tetrahedrons_archive; memory_update and memory_improve rewrite content in place"
  scoping: "One directory and SQLite file per user, chosen by the authenticated user id; inside it, a project is a free-form label filtered only when the caller passes project, by equality or by a project:name prefix; the persisted current project is read by no search"
  integration: "Axum REST API behind nginx, an HTTP MCP endpoint and a stdio MCP binary with seven family tools over thirty operations, a Python stdio bridge to the hosted service, Python and TypeScript SDKs, and a React console"
  background: "A per-user scheduler loop: cluster fission and merge, a dream cycle that quarantines up to ten low-quality or long-unread memories per pass and merges duplicates, TTL expiry for session and bridge classes, relation decay, persistence and archive"
  trust: "Lifecycle derived from labels and valid_to: active, quarantined or superseded; default search hides the last two; an outdated or incorrect correction from feedback_submit is a ranking penalty, not a filter"
  strengths: "Supersession that keeps the row and its time stamps rather than deleting; a write-time dedup gate that separates paraphrase from duplicate with a sparse code; one 4D ranking function shared by the service and its benchmark harness; a dry-run token before any bulk delete or quarantine; tests that pin governance on the backfill and the 4D slice"
  risks: "valid_from, valid_to, expired_at and invalidated_at are filled from one clock value at every production writer, and a back-dated write keeps no record time; as_of cannot return a superseded memory; the hybrid path's knowledge-graph expansion and ctx_load skip the governance filter; audit entries are memories that dedup, supersede and LLM rewrite reach; a memory unread for about 60 days is quarantined out of search"
---

## 1. Executive Summary

Epicode is a self-hostable, multi-tenant memory service in Rust with a hosted
instance. Agents write short text memories over REST or MCP; each is embedded,
placed in a geometric space, linked into a knowledge graph and searched by
BM25, HNSW and a 4D ranking whose fourth axis is log-compressed time. Notable:
a write is checked against its nearest neighbour, and a near-duplicate
supersedes the older memory by stamping it rather than deleting it. Weak: the
time model is declared as two axes and filled from one clock, and two read
paths skip the filter that hides superseded memories.

The schema carries `valid_from`, `valid_to`, `expired_at` and
`invalidated_at`, and the 4D index defines a "believed true, actually false"
band between the last two. Every production writer stamps the pair with the
same value, so the band has zero width outside tests. Correction is a stamp
plus a label; the label an agent sets for an incorrect memory demotes it in
ranking and leaves it in results.

**Licence.** MIT, and what the tree withholds is the evidence for its
headline ranking claim. `docs/benchmarks.md` reports a 4D-versus-hybrid
verdict from 109 real queries and three LLM judges. `ROADMAP.md:15` records
that the S1 shadow engine that produced it was moved *"into a separate private
repository"*. The shipped ranking is one function both sides call
(`backend/src/domain/space4_search.rs`), and neither the harness nor its query
set is committed.

## 2. Mental Model

A memory is a text string the caller writes, with labels. Nothing is
extracted from it: the system classifies labels with an LLM when the caller
gives no domain label, embeds it, and stores it whole. There is no separate
fact, profile or belief layer.

**How a thing becomes a memory.** A write is admitted unless its exact text is
already stored, in which case the existing id is returned
(`backend/src/engine/gateway.rs:232-249`). It is then compared with its single
nearest neighbour. Above 0.92 cosine, or 0.985 for dialogue, and with a
sparse-code overlap of at least 0.5, the new memory supersedes the neighbour
(`:286-356`). Between 0.75 and 0.92, a new text containing one of eight
phrases such as *"no longer"* or *"switched to"* expires the neighbour and
draws a `Contradicts` edge to it (`:357-382`, `:545-557`).

**The state machine** is derived, not stored. `Lifecycle::of` reads the
labels and `valid_to`: a `superseded` label or any `valid_to` is
`Superseded`, a `quarantine` label is `Quarantined`, anything else is
`Active` (`backend/src/domain/ops.rs:13-31`).

```text
            write
              |
           Active ---- dream cycle: junk, low mass, or unread ~60 days ----> Quarantined
              |                                                                 |
   supersede on write, contradiction,                          heal (admin), bulk restore,
   forget, session/bridge TTL, zombie sweep                    memory_update dropping the label
              |                                                                 |
          Superseded  <---- memory_restore clears valid_to ----                 v
              |                                                              Active
     90 days past valid_to -> tetrahedrons_archive      explicit delete -> purged
```

**How it stops being believed.** It mostly does not: the design rule is
*"Memories can be demoted, but not removed from retrieval"*
(`docs/architecture.md`, Importance Floor). Supersession, forgetting and TTL
set `valid_to`, and default search hides any row with `valid_to` or a
`quarantine` label (`backend/src/engine/scheduler/api.rs:1203-1207`). A
correction through `feedback_submit` with `incorrect`, `outdated` or
`superseded` adds the label `outdated` and lowers importance, which costs the
memory 0.3 of score on the hybrid path and nothing else
(`backend/src/engine/mcp/handlers/system.rs:55-100`,
`backend/src/engine/scheduler/api.rs:645-652`).

**The dream cycle removes from retrieval by disuse.** A memory older than 30
days whose derived importance has fallen below 0.3 is quarantined, at most ten
per pass (`backend/src/engine/dream.rs:104-144`). Derived importance is
`(base + ln(access)*0.3) * 0.98^days_since_review`, so a base-1.0 memory never
retrieved crosses 0.3 after about 60 days
(`backend/src/domain/tetra.rs:136-148`). Quarantine is then hidden by the same
governance filter, which the importance floor does not reach.

Memory is agent-controlled and background-managed at once. The agent creates,
updates, forgets, restores, deletes and LLM-rewrites; the scheduler
quarantines, expires and merges. No memory waits on a person.

```mermaid
%% caption: A write supersedes or expires its nearest neighbour by stamping one clock value into four columns; default search hides stamped and quarantined rows, and two read paths do not
flowchart TD
  w["remember / memory_create<br/>optional story timestamp"]
  w --> dup{"same exact text<br/>already stored?"}
  dup -->|"yes, even if forgotten"| same["existing id returned<br/>nothing written"]
  dup -->|"no"| nn["top-1 HNSW neighbour"]
  nn -->|"cos above 0.92<br/>sparse overlap 0.5"| sup["old: superseded label<br/>valid_to = ts<br/>invalidated_at = ts"]
  nn -->|"0.75 to 0.92 and<br/>a trigger phrase"| con["old: expired_at = ts<br/>valid_to = ts<br/>Contradicts edge<br/>new to old"]
  nn --> row["new row:<br/>timestamp = valid_from = ts"]
  sup ~~~ dream
  dream["dream cycle:<br/>unread about 60 days"] --> q["quarantine label"]
  q ~~~ gov
  gov{"governance_visible:<br/>no valid_to,<br/>no quarantine"}
  gov --> page["search page:<br/>space4, hybrid,<br/>exact, semantic"]
  page --> kg["hybrid: KG expansion<br/>appended after<br/>the filter"]
  kg -->|"Contradicts edge"| back["superseded row<br/>back in results"]
  back ~~~ ctx
  ctx["ctx_load at session start:<br/>list_by_labels,<br/>no lifecycle filter"]
  ctx --> stale["forgotten decisions,<br/>quarantined patterns"]
```

## 3. Architecture

The backend is one Rust crate, `epicode`, with four binaries
(`backend/Cargo.toml:47-61`): `epicode-cloud`, the multi-tenant Axum server;
`epicode-mcp`, a stdio MCP server over a local data directory;
`epicode-bench`; and `epicode-migrate` for re-embedding. A React 19 console
sits in `frontend/`, a Python stdio bridge to the hosted service in
`mcp-bridge/`, Python and TypeScript SDKs in `backend/sdk/`, and
`epicode-guard`, an nftables intrusion ban daemon, in `guard/`.

Each user gets an `Engine` built on `data/users/<user_id>/`, with a validated
id (`backend/src/engine/user_manager.rs:1049-1058`, `:1116-1119`). An engine
holds the `Space` (tetrahedra and vertices behind `RwLock`), a
`KnowledgeGraph`, the `GatewayCenter` write path, a `SearchEngineState` with
HNSW and cached BM25, the optional `Space4Mirror`, and a `SchedulerCenter`
that runs that user's maintenance loop. The ONNX bge-m3 session is shared
across users; the stores are not.

SQLite holds `tetrahedrons` (one row per memory), `relations`, `concepts`,
`recall_log`, `outcome_event`, `health_snapshots` and `tetrahedrons_archive`
(`backend/src/engine/storage.rs:21-75`, `:292-325`). HNSW, the label index,
the content-hash index and the 4D mirror are rebuilt in process on load.

### Deployment and ergonomics

`deploy/docker-compose.yml` runs nginx, the backend and the frontend. The
embedding model runs in process on CPU; an LLM API key is optional and is
used for label classification, rerank and `memory_improve`. Nothing needs an
API key to store a memory if labels are supplied. The SQLite file is readable
with `sqlite3` unless `EPICODE_MASTER_KEY` is set, in which case content is
AES-256-GCM per field (`backend/src/engine/mod.rs:218-228`,
`backend/src/engine/storage.rs:477-495`). Self-hosted instances get the 4D
default only with `EPICODE_SPACE4_LIVE=1`.

## 4. Essential Implementation Paths

- **Capture.** REST `POST /v1/remember` (`backend/src/bin/cloud/memory.rs:201-288`)
  takes `content`, `labels` and an optional `timestamp`. With a timestamp it
  calls `api_create_memory_at`, which skips classification
  (`backend/src/engine/scheduler/api.rs:5-17`); without one,
  `api_create_memory_full` classifies with the LLM when no domain label is
  present (`:34-208`, the call at `:70-72`). Both reach
  `GatewayCenter::create_memory_with_time`
  (`backend/src/engine/gateway.rs:200-598`). MCP `memory_create` and the
  record tools (`decision_record`, `bug_memory`, `pattern_learn`) reach the
  same gateway.
- **Reconciliation on write.** Content-hash dedup (`gateway.rs:232-249`), the
  top-1 supersede and contradiction branches (`:283-414`), the payload with
  `timestamp: ts` and `valid_from: ts` (`:424-444`), HNSW insert and 4D mirror
  projection (`:480-497`), a `Precedes` chain within ten minutes per source
  agent (`:499-523`), `auto_link_one`, and the `Contradicts` flush
  (`:545-557`).
- **Retrieval.** `api_search_inner` (`backend/src/engine/scheduler/api.rs:465-724`)
  branches on mode. Space4 and the account default filter with
  `governance_visible` and back-fill from hybrid (`:478-516`, `:1212-1235`);
  exact and semantic filter inline (`:538-541`, `:569-572`); hybrid reranks,
  boosts, penalises `outdated`, filters (`:656-675`), then appends
  knowledge-graph expansion (`:682-708`) and applies `passes_filters_pub`
  (`:711-716`).
- **Context assembly.** MCP `ctx_load` (`backend/src/engine/mcp/handlers/io.rs:219-470`)
  infers a task from recent session summaries, runs `api_search`, adds
  `list_by_labels` results for `session-summary`, `decision` and `pattern`,
  and returns an assembled narrative from `ContextAssembler::assemble`.
  Without a task it lists decisions, patterns, bugs, sessions and preferences
  by label, plus `api_load_context` (`backend/src/engine/scheduler/api.rs:1005-1047`).
- **Correction and deletion.** `api_forget_memory` (`api.rs:324-364`),
  `tool_memory_restore` (`backend/src/engine/mcp/handlers/memory.rs:507-541`),
  `api_delete_memory` and `purge_tetra` (`api.rs:1076-1115`,
  `backend/src/engine/scheduler/tasks.rs:86-111`), `feedback_submit`
  corrections (`backend/src/engine/mcp/handlers/system.rs:55-120`), and the
  bulk routes behind a dry-run token (`backend/src/bin/cloud/memory.rs:1387`,
  `:1534`, `:2977`, `:3138`).
- **Background.** `SchedulerCenter` ticks per user; `LifecycleGovernor`
  handles TTL and zombie tombstones (`backend/src/engine/governor.rs:100-200`),
  `auto_dream` runs the dream cycle every 50 ticks
  (`backend/src/engine/auto_pipeline.rs:178-200`), and storage archives rows
  past `valid_to` (`backend/src/engine/storage.rs:674-700`).
- **Tests.** `backend/src/engine/scheduler/tests.rs`,
  `backend/src/domain/space4_search.rs:204-342`,
  `backend/src/engine/dream.rs:396-840`, `backend/src/engine/mcp/tests.rs`
  and `backend/tests/*.rs`.

## 5. Memory Data Model

```text
tetrahedrons(id, core_x, core_y, core_z, core_w, content, content_hash,
             labels JSON, mass, timestamp, aliases, vertex_ids, embedding,
             importance, enforced, rationale, access_count, memory_type,
             valid_from, valid_to, identity_stamp, source_agent,
             last_reviewed_ts, expired_at, invalidated_at, memory_class)
relations(source, target, rel_type, strength)   -- Similar, Contradicts, Precedes, ...
recall_log(recall_id, ts, user_id, task_id, tool, query_hash, query_text, returned, sources)
outcome_event(ts, user_id, task_id, kind, recall_ids, surfaced, adopted, payload)
tetrahedrons_archive  -- same columns, embedding NULL
```

**Four time fields and one clock.** The struct comment states the intent:
`expired_at` is when the fact ceased, `invalidated_at` when the system learned
it, with the example of a job changed in January and reported in March
(`backend/src/domain/tetra.rs:93-101`). The writers do not separate them. A
write's `timestamp` and `valid_from` both take the caller's story time when
one is given and the clock otherwise (`backend/src/engine/gateway.rs:253-257`,
`:428`, `:438`). Supersession stamps `valid_to` and `invalidated_at` with that
same `ts` (`:348-350`); the contradiction branch stamps `expired_at` and
`valid_to` with it (`:372-375`); forget stamps `valid_to` and
`invalidated_at` with `now` (`backend/src/engine/scheduler/api.rs:338-342`).
The scheduler comment on the story-time path says *"系统时间由gateway内部记录"*,
that the gateway records system time internally (`api.rs:4`); it does not,
because the row has no other time column.

**The project key has two spellings and three readers.** `POST
/v1/rules/learn` adds a `project:<name>` label
(`backend/src/bin/cloud/memory.rs:2494-2500`). `decision_record` adds the bare
name (`backend/src/engine/mcp/handlers/records.rs:194-198`). Search admits a
label equal to the name or starting with `project:<name>`, so `app` matches
`project:application` (`backend/src/engine/search_engine.rs:1414-1422`).
`ctx_load` admits a bare label equal to the name or content containing it
(`backend/src/engine/mcp/handlers/io.rs:336-339`). `POST /v1/projects/switch`
persists `current_project` (`memory.rs:2354-2397`), and nothing on the search
path reads it.

The tenant boundary is the directory. Every request resolves the engine from
the authenticated user id, and no record carries a user key. That is a
physical partition, and it is the boundary that matters for a hosted service;
it is not a scope key on a record.

`enforced` is a column, set only through `pattern_learn` and the rules route,
and refuses forget, delete and automatic demotion. `identity` is a label that
refuses purge. `memory_class` is `permanent` by default; the MCP create path sets
`session` for session summaries, saved context and observations, which the
governor expires after 7 days, and `bridge` expires after 1 day
(`backend/src/engine/mcp/mod.rs:327-350`, `backend/src/engine/governor.rs:171-183`).
An expired session summary still feeds `ctx_load`'s task inference, which reads
summaries by label.

## 6. Retrieval Mechanics

Retrieval is tool-mediated: `memory_search`, `memory_recall` and `ctx_load`
on MCP; `/v1/search` and `/v1/recall` on REST. The REST limit is 200.

**Space4** maps the query to the account's labels by whole-word match, takes
the cells valid at `as_of` (now by default), seeds by era proximity, runs
personalised PageRank over cells that share a vertex, and scores
`0.6*ppr + 0.4*seed`; only label seeds are hits
(`backend/src/domain/space4_search.rs`, `docs/architecture.md`). The service
then drops cells with `valid_to` at or before now or a `superseded` label
(`backend/src/engine/search_engine.rs:866-876`) and applies
`governance_visible`.

**Hybrid** expands the query with synonyms, fuses BM25 and HNSW, reranks by
intent, adds 0.08 for the best-matching cluster, 0.06 for importance at least
2.5 and 0.04 for more than five accesses, subtracts 0.3 for `outdated` or
`superseded`, and drops quarantined and `valid_to` rows
(`backend/src/engine/scheduler/api.rs:582-675`). It then walks the knowledge
graph one to three hops, by average degree, from the top ten and appends each
neighbour at `strength*0.7` (`:682-708`,
`backend/src/engine/knowledge.rs:834-870`). The only later filter is `passes_filters_pub`, which checks
labels, importance, project and `since` and neither `valid_to` nor
`quarantine` (`backend/src/engine/search_engine.rs:1428-1460`). A memory
expired by the contradiction branch has a `Contradicts` edge from its
replacement of strength 0.35 to 0.85, so a query that hits the replacement
appends the expired memory one hop later.

**`as_of` cannot reach a superseded memory.** The predicate
`valid_from <= as_of < valid_to` is implemented
(`backend/src/engine/search_engine.rs:1398-1412`). Every mode of
`api_search_inner` then removes any row with `valid_to`, whatever the
`as_of` (`api.rs:489`, `:538-541`, `:569-572`, `:661-664`). The tool
description offers it for asking where someone lived at a past date
(`backend/src/engine/mcp/registry.rs:163`); the read answers it only for
memories nothing has superseded. The as_of test in the gateway seeds three
notes, none superseded (`backend/src/engine/gateway.rs:1609-1668`).

**Session-start context does not filter lifecycle.** `ctx_load` and
`api_load_context` read through `list_by_labels`, whose include predicate is
`|_, _| true` (`backend/src/engine/gateway.rs:1190-1192`), and
`ContextAssembler` checks neither field. A forgotten decision or a
quarantined pattern is assembled into the session-start narrative the tool
description tells the agent to load *"at the START of every new session"*
(`backend/src/engine/mcp/registry.rs:329`).

## 7. Write Mechanics

Writes are synchronous. REST `remember` runs the whole gateway in
`spawn_blocking` and returns after it: LLM classification when no domain
label is given, which the source comments put at 5 to 11 seconds a memory
(`backend/src/bin/cloud/memory.rs:88`), and a bge-m3 embedding at 0.1 to
4 seconds by length (`docs/architecture.md`, Embedding budget). The memory is
in HNSW and searchable when the call returns. `POST /v1/ingest/batch` takes 64
items and pre-warms embeddings in one batch.

Updates are in place. `memory_update` replaces content, labels or aliases and
recomputes the embedding and hash. `memory_improve` asks the LLM to rewrite up
to ten memories under 40 characters, or with no labels, into a longer text,
and writes it over the original with a 60-character `[improved from: ...]`
suffix (`backend/src/engine/scheduler/api.rs:925-997`). Both are on the
agent's tool surface.

The maintenance loop scans each user's whole space per pass: the governor's
TTL and zombie sweeps, duplicate and contradiction scans over the first 100
and 80 rows, and the dream cycle's mass decay and quarantine. A test pins that
maintenance calls no model and keeps every memory
(`backend/src/engine/scheduler/tests.rs:924-968`). The archive sweep moves
rows more than 90 days past `valid_to`.

Prompt injection reaches the store as content. A `LayerPipeline` screens
creates and records denials as memories
(`backend/src/engine/layer_pipeline.rs:247-258`). Provenance is
`source_agent` and `identity_stamp`; no ranking or filter in
`search_engine.rs` or `scheduler/api.rs` reads either.

## 8. Agent Integration

Under the default compact catalog, MCP exposes seven family tools, `memory`,
`identity`, `context`, `pattern`, `workspace`, `space` and `system`, each
selecting an operation; `EPICODE_MCP_CATALOG=full` lists the thirty flat tools
(`backend/src/engine/mcp/catalog.rs:1-30`, `backend/src/engine/mcp/registry.rs`).
The agent holds `create`, `update`, `delete`, `forget`, `restore`, `improve`,
`feedback` with corrections and manual graph edges, and the record tools.
Sub-accounts carry roles, and the MCP handler takes a role gate per account
(`backend/src/engine/mcp/mod.rs:450-454`).

No context is injected automatically; the host must call `ctx_load`. The
Python bridge in `mcp-bridge/` exposes four tools over REST, pointed at the
hosted service unless `EPICODE_BASE_URL` says otherwise. Adapting the service to another agent means pointing an MCP client at
`/mcp` with an API key.

## 9. Reliability, Safety, and Trust

**One clock, four columns.** The 4D index is designed around the gap between
`expired_at` and `valid_to`: a cell in that band is `BelievedStale`, ranked at
half weight (`backend/src/domain/space4.rs:60-72`, `:119-127`, `:880-888`). The
only production writer of `expired_at` sets `valid_to` to the same value in
the next line (`backend/src/engine/gateway.rs:372-375`), and the only tests
that open the band set `expired_at` by hand
(`backend/src/domain/space4_search.rs:304-325`). With a back-dated write, the
row keeps the story time and loses the write time.

**Exact restatement after forgetting is absorbed.** The content-hash index
covers every row including forgotten and superseded ones, and only a purge
removes an entry (`backend/src/engine/index_manager.rs:72-90`,
`backend/src/engine/gateway.rs:56-67`). A user who forgets "I live in Paris"
and later says the same words again gets `status: exists` and the old,
invisible id. That blocks re-assertion of the identical text, by accident and
by record id; a paraphrase walks past, and the user cannot reinstate the fact
by repeating it.

**The audit trail is made of memories.** Bulk quarantine, bulk restore and the
confirm route write an `op_audit` memory through the ordinary create path
(`backend/src/bin/cloud/memory.rs:1485-1494`, `:1629-1638`, `:3262-3279`).
`[op_audit] delete on 2 target(s) (risk=low): 2 affected` written twice is
deduplicated by hash, so the second operation leaves no entry. Near-identical
entries can supersede each other on the 0.92 rule. Entries under 40 characters
are candidates for `memory_improve`'s LLM rewrite, and any entry can be purged
by `memory_delete`. Single-memory forget, delete, update, restore and every
background mutation write none.

**Bulk operations need a token the same caller receives.** `dry-run` returns a
confirmation token and `confirm` consumes it only for the user who created it
(`memory.rs:3150-3161`). That guards a slip, not a decision; it is not a
review surface, and single-memory delete and forget need no token.

**Quarantine is a quality status, not a belief.** It is set for `junk` labels,
mass at the floor, or 30-plus days with derived importance under 0.3, and it
hides the memory from every search mode. `memory_update` replaces the label
list, so the agent can add or strip `quarantine` and `outdated` directly.

## 10. Tests, Evals, and Benchmarks

The Rust suite has 396 test attributes. The memory-relevant ones pin the
lifecycle operations (`backend/src/domain/ops.rs`), governor TTL and
tombstone importance (`backend/src/engine/governor.rs:570-665`), the dream
cycle's quarantine and merge rules (`backend/src/engine/dream.rs:396-840`),
concurrency of governor, dream and payload write-back (`backend/tests/`), the
MCP catalog and role gate (`backend/src/engine/mcp/tests.rs`), and the 4D
ranking.

**Negative cases that can fail.** `backfill_default_respects_governance_dedup_and_the_limit`
passes a quarantined, an expired and a below-threshold payload among seven
candidates and asserts the page is exactly `[7, 3, 9]`
(`backend/src/engine/scheduler/tests.rs:682-746`).
`diffusion_never_promotes_an_off_label_cell` docks an off-label cell onto a
seed and asserts the hits are exactly `[kg]`, and `as_of_slices_before_ranking`
asserts a query before the late cell returns exactly `[early]`
(`backend/src/domain/space4_search.rs:230-302`). These earn `negative_eval`.
The live-default test's quarantine case asserts an empty result
(`scheduler/tests.rs:668-679`), which an empty retriever also passes.

No test covers the knowledge-graph expansion against an expired neighbour,
`ctx_load` against forgotten or quarantined memories, or `as_of` against a
superseded memory. The `as_of` MCP test checks only that the filter parses
(`backend/src/engine/mcp/tests.rs:53-65`).

`docs/benchmarks.md` carries latency tables from May 2026 under a model since
replaced, and the S1 verdict of 1 December 2026: a mean +0.10 nDCG for 4D over
hybrid on time-anchored synthetic queries across five seeds, and 74 to 28 from
three LLM judges on 109 real queries. Neither the harness nor the queries are
committed. `backend/src/bin/bench_real.rs` is a throughput benchmark. No
paper is cited.

## 11. For Your Own Build

### Steal

- **Supersede by stamping, gated by a second similarity test.** Cosine alone
  cannot tell a paraphrase from a duplicate at 0.92 to 0.95; a sparse
  random-projection code with a winner-take-all overlap threshold can, and a
  failed gate downgrades to a label merge instead of a supersede.
- **A dialogue-specific supersede threshold.** One threshold for knowledge and
  chat turns collapsed a 628-write pilot to 86, per the governor's comment.
- **One ranking function for the service and the benchmark.** A ported copy of
  a ranking drifts; a shared function cannot.
- **A dry-run that returns the affected set and a token bound to the caller**
  before any bulk delete or quarantine.

### Avoid

- **Declaring two time axes and writing one value into both.** If the write
  path has only one clock, store one column, or the as-of read promises what
  the data cannot hold.
- **A lifecycle filter applied per mode rather than at the result boundary.**
  Here every mode filters, and the knowledge-graph expansion appended after the
  filter and the session-start context do not.
- **Audit entries written through the memory write path.** Dedup, supersede,
  quality quarantine and LLM rewrite all apply to them.
- **Retrieval removal by disuse under a rule that promises otherwise.** Either
  keep unread memories retrievable or say they leave.

### Fit

Epicode suits an operator who wants a hosted or self-hosted memory service in
one Rust binary with an embedding model in process, many users isolated by
directory, and an agent that writes short notes and searches them. It assumes
the agent's notes are true as written and that correcting one means writing a
newer, similar one. Anyone who needs to ask what was true at a past date
after a correction, to audit who changed a memory, or to keep a corrected
value out of the session-start context should choose another design, or patch the two
read paths first.

## 12. Open Questions

- Is the zero-width shadow band intended until an extractor can date when a
  fact ceased, or should the contradiction branch leave `valid_to` open?
- Should `as_of` bypass `governance_visible` for rows whose `valid_to` lies
  after the requested moment?
- Is the 60-day quarantine of unread memories intended, given the importance
  floor's wording?
- Is `current_project` meant to scope search, and which project spelling is
  canonical?
- Will the S1 harness and query set be published with the verdict?

## Appendix: File Index

- **Storage and schema:** `backend/src/engine/storage.rs`,
  `backend/src/domain/tetra.rs`, `backend/src/domain/ops.rs`,
  `backend/src/engine/index_manager.rs`.
- **Write path:** `backend/src/bin/cloud/memory.rs` (`remember`,
  `ingest_batch`), `backend/src/engine/scheduler/api.rs`
  (`api_create_memory_at`, `api_create_memory_full`),
  `backend/src/engine/gateway.rs` (`create_memory_with_time`),
  `backend/src/engine/sparse_code.rs`, `backend/src/engine/governor.rs`.
- **Retrieval:** `backend/src/engine/scheduler/api.rs` (`api_search_inner`,
  `governance_visible`, `backfill_default`), `backend/src/engine/search_engine.rs`,
  `backend/src/domain/space4.rs`, `backend/src/domain/space4_search.rs`,
  `backend/src/engine/space4_mirror.rs`, `backend/src/engine/knowledge.rs`.
- **Context assembly:** `backend/src/engine/mcp/handlers/io.rs` (`tool_ctx_load`),
  `backend/src/engine/assembler.rs`.
- **Correction and deletion:** `backend/src/engine/mcp/handlers/memory.rs`,
  `backend/src/engine/mcp/handlers/system.rs`,
  `backend/src/bin/cloud/memory.rs` (bulk, dry-run, confirm, audit-log,
  projects, rules).
- **Background:** `backend/src/engine/scheduler/tick.rs`,
  `backend/src/engine/auto_pipeline.rs`, `backend/src/engine/dream.rs`.
- **MCP and API:** `backend/src/engine/mcp/registry.rs`,
  `backend/src/engine/mcp/catalog.rs`, `backend/src/engine/mcp/mod.rs`,
  `backend/src/bin/cloud.rs`, `backend/src/bin/mcp_server.rs`,
  `mcp-bridge/epicode_mcp_server.py`.
- **Tests:** `backend/src/engine/scheduler/tests.rs`,
  `backend/src/domain/space4_search.rs`, `backend/src/engine/dream.rs`,
  `backend/src/engine/gateway.rs`, `backend/tests/`.

### Recorded searches

Run from the checkout root at the pinned revision with `git grep`. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'current_project' -- backend/src` — the struct field and its
  load (`engine/mod.rs:73`, `:302`, `:314`), the switch and current routes and
  a test in `bin/cloud/memory.rs`; no hit in `search_engine.rs`,
  `scheduler/api.rs` or `mcp/`.
- `git grep -n -E 'invalidated_at = Some' -- backend/src` — five writers:
  `ops.rs:146`, `:167`, `space.rs:734`, `gateway.rs:350`, `scheduler/api.rs:342`;
  each assigns the same value as `valid_to` beside it or `now`.
- `git grep -n -E 'expired_at = Some' -- backend/src` — `gateway.rs:372` and two
  tests (`space4.rs:1325`, `space4_search.rs:309`).
- `git grep -n -E 'MemoryOp::(Supersede|Tombstone)' -- backend/src` — producers
  in `dream.rs:249` and `governor.rs:161`, `:304`, `:416`; every `at:` is the
  clock.
- `git grep -n '"op_audit"' -- backend/src` — three writers in
  `bin/cloud/memory.rs` (`:1494`, `:1638`, `:3277`), the list route and an
  `EXP_LABELS` entry in `engine/smrp.rs:23`.
- `git grep -n -E 'valid_to|quarantine|superseded' -- backend/src/engine/assembler.rs`
  — no match; control `git grep -c 'valid_to' -- backend/src/engine/scheduler/api.rs`
  matches.
- `git grep -n -i -E 'rejected_value|blocklist|deny_list' -- backend/src` — no
  match; control `git grep -c -i 'tombstone' -- backend/src/engine/governor.rs`
  returns 11, every one a `valid_to` stamp.
- `git grep -n 'as_of' -- backend/src/engine/mcp/tests.rs backend/tests` — the
  filter-parsing test only.
- `git ls-files | grep -i -E 'hyperspace|judge|ndcg'` — no match; control
  `git grep -n -i 'hyperspace' -- ROADMAP.md` matches line 15.

## History

**2026-12-10** — [`3aa5faeb5d781d1becb09332b20b3d2419c6f8b4`](https://github.com/sunormesky-max/epicode/commit/3aa5faeb5d781d1becb09332b20b3d2419c6f8b4) — first report, at 3aa5fae (the v3.0.1 release commit, dated 10 December 2026). One mark, `negative_eval`; `bitemporal`, `scope_enforced`, `audit_log` and `trust_state` are withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading from a full clone: two editor auto-run surfaces (`.vscode/settings.json`, `.vscode/tasks.json`), one build-time execution point, nine dependency files inside the cooldown and four unpinned surfaces, all read as data. The project was named Tetramem before; no report existed under either name. Read with `git grep` and `sed`; nothing installed, built or run.
