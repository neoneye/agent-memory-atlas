---
title: "Neural Ram (nram)"
eyebrow: "A self-hosted MCP memory server whose idle-time dream cycle demotes, supersedes and prunes what users stored, and logs each step for rollback"
description: "A self-hosted Go memory server over SQLite or Postgres whose idle-time dream cycle supersedes, haircuts and prunes memories, logging each change for per-cycle rollback."
root: ../..
page_kind: system
source_name: "nram-ai/nram"
source_url: https://github.com/nram-ai/nram
archive_name: "nram-ai--nram"
revision: ee4420d6007ff58c8d5be2d90aef9dcd7190ee9f
revision_url: https://github.com/nram-ai/nram/commit/ee4420d6007ff58c8d5be2d90aef9dcd7190ee9f
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, copyright Brandon Lehmann 2026, agreeing with the README; no rider and no SECURITY.md"
size: "101,274 lines of Go in 348 non-test files and 41,762 lines of TypeScript in the web console; the memory core is internal/service (15,196 lines), internal/dreaming (9,547), internal/enrichment (5,464) and internal/storage (31,486)"
activity: "706 commits by one author, Brandon Lehmann, from 10 March to 9 November 2026; version 0.18.69 at the pin"
tests: "343 Go test files (138,346 lines) and 28 UI test files committed; none run for this report"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "memory recall — every lexical, vector and hydration read carries the namespace | internal/storage/memory_repo.go:2568-2600, :288-300, internal/storage/pgvector_store.go:307-330, internal/service/recall.go:921-944, internal/mcp/tool_recall.go:103-161 | the MCP recall tool resolves the project and the reserved global and about_me tiers by slug under the authenticated user's own namespace; SearchByText filters m.namespace_id, GetBatch filters namespace_id IN the aperture, pgvector joins on p.namespace_id, and the HNSW index is built per namespace; graph traversal is passed the same aperture | internal/service/recall_share_isolation_test.go:96-126"
  negative_eval: "memory recall — zero-confidence and demoted rows must not be returned; foreign-namespace graph must not reach a share-bearer | internal/service/recall_test.go:1754-1795, :1267-1320, internal/service/recall_share_isolation_test.go:96-126 | TestRecall_ZeroConfidenceFiltered gives the zero-confidence row the top vector score beside a kept control and asserts exactly the control returns; the low-novelty case asserts the demoted dream absent by default and present with the opt-in; the share-isolation case asserts a foreign relationship and entity absent while the in-aperture edge is present. All three run against in-package mocks of the repositories | internal/service/recall_test.go:1754, :1267, internal/service/recall_share_isolation_test.go:100"
stack_storage: "sqlite, postgres, qdrant"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory row of free text with tags, confidence, importance, origin (user, dream or import) and a supersede pointer; extracted-fact child rows, entities and relationships derived from it; a separate verbatim procedural tier of standing rules"
  storage: "SQLite or PostgreSQL through numbered migrations per backend; vectors in a pure-Go HNSW index per namespace, pgvector, or Qdrant; FTS5 or tsvector for lexical search"
  retrieval: "Hybrid vector and lexical search fused by reciprocal rank, graph expansion from activated entities, a weighted score of relevance with recency, importance and confidence priors, MMR, an optional reranker; drops superseded, zero-confidence and low-novelty dream rows"
  write: "Store inserts synchronously after an exact content-hash dedup and queues one enrichment job; workers run an LLM add, update, delete or none judge, fact and entity extraction, query paraphrases and facets"
  update_delete: "Content edits insert a new row and supersede the old with a lineage edge; forget soft-deletes the row, its supersede ancestors and extracted children, or hard-deletes on request; soft-deleted rows are purged after 30 days"
  scoping: "Organizations, users and projects map to namespaces; every memory carries namespace_id and recall reads the project plus the user's reserved global and about_me namespaces; share tokens narrow to named projects"
  integration: "MCP over Streamable HTTP with 17 tools, a REST API with an OpenAPI spec, a React console, SSE and HMAC-signed webhooks; OAuth, passkeys, OIDC and five roles"
  background: "Enrichment worker pool polling every 5 seconds; a dream scheduler running a 14-phase cycle per dirty project when enrichment is idle, at least 10 minutes apart; lifecycle and retention sweepers"
  trust: "A float confidence that recall raises on every hit, the dream cycle decays and haircuts, and an exact zero hides; an LLM judge picks contradiction winners and the loser is superseded; no state withholds a memory as unverified"
  strengths: "One namespace key on every read path and a share-bearer aperture with a paired leak test; supersede-by-insert so an edit never overwrites text; a per-operation dream log with an admin rollback; a dream-origin guard that keeps syntheses out of re-consolidation"
  risks: "Model-written syntheses and LLM contradiction verdicts supersede user-authored memories with no person in the loop; rollback skips contradiction, paraphrase and demotion changes and errors on phase summaries; the dream log loses its detail after 30 days; a user's forget leaves no record beyond deleted_at"
