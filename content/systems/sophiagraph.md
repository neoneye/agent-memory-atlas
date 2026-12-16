---
title: "SophiaGraph"
eyebrow: "A typed memory substrate that stages candidates, keeps two clocks on facts and one on records"
description: "A Python library of typed agent memory on SQLite: scoped records, a candidate review queue, bitemporal facts and an append-only changefeed, with no model calls."
root: ../..
page_kind: system
source_name: "openminion/sophiagraph"
source_url: https://github.com/openminion/sophiagraph
archive_name: "openminion--sophiagraph"
revision: eab1964dc47fa20e2f2e8bc7f406bbe1c8eed3c5
revision_url: https://github.com/openminion/sophiagraph/commit/eab1964dc47fa20e2f2e8bc7f406bbe1c8eed3c5
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml; NOTICE reserves the names and disclaims any token or affiliation; no rider"
size: "57,329 lines of Python in 220 modules under src/sophiagraph; the memory core is storage/sqlite/__init__.py (2,541 lines), storage/memory.py (1,847), storage/sqlite/typed_graph.py (1,019), query/retrieval.py (534) and candidate_review.py (346)"
activity: "229 commits from 23 May to 29 September 2026, 216 by J and 13 by wire; version 0.0.12, marked alpha"
tests: "101 test files with 768 test functions in 24,061 lines, most parametrised over the in-memory and SQLite stores; none run for this report"
capabilities: "trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "the candidate table ahead of the record store | src/sophiagraph/models/primitives.py:54, src/sophiagraph/storage/sqlite/schema.py:166-176, src/sophiagraph/candidate_review.py:187-222, :236-240, :259-267, src/sophiagraph/workbench_actions.py:285 | a candidate is proposed, approved, rejected or promoted; no list, search or retrieval path reads sophiagraph_candidates, and the promotion plan, the workbench promotion and the gateway's promote_candidate refuse a candidate that is not approved. Limits: the store's own promote_candidate reads no status, put_candidate and a direct-mode import accept any status, and the shipped MCP tools and HTTP routes write records without passing through the table | tests/test_candidate_review_queue.py:98-123 test_candidate_promotion_requires_approval_and_evidence"
  bitemporal: "the fact table | src/sophiagraph/storage/sqlite/schema.py:400-416, src/sophiagraph/storage/sqlite/typed_graph.py:274-331, :333-393, src/sophiagraph/query/context_assembly.py:327-339 | list_facts filters valid_from and valid_to at valid_at and observed_at at learned_at; record_contradiction closes the target with invalidated_at and superseded_by_fact_id and leaves its validity alone; the temporal_fact context mode passes both instants. Limit: records, the main store, close one valid_to for both axes | tests/test_temporal_convergence.py:271-297 test_valid_at_window, test_learned_at_excludes_facts_observed_later"
  scope_enforced: "record list and search, and graph expansion | src/sophiagraph/storage/sqlite/__init__.py:286-340, :342-370, src/sophiagraph/storage/memory.py:176-207, src/sophiagraph/query/retrieval.py:394 | ListQueryOptions and SearchQueryOptions take a required scopes list; list_records writes scope IN and an OR of namespace column groups into the SQL, search_records filters what it returns, and graph expansion drops a neighbour outside the requested scopes. Facts, contradictions and embeddings carry a namespace and no scope | tests/test_certification_suite.py:106-137 test_cert_namespace_isolation_filters_records, tests/test_hybrid_retrieval.py:178-210 test_graph_expansion_keeps_requested_scope"
  audit_log: "the SQLite store's changefeed | src/sophiagraph/storage/sqlite/schema.py:236-260, src/sophiagraph/storage/sqlite/changefeed.py:44-105, src/sophiagraph/storage/sqlite/__init__.py:231-243, :1443-1455 | sophiagraph_change_events takes an AUTOINCREMENT cursor and an INSERT OR IGNORE row for every put of a record, candidate, relation, link, fact or contradiction and a delete row for a tombstone; no statement in the tree updates or deletes a row. Limits: cascade_tombstones removes relations, links, blocks and embeddings with no event, rows carry no actor, and the in-memory store's feed is lost on exit | tests/test_changefeed.py:63-89 test_changefeed_orders_and_filters_by_namespace"
  negative_eval: "record read path, scope and value | tests/test_certification_suite.py:106-137, tests/test_hybrid_retrieval.py:178-210, tests/test_retrieval_deletion_mcp_contracts.py:64-95 | the first asserts alpha-rec present and beta-rec absent under one shared scope; the second seeds a related record in agent:private and asserts the hits equal rec-1; the third asserts each instant returns only the value then current; all three run on both stores | test_cert_namespace_isolation_filters_records, test_graph_expansion_keeps_requested_scope, test_bitemporal_valid_at_and_believed_at"
