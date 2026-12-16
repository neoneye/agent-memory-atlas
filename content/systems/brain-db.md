---
title: "Brain"
eyebrow: "Memory database"
description: "A Rust memory database: statements carry four timestamps on two axes, and every index key leads with namespace and space, so scans cannot cross tenants."
root: ../..
page_kind: system
source_name: "arc-labs-ai/brain-db"
source_url: https://github.com/arc-labs-ai/brain-db
archive_name: "arc-labs-ai--brain-db"
revision: 69d36cb615140dadc8356ef143eeb57fb19dba65
revision_url: https://github.com/arc-labs-ai/brain-db/commit/69d36cb615140dadc8356ef143eeb57fb19dba65
analyzed_at: 2026-12-16
licence: "Apache-2.0 in LICENSE, agreeing with Cargo.toml; no rider; CONTRIBUTING.md licenses contributions under the same terms"
size: "336,039 lines of Rust in 765 files under crates/, across sixteen crates (241,956 lines in 677 files at the first reading's pin by the same count), plus a 148-file specification under spec/"
activity: "999 commits from 10 May to 20 November 2026, 303 of them after the first reading's pin, nearly all by one author; version 0.4.3, tags v0.1.0 to v0.4.3"
tests: "4,294 test attributes (#[test] and #[tokio::test]) across the workspace, 2,936 at the first reading's pin by the same count; four fuzz targets; fault-injection suites for bit flips, IO faults, random kills and recovery chaos"
capabilities: "trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
stack_storage: "kv, files"
stack_retrieval: "vector, lexical, graph"
stack_source: "reviewed"
capability_evidence:
  trust_state: "supersession and tombstoning as stored record-axis state, dropped by default in a filter chain that keeps the confidence float as a separate step | crates/brain-core/src/nodes/statement.rs:432-477, :297-379, crates/brain-planner/src/retrieval/filters/logic.rs:1-31, :355-437, crates/brain-metadata/src/statement/tombstone.rs:45, crates/brain-metadata/src/statement/supersede.rs:148 | a statement carries a version, a supersedes and superseded-by pointer, a chain root, a tombstoned flag with a typed reason, and a record-invalidation timestamp whose doc says it marks when the substrate stopped believing the claim, None meaning it is believed. The post-fusion chain runs six steps in a declared binding order; the tombstone and supersession steps drop by default unless the caller opts in, and confidence is a separate step before them with its own threshold, so the number ranks and the state filters. Two of the six tombstone reasons are server-stamped and refused from a caller, because they mark rows for physical reclamation | the vocabulary is about belief in a claim, not about its subject; a detected Fact-vs-Fact contradiction is a side record an operator lists, and both statements stay current on the read path"
  bitemporal: "four timestamps on two axes, a caller-settable object time on the create path, and both axes applied in one filter chain | crates/brain-core/src/nodes/statement.rs:10-29, :445-477, crates/brain-ops/src/handlers/statement.rs:1170-1196, crates/brain-planner/src/retrieval/filters/logic.rs:20-31, :439-510, :653-673 | object time is valid-from and valid-to, record time is extracted-at and record-invalidated-at, and the type's header works a late-arriving correction through both. STATEMENT_CREATE stamps extracted-at as arrival time and applies a caller's valid-from and valid-to separately, so the axes diverge on a reachable path. The temporal step tests event-at or the validity window, with an unset valid-from defaulting to extracted-at; the as-of step tests extracted-at at or before the instant and record-invalidated-at unset or later. Rows tombstoned or superseded after the instant are exempt from the current-state steps so the as-of step can select them | memory, entity and relation rows carry no record-axis timestamps and pass the as-of step unfiltered; a relation superseded after the instant gets no exemption and is dropped at step five"
  scope_enforced: "the scope is the leading bytes of every secondary index key, applied through one admits predicate on reads, and the space id derivation folds the namespace | crates/brain-metadata/src/tables/statement.rs:33-37, :52-68, crates/brain-metadata/src/tables/scope.rs:1-15, :250-276, crates/brain-core/src/ids.rs:63-95, :519 | the statement tables carry a leading namespace-and-space prefix on every secondary index, stated as the reason a range scan for one scope can never traverse another tenant's rows. RowScope has no Default, so a row or key cannot be built without its owner, and RowScope::admits checks the namespace unconditionally, relaxing only the space half for a namespace-wide recall. Request identity comes from the authenticated API key, never from the request body. The space id is a UUIDv5 of the space string under a UUIDv5 of the namespace, pinned by a golden test | SpaceId::default() is the all-zero sentinel that server-side workers act under; the read-path guarantee says nothing of a gateway key holding the ACT_AS grant, which may act for any namespace on its allowlist"
  audit_log: "append-only entity-resolution and per-call extraction audit tables written inside the extraction transaction, beside a merge log that carries enough to replay a merge backwards | crates/brain-metadata/src/tables/audit.rs:1-6, crates/brain-workers/src/workers/extractor.rs:3574-3645, :5505-5535, crates/brain-metadata/src/tables/merge.rs:1-25, crates/brain-metadata/src/entity/merge.rs:409-412 | the audit module states the contract: entries are append-only and time-ordered by a UUIDv7 key, indexed by memory, extractor and time, with status bytes declared stable and never reassigned. The extractor worker writes one row per tier that ran and one resolution row per mention, each with a fresh id, so re-extraction adds history rather than overwriting it. The merge log records aliases contributed, attribute conflicts and the mention-count delta, and it is kept forever | the per-call extraction row carries an empty outputs list at its producer; a sweeper deletes extraction and resolution rows after 90 days by default; an unmerge rewrites the merge row in place; a direct statement create, retract or forget writes no row here and is durable through the write-ahead log alone"
  negative_eval: "a four-case truth table on the record axis, and two end-to-end supersession cases through the real filter chain, one asserting the superseded row returns under as-of with no opt-in and is excluded without it | crates/brain-planner/src/retrieval/filters/tests.rs:671-699, :700-777, :780-876, :877-943, :407-450 | the as-of cases assert all four outcomes, each exclusion paired with its inclusion. One end-to-end case seeds Engineer, supersedes it with Manager, asserts an as-of query between the two returns exactly Engineer with no include-superseded flag, and asserts the current-state query returns exactly Manager. Another asserts a Fact with no valid-from is not matched by a time filter before its extraction, with a control filter that does match it. Tombstone cases drop a tombstoned statement and an inactive memory against a surviving control | no case exercises the tombstone-side as-of exemption; the cross-tenant apply tests in brain-ops assert refusal on mutations rather than absence from a recall"