---

## 1. Executive Summary

nram ("Neural Ram") is a self-hosted memory server in Go, one binary over
SQLite or PostgreSQL, that MCP clients reach over HTTP. It stores free-text
memories per project, extracts facts, entities and relationships in background
workers, and runs an idle-time "dreaming" cycle. That cycle dedups paraphrases,
asks a model which of two contradicting memories wins, writes consolidated
syntheses, decays confidence and prunes. The notable part is the dream log:
every dream operation is written with its before and after state, and an admin
can roll a cycle back. The weak part is what the cycle may do. A model's verdict
or a model-written synthesis supersedes memories a user stored, hiding them from
recall at once, with nothing waiting for a person. The rollback does not
reverse three of those changes.

The multi-tenant boundary is the strongest code. Every lexical, vector and
hydration query carries the namespace, the HNSW index is built per namespace,
and a regression test asserts that a share-bearer's recall cannot reach a
foreign namespace's graph edges. Belief is one float, `confidence`, which
recall raises on every hit and the dream cycle lowers. Recall hides a row only
at exactly zero.

## 2. Mental Model

A memory is a row of text in a namespace. It is born `origin = user` at
confidence 1.0, or `dream` at 0.3 when the cycle writes a synthesis
(`internal/service/settings.go:1157`, `:1467`). Nothing marks it candidate or
verified. It stops being believed in one of four ways. Recall excludes the first
three in `internal/service/recall.go:1456-1478` and deleted rows in every SQL
read.

- **Superseded.** A user's content edit inserts a new row and points the old
  row's `superseded_by` at it (`internal/service/update.go:218-281`). The same
  pointer is set by the ingestion judge's UPDATE, by paraphrase dedup, by the
  contradiction phase's loser, and by a synthesis whose confidence reaches 0.85.
  Recall drops the row the moment the pointer is set.
- **Zero confidence.** Only `Demote`, the novelty audit's verdict on a dream,
  writes an exact zero (`internal/storage/memory_repo.go:1817-1835`). Decay and
  contradiction haircuts multiply, so they approach zero and do not reach it.
- **Low novelty.** A demoted dream carries `low_novelty: true` in metadata, and
  recall skips it unless the caller asks for it.
- **Deleted.** `forget` soft-deletes, the pruning phase soft-deletes, and the
  retention sweep hard-deletes soft-deleted rows after 30 days.

Who moves a memory between these is mostly the system. The agent holds
`update` and `forget`, a hard delete included, on its own tool surface. The
enrichment judge and the dream phases are models and heuristics. No path waits
for a person; the admin's lever is the cycle rollback, after the fact.

```mermaid
%% caption: every path that hides a user's memory in nram runs without a person, and the per-cycle rollback reverses only some of them
flowchart TD
  store["store or update<br/>origin user<br/>confidence 1.0"]
  store --> judge{"Enrichment judge<br/>ADD UPDATE DELETE NONE"}
  judge -->|"UPDATE"| sup["superseded_by set<br/>on the older row"]
  judge -->|"DELETE"| del["new row<br/>soft-deleted"]
  judge -->|"ADD or NONE"| live["Live memory"]
  live --> dream["Dream cycle when idle"]
  subgraph phases["Dream phases"]
    direction TB
    para["Paraphrase dedup:<br/>loser superseded"]
    contra["Contradiction: LLM<br/>picks a winner,<br/>loser superseded"]
    synth["Synthesis reaches 0.85:<br/>sources superseded"]
    para ~~~ contra ~~~ synth
  end
  dream --> phases
  phases --> sup
  sup --> hidden["Recall skips it<br/>at once"]
  hidden --> prune["Pruned after 7 days<br/>if never accessed"]
  prune --> purge["Hard-deleted<br/>30 days later"]
  dream --> log["dream_logs row<br/>per operation"]
  log --> rb{"Admin rollback"}
  rb -->|"superseded, confidence,<br/>created, deleted"| restore["Restored"]
  rb -->|"contradiction, paraphrase,<br/>demotion, expiry"| kept["Not reversed;<br/>cycle marked rolled back"]
```