stack_storage: "sqlite, memory, graph, qdrant"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed MemoryRecord with scope, type from 21 kinds, JSON or text content, source, confidence, evidence refs and validity fields; beside it candidates, entity facts with two clocks, contradictions, relations, links, blocks, episodes and procedures"
  storage: "One SQLite file with a table per object kind and payload_json beside indexed columns, or an in-process dictionary store; optional Kuzu, Neo4j and Qdrant adapters"
  retrieval: "Scope and namespace filtered listing with a substring match in Python; a hybrid pipeline of keyword, caller-scored vector, relation expansion, recency, source weight and rerank fused by RRF; FTS5 only on the structural search path"
  write: "Explicit typed puts from host code, the MCP put tool or an HTTP PUT; a candidate path staged by the host or by a bundle import in candidate mode and promoted after an approve decision; no extraction and no model call"
  update_delete: "put_record replaces by id; supersede and invalidate close valid_to; tombstone_record marks is_deleted and keeps the row; cascade_tombstones also deletes relations, links, blocks and embeddings; contradictions close facts with invalidated_at"
  scoping: "A required scope string of session, agent, project or global plus eight optional namespace columns, both filtered in SQL on records; facts and embeddings filter by namespace alone; an authorised gateway intersects delegated grants"
  integration: "Python library first; sophiagraph-server exposes eight MCP tools over stdio and REST routes over HTTP, with a workbench action route for approve, reject and promote; a local UI preview"
  background: "None run by the package; projection workers, lifecycle policies and sync are functions a host schedules"
  trust: "Candidate status gates promotion on the review path; record source is a provenance label used as a ranking weight; a richer lifecycle state machine is defined as data types that nothing in the store persists"
  strengths: "A required scope on every record read; facts that keep validity apart from observation and close by contradiction without losing either; an append-only changefeed nothing rewrites; deterministic, model-free paths with must-not cases run against both stores"
  risks: "Records close one valid_to for both clocks; the store's promote_candidate ignores the review status and the host contract test uses it; the reviewer is a caller string or the same HTTP principal that writes; search scans every in-scope row; a delta carrying a deletion fails to import"
---

## 1. Executive Summary

SophiaGraph is a Python library that stores typed agent memory in SQLite or in
process. It is the memory package of the OpenMinion runtime and runs without
it. Nothing in it calls a model: a host or an agent hands it typed records,
candidates and facts, and it scopes, versions and serves them. The notable
part is the fact table, which keeps validity apart from observation and closes
a fact by contradiction without touching either. Beside it sits a
changefeed that nothing rewrites. The weak part is the main record store.
There one `valid_to` ends both a record's truth and the store's belief in it.
The candidate review it builds is skipped by the store's own promote and by
the MCP and HTTP write routes.

The design's stance is in `README.md:162-174`: no orchestration, no inference
from prose, no embedding calls, *"explicit typed inputs"*. The server enforces
that as a closed set of eight MCP tools and a list of banned semantic verbs
(`src/sophiagraph/server/tools.py:26-54`). What remains is a substrate with
more declared contracts than live paths. A six-state trust lifecycle, a trust
score and a source allowlist on retrieval filters are all defined and never
read by the store. The memory a reader adopts is the record table, the
candidate table and the fact table, and this report reads those.

## 2. Mental Model

A memory is a `MemoryRecord`: an id, a `scope` such as `agent:demo`, one of
21 types from `pin` to `goal_revision`, content as text or JSON, a `source`
label, a confidence float, evidence refs and three time fields
(`src/sophiagraph/models/record.py:78-108`,
`src/sophiagraph/models/primitives.py:23-57`). The store treats it as ground
truth from the moment it is put. Nothing extracts, merges or scores it. A
record stops being current when its `valid_to` passes, which
`supersede_record`, `invalidate_record` and `tombstone_record` all set
(`src/sophiagraph/storage/record_lifecycle.py:70-118`,
`src/sophiagraph/storage/sqlite/__init__.py:1423-1456`).