matrix:
  memory_unit: "Four record types — Memory, Entity, Statement and Relation. A statement carries a subject that may be an entity, the source memory itself or a pending resolution audit, a predicate, an object, a confidence, an evidence reference, the extractor that produced it, four timestamps, a supersession chain and a typed tombstone reason"
  storage: "An embedded redb key-value store for metadata with rkyv-archived rows, a write-ahead log with sequence numbers and fsync, an arena for content and vectors, HNSW indexes and a tantivy lexical index"
  retrieval: "Semantic, lexical and entity-graph arms fused by reciprocal rank, then a six-step filter chain in a binding order, then limit; EXPLAIN reports per-step survivor counts and, in full-detail trace, the ids each step dropped"
  write: "A binary wire protocol with CBOR payloads and one opcode per cognitive operation, planned into an execution plan with a cost estimate and an idempotency check before the write-ahead log append; extraction runs in a background derivation lane"
  update_delete: "Correction supersedes and stamps the record-invalidation timestamp; forget has a soft mode that tombstones and journals an undo log reversible within the grace window, and a hard mode that zeroes vector and text; a predicate can declare a retention TTL; reclamation takes only Retract and RetentionExpired rows"
  scoping: "A namespace and space resolved from the API key, both folded into the space id and both forming the leading bytes of every secondary index key; a namespace-wide recall relaxes only the space check, and an ACT_AS key acts for namespaces on its allowlist"
  integration: "No client in this repository — the README points to a separate brain-sdk repository; a Linux server binary, an admin HTTP listener for keys, audit export and rebuilds, a plugin surface and a 148-file specification"
  background: "Extraction, entity resolution with an ambiguity re-check queue, consolidation, decay, supersession sweep, statement and slot reclamation, forget cascade, audit sweep after 90 days, and recovery from the write-ahead log"
  trust: "A confidence float that ranks and a record-time invalidation that filters, kept as separate fields and separate filter steps; a statement is believed exactly when its record-invalidation timestamp is unset"
  strengths: "A scope that lives in the key rather than in a predicate; a four-timestamp model whose header works a late-arriving correction through both axes; and a filter chain whose as-of step overrides the current-state tombstone and supersession steps, with a test that asserts both directions"
  risks: "Only statements carry the record axis, so an as-of query passes memories and entities through and drops a relation superseded since; the extraction audit row records that a tier ran, not what it wrote, and is deleted after 90 days; and forgetting is keyed on the row, so the same text encoded again is a new memory"
