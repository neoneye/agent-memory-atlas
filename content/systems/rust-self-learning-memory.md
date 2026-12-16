---
title: "Rust Self-Learning Memory"
eyebrow: "Episodic task memory with rule-based pattern extraction"
description: "A Rust episodic memory for coding agents that scores completed task episodes, extracts tool-sequence patterns without a model, and serves them over MCP and CLI."
root: ../..
page_kind: system
source_name: "d-o-hub/rust-self-learning-memory"
source_url: https://github.com/d-o-hub/rust-self-learning-memory
archive_name: "d-o-hub--rust-self-learning-memory"
revision: e29fafb0764e72b8c9b6656a993dadbaffca7516
revision_url: https://github.com/d-o-hub/rust-self-learning-memory/commit/e29fafb0764e72b8c9b6656a993dadbaffca7516
analyzed_at: 2026-12-16
licence: "MIT"
size: "179,362 lines of Rust in the five product crates outside test files; do-memory-core's src is 78,776 of them"
activity: "2,163 commits on main by 11 contributors counting bot and anonymous authors, 5 November 2025 – 15 December 2026"
tests: "5,238 Rust test functions, 160 of them marked ignore"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "a capacity-evicted episode must not be returned by the read path while the episode that displaced it is | memory-core/tests/s13_s14_lock_free_durable_eviction.rs:91-150 | `s14_capacity_eviction_deletes_from_backends` sets `max_episodes: Some(1)`, completes two episodes through `SelfLearningMemory::complete_episode`, asserts both backends recorded a delete of the first, then asserts `get_episode(ep1)` errors and `get_episode(ep2)` succeeds (lines 143-144). The exclusion is asserted beside a positive control on the same read, over the shipped eviction path in `completion.rs` | a lookup by id rather than a ranked query, and the mock backends return `None` for every `get_episode`, so both halves are served from the in-memory map. `find_similar_episodes_returns_only_current_scope` (`embeddings/storage_adapter_tests.rs:393-424`) asserts the semantic search returns the same-scope vector and not the other provider's; `test_reconcile_drops_vectors_for_new_provider` (`semantic_retriever_identity.rs:318-350`) and `test_domain_filtering` (`spatiotemporal/retriever/tests.rs:47-68`) assert exclusions on retrieval tiers. The cleanest query-level case, `test_mcp_tag_based_episode_filtering` in `tests/e2e/mcp_tag_chain.rs:412-468`, never runs. No case deletes an episode and then queries retrieval"
stack_storage: "sqlite, kv"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "An Episode: task description, TaskContext of domain, language, framework and tags, execution steps, outcome, reward, reflection and salient features. Beside it, rule-extracted Patterns in four variants, Heuristics, and template-built Playbooks"
  storage: "libSQL (Turso) as a local file or a remote database for durability, a redb embedded key-value cache, and an in-process map every read passes through; optional embeddings stored under a provider-identity scope"
  retrieval: "retrieve_relevant_context over completed episodes in the in-process map, backfilled from storage: an ANN hybrid or semantic tier when embeddings are on, otherwise a hierarchical tier that hard-filters by domain, otherwise keyword OR-matching. The MCP query_memory tool then keeps only episodes containing the literal query string"
  write: "Explicit lifecycle through MCP, CLI or the library: start_episode persists an in-progress row, log_step buffers steps, complete_episode runs a quality gate, scores reward and reflection, stores, embeds and extracts patterns. No model call anywhere on the write path"
  update_delete: "update_episode rewrites the description and merges metadata; delete_episode removes the episode from every storage tier and fails as PartialDeletion until all agree, but leaves embeddings, derived patterns and cached results; retention cleanup and capacity eviction also delete embeddings; pattern decay deletes patterns with their embeddings; archive sets a metadata key that only listings read. No tombstone"
  scoping: "None by principal. domain is a caller-supplied topic label, hard-filtered on the hierarchical tier only; one database per deployment"
  integration: "An MCP server over stdio whose dispatcher names 49 tools, including create, complete, update, delete and cleanup episode, query_memory and pattern search; a CLI; the do-memory-core Rust library. Nothing is injected automatically"
  background: "Optional async pattern-extraction workers and a bounded durable write queue for Turso; a query cache with a 60-second TTL; retention cleanup on request; no consolidation pass over the store"
  trust: "None. Episodes carry numeric reward and quality scores, patterns a success rate and effectiveness score used for ranking; a quality gate refuses storage below a threshold"
  strengths: "Deterministic write path with no model; an episode store failure is an error rather than a warning, and so is a delete any tier refused; cache keys, the ANN index and stored vectors carry the embedding provider identity; eviction deletes embeddings and records per-backend outcomes for reconciliation"
  risks: "The shipped MCP server's quality threshold of 0.7 is above the most a fresh episode can score, because reflection and patterns are scored before they exist; explicit delete leaves embeddings, derived patterns and cached results; MCP audit lines default to stdout, the JSON-RPC stream; two e2e test targets run zero tests"
---

## 1. Executive Summary

Rust Self-Learning Memory is a Rust workspace — a core library, two storage
crates, an MCP server and a CLI — that records a coding agent's work as
*episodes*. An episode is a task, its context, the tool steps taken and an
outcome. Completing one scores it, writes a rule-based reflection, and extracts
reusable *patterns*: tool sequences, decision points, error recoveries and
context rules. Later tasks retrieve similar episodes, patterns and generated
playbooks.

