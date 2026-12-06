---
title: Redis Agent Memory Server
eyebrow: Working/long-term memory service
description: "Redis's deprecated open reference memory server: TTL-scoped working memory, background extraction into a vector index, layered dedupe, and a forgetting policy that ships off."
root: ../..
page_kind: system
source_name: redis/agent-memory-server
source_url: https://github.com/redis/agent-memory-server
archive_name: "redis--agent-memory-server"
revision: 843d2078830f7297882316efb1aae0fb7ae1481f
revision_url: https://github.com/redis/agent-memory-server/commit/843d2078830f7297882316efb1aae0fb7ae1481f
analyzed_at: 2026-12-06
licence: "Apache-2.0 in the root, client and benchmark LICENSE files, no rider"
size: "16,106 lines of Python in 41 files under V0/agent_memory_server/ and 29,046 in 61 test files; a 2,940-line LongMemEval harness beside it"
activity: "771 commits by 24 authors, 14 March 2025 – 17 November 2026; last server release v0.15.2 on 10 April 2026; server code last changed 9 July 2026"
tests: "971 test functions under V0/tests/ and 59 in the benchmark harness; GitHub Actions runs the V0 suite against three Redis images; none run for this reading"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "the working-memory session index — a deleted session must not be listed | V0/agent_memory_server/working_memory.py (`delete_working_memory`, `list_sessions`) | `test_delete_working_memory_removes_session_from_search_index` writes a session, asserts it appears in `list_sessions` for its namespace, deletes it, and asserts `session_id not in sessions_after` with the message `Session should be removed from index after delete`. The first listing is the positive control on the same query. The test predates the 2026-07-27 pin | V0/tests/test_working_memory.py:789 and :826"
stack_storage: "redis, delegated"
stack_retrieval: "vector"
stack_source: "seeded"
matrix:
  memory_unit: "Working-memory message; long-term `MemoryRecord` typed episodic/semantic/message"
  storage: "Redis with TTL for working memory; pluggable vector DB for long-term"
  retrieval: "Vector search plus metadata filters, reranked by recency with dual half-lives"
  write: "Debounced trailing extraction via swappable strategies, then layered dedupe"
  update_delete: "Exact delete; composite forgetting policy; no tombstones"
  scoping: "Namespace, user_id and session_id as optional caller-supplied filters and key segments; the authenticated user never constrains a query, auth is off by default, and an empty namespace-filtered semantic search is retried without the namespace"
  integration: "REST, MCP, CLI, SDKs; backs the OpenClaw Redis plugin"
  background: "Debounced extraction, compaction, dedupe, forgetting sweeps (off by default)"
  trust: "Session linkage, per-message extraction flags and source message ids on thread summaries; no trust state"
  strengths: "A composite forgetting policy with pinning, type allowlists and separate access and creation half-lives; cohesion-gated semantic merge"
  risks: "Deletion is not durable against re-extraction; access-driven reinforcement; deprecated upstream in favour of a separately built managed product"
---

## 1. Executive Summary

Redis Agent Memory Server is Redis's open reference implementation of agent memory, a REST and MCP service under `V0/`. The README marks it deprecated: the supported path is Redis Agent Memory, a managed product that is a new implementation with its own API and data model, not drop-in compatible (`README.md:5`, `:71`, `:75`). The server is the backend of the `redis-developer/openclaw-redis-agent-memory` plugin.

Its shape is the textbook version of a split this atlas repeatedly identifies as correct:

- **Working memory** — session-scoped conversation state held in Redis with a TTL, so expiry is the storage engine's job rather than a cleanup worker's.
- **Long-term memory** — extracted, deduplicated, embedded records that outlive the session, promoted from working memory in the background.

Three things make it worth a report of its own rather than a footnote to Redis.

**Pluggable extraction strategies.** `BaseMemoryStrategy` has four implementations — `DiscreteMemoryStrategy`, `SummaryMemoryStrategy`, `UserPreferencesMemoryStrategy`, and `CustomMemoryStrategy` — so *what counts as a memory* is configuration, not a hard-coded pipeline.