## 3. Architecture

One Go process serves REST under `/v1`, MCP at `/mcp`, OAuth discovery and an
embedded React console, from `cmd/server/main.go`. Storage is SQLite by default
or PostgreSQL, with numbered migrations for each under `migrations/`. Vectors
go to one of three adapters behind one interface
(`internal/storage/vector_store.go:82`). A pure-Go HNSW index keyed by namespace
and dimension sits beside SQLite, while pgvector and Qdrant serve Postgres.
Lexical search is FTS5 kept in step by triggers, or a `tsvector` column
(`migrations/sqlite/000005_memories.up.sql:28-53`).

Three loops run in the process. The enrichment worker pool claims jobs from
`enrichment_queue`, polling every 5 seconds (`internal/service/settings.go:1315`).
The dream scheduler polls every 30 seconds (`:1355`). It runs a cycle for a
project marked dirty by user writes once enrichment is idle, after a
300-second cooldown and at least 600 seconds since the last cycle (`:1155-1156`).
The lifecycle and retention sweepers expire TTLs and purge soft-deleted rows. A
Postgres deployment fans events out over `LISTEN/NOTIFY`; the replay buffer is
an in-process ring (`internal/events/replay.go:1-40`).

Model calls go through a provider registry with separate slots for embedding,
fact extraction, entity extraction, the ingestion judge, the reranker, the dream
cycle and `ask`. Every call is wrapped to record token usage per project.

### Deployment and ergonomics

The binary runs with no other service on SQLite. Storing needs no key: a store
inserts the row and queues enrichment, and recall falls back to keyword search
until an embedding provider is configured. The dream scheduler skips its poll
until embedding, fact and entity providers are all set
(`internal/dreaming/scheduler.go:41-47`, `:243`). Ollama, llama.cpp, vLLM and
SGLang slots make a fully local deployment possible. Install is a prebuilt
archive or `make build`, which compiles the UI and the binary. The store is a
SQL database, readable and repairable with SQL, and the console exports JSON or
NDJSON.

## 4. Essential Implementation Paths

- **Capture.** The MCP `store` tool and the REST handler reach
  `StoreService.Store` (`internal/service/store.go:168-329`). It refuses the
  reserved source `dream` (`:179-185`), returns the existing row when a live row
  in the namespace has the same SHA-256 content hash (`:216-245`), inserts with
  `Origin = OriginUser` (`:258-276`), writes an `ingestion_log` row and enqueues
  one enrichment job (`:282-309`).
- **Enrichment.** `runIngestionDecision` embeds the new memory, finds
  near-duplicates and asks a judge for ADD, UPDATE, DELETE or NONE, falling back
  to ADD on any error (`internal/enrichment/phase_ingestion.go:59-97`). The
  judge's target must be one of the candidates it was shown (`:370-393`). UPDATE
  writes a `supersedes` lineage row and supersedes the older memory
  (`:501-540`); DELETE soft-deletes the new one. Extraction follows, with a
  paraphrase guard that folds a near-duplicate extracted fact into its parent
  and writes an `extracted_fact_suppressed` lineage row
  (`internal/enrichment/worker.go:1421-1430`, `:2706-2790`).
- **Recall.** `RecallService.recallSingle` resolves the namespace and the
  aperture (`internal/service/recall.go:770-944`), runs hybrid search, expands
  the graph from activated entities through `TraverseFromEntity` with the same
  aperture (`:1336-1360`), scores, filters (`:1456-1478`), applies MMR and the
  optional reranker, and fires reinforcement on the results in a goroutine
  (`:1597-1615`).
- **Update.** A tags-only or metadata-only change mutates the row in place. A
  content change calls `updateSupersede` (`internal/service/update.go:218`). It
  builds a new row at confidence 1.0 (`:255`) and calls `SupersedeReplacing`,
  which inserts the row, sets the old row's pointer guarded by
  `superseded_by IS NULL`, and writes the lineage edge with the previous content
  in one transaction (`internal/storage/memory_repo.go:2304-2400`).
- **Forget.** `ForgetService.Forget` checks each id against the project's
  namespace, walks the supersede chain backward, deletes extraction children,
  then soft- or hard-deletes (`internal/service/forget.go:96-260`). Forgetting
  the head forgets the thread.