What is notable is that no step calls a language model. Reward, reflection,
salient-feature extraction, summaries, patterns and playbooks are all
deterministic, so capture cannot fail on a provider outage. Around that core
sits careful plumbing: the episode store hard-errors instead of warning, a
delete one tier refused is reported rather than half-applied, and cache keys,
the ANN index and stored vectors carry the embedding provider's identity.

What is weak is the lifecycle at its two ends. The shipped MCP server runs with
a quality threshold its own gate cannot be passed at, because two of the five
scored features are computed after the gate. Explicit deletion removes the
episode and leaves its embeddings, derived patterns and cached results.

**Licence.** The `LICENSE` file grants MIT under the copyright line *"Copyright
(c) 2019 Zachary Rice"*, a holder who appears nowhere else in the project, while
`Cargo.toml` declares `license = "MIT"` with `authors = ["Self-Learning Memory
Contributors"]`. The grant is MIT either way; the notice that MIT requires
copies to carry names someone other than the authors.

The README's headline retrieval feature, a four-tier *"CSM Cascading
Retrieval"* over BM25, hyperdimensional vectors, a concept graph and API
embeddings, is a library type (`memory-core/src/retrieval/cascade/`) that the
retrieval benchmark and the CLI's `eval benchmark` construct. The retrieval an
agent receives through MCP or the library is a different function (section 6).

One mark, `negative_eval`, on a test asserting that a capacity-evicted episode
is not returned while the survivor is. Section 9 names the six withheld.

## 2. Mental Model

A memory is an episode, and it becomes retrievable only by completing. Nothing
is extracted from conversation: the agent, or code driving it, calls
`start_episode`, logs steps, and calls `complete_episode` with a verdict. The
derived records — patterns, heuristics, summaries, playbooks — are computed from
completed episodes and stand for *"this worked before"*.

**States.** `start_episode` writes an in-progress episode to both backends and
the in-process map (`memory-core/src/memory/episode.rs:91-107`). Retrieval takes
only `is_complete()` episodes (`memory/retrieval/execution.rs:141-145`). So an
episode has two states, in progress and complete, and the first is withheld from
the map-backed tiers. That is a lifecycle filter rather than a belief status: an
in-progress episode is unfinished, not doubted.

**The gate between them.** `complete_episode` computes a quality score before
anything else and refuses to store the episode below `quality_threshold`
(`completion.rs:159-184`). A refused episode keeps its in-progress row in storage
and in the map, since the completed copy was a local clone that is dropped. The
score is a weighted sum of five features, and two of them read fields the same
function fills only afterwards (section 7).

**Outcome is not truth.** A `Failure` outcome is stored and retrieved like a
success; reward and success rate rank it lower. Patterns carry `success_rate` and
an `effectiveness` score that move with use and feedback, and both are ranking
inputs (`patterns/types.rs:155-197`). Nothing marks a pattern as wrong, and
nothing stops one being re-extracted.

**How a memory stops being one.** Delete removes the episode from every storage
tier. Capacity eviction and retention cleanup also remove its embeddings. Archive
sets a metadata key that only the list filter reads. A pattern leaves when
`pattern decay` deletes it for low effectiveness, which takes its embedding and
episode links with it (section 7).

```mermaid
%% caption: how an episode becomes retrievable in rust-self-learning-memory, where the shipped MCP configuration stops it, and the three ways it leaves
flowchart TD
    S["start_episode:<br/>in-progress row in redb, Turso<br/>and the in-process map"] --> L["log_step:<br/>buffered, flushed in batches"]
    L --> C["complete_episode"]
    C --> Q{"quality score >= threshold?<br/>scored before reflection<br/>and patterns exist"}
    Q -- "no: MCP default 0.7,<br/>fresh-episode maximum 0.64" --> R["ValidationFailed;<br/>row stays in_progress,<br/>never retrieved"]
    Q -- "yes: CLI sets 0.0" --> W["reward, reflection, summary;<br/>store to redb and Turso,<br/>hard error on failure"]
    W --> E["embed if a provider is live;<br/>patterns and heuristics extracted,<br/>store failures only warn"]
    E --> RET["retrieve_relevant_context:<br/>completed episodes only"]
    RET --> MCPQ["MCP query_memory keeps only<br/>episodes containing the<br/>literal query string"]
    E --> EV{"capacity reached?"}
    EV -- "yes" --> EVD["evict: rows and embeddings<br/>deleted, outcome journalled<br/>in process"]
    RET --> DEL["delete_episode:<br/>every tier must agree;<br/>embeddings, patterns and<br/>cached results stay"]
    RET --> CL["cleanup_episodes:<br/>policy picks episodes;<br/>delete plus embeddings"]
```

## 3. Architecture

Nine workspace members (`Cargo.toml`). The memory is in `do-memory-core`
(`memory-core/`); `do-memory-storage-turso` wraps libSQL; `do-memory-storage-redb`
is an embedded key-value cache; `do-memory-mcp` is the JSON-RPC server;
`do-memory-cli` is the command line. `SelfLearningMemory` holds an in-process
`episodes_fallback` map, an optional cache backend and an optional durable
backend, and every read goes through the map first (`memory/episode_read.rs:33-81`).
A tier that fails a read keeps the lookup undecided, so an outage is returned as
the backend's error rather than as `NotFound`.

**Storage selection in the MCP server.** An explicit `MEMORY_STORAGE_MODE` of
`local` or `remote` is binding and fails startup if that backend cannot open
(`memory-mcp/src/bin/server_impl/storage.rs:30-61`). Without it, the server tries
a local Turso file, remote Turso plus redb, redb alone, and finally in-memory
storage, with only a `warn!` for the last (`storage.rs:63-89`). An unset mode and
an unwritable database path therefore serve a memory that vanishes at exit. Every
path builds `MemoryConfig::default()` (`storage.rs:125`, `:183`, `:261`; the
in-memory paths through `SelfLearningMemory::new()`).