**There is a second way in, through a candidate.** A `MemoryCandidate` carries
the same content plus a `status` of `proposed`, `approved`, `rejected` or
`promoted`, a `claim_key` and a polarity of `asserts` or `negates`
(`src/sophiagraph/models/candidate.py:87-110`,
`src/sophiagraph/trust/types.py:11`). It lives in its own table, which no
list, search or retrieval path reads. `apply_candidate_review` records an
approve or reject with a reviewer name, and promotion builds a new record from
an approved candidate (`src/sophiagraph/candidate_review.py:187-287`). A
rejected candidate stays a row; nothing compares a later candidate's value or
`claim_key` with it.

**A fact is the third kind, and the only one with two clocks.** A `Fact` is a
subject, predicate and object with `valid_from` and `valid_to` for when it
held, and `observed_at` and `invalidated_at` for when the store learned it and
stopped believing it (`src/sophiagraph/models/entity_fact.py:168-200`). A
`Contradiction` names a target and a contradicting fact and a decision:
`supersedes`, `invalidates_target` or `both_valid`. The first two set the
target's `invalidated_at` to the decision time and leave its validity as it
was (`src/sophiagraph/storage/sqlite/typed_graph.py:333-393`).

Records do not get that split. Their validity runs from `event_time`, their
belief from `created_at`, and both end at the same `valid_to`
(`src/sophiagraph/query/temporal.py:42-61`). Supersession sets that end to the
new record's `created_at`, a record time standing in for the end of validity
(`src/sophiagraph/storage/record_lifecycle.py:70-83`). An invalidation dated
in the past moves the end of belief back with it.

```mermaid
%% caption: Records arrive directly or through the candidate table; the review path gates promotion and the store's own promote does not; facts keep two clocks and records one; every write appends to the changefeed
flowchart TD
  caller["Host code, MCP tool<br/>or HTTP route"]
  caller --> direct["put_record<br/>knowledge_put_record<br/>PUT knowledge/records"]
  caller --> stage["put_candidate, or<br/>bundle import with<br/>trust_mode candidate"]
  stage --> proposed["sophiagraph_candidates<br/>status proposed<br/>read by no search"]
  proposed --> review{"apply_candidate_review<br/>reviewer: a caller string<br/>or the HTTP principal"}
  review -->|"reject"| rejected["status rejected<br/>row kept, value<br/>not blocked later"]
  review -->|"approve"| plan["promotion plan:<br/>approved, evidence<br/>refs from candidate"]
  proposed -.->|"store.promote_candidate<br/>reads no status"| record
  plan --> record["sophiagraph_records<br/>valid_to open"]
  direct --> record
  record --> read["list and search:<br/>scope IN, namespace,<br/>valid_to open or as-of"]
  record --> close["supersede, invalidate,<br/>tombstone: one valid_to<br/>ends both clocks"]
  close ~~~ facts
  facts["Fact rows: valid_from,<br/>valid_to beside<br/>observed_at, invalidated_at"]
  facts --> contra["record_contradiction<br/>sets invalidated_at,<br/>validity untouched"]
  contra ~~~ feed
  feed["Every put and tombstone<br/>appends a row to<br/>sophiagraph_change_events"]
```

## 3. Architecture

The package is a library with two stores behind one protocol:
`SophiaGraphSqliteStore` and `SophiaGraphMemoryStore`, created by
`create_sqlite_store` and `create_memory_store`. Every store method writes
synchronously. The SQLite schema holds a table per object kind, each with
indexed columns for scope, type and the eight namespace dimensions beside a
`payload_json` copy of the whole object (`src/sophiagraph/storage/sqlite/schema.py:125-776`).
Two FTS5 tables index records and document blocks for the structural search
path (`src/sophiagraph/storage/sqlite/fts.py:11-26`).