**Layered deduplication.** Hash-exact, ID-based, and semantic dedupe are separate functions, and the semantic path is guarded by `_semantic_merge_group_is_cohesive` before an LLM is allowed to merge a cluster — a check against the common failure where semantic dedupe silently fuses related-but-distinct facts.

**A composite forgetting policy, off by default.** `select_ids_for_forgetting` combines TTL, inactivity, pinning, per-type allowlists, and budget-based pruning, with separate half-lives for last-access (7 days) and creation (30 days), and a "hard age multiplier" so a recently-used memory survives its nominal TTL unless it is extremely old. The periodic job that applies it is a no-op until an operator sets `forgetting_enabled`, which defaults to `False`, and gives it thresholds, which default to `None` (`V0/agent_memory_server/config.py:485-490`).

The notable gap is epistemic rather than operational: memory types are cognitive (`episodic`, `semantic`, `message`) rather than evidential, forgetting is real deletion with no tombstone, and there is no candidate/verified/rejected state — so a memory deleted by policy or by a user can be re-extracted from the same conversation on the next pass with nothing to prevent it.

**Licence.** Apache-2.0 for the server, the client libraries and the benchmark harness, each under a header line naming Redis, Inc., with no rider. The appendix of the root and client licence files carries the boilerplate example notice filled in as "Copyright 2023 Metal Technologies Inc" (`LICENSE:190`); that block is instructions for applying the licence, not a grant, and changes nothing about the terms.

## 2. Mental Model

Two stores with different lifetimes:

| | Working memory | Long-term memory |
| --- | --- | --- |
| Store | Redis | indexed vector records |
| Scope | session | namespace |
| Lifetime | TTL-expired | until forgotten or deleted |
| Holds | `messages[]` with `created_at`, `persisted_at` and a `discrete_memory_extracted` flag; structured state; context percentage | `MemoryRecord`: `id`, `text`, `memory_type`, `namespace`, `user_id`, `session_id`, `topics`, `entities`, `created_at`, `updated_at`, `last_accessed`, `access_count`, `pinned`, `memory_hash`, `event_date`, `extracted_from`, `extraction_strategy` |

`promote_working_memory_to_long_term()` moves material from the left column to the
right, in the background. The `discrete_memory_extracted` flag is what keeps the
promotion idempotent — the session records that it has already been mined, so a
re-run does not duplicate.

`MemoryTypeEnum` is a cognitive taxonomy — `EPISODIC` (things that happened), `SEMANTIC` (facts), `MESSAGE` (raw turns) — rather than a trust or provenance taxonomy.

Lifecycle:

```mermaid
%% caption: extraction is debounced and scheduled trailing rather than run per message, and three dedupe passes — hash, id, then semantic — stand between it and the long-term index
flowchart TB
    C["client writes messages"] --> WM[("working memory<br/>Redis, TTL-expired")]
    WM --> Q{"should_extract_session_thread()?"}
    Q -->|yes| DB["debounce →<br/>schedule_trailing_extraction()"]
    DB --> RUN["run_delayed_extraction()<br/>strategy.extract()"]
    RUN --> MR["MemoryRecords"]
    MR --> D1["deduplicate_by_hash"] --> D2["deduplicate_by_id"] --> D3["deduplicate_by_semantic_search"]
    D3 --> IDX["index_long_term_memories()"]
    IDX --> LT[("long-term memory<br/>namespace-scoped vector records")]
    LT --> SR["search_long_term_memories()<br/>recency reranking, update_last_accessed()"]
    LT --> PER["periodic: compact_long_term_memories(),<br/>select_ids_for_forgetting() → delete<br/>forgetting a no-op unless forgetting_enabled<br/>(default False)"]
    PER --> LT

    style PER fill:#f4e2bd,stroke:#b8860b
```

Three dedup passes run in series: hash, then id, then semantic. The highlighted loop is the other half: a
*scheduled* forgetting pass is registered beside the on-demand delete, and it
deletes nothing until an operator turns it on.