**Durable writes** are synchronous by default. `MemoryConfig::durable_write_queue`
moves the Turso write behind a bounded queue, and backpressure is an error
(`completion.rs:342-378`; `durable_write_queue.rs:446-453`). Pattern extraction
is synchronous unless an async worker pool is enabled (`completion.rs:436-458`).

**Schema.** Turso tables `episodes` and `episode_revisions`
(`memory-storage-turso/src/schema/episodes.rs`), `patterns`, `heuristics`,
per-dimension `embeddings_*`, `episode_summaries`, `episode_tags`,
`episode_relationships`, `episode_pattern_relationships`, `procedural_memory` and
two recommendation tables (`schema/mod.rs`). Several declare `ON DELETE CASCADE`,
and nothing in the tree issues `PRAGMA foreign_keys`, which SQLite leaves off by
default. Whether libSQL enforces those clauses on a connection that never enables
them was not checked.

**Embeddings** are off by default (`enable_embeddings: false`, `types/config.rs:229`).
Providers are OpenAI, Mistral and local ONNX, each behind a Cargo feature.
Configured vectors are stored through `EmbeddingStorageAdapter`, which prefixes
every key with the provider identity and a configuration revision
(`embeddings/storage_adapter.rs:1-30`).

**Authorization.** OAuth is off unless `MCP_OAUTH_ENABLED` is set; when on, every
protected method needs a verified token before dispatch, and the rate-limit
bucket follows the token subject (`server_impl/auth.rs:1-13`;
`jsonrpc.rs:270-280`). It decides who may call, not which episodes they see.

### Deployment and ergonomics

One binary for the MCP server and one for the CLI, from release archives or a
`cargo build`; the default store is a local libSQL file and needs no account or
key. Remote Turso needs `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN`. Episodes are
JSON columns in SQLite, readable and repairable with any SQLite client. redb is
binary postcard and is not.

## 4. Essential Implementation Paths

**Start and log.** `start_episode` (`memory/episode.rs:62`) validates, stores to
cache and Turso with warnings on failure, and inserts into the map (`:91-107`).
`log_step` buffers into `step_buffers`, flushed at 50 steps or 5,000 ms by
default (`memory/step_buffer/config.rs:46-54`).

**Complete.** `complete_episode` (`memory/completion.rs:100-104`) calls
`complete_episode_checked` (`:121-487`): flush steps, clone the episode,
`complete()` it, run the quality gate (`:159-184`), extract salient features,
compute reward and reflection (`:186-218`), summarise (`:229-251`), evict for
capacity (`:257-337`). It then stores to both backends with a hard error on
either failure (`:349-378`), persists the summary, indexes spatiotemporally (`:388-403`),
embeds and upserts the ANN index (`:411`), invalidates the whole query cache
(`:416-425`), and extracts patterns (`:436-458`). It returns a receipt saying
whether the durable write committed or is queued.

**Extract.** `extract_patterns_sync` (`memory/learning.rs:13-127`) runs the rule
extractors, stores each pattern and heuristic to both backends with warnings on
failure, and re-persists the episode with the new ids.

**Retrieve episodes.** `retrieve_relevant_context` (`memory/retrieval/context.rs:86`)
delegates to `retrieve_relevant_context_with_execution`
(`memory/retrieval/execution.rs:29`), which checks the query cache (`:41-84`),
backfills the map from redb and Turso when fewer than `limit` completed episodes
are in memory (`:88-130`), then tries four tiers in order: hybrid ANN (`:167-190`),
semantic (`:195-220`), hierarchical (`:226-278`), legacy keyword (`:280-346`).
MMR diversity follows on the hierarchical tier (`:351-418`).

**Retrieve patterns.** `retrieve_relevant_patterns` (`memory/retrieval/patterns.rs:26-73`)
loads every pattern from storage, ranks, deduplicates and truncates, and records
the retrieval on the in-memory copy.

**MCP query.** `query_memory_with_options` (`memory-mcp/src/server/tools/core.rs:146`)
builds a `TaskContext` from `domain` and `task_type`, calls
`retrieve_relevant_context`, then filters the result to episodes whose
description, step action, parameters or result contain the lowercased query
string (`:209-244`).

**Delete.** `delete_episode` (`memory/episode_deletion.rs:63-141`) probes the map
and every distinct tier, deletes from each, and returns `PartialDeletion` naming
the tiers that failed; the in-memory copy is dropped only after every tier agreed
(`:101-137`). The MCP tool requires `confirm: true` in its arguments
(`memory-mcp/src/server/tools/episode_get.rs:107-117`).

**Clean up.** `cleanup_episodes` (`memory/management.rs:338-373`) plans deletions
from an `EpisodeRetentionPolicy` — age, reward, unreferenced, failed-only or
combined — and for each one calls `delete_episode`, then deletes its embedding
from both backends and removes it from the spatiotemporal index. The MCP tool
defaults to `dry_run: true` and requires `confirm: true` for a live run
(`episode_get.rs:140-260`).

**Evict.** `delete_evicted_from_backends` (`memory/eviction.rs:72`) deletes the
episode and its embedding from each backend (`:84-109`) and returns per-backend
failures that `completion.rs:293-318` records in `OperationJournal`.