Around the stores sit an authorised gateway for delegated child agents
(`src/sophiagraph/access/gateway.py`), a hybrid retrieval pipeline
(`src/sophiagraph/query/retrieval.py`), a context assembler with six modes
(`src/sophiagraph/query/context_assembly.py:641-689`), and optional Kuzu,
Neo4j and Qdrant adapters. A server package exposes the store over MCP stdio
and HTTP (`src/sophiagraph/server/`). The one hard dependency is
`graphfakos`, the same organisation's graph-view package (`pyproject.toml:25-27`).

### Deployment and ergonomics

Nothing has to run besides the Python process and a file. No API key is
needed to store or read anything, and the library is fully local. Install is
`pip install sophiagraph`, with extras for each optional backend. The store is
an SQLite file whose rows carry their whole object as JSON, so it is readable
and repairable with `sqlite3`.

The server's default is a trap for an operator. `sophiagraph-server
serve-stdio` defaults to `--backend memory`, so a server started without flags
keeps nothing past its process (`src/sophiagraph/server/__main__.py:154-158`).
HTTP refuses a non-loopback bind without authentication. On loopback with the
default `none` mode every caller is `local-operator`
(`src/sophiagraph/server/http.py:566-576`,
`src/sophiagraph/server/runtime_hardening.py:58-62`).

## 4. Essential Implementation Paths

- **Direct write.** `put_record` stamps an optional integrity hash, writes the
  row with `INSERT OR REPLACE`, refreshes the FTS row and appends a change
  event in one transaction (`src/sophiagraph/storage/sqlite/__init__.py:231-243`,
  `:193-229`). The MCP `knowledge_put_record` handler builds a `MemoryRecord`
  from the JSON it is given, `source` included, and calls it through the
  gateway (`src/sophiagraph/server/backend.py:185-203`). The HTTP `PUT
  /v1/knowledge/records/` route does the same (`src/sophiagraph/server/http.py:280`).
- **Candidate write.** `put_candidate` writes a candidate with whatever status
  it carries (`src/sophiagraph/storage/sqlite/__init__.py:977-1005`). Two
  in-tree producers stage `proposed` candidates: a bundle import with
  `trust_mode="candidate"` turns every imported record into one with
  `source="imported"`, and the UI preview seeds one
  (`src/sophiagraph/storage/portability_helpers.py:80-101`,
  `src/sophiagraph/ui/preview_support.py:215`). A direct-mode import, the
  default, writes the bundle's candidates with their stored status
  (`src/sophiagraph/portability/models.py:41`,
  `src/sophiagraph/storage/portability_helpers.py:118-120`).
- **Review and promotion.** `apply_candidate_review` sets `approved` or
  `rejected` and a `CandidateReview(reviewer, decided_at, note)`, and passes
  an audit event to a recorder that defaults to a no-op
  (`src/sophiagraph/candidate_review.py:187-222`). `build_candidate_promotion_plan`
  and `apply_candidate_promotion_plan` refuse a candidate that is not
  approved and evidence refs it does not carry, then call the store's
  `promote_candidate` (`:225-287`). That store method builds the record and
  marks the candidate `promoted` without reading its status
  (`src/sophiagraph/storage/sqlite/__init__.py:1053-1083`).
- **Retrieval.** `list_records` and `search_records` are the read path every
  surface reaches (section 6).
- **Correction and deletion.** `supersede_record` and `invalidate_record` set
  `valid_to` and a reason (`src/sophiagraph/storage/record_lifecycle.py:86-118`).
  `tombstone_record` sets `is_deleted`, `deleted_at` and `deleted_reason`. It
  sets `valid_to` to the deletion time when the record has none and keeps the
  content in the row (`src/sophiagraph/storage/sqlite/__init__.py:1423-1456`).
  `cascade_tombstones` adds hard deletes of relations, links, blocks and
  embeddings (`:1458-1527`). Facts close through `record_contradiction`.
- **Background.** None. Projection to graph backends, lifecycle policies,
  retention and sync are functions a host calls on its own schedule.
- **Tests.** `tests/`, 101 files; section 10.

## 5. Memory Data Model

**Scope is a string and a namespace is eight columns.** A scope matches
`^(session|agent|project|global):[A-Za-z0-9._:-]+$`
(`src/sophiagraph/models/primitives.py:72`). A `MemoryNamespace` has optional
`tenant_id`, `org_id`, `user_id`, `agent_id`, `session_id`,
`conversation_id`, `project_id` and `graph_id`, and a record without one
derives it from its scope (`src/sophiagraph/models/namespace.py:99-177`). The
record table carries both as indexed columns
(`src/sophiagraph/storage/sqlite/schema.py:130-152`). Facts, entities,
contradictions, episodes and embeddings carry a namespace and no scope.

**Provenance is labels and refs.** `source` is one of `user_said`,
`tool_output`, `agent_inferred`, `validated` or `imported`, and its default is
`agent_inferred` (`src/sophiagraph/models/record.py:90`). Any writer may set
`validated`. `evidence_refs` are `ArtifactRef` values with a sha256 and a size.
Facts take an `EntityFactProvenance` with a closed `source_kind` and a
required `actor` string (`src/sophiagraph/models/entity_fact.py:93-111`).

**Temporal fields.** Records have `created_at`, `updated_at`, `event_time`,
`valid_to`, `expires_at` and `last_hit_at`; facts have the four clock fields
of section 2. Records carry `supersedes_id` and `superseded_by_id`, and
`history(scope, type, key)` lists every row sharing a key
(`src/sophiagraph/storage/sqlite/__init__.py:1564-1579`).

**Declared and not stored.** `SelfImprovingMemoryLifecycle` defines a
`trust_state` of `candidate`, `provisional`, `trusted`, `pinned`, `suppressed`
or `superseded`, a transition table, an event history and a retrieval packet
that omits all but `trusted` and `pinned`
(`src/sophiagraph/models/self_improvement_types.py:10-17`, `:97-107`,
`src/sophiagraph/models/self_improvement.py:56-92`, `:209-236`). No store
method persists it and no read path consults it. `TrustScore` is a dataclass
nothing constructs (`src/sophiagraph/trust/types.py:25-52`).

## 6. Retrieval Mechanics

**The base read is a filtered listing.** `list_records` requires a `scopes`
list. It writes `scope IN (...)`, optional type and tier clauses, the OR of
namespace column groups and, with no temporal option, `valid_to IS NULL OR
valid_to > now` (`src/sophiagraph/storage/sqlite/__init__.py:286-340`).
With `valid_at`, `as_of`, `believed_at` or `effective_during` it drops the
`valid_to` clause and filters in Python by `record_matches_bitemporal`.

**Search is a substring scan.** `search_records` lists every in-scope row
with no limit, keeps those whose lowercased title, key, content, tags or
entities contain the lowercased query, then slices
(`src/sophiagraph/storage/sqlite/__init__.py:342-370`,
`src/sophiagraph/storage/record_lifecycle.py:13-35`). There is no ranking
beyond `updated_at` order. The cost grows with the scope, not the hit count.
`SearchQueryOptions.filters` takes a `RetrievalFilters` with
`min_confidence` and `source_allowlist`, and no store reads either field
(`src/sophiagraph/models/record.py:158-177`).

**The hybrid pipeline fuses stages by reciprocal rank.**
`assemble_retrieval` runs keyword, vector, graph, recency, trust and rerank
in a fixed order (`src/sophiagraph/query/retrieval.py:239-346`). The keyword
stage scores the `search_records` order linearly. The vector stage lists
stored embeddings for the request's namespaces and hands them to a
caller-supplied `VectorAdapter`; the package ships none. Graph expansion
follows relations one hop and drops a neighbour whose scope is not in the
request (`:394`). Each stage is ranked separately and scored
`1/(60 + rank)`, with rerank scores added on top (`:72-105`). The trust stage
is a per-`source` weight, so provenance ranks and never filters.
A host-supplied eligibility callback can exclude a record at any stage and
reports it as an omission.

**Context assembly is bounded by count.** `assemble_context` builds a
package in one of six modes, and `_apply_budget` cuts it at `max_items`
(default 50), with an optional per-record character cap
(`src/sophiagraph/query/context_assembly.py:85-103`,
`src/sophiagraph/query/context_types.py:204-205`). The `temporal_fact` mode
passes `valid_at` and `learned_at` straight to `list_facts` (`:327-339`). No
mode counts tokens.

## 7. Write Mechanics

Writes are explicit and synchronous. A put is visible to the next read with
no lag, and nothing blocks on a model because nothing calls one. There is no
deduplication: `put_record` replaces by id, and `upsert_record` replaces the
newest row for a `(scope, type, key)` triple
(`src/sophiagraph/storage/sqlite/__init__.py:245-276`).

**Correction keeps the old row.** Supersession and invalidation close the old
record and leave its content. Tombstoning keeps the content too and marks the
row deleted. `erasure_audit_export` lists tombstoned rows, and its `cascaded`
flag reads `meta["cascade_deleted"]`, which no code writes, so every entry
says `False` (`:1529-1562`).

**The changefeed records every put.** Each put appends the whole object as
`payload_json`, and a tombstone appends a `delete` row with the id, time and
reason (`src/sophiagraph/storage/sqlite/changefeed.py:80-105`,
`src/sophiagraph/storage/sqlite/__init__.py:1443-1455`). Redaction is a put of
the redacted record, so the feed keeps the earlier content beside it
(`src/sophiagraph/privacy_ops.py:79-142`, `:412-446`). The relation, link,
block and embedding deletes in `cascade_tombstones` emit no event.

**A delta with a deletion in it does not import.** `export_delta` ships the
feed's events, and `import_delta` reads every `record` event's payload as a
whole record. A tombstone's `delete` event has no `scope`, so
`record_from_dict` raises `missing required field: scope`
(`src/sophiagraph/storage/sqlite/portability.py:312-322`,
`src/sophiagraph/portability/row_codec.py:39-42`, `:78-80`). The SQLite
import runs in one transaction and rolls back. Nothing in the package calls
`import_delta`, and the committed delta tests carry no deletion.

**No background pass touches the store.** Retention, lifecycle policies and
projection run when a host calls them.

## 8. Agent Integration

The agent-facing surface is small. `sophiagraph-server serve-stdio` registers
exactly eight MCP tools: capabilities, put, get, list and search records,
list relations, and export and import a snapshot
(`src/sophiagraph/server/tools.py:26-35`). `register` refuses any other name,
and a closed set of semantic verbs such as `summarize` and
`extract_claims` returns a typed refusal (`:41-54`, `:292-301`). No tool
stages, reviews or promotes a candidate. An agent with this surface writes
records directly, with any `source` it chooses.

The HTTP transport adds a workbench route,
`POST /v1/workbench/actions/execute`, whose actions include
`approve_candidate`, `reject_candidate` and `promote_candidate`
(`src/sophiagraph/server/http.py:222-228`). The reviewer it records is the
authenticated principal of the request (`:372`,
`src/sophiagraph/workbench_actions.py:240-330`). The same principal holds the
record `PUT` route.

Adapting it to another agent is direct, since every path is a typed Python
call. Nothing is injected automatically and there is no session or compaction
hook; the host decides what to fetch and when.

## 9. Reliability, Safety, and Trust

**The review gate is on one path.** Promotion through the plan helpers, the
workbench and the gateway requires `approved`
(`src/sophiagraph/candidate_review.py:239-240`, `:262-263`,
`src/sophiagraph/workbench_actions.py:285`). The store's `promote_candidate`
does not. The package's own OpenMinion contract test stages a `proposed`
candidate and promotes it with that method
(`tests/test_openminion_submission_contract.py:18-54`). `put_candidate`
accepts a candidate already `approved`. So the status is a gate for hosts that
choose the review helpers, and a label for the rest.

**Human review — withheld.** The reviewer is a string. In the library it is
whatever the caller passes, and over HTTP it is the request's principal,
`local-operator` on an unauthenticated loopback server. The record `PUT` and
the approve action sit behind the same credential. Nothing distinguishes a
person from the producing agent, and an agent can skip the queue by writing
the record itself.

**Tombstone — withheld.** `tombstone_record` is keyed on a record id, and a
`rejected` candidate is a status on a row. The candidate's `claim_key` and
`negates` polarity are carried through import, the UI and a block conflict
signal (`src/sophiagraph/query/blocks.py:350-374`). Nothing refuses a later
`asserts` candidate for a key with a rejected or negated predecessor.

**Bitemporal sits on facts only.** The record store's as-of reads exist and
are tested, but one `valid_to` ends both axes. Take a record written in
January, and in June invalidated with `valid_to` set to March. A read at
`believed_at` May now excludes it, though in May the store held it as true.
The correction wrote the end of validity into the end of belief.

**Concurrency and loss.** Each SQLite write opens a connection and runs
under `BEGIN IMMEDIATE` with a busy timeout
(`src/sophiagraph/storage/sqlite/__init__.py:132-155`), and an opt-in write
lease serialises storage operations across processes
(`src/sophiagraph/storage/leases.py`). Promotion is two transactions: the new
record, then the candidate marked `promoted`. A failure between them leaves
an `approved` candidate that a retry promotes into a second record
(`src/sophiagraph/storage/sqlite/__init__.py:1080-1082`). The in-memory store,
which the stdio server uses by default, loses everything on exit.

## 10. Tests, Evals, and Benchmarks

The suite is large and deliberately two-sided: most files parametrise one
fixture over the in-memory and SQLite stores, so each contract is asserted on
both. I read the files cited here and ran nothing.

The must-not cases are populated. `test_cert_namespace_isolation_filters_records`
writes two records under one scope in two namespaces and asserts one present
and one absent (`tests/test_certification_suite.py:106-137`).
`test_graph_expansion_keeps_requested_scope` links a seeded record to one in
`agent:private` and asserts the hits equal the seed alone
(`tests/test_hybrid_retrieval.py:178-210`). `test_bitemporal_valid_at_and_believed_at`
asserts each instant returns the value then current and not the other
(`tests/test_retrieval_deletion_mcp_contracts.py:64-95`).

Gaps a reader would want closed first:

- `test_provable_deletion_cascades_and_exports_audit` asserts the cascade
  counts and `is_deleted`, and never searches after the delete
  (`tests/test_retrieval_deletion_mcp_contracts.py:164-200`).
- No test promotes a `rejected` candidate through the store, and the contract
  test promotes a `proposed` one.
- No delta test includes a tombstone.
- No test asserts `cascaded` in the erasure export.

The `benchmark` command is a conformance scorecard, and its docs say it *"is
not a performance shootout"* (`docs/benchmark-reports.md:5-7`). No retrieval
quality benchmark is committed, and the repository cites no paper.

## 11. For Your Own Build

### Steal

- **Give facts two clocks and close the belief clock on contradiction.**
  `invalidated_at` set to the decision time, `valid_to` left alone, and a read
  that takes `valid_at` and `learned_at` separately.
- **Make the decision a row.** A contradiction record with a closed decision
  enum and a named actor explains every closed fact.
- **Require a scope on the query type,** so a read without one does not
  construct.
- **Append the whole object on every put,** with a cursor, so a peer or an
  auditor replays the store from the feed.
- **Close the agent tool set and refuse the semantic verbs by name,** with a
  typed error rather than a 404.

### Avoid

- **One end date for two clocks.** It erases what the store believed before a
  correction.
- **A review gate in a helper beside an ungated store method.** Put the
  status check in the method that writes the promoted row.
- **The reviewer as a string, or as the writer's own credential.**
- **Filter fields a store accepts and ignores.** `source_allowlist` reads as
  a guarantee to anyone who passes it.
- **A changefeed whose delete events the importer cannot read.**

### Fit

This suits a team that already owns an agent runtime and wants a typed,
local, model-free store whose behaviour it can test. The fact table is the
part to adopt for temporal questions. It is not for anyone expecting
extraction, ranking or a working review workflow out of the box. The record
store's correction semantics, the unread trust types and the default
in-memory server all need host code before they mean what their names say.
Its 0.0.x alpha line and one dominant author put the maintenance load on the
adopter.

## 12. Open Questions

- Is `SelfImprovingMemoryLifecycle` meant to be persisted by OpenMinion, or
  by a store method not yet written?
- Should `promote_candidate` on the store refuse a candidate that is not
  approved, and does OpenMinion call it directly in production?
- Is the shared `valid_to` on records intended, given that facts split it?
- Are `RetrievalFilters.min_confidence` and `source_allowlist` meant to reach
  `search_records`?
- Will `import_delta` learn the `delete` operation?

## Appendix: File Index

- **Storage and schema:** `src/sophiagraph/storage/sqlite/schema.py`,
  `src/sophiagraph/storage/sqlite/__init__.py`,
  `src/sophiagraph/storage/sqlite/typed_graph.py`,
  `src/sophiagraph/storage/sqlite/changefeed.py`,
  `src/sophiagraph/storage/sqlite/portability.py`,
  `src/sophiagraph/storage/memory.py`,
  `src/sophiagraph/storage/record_lifecycle.py`.
- **Models:** `src/sophiagraph/models/record.py`, `candidate.py`,
  `primitives.py`, `entity_fact.py`, `self_improvement.py`,
  `self_improvement_types.py`, `src/sophiagraph/trust/types.py`.
- **Write and review:** `src/sophiagraph/candidate_review.py`,
  `src/sophiagraph/workbench_actions.py`,
  `src/sophiagraph/storage/portability_helpers.py`,
  `src/sophiagraph/privacy_ops.py`.
- **Retrieval and context:** `src/sophiagraph/query/retrieval.py`,
  `src/sophiagraph/query/temporal.py`,
  `src/sophiagraph/query/context_assembly.py`,
  `src/sophiagraph/access/gateway.py`, `src/sophiagraph/access/policy.py`.
- **Server:** `src/sophiagraph/server/tools.py`, `backend.py`, `http.py`,
  `runtime_hardening.py`, `__main__.py`.
- **Tests:** `tests/test_certification_suite.py`,
  `tests/test_hybrid_retrieval.py`,
  `tests/test_retrieval_deletion_mcp_contracts.py`,
  `tests/test_temporal_convergence.py`, `tests/test_entity_fact_temporal.py`,
  `tests/test_candidate_review_queue.py`, `tests/test_changefeed.py`,
  `tests/test_openminion_submission_contract.py`.
- **Not read:** the UI (`src/sophiagraph/ui/`), the workspace, vault, OKF and
  Obsidian modules, community queries, canvas and publishing, the Kuzu,
  Neo4j and Qdrant adapters, the projection worker, embedding lifecycle and
  the benchmark module.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E '(DELETE FROM|UPDATE) sophiagraph_change_events' -- .` — no match; control `git grep -c -E 'DELETE FROM sophiagraph_links' -- src` — 2 in `storage/sqlite/__init__.py`.