## 3. Architecture

Largest modules under `V0/agent_memory_server/`:

- `long_term_memory.py` (2,525 lines) — extraction scheduling, dedupe, compaction, search, forgetting.
- `api.py` (1,394) — REST surface.
- `mcp.py` (1,308) — MCP server.
- `cli.py` (1,283), `models.py` (1,183), `memory_vector_db.py` (1,144).
- `working_memory.py` (819) — session state, TTL handling, Lua-scripted updates.
- `summary_views.py` (721), `config.py` (651), `memory_strategies.py` (560).
- `auth.py` (453), `extraction.py` (416), `filters.py` (345).
- `prompt_security.py` — validation for user-supplied prompts.
- `migrations.py`, `docket_tasks.py`, `tasks.py` — schema migration and background task execution.

```mermaid
%% caption: the same path by component, with compaction and forgetting as periodic jobs against the long-term index rather than steps in the write
flowchart TD
  Client["REST / MCP /<br/>SDK client"] --> WM["Working memory<br/>(Redis + TTL)"]
  WM --> Debounce["extraction debounce +<br/>trailing schedule"]
  Debounce --> Strategy["MemoryStrategy (discrete/summary/preferences/custom)"]
  Strategy --> Dedup["hash -> id -><br/>semantic dedupe"]
  Dedup --> LTM["Long-term<br/>memory index"]
  LTM --> Search["search +<br/>recency<br/>rerank"]
  Search --> Access["update_last_accessed"]
  LTM --> Compact["compact_long_term_memories"]
  LTM --> Forget["select_ids_for_forgetting -><br/>delete"]
```

## 4. Essential Implementation Paths

### Working memory and TTL

Session state lives in Redis under a TTL, and the code is careful about preserving it: `working_memory.py` uses a Lua script that reads the current TTL, rewrites the value as JSON, and restores the TTL only when it is still positive — so an update cannot accidentally make a session immortal or truncate its remaining life. Expired sessions disappear by key expiry rather than by a sweeper, which is the cheapest correct answer for ephemeral state.

Messages carry both a client `created_at` and a server-assigned `persisted_at`, plus a `discrete_memory_extracted` flag so extraction is idempotent per message.

### Extraction scheduling

Rather than extracting on every turn, `should_extract_session_thread` and `set_extraction_debounce` throttle work, and `schedule_trailing_extraction` / `run_delayed_extraction` defer it — a trailing-edge debounce. This keeps model calls off the interactive path, which is the [zero-LLM capture](../../patterns/zero-llm-capture/) discipline applied at the scheduling layer: the message is durable in working memory immediately, and the expensive derivation happens later.

`_parse_extraction_response_with_fallback` handles malformed model output rather than dropping the batch.

### Pluggable strategies (`memory_strategies.py`)

`BaseMemoryStrategy` is an ABC with four shipped implementations:

- `DiscreteMemoryStrategy` — atomic facts, the default shape.
- `SummaryMemoryStrategy` — thread summaries, with `_thread_summary_memory_id` and `_existing_summary_matches_source` so a summary is tied to the source range it covers and is not duplicated when unchanged.
- `UserPreferencesMemoryStrategy` — preference-focused extraction.
- `CustomMemoryStrategy` — a user-supplied prompt.

That last one is why `prompt_security.py` exists. `PromptValidator` screens user-provided prompts for injection and template-injection patterns (`ignore previous instructions`, `forget everything`, and similar) before they reach the model. The threat model is specific: the *operator's own configuration* as an injection vector.

### Deduplication and compaction

Three independent layers:

- `deduplicate_by_hash` — exact content collisions.
- `deduplicate_by_id` — identity collisions.
- `deduplicate_by_semantic_search` — near-duplicates, gated by `_semantic_merge_group_is_cohesive`, which verifies a candidate cluster actually is one thing before `merge_memories_with_llm` collapses it.

The cohesion guard is the interesting part. Semantic dedupe is dangerous precisely because "similar" and "same" diverge, and here an explicit cohesion test sits between the clustering step and the merge step (`long_term_memory.py:1723`, called at `:1880`).

