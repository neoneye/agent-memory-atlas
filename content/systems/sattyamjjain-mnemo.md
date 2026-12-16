---
title: "Mnemo (sattyamjjain)"
eyebrow: "Hash-chained embedded memory for regulated agents"
description: "A Rust embedded memory database over DuckDB or PostgreSQL that exposes remember, recall and forget as MCP tools and hash-chains every write."
root: ../..
page_kind: system
source_name: "sattyamjjain/mnemo"
source_url: https://github.com/sattyamjjain/mnemo
archive_name: "sattyamjjain--mnemo"
revision: ca654cef2cde9d852b0b6c8e5a3363b5e6a3b169
revision_url: https://github.com/sattyamjjain/mnemo/commit/ca654cef2cde9d852b0b6c8e5a3363b5e6a3b169
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with Cargo.toml, python/pyproject.toml and sdks/typescript/LICENSE; no rider; CLA.md carries Apache-style individual and corporate agreements, requested only for substantial contributions"
size: "58,493 lines of Rust in 22 crates under crates/, 16,794 more in bench/ and 9,773 lines of Python adapters; the memory core is crates/mnemo-core (20,674 lines of source) and the MCP server crates/mnemo-mcp (3,977)"
activity: "340 commits from 7 February to 10 November 2026: 250 by Sattyam jain, 46 by sattyamj-attri, 40 by dependabot, 4 others; workspace version 0.5.30"
tests: "738 Rust test functions across 66 test files and inline modules, and 150 Python test functions; none were run for this report"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "recall | crates/mnemo-core/src/query/recall.rs:380-387, :1243-1262, crates/mnemo-core/src/storage/duckdb.rs:866-883 | the vector arm searches only ids returned by `list_accessible_memory_ids` (owner, `scope = 'public'`, or a live ACL row for the agent), and `passes_filters` then admits a private row only when `record.agent_id` equals the request's agent, a shared row on ownership or a `Read` ACL, public and global rows always. Limits: the BM25 and graph arms are not pre-filtered and rely on the post-filter alone; the pre-filter SQL has `LIMIT 10000` with no ORDER BY and no `global`; `org_id` is applied only by the exact and domain-scoped strategies; and the agent the filter keys on is the server's `--agent-id` on `mnemo.recall` but a request field on REST and on the agent-managed MCP tools | crates/mnemo-core/tests/integration_test.rs:2130-2242 test_permission_safe_ann, whose assertions also pass on an empty result"
  audit_log: "agent_events | crates/mnemo-core/src/storage/migrations.rs:74-107, crates/mnemo-postgres/src/migrations.rs:294-320, crates/mnemo-core/src/storage/duckdb.rs:810-834, crates/mnemo-core/src/query/remember.rs:274-305, crates/mnemo-core/src/query/forget.rs:327-358, :480-522, crates/mnemo-core/src/query/lifecycle.rs:414-490 | each remember appends MemoryWrite, each forget MemoryDelete, a subject redaction MemoryRedact, the TTL sweep MemoryExpired, share MemoryShare and consolidation MemoryConsolidated and MemoryRevised, each linked to its predecessor by SHA-256 under a per-chain lock. PostgreSQL refuses UPDATE and DELETE on the table with a trigger; on DuckDB the rule is a comment and no statement in the tree updates or deletes a row. Limits: the event append after a write is logged on failure and does not fail the write; archive, consolidate and decay emit MemoryDelete though nothing is deleted; quarantine, release and `update_memory` emit nothing; the chain has no key, as docs/security/known-limitations.md says | crates/mnemo-core/tests/integration_test.rs:683-716 test_event_recorded_on_remember, :2621-2679 test_ttl_sweep_deletes_expired_and_emits_events"
  negative_eval: "recall | crates/mnemo-core/tests/integration_test.rs:1108-1193, crates/mnemo-core/tests/experience_memory.rs:188-217 | test_quarantined_excluded_from_recall stores two memories, quarantines one, and asserts `total == 1` with the survivor's id, so the case fails on an empty result; plan_records_excluded_from_ordinary_recall asserts no `__experience_plan__` record in a lexical recall and, separately, that the ordinary memory with the same words is returned | the two cases cited"
