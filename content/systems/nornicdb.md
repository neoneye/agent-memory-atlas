---
title: "NornicDB"
eyebrow: "What survives a historical read"
description: "NornicDB enforces non-overlapping validity windows and offers 2 forms of historical Cypher lookup with different rules for deleted facts."
root: ../..
page_kind: system
source_name: "orneryd/NornicDB"
source_url: https://github.com/orneryd/NornicDB
archive_name: "orneryd--NornicDB"
revision: 04a8e161b6025023bb4eabc26b27b90932eaa7c3
revision_url: https://github.com/orneryd/NornicDB/commit/04a8e161b6025023bb4eabc26b27b90932eaa7c3
analyzed_at: 2027-01-02
licence: "MIT for NornicDB under LICENSE.md. Separate third-party notices in NOTICES.md"
size: "1,824,292 lines across 8,344 nonempty Go files including tests"
activity: "3,219 commits on main from 25 November 2025 to 26 December 2026 under 21 author names"
tests: "22,262 top-level Go test declarations matching ^func Test[A-Z0-9_] across 5,753 matching _test.go files"
capabilities: "audit_log, scope_enforced, bitemporal, negative_eval"
capability_evidence:
  audit_log: "enabled server audit file for Cypher statements | cmd/nornicdb/main.go:923-947, pkg/cypher/transaction_commit.go:18-25, pkg/server/server_db.go:1465-1480, pkg/bolt/statement_outcome.go:37-65, pkg/audit/statement.go:24-47, pkg/audit/file.go:61 | accepted changes reach the statement record. The logger appends a statement_write event with database, principal, protocol, outcome and statement hash | pkg/server/audit_answer_test.go:86-143 checks logged actions against stored changes. Statement success can precede transaction rollback"
  scope_enforced: "namespaced node enumeration and label reads | pkg/storage/namespaced.go:126-144, :231-241, :360-366, :456-462, :483-489, :1268-1282, :1326-1336 | NodeWriteInput qualifies the stored ID. AllNodes and both label paths keep IDs matching hasNodePrefix before projecting local IDs | pkg/storage/namespaced_test.go:384-417 uses the same local ID in 2 namespaces on one engine"
  bitemporal: "deprecated interval overload of db.temporal.asOf | pkg/cypher/procedure_registry_builtin.go:653-661, pkg/cypher/call_temporal.go:128-236, :260-277, :301-318 | the optional commit timestamp and sequence select visible versions before an independent validity instant filters the matching key | pkg/cypher/temporal_procedures_test.go:153-193 recovers a deleted node at the saved version on the history-enabled memory engine. The query overload has different deletion semantics"
  negative_eval: "historical Cypher, search index population and namespace isolation | pkg/cypher/temporal_history_query_test.go:58-93, pkg/search/search_temporal_test.go:49-97, pkg/storage/namespaced_test.go:384-417 | a fixed historical traversal succeeds before edge deletion and stays empty after ID reuse. The rebuilt text index excludes historical and returns current. Each tenant lists exactly its own row | these cases test graph identity, indexed text and scope. The embedding assertion checks population and dimensions"
stack_storage: "kv"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A graph node or relationship with properties. Applications can represent each validity interval with a separate FactVersion"
  storage: "Badger with MVCC history, temporal indexes and namespaced IDs"
  retrieval: "Cypher over retained graph history, a deprecated two-clock interval lookup and current BM25 and vector indexes"
  write: "TEMPORAL NO OVERLAP checks intervals for a single or composite key"
  update_delete: "The historical query excludes deleted identities and their predecessors after ID reuse. The interval lookup can select pre-delete versions"
  scoping: "NamespacedEngine checks stored ID prefixes before returning local IDs"
  integration: "Cypher over Bolt and HTTP, with MCP, GraphQL and gRPC adapters"
  background: "Access metadata flushing, decay scoring, suppression and index cleanup"
  trust: "Optional Kalman smoothing per property and score-based visibility"
  strengths: "A composite key can enforce separate timelines for each subject and predicate"
  risks: "A historical traversal can lose a previously visible fact after deletion even with the same time argument"
---

## 1. Executive Summary

NornicDB is a Go graph database with Cypher, vector search and versioned
storage. It can enforce a separate timeline for each fact. A team tracking
addresses can prohibit 2 simultaneous home addresses for one person while
allowing a work address over the same dates.