- **Dream cycle.** The runner executes fourteen phases in the order given in
  `cmd/server/main.go:988-1052`. Paraphrase dedup and contradictions come
  before consolidation, and pruning, weight adjustment and mention recompute
  come last.
- **Rollback.** `POST /v1/admin/dreaming/rollback`
  (`internal/api/handler_admin_dreaming.go:66-76`, `internal/server/router.go:718`) calls
  `RollbackService.Rollback` (`internal/dreaming/rollback.go:50-128`).

## 5. Memory Data Model

`memories` carries `namespace_id`, `content`, `content_hash`, `source`,
`origin`, `tags`, `confidence`, `importance`, `access_count`, `last_accessed`,
`expires_at`, `superseded_by`, `superseded_at`, `enriched`, `metadata`,
`created_at`, `updated_at`, `deleted_at` and `purge_after`
(`migrations/sqlite/000005_memories.up.sql:2-21`, `000019`, `000044`). `origin`
is server-assigned and never read from a request (`internal/model/origin.go:5-23`).
The migration that added it retired the old practice of writing `source =
'dream'` as a control signal (`migrations/sqlite/000044_memory_origin.up.sql`).

`memory_lineage` records `supersedes`, `synthesized_from`, `extracted_from`,
`extracted_fact`, `extracted_fact_suppressed` and `conflicts_with` edges with a
JSON context (`internal/model/lineage.go:11-18`). Its `memory_id` cascades on
hard delete (`migrations/sqlite/000023_memory_fk_cascade.up.sql:57-60`), so
purging a memory removes its lineage.

The graph is `entities`, `entity_aliases` and `relationships`, all namespaced.
A relationship has `valid_from`, `valid_until` and `source_memory`
(`migrations/sqlite/000007_graph_tables.up.sql:21-34`). Both times are record
times: extraction stamps `valid_from` with the source memory's `created_at`
(`internal/enrichment/worker.go:1883`), and `valid_until` is set to the moment a
pruning or dedup pass expires the edge (`internal/storage/relationship_repo.go:990-1030`).
The MCP graph tool hides expired edges unless `include_history` is set
(`internal/mcp/tool_graph_projects.go:303`).

`procedural_entries` is a separate per-user tier of verbatim rules that is
*"never embedded, enriched, consolidated, or surfaced by recall"*
(`migrations/sqlite/000047_procedural_entries.up.sql:1-3`). It has its own four
MCP tools.

Scoping is organization, user, project and namespace. Each user owns a root
namespace with reserved `global` and `about_me` projects. Share tokens grant
named projects only, and the MCP layer refuses a share-bearer that names none
or one off its list (`internal/mcp/server.go:487-498`).

`audit_events` is a separate append-only table of privileged actions. Its 20
action names cover users, organizations, keys, OAuth clients, webhooks,
passkeys, logins, providers and settings, and none names a memory
(`internal/api/audit.go:28-60`).

## 6. Retrieval Mechanics

Recall runs vector search per namespace in the aperture and lexical search per
namespace, fuses them with reciprocal rank fusion, and adds graph-activated
memories with a hop multiplier. The aperture is the project, the user's
`global` and `about_me` namespaces, and for `ask` every owned project
(`internal/service/recall.go:921-944`). Candidates are hydrated through
`GetBatch`, which filters by the aperture and `deleted_at IS NULL`
(`internal/storage/memory_repo.go:288-300`).

The score is relevance times a quality term built from priors: recency,
importance, access frequency, confidence and primary-project origin
(`computeScore`, `internal/service/recall.go:1880-1916`). Confidence weighs
0.05 by default (`internal/service/settings.go:1135`). Per-project weight
overrides merge on top during the sort (`internal/service/recall.go:1423-1452`).
After the threshold come MMR over embeddings, optional tag-prefix
diversification and the optional reranker. Long queries with several facets
can be decomposed into sub-recalls and interleaved.

Three filters remove rows before the threshold (`:1459-1478`): `Confidence ==
0`, `SupersededBy != nil`, and a dream carrying `low_novelty`. The confidence
test is exact. Pruning treats 0.001 as zero (`internal/service/settings.go:1421`),
and a comment in the pruning phase notes that multiplicative haircuts reach
zero only on underflow (`internal/dreaming/phase_pruning.go:420-425`). A
contradiction loser that was not superseded therefore keeps surfacing, ranked
down by a 0.05 weight, until pruning removes it 7 days later.