stack_storage: "duckdb, postgres, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A verbatim text record written by the caller, with memory type (episodic, semantic, procedural, working), scope, importance, tags, free JSON metadata, source type and an embedding; no extraction"
  storage: "Embedded DuckDB file with a USearch vector index and a Tantivy full-text index beside it, or PostgreSQL with pgvector; agent_events, write_provenance and chain_heads tables in the same store"
  retrieval: "Default auto strategy fuses vector, BM25, recency and a two-hop relation walk by reciprocal rank fusion, then a post-filter for deletion, expiry, quarantine, type, tags, time and scope; lexical, semantic, graph, exact, domain-scoped and reconstruct strategies, and an opt-in newest-wins resolver over a caller-chosen metadata key"
  write: "Synchronous on the call: embed, hash, append under a chain lock, write provenance, index, then an injection and outlier heuristic that may quarantine the row; no LLM"
  update_delete: "forget with soft delete, hard delete, redact, archive, consolidate or decay; subject erasure by tag; agent-managed revise soft-deletes and rewrites; TTL expiry swept by an opt-in interval"
  scoping: "agent_id on every row, private, shared, public or global scope, per-memory ACLs and delegations; the MCP server is one agent per process unless a tool takes agent_id"
  integration: "MCP server over stdio or capability-authenticated HTTP with 23 tools, REST, gRPC, a PostgreSQL wire endpoint, Python bindings with framework adapters, and a TypeScript SDK"
  background: "An opt-in TTL sweep in the CLI; reflection, decay and conflict passes exist as library calls no shipped surface invokes"
  trust: "A quarantine flag set by a lexical injection check and hidden from recall; source type is caller-supplied; every write is hash-chained with a write-provenance record"
  strengths: "A per-chain lock that fixed a measured chain fork, with the regression test; a standalone stdlib verifier for the exported chain; a semantic recall that refuses to run on a no-op embedder; documentation that states what the chain does not prove"
  risks: "Archive and consolidate leave a memory in recall while logging a delete; verify_chain breaks on a mid-chain delete or a redaction, by the code's own comment; quarantine has no mounted release; the default hybrid trails vector-only on the committed slice"
---

## 1. Executive Summary

Mnemo is a Rust memory database that runs embedded, on DuckDB or on an
operator's PostgreSQL, and exposes `remember`, `recall`, `forget` and twenty
more verbs as MCP tools. It positions itself as audit infrastructure for
regulated deployments. Every write and delete appends a SHA-256 hash-chained
`agent_events` row, and `tools/verify_mnemo_chain.py` checks an exported chain
with nothing but the Python standard library. The weakness is that the record
and the read path disagree. Two `forget` strategies log a delete and leave the
memory in recall, and the in-process chain verifier fails on an ordinary
mid-chain delete.

The engineering around the chain is careful. A per-chain lock replaced a
read-then-insert that forked the chain under concurrency, and the README
reports the fork it measured before the fix. `docs/security/known-limitations.md`
says the chains have no key, so anyone who can write the store can recompute
them. A quarantine flag set by a lexical injection check keeps suspect rows out
of every recall strategy, and a semantic recall refuses to run on the no-op
embedder rather than return nothing.

The rest is wide and thin. The workspace holds 22 crates, most anchored on a
recent arXiv paper each, and several are library calls no shipped surface
reaches. Reflection, decay and conflict resolution are among them. So are a
bitemporal graph crate and an admin dashboard that could release a quarantined
row.

## 2. Mental Model