**Deleting a fact can change the answer to a historical query.** The registered
`db.temporal.asOf(at, query, parameters)` runs a historical query over
identities that survive today. Deleting a relationship removes it from a
traversal at a fixed past instant. Recreating the ID leaves that past result
empty. The deprecated interval form of the same procedure can retrieve a
deleted fact by supplying its saved commit version. A client migrating between
these calls needs a deletion test.

**Licence.** `LICENSE.md` grants MIT terms and requires the copyright and
permission notice in copies or substantial portions. `NOTICES.md` lists
separate terms for dependencies and bundled models, including MIT for BGE-M3
and Apache-2.0 for Qwen3. The openCypher test fixtures carry Apache-2.0 terms.

## 2. Mental Model

A fact has a **validity interval** in the application and a sequence of
**commit versions** in the database. The question “What address did we have
on file in March for January?” needs both. The choice of read determines
whether a deletion in April can affect that answer.

```mermaid
%% caption: A historical query checks that the graph identity survives today. The interval lookup can select a version that predates deletion.
flowchart TD
    A["Cypher write with a fact key and time bounds"] --> B{"Overlaps another interval<br/>for the same key?"}
    B -->|Yes| C["Reject the write"]
    B -->|No| D["Commit the version in Badger"]
    D --> E{"Which read?"}
    E --> F["Historical query<br/>Choose a record time"]
    E --> G["Interval lookup<br/>Choose a commit version"]
    F --> H["Require the same identity<br/>to be live today"]
    G --> I["Read versions visible<br/>at that commit"]
    H --> J["Run the supplied read<br/>over retained graph state"]
    I --> K["Match the key and test<br/>the validity instant"]
```

The diagram follows constrained writes with valid bounds and the snapshot
branch of the interval lookup. Search builds a separate index of current facts.

## 3. Architecture

`pkg/cypher/procedure_registry_builtin.go:653-661` advertises the query form
and sends both forms to `callDbTemporalAsOf`. Argument count selects the
implementation. The query form opens a Badger historical view. The interval
form uses a temporal lookup provider or scans label candidates at the
requested version.

The namespace wrapper qualifies local IDs on write. It passes a scope into
label reads and verifies the returned IDs before stripping their prefixes.
`AllNodes` takes a different route through the same filter. It enumerates
the shared engine first, so a correct tenant result can entail a store-wide
read.

## 4. Essential Implementation Paths

| Question | Start here | Follow to |
| --- | --- | --- |
| Can 2 facts coexist? | `pkg/storage/badger_constraint_validation.go:173-199` | `pkg/storage/temporal_key.go:55-82` and `pkg/storage/temporal_constraint.go:83-106` |
| Can a historical traversal see a deleted edge? | `pkg/cypher/temporal_history_query.go:36-84` | `pkg/storage/historical_read.go:443-514` |
| Which clock selects the version? | `pkg/cypher/call_temporal.go:168-229` | `pkg/storage/badger_mvcc_indexed_reads.go:158-198` |
| Which versions enter search? | `pkg/search/search.go:3380-3395` | `pkg/storage/namespaced.go:541-550` and `pkg/storage/badger_temporal_index.go:532-616` |

## 5. Memory Data Model

An application can store a `FactVersion` node per interval. Its properties
identify the fact, describe the value and give its bounds. A change to that
node creates database history independently of the dates in its properties.
`docs/examples/canonical-bootstrap.cypher:52-66` also declares `asserted_at`
as a required timestamp. The “tritemporal” model in `docs/project-details.md`
depends on the application to use that property. Neither procedure signature
has an assertion-time selector.

Access metadata has a different lifetime. `AccessMetaEntry.KalmanFilters`
keeps an estimate and filter parameters per property, so measurements of
one signal do not change another signal's estimate.

## 6. Retrieval Mechanics

### Historical query

`CALL db.temporal.asOf(at, query, parameters) YIELD row` opens a read-only
view at `at`. The executor clears the outer transaction, parameters and
temporal viewport, then supplies the inner parameters. If January is the
validity date and March is the record date, pass March as `at` and express
January's interval test inside `query`.