---

## 1. Executive Summary

Brain is a memory database rather than a memory library: a Rust server spoken
to over a binary CBOR wire protocol, holding Memory, Entity, Statement and
Relation records. Statements carry four timestamps on two axes, and every
secondary index leads with the namespace and space bytes, so a range scan
cannot reach another tenant's rows. The weak parts sit at the edges of those
guarantees: only statements carry the record axis, the extraction audit
records that a tier ran rather than what it wrote, and forgetting is keyed on
the row.

**The scope is in the key.** Every secondary index over statements carries a
leading namespace-and-space prefix, and the comment states the guarantee in the
form that matters: a range scan for one namespace and space *"can physically
never traverse another tenant's rows"*. No query reads the wrong rows and then
discards them, because the iterator never arrives at them
(`crates/brain-metadata/src/tables/statement.rs:33-37`).

**Four timestamps on two axes, worked through in the header.** Object time says
when a fact became and stopped being true; record time says when the substrate
ingested and stopped believing the claim. The type's documentation works the
divergence: learn in May that Alice changed jobs in February, and *"a query
'what did I believe on April 1?' returns the superseded statement"* while the
question about what was true does not (`crates/brain-core/src/nodes/statement.rs:10-29`).

**Belief is a state, separate from the number.** Confidence is a float with its
own filter step; supersession and tombstoning are stored record-axis state with
their own steps, and both drop by default. The store can say *on record, not
believed*, which is the property the `trust_state` mark tests.

The part to study even if you build nothing like this is where the two
interact. A row tombstoned or superseded after the instant an as-of query names
survives the current-state steps and reaches the as-of step, because the
historical answer must win when the caller asked for it. The exemption is one
function, and a committed case asserts it in both directions
(`crates/brain-planner/src/retrieval/filters/logic.rs:479-496`).

## 2. Mental Model

A memory is what arrived. Statements are what was extracted from it, or what a
caller asserted directly, and they are where every mechanism lives.

A statement is a subject, a predicate and an object, plus four things most
stores keep implicit: who extracted it, what evidence it rests on, how
confident that extractor was, and when, on both clocks. A correction does not
edit. It mints a new statement, points it at its predecessor, closes the
predecessor's record axis and keeps both in a chain with a shared root.

A statement is believed exactly when `record_invalidated_at_unix_nanos` is
unset. Supersession, tombstoning and the forget cascade all stamp it, so one
predicate answers *is this the current belief* whichever route retired the old
row.

Forgetting is two operations. A soft forget tombstones, keeps the row for
audit and journals an undo record per dependent row, so it can be reverted
within the grace window. A hard forget zeroes vector and text, writes no undo
record, and stamps a reason the reclamation worker is allowed to act on.

Isolation is not a filter. The namespace and space come from the API key a
connection authenticated with, and both are folded into ids and into index
keys before any query exists.