A memory is the text the caller sent, stored verbatim with a type, a scope, an
importance, tags and metadata. Nothing is extracted or summarised on the write
path. Mnemo treats a record as ground truth unless one of four things takes it
out of recall: a `deleted_at`, a past `expires_at`, the `quarantined` flag, or
a scope the reader cannot see (`crates/mnemo-core/src/query/recall.rs:1114-1263`).

**How a record stops being believed.** The only epistemic state is
`quarantined`. `remember` scores each new row after inserting it: an
injection phrase such as "ignore previous instructions" adds 0.5, a
self-referential instruction in a record tagged as web or document content
adds 0.6, and deviations from the agent's running averages add 0.3 or 0.4
(`crates/mnemo-core/src/query/poisoning.rs:138-263`). At 0.5 the row is
quarantined with the reasons joined into `quarantine_reason`
(`crates/mnemo-core/src/query/remember.rs:241-252`). The source type the
self-referential check trusts is a field the caller sets on `mnemo.remember`.

**How a record dies.** `forget` takes six strategies, and they do different
things to recall (`crates/mnemo-core/src/query/forget.rs:161-325`). Soft
delete, hard delete and redact take the row out of the vector and full-text
indexes. Archive and consolidate set `consolidation_state`, which no recall
path reads, and decay lowers importance. All six then append the same
`MemoryDelete` event (`:327-358`). The TTL sweep hard-deletes expired rows and
appends `MemoryExpired` (`crates/mnemo-core/src/query/lifecycle.rs:414-490`).

**How a record is corrected.** There is no update verb for content. The
agent-managed `mnemo.mem_revise` soft-deletes the old id and writes a new
record with `metadata.revises` (`crates/mnemo-mcp/src/server.rs:1605-1660`).
`consolidate` with `supersede` writes a new topic document and marks the old
one `Consolidated` with a `superseded_by` pointer, keeping it in recall on
purpose (`crates/mnemo-core/src/query/consolidate.rs:318-340`). The opt-in
current-fact resolver then keeps the newest row per caller-chosen metadata key
at read time (`crates/mnemo-core/src/query/current_fact_resolver.rs:1-58`).
Nothing records a rejected value.

```mermaid
%% caption: A write is quarantined by a lexical check after it is indexed; recall filters quarantine and deletion, while archive, consolidate and decay log a delete and leave the memory in recall
flowchart TD
  w["mnemo.remember<br/>verbatim text,<br/>caller sets source_type"]
  w --> app["append_memory_chained<br/>prev_hash under a lock"]
  app --> idx["USearch and Tantivy<br/>indexed at once"]
  idx --> chk{"check_for_anomaly<br/>score at least 0.5?"}
  chk -->|"yes"| q["quarantined = true<br/>reason stored"]
  chk -->|"no"| live["live row"]
  q --> rel["unquarantine route<br/>in mnemo-admin,<br/>mounted by no binary"]
  live --> rec["recall: vector, BM25,<br/>recency, graph, RRF"]
  rec --> gate{"passes_filters:<br/>deleted, expired,<br/>quarantined, scope"}
  q -.->|"dropped"| gate
  gate --> ctx["returned to caller"]
  ctx ~~~ fg
  fg{"mnemo.forget<br/>strategy"}
  fg -->|"soft, hard,<br/>redact"| gone["out of indexes<br/>and recall"]
  fg -->|"archive, consolidate,<br/>decay"| still["column changed,<br/>still recalled"]
  gone --> ev["agent_events<br/>MemoryDelete,<br/>hash-chained"]
  still --> ev
```

## 3. Architecture

`mnemo-core` holds the engine: a `MnemoEngine` over a `StorageBackend`, a
`VectorIndex`, an `EmbeddingProvider` and an optional `FullTextIndex`, with
the verbs in `crates/mnemo-core/src/query/` (`mod.rs:64-148`). DuckDB is the
default backend (`crates/mnemo-core/src/storage/duckdb.rs`), PostgreSQL with
pgvector the other (`crates/mnemo-postgres`). The DuckDB path keeps a USearch
index in `<db>.usearch` and a Tantivy index in `<db>.tantivy`
(`crates/mnemo-cli/src/main.rs:463-470`).