- `git grep -n 'TrustScore(' -- src` — no match; control `git grep -n 'class TrustScore' -- src` — `trust/types.py:26`.
- `git grep -n -E 'SelfImprovingMemoryLifecycle|MemoryRetrievalPacket' -- src` — the models package and the top-level re-exports only; no storage or query module.
- `git grep -n 'cascade_deleted' -- .` — two reads, `storage/memory.py:989` and `storage/sqlite/__init__.py:1558`; no writer.
- `git grep -n -E 'source_allowlist|min_confidence' -- src` — `models/record.py:162-175` and `candidate_review.py`'s own queue option; no store reads `RetrievalFilters`.
- `git grep -n 'sophiagraph_candidates' -- src` — the candidate methods, the count, delta import and the schema; no list, search or retrieval query.
- `git grep -n -E 'put_candidate\(' -- src` — the stores' own update and promote, `portability_helpers.py:81`, `:119` and `ui/preview_support.py:215`.
- `git grep -n -E 'import_delta\(' -- src` excluding definitions — no match.
- `sed -n 1458,1527p src/sophiagraph/storage/sqlite/__init__.py | grep -c _emit` — 0; the same over `:1423-1456` — 1.
- `git grep -n -i -E 'import openai|import anthropic|litellm|chat\.completions' -- src` — no match; control `git grep -c -i 'import sqlite3' -- src` matches.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org' -- .` — no match; control `git grep -c -i 'readme' -- README.md` — 3.

## History

**2026-12-15** — [`eab1964dc47fa20e2f2e8bc7f406bbe1c8eed3c5`](https://github.com/openminion/sophiagraph/commit/eab1964dc47fa20e2f2e8bc7f406bbe1c8eed3c5) — first report, at `eab1964` (the merge of pull request 57 from `dev`, the 0.0.12 release line, dated 29 September 2026). Five marks: `trust_state` on the candidate table, `bitemporal` on facts, `scope_enforced` and `negative_eval` on the record read path, `audit_log` on the changefeed; `human_review` and `tombstone` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, one build-time execution surface in `Makefile`, `pyproject.toml` an unpinned surface without a lockfile. Read with `git grep` and `sed`; nothing installed, built or run.