```mermaid
%% caption: a statement is created current, by the extractor worker or by STATEMENT_CREATE with a caller-set valid_from; supersession and tombstoning both stamp record_invalidated_at, and only the two server-stamped reasons let reclamation remove the row; on RECALL the tombstone and supersession steps drop retired rows unless the caller opts in, except a row invalidated after the as-of instant, which reaches the as-of step; relations get no such exemption
flowchart TD
    subgraph SRC["producers"]
        direction TB
        W1["ENCODE then<br/>extractor worker"]
        W2["STATEMENT_CREATE<br/>valid_from from caller"]
        W1 ~~~ W2
    end
    SRC --> CUR["current statement<br/>record_invalidated_at<br/>unset"]
    CUR --> SUP["superseded<br/>valid_to and<br/>record_invalidated_at set"]
    CUR --> TOMB["tombstoned + reason<br/>record_invalidated_at set"]
    TOMB --> REC["reclaimed after grace<br/>Retract or<br/>RetentionExpired only"]
    SUP --> Q4
    TOMB --> Q4
    CUR --> Q4
    Q4{"RECALL steps 4 and 5<br/>tombstoned or<br/>superseded?"}
    Q4 -->|"no"| Q6
    Q4 -->|"yes, invalidated<br/>after as-of t"| Q6
    Q4 -->|"yes, otherwise"| DROP["dropped unless<br/>include flag set"]
    Q6{"step 6, as-of t<br/>extracted_at at or before t<br/>invalidated unset or after t"}
    Q6 -->|"pass"| OUT["returned"]
    Q6 -->|"fail"| DROP2["dropped"]
    REL["relation superseded<br/>after t: no exemption,<br/>no as-of step"] -.-> Q4
```

## 3. Architecture

One server binary, `brain-server`, holds sharded state: a redb metadata store
with rkyv-archived rows, a write-ahead log with sequence numbers and fsync, an
arena for content and vectors, HNSW indexes for memories, entities and
statements, and a tantivy lexical index. Clients speak a binary protocol on the
wire port; operators use a separate admin HTTP listener for key minting, audit
query and export, rebuilds, space deletion and worker status.

Extraction is a pipeline of tiers. A GLiNER classifier is mandatory and the
Docker image bundles it together with a BGE embedding model; an LLM tier, when
configured, runs on the tenant's own provider key, sealed per namespace by the
`brain-crypto` crate (`crates/brain-crypto/src/lib.rs`).

### Deployment and ergonomics

- **What has to run:** the server process and its data directory. No external
  database, queue or vector service. The connection authentication module
  compiles on Linux only (`crates/brain-server/src/network/auth.rs:17`).
- **Offline:** embedding and the GLiNER classifier are local models; the LLM
  extraction tier needs a tenant-supplied provider key.
- **First run:** a published container image or a Cargo build; an operator
  mints an API key on the admin plane before any client can connect, because
  there is no anonymous mode.
- **Repairable by hand:** no. The store is binary redb, arena and WAL files;
  repair is through the admin rebuild and restore endpoints.

## 4. Essential Implementation Paths

- **Record types:** `crates/brain-core/src/nodes/statement.rs`, `entity.rs`,
  `relation.rs`, `memory.rs`.
- **Ids and space derivation:** `crates/brain-core/src/ids.rs`.
- **Row scope and read predicate:** `crates/brain-metadata/src/tables/scope.rs`.
- **Tables and index prefixes:** `crates/brain-metadata/src/tables/`.
- **Supersession, tombstoning, forget cascade and undo log:**
  `crates/brain-metadata/src/statement/`, `cascade.rs`,
  `tables/forget_undo.rs`.
- **Filter chain:** `crates/brain-planner/src/retrieval/filters/logic.rs`.
- **Forget planning:** `crates/brain-planner/src/planner/forget.rs`.
- **Extraction and its audit rows:**
  `crates/brain-workers/src/workers/extractor.rs`.
- **Authentication and request identity:**
  `crates/brain-server/src/network/auth.rs`, `crates/brain-ops/src/dispatch.rs`.
- **Write-ahead log and recovery:** `crates/brain-storage/src/wal/`,
  `recovery.rs`.
- **Specification:** `spec/`, notably `02_data_model`, `03_schema` and
  `20_tenancy`.

## 5. Memory Data Model

The statement is the record to read in full. Beyond the four timestamps it
carries a version, a `supersedes` and `superseded_by` pair, a `chain_root` that
is self-referential until the statement is superseded, a tombstone flag with a
typed reason, and an `is_stateful` flag copied from the predicate definition at
write time (`crates/brain-core/src/nodes/statement.rs:432-477`).