The `mnemo` binary in `crates/mnemo-cli` serves MCP on stdio by default, on
Streamable HTTP with `--http-port`, and optionally REST on `--rest-port`
(`main.rs:500-518`, `:684-692`). gRPC, a PostgreSQL wire listener, S3 cold
storage and a WASM vector provider are feature-gated crates. The Python
package wraps the engine with PyO3 and ships adapters for LangGraph, CrewAI,
AutoGen, Agno, the OpenAI Agents SDK, Claude Agent SDK and others
(`python/mnemo/`).

Around the core sit crates for compliance export and DPDPA consent records
(`mnemo-compliance`), attention-state blobs, Letta and AMP compatibility,
mesh sync, a code-mode sandbox and the bitemporal `mnemo-graph`.

### Deployment and ergonomics

Nothing has to run besides the binary and a DuckDB file. Storing needs no key.
Semantic recall needs `OPENAI_API_KEY` or a local ONNX model; without either
the CLI falls back to `NoopEmbedding` (`main.rs:396-414`), and the default
`auto` recall then returns `EmbedderNotConfigured` instead of an empty list
(`recall.rs:360-375`). Lexical and exact recall still work. The USearch index
is loaded at start and saved at shutdown (`main.rs:714-716`), so a crash loses
vectors written since the last clean exit; the rows and the BM25 index survive.
REST authenticates one shared bearer token from `MNEMO_AUTH_TOKEN` and runs
open with a warning when it is unset (`crates/mnemo-rest/src/lib.rs:87-105`).
The store is a DuckDB file, readable with the DuckDB CLI.

## 4. Essential Implementation Paths

- **Capture.** `mnemo.remember` (`crates/mnemo-mcp/src/server.rs:407-483`)
  builds a `RememberRequest` and calls `remember::execute`
  (`crates/mnemo-core/src/query/remember.rs:86-318`). That validates, embeds,
  hashes `content || agent_id || created_at` and appends under the chain lock
  (`:211`). It then records write provenance (`:217-230`), adds to both indexes
  (`:233-239`), runs the anomaly check (`:241-252`), inserts `related_to`
  relations and appends `MemoryWrite` (`:274-305`).
- **Chain append.** `append_memory_chained` and `append_event_chained` hold a
  sharded lock per `(chain, agent_id, thread)` across reading the head from
  `chain_heads`, inserting, and writing the new head
  (`crates/mnemo-core/src/storage/duckdb.rs:774-834`). The schema comment
  explains why the head is a pointer row rather than `ORDER BY timestamp`
  (`crates/mnemo-core/src/storage/migrations.rs:241-262`).
- **Retrieval.** `recall::execute` (`recall.rs:332`) picks a strategy, builds
  the accessible-id set (`:380-387`), runs the arms, fuses with RRF at
  `k = 60` (`:686-701`), sorts and truncates (`:735-737`), then applies the
  optional evidence budget, resolver, orientation cache and retained-evidence
  packer.
- **Forget.** `forget::execute` (`forget.rs:75-377`) checks `Write` permission
  per id, applies the strategy, appends events. `forget_subject` finds rows
  tagged `subject:<id>` and redacts by default (`:418-532`).
- **Integrity.** `verify_integrity` lists the agent's non-deleted rows by
  `created_at` and calls `hash::verify_chain`
  (`crates/mnemo-core/src/query/mod.rs:438-449`,
  `crates/mnemo-core/src/hash.rs:41-96`).
- **Write provenance.** `write_provenance` rows carry principal, capability
  id, session and op, chained like events, and survive forgetting
  (`crates/mnemo-core/src/storage/migrations.rs:210-232`,
  `crates/mnemo-core/src/model/write_provenance.rs`).

## 5. Memory Data Model