`compact_long_term_memories` runs the whole pipeline periodically, and `delete_invalid_memories` removes records that fail validation.

### Forgetting (`select_ids_for_forgetting`)

The policy accepts `max_age_days`, `max_inactive_days`, `budget`, `memory_type_allowlist`, and `hard_age_multiplier` (default 12.0), and honours a `pinned` flag plus an explicit `pinned_ids` set.

Its central rule is a genuine improvement over naive TTL: when both age and inactivity thresholds are configured, a memory is deleted only if it is **both** older than `max_age_days` **and** inactive longer than `max_inactive_days` — unless it exceeds `max_age_days * hard_age_multiplier`, at which point it goes regardless. Recent use buys a memory time, but not forever.

Budget pruning then keeps the top N by a recency composite with `semantic_weight: 0.0`, `recency_weight: 1.0`, `freshness_weight: 0.6`, `novelty_weight: 0.4`, and **two half-lives**: 7 days on last access, 30 days on creation. Separating "recently used" decay from "recently learned" decay is a refinement over the single global half-life used by [OpenViking](../openviking/) and the unconditional age decay the atlas criticizes in [Swafra](../swafra/).

**It ships disabled.** `periodic_forget_long_term_memories` is a Docket perpetual task that runs every `forgetting_every_minutes` (60) and builds its policy from settings, but it returns `{"scanned": 0, "deleted": 0, ...}` without scanning while `forgetting_enabled` is `False`, its default (`long_term_memory.py:2489-2516`, `config.py:485`). `forgetting_max_age_days`, `forgetting_max_inactive_days` and `forgetting_budget_keep_top_n` all default to `None`, so flipping the switch alone leaves the policy with no threshold to apply.

Note what this is: a deletion policy. There is no tombstone, so a forgotten memory can be re-extracted from a retained conversation.

## 5. Memory Data Model

`MemoryRecord` carries id, text, `memory_type`, namespace, `user_id`, `session_id`, topics, entities, `created_at`, `last_accessed`, `pinned`, and `extracted_from`, a list of source message ids (`models.py:319-322`). Vector storage is abstracted behind `memory_vector_db.py` and `memory_vector_db_factory.py`, so Redis is the reference backend rather than a hard requirement.

Scope is namespace + `user_id` + `session_id`, and none of the three is a
boundary. They are key segments and search filters the caller chooses to send.
`SearchRequest.get_filters` adds each only when it is not `None`; the search
endpoint takes `current_user` from `get_current_user` and never uses it to
constrain the query (`api.py:690-694`); and `disable_auth` defaults to `True`
(`config.py:422`), in which case `get_current_user` returns a default user with
the admin role (`auth.py:352-356`). All twenty routes that take `current_user`
leave it unread, and the `require_scope` and `require_role` dependencies have no
caller (`auth.py:381-410`). Two paths go further and relax a scope
the caller did send. When a semantic search with filters returns nothing,
`search_long_term_memory` in `api.py` pops `namespace` — with topics, entities,
memory type, extraction strategy and event date — and runs the search again,
appending the dropped values to the query text as a hint (`api.py:765-780`), so a namespace with no
match returns the nearest records from other namespaces; `user_id` and
`session_id` are kept. And `get_working_memory` resolves a session stored under a
user and namespace when the caller supplies neither, through
`_resolve_working_memory_key_via_index`, which `test_issue_235.py` pins as the
fix for a 404.

`migrations.py` gives the index a versioned upgrade path.

Absent from the model:

- **No trust or status field.** Nothing distinguishes a candidate from a corroborated memory.
- **No rejected-value tombstone**, so corrections are not durable against re-extraction.
- **Evidence on summaries, not on facts.** A thread summary records the ids of the messages it was built from in `extracted_from` (`long_term_memory.py:427-436`, `:608-611`), and `tests/test_extraction_logic_fix.py:532` asserts it. A discrete memory takes the field only from the model's JSON, and no extraction prompt asks for it, so a discrete fact links back to its session and no further.
- **Cognitive types, not epistemic ones.** `episodic` versus `semantic` describes what kind of thing is remembered, not how much it should be believed.

