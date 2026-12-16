---
title: "Loomem"
eyebrow: "A single-binary Rust memory server for MCP clients that extracts facts, versions them, and lets a lower-trust write refuse to replace a higher one"
description: "A Rust MCP memory server on RocksDB and Tantivy that extracts typed facts, versions corrections under a trust-tier guard, and filters by validity time."
root: ../..
page_kind: system
source_name: "vvooki-sys/loomem"
source_url: https://github.com/vvooki-sys/loomem
archive_name: "vvooki-sys--loomem"
revision: a24fb5efd70f03d3467accc7e2af6781cc1e09ba
revision_url: https://github.com/vvooki-sys/loomem/commit/a24fb5efd70f03d3467accc7e2af6781cc1e09ba
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, copyright 2026 Łukasz Gumowski; no rider. SECURITY.md asks for private disclosure to a project address"
size: "138,796 lines of Rust in 402 files across four crates, tests included: loomem-core 73,155 and loomem-server 60,718; plus a React dashboard and a Python LongMemEval harness"
activity: "563 commits from 16 June to 8 December 2026, most by Łukasz Gumowski under two spellings and the vvooki account; version 0.6.0, 28 commits past its tag"
tests: "2,149 Rust test functions, 671 Python test functions in bench/longmemeval and 14 dashboard test files; CI runs the Rust lib and bin tests only"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "stream key on every chunk | loomem-server/src/handlers/search/request_scope.rs:8-33; loomem-server/src/auth.rs:282-295; loomem-server/src/handlers/search.rs:2407-2411; loomem-server/src/handlers/context.rs:42-48 | a search with no stream resolves to the caller's own; requested streams are validated against the caller; lanes apply the predicate at index time and a fail-closed retain drops any result whose chunk is not in the list before top-k; memory_context's recent section checks chunk.stream | loomem-server/src/handlers/context.rs memory_context_recent_does_not_leak_across_streams"
  negative_eval: "memory_context and the search superseded filter | loomem-server/src/handlers/context.rs:560-603; loomem-server/src/handlers/search.rs:3297-3316 | the recent section seeded with five chunks in each of two streams must return a non-empty set with no stream_B id; the superseded filter over A1 (superseded) and A2 must return exactly A2 | loomem-server/src/handlers/context.rs memory_context_recent_does_not_leak_across_streams; loomem-server/src/handlers/search.rs search_returns_only_latest_by_default"
stack_storage: "kv"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A chunk: one fact, decision, preference, transcript source or consolidated summary, with level, stream, trust tier, provenance role, version-chain fields, validity window, soft-delete time and a Beta feedback tally"
  storage: "RocksDB with chunks under chunk:L0 and chunk:L1 keys, embeddings in a column family, graph and audit under key prefixes; a Tantivy BM25 index beside it; optional field-level AES-GCM encryption"
  retrieval: "BM25 from Tantivy, brute-force cosine over every stored embedding, entity-graph signals and a rare-term lane, fused 0.6 vector and 0.4 BM25 and multiplied by decay, trust tier and provenance role; then filters for soft delete, validity window, supersession, metadata and stream"
  write: "memory_store writes one chunk at a2 trust; memory_ingest stores the sanitised transcript as evidence and LLM-extracted facts as claims; REST writes default to a1; a five-minute worker consolidates L0 chunks and a dream pass merges facts per subject"
  update_delete: "Explicit supersedes on memory_store, an LLM judge on REST store and the dream pass flip is_latest under a trust-rank guard; memory_delete sets deleted_at and removes index, vector and graph entries; a daily worker hard-deletes after 30 days"
  scoping: "One stream key per chunk; searches default to the caller's stream and validate any other against its memberships; roles gate writes, deletes and dreams on shared streams"
  integration: "Streamable HTTP MCP at /mcp with fifteen memory tools, a stdio bridge in loomem-cli, a REST API, OAuth dynamic client registration and an embedded React dashboard"
  background: "Embedding and entity-extraction queues, L0 consolidation every five minutes, hourly decay, daily dream and hard purge, clustering, compaction and backup"
  trust: "Three tiers, a1 user-direct, a2 agent or derived, b external; a lower tier cannot supersede a higher one and MCP writes are clamped to a2; on read the tier is a ranking multiplier and nothing is withheld for it"
  strengths: "A supersede guard keyed on trust tier, with refusals written to a hash-chained audit; one fail-closed stream predicate on the final filter; validity and record time queried separately; a forgetting eval that probes every surface for purge residue"
  risks: "Trust tiers rank but never withhold; a deleted value stored again is admitted by design; supersession and soft delete write no audit record; consolidation dates a summary's validity end from record time"