One `memories` table carries 29 columns
(`crates/mnemo-core/src/storage/migrations.rs:1-42`): identity and owner
(`id`, `agent_id`, `org_id`, `thread_id`, `created_by`), content and its
`embedding`, `content_hash` and `prev_hash`, `memory_type`, `scope`,
`importance`, `tags`, `metadata`, `source_type`, `consolidation_state`,
timestamps with `expires_at` and `deleted_at`, `version` and
`prev_version_id`, `quarantined` and `quarantine_reason`.

`ConsolidationState` has six values, raw, active, pending, consolidated,
archived and forgotten (`crates/mnemo-core/src/model/memory.rs:238-245`).
`remember` writes raw, forget and the decay pass write archived or
consolidated, and no recall path reads the column. `version` and
`prev_version_id` are set by topic-document revision only.

Time is record time. `created_at` and `deleted_at` drive `as_of`
(`recall.rs:1222-1241`), and no validity column exists on a memory. The
separate `mnemo-graph` crate does keep `valid_from`, `valid_to` and
`recorded_at` on edges (`crates/mnemo-graph/src/lib.rs:1-35`), and nothing
outside that crate constructs one.

Scope is `agent_id` plus a four-value `scope`, `acls` rows with expiry, and
`delegations` with depth limits. `org_id` is a column every row can carry and
two strategies filter on.

## 6. Retrieval Mechanics

The default `auto` strategy runs four ranked lists and fuses them by RRF
(`recall.rs:576-732`). They are vector hits from `filtered_search` over the
accessible ids, BM25 from Tantivy, and a recency score with a 168-hour
half-life over both candidate sets. The fourth is a two-hop walk of
`relations` from the top ten vector hits, with weights halving per hop. Weights per list and `rrf_k` are request
fields. Only the vector arm is pre-filtered by permission; BM25 and graph
candidates meet `passes_filters` after fusion.

The pre-filter is a SQL `LIMIT 10000` with no ORDER BY
(`crates/mnemo-core/src/storage/duckdb.rs:866-883`,
`crates/mnemo-core/src/query/mod.rs:40`). Past ten thousand accessible rows,
which ones the vector arm may return is up to DuckDB. The same SQL admits
`scope = 'public'` and not `global`, while `passes_filters` admits both
(`recall.rs:1243-1246`), so another agent's global memory reaches the result
only through BM25 or the graph walk.

Recall is tool-mediated. The caller asks; the server injects nothing per turn.
`limit` defaults to 10 and caps at 100 (`recall.rs:333`). A per-recall
`MemoryRead` event and access-count update follow the result.

The committed retrieval numbers are small and say so. `bench/RESULTS.md:14-16`
reports recall@1 at 0.739 for vector-only, 0.522 for BM25 and 0.435 for the
default RRF hybrid over 23 held-out LongMemEval_M queries with
`nomic-embed-text`, and the file says the hybrid underperforms vector-only on
that slice. The README's generated headline is 0.689 at n=45 against a lexical
control (`bench/results/locomo_v1.json`).

## 7. Write Mechanics

Every write is synchronous on the call and involves no LLM. The cost is one
embedding call, three or four DuckDB statements under the chain lock, a
provenance insert, two index inserts with a Tantivy commit per write, the
anomaly check (a profile read and update) and the event append. A memory is
retrievable when the call returns. No background pass reads the whole store:
the TTL sweep, off by default (`crates/mnemo-cli/src/main.rs:128-132`), lists
unexpired rows and hard-deletes the past-due ones.

There is no deduplication or conflict check on write. `detect_conflicts`,
`run_reflection_pass` and `run_decay_pass` exist as engine methods
(`crates/mnemo-core/src/query/mod.rs:332-509`); the callers outside
`crates/mnemo-core/src/query` and its tests are three bench files.