## 6. Retrieval Mechanics

`search_long_term_memories` performs vector search with metadata filtering, followed by recency reranking (`rerank_with_recency`) that blends semantic similarity, freshness, and novelty with the configurable weights and dual half-lives described above. `update_last_accessed` feeds the recency signal, and `count_long_term_memories` supports pagination.

Two observations for borrowers:

- The recency reranker is reused for budget-based forgetting with `semantic_weight` zeroed, which is elegant — the same ranking that decides what to show decides what to keep.
- Because `last_accessed` is updated on retrieval and feeds the recency score, this shares the popularity-reinforcement risk the atlas flags: frequently retrieved memories become more retrievable and more deletion-resistant, independent of whether they are correct.

## 7. Write Mechanics

Clients write messages, not memories. Long-term records are produced by the configured strategy during background extraction and passed through the dedupe chain before indexing. `update_long_term_memory` and `get_long_term_memory_by_id` provide direct record access, and `delete_long_term_memories` performs exact deletion by ID.

`promote_working_memory_to_long_term` is the single promotion boundary, which makes the transition auditable in one place — the sort of chokepoint [RainBox](../rainbox/) formalizes as a governed write path, though here it enforces deduplication rather than trust policy.

## 8. Agent Integration

REST API (`api.py`), MCP server (`mcp.py`, 1,308 lines), a CLI, and client SDKs with strategy and tool-call support. Authentication and authorization live in `auth.py`. Background work runs through `docket_tasks.py` / `tasks.py`.

It is the backend for the `redis-developer/openclaw-redis-agent-memory` plugin, and its working/long-term split maps cleanly onto the host-runtime memory interfaces described in the [pluggable memory provider](../../patterns/pluggable-memory-provider/) pattern.

## 9. Reliability, Safety, and Trust

Strengths:

- TTL-native session expiry with careful TTL preservation on update.
- Idempotent extraction via a per-message flag.
- Debounced, trailing background extraction that keeps model calls off the request path.
- Fallback parsing for malformed extraction responses.
- Cohesion-gated semantic merging.
- Pinning and per-type allowlists so forgetting cannot touch protected records.
- Prompt validation for operator-supplied custom strategies.
- Versioned index migrations.
- Pluggable vector backend.

Gaps:

- **No epistemic state or tombstones** — deletion is not durable against re-extraction.
- **Evidence linkage only on thread summaries**; a discrete fact links back to its session.
- **Scope is optional and relaxable.** Namespace and user filters are sent by the
  caller, the authenticated user does not constrain queries, auth is off by
  default, and a namespace-filtered semantic search that finds nothing is retried
  without the namespace.
- **Recency reinforcement** through `last_accessed`.
- **`PromptValidator` is a denylist**, and pattern lists are never complete.
- **LLM merging can still lose nuance** even when the cohesion gate passes.
- **Deprecated upstream.** The README points new projects at a managed product it describes as a new implementation; conclusions here apply to `V0/` only.

## 10. Tests, Evals, and Benchmarks

The suite under `V0/tests/` includes `test_forgetting.py`, `test_extraction.py`, `test_extraction_logic_fix.py`, `test_working_memory_strategies.py`, `test_working_memory_reconstruction.py`, `test_contextual_grounding.py` and its integration counterpart, `test_client_strategy_support.py`, `test_filters.py`, `test_auth.py`, plus `tests/integration/`, Docker Compose files under `tests/` for the test Redis, and `tests/benchmarks/test_migration_benchmark.py`, which times the working-memory migration from strings to JSON.