**Tools.** The dispatcher at `memory-mcp/src/bin/server_impl/handlers/call_tool.rs:70-173`
names 49 tools; `batch_execute.rs` repeats the table for batched calls.

## 5. Memory Data Model

| Record | Fields that matter | Where |
| --- | --- | --- |
| Episode | `episode_id`, `task_type`, `task_description`, `context` (domain, language, framework, complexity, tags), `start_time`, `end_time`, `steps`, `outcome`, `reward`, `reflection`, `patterns`, `heuristics`, `applied_patterns`, `salient_features`, `metadata`, `tags`, `checkpoints` | `episode/structs/mod.rs:130-168` |
| episodes row | the above as JSON columns plus `domain`, `language`, `created_at`, `archived_at` | `schema/episodes.rs:7-26` |
| episode_revisions row | `episode_id`, `modified_at_ms`, rewritten on every episode write as the sync watermark | `schema/episodes.rs:40-44` |
| Pattern | `ToolSequence`, `DecisionPoint`, `ErrorRecovery`, `ContextPattern`, each with `context`, a success rate or outcome stats, and `effectiveness` | `patterns/types.rs:155-197` |
| patterns row | `pattern_data` JSON, `success_rate`, `context_domain`, `occurrence_count`, `created_at`, `updated_at` | `schema/mod.rs:8-20` |
| heuristics row | `condition_text`, `action_text`, `confidence`, `evidence` | `schema/mod.rs:24-33` |

**Provenance** is the link from pattern to episode: `ContextPattern.evidence`
holds episode ids, and `episode_pattern_relationships` is a join table. No record
names who wrote it; the MCP audit takes a `client_id` from the tool arguments,
defaulting to `"anonymous"` (`memory-mcp/src/bin/server_impl/tools/mod.rs:61-66`).

**Time.** `start_time` and `end_time` are when the task ran; `created_at` is when
the row was written, and `episode_revisions.modified_at_ms` when it last changed.
There is no validity interval on any derived record, and `archived_at` is set
only by `archive_episode`, which neither the MCP server nor the CLI calls.

**Scope.** No user, agent, project or tenant key exists on any record. `domain` is
a free-text topic the caller supplies at `start_episode`.

## 6. Retrieval Mechanics

**Which tier answers depends on configuration, and each filters differently.**
The shipped defaults are `retrieval_mode: Keyword`, embeddings off and
spatiotemporal indexing on (`types/config.rs:226-261`), so the hybrid and
semantic tiers return `None` and the hierarchical tier answers.
`filter_by_domain` keeps only episodes whose `domain` equals the query's
(`spatiotemporal/retriever/scoring.rs:18-31`). The legacy tier, reached when the
hierarchical one fails, treats a domain match as one of five OR conditions
beside language, framework, tags and a four-letter word in the description
(`memory/retrieval/scoring.rs:12-45`). The semantic tier embeds the query and
searches by similarity with no domain predicate
(`embeddings/semantic_service.rs:437-454`); the adapter resolves each hit through
the primary store's `get_episode` and skips ids it cannot find
(`storage_adapter.rs:294-321`).

**What the MCP tool returns is narrower again.** After ranking, `query_memory`
keeps an episode only if the whole query string, lowercased, is a substring of
its description or a step (`tools/core.rs:209-244`). A natural-language query
such as *"handle API rate limiting with retries"* returns an episode only if
those exact words appear together in it, whatever the ranker scored.

**Backfill bounds the candidate set.** When the map holds fewer completed
episodes than `limit`, retrieval loads up to `MAX_QUERY_LIMIT` (1,000) from each
backend (`execution.rs:102-130`). Turso returns the newest by `start_time`
(`storage/episodes/query.rs:101-111`), and redb returns the first 1,000 in key
order (`memory-storage-redb/src/episodes_queries.rs:48-75`). In-progress rows
count toward both caps and are then discarded, so a store full of refused
episodes displaces completed ones.

**Caching.** Results are cached for 60 seconds (`retrieval/cache/types.rs:14`),
keyed on the query, the context, the limit, the retrieval mode, the provider
identity, a ranking version and an index generation (`execution.rs:41-47`).
Completion invalidates everything; delete invalidates nothing.

**Patterns** are not filtered: every stored pattern is ranked on context match,
sample size, success rate and effectiveness (`extraction/utils.rs:31`), then deduplicated.

**The cascade and its evidence stage** — BM25, HDC, concept graph and API tiers,
plus a keep/flag/demote/drop classifier — are constructed only by the
retrieval eval runner (`retrieval/eval/runner.rs:119`) and the CLI's
`eval benchmark`. Their prompt-injection *Flag* and default no-drop policy
(`retrieval/evidence.rs:33-44`) therefore protect a benchmark rather than the
agent's read path.

## 7. Write Mechanics

**Every write is explicit** and no model is called on any of them. Rule-based
reflection, salient features, summaries (`semantic/summary/summarizer.rs:145-157`)
and template playbooks (*"NO LLM on the hot path"*, `memory/playbook/generator.rs:16`)
make capture deterministic.

**The quality gate cannot be passed at the MCP server's default.**
`assess_episode` weights task complexity 0.25, step diversity 0.20, error rate
0.20, reflection depth 0.20 and pattern novelty 0.15
(`pre_storage/quality/types.rs:50-56`; `assessor.rs:85-98`). At the gate,
`episode.reflection` is `None` and scores 0.0, and `episode.patterns` is empty and
scores 0.2 (`assessor.rs:205-232`), because both are filled later in the same
function (`completion.rs:218`, `:436-458`). The ceiling is therefore
0.25 + 0.16 + 0.20 + 0 + 0.03 = 0.64. The MCP server uses `MemoryConfig::default()`
with `quality_threshold: 0.7` (`types/config.rs:231`), so by this arithmetic every
`complete_episode` it receives returns `ValidationFailed`. This was read, not
reproduced.