Two orderings matter. The anomaly check runs after the row is appended and
indexed, so a row that will be quarantined is recallable for the length of the
check. And the event append after a write logs a failure instead of returning
it (`remember.rs:303-305`, `forget.rs:352-354`), while the write-provenance
insert is awaited with `?` (`remember.rs:221-230`). A memory can be stored
with provenance and no event.

Agent-generated content gets no special handling beyond `source_type`, which
defaults to `agent` and which the caller may set to `tool_output`, `human` or
`user_input`. Those are among the sources the self-referential marker check
trusts (`poisoning.rs:89-99`, `:128-130`); the injection-phrase check applies
regardless of source.

## 8. Agent Integration

The MCP server registers 23 tools (`crates/mnemo-mcp/src/server.rs:407-1790`):
remember, recall, forget, forget_subject, forget_by_provenance, provenance,
share, delegate, checkpoint, branch, merge, replay, consolidate, verify,
trajectory_audit, the AutoMEM-style `mem_write`, `mem_read`, `mem_revise` and
`mem_forget`, two attention-state tools and two experience-plan tools. The
agent holds every verb, delete included. A role filter from a TOML manifest
can hide and refuse tools per role (`:383-393`, `:1897-1925`), and the
hardened `mnemo mcp-server --manifest` boot path attaches it
(`crates/mnemo-cli/src/main.rs:785-930`).

Identity is per request where the transport carries it: a signed capability in
`_meta` on stdio, or a bearer capability on HTTP, which refuses to start
without `--capability-key` (`crates/mnemo-cli/src/http_transport.rs:46-60`).
With no capability on stdio the caller is the server's `--agent-id`, default
`default`. With a lease store attached, `recall` returns a lease bound to the
caller and `forget_subject` requires one covering the subjects it erases
(`server.rs:346-358`, `:598-630`).

`python/mnemo/install_claude_code.py` writes an MCP config for Claude Code;
nothing in the tree injects memory into a prompt automatically.

## 9. Reliability, Safety, and Trust

**The chain verifier and the delete path disagree.** `verify_chain` checks
each row against its predecessor in the list it is given
(`crates/mnemo-core/src/hash.rs:41-96`), and `verify_integrity` passes the
agent's non-deleted rows ordered by `created_at` across every thread
(`crates/mnemo-core/src/storage/duckdb.rs:982-1010`). The writer links rows per
thread, in insertion order. The consolidate code states the consequence:
*"deleting a mid-chain record would orphan the next record's `prev_hash` and
break `verify_integrity`"* (`crates/mnemo-core/src/query/consolidate.rs:320-322`).
Soft delete is the default `forget`. A redaction keeps the stored hash and
replaces the content with `[REDACTED]` (`forget.rs:281-325`), and
`verify_chain` recomputes the hash from the content, so it would report that
row as well. `tools/verify_mnemo_chain.py` reads an exported chain instead and
is not subject to this.

**The event record overstates what happened.** Archive, consolidate and
decay each append `MemoryDelete` (`forget.rs:205-280`, `:327-358`) while the
row stays in both indexes and in recall, because `passes_filters` never reads
`consolidation_state`. An auditor counting deletes from `agent_events` counts
memories an agent can still recall.

**Quarantine is one-way in a running deployment.** The release route,
`POST /admin/api/unquarantine/{id}`, is in `crates/mnemo-admin/src/lib.rs:26-47`,
and `mnemo_admin::router` is called only from that crate's tests. The router
also sets `CorsLayer::permissive()` and no authentication. A false positive
stays hidden until someone edits the row.

**`trust_state` is withheld for the same reason.** The flag filters every
recall strategy, which is the half of the mark it meets. Its value is decided
once, by the lexical check at write, and no shipped path moves a row between
the two values afterwards. A label fixed at write is provenance of the write,
not a status the system holds about the memory.

**Scope depends on the surface.** On stdio one process is one agent. REST
takes `agent_id` from the request body under one shared token, and its own
comment calls the delegate check advisory without an auth layer
(`crates/mnemo-rest/src/handlers.rs:535-538`).