I did not run the suites. The committed negative case is
`test_delete_working_memory_removes_session_from_search_index`, which lists a
session, deletes it, and asserts it is absent from the same listing. The scope
behaviour is tested in the other direction: `test_issue_235.py` asserts that a
session written with `user_id="alice"` and `namespace="demo"` is found by a GET
that supplies neither. Coverage is unusually well aligned with the risky logic — forgetting, extraction, strategies, and contextual grounding all have dedicated files, which is exactly where a memory service accumulates silent bugs. No recall-quality result for this server is committed. The repository's `agent-memory-benchmark/` is a LongMemEval harness whose Redis adapter calls the hosted Redis Agent Memory API (`agent-memory-benchmark/src/agent_memory_benchmark/memory/redis_agent_memory_store.py:27`), beside adapters for eight other providers and none for this server, and it commits no result.

## 11. For Your Own Build

### Steal

- **TTL-native working memory.** Letting the store expire session state is simpler and more reliable than any cleanup worker, provided TTL is preserved correctly across updates — and the Lua script here shows how.
- **Trailing-edge debounced extraction**, decoupling durable capture from expensive derivation.
- **Extraction strategy as an interface**, so memory policy is configuration.
- **Cohesion gate before semantic merge.** The single most transferable idea in the repository.
- **Composite forgetting policy**: TTL and inactivity combined, with a hard-age escape hatch, pinning, type allowlists, and budget pruning.
- **Separate half-lives for access and creation.**
- **Reusing the retrieval reranker as the retention ranker.**
- **Validating operator-supplied prompts** as an injection surface.
- **Per-message extraction flags** for idempotency.

### Avoid

- **Deletion without tombstones**, allowing re-extraction of forgotten content.
- **No verification tier** between extraction and durable memory.
- **Access-driven reinforcement** that makes popular memories both more visible and harder to forget.
- **Denylist prompt validation.**
- **Relaxing a scope filter because it matched nothing.** An empty result inside a
  namespace is information; retrying without the namespace turns it into another
  namespace's memories.
- **Cognitive type taxonomy standing in for a trust model.**
- **Reading the hosted product's behaviour off this code.** Redis describes the managed service as a separate implementation.

### Fit

Borrow:

- The working/long-term split with TTL-native session expiry.
- `select_ids_for_forgetting` more or less wholesale, and decide its defaults: this one ships with `forgetting_enabled = False` and no thresholds.
- The dedupe chain, especially `_semantic_merge_group_is_cohesive`.
- The debounce-and-trail extraction scheduler.
- The strategy ABC if you expect extraction policy to vary by deployment.

Do not copy:

- The absence of tombstones, if users can ask you to forget something and expect it to stay forgotten.
- Cognitive memory types as a substitute for trust state.
- Semantic dedupe without the cohesion gate.

## 12. Open Questions

- What stops a policy-deleted memory from being re-extracted on the next pass over retained working memory?
- Should `pinned` be joined by an explicit rejected state, so a user correction is durable rather than merely a deletion?
- How does `_semantic_merge_group_is_cohesive` behave on genuinely adjacent facts — is its precision measured anywhere?
- How much do the recency weights and dual half-lives matter in practice? They are configurable but undefended by published evaluation.
- Is the soft-filter fallback meant to cross namespaces, or only topics and
  entities? The namespace sits in the same pop list as the descriptive filters.

## Appendix: File Index

- Long-term memory, dedupe, compaction, forgetting: `V0/agent_memory_server/long_term_memory.py`.
- Working memory and TTL handling: `V0/agent_memory_server/working_memory.py`, `working_memory_index.py`.
- Extraction strategies: `V0/agent_memory_server/memory_strategies.py`, `extraction.py`.
- Prompt validation: `V0/agent_memory_server/prompt_security.py`.
- Models and types: `V0/agent_memory_server/models.py`.
- Vector abstraction: `V0/agent_memory_server/memory_vector_db.py`, `memory_vector_db_factory.py`.
- Surfaces: `V0/agent_memory_server/api.py`, `mcp.py`, `cli.py`.
- Scope and auth: `V0/agent_memory_server/filters.py`, `auth.py`.
- Background work and migrations: `V0/agent_memory_server/docket_tasks.py`, `tasks.py`, `migrations.py`.
- Tests: `V0/tests/test_forgetting.py`, `test_extraction*.py`, `test_working_memory_*.py`, `test_contextual_grounding*.py`, `V0/tests/integration/`.
- Benchmark harness for the hosted product: `agent-memory-benchmark/`.