The code around it is consistent with that reading. The CLI sets
`quality_threshold: 0.0` *"to complete minimal episodes"*
(`memory-cli/src/config/storage/mod.rs:384`). Every MCP test that builds a memory sets 0.0, and the
core test named `test_high_quality_episode_accepted` lowers it to 0.5
(`memory-core/tests/premem_integration_test.rs:134`).

**Update** rewrites the description and merges metadata keys
(`memory/management.rs:192-234`). The metadata map is open, so a caller can set
`archived_at` directly.

**Delete reaches less than eviction and cleanup do.** `delete_episode` removes the
episode from redb and Turso. redb's body also drops the revision and summary
rows (`memory-storage-redb/src/episodes.rs:280-325`); Turso's is a `DELETE FROM
episodes` plus the revision row in one transaction
(`storage/episodes/crud.rs:227-263`). It does not delete the embedding, which
eviction and retention cleanup do (`eviction.rs:92`, `:109`; `management.rs:354-373`).
Patterns and heuristics extracted from the episode stay, and so does its vector in
the ANN index, whose `remove` is called only in tests. The query cache is not
invalidated, so a cached result containing the episode is served for up to 60
seconds. The ANN tier resolves hits against the live map
(`retrieval/semantic_retriever.rs:101`) and the semantic tier against storage, so
both drop the orphaned vector at read time.

**Retention cleanup runs on request.** `do-memory-cli` and the MCP
`cleanup_episodes` tool call it with a policy; `EpisodeRetentionPolicy::default`
keeps episodes that are the source of a pattern or heuristic
(`episode/retention/mod.rs:103-117`). The policy's `cleanup_interval()` has no
caller, so no scheduler runs it.

**Pattern decay deletes.** `do-memory-cli pattern decay --force` reads every
stored pattern, selects those below 0.3 effectiveness and calls
`delete_pattern` on each (`memory-cli/src/commands/pattern/core/decay.rs:182-189`),
which removes the pattern, its embedding and its episode links from both
backends.

**Agent-written content is trusted as given.** The verdict, the steps and the
outcome come from the caller; nothing checks that a claimed success happened.

### Operational cost

- Write: synchronous, with no model call. Completion blocks on both storage writes
  unless the durable queue is on, and on pattern extraction unless async workers
  are on. An embedding call is added when a provider is live.
- Lag: none beyond the call; the cache is invalidated on completion.
- Background: optional extraction workers and the write queue; no pass rewrites
  the store.
- Read: bounded by `limit`. Nothing is injected into a prompt by the system, so
  prefix-cache placement is the caller's decision.

## 8. Agent Integration

The agent drives the lifecycle through MCP tools: `create_episode`,
`add_episode_step`, `complete_episode`, `update_episode`, `delete_episode`,
`cleanup_episodes`, `query_memory`, `search_patterns`, `recommend_patterns`,
`recommend_playbook`, checkpoint and handoff tools, and tag and relationship
tools. `tools/list` returns the full registry by default and name-only stubs
when `lazy=true`. `execute_agent_code` is present and fails closed.

Nothing is automatic. There is no SessionStart hook or context injection shipped
for users; the `.claude/settings.json` in the tree is the project's own
development configuration. The agent must remember to open an episode, log steps
and close it, and must know to query. The one nudge is text: every recall tool's
description ends with a standing rule to search memory before answering about
earlier work (`memory-mcp/src/server/recall_rule.rs:16-18`).

**The MCP audit writes to the protocol stream.** `AuditConfig::default()` is
enabled with `AuditDestination::Stdout` (`memory-mcp/src/server/audit/types.rs:64-84`),
and `log_event` emits each entry with `println!` (`audit/core.rs:122-134`). The
server speaks JSON-RPC on stdout (`server_impl/jsonrpc.rs:147-227`) and routes
`tracing` to stderr precisely to keep it clean (`src/bin/memory-mcp-server.rs:22`).
`create_episode`, `complete_episode` and `delete_episode` each call the audit
(`tools/episode_handlers.rs:134`, `:202`, `:238`). Unless `AUDIT_LOG_DESTINATION=file`
is set, audit JSON lines interleave with protocol responses. Read, not
reproduced.

The library is easy to adapt: `SelfLearningMemory` is one struct with a
`StorageBackend` trait, and the CLI and MCP server are thin over it.

## 9. Reliability, Safety, and Trust

**Store failures are handled unevenly, and the asymmetry is deliberate for
episodes only.** A completed episode that fails to store in either backend
aborts completion with an error (ADR-075, `completion.rs:349-378`). A delete that
any tier refuses returns `PartialDeletion` and is safe to retry
(`episode_deletion.rs:101-123`). A pattern or heuristic that fails to store is a
`warn!` (`learning.rs:40-51`, `:73-86`), and so is an in-progress episode at start.

**Eviction is reconcilable.** Each backend's delete is attempted, failures are
kept in `pending_eviction_failures` and journalled, and a reconcile path retries
them (`eviction.rs:72-133`; tested in `s14b_partial_eviction_failure_is_reconcilable`).
The journal is a bounded `VecDeque` in process (`op_journal.rs:58-63`), so the
debt it records does not survive a restart.

**Provider identity is carried into caches, the vector index and stored vectors.**
Switching the embedding provider drops incomparable vectors and bumps the cache
generation (`memory/embedding_activation.rs:166-186`), and a stored vector is
keyed under its provider and configuration revision, so a query is never scored
against vectors from another model.

**No protection against injected content on the served path.** The
instruction-like flag lives in the cascade's evidence stage, which the agent's
read path does not run (section 6).

**Uncertainty is numeric only.** Reward, quality, success rate and effectiveness
are floats used for ranking.

Capability marks:

- `negative_eval` — awarded; evidence in section 10.
- `tombstone` — delete is a hard delete, and the quality gate's refusal is not
  recorded. Nothing keyed on a rejected value exists; `tombstone` appears nowhere
  in the tree.
- `trust_state` — no status field on any record. In progress versus complete is a
  lifecycle filter, and the cascade's `EvidenceDisposition` is computed per query
  in a benchmark path and never stored.
- `bitemporal` — `start_time`/`end_time` date the task and `created_at` and
  `modified_at_ms` the row; no derived record carries a validity interval.
- `scope_enforced` — no principal key on any record. `domain` is a caller-chosen
  topic, hard-filtered on one of four tiers. The OAuth subject selects a rate-limit
  bucket and reaches no query.
- `audit_log` — two audit loggers and an operation journal, none in the memory
  store. The core logger is disabled by default (`security/audit/types.rs:195-207`).
  The MCP logger writes stdout by default and, with `file`, a rotated file capped
  at ten files of 100 MB that drops lines when its queue is full
  (`audit/types.rs:77-79`; `audit/core.rs:14-17`). Its actor is a caller-supplied
  string. The journal is in process and records evictions, never an explicit delete.
  `episode_revisions` holds one overwritten timestamp per episode.
- `human_review` — no review state. The MCP delete's and cleanup's `confirm: true`
  are flags the caller sets, and the CLI decay prompt guards a deletion, not an
  admission.

## 10. Tests, Evals, and Benchmarks

Nothing was built or run for this report; everything below is from reading the
tree at the pin.

**The negative case that earns the mark.** `s14_capacity_eviction_deletes_from_backends`
(`memory-core/tests/s13_s14_lock_free_durable_eviction.rs:91-150`) completes two
episodes under `max_episodes: Some(1)` and asserts the first was deleted from both
backends, is not returned by `get_episode`, and that the second is (`:134-144`).
Three unit tests assert exclusions on retrieval tiers.
`find_similar_episodes_returns_only_current_scope` stores one vector under each of
two provider scopes and asserts a search returns exactly the same-scope episode
(`embeddings/storage_adapter_tests.rs:393-424`). `test_reconcile_drops_vectors_for_new_provider`
asserts *"stale vectors from the previous provider must not be returned"*
(`retrieval/semantic_retriever_identity.rs:318-350`). `test_domain_filtering`
asserts a `backend` episode is excluded while two `web-api` episodes are kept
(`spatiotemporal/retriever/tests.rs:47-68`).

**Deletion is tested by id, not by query.** `partial_episode_deletion.rs` fails
each tier in turn and asserts the episode stays readable until a retry clears
both (`memory-core/tests/partial_episode_deletion.rs:232-270`), and
`test_delete_episode_does_not_affect_others` checks three ids
(`episode_deletion_test.rs:142-178`). Every assertion is a `get_episode`.

**Two e2e targets compile and run nothing.** `tests/e2e/mcp_tag_chain.rs` and
`tests/e2e/mcp_episode_chain.rs` are written as `harness = false` binaries — plain
`async fn` cases called from a `fn main` (`mcp_tag_chain.rs:540-617`) — and
registered with `harness = true` (`tests/Cargo.toml:138-151`). With the libtest
harness, a user `main` is not the entry point and neither file has a `#[test]`, so
both report zero tests. The best negative case in the tree is inside one:
`test_mcp_tag_based_episode_filtering` seeds four tagged episodes and asserts a
tag search includes two and excludes two (`mcp_tag_chain.rs:412-468`). Read, not
reproduced.