**Encryption** is AES-256-GCM over content when a key is configured
(`crates/mnemo-core/src/encryption.rs`), and recall decrypts in place
(`recall.rs:794-800`). Embeddings and metadata are stored in the clear.

## 10. Tests, Evals, and Benchmarks

The tree carries 738 Rust test functions and 150 Python ones. I ran none of
them. `crates/mnemo-core/tests/integration_test.rs` (3,710 lines) covers the
lifecycle, scope filters, delegation expiry, quarantine exclusion, TTL sweep
events, redaction hashes, `as_of` and a MINJA-style poisoning case with
TPR and FPR bars (`:2795-2925`).
`crates/mnemo-core/tests/concurrent_chain_linkage.rs` asserts one head and no
forks under 16 concurrent writers.

Two negative retrieval cases are non-vacuous:
`test_quarantined_excluded_from_recall` (`integration_test.rs:1108-1193`)
asserts the one surviving id, and `plan_records_excluded_from_ordinary_recall`
(`crates/mnemo-core/tests/experience_memory.rs:188-217`) pairs its exclusion
with a positive control. The cross-agent case, `test_permission_safe_ann`
(`integration_test.rs:2130-2242`), loops over results asserting the owner and
then asserts `total <= 10`; it passes on an empty result.

The cases this report would want first: verify after a mid-chain soft delete,
recall after `archive`, the event type after `archive`, and a quarantine
release. None is in the tree. `test_forget_subject_redact_preserves_hash_chain`
asserts the stored hashes are unchanged and does not call `verify_integrity`
(`integration_test.rs:2684-2794`).

No paper accompanies the project; `CITATION.cff` says so. The benchmark
harnesses under `bench/` commit their results as JSON and Markdown with
Wilson intervals and sample sizes.

## 11. For Your Own Build

### Steal

- **Keep the chain head in a pointer row written under the append lock.**
  `chain_heads` says what was appended last; `ORDER BY timestamp` says what
  started last, and under concurrency those differ.
- **Ship a verifier the auditor can read in one sitting.** A stdlib-only script
  over an exported chain, with a section on what a pass does not prove.
- **Refuse a semantic query on a no-op embedder.** A typed error beats an
  empty list that reads as "nothing remembered".
- **State what the integrity mechanism does not catch,** in the README and in
  the security policy, beside the claim.

### Avoid

- **One event type for different effects.** If archive is not delete, log it
  as archive, or make recall honour it.
- **A verifier whose input differs from what the writer linked.** Verify per
  chain key, in link order, over every row the writer linked, deleted ones
  included.
- **A review state with no reachable exit.** Mount the release, or do not
  quarantine automatically.
- **Trusting a caller-set source label** in a filter meant to catch the
  caller.

### Fit

Mnemo suits a team that wants an embedded, MCP-first store with a
tamper-evident write log and will treat the log as evidence of writes, not of
what recall can still return. It is a poor fit where deletion must provably
remove a memory from recall, where the store must reconcile contradictory
facts, or where many agents share one server and the operator cannot audit
which surface supplies `agent_id`. The breadth of the workspace is a
maintenance cost; read the crate a deployment uses, not the README's feature
list.

## 12. Open Questions

- Is the `mnemo-admin` router meant to be mounted by `mnemo --features admin`,
  and with what authentication?
- Should archive, consolidate and decay emit their own event types?
- Run `verify_integrity` after a mid-chain soft delete and after a subject
  redaction: does it report a break, as the reading above predicts?
- Will any write path produce `mnemo-graph` edges?

## Appendix: File Index

- **Storage/schema:** `crates/mnemo-core/src/storage/migrations.rs`,
  `crates/mnemo-core/src/storage/duckdb.rs`,
  `crates/mnemo-postgres/src/migrations.rs`,
  `crates/mnemo-core/src/model/memory.rs`, `model/event.rs`.