The view checks the current head and the intervening versions. A tombstoned
head excludes the node. A delete between the cutoff and a recreated head
also excludes it. An edge needs both endpoints. Past properties and labels
can therefore survive an edit while a deleted identity disappears.
`historical_read.go:342-356` distinguishes a cutoff before creation
(`ErrNotFound`) from history lost to pruning (`ErrHistoryNotRetained`).
The view omits embeddings and applies visibility policy to historical data.

### Interval lookup

The deprecated overload takes `label, keyProp, keyValue, validFromProp,
validToProp, asOf` and optionally `systemTime, systemSequence`. With a
commit time, the executor skips the current lookup and reads
`GetNodesByLabelVisibleAt`. An omitted sequence selects the maximum sequence
at that timestamp. It matches the key, includes the start, excludes the end
and chooses the latest matching start. This API names a single key property
even when the schema groups by more than one.

### Search

`Service.shouldIndexNode` asks a supporting engine which version is valid
at `time.Now().UTC()`. Badger consults the temporal constraints for the
node's labels. The text and vector index builders use this decision.
The exact vector path checks again for a pending refresh or an unindexed
node (`pkg/search/exact_vector_search.go:600-616`). A current hit is
insufficient evidence for what a historical query would have returned.

## 7. Write Mechanics

For an address history, the schema can declare the following constraint.

```cypher
CREATE CONSTRAINT address_history FOR (n:Address)
REQUIRE (n.person, n.kind, n.valid_from, n.valid_to) IS TEMPORAL NO OVERLAP
```

The final 2 names identify bounds. Every preceding property belongs to
the grouping key and must have a value. Either bound may be absent, but
at least 1 must be present. Finite bounds must increase. Consecutive
windows can meet at the same instant. An overlap under the same key fails
validation, including when a constraint is added over existing data.
This leaves the choice of which claim to close with the writer.

**An access can also change visibility.** With `Memory.DecayEnabled`,
`pkg/nornicdb/db.go:1253-1325` connects the accumulator, flusher and
suppression check. A configured `ON ACCESS` assignment can supply a numeric
measurement. A null result skips the filter. The first measurement seeds
the estimate directly. Subsequent samples use `Q × 0.001` and the configured
`R`, with automatic mode recomputing `R` from the rolling standard
deviation and scale. The first observation deserves its own test because
smoothing starts with the second.

The scorer compares the resulting policy score with the visibility
threshold. A suppression change can rewrite the stored visibility flag and
queue index cleanup. The flusher also keeps per-property suppression markers.

## 8. Agent Integration

Bolt and HTTP clients can issue Cypher directly. The repository also
contains MCP, GraphQL, native gRPC and Qdrant-compatible adapters. A memory
client that needs historical answers should preserve the record cutoff and
validity date as distinct inputs, including when a search result supplied
the initial entity ID.

## 9. Reliability, Safety, and Trust

**Audit log.** With `compliance.audit_enabled`, the server attaches its
logger to HTTP and Bolt. Cypher reports changes to the enclosing statement.
The logger appends the principal, database, protocol, statement hash,
action and outcome. A successful statement inside an explicit transaction
can subsequently roll back. The event alone cannot reconstruct a fact's
value or prove its commit. Separately, the retention callbacks pass a
record ID and action to the audit consumer after deletion or archival
(`pkg/nornicdb/db.go:966-989`, `pkg/server/server.go:1911-1919`).

**Scope and time.** The scope mark covers the prefix predicate on stored
node IDs. The bitemporal mark covers the interval overload in section 6.
The negative retrieval cases below check the actual returned material.

**Limits.** Decay suppression and confidence scores express visibility and
weight. I found no separate epistemic state governing these reads. The
deindex worker clears tombstones by entity ID when suppression lifts.
That mechanism does not block a rejected value on a fresh write. The
review queue in `pkg/cypher/migration_query_shapes_test.go` models a
translation workflow in client Cypher. I found no corresponding memory
approval gate reserved for a person.

## 10. Tests, Evals, and Benchmarks

**Deletion produces different answers in the committed fixtures.**

- `pkg/cypher/temporal_history_query_test.go:58-93` traverses an `OWNS`
  edge on Badger, deletes it and recreates it. The original cutoff yields
  1 row before deletion and 0 after either operation. The test repeats
  the exclusion for the account. Lines 112-128 expect an explicit error
  after pruning.
- `pkg/cypher/temporal_procedures_test.go:153-193` saves the head of a
  January fact on the in-memory engine with MVCC history. After deletion,
  15 January returns nothing against current state and the fact at the
  saved commit. These cases use different storage engines.