**Tests configure around the gate.** 146 occurrences across 65 files set
`quality_threshold` below 0.7, and the MCP tests that build a memory all use 0.0, so no test
exercises the server's own configuration. The `complete_episode` doctest
(`completion.rs:54-90`) declares `async fn example()` and never calls it, so CI's
doctest step (`.github/workflows/ci.yml:146`) compiles it and asserts nothing.
The relationship suite's `complete_test_episode` helper, which would complete under
the default, is `#[allow(dead_code)]` (`memory-core/tests/relationship_integration.rs:29-30`).

**Retrieval benchmark.** `benches/fixtures/retrieval_benchmark_corpus.json` holds
15 documents and 15 queries, and `retrieval_baseline.json` records recall@1 of
1.0 for every strategy, all answered by the BM25 tier, at round latencies (p50 50
µs, p95 200 µs). It measures the cascade, not `retrieve_relevant_context`. The
README's *"50-70% reduction in external API embedding calls"* has no artifact
behind it in the tree; the baseline records zero embedding calls.

**Other suites.** 160 tests are `#[ignore]` and run nightly with
`--run-ignored only` (`.github/workflows/nightly-tests.yml:218`). Property tests,
snapshot tests, a soak suite and cargo-mutants runs are committed. Not covered:
explicit delete followed by retrieval, and the MCP server's default configuration.
A test pins the audit default to `Stdout` (`memory-mcp/tests/audit_tests.rs:18`);
none checks that destination against the JSON-RPC stream.