- **Write path:** `crates/mnemo-core/src/query/remember.rs`,
  `query/poisoning.rs`, `query/write_provenance.rs`, `hash.rs`.
- **Retrieval path:** `crates/mnemo-core/src/query/recall.rs`,
  `query/retrieval.rs`, `query/current_fact_resolver.rs`.
- **Correction and deletion:** `crates/mnemo-core/src/query/forget.rs`,
  `query/consolidate.rs`, `query/lifecycle.rs`.
- **MCP/API:** `crates/mnemo-mcp/src/server.rs`, `src/identity.rs`,
  `src/tools/`, `crates/mnemo-rest/src/lib.rs`, `src/handlers.rs`,
  `crates/mnemo-admin/src/lib.rs`, `src/handlers.rs`,
  `crates/mnemo-cli/src/main.rs`, `src/http_transport.rs`.
- **Tests:** `crates/mnemo-core/tests/integration_test.rs`,
  `tests/experience_memory.rs`, `tests/concurrent_chain_linkage.rs`,
  `crates/mnemo-admin/tests/admin_test.rs`.
- **Benchmarks:** `bench/RESULTS.md`, `bench/results/`.

Not read: `mnemo-compliance` beyond its event handling, the PostgreSQL storage
beyond its migrations, the gRPC, pgwire, golem, mesh, deal, codemode, cma,
md-sync, letta and amp crates, the Python adapters and the TypeScript SDK.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern
was first run against a term it ought to match.

- `git grep -n -E "mnemo_admin::" -- '*.rs'` — two hits, both in `crates/mnemo-admin/tests/admin_test.rs`; control `git grep -c -E "mnemo_rest::" -- crates/mnemo-cli/src` — 1.
- `git grep -n -E "(UPDATE|DELETE FROM)[[:space:]]+agent_events" -- '*.rs'` — no match; control `git grep -c -E "INSERT INTO agent_events" -- '*.rs'` — one each in the DuckDB and PostgreSQL storage.
- `git grep -n "consolidation_state" -- crates/mnemo-core/src/query/recall.rs` — no match; control `git grep -c "quarantined" -- crates/mnemo-core/src/query/recall.rs` — 2.
- `git grep -n -E "EventType::[A-Za-z]*Quarantin" -- '*.rs'` — no match; control `git grep -c -E "EventType::MemoryRedact" -- crates/mnemo-core/src` — matches in three files.
- `git grep -l -E "mnemo_graph" -- '*.rs'` — every hit is under `crates/mnemo-graph/`.
- `git grep -n -i -E "valid_from|valid_to" -- crates/mnemo-core crates/mnemo-mcp crates/mnemo-postgres` — no match; the same pattern matches in `crates/mnemo-graph`.
- `git grep -n -i -E "tombstone" -- 'crates/*.rs' 'crates/**/*.rs'` — no match.
- `git grep -l -E "run_reflection_pass|run_decay_pass|detect_conflicts|resolve_conflict|replay_quarantine" -- '*.rs' '*.py'`, excluding `crates/mnemo-core/src/query` and `crates/mnemo-core/tests` — three bench files and a doc comment in `model/event.rs`.

## History

**2026-12-15** — [`ca654cef2cde9d852b0b6c8e5a3363b5e6a3b169`](https://github.com/sattyamjjain/mnemo/commit/ca654cef2cde9d852b0b6c8e5a3363b5e6a3b169) — first report, at ca654ce (a dependabot bump of the duckdb requirement, dated 10 November 2026), workspace version 0.5.30. Three marks: `scope_enforced`, `audit_log`, `negative_eval`; `trust_state` withheld. Screened before reading: no auto-run surface, two build-time execution points (`crates/mnemo-grpc/build.rs`, `sdks/typescript/package.json`), two unpinned manifests, nothing inside the cooldown; `CLAUDE.md` read as data. Read with `git grep` and `sed`; nothing installed, built or run.