- `pkg/search/search_temporal_test.go:49-97` builds indexes over adjacent
  versions. Searching for `historical` returns nothing and `current` returns
  1 result. The surviving embedding sets the dimensions to 3. In
  `pkg/storage/namespaced_test.go:384-417`, both tenants write `node-1`
  and each must list exactly 1 row bearing its own tenant value.

**Other controls.** `pkg/cypher/temporal_composite_key_test.go:17-96`
changes one key component at a time and tests pre-existing overlaps.
`pkg/server/audit_answer_test.go:86-143` compares HTTP audit actions with
before-and-after storage observations. In
`pkg/knowledgepolicy/kalman_anti_sycophancy_test.go:8-35`, 50 samples of
0.6 precede a single 0.99. The estimate must stay at or below 0.8 and
return within 0.15 of 0.6 after 5 more baseline samples, with manual
`Q=0.05` and `R=50`.

**Published evidence.** TJ Sweet's [workshop draft](https://github.com/orneryd/NornicDB/blob/04a8e161b6025023bb4eabc26b27b90932eaa7c3/docs/research/papers/persistence-semantics-nornicdb/paper.md)
describes the persistence model. Section 7 proposes 7 evaluations, including
replay and suppression. The separate [SciFact results](https://github.com/orneryd/NornicDB/blob/04a8e161b6025023bb4eabc26b27b90932eaa7c3/docs/performance/retrieval-recall-benchmark.md#native-bge-reranker)
report nDCG@10 rising from 0.67043 to 0.72292 with native BGE reranking.
Recall@100 remains 0.93563 because the same 100 candidates are reordered.
That comparison measures document ranking. It leaves deletion and historical
recall unmeasured.

I read the implementation, tests and published results. I did not build
or run NornicDB, its tests or its benchmarks.

## 11. For Your Own Build

### Steal

- Put the entire fact key in the overlap constraint. Test an identical
  interval under a second key as the acceptance control.
- Distinguish a fact that did not exist from one whose history aged out.
  Give the caller a separate error for the latter.
- Hold the query time fixed while deleting and recreating an ID. Assert
  the expected rows at all 3 steps.

### Avoid

- Treating a statement audit entry as a receipt for a committed fact.
- Migrating a historical lookup by changing only the procedure arguments.
  Decide whether deletion should also remove the fact from past answers.

### Fit

NornicDB suits an application that owns fact identity and corrections and
wants the storage layer to enforce disjoint validity windows. A client
needing exact replay of deleted content must account for the lifetime
checks on the historical query.

## 12. Open Questions

- How do both overloads answer the same delete-and-recreate fixture on
  Badger with identical retention settings?
- When a future interval begins without a write, how quickly do text and
  vector indexes converge on the newly valid node?

## Appendix: File Index

| Mechanism | Additional anchors |
| --- | --- |
| Namespace write and return filter | `pkg/storage/namespaced.go:126-144, 483-489, 1268-1282, 1326-1336` |
| Version visibility and live identity | `pkg/storage/historical_read.go:292-356, 376-426`, `pkg/cypher/call_temporal.go:260-318` |
| Text and vector admission | `pkg/search/text_catalog_continuation.go:512`, `pkg/search/vector_index_population.go:371` |
| Access measurement | `pkg/knowledgepolicy/access_flusher.go:272-326`, `pkg/knowledgepolicy/on_access_runtime.go:44-74`, `pkg/knowledgepolicy/kalman_accumulator.go:10-104` |
| Visibility and cleanup | `pkg/knowledgepolicy/scorer.go:227-267`, `pkg/storage/badger_deindex_enqueue.go:139-217` |
| Audit wiring | `cmd/nornicdb/serve_audit.go:20-45`, `pkg/bolt/session_messages.go:185-189, 289, 418`, `pkg/cypher/statement_change.go:57-84`, `pkg/audit/audit.go:692` |

**Recorded searches** from the repository root at this pin.

```sh
git grep -inE 'tri-?temporal|asserted_?at|IsCurrentTemporalNode|GetNodesByLabelVisibleAt'
git grep -inE 'LogStatementChange|ProcessKalmanMutation|NewDecayIntegration|VisibilitySuppressed'
git grep -inE 'rejected[_ -]?value|trust[_ -]?state|epistemic|human[_ -]?review|pending[_ -]?(approval|review)|review[_ -]?queue|tombstone|quarantin(e|ed)|unverified|verified[_ -]?fact|reject(ed|ion)[_ -]?(fact|claim|memory)'
```

## History

**2027-01-02** — [`04a8e161b6025023bb4eabc26b27b90932eaa7c3`](https://github.com/orneryd/NornicDB/commit/04a8e161b6025023bb4eabc26b27b90932eaa7c3) — 1,578 commits since September. The [historical query](#6-retrieval-mechanics) excludes deleted identities. The deprecated interval form retains both clocks. Node constraints accept composite keys and an open start. Bolt and HTTP emit statement audit records. Added `negative_eval`. The September reading missed the tenant isolation test, open ends, temporal filtering at index admission, the paper and the SciFact results. The [tests](#10-tests-evals-and-benchmarks) distinguish the deletion rules. Screening found 1 hook directory, 2 build-time execution surfaces and 8 floating dependencies. I ran no upstream code.

**2026-09-16** — [`e917408d61c32eb537082e7c905a6b1c1d4ff951`](https://github.com/orneryd/NornicDB/commit/e917408d61c32eb537082e7c905a6b1c1d4ff951) — re-read after 58 commits. The bitemporal anchors are byte-identical at both commits, as are `pkg/audit/audit.go`, `pkg/mcp/auth.go` and the namespaced-storage test, so `bitemporal` needed no re-derivation. All three marks hold. `pkg/storage/namespaced.go` gained 109 lines and deleted none: six new read methods for the projected and embedding-free paths the search work in this window needed. Each was checked against the scope predicate rather than assumed — `GetNodeWithoutEmbeddings` and its batch form prefix the id going in and unprefix it coming out, the two prefix streams delegate to the already-scoped `StreamNodes`, and `StreamNodesByLabelProjected` skips any row failing `hasNodePrefix` before it reaches the visitor. A namespaced engine that grows a read surface is exactly where a scope mark decays, and here it did not. The audit call sites moved a few lines with their files and are updated. Nothing was installed, built or run.

**2026-09-11** — [`5c03eb157216c421b234202f2a12587a81bd3706`](https://github.com/orneryd/NornicDB/commit/5c03eb157216c421b234202f2a12587a81bd3706) — re-read. Screened before reading: a committed `.githooks/pre-commit` (harmless unless `core.hooksPath` points at it), an `AGENTS.md` addressed to a reading agent, five dependency manifests inside the cooldown, four floating ranges, two build-time execution hooks. The tree was read, never built, and nothing was run. 785 files and 73,886 insertions past the previous pin, most of it a knowledge-policy admin UI and a localization catalogue for storage-validation messages. **`bitemporal` awarded**, and it is a correction rather than drift: `systemSequence` was already in `call_temporal.go` at the previous pin. `CALL db.temporal.asOf` takes a validity instant and, optionally, an MVCC commit timestamp and sequence, as separate arguments; supplying the system version makes the call skip its current-state fast path and read `GetNodesByLabelVisibleAt(label, version)` before filtering the validity window. `TestTemporalAsOf_WithSnapshotVersion` creates a node valid 2024-01-01 to 2024-02-01, records its head version, deletes it, and asserts the validity instant 2024-01-15 returns nothing without a system time and returns the node with one. The previous withholding rested on the README's "search remains current-state focused", which is true of the hybrid and vector arm and not of the Cypher procedure surface — the mark names the read path that carries the predicate, as the scope marks in this corpus do. `audit_log` and `scope_enforced` unchanged. The README's "tritemporal facts" was checked at the same pin: the engine's temporal procedures take one caller-named interval and an MVCC version, and the guide's third clock, `asserted_at`, is a property no engine code writes or reads, so the mark stays `bitemporal`.

**2026-08-09** — [`a5f623399830d76e3e22e56264548c613ba897aa`](https://github.com/orneryd/NornicDB/commit/a5f623399830d76e3e22e56264548c613ba897aa) — first reading. Screened before reading: one auto-run surface (`.githooks/`), build-time execution in two `Makefile`s, and five dependency manifests inside the seven-day cooldown including `go.mod` and `go.sum`. The tree was read, never built, and no test was run. The licence is MIT per the README badge and `LICENSE.md`; there is no plain `LICENSE` file.