**Papers.** The plans under `plans/` cite third-party papers the features are
named for — PREMem and GENESIS among them — and arXiv ids in research notes. None
is the project's own, the README has no citation block, and there is no
`CITATION.cff`. Whether the five-feature gate matches PREMem's method was not
assessed.

## 11. For Your Own Build

### Steal

- **Keep the write path free of model calls** and derive reflection, features and
  procedures by rule, so capture never depends on a provider.
- **Put the embedding provider's identity in every cache key, on the vector
  index and in every stored vector's key**, and drop incomparable vectors on a
  switch rather than scoring across models.
- **Fail completion when the durable store fails**, and say in the error which
  backend did.
- **Make a multi-store delete report which store refused it**, keep the in-memory
  copy until every store agrees, and keep a reconcile path for the ones that
  failed — then persist that record.

### Avoid

- **Scoring a record on fields the same call fills later.** A gate placed before
  the enrichment it measures cannot pass, and test configurations that lower the
  threshold hide it.
- **Delete paths with different reach.** Route explicit deletion through the
  same function eviction and cleanup use, and invalidate caches on all of them.
- **An audit logger whose default sink is the protocol's own stream.**
- **Test binaries whose harness setting contradicts their shape.** A target that
  reports zero tests should fail the build.

### Fit

This suits a team that wants coding-agent runs recorded as structured episodes
and mined deterministically for tool sequences, and that will drive the lifecycle
from its own harness through the library or the CLI. It does not suit anyone
expecting an agent to learn through the shipped MCP server without first setting
the quality threshold, or anyone who needs a single delete to reach derived
records. The workspace is large for what reaches the agent, so a reader should
budget for working out which of its subsystems are on the served path.

## 12. Open Questions

- Does the MCP server reject every fresh episode in practice? The arithmetic says
  so; running one `create_episode`/`complete_episode` pair would settle it.
- Do MCP clients tolerate the audit JSON lines on stdout, or drop the session?
- Does libSQL enforce the `ON DELETE CASCADE` clauses without `PRAGMA
  foreign_keys`, locally and on Turso's hosted service? The answer decides
  whether an explicit delete leaves the Turso `episode_summaries` row.
- Does the Turso crate's own `EmbeddingStorageBackend` search, where it is used
  instead of the adapter, resolve hits through `get_episode` as the adapter does?
- Were `mcp_tag_chain` and `mcp_episode_chain` ever run under `harness = false`?

## Appendix: File Index

- **Lifecycle:** `memory-core/src/memory/episode.rs`, `episode_read.rs`,
  `completion.rs`, `durable_write_queue.rs`, `learning.rs`, `management.rs`,
  `episode_deletion.rs`, `eviction.rs`, `op_journal.rs`, `step_buffer/config.rs`;
  `memory-core/src/episode/retention/mod.rs`.
- **Scoring:** `memory-core/src/pre_storage/quality/assessor.rs`, `types.rs`;
  `memory-core/src/types/config.rs`.
- **Retrieval:** `memory-core/src/memory/retrieval/context.rs`, `execution.rs`,
  `context_branches.rs`, `scoring.rs`, `patterns.rs`;
  `memory-core/src/spatiotemporal/retriever/scoring.rs`;
  `memory-core/src/retrieval/semantic_retriever.rs`,
  `semantic_retriever_identity.rs`, `cache/`, `cascade/`, `evidence.rs`,
  `eval/runner.rs`; `memory-core/src/embeddings/semantic_service.rs`,
  `storage_adapter.rs`.
- **Storage:** `memory-storage-turso/src/schema/mod.rs`, `schema/episodes.rs`,
  `storage/episodes/crud.rs`, `storage/episodes/query.rs`;
  `memory-storage-redb/src/episodes.rs`, `episodes_queries.rs`.
- **MCP:** `memory-mcp/src/bin/memory-mcp-server.rs`,
  `bin/server_impl/storage.rs`, `auth.rs`, `jsonrpc.rs`, `handlers/call_tool.rs`,
  `tools/episode_handlers.rs`, `tools/mod.rs`; `memory-mcp/src/server/tools/core.rs`,
  `episode_get.rs`, `recall_rule.rs`, `audit/`.
- **CLI:** `memory-cli/src/config/storage/mod.rs`,
  `commands/pattern/core/decay.rs`, `commands/eval/mod.rs`.
- **Tests:** `memory-core/tests/s13_s14_lock_free_durable_eviction.rs`,
  `partial_episode_deletion.rs`, `episode_deletion_test.rs`,
  `premem_integration_test.rs`, `relationship_integration.rs`;
  `memory-core/src/embeddings/storage_adapter_tests.rs`;
  `tests/Cargo.toml`, `tests/e2e/mcp_tag_chain.rs`, `mcp_episode_chain.rs`;
  `benches/fixtures/`.

### Recorded searches

Checked against the checkout at the pinned revision.