`SubjectRef` has three variants, and the third carries the design: a subject
can be a resolved entity, the source memory itself, or `Pending`, holding an
audit id when the resolver returned ambiguous. An unresolved reference is a
distinguishable state rather than a guess.

`TombstoneReason` has six values. Four are audit reasons a caller may name and
leave the row readable. `Retract` and `RetentionExpired` are server-stamped:
the first on the retract path, the second by the sweep that enforces a
predicate's declared `retention` TTL. Both mark a row for physical reclamation
after the grace window, and `from_caller_byte` refuses either from a request,
so a caller cannot ask for a soft tombstone and have it classified as a hard
delete (`crates/brain-core/src/nodes/statement.rs:297-379`).

A soft forget writes one `ForgetUndoRecord` per dependent statement or relation
it strips, keyed by the forgotten memory id, so a revert can prefix-scan and
replay them. The undo rows are deleted when reclamation runs after the grace
window (`crates/brain-metadata/src/tables/forget_undo.rs:1-42`).

## 6. Retrieval Mechanics

Three arms fuse by reciprocal rank, then six filters run in an order the module
calls binding, then a limit. EXPLAIN reports survivor counts per step, and a
full-detail trace records which ids each step dropped, at no allocation cost on
the default path (`crates/brain-planner/src/retrieval/filters/logic.rs:84-118`).

The order is the design. Type, then the object-time window, then confidence,
then tombstone, then supersession, then as-of. Steps four and five carry one
exemption: a statement whose record window closed after the as-of instant
survives them, and step six selects the exact interval
(`logic.rs:355-437`, `:479-496`). Without an as-of instant the exemption
returns false and the steps drop as in any current-state read.

The temporal step defaults an unset `valid_from` to `extracted_at`, so a Fact
with no stated start is true from when the substrate learned it rather than
from the epoch (`logic.rs:653-673`).

The edges are memories, entities and relations. None carries a record-axis
timestamp, so all three pass the as-of step unfiltered. Relations do carry
supersession, and the supersession step drops a superseded relation without
consulting the as-of instant (`logic.rs:426`). An as-of query therefore
returns a statement set faithful to the instant and a relation set that is the
current one with the retired rows removed.

## 7. Write Mechanics

Every operation is planned before it is executed: a cost estimate, an
idempotency check on the request id, a write-ahead log append with fsync, then
apply. A forget plan carries explicit booleans for what it will do — tombstone
the arena slot, commit metadata, mark the HNSW entry removed, and for a hard
forget zero the vector and the text (`crates/brain-planner/src/plan/forget.rs:38-46`).

Corrections supersede. The supersede path sets the predecessor's `valid_to` to
the successor's `extracted_at` when the caller has not pinned one, and stamps
`record_invalidated_at` at supersession time
(`crates/brain-metadata/src/statement/supersede.rs:126-149`). On the extraction
path `valid_from` defaults to `extracted_at`
(`crates/brain-ops/src/writer/extractor_writes.rs:114-121`), so the two axes
start equal there and diverge when a caller of `STATEMENT_CREATE` supplies a
historical `valid_from`.

Encode de-duplicates on an exact BLAKE3 content hash per space and session.
The fingerprint row exists only while the memory is active, and a forget evicts
it in the same transaction (`crates/brain-metadata/src/tables/fingerprint.rs:1-28`).

### Operational cost

- **Blocking:** `ENCODE` blocks on embedding and the fsync'd log append; the
  README states the memory is searchable when the ack returns. Extraction is
  deferred to a background derivation lane kept out of the request lane.
- **Lag:** a statement exists only after the extractor worker has run on the
  memory. The tree states targets, not measurements, so the lag is unmeasured
  here.
- **Whole-store passes:** decay, consolidation and the confidence sweep are
  periodic workers off the request path; the confidence sweep resumes from a
  cursor rather than rescanning.
- **Read path:** recall is bounded by `top_k` and the limit after the chain;
  the server returns ranked records, and injection into a prompt is the
  client's business.