Every recall raises the surfaced rows' confidence by a factor, capped at 1.0
(`internal/storage/memory_repo.go:1980-2000`). A memory that is retrieved stays
believed; one that is not decays.

## 7. Write Mechanics

The write path blocks only on SQL. The insert, the ingestion log and the enqueue
are synchronous, and the response returns before any model call. A new memory
is lexically searchable at once through the FTS trigger. It becomes vector
searchable after a worker claims its job, which polls every 5 seconds, and
finishes the embedding call.

The ingestion judge can rewrite what was just stored. With the defaults it is
on and not in shadow mode (`internal/service/settings.go:1242-1243`). An UPDATE
verdict hides the older memory; a DELETE verdict soft-deletes the new one. Both
outcomes reach the user only through the row state.

The dream cycle rewrites the store in the background. Each cycle walks a dirty
project's memories through paraphrase dedup, contradictions, consolidation and
pruning under a token budget of 1,024,000 per cycle (`:1153`). Contradiction
pairs go to an LLM that names a winner. Both sides take a confidence haircut
that diminishes with repeated detection of the same pair
(`internal/dreaming/phase_contradictions.go:337-350`). If the winner's
confidence before the haircut exceeds 0.85, the loser is superseded
(`:374-385`). Every user memory is born at 1.0, so in practice the first
verdict supersedes. Consolidation writes a synthesis at 0.3, raises it by an
alignment score against evidence each cycle, and supersedes its sources once it
reaches 0.85 (`internal/dreaming/phase_consolidation.go:446-483`, `:549-588`).

Pruning soft-deletes a superseded row only if `AccessCount == 0` and 7 days
have passed since `SupersededAt` (`internal/dreaming/phase_pruning.go:406-418`).
The comment speaks of zero access since supersession; the check reads the row's
lifetime count, so a superseded memory that was ever recalled is never pruned by
that branch. Confidence decay runs when enabled, which is the default
(`internal/service/settings.go:1271`), and writes only an `slog` line
(`internal/dreaming/phase_pruning.go:142-207`).

A re-store of text the user forgot inserts a new live row, because the hash
lookup reads only live, unsuperseded rows (`internal/storage/memory_repo.go:182-194`).

### Operational cost

Nothing blocks the agent on a model. The dream cycle re-reads every memory in a
dirty project's namespace through pruning on each run. The LLM phases are
budgeted and resume from stamped metadata, so a cycle's cost tracks what changed
and the per-cycle cap. Recall returns only what the client requests, bounded by
`recall.max_limit` (default 50) and a per-tool byte budget. The server returns
JSON to the client and does not touch a provider's prompt prefix.

## 8. Agent Integration

The MCP server registers 17 tools (`internal/mcp/server.go:335-345`): `store`,
`store_batch`, `update`, `get`, `recall`, `ask`, `list`, `forget`, `graph`,
`list_projects`, `delete_project`, `update_project`, `about_me` and four
`procedural_*` tools. The recall tool's description tells the model to
*"ALWAYS recall at the start of a new task"* (`internal/mcp/tool_recall.go:23`).
Injection is the client's job; the server pushes nothing into a prompt.

The agent's reach is wide. `forget` takes `hard: true` for a permanent delete
(`internal/mcp/tool_forget_enrich.go:28`), and `delete_project` sits on the same
surface. A readonly role refuses every write (`internal/mcp/server.go:403-415`).
`ask` is registered always and refuses until an operator enables it
(`internal/service/settings.go:810-815`). Adapting nram to another agent costs a
URL: `claude mcp add --transport http nram http://localhost:8674/mcp`.

## 9. Reliability, Safety, and Trust

**Scope is enforced on every read path, and the mark is awarded.** The recall
tool looks up the project, `global` and `about_me` by slug under the
authenticated user's own namespace (`internal/mcp/tool_recall.go:103-161`).
`SearchByText` filters `m.namespace_id` on both backends
(`internal/storage/memory_repo.go:2568-2600`), pgvector joins on
`p.namespace_id` (`internal/storage/pgvector_store.go:307-330`), and
`GetBatch` filters on the aperture. Updates and forgets read the target through
`GetByID(id, namespaceID)`, so an id from another project reads as not found
(`internal/service/forget.go:214-225`). Graph traversal is bounded by the
aperture in the storage call; the isolation test's fixture comment says
`ListByEntity` itself has no namespace filter
(`internal/service/recall_share_isolation_test.go:14-19`).