**Searches recorded for the negative claims**, run from `V0/`:

```sh
rg -l -i 'tombstone' agent_memory_server                                    # none
rg -n -i 'trust_state|verification_status|is_verified|needs_review|corroborat' agent_memory_server   # none
rg -n -i "'(pending|candidate|verified|unverified|rejected|approved|disputed)'|\"(pending|candidate|verified|unverified|rejected|approved|disputed)\"" agent_memory_server   # TaskStatusEnum.PENDING only, a background-task status
rg -n 'current_user[^:]' agent_memory_server/api.py | rg -v import          # the twenty Depends(get_current_user) parameters; nothing reads them
rg -n -w 'require_scope|require_role' agent_memory_server | rg -v 'def require'   # none
rg -n 'extracted_from=' agent_memory_server                                 # the extraction builder and the vector-store reader
rg -n -i 'extracted_from' agent_memory_server/memory_strategies.py agent_memory_server/extraction.py   # none: no prompt asks for it
rg -n -w 'update_last_accessed' agent_memory_server                         # the definition, two task registrations, and the search route's background task (api.py:853)
```

From the repository root, `rg -n -i 'agent_memory_server|agent-memory-server|V0' agent-memory-benchmark --glob '!uv.lock'` returns nothing: the harness has no adapter for this server.

## History

**2026-12-06** — [`843d2078830f7297882316efb1aae0fb7ae1481f`](https://github.com/redis/agent-memory-server/commit/843d2078830f7297882316efb1aae0fb7ae1481f) — two commits on, and `V0/` is byte-identical apart from its README. The README marks the server deprecated in favour of a separately built managed product, and a LongMemEval harness for that product was added; §1 and §10 say so. Three published claims were wrong at the old pin: thread summaries do record their source message ids ([§5](#5-memory-data-model)), `tests/benchmarks/` holds one migration-timing file, not Docker Compose definitions, and the source is 16,106 lines, not about 14,500. Added: no route reads `current_user`, and the role and scope dependencies have no caller. Unverifiable corpus superlatives removed. No mark moved.

**2026-09-25** — [`8683648f4756dd5ee5c0e600f5c22be4625f43dc`](https://github.com/redis/agent-memory-server/commit/8683648f4756dd5ee5c0e600f5c22be4625f43dc) — audited at the unchanged pin. The report described a scheduled forgetting pass without saying it is off: `forgetting_enabled` defaults to `False` and the age, inactivity and budget thresholds to `None` (`V0/agent_memory_server/config.py:485-490`), and `periodic_forget_long_term_memories` returns without scanning while the flag is off (`long_term_memory.py:2514-2516`). The description, §1, the pipeline diagram, §4's forgetting section, the frontmatter background field and the Fit list now say so, and the corpus superlatives about the policy are removed. No mark moved.

**2026-09-15** — [`8683648f4756dd5ee5c0e600f5c22be4625f43dc`](https://github.com/redis/agent-memory-server/commit/8683648f4756dd5ee5c0e600f5c22be4625f43dc) — two commits on, 2026-08-18, both documentation: the published Pages site was retired and restored as an Agent Memory landing, and README links point at `V0/docs/`. Screened before reading: one auto-run surface (`.devcontainer/devcontainer.json`), three build-time execution points and two unpinned surfaces; nothing was installed or run. The code is unchanged, so this reading is a producer test of the first reading's marks at the new pin. `scope_enforced` is withdrawn: namespace and user filters are optional and caller-supplied, the authenticated user never constrains a query, auth defaults off, and an empty namespace-filtered semantic search is retried without the namespace. `negative_eval` is added and was missed: a committed test asserts a deleted session is absent from the listing it was present in.

**2026-07-27** — [`886437963dc02289e828872f0ae21fdaa734c337`](https://github.com/redis/agent-memory-server/commit/886437963dc02289e828872f0ae21fdaa734c337) — first reading.