## 8. Agent Integration

This repository ships the database, not a client. The README says any language
speaks the wire protocol directly and that first-party SDKs live in a separate
`brain-sdk` repository, which this reading did not open. The protocol carries
one opcode per cognitive operation, and the plugin crate adds connectors and
enrichers.

Delegation is explicit. A key holding the `ACT_AS` grant may send `act_as` on
any tenant-scoped request; the target namespace must be on the key's `may_act`
allowlist and the delegated permissions may not exceed the key's own
(`crates/brain-server/src/network/auth.rs:104-180`). A wildcard allowlist is
reserved for a gateway principal the operator mints on purpose.

## 9. Reliability, Safety, and Trust

**Trust state — awarded.** Confidence and belief are separate fields, separate
filter steps and separate questions, and the default read drops what the
substrate does not believe. A detected Fact-vs-Fact contradiction is recorded
in a side table for `ADMIN_LIST_PENDING_CONTRADICTIONS`; both statements stay
current and both are returned.

**Bi-temporal — awarded.** Four timestamps, a caller-settable object time on
`STATEMENT_CREATE`, and both axes reaching the read, with the interaction
between historical and current-state filters decided in code
(`logic.rs:479-496`). The limit is the record axis's reach: statements only.

**Scope enforced — awarded**, on the key prefix and on one read predicate.
`RowScope::admits` checks the namespace unconditionally and relaxes only the
space half for a namespace-wide recall, while writes and forgets compare the
full pair (`crates/brain-metadata/src/tables/scope.rs:250-276`). `RowScope` has
no `Default`. `SpaceId::default()` is the all-zero sentinel, documented for
server-side workers acting without a caller (`crates/brain-core/src/ids.rs:46-56`).

**Audit log — awarded**, on the resolution and extraction audit rows the
extractor worker writes inside its transaction, and on the merge log. Three
limits bound it. The extraction row's `outputs` list is empty at its producer,
whose comment says per-tier attribution is not tracked
(`crates/brain-workers/src/workers/extractor.rs:3603-3608`). A sweeper deletes
extraction and resolution rows after 90 days by default
(`crates/brain-metadata/src/extractor/sweep.rs:478-482`). And a direct
statement create, retract or forget writes no row to these tables.

**Negative eval — awarded**, on the four-case record-axis table and the
supersession case that asserts both the as-of answer and the current-state
answer from the same two rows.

**Tombstone — withheld.** The word names a row flag. `tombstoned`,
`tombstoned_at` and `tombstone_reason` sit on a statement, and the one table
keyed on content, the encode fingerprint, holds only active memories and loses
its row on forget. Re-encoding the same sentence after a hard forget produces
a new memory.

**Human review — withheld.** An entity merge whose confidence falls in a middle
band is parked on a review queue, and `handle_admin_approve_merge` and its
reject and list siblings exist. Their module says they have no wire opcode,
and nothing outside it calls them. The `ambiguity_resolver` worker drains the
queue by recomputing cosine, so in a running deployment a machine resolves
every proposal (`crates/brain-ops/src/handlers/admin/merge_review.rs:1-8`).

## 10. Tests, Evals, and Benchmarks

**No paper** and no `CITATION.cff`. The specification cites Zep and Graphiti's
bi-temporal model as the thing being applied to a typed graph.

The workspace carries 4,294 test attributes across sixteen crates, four fuzz
targets (three protocol, one schema parser), and fault-injection suites named
for what they inject: `bit_flip.rs`, `io_fault.rs`, `random_kill.rs`,
`recovery_chaos.rs`, `edge_concurrent.rs`. The count is of `#[test]` and
`#[tokio::test]` attribute lines across 336,039 lines of Rust in 765 files; I
ran none of them.

The filter-chain suite is the one the marks rest on. The as-of cases cover all
four record-axis outcomes, and
`as_of_returns_superseded_row_without_include_superseded` asserts that an
instant between two versions returns exactly the first, while the same rows
without an instant return exactly the second (`filters/tests.rs:780-876`). No
case exercises the same exemption for a tombstoned row.