**The dream log is the nearest thing to a mutation audit, and `audit_log` is
withheld.** `DreamLogWriter.LogOperation` writes one row per operation with
phase, sub-phase, operation, target and before and after JSON
(`internal/dreaming/log_writer.go:31-79`), and the repository never updates a
row. It does delete them, which is the first reason the mark is withheld.

- **Rows are deleted.** `DeleteByCycle` removes every row of a cycle
  (`internal/storage/dream_log_repo.go:110-114`). Its one caller is the
  retention sweep, which writes a `dream_log_summaries` row of operation counts
  and then deletes the cycle's detail once the cycle completed more than 30 days
  ago (`internal/dreaming/retention.go:44-104`, `:97`,
  `internal/service/settings.go:1159`). Rollback does not call it. A second
  delete, `DeleteOlderThan`, removes a project's rows older than a cutoff
  (`internal/storage/dream_log_repo.go:124-131`) and has no caller at the pin.
- **It records the dream cycle only.** A user's store, update and forget, the
  ingestion judge's UPDATE and DELETE, and confidence decay never reach it. An
  update leaves a `supersedes` lineage row holding the previous content; a
  forget leaves nothing beyond `deleted_at`, and a hard delete leaves nothing.
- **Some rows carry no before state.** Contradiction and paraphrase rows log the
  result with a null before state
  (`internal/dreaming/phase_contradictions.go:445-455`, `:929-935`).

**Rollback restores less than the log records.** `reverseOperation` handles
memory created, deleted, superseded and confidence-adjusted, and entity and
relationship changes (`internal/dreaming/rollback.go:131-161`). It treats
`contradiction_detected` as informational and returns nil, with the comment
that the phase *"doesn't mutate memories"* (`:151-154`). The phase does mutate
them: it haircuts both sides and may supersede the loser
(`internal/dreaming/phase_contradictions.go:392-418`). `paraphrase_superseded`,
`memory_demoted`, `memory_rejected`, `relationship_expired` and `phase_summary`
fall to the default branch and return an unknown-operation error. Rollback
collects those errors and marks the cycle rolled back anyway (`:84-128`).
Eleven of the fourteen phases log a `phase_summary` row, so a rollback of a
typical cycle reports errors, and the supersessions behind a contradiction or paraphrase verdict stay
in place. After the retention window the log is empty, and rollback marks the
cycle rolled back having reversed nothing (`:62-68`).

**Trust state is withheld.** Belief is the `confidence` float. Recall filters
only its exact zero, which only `Demote` writes, and otherwise ranks with it.
`low_novelty` is a metadata flag on dreams that recall does filter, but it
records a value judgement, that a synthesis adds nothing over its sources, and
nothing marks a memory as unverified or disbelieved. `origin` is provenance.

**Human review is withheld.** No memory state waits for a person. The ingestion
judge and the dream verdicts apply directly. The person's levers are the admin
rollback and the console's editor, both after the write.

**Tombstone and bitemporal are withheld.** Forget is record-level, and the hash
dedup ignores deleted rows, so forgotten text stored again is a new live row.
Relationship validity is two record times, as section 5 shows; memories carry
no validity field.

**Concurrency is handled with care.** Supersede writes guard on
`superseded_by IS NULL` and roll back the loser
(`internal/storage/memory_repo.go:1842-1872`). Read-modify-write on a memory
goes through `MutateInLock`, a Postgres advisory lock or an in-process mutex.
Ingestion fails open to ADD so a fault never loses a memory.

**A declared conflict detector is unwired.** `enrichment.NewConflictDetector`
writes `conflicts_with` lineage at ingest time
(`internal/enrichment/conflict.go:79-200`) and is constructed only in its own
tests. Contradiction detection happens in the dream cycle alone.

Content sent to the ingestion judge is fenced as untrusted data
(`internal/enrichment/phase_ingestion.go:400-414`). Nothing else stops an agent
from storing a false memory, and a stored false memory competes on confidence
like any other.

## 10. Tests, Evals, and Benchmarks

The repository commits 343 Go test files and 28 UI test files. CI is configured
in `.github/workflows/ci.yml`. I ran none of them. The suite is dense around
recall, supersede chains, the dream phases and the storage layer. Real-SQL
tests exist, such as `TestUpdateAndForgetChain_RealSQL`, which migrates a fresh
SQLite file, updates twice and forgets the head
(`internal/service/update_chain_integration_test.go:33`).

Three committed cases assert that particular material must not be retrieved,
each with a positive control in the same result:

- `TestRecall_ZeroConfidenceFiltered` gives the zero-confidence row the top
  vector score, 0.99, beside a kept row at 0.50, and asserts exactly one result,
  the kept row (`internal/service/recall_test.go:1754-1795`).
- `TestRecall_IncludeLowNovelty_BypassesDreamFilter` asserts the demoted dream
  absent by default and both rows present with the opt-in
  (`internal/service/recall_test.go:1267-1320`).
- `TestRecall_ShareBearerAperture_SuppressesForeignGraphEdges` asserts a
  foreign-namespace relationship and entity absent and the in-aperture edge
  present. A counter-test asserts the owner's aperture does see it
  (`internal/service/recall_share_isolation_test.go:96-140`).

All three run the real `RecallService` over in-package mocks of the
repositories and vector store. They test the service's filters, not the SQL
predicates. No case in the recall service's tests seeds a superseded or deleted
row, so recall's superseded filter has no negative case in that suite.

The dream log's tests are thin. `TestDreamLogRepo_RoundtripsSubPhase` round-trips
one row, and `rollback_test.go` has one test, entity-delete reversal
(`internal/dreaming/rollback_test.go:17`). Nothing tests the rollback of a
contradiction or paraphrase cycle.

There is no paper, and no benchmark harness or result is committed to this
repository. The README's comparisons to Mem0, Letta and Zep are a feature
table, not a measurement.

## 11. For Your Own Build

### Steal

- **Supersede by insert, in one transaction, guarded on the old pointer being
  null.** An edit never overwrites text, two writers cannot both extend a
  chain, and the previous content rides in the lineage row.
- **A server-assigned origin column that the request cannot set,** and a
  recursion guard keyed on it so syntheses are never re-consolidated or
  re-judged.
- **Put the aperture into the storage call,** not a post-filter over a
  traversal, and pair the leak test with a counter-test that the legitimate
  cross-tier edge still appears.
- **Log every background mutation with its before state,** keyed by cycle, so
  one cycle can be reversed as a unit.

### Avoid

- **A rollback whose switch does not match the writer's vocabulary.** Every
  operation a phase can log needs a reverse or an explicit refusal, and a
  rollback with errors should not mark the cycle rolled back.
- **An exact-zero kill signal beside multiplicative haircuts.** Filter on the
  same floor the pruner uses, or the demoted row keeps surfacing for a week.
- **A supersede threshold that every new memory already exceeds.** A model's
  pairwise verdict then hides a user's memory on first detection.
- **Retaining the audit detail for less time than a mistake takes to notice.**
  A count after 30 days cannot be rolled back.

### Fit

nram suits a person or a small team who want one server behind every AI client,
with real authentication, and who accept that the store curates itself. The
operator budget is modest: one binary, SQLite, and a few model slots that can
be local. The design assumes the dream cycle's judgement is good enough to act
on without review. Anyone whose memory must be correctable and defensible, or
who must explain later why a stored fact stopped appearing, should either
disable dreaming and the ingestion judge or look elsewhere. The supersessions
are recorded and partly reversible, but no person sees them first.

## 12. Open Questions

- Should `reverseOperation` restore the contradiction loser and paraphrase
  supersessions? The `after_state` carries `superseded_by`, so the loser's id
  and the pointer to clear are both on the row.
- Is the `AccessCount == 0` test in the superseded-prune branch meant to read
  access since supersession, as its comment says?
- Is `NewConflictDetector` meant to be wired into enrichment, or is it a
  remnant superseded by the dream-cycle contradiction phase?
- Does admin re-extraction restore extracted facts a user forgot while their
  parent memory lived? Answering it needs a run.
- What do operators see when a contradiction verdict hides their memory? The
  console's dream view was not read.

## Appendix: File Index

- **Storage and schema:** `migrations/sqlite/000005`, `000007`, `000016`,
  `000019`, `000023`, `000030`, `000044`, `000047`;
  `internal/storage/memory_repo.go`, `relationship_repo.go`,
  `dream_log_repo.go`, `pgvector_store.go`, `hnsw_store.go`;
  `internal/model/memory.go`, `origin.go`, `lineage.go`, `dream.go`.
- **Write path:** `internal/service/store.go`, `update.go`, `forget.go`;
  `internal/enrichment/phase_ingestion.go`, `worker.go`, `conflict.go`.