- `rg -n -i 'tombstone' . -g '!.git'` — no match. Positive control: `rg -n -i 'eviction' . -g '!.git'` matches `memory-core/src/memory/eviction.rs`.
- `rg -c 'valid_from|valid_to|valid_at|invalid_at|bitemporal' --type rust .` — OAuth, CLI configuration and input-validation, and Turso security-test files only.
- `rg -c 'tenant_id|tenant|namespace|agent_id|project_id|user_id' --type rust .` — sandbox modules, a snapshot test, e2e and embedding tests, a Turso comment, and the embedding-storage `namespace` that separates episode from pattern vectors; none on a memory record or read.
- `rg -n 'approve|Approve|pending_review|human_review|HumanReview' --type rust .` — one match, a comment about snapshot review in `tests/behaviour_harness.rs`.
- `rg -n 'CascadeRetriever::' --type rust .` — `retrieval/eval/runner.rs:119`, cascade tests and doc comments; no caller in `memory/`, `memory-mcp` or `memory-cli` outside the eval command.
- `rg -n 'retriever\.remove\(' --type rust memory-core/src` — `semantic_retriever.rs:462` and `semantic_retriever_identity.rs:302`, both inside `#[cfg(test)]` modules.
- `rg -n -i 'foreign_keys' . -g '!target'` — one match, `docs/LOCAL_DATABASE_SETUP.md:429`.
- `rg -n 'delete_embedding|invalidate' memory-core/src/memory/episode_deletion.rs` — no match. Positive control: `rg -n 'delete_embedding' memory-core/src/memory/management.rs` matches `remove_cleaned_episode`.
- `rg -n 'EpisodeDelete\b' --type rust .` — the enum, a journal test, a CLI label and a Turso metric; no writer on the delete path.
- `rg -n 'store_episode_with_capacity' --type rust .` — definitions, a doc comment and redb tests only.
- `rg -n 'archive_episode|restore_episode' --type rust memory-mcp/src memory-cli/src` — no match. Positive control: the same pattern over `memory-core/src` matches `management.rs:79` and `:135`.
- `rg -n '\.cleanup_episodes\(' --type rust .` — the MCP tool, the CLI command, storage-backend wrappers and tests; nothing on a timer.
- `rg -n 'cleanup_interval\(\)' --type rust .` — no match. Positive control: `rg -n 'fn cleanup_interval' --type rust .` matches `episode/retention/mod.rs:306`.
- `rg -n --hidden 'SessionStart' . -g '!.git' -g '!target' -l` — `.claude/settings.json` and `.claude/helpers/statusline.cjs`, the project's own development configuration.
- `rg -n 'quality_threshold' memory-mcp/tests/*.rs` — every `MemoryConfig` construction uses 0.0; the 0.7 values in `quality_metrics_integration_test.rs` are tool inputs.
- `git grep -c -E 'quality_threshold[:=] *0\.[0-6]' HEAD -- '*.rs'` — 146 lines across 65 files.
- `rg -l 'complete_episode' memory-mcp/src memory-mcp/tests | xargs rg --files-without-match 'quality_threshold'` — nine source files and no test file.
- `rg -n 'AUDIT_LOG_DESTINATION|AUDIT_LOG_ENABLED' . -g '!target'` — docs, archived plans, `audit/types.rs` and its tests; no launcher sets it.
- `rg -l 'delete_episode\(' --type rust . | xargs rg -l 'retrieve_relevant_context|find_similar_episodes|query_memory'` — dispatch tables, CLI modules, an example, and two test files whose `delete_episode` is a mock backend method; no test deletes and then retrieves.
- A script over `tests/Cargo.toml` counting `#[test]`/`#[tokio::test]` per `[[test]]` target — `mcp_episode_chain` and `mcp_tag_chain` have `harness = true`, zero test attributes and a `fn main`.
- `rg -n 'check-doctests' .github/` — `.github/workflows/ci.yml:146`.
- `grep -rliE 'arxiv|bibtex|@article|@misc|doi\.org' . --exclude-dir=.git` — `CHANGELOG.md`, ADRs and archived plans citing third-party papers; no `CITATION.cff`.
- `grep -rniE 'renamed|formerly|previously known' README.md CHANGELOG.md` — no match. Positive control: `grep -rniE 'license' README.md` matches line 784.

## History

**2026-12-16** — [`e29fafb0764e72b8c9b6656a993dadbaffca7516`](https://github.com/d-o-hub/rust-self-learning-memory/commit/e29fafb0764e72b8c9b6656a993dadbaffca7516) — head of `main`, a squash commit dated 15 December 2026, 359 commits on. Marks unchanged: `negative_eval`. `pattern decay` deletes since `ee9d2792` (5 November); `delete_episode` reports `PartialDeletion` since `355aab65` (8 December), still leaving embeddings, patterns and cached results; retention cleanup and a `cleanup_episodes` tool arrived 22–25 November ([section 7](#7-write-mechanics)). The quality gate, stdout audit and zero-test e2e targets are unchanged. The appendix's "no workflow runs doctests" was false at the old pin: `ci.yml:99` ran `check-doctests.sh`. Screened: 6 auto-run surfaces (`opencode.json` added), 6 dependency files inside the cooldown, no build-time execution point, no unpinned surface. Nothing installed, built or run.

**2026-09-30** — [`67edf6ce27e7bb75052171790296b4be065a238a`](https://github.com/d-o-hub/rust-self-learning-memory/commit/67edf6ce27e7bb75052171790296b4be065a238a) — first reading, at the head of `main`, a merge dated 29 September 2026; triage had recorded `9f50c607`, dated 28 September 2026. One mark, `negative_eval`. Screened before reading: five auto-run surfaces (`.claude/settings.json`, whose hooks run `cargo check`, `cargo build` and `cargo test` on edits and at session stop; `.claude/hooks/`; `.githooks/`; `.opencode/`; `.vscode/settings.json`), no build-time execution point, no unpinned surface, and sixteen dependency files inside the cooldown, every file in the depth-1 clone dating to the tip. `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` were read as data. Read with `grep`, `sed` and `rg`; nothing installed, built or run.