---

## 1. Executive Summary

Loomem is a single-user memory server in Rust: one binary over RocksDB and
Tantivy that any MCP client reaches over HTTP. It stores facts an agent
states, extracts typed facts from transcripts with an LLM, versions
corrections, and merges facts per subject in a background "dream" pass. The
notable mechanism is a trust-rank guard on supersession. A write from a
lower tier (`b` external, `a2` agent or derived) cannot replace one from a
higher tier (`a1` user-direct), and the refusal is audited. The weakness is
that the tier only ranks on read: nothing withholds an `a2` or `b` memory,
and a deleted value stored again comes back as new.

It forks a private engine called Engram, which the repository's `CLAUDE.md`
names, and freezes two boundaries: memory only, and one user. The code still
carries users, roles and shared streams from that origin, and the stream is
the scope key the read path enforces. A LongMemEval-S result, 85.4% with Kimi
`k3-256k` as reader and judge, is published with its configuration and
caveats ([section 10](#10-tests-evals-and-benchmarks)).

**Licence.** Apache-2.0 with no rider, and the tree matches the grant: the
engine, the dashboard and the benchmark harness are all here. The 29 October
2026 benchmark run's traces and engine binary are not. `SECURITY.md` asks
for private disclosure by email and states that an instance exposed without
`LOOMEM_AUTH_TOKEN` is unsupported.

## 2. Mental Model

A memory is a `Chunk` (`loomem-core/src/storage.rs:145-250`). Level 0 is a
raw write or a transcript source; level 1 is an extracted fact, a
consolidation summary or a dream merge. The fields that decide belief are
`is_latest` and `superseded_by`, `deleted_at`, `trust_level` and the window
`valid_from`/`valid_until` beside the record `timestamp`
(`:156`, `:179-203`).

**How a thing becomes a memory.** `memory_store` writes one chunk as stated,
at trust `a2` unless the instance opts in to the caller's `source`
(`loomem-server/src/mcp/dispatcher.rs:420-427`, `:497`). `memory_ingest`
stores the sanitised transcript as an `Evidence` chunk and then asks an LLM
for typed facts, each a level-1 `Claim` at `a2` dated by its extracted event
date (`loomem-server/src/mcp/dispatcher/ingest.rs:231-249`, `:341-366`). A
REST write without a source is `a1` (`loomem-core/src/storage.rs:298-312`).

**How it stops being one.** Three things retire a chunk.

- *Supersession* sets `is_latest = false` and links the chain, unless the
  newcomer's tier ranks below the old one's
  (`loomem-core/src/contradiction.rs:342-349`, `:383-423`). Three paths reach
  it: `memory_store` with `supersedes`, the REST store's LLM relation judge,
  and the dream pass's contradiction list.
- *Soft delete* sets `deleted_at` and removes the Tantivy document, the
  embedding and graph references (`loomem-server/src/handlers/delete.rs:93-136`).
- *Hard purge* removes the rows, by REST on demand or by a daily worker 30
  days after the soft delete (`loomem-core/src/scheduler.rs:760-800`).

Decay lowers a score and marks a chunk `dormant` below a threshold. A
feedback tally (`alpha`, `beta`, `harmful_count`) is written by
`memory_feedback` and, by the module's own account, not read by retrieval
(`loomem-core/src/feedback/mod.rs:1-5`).

Nothing holds a memory as doubted. Every live chunk is acted on, and its tier
and provenance role only scale its score
(`loomem-core/src/hybrid_search.rs:668-683`).

```mermaid
%% caption: Every writer lands a live chunk; a supersede asks the trust rank first; delete leaves a soft tombstone that a restatement walks past
flowchart TD
  subgraph writers ["Writers"]
    direction TB
    ms["memory_store<br/>one fact, trust a2"]
    mi["memory_ingest<br/>source + LLM facts, a2"]
    rest["REST /v1/store<br/>no source means a1"]
    ms ~~~ mi ~~~ rest
  end
  writers --> live["Live chunk<br/>is_latest, no deleted_at"]
  live --> sup{"Supersede request:<br/>supersedes arg, REST<br/>judge or dream"}
  sup --> rank{"New trust rank<br/>below the old?"}
  rank -->|"yes"| both["Both stay live;<br/>trust_guard_blocked<br/>in audit chain"]
  rank -->|"no"| old["Old: is_latest false<br/>hidden from search,<br/>kept in memory_history"]
  live --> del["memory_delete:<br/>deleted_at set,<br/>index, vector, graph<br/>entries removed"]
  del --> purge["Hard purge:<br/>REST on demand or<br/>daily after 30 days"]
  del ~~~ again
  again["Same value stored<br/>again: dedup and<br/>candidates skip the<br/>deleted row"]
  again -->|"admitted as new"| live
```

## 3. Architecture

Four crates. `loomem-core` holds the domain and storage, `loomem-server` the
axum HTTP and MCP server, `loomem-cli` a stdio bridge and operations, and
`loomem-migrate` probes and migrations. A React SPA in `loomem-dashboard/` is
embedded into the server at build time. A `hosted` module and a
`hosted-engine` feature in `loomem-server/src/hosted/` serve a hosted
deployment; this report did not read them.

Everything lives in one RocksDB instance: chunks under `chunk:L0:` and
`chunk:L1:`, embeddings in a column family, entities, relations and graph
nodes, feedback events, the admin audit chain under `audit:` and an access
log under `access:` (`loomem-core/src/storage.rs:1562-1677`). Tantivy holds
the BM25 index. A write-ahead intent log in `wal/` replays pending stores and
deletes after a crash, and its archives are removed once committed or after
seven days (`loomem-core/src/intent_log.rs:16-43`).

### Deployment and ergonomics

Nothing else has to run. The default embedder is a local ONNX
`multilingual-e5-small`, about 113 MB, fetched by a separate script, and the
server refuses to start without it. The LLM steps (extraction, contradiction
judge, consolidation, dream) need an OpenAI-compatible key, or
`LOOMEM_ALLOW_KEYLESS=1`, under which `memory_ingest` stores nothing and
`memory_store` and search still work. Install is a `curl | sh` of prebuilt
binaries or a cargo build that compiles RocksDB. Auth is off on loopback by
default. The store is binary RocksDB, not human-readable; repair goes through
`loomem-migrate` and the dashboard.

## 4. Essential Implementation Paths

- **MCP dispatch.** `dispatch_tool` resolves the stream from the call's
  argument or the caller's default, gates writes, deletes and dreams by role
  on shared streams, rate-limits, then routes
  (`loomem-server/src/mcp/dispatcher.rs:132-223`).
- **Store.** `tool_store_inner` builds the chunk and routes `valid_from`
  through an LLM date probe only when `LOOMEM_EVENT_DATE_EXTRACTION` is set,
  else the write time (`:351-411`, `loomem-core/src/event_date.rs:34-50`).
  With `supersedes`, `plan_supersede` checks the target is the live head in
  this stream and decides the guard; the new chunk is persisted; then
  `commit_supersede` re-reads the head and flips it under a process-wide lock
  (`loomem-server/src/mcp/dispatcher.rs:630-720`).
- **Ingest.** `tool_ingest` sanitises to a fixpoint, stores the source,
  cuts byte-ranged fragments, calls the extractor, and persists each fact
  (`loomem-server/src/mcp/dispatcher/ingest.rs:95-113`, `:185-285`). It
  blocks on the LLM call. MCP ingest runs no contradiction check at write.
- **REST store.** `persist_chunk` sanitises and redacts PII, persists to
  RocksDB and Tantivy together, publishes graph labels, enqueues embedding
  and entity extraction, appends a line to a per-day JSONL, and counts toward
  the auto-dream trigger (`loomem-server/src/handlers/ingest.rs:38-230`). The
  handler runs `find_candidates` and an LLM `classify_relation` on up to five
  neighbours and supersedes on `updates` (`:555-620`).
- **Search.** `search_handler` resolves streams, checks the cache, tries a
  tier-1 lookup, runs BM25, the rare-term lane and vector retrieval, scores
  and ranks; `filter_with_trace` then drops soft-deleted rows and calls
  `filter_candidates` before rerank and top-k
  (`loomem-server/src/handlers/search.rs:583-788`,
  `loomem-server/src/handlers/search/evidence.rs:10-33`).
- **Filters.** `event_date::apply` runs the validity filter when `valid_at`
  is set and the superseded filter unless `include_superseded`
  (`loomem-server/src/handlers/search/event_date.rs:67-97`). The final stream
  guard is fail-closed (`loomem-server/src/handlers/search.rs:2399-2411`).
- **Context.** `context_pack_handler` builds profile, search and recent
  sections under a token budget; the recent section admits only live,
  non-dormant, non-fragment chunks of the validated stream
  (`loomem-server/src/handlers/context.rs:42-60`).
- **Dream.** `dream_run` groups live, non-dream chunks by subject, asks the
  model for a merged fact and a contradiction list, persists the merge as a
  new level-1 chunk at derived trust, and retires each listed contradiction
  through the guard (`loomem-core/src/dream.rs:116-138`, `:175-186`,
  `:652-718`; `loomem-core/src/dream_security.rs:7-48`).
- **Delete and purge.** `delete_memory_fully` and `hard_delete_memory_fully`;
  the purge appends a `memory_purge` audit event
  (`loomem-server/src/handlers/purge.rs:260-315`).

## 5. Memory Data Model

```text
Chunk (RocksDB, key chunk:L{level}:{id}, optional encrypted payload)
  id, content, stream, level 0|1, score, timestamp, updated_at
  consolidated, dormant, in_progress, persistent, importance, access_count
  is_latest, superseded_by, supersedes_id, root_memory_id, version
  valid_from, valid_until, deleted_at
  trust_level a1|a2|b, provenance_role Claim|Evidence|Cue, source, created_by
  extraction_meta {fact_type, subject, event_date, confidence, original_content, attributed_to, ...}
  alpha, beta, harmful_count, n_ratings, last_rated_at
  fragment {byte range in a source}, extra {unknown fields kept on rewrite}
```

The `extra` map keeps fields a newer binary wrote through a
read-modify-write by an older one (`loomem-core/src/storage.rs:239-249`). An
ingest source and its facts carry a `_loomem_ingest` marker, and deleting the
source tombstones its same-stream descendant closure in one batch
(`loomem-core/src/storage/ingest_lineage.rs:8-40`, `:235-273`). The stream is
the only scope key on a chunk; `ingester_user_id` is recorded and not
filtered on.

## 6. Retrieval Mechanics

Retrieval is tool-mediated: `memory_search` and `memory_context`, with the
MCP instructions telling the model when to call them. BM25 comes from
Tantivy; vectors are a brute-force cosine scan over every stored embedding
(`loomem-core/src/vector_search.rs:30-40`), so latency grows with the store.
Fusion weights vector 0.6 and BM25 0.4. The fused score is multiplied by
decay with a match-strength relief, by trust and provenance, and by an
attribution factor that is neutral under the default config
(`loomem-core/src/hybrid_search.rs:653-712`). The cross-encoder reranker and
multi-query decomposition are off by default.

`time_filter` cuts on the record date and `valid_at` on the validity window,
and the tool description says which is which. `include_superseded` reopens
history. A `top_k` and `max_context_tokens` bound the response.

## 7. Write Mechanics

`memory_store` blocks only on persistence unless the date probe is on. The
chunk is BM25-searchable as soon as the persist returns; its vector lands
when the embedding queue flushes. `memory_ingest` blocks on one extraction
call per transcript chunk, up to 20 facts each by default.

Background passes: L0 consolidation every five minutes over chunks at least
60 seconds old, hourly decay, a dream pass after 50 new chunks on a private
stream or daily over all active streams, capped at $0.10 per stream per run
(`config.toml:106-128`, `:463-475`). None rewrites the whole store at once;
the decay worker scans every chunk hourly.

**A deleted value stored again is admitted.** `dedup_check` and
`find_candidates` skip soft-deleted rows, and a committed test asserts that
a new store matching a deleted chunk returns `New`
(`loomem-core/tests/contradiction_tombstone_filter.rs:141-171`). The test
guards against losing a write to a tombstone, which is its stated purpose. It
also means nothing remembers that a value was removed. `dedup_check` and
`detect_contradiction` themselves have no caller outside that test; the
production paths use `find_candidates` and `classify_relation`.

### Operational cost

Per turn, the model decides whether to search. `memory_context` defaults to
a 4,000-token budget. Extraction, the contradiction judge, consolidation and
dream each make LLM calls with their own timeouts.

## 8. Agent Integration

Fifteen tools, defined in `loomem-server/src/mcp/tools.rs`: store, search,
context, profile, status, stats, reflect, ingest, dream, history, graph,
namespaces, delete, associate and feedback. The agent holds every verb that
changes memory, including `memory_delete` and `memory_dream`. On a private
stream nothing gates them; on a shared stream delete and dream need Admin
(`loomem-server/src/mcp/dispatcher.rs:132-168`). The handshake instructions
ask the model not to dream on its own and to tell the user when it stores or
deletes; that is a request, not a gate.

Claude Code connects over HTTP; the desktop app uses `loomem-cli mcp-stdio`.
Remote clients use OAuth dynamic client registration
(`loomem-server/src/oauth.rs`).

## 9. Reliability, Safety, and Trust

**The trust guard binds supersession, not belief.** An MCP write cannot
claim `a1` by default, so an agent cannot replace a fact the user wrote over
REST, and a dream merge is capped at `a2` or below by its weakest source
(`loomem-core/src/derived_safety.rs:7-17`). A blocked attempt appends
`trust_guard_blocked` to the stream's audit chain
(`loomem-core/src/contradiction.rs:351-376`). On read the tier multiplies
the score by 1.00, 0.92 or 0.80; a `b` chunk from a web import is retrieved
and injected like any other.

**`trust_state` is withheld for that reason.** The tier is a discrete field
with three values and it gates a write. No read excludes a row on it. A grep
of the search handlers and the context builder finds `trust_level` only in
test fixtures (Recorded searches).

**`bitemporal` is withheld: the window ends in record time.** `valid_from`
comes from an event date that `memory_ingest`'s extractor resolves
(`loomem-server/src/mcp/dispatcher/ingest.rs:356`), which is a valid-time
start. Both writers of `valid_until` stamp the system's own clock: the dream
pass sets it to `now_secs()` when it retires a contradicted fact
(`loomem-core/src/dream_security.rs:33`), and consolidation sets it to the
newest source's write time (`loomem-core/src/consolidation.rs:688-689`).
The end of a fact's validity is therefore when the system expired it, and
`valid_at` cannot tell the two apart.

**The audit covers two memory events.** `audit::append` is called from the
purge handler and the trust guard and nowhere else in production code, though
the module header lists user-administration actions it no longer receives
(`loomem-core/src/audit.rs:1-15`). Each event hashes its predecessor and
`verify_chain` reports gaps (`:124-145`, `:175`). Stores are appended to a
per-day JSONL under `data/audit` (`loomem-server/src/handlers/ingest.rs:190-221`).
Soft delete, supersession, dream merges and decay write no event.
`audit_log` is withheld: the record that would answer why a fact is believed
does not hold supersessions.

**The stream boundary is checked on each surface.** Search validates
requested streams and re-checks every result's stream fail-closed; context,
delete and the supersede plan each compare `chunk.stream` to the resolved
stream. The search cache key includes the stream list
(`loomem-server/src/handlers/search/cache_policy.rs:27-61`). The recent
section of `memory_context` once leaked across streams and returned
soft-deleted chunks; its regression tests name the incident
(`loomem-server/src/handlers/context.rs:257-275`).

**Local trust is the boundary.** With no token on loopback, any local
process reaches REST, where a write without a source is `a1`, and where
purge is open. `SECURITY.md` scopes the product to a private instance.

Field-level encryption, PII redaction on every persisted field including
`original_content`, and injection detection at ingest are present; this
report did not test them.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific. `forgetting_eval.rs` drives a JSON fixture
through supersede, purge and retention-release cases. Its purge cases probe
seven surfaces for residue, and it asserts zero orphans and no failing case
(`loomem-core/tests/forgetting_eval.rs:381-480`, `:583-662`). Its Tantivy
probe asserts the purged marker is absent from a search without first
asserting it was findable, so that probe alone would pass on an empty index.

The negative retrieval cases that carry the mark are populated.
`memory_context_recent_does_not_leak_across_streams` seeds five chunks in each
of two streams, requires a non-empty recent section, and fails on any
`stream_B` id (`loomem-server/src/handlers/context.rs:560-603`).
`search_returns_only_latest_by_default` requires exactly the successor from
a superseded pair (`loomem-server/src/handlers/search.rs:3297-3316`). It
calls the filter on a hand-built result list rather than through the
handler. The validity filter has its own cases at `:3318-3384`.

CI runs `cargo test --workspace --lib --bins`, which leaves the
`loomem-core/tests/` integration files, including `forgetting_eval.rs`, to
local runs, per `CLAUDE.md`. I ran none of it.

**LongMemEval.** `docs/benchmarks.md` reports 427 correct answers on the 500-question LongMemEval-S
cleaned, run on 29 October 2026, with Kimi `k3-256k` as reader and judge,
local embeddings and 60 records per question. The per-type rows in
`docs/benchmarks/longmemeval-2026-10-29-summary.json` sum to 427 and 500. The
page states that the set had been used during development and that the judge
parsing is stricter than upstream. The run's traces and engine binary are
outside the repository; the harness commit it records, `e3ae528`, is in this
history and its settings record a dirty tree. The committed
`bench/longmemeval/reports/context-packing-2026-11-29/` replays the packer on
stored contexts and reports labelled-turn coverage, not accuracy. No paper is
cited.

## 11. For Your Own Build

### Steal

- **Rank the writer, and refuse a supersede that goes down the ranks.** Clamp
  agent writes below user-direct by default, cap derived records at their
  weakest source, and audit the refusal.
- **Re-check scope at the last filter, fail-closed.** One `retain` before
  top-k that drops any result whose row is missing or out of scope catches
  the lane that forgot its predicate.
- **Flip the old version after the new one is durable,** under a lock, and
  re-read the head before the flip, so a failed write never strands a chain
  with no current version.
- **Probe every surface after a purge.** Row, vector, entity keys, graph
  reverse index and the lexical index, each counted separately.

### Avoid

- **A trust tier that only scales a score.** If `b` material should not be
  acted on, a filter has to say so; a 0.80 multiplier does not.
- **A dedup that ignores deleted rows with nothing else remembering them.**
  Keep a value-keyed record of what was removed, or a deleted fact returns
  on the next ingest.
- **Writing a validity end from record time.** Consolidation sets a summary's
  `valid_until` to its newest source's write time
  (`loomem-core/src/consolidation.rs:688-689`), so a `valid_at` after that
  instant drops a summary that may still be true.

### Fit

This suits one person running a local server for several MCP clients who
wants extraction, versioning and a tuned retrieval stack without a database
to operate. It assumes an OpenAI-compatible key for most of what makes it
more than a store, and a store small enough for a brute-force vector scan.
Anyone who needs a memory withheld for being doubted, or a record of every
correction, needs a different design. Teams are out of scope by the project's
own rule.

## 12. Open Questions

- Will the feedback tally, `harmful_count` in particular, reach retrieval,
  and as a filter or a multiplier?
- Should supersession through `memory_store` close `valid_until`, as the
  dream pass does?
- Is `detect_contradiction` meant to return to a write path, or to be
  removed?
- Which deployment uses the `hosted-engine` feature, and does it keep the
  single-user assumption?

## Appendix: File Index

- **Storage and schema:** `loomem-core/src/storage.rs` (`Chunk`,
  `derive_trust_level`, `append_audit`, `find_expired_soft_deleted`),
  `loomem-core/src/storage/lifecycle.rs`, `storage/ingest_lineage.rs`,
  `storage/provenance_role.rs`.
- **Write path:** `loomem-server/src/mcp/dispatcher.rs` (`tool_store_inner`,
  `plan_supersede`, `commit_supersede`, `mcp_write_trust_level`),
  `mcp/dispatcher/ingest.rs`, `loomem-server/src/handlers/ingest.rs`,
  `loomem-core/src/memory_extractor.rs`.
- **Correction:** `loomem-core/src/contradiction.rs`, `dream.rs`,
  `dream_security.rs`, `derived_safety.rs`, `consolidation.rs`,
  `loomem-server/src/handlers/delete.rs`, `handlers/purge.rs`.
- **Retrieval:** `loomem-server/src/handlers/search.rs`,
  `handlers/search/{request_scope,event_date,evidence,cache_policy}.rs`,
  `loomem-core/src/hybrid_search.rs`, `vector_search.rs`,
  `loomem-server/src/handlers/context.rs`.
- **Audit and logs:** `loomem-core/src/audit.rs`, `intent_log.rs`,
  `event_log.rs`, `feedback/`.
- **Tests and evals:** `loomem-core/tests/forgetting_eval.rs`,
  `tests/contradiction_tombstone_filter.rs`, `tests/trust_guard_integration.rs`,
  `docs/benchmarks.md`, `bench/longmemeval/`.
- **Not read:** `loomem-server/src/hosted/`, `oauth.rs`, the ambient and
  associator modules, the dashboard beyond its file list, and most of the
  Python harness.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'detect_contradiction\(|dedup_check\(' -- '*.rs' | grep -v -E '/tests/|_tests|tests\.rs'` — only the two definitions, `contradiction.rs:605` and `:683`; control: without the filter, `loomem-core/tests/contradiction_tombstone_filter.rs:149` and `:186` match.
- `git grep -n -E 'trust_level' -- 'loomem-server/src/handlers/search.rs' 'loomem-server/src/handlers/search/*.rs' 'loomem-server/src/handlers/context.rs' | grep -v -E 'trust_level: (None|Some)'` — four test-fixture assignments only; control: `git grep -c 'trust_provenance_multiplier' -- loomem-core/src` matches 12 in `hybrid_search.rs`.
- `git grep -n -E 'AuditEvent::(new|system)\(' -- '*.rs' | grep -v -E '_tests|tests\.rs|/tests/|audit\.rs'` — `contradiction.rs:369` and `purge.rs:292` only.
- `git grep -n -i -E 'approve|approval|pending_review|needs_review' -- '*.rs' '*.jsx' '*.js' | grep -v -E 'node_modules|_tests|tests\.rs'` — a doc comment, a role-parsing comment and two test strings; no review state.
- `git grep -n -i -E 'blocklist|denylist|deny_list|block_list|rejected_value|negative_fact|never_store' -- '*.rs'` — no match; control `git grep -c -i 'tombstone' -- loomem-core/src/contradiction.rs` matches 8, all about soft-deleted rows.
- `git grep -n -E 'harmful_count|chunk\.alpha' -- '*.rs' | grep -v -E '_tests|tests\.rs|/tests/|harmful_count: 0|alpha: 1\.0'` — the feedback writer and the field declaration only.
- `git grep -n -E 'filter_bitemporal|filter_superseded'` — definitions, tests, and the live caller `loomem-server/src/handlers/search/event_date.rs:85`, `:95`.

## History

**2026-12-15** — [`a24fb5efd70f03d3467accc7e2af6781cc1e09ba`](https://github.com/vvooki-sys/loomem/commit/a24fb5efd70f03d3467accc7e2af6781cc1e09ba) — first report, at a24fb5e (a commit adding a per-provider timeout floor for background LLM calls, dated 8 December 2026, 28 commits past v0.6.0). Two marks: `scope_enforced`, `negative_eval`; `trust_state`, `audit_log` and `bitemporal` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, no build-time execution, no file inside the cooldown, and one unpinned surface, the dashboard's `package.json`. Read with `git grep` and `sed`; nothing installed, built or run.