The README lists p50 and p99 latencies and labels them *"targets, not
measurements"*, not yet captured on reference hardware. A `perf-bench`
workflow is dispatch-only and gates on panics, not latency. No benchmark
result is committed to the tree.

## 11. For Your Own Build

### Steal

- **Put the scope in the key.** A leading `(namespace, space)` prefix makes
  cross-tenant traversal impossible rather than filtered, and a scope type with
  no `Default` makes the owner a required argument.
- **Derive the partition id from the namespace as well as the space**, so two
  tenants cannot collide on one user-supplied string, and pin the derivation
  with a golden test.
- **Keep belief and confidence as separate fields.** A threshold cannot express
  *on record but not believed*, and a state cannot express *probably*.
- **Decide in code what an as-of query does with rows retired since.** Brain
  exempts a row from the current-state steps when its record window closed
  after the instant, and asserts it with a case that also checks the
  current-state answer.
- **Refuse server-only reason codes from callers.** A narrower decoder for
  request bytes than for stored bytes keeps a hard-delete marker out of a
  caller's hands.

### Avoid

- **Extending the record axis to one record type.** A time-travel answer that
  is faithful for statements and current for relations is two answers in one
  response, with nothing in it saying which is which.
- **An audit row whose outputs field is left empty by its only producer.** The
  schema promises attribution that the writer does not supply, and a reader of
  the table cannot tell.
- **A review queue whose approve path has no caller.** The handler, the queue
  and the status index exist; the person does not.

### Fit

This is a database to operate, not a library to embed. It suits a team that
wants one Linux process to own embedding, extraction, graph and time travel,
and can run a server with an admin plane, key minting and a provider key per
tenant. A single-user agent that wants a file it can read by hand should walk
away. The scope and temporal designs transfer without adopting the server.

## 12. Open Questions

- Only statements carry record-axis timestamps. Is extending the axis to
  relations planned, and until then should an as-of query refuse relation
  results rather than return the current set?
- The admin merge-review handlers have no opcode. Is a person meant to resolve
  middle-band merges, or is the worker the intended reviewer?
- The per-call extraction audit leaves `outputs` empty. Is attribution of
  committed ids to a tier planned, or is the pipeline state row the intended
  record?

## Appendix: File Index

- Record types: `crates/brain-core/src/nodes/statement.rs`,
  `nodes/entity.rs`, `nodes/relation.rs`, `nodes/memory.rs`,
  `nodes/kinds.rs`
- Ids and scope derivation: `crates/brain-core/src/ids.rs`,
  `crates/brain-metadata/src/tables/scope.rs`
- Tables and index prefixes: `crates/brain-metadata/src/tables/statement.rs`,
  `tables/audit.rs`, `tables/merge.rs`, `tables/fingerprint.rs`,
  `tables/forget_undo.rs`, `tables/merge_review_queue.rs`
- Supersession and tombstoning:
  `crates/brain-metadata/src/statement/supersede.rs`,
  `statement/tombstone.rs`, `statement/contradiction.rs`,
  `crates/brain-metadata/src/cascade.rs`
- Filter chain: `crates/brain-planner/src/retrieval/filters/logic.rs` and
  `filters/tests.rs`
- Write handlers: `crates/brain-ops/src/handlers/statement.rs`,
  `crates/brain-ops/src/writer/extractor_writes.rs`
- Forget: `crates/brain-planner/src/planner/forget.rs`,
  `crates/brain-planner/src/plan/forget.rs`
- Audit producers and retention: `crates/brain-workers/src/workers/extractor.rs`,
  `workers/audit_log_sweeper.rs`, `crates/brain-metadata/src/extractor/sweep.rs`,
  `crates/brain-metadata/src/entity/merge.rs`
- Review queue: `crates/brain-ops/src/handlers/admin/merge_review.rs`,
  `crates/brain-workers/src/workers/ambiguity_resolver.rs`
- Identity: `crates/brain-server/src/network/auth.rs`,
  `crates/brain-server/src/admin/handlers/api_keys.rs`,
  `crates/brain-ops/src/dispatch.rs`