- **Retrieval path:** `internal/service/recall.go`, `rrf.go`, `mmr.go`.
- **Background:** `internal/dreaming/scheduler.go`, `runner.go`,
  `phase_contradictions.go`, `phase_consolidation.go`, `phase_paraphrase_dedup.go`,
  `phase_pruning.go`, `log_writer.go`, `rollback.go`, `retention.go`;
  `internal/service/lifecycle.go`.
- **MCP and API:** `internal/mcp/server.go`, `tool_recall.go`, `tool_store.go`,
  `tool_update_get.go`, `tool_forget_enrich.go`; `internal/api/audit.go`,
  `handler_admin_dreaming.go`, `handler_forget.go`; `cmd/server/main.go`.
- **Tests:** `internal/service/recall_test.go`,
  `recall_share_isolation_test.go`, `update_chain_integration_test.go`;
  `internal/dreaming/rollback_test.go`; `internal/storage/dream_log_repo_test.go`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern
was first run against a term it ought to match.

- `git grep -n -i -E 'valid_from|event_time|valid_at|observed_at' -- migrations/sqlite` — only the `relationships` table in `000007` and its rebuild in `000023`; no memory column. Control: `git grep -c -i 'valid_from' -- migrations/sqlite/000007_graph_tables.up.sql` — 2.
- `git grep -n -E 'NewConflictDetector\('` — the definition at `internal/enrichment/conflict.go:79` and three calls in `conflict_test.go`; no production caller.
- `git grep -n -i -E 'approve|pending_review|needs_review' -- internal/mcp internal/service internal/storage/memory_repo.go migrations` — no match. Control: `git grep -c -i 'approve' -- internal/server/router.go` — 2, the OAuth consent route.
- `git grep -n -E 'AuditAction[A-Za-z]+[[:space:]]*=[[:space:]]*"memory'` — no match. Control: `git grep -c -E 'AuditAction[A-Za-z]+[[:space:]]*=' -- internal/api/audit.go` — 20.
- `git grep -l 'tryAudit(' -- internal/api ':!*_test.go'` — `audit.go`, `handler_admin_orgs.go`, `handler_admin_users.go`, `handler_self_service.go`, `handler_webauthn.go`; no memory or forget handler.
- `grep -n -E 'UPDATE|INSERT|DELETE' internal/storage/dream_log_repo.go` — INSERT at `:44`, `:47`, `:155`, `:158`; DELETE at `:112`, `:114`, `:129`, `:131`; no UPDATE.
- `git grep -n -E 'DeleteByCycle|DeleteOlderThan' -- '*.go' ':!*_test.go'` — `DreamLogRepo.DeleteByCycle` is called from `internal/dreaming/retention.go:97` only; the `DeleteOlderThan` call in `internal/logging/retention.go:46` is on the log-entry repository, and `DreamLogRepo.DeleteOlderThan` has no caller.
- `git grep -n -i -E 'rejected_value|suppress(ed)?_values|blocklist|denylist' -- '*.go' ':!*_test.go'` — no match; `git grep -n -i 'tombstone' -- '*.go' ':!*_test.go'` — comments naming soft-deleted rows and the re-extraction graph reset only.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|longmemeval|locomo'` — no match.
- `git grep -l 'DreamOpPhaseSummary' -- internal/dreaming ':!*_test.go'` — eleven phase files. `git grep -n -E 'DreamOpContradictionDetected|DreamOpParaphraseSuperseded|DreamOpPhaseSummary' -- internal/dreaming/rollback_test.go` — no match; the file holds one test function. Control: `git grep -c 'DreamOpEntityDeleted' -- internal/dreaming/rollback_test.go` matches.
- `git grep -n -E 'SupersededBy|DeletedAt' -- 'internal/service/recall*_test.go'` — no match, so no recall-service case seeds a superseded or deleted row. Control: `git grep -c 'SupersededBy' -- internal/service/update_test.go` — 5.

## History

**2026-12-10** — [`ee4420d6007ff58c8d5be2d90aef9dcd7190ee9f`](https://github.com/nram-ai/nram/commit/ee4420d6007ff58c8d5be2d90aef9dcd7190ee9f) — first report, at the dependency-update commit that bumps the version to 0.18.69, dated 9 November 2026. Two marks, `scope_enforced` and `negative_eval`; `audit_log` is withheld because `dream_logs` rows are deleted by the retention sweep and cover only the dream cycle ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, one build-time execution surface and one unpinned surface. Read with `git grep` and `sed` from a full clone; the React console and the OAuth, WebAuthn and OIDC code were not read beyond where the memory path reaches them. Nothing installed, built or run.