- Durability: `crates/brain-storage/src/wal/`,
  `crates/brain-storage/src/recovery.rs`, and the fault suites under
  `crates/brain-storage/tests/` and `crates/brain-metadata/tests/`
- Specification: `spec/02_data_model`, `spec/03_schema`, `spec/20_tenancy`

### Recorded searches

Run from the tree root at the pinned revision with `git grep`.

- `git grep -n -i -E 'forgotten_(hash|content|text)|rejected_(hash|content|value)' -- crates` — no match; control `git grep -c -i 'content_hash' -- crates/brain-metadata/src/tables/fingerprint.rs` — 15, the encode fingerprint, whose rows exist only for active memories.
- `git grep -n -E 'handle_admin_(approve|reject|list)_merge' -- crates ':!crates/brain-ops/src/handlers/admin/merge_review.rs'` — no match; control, the same pattern over `crates/brain-ops/src/handlers/admin/merge_review.rs` — 3 definitions.
- `git grep -n -E '(resolution_)?audit_write\(' -- crates/brain-ops crates/brain-workers` — writers `workers/extractor.rs:3637`, `:5528` and `workers/entity_gc.rs:157`; none in `brain-ops`, which holds the statement create, retract and forget handlers.
- `git grep -n -E 'as_of_record_time_unix_nanos *(=|:) *Some' -- crates` — eight lines: the module doc at `filters/logic.rs:25`, `filters/tests.rs:770` and `:850`, both supersession cases; `crates/brain-ops/tests/recall.rs:374` (recency) and `:1031` (trace tagging); and three protocol wire vectors. None tombstones the row it queries.
- `git ls-files | grep -i -E 'results?/|\.csv$|longmemeval|locomo'` — no match; control `git ls-files | grep -c -i 'benchmarks'` — 7, the `spec/19_benchmarks` pages.

## History

**2026-12-16** — [`69d36cb615140dadc8356ef143eeb57fb19dba65`](https://github.com/arc-labs-ai/brain-db/commit/69d36cb615140dadc8356ef143eeb57fb19dba65) — 303 commits on, v0.1.0 to 0.4.3. Screened: the devcontainer auto-run surface, both lockfiles outside the cooldown, no build-time execution or floating surface; nothing installed, built or run. Marks unchanged. Three published claims were wrong at `32a77b8`. The as-of override of the tombstone and supersession steps was a doc comment; those steps dropped such rows until `c15b578` added the exemption and its test. The extraction and resolution audit tables had no producer until `c490408` and its sibling commits, so `audit_log` rested on the merge log. Merge-review approve handlers existed, unreachable, where the report said no approval surface did; the write-ahead log payloads carried a space id. The project also closed cross-tenant paths on FORGET, LINK, GRAPH_FETCH and the recall trace, and refuses server-stamped tombstone reasons from callers ([section 9](#9-reliability-safety-and-trust)).

**2026-09-19** — [`32a77b853f8f5a8245add13615b4484bba9e956a`](https://github.com/arc-labs-ai/brain-db/commit/32a77b853f8f5a8245add13615b4484bba9e956a) — first reading, at the head of `main`, status pre-release v0.1.0. Screened with `scripts/screen_repo.py` before anything was read: one auto-run surface in a devcontainer configuration, no build-time execution path, no floating dependency surface, no instruction file addressed to a reading agent, and both `Cargo.lock` files unchanged for forty-seven days. Nothing was installed, built or run. Apache-2.0. Five marks. The reading covered the four record types and the statement's four timestamps, the supersession and tombstone paths and their shared record-invalidation stamp, the forget planner's soft and hard modes, the audit and merge tables, the index key prefixes and the space-id derivation, the six-step filter chain and its as-of step, and the filter test suite; the embedding, indexing, planner-cost, HTTP and plugin crates were read as context rather than as subject, and 242,000 lines across 677 files means this reading is of the memory model rather than of the whole tree. Two marks are withheld with reasons in section 9. The one worth repeating is `tombstone`: the word is used here for a row flag, and nothing is keyed on the value a caller asked to forget, so re-encoding the same sentence after a hard forget produces a new memory. The specification is 148 files against a v0.1.0 tree, so claims read there were checked against code before being repeated.
