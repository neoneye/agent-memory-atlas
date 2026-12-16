---
title: "AutoBot"
eyebrow: "Six memory stores inside a self-hosted AI platform"
description: "A self-hosted AI platform whose facts and trajectories reach every prompt through a per-user filter, while per-turn extraction fails and forget skips facts."
root: ../..
page_kind: system
source_name: "mrveiss/AutoBot-AI"
source_url: https://github.com/mrveiss/AutoBot-AI
archive_name: "mrveiss--AutoBot-AI"
revision: 004e415263629e377f6f8e6b0e30f2169f00b295
revision_url: https://github.com/mrveiss/AutoBot-AI/commit/004e415263629e377f6f8e6b0e30f2169f00b295
analyzed_at: 2026-12-16
licence: "Apache-2.0"
size: "1,199,185 lines of Python outside tests across the monorepo; the memory stores, filters, routes and tasks read here are about 21,200 of them"
activity: "32,984 commits to the pin by 16 contributors, three of them bots, 26 June 2025 – 16 December 2026"
tests: "54,255 Python test functions in 4,757 test files"
capabilities: "trust_state, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "a fact's verification_status and research collection are read by one serving predicate that withholds rejected, quarantined and removal-pending facts from chat grounding | autobot-backend/knowledge/serving.py:57-105, 150-168, 219-231, 286-306; autobot-backend/knowledge/quarantine.py:79-81, 177-213; autobot-backend/knowledge/search.py:222, 328; autobot-backend/services/research/orchestrator.py:106-126, 156-199 | `SERVING_TRUST_WHERE` excludes `verification_status: rejected` store-side and `serving_verdict` re-checks every hit in `KB.search`; research claims land with `collection` set to the quarantine collection and `_promote_fact` flips it to the promoted collection with `verified` only on corroboration; `superseded_pending` withholds a fact whose removal awaits approval. Producers: the verification reject route, `POST /research` and the knowledge sync | knowledge/quarantine_test.py:51-77, 160-185 | the Essential Context block drops quarantined and superseded facts and never consults `verification_status` or the validity window, so a rejected fact the reader may see reaches every prompt; `unverified` and `pending_review` are served by a one-line seam (`UNDECIDED_TRUST_STATES_SERVE = True`)"
  scope_enforced: "every knowledge read that grounds a chat turn filters by the turn's principal, and chat trajectories by user and tenant | autobot-backend/knowledge/search_filters.py:459-498, 575-590; autobot-backend/memory/essential_story.py:154-169, 347-366; autobot-backend/chat_workflow/tiered_context_sources.py:216-248; autobot-backend/services/rag_visibility.py:50-60; autobot-backend/memory/trajectory_store.py:80-85, 437-446, 469-476 | `principal_for_identity` builds the principal from the session's stamped user and org, `filter_for_principal` keeps only facts that principal may read, and the Essential Context generator applies it to every scan page before ranking; the RAG service applies it to every leg. Trajectories carry `user_id` and `tenant_id` in the vector `where` with a client-side backstop. The SQLite store raises `OwnerScopeError` on a blank owner | autobot-backend/chat_workflow/essential_story_legacy_user_16665_test.py:48-59; autobot-backend/memory/general_storage_tenancy_test.py:61-88 | trajectory recall drops the user predicate when the session carries no `user_id`; MCP `memory.verbatim_search` passes `UNSCOPED_ALL_USERS` on purpose"
  audit_log: "memory privacy mutations and approved fact removals are rows in the Postgres audit_logs table, hash-chained and never purged by retention | autobot-backend/api/memory_privacy.py:170-200, 227-245, 271-295; autobot-backend/services/audit_logger.py:228-262; autobot-backend/services/audit/store.py:1-55; autobot-backend/knowledge_sync_replacement.py:103-115 | each privacy route awaits `audit_log` with `memory.privacy.forget`, `forget_everywhere` or `amend`, the acting user, the target user and the resource; the logger maps the entry to a canonical `AuditEvent` stored as an `audit_logs` row sealed into a keyed-MAC hash chain; retention trims only the Redis projection. `execute_sync_removal` keeps a fact whose audit row fails | unknown | no content before or after is kept; the agent's fact writes, `update_fact`, `delete_fact`, research promotion and the verification routes write no audit row; the table does not refuse UPDATE or DELETE"
  negative_eval: "the Essential Context block and the SQLite store are tested not to return another owner's memory from a populated set | autobot-backend/chat_workflow/essential_story_legacy_user_16665_test.py:16-59; autobot-backend/memory/general_storage_tenancy_test.py:61-88; autobot-backend/knowledge/quarantine_test.py:160-185 | `test_the_turn_user_gets_their_own_story_and_not_another_users` serves Alice's private fact and a system fact through `append_memory_context`, asserts Alice sees hers and Bob sees the system fact and not hers; `test_search_cannot_return_another_owners_entry` stores Alice's and Bob's rows and asserts Alice's search returns one row without `bob`; `test_a_rejected_fact_is_excluded` pairs with a verified positive control | the essential-story case replaces `get_facts_page` with a fixed page; no case covers a rejected fact on the Essential Context path or the transparency engine's trajectory branch"
stack_storage: "postgres, redis, chroma, sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Several: a knowledge-base fact (content plus a metadata JSON with provenance, owner, visibility, collection and serving flags), a scored chat trajectory, a verbatim turn chunk, a memory-graph entity with an owner, observations and relations, a working-memory key, and a SQLite memory entry"
  storage: "Postgres knowledge_facts as system of record with Redis hash and ChromaDB projections; ChromaDB collections for trajectories and verbatim chunks; RedisJSON entities for the graph; Redis for working memory; SQLite for the general manager; Postgres audit_logs for the audit trail"
  retrieval: "An always-loaded Essential Context block of up to 800 tokens ranked over the whole readable store by quality_score plus bounded usage and recency boosts, cached per model, principal and ACL epoch; hybrid vector and BM25 RAG over facts with reranking and a serving predicate; top three similar high-reward trajectories; owner-scoped graph lookups on MCP"
  write: "Background after each chat turn: verbatim chunks via Celery and a judged trajectory capture; a per-turn fact-extraction task that calls a method no class defines; explicit fact writes from uploads, connectors, the knowledge sync, the research endpoint, agent diaries and an agent tool whose ownership fields are replaced by the signed-in user"
  update_delete: "update_fact overwrites content and merges metadata; delete_fact removes the row and its projections; sync removals of stale file-sourced facts are proposed, withheld and deleted only on a human admin's approval; a per-user privacy API lists, forgets and amends across six stores that do not include the fact store; graph entities are invalidated with valid_to"
  scoping: "One principal filter on every knowledge read that grounds chat, including the Essential Context block; required user_id on the SQLite store and verbatim search; user and tenant predicate on trajectories; required OwnerScope on graph reads; MCP kb.search limited to non-private facts"
  integration: "Built into the platform's chat workflow; a read-only MCP server with kb and memory tools; REST routes for memory privacy, the graph, verification, research and approval gates"
  background: "Celery tasks per turn for verbatim writes and fact extraction; nightly trajectory consolidation at 04:00 UTC and fact pruning at 04:20 UTC, the latter inert until an epoch is configured; an incremental knowledge sync that proposes removals"
  trust: "One serving predicate withholds rejected, research-quarantined and removal-pending facts from chat grounding; unverified and pending_review are served; research claims are promoted only by a corroboration gate; a model-scored reward gates which trajectories are recalled"
  strengths: "A durable Postgres row ahead of rebuildable projections; one principal filter shared by RAG and the always-loaded block, failing closed with no user; a serving predicate applied store-side and again on every hit; removals of indexed knowledge gated on an interactive human; a hash-chained audit table; typed sentinels for the deliberately unscoped callers"
  risks: "The Essential Context block skips the serving predicate, so rejected facts reach every prompt of a reader allowed to see them; the per-turn fact extraction fails on every call; forget-everywhere omits the fact store and matches trajectories on agent_id, which no writer sets to a user; trajectory recall is unscoped for a session with no user_id"
---

## 1. Executive Summary

AutoBot is a self-hosted AI platform — chat, a RAG knowledge base, a fleet
manager and installable modules — whose memory is spread over six stores. The
knowledge-base fact store feeds an always-loaded *Essential Context* block and
the chat RAG search; a trajectory store recalls similar high-reward past turns;
verbatim turns, a Redis memory graph, working memory and a SQLite store sit
beside them. What is notable is that every knowledge read grounding a chat turn
passes through one principal filter and one serving predicate. What is weak is
that the always-loaded block takes the first and skips the second, per-turn fact
extraction calls a method no class defines, and the user-facing forget omits the
fact store.

The two shared rules carry most of the design. `filter_for_principal` decides
which facts a user may read and is called on the RAG legs, the chat citation
step and every page the Essential Context generator scans. `serving_verdict`
decides whether a fact may ground an answer at all: rejected, research-quarantined
and removal-pending facts are withheld, store-side in the vector `where` and
again on every hit `KB.search` returns.

Removals of stale knowledge are a person's decision. The incremental knowledge
sync deletes only the chunks it replaces itself; every other removal becomes an
approval, the facts are withheld while it is open, and only an interactive human
admin can approve it.

This report covers what stores, retrieves and corrects memory, and leaves the
rest of the platform out. Four marks: `trust_state`, `scope_enforced`,
`audit_log` and `negative_eval`. Section 9 names the three withheld.

## 2. Mental Model

A memory here is whichever row a store holds, and the stores give different
answers about how it becomes believed. A knowledge-base fact is believed on
write: `_apply_provenance_defaults` stamps `verification_status: unverified` and
`quality_score: 0.0` (`knowledge/facts.py:341-367`), and `unverified` is served.
Three states withhold a fact from chat grounding: `verification_status:
rejected`, a `collection` equal to the research quarantine, and
`superseded_pending` (`knowledge/serving.py:57-105`).

The research path is the state machine with a gate. `POST /research` fetches
sources, extracts claims and stores each one quarantined
(`services/research/orchestrator.py:106-126`). Only claims the synthesiser cited
are corroborated. `ClaimVerifier.corroborate` either returns verified, and
`_promote_fact` moves the fact to the promoted collection, or asks for human
review, and `_flag_contradiction` writes `contradicts` relations and marks it
`disputed` in quarantine (`orchestrator.py:156-199`). Nothing drains `disputed`.

A file-sourced fact dies by approval. When the knowledge sync finds a tracked
file gone or expired, `propose_removal` opens an approval and sets
`superseded_pending` on its facts; a human admin's approval deletes them, and a
rejection serves them again (`knowledge_sync_removal_proposals.py:143-221`).

A trajectory becomes recallable when a judge scores it at 0.7 or more, and a
nightly pass prunes rows below 0.4 or past 30 days
(`chat_workflow/trajectory_context.py:38, 133-189`;
`memory/trajectory_store.py:75-76`). A graph entity is valid until
`invalidate_entity` sets `valid_to` (`autobot_memory_graph/entities.py:424-454`).
Other facts, trajectories and verbatim chunks die by hard delete. No store keeps
a record of a rejected value.

```mermaid
%% caption: AutoBot's writers feed one fact store; research claims wait in quarantine, sync removals wait for a human admin, and the Essential Context block applies the principal filter but not the serving predicate that withholds rejected facts from RAG
flowchart TD
    subgraph WRITE["Writers"]
        direction TB
        R["POST /research<br/>claims quarantined"]
        U["Uploads, connectors,<br/>diaries, agent store_fact"]
        S["Knowledge sync<br/>file-sourced facts"]
        R ~~~ U ~~~ S
    end
    WRITE --> F[("knowledge_facts row<br/>+ Redis hash + Chroma")]
    R --> Q{"ClaimVerifier<br/>corroborate"}
    Q -->|"verified"| P["promoted collection"]
    Q -->|"needs review"| D["disputed,<br/>stays quarantined"]
    S -->|"file gone or expired"| SP["superseded_pending<br/>approval opened"]
    SP --> H{"Interactive<br/>human admin"}
    H -->|"approve"| DEL["delete, audit row<br/>per fact"]
    H -->|"reject"| F
    VR["Verification route<br/>reject"] -->|"status rejected"| F
    F --> ES["Essential Context<br/>principal filter,<br/>no serving predicate"]
    F --> RAG["Chat RAG<br/>principal filter +<br/>serving predicate"]
    ES --> PR["Every non-lightweight<br/>chat prompt"]
    RAG --> PR
    T["Chat turn complete"] --> X["extract_facts task<br/>AttributeError"]
    T --> TR[("trajectory<br/>user_id, tenant_id,<br/>agent_id=chat")]
    TR -->|"user and tenant where"| PR
    FG["forget-everywhere"] -.->|"six stores,<br/>not facts"| TR
```

## 3. Architecture

The memory code lives in the FastAPI backend, `autobot-backend/`. The fact store
is `knowledge/facts.py` and its siblings (`fact_stream.py`, `fact_projection.py`,
`fact_delete.py`), mixins composed into `KnowledgeBase`
(`knowledge/_composed.py`). The system of record is the Postgres table
`knowledge_facts` (`knowledge/fact_store.py:1-38`). The Redis `fact:<id>` hash
and the ChromaDB vector are projections; `_store_and_vectorize_fact` writes the
row first and lets it raise (`facts.py:731-760`).

The other stores are smaller. `memory/trajectory_store.py` and
`memory/verbatim_store.py` are ChromaDB collections.
`autobot_memory_graph/` keeps RedisJSON documents under `memory:entity:<id>`.
`memory/working_memory.py` keeps session keys in Redis.
`memory/storage/general_storage.py` is an SQLite table, `memory_entries`.
The audit trail is the Postgres `audit_logs` table, with a Redis projection
(`services/audit/store.py:1-20`). Approvals are Postgres rows behind
`ApprovalGateService`.

Background work runs on Celery. The chat workflow's stop hook enqueues
`memory.write_verbatim` twice and `memory.extract_facts` once per turn, then
captures the trajectory in process (`chat_workflow/stop_hook.py:61-105`).
Beat schedules `memory.consolidate_trajectories` at 04:00 UTC and
`memory.consolidate_facts` at 04:20 UTC (`celery_app.py:283-292`).

### Deployment and ergonomics

The memory cannot run alone: it needs Postgres, Redis with RediSearch and
RedisJSON, ChromaDB, a Celery worker and beat, and an embedding model, plus an
LLM for the trajectory judge and research corroboration. The documented install
is a one-line script that deploys the Service Lifecycle Manager, or a Docker
Compose file for evaluation. It can run fully local with Ollama. The Postgres
row is repairable by hand; the Redis and ChromaDB copies are meant to be rebuilt.
Without an ownership manager on the knowledge base the Essential Context block is
empty by design (`memory/essential_story.py:211-218, 352-356`).

## 4. Essential Implementation Paths

**Always-loaded context.** `append_memory_context` runs on every non-lightweight
turn with `TIERED_CONTEXT_ENABLED` at its default of false, and calls
`EssentialStoryGenerator().generate` with the turn's user principal, or `None`
when the session has no user (`chat_workflow/tiered_context_sources.py:216-248`).
A `None` principal raises inside `generate` and yields an empty story. The
generator scans the whole `fact:*` keyspace page by page, filters each page
through `filter_for_principal`, ranks the survivors, reads the top 200
bodies again and fills a 300 to 800 token budget (`essential_story.py:154-196,
347-366`).

**Chat RAG.** `_retrieve_knowledge_context` passes `session.kb_principal()` into
`conversation_aware_retrieve` (`chat_workflow/llm_handler.py:524-537`;
`chat_workflow/models.py:517-525`). The RAG service requires a principal and
applies `filter_ranked`, a wrapper over `filter_for_principal`, to every leg
(`services/rag_service.py:285-300, 381`; `services/rag_visibility.py:50-60`). The
semantic arm calls `kb.search` with `RESEARCH_QUARANTINE_FILTER`, which ANDs the
quarantine, `SERVING_TRUST_WHERE` and `SUPERSEDED_WHERE` clauses
(`advanced_rag_optimizer.py:400`; `knowledge/quarantine.py:79-81`), and
`KB.search` re-checks every hit (`knowledge/search.py:222, 328`).

**Trajectory recall and capture.** `_retrieve_trajectory_block` passes the
session's user and tenant (`llm_handler.py:316-329`). `capture_chat_trajectory`
scores the turn and stores it with `agent_id="chat"`
(`trajectory_context.py:133-189`), gated by `SELF_IMPROVEMENT_ENABLED`, on by
default (`autobot_shared/ssot_config.py:120`).

**Per-turn extraction.** `_async_extract_facts` constructs
`KnowledgeExtractionAgent` and awaits `agent.extract_facts_from_messages(...)`
(`tasks/memory_tasks.py:63-74`). No class in the tree defines that method. The
Celery task retries and then fails (`memory_tasks.py:270-310`).

**Sync removal.** `_remove_obsolete_knowledge` calls `propose_for_paths`
(`knowledge_sync_incremental.py:635-637`). Approval runs `execute_sync_removal`,
which refuses without a verified decider and writes an audit row before each
deletion (`knowledge_sync_removal_proposals.py:297-351`).

**Correction.** `update_fact` checks ownership for a non-admin caller, strips
ownership fields, then writes row, Redis and ChromaDB (`facts.py:1080-1145`).
`delete_fact` removes the row, the content-hash mapping and the vector
(`knowledge/fact_delete.py:51-127`). The privacy routes in `api/memory_privacy.py`
dispatch to `memory/transparency.py`.

**Integration.** The MCP server registers `kb.search`, `kb.get_document`,
`kb.list_categories`, `kb.list_tags` and the memory tools `memory.entity_lookup`,
`memory.timeline`, `memory.related`, `memory.path`, `memory.session_list`,
`memory.session_read` and `memory.verbatim_search`, all reads
(`mcp_server/autobot_server.py`, `memory_tools.py`, `memory_session_tools.py`).

## 5. Memory Data Model

The fact row has `id`, `content`, `metadata_json`, `content_hash`, `unique_key`,
`owner_id`, `source_session_id`, vector bookkeeping and source-liveness columns
(`models/knowledge_fact.py:34-98`). Most of the semantics sit in the metadata
JSON: `owner_id`, `visibility`, `organization_id`, `group_ids`, `shared_with`,
`collection`, `category`, `verification_status`, `superseded_pending`, the
provenance defaults and the injection-sanitising flags. Usage counters are
top-level Redis hash fields bumped by one Lua `HINCRBY` (`facts.py:282-292`).

Visibility is a designed model. `ingestion_visibility.py` stamps `system` only on
facts from trusted ingestion sites and keeps chat, diary, extraction and
transcript facts private (`knowledge/ingestion_visibility.py:5-21`). A write made
inside a caller scope has `visibility`, `source_type`, `shared_with`,
`organization_id`, `group_ids`, `access_level`, `owner_id` and `user_id` replaced
by the signed-in principal unless that principal is an admin
(`knowledge/write_scope.py:172-194`; `knowledge/ownership_index.py:25`). The
agent's `store_fact` tool writes inside such a scope
(`tools/kb_write_tools.py:1-64`). `collection`, `verification_status` and
`quality_score` are not on that list.

A trajectory carries `task_text`, `reward`, `outcome`, `agent_id`, `plan_id`,
`strategy`, `tenant_id`, `user_id` and a timestamp
(`trajectory_store.py:301-385`). A graph entity carries `type`, `name`,
`observations`, and metadata with `created_by`, `status`, `version`,
`valid_from` and `valid_to` (`entities.py:44-77`). `valid_from` is always the
creation instant.

Time is single-axis everywhere except the graph. A fact has a `timestamp` and an
`updated_at` that overwrites. The serving predicate reads `valid_from`,
`valid_to`, `valid_until` and `is_active` if present and fails closed on an
unparseable bound (`serving.py:203-231`); fact writers do not set them.

## 6. Retrieval Mechanics

The Essential Context block ranks the whole readable store. `_rank_ids` keeps a
slim `(id, quality, access_count, last_accessed)` record per eligible fact over
every scan page, sorts, and keeps the top 200 ids; `_read_bodies` scans again for
their bodies (`essential_story.py:172-196`). `get_facts_page` drops quarantined
and superseded facts (`knowledge/fact_stream.py:96-104, 146-159`). Nothing on
this path calls `is_servable`, so a `rejected` fact or one past its `valid_to`
is eligible.

The reinforcement is bounded by construction. The score is
`quality + weight * (usage_boost + recency)`, with usage normalised against the
busiest fact over the whole scan and recency halving every 30 days, so the
boost is at most twice the weight of 0.3 (`essential_story.py:134-147`). A
deterministic `fact_id` tiebreak keeps the order stable. The rendered story is
cached for five minutes under model, principal scope and the KB ACL epoch, which
every revocation replaces; a superadmin bypasses the cache so each root read is
audited (`essential_story.py:51-57, 277-286`).

The chat RAG path is hybrid. The optimiser runs semantic and keyword arms, fuses
them, reranks with a cross-encoder and drops results below 0.3
(`services/knowledge/service.py:247-340`). The RAG service consults semantic and
topic caches partitioned by principal and merges the indexed documentation
(`services/rag_service.py:400-500`).

Trajectory recall is scoped vector search: four times `top_k` candidates, the
`where` predicate, the backstop, then the reward floor (`trajectory_store.py:387-500`).
The result is framed as reference, not instructions, and given the lowest
priority and a 20 per cent share in prompt allocation (`llm_handler.py:562-623`).

## 7. Write Mechanics

Every fact write goes through one chokepoint. `store_fact` applies the caller
scope, then `sanitize_fact_content`, which neutralises injection patterns,
redacts credentials and records what it did (`facts.py:769-794`;
`knowledge/ingest_sanitize.py:96-131`). It deduplicates on a unique key, a hash
of the raw submission and a vector-similarity check at 0.92 by default, then
writes the row (`facts.py:462-519`). An exact re-write of a kept `rejected`
fact matches its content hash and returns `duplicate`, so the value stays
rejected (`knowledge/fact_projection.py:134-162`).

Writes from chat are background. The verbatim chunks and the extraction are
Celery tasks; the trajectory capture is an awaited judge call inside a task the
turn does not wait on (`chat_workflow/manager.py:3409-3436`). Extraction stores
nothing, as section 4 shows. `memory.update_graph` is registered and routed to a
queue, and no code enqueues it.

Fact consolidation is designed not to lose data. A fact is prunable only when
unprotected, low quality, never recalled, created after a configured epoch and
older than 180 days. An unset epoch makes the pass inert, and a circuit breaker
refuses a run that would prune more than 100 (`facts.py:295-326, 1409-1460`).

### Operational cost

No write blocks the reply. A verbatim chunk is retrievable once its Celery task
runs, usually seconds; a trajectory once the judge returns. On an Essential
Context cache miss the turn awaits two scans of the whole `fact:*` keyspace,
each page passed through the permission filter; a hit costs one Redis `GET`. The
story is appended after the stable system prompt, so a provider prefix cache
keeps the stable text (`llm_handler.py:740-762`). The per-turn read cost adds
one hybrid RAG search and one trajectory query. Nightly passes read up to 50,000
trajectories and 5,000 facts.

## 8. Agent Integration

The agent does not manage memory; the platform does. Context is injected
automatically, capture happens after the turn, and the model sees memory as
prompt text. The MCP server gives external agents read-only access: `kb.search`
under `non_private_where`, which admits a fact only when its visibility is
`system` or `public` or its access level is `general` or `autobot`, ANDed with
the quarantine and serving clauses (`knowledge/search_filters.py:369-382`;
`mcp_server/autobot_server.py:622-627`). The graph and session tools require an
authenticated owner and fail closed on stdio.

`ToolRegistry`'s `store_fact` writes through `agent_write_scope`, so the
metadata the model passes cannot set ownership or visibility, and a turn with no
signed-in user is refused (`tools/kb_write_tools.py:1-64`).

A compaction hook enqueues a pre-compaction snapshot of the session into the
verbatim store when context use reaches 85 per cent, with turn `-1` as the
sentinel (`chat_workflow/compact_hook.py:30`; `tasks/memory_tasks.py:180`).

Adapting this memory to another agent means adopting the platform. The stores
are importable modules, but each reaches for the platform's Redis databases,
settings and knowledge-base singleton.

## 9. Reliability, Safety, and Trust

**The always-loaded block skips the serving predicate.** It is scoped to the
reader and drops quarantined and removal-pending facts, but it never reads
`verification_status` or the validity fields (`essential_story.py:154-169`;
`fact_stream.py:96-104`). A fact an admin rejected with `delete_on_reject` off
leaves every RAG answer and keeps its place in the Essential Context block of
every reader allowed to see it.

**Forget-everywhere misses two things.** Its store map is verbatim, trajectory,
working, graph, retrieval-learner and general (`memory/transparency.py:12-19,
400`). Knowledge-base facts are absent, and they are what the Essential Context
block injects. The trajectory branch lists and forgets by `agent_id == user_id`
(`transparency.py:130-144, 529-541`), while chat capture writes
`agent_id="chat"` and workflow capture writes the plan's assigned agent
(`trajectory_context.py:178`; `orchestration/workflow_runner.py:406`). A user's
trajectories never appear in their list and a forget of one is refused.

**The extraction pipeline stores nothing.** The per-turn extraction's tests
replace `KnowledgeExtractionAgent` in `sys.modules` with a mock carrying the
missing method (`tasks/memory_tasks_test.py:91-125`). The suite passes and the
task raises in production.

**Trust.** `trust_state` is earned on the serving predicate: three discrete
states withhold a fact on every path into chat grounding except the one above.
`unverified` and `pending_review` are served on purpose, behind a constant the
code names as the open decision (`serving.py:57-70`). Any caller of `store_fact`
may set `collection`, `verification_status` or `quality_score`; a writer that
sets the quarantine value hides its own fact.

**Audit.** Privacy mutations and approved removals land in `audit_logs`, a
Postgres table sealed into a keyed-MAC hash chain whose retention leaves the
rows alone (`services/audit/store.py:1-20`; `services/audit/audit.py:348-358`).
The fact store's own mutations — agent writes, `update_fact`, `delete_fact`,
promotion, verification — write no row.

**Withheld marks.**

- *`tombstone` — withheld.* Reject either deletes the fact or sets
  `rejected` on the row, and delete removes the content-hash mapping with the row
  (`fact_delete.py:51-54`). The near-miss is the dedup in section 7: a kept
  rejected row absorbs an exact or near-duplicate re-write as a side effect of
  deduplication, and stops nothing once deleted or reworded.
- *`human_review` — withheld.* Two queues exist and neither gates a write.
  Sync removals wait in the approval queue, withheld from serving, and approve
  and reject both call `require_interactive_human`, which refuses service, run
  and device tokens and non-login JWTs; approve also requires the admin role
  (`knowledge_sync_removal_proposals.py:199-221, 324-362`;
  `api/approval_gates.py:356-419`; `api/approval_gates_approver.py:16-29`;
  `autobot_shared/auth/interactive_principal.py:107-122`). That reviews stale
  indexed knowledge going away, not a memory write becoming trusted. The
  verification queue, `GET /verification/pending`, lists `pending_review`
  facts, and no production code writes that value; connectors write their
  `verification_mode`, `collaborative` or `autonomous`, into the field
  instead (`api/knowledge_verification.py:61-63, 103-117`;
  `knowledge/connectors/base.py:593`). Approve and reject there take
  `verified_by` from the request body.
- *`bitemporal` — withheld.* Graph entities carry `valid_from` and `valid_to`,
  and `invalidate_entity` accepts a caller's `ended_at`. But `valid_from` is
  always the creation instant, the time an invalidation was recorded survives
  only in an `updated_at` the next write overwrites, and `get_entities_as_of`
  has no caller outside tests (`queries.py:402-441`). Facts carry one timestamp.

**Smaller defects.** `add_observations` wraps its own "Entity not found" in
`RuntimeError("Add observations failed")`. The session save's fallback checks
the message for "Entity not found" and so never creates the missing
conversation entity (`entities.py:379-422`; `chat_history/session.py:600-630`).
`revert_to_version` writes the Redis hash only, and `create_version` has no
caller but revert itself (`knowledge/versioning.py:204-262`). Trajectory recall
drops the user predicate when the session carries no `user_id`
(`trajectory_store.py:437-446`). MCP `memory.verbatim_search` reads every user's
chunks through `UNSCOPED_ALL_USERS` (`mcp_server/memory_tools.py:181-187`).

## 10. Tests, Evals, and Benchmarks

The tree is heavily tested and the memory tests are specific. I did not run
them. `chat_workflow/essential_story_legacy_user_16665_test.py` drives the
legacy Essential Context path with Alice's private fact and a system fact, and
asserts Bob gets the system fact and not hers, and that a turn with no user gets
nothing. `memory/general_storage_tenancy_test.py` stores two owners' rows in a
real SQLite file and asserts search, retrieve and delete stay inside the owner.
`tests/memory/test_trajectory_user_scoping.py` asserts the `where` clause and
the backstop. `knowledge/quarantine_test.py` drives the quarantine, rejected and
superseded clauses through an in-memory collection, each with a positive control.

The `_16665_test.py` and `_18820_test.py` files across `api/` and `knowledge/`
cover the principal filter and the serving predicate route by route.

**Where the suite cannot fail.** `tasks/memory_tasks_test.py:91-125` tests the
extraction helper against a mock of the method that does not exist.
`memory/memory_privacy_test.py` patches `_list_trajectory` to return canned
items (`:114, 134-137`), so the `agent_id` mismatch is never exercised. The
essential-story case replaces `get_facts_page` with a fixed page, so it asserts
the filter and not the scan; and no case puts a rejected fact on that path.

**Benchmarks.** `knowledge/rag_benchmarks.py` exists, and the project's own
audit describes it as a fake embedding over 20 synthetic documents. The
tiered-context A/B is recorded in `docs/research/tiered-context-ab-13689.md`,
and the flag was reverted to off on 10 August 2026 because the comparison had
run against test doubles (`llm_handler.py:752-756`). No paper describes this
memory. A search for `arxiv`, `bibtex`, `@article`, `@misc` and `doi.org` finds
research-agent code, domain allowlists, research notes, chat-citation UI files
and test fixtures, and there is no `CITATION.cff`.

## 11. For Your Own Build

### Steal

- **One read filter, called by every path that reaches a prompt.**
  `filter_for_principal` takes a principal or a typed system sentinel, raises on
  `None`, and is the only visibility decision RAG and the always-loaded block
  make.
- **One serving predicate in two layers.** A store-side `where` so withheld
  facts are never ranked, and a per-hit check after every search mode so a
  store-side bug cannot serve one.
- **Withhold, then ask.** A removal the system is unsure of marks the facts
  unservable and opens an approval; declining serves them again and nothing is
  lost.
- **Cache on the ACL epoch.** Keying the rendered context on a token every
  revocation replaces orphans a stale story at once instead of at TTL.
- **Make the owner a required argument.** `_require_user_id` raises on a blank
  scope and parks pre-migration rows under a reserved owner no write may use.

### Avoid

- **A context builder that applies the scope and forgets the status.** The
  always-loaded block is the read most likely to take one shared filter and
  miss the second; route it through the same `KB.search` gate or test it with
  a rejected fact.
- **A forget that enumerates stores by hand.** Derive the list from the writers,
  and match ownership on the field the writer sets.
- **Mocking the method under test into existence.** A `sys.modules` patch that
  supplies the missing attribute certifies the call shape, not the callee.

### Fit

This suits an operator who wants a whole self-hosted AI platform and accepts its
memory as a component. Multi-user deployments are designed for: the grounding
reads are per-user and fail closed. A reader who wants a memory library to embed
will not find one here, and a reader who needs a user's forget to reach every
fact the model is shown will have to add the fact store to it. The best ideas —
the shared principal filter, the two-layer serving predicate, withhold-then-ask
removal — are a few hundred lines each and transfer without the rest.

## 12. Open Questions

- Will the `UNDECIDED_TRUST_STATES_SERVE` seam be flipped, and does the
  Essential Context block join the serving predicate when it is?
- Is `extract_facts_from_messages` a rename that missed its caller, and on what
  date did the per-turn extraction last store a fact?
- How many trajectories carry an empty `user_id`, and so reach every unscoped
  recall?
- Does any route write `pending_review` that this reading missed, given the
  verification docstring names the librarian assistant as its writer?

## Appendix: File Index

- **Fact store and schema:** `knowledge/facts.py`, `knowledge/fact_store.py`,
  `knowledge/fact_stream.py`, `knowledge/fact_projection.py`,
  `knowledge/fact_delete.py`, `models/knowledge_fact.py`,
  `knowledge/_composed.py`, `knowledge/base.py`, `knowledge/documents.py`,
  `knowledge/versioning.py`, `knowledge/ingest_sanitize.py`,
  `knowledge/write_scope.py`, `knowledge/ingestion_visibility.py`.
- **Scope, serving and trust:** `knowledge/search_filters.py`,
  `knowledge/serving.py`, `knowledge/quarantine.py`, `knowledge/search.py`,
  `knowledge/ownership.py`, `api/knowledge_verification.py`,
  `services/research/orchestrator.py`, `services/research/routes.py`.
- **Review:** `knowledge_sync_removal_proposals.py`,
  `knowledge_sync_incremental.py`, `api/approval_gates.py`,
  `api/approval_gates_approver.py`.
- **Context injection:** `chat_workflow/llm_handler.py`,
  `chat_workflow/tiered_context_sources.py`, `chat_workflow/models.py`,
  `memory/essential_story.py`, `chat_workflow/trajectory_context.py`,
  `services/knowledge/service.py`, `services/rag_service.py`,
  `services/rag_visibility.py`, `advanced_rag_optimizer.py`, `api/chat.py`.
- **Other stores:** `memory/trajectory_store.py`, `memory/verbatim_store.py`,
  `memory/storage/general_storage.py`, `memory/manager.py`,
  `memory/working_memory.py`, `autobot_memory_graph/entities.py`,
  `autobot_memory_graph/queries.py`.
- **Write path and workers:** `chat_workflow/stop_hook.py`,
  `chat_workflow/manager.py`, `tasks/memory_tasks.py`, `celery_app.py`,
  `tools/kb_write_tools.py`.
- **Correction and audit:** `memory/transparency.py`, `api/memory_privacy.py`,
  `services/audit_logger.py`, `services/audit/audit.py`,
  `services/audit/store.py`, `api/memory.py`.
- **Integration:** `mcp_server/autobot_server.py`, `mcp_server/memory_tools.py`,
  `mcp_server/memory_session_tools.py`.
- **Tests:** `chat_workflow/essential_story_legacy_user_16665_test.py`,
  `memory/general_storage_tenancy_test.py`,
  `tests/memory/test_trajectory_user_scoping.py`, `knowledge/quarantine_test.py`,
  `tasks/memory_tasks_test.py`, `memory/memory_privacy_test.py`.

Paths are relative to `autobot-backend/` except `autobot_shared/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the repository root.

- `grep -rnE 'extract_facts_from_messages' --include='*.py' .` — the caller at `tasks/memory_tasks.py:69` and two mocks in its test (`:97`, `:113`); the only definition is the differently named private `_extract_facts_from_messages` in `agents/graph_entity_extractor.py:663`.
- `grep -rnE 'verification_status.{0,6}pending_review|"pending_review"' --include='*.py' autobot-backend | grep -vE '_test\.py|/tests/'` — the serving seam's `UNDECIDED_TRUST_STATES`, the verification reader and two docstrings, a grounding-conflict enum and resolution, and a skill-proposer response check; no writer of `verification_status`.
- `grep -rnE 'update_graph_task\.(delay|apply_async|s\()|send_task\(.memory\.update_graph' --include='*.py' .` — no match; positive control: `grep -nE '_ef\.delay|_wv\.delay' autobot-backend/chat_workflow/stop_hook.py` finds the three enqueues of the other two tasks.
- `grep -nE 'servable|serving|verification_status|valid_to' autobot-backend/memory/essential_story.py autobot-backend/knowledge/fact_stream.py` — only the `not_superseded` import at `fact_stream.py:23`; positive control: the same pattern matches 27 lines of `autobot-backend/knowledge/quarantine.py`.
- `grep -nE 'fact:|knowledge_facts|get_knowledge_base' autobot-backend/memory/transparency.py` — no match; positive control: `grep -nE 'MEMORY_STORES' autobot-backend/memory/transparency.py` finds the store tuple at `:400`.
- `grep -rnE 'agent_id=' autobot-backend/chat_workflow/trajectory_context.py autobot-backend/orchestration/workflow_runner.py` — `_CHAT_STRATEGY` and the plan's `assigned_agent`, the two production captures.
- `grep -rnE 'get_entities_as_of|\.create_version\(' --include='*.py' . | grep -vE '_test\.py|/tests/'` — the as-of method's definition and error log, an environment-registry docstring, and one `create_version` call inside `revert_to_version`.
- `grep -rniE 'tombstone|rejected_value|do_not_remember' --include='*.py' autobot-backend/knowledge autobot-backend/memory autobot-backend/autobot_memory_graph | grep -vE '_test\.py|/tests/'` — no match; positive control: the same pattern over `autobot-backend/services/agent_terminal` finds 13 lines about closed-session tombstones.
- `grep -rnE 'svc\.approve\(' --include='*.py' autobot-backend | grep -vE '_test\.py|/tests/'` — one call, `api/approval_gates.py:378`, behind `require_interactive_human`.
- `grep -rnE 'disputed' --include='*.py' autobot-backend | grep -vE '_test\.py|/tests/'` — the writer and its log line in `services/research/orchestrator.py:192, 195`; no reader.
- `grep -nE 'audit' autobot-backend/knowledge/fact_delete.py autobot-backend/services/research/orchestrator.py autobot-backend/api/knowledge_verification.py autobot-backend/tools/kb_write_tools.py` — two docstring uses of "auditable" in the orchestrator; `grep -nE 'audit_log\(|audit_record\(|emit_knowledge\(|record_fact_removal\(' autobot-backend/knowledge/facts.py` — no match; positive control: `grep -cE 'audit_log\(' autobot-backend/api/memory_privacy.py` counts 6.
- `grep -lnE 'rejected|verification_status' autobot-backend/tests/memory/test_essential_story.py autobot-backend/memory/essential_story_reinforcement_test.py autobot-backend/chat_workflow/essential_story_legacy_user_16665_test.py` — no match; positive control: `grep -cE 'private|visibility' autobot-backend/chat_workflow/essential_story_legacy_user_16665_test.py` counts 5.
- `grep -rliE 'arxiv|bibtex|@article|@misc|doi\.org' --exclude-dir=.git --exclude-dir=node_modules .` — research-agent code, domain allowlists, research and compliance notes, chat-citation UI files and test fixtures; `git ls-files | grep -i citation` finds no `CITATION.cff`.

## History

**2026-12-16** — [`004e415263629e377f6f8e6b0e30f2169f00b295`](https://github.com/mrveiss/AutoBot-AI/commit/004e415263629e377f6f8e6b0e30f2169f00b295) — 18,660 commits on. The headline risk was closed upstream: `6af004be6` (25 October 2026) scoped the Essential Context block and chat grounding to the turn's principal, `d8a2cba9d` (29 November) ranked the whole readable store. `02ca318f1` (19 October) added the serving predicate that withholds `rejected` facts, which the block does not call ([section 9](#9-reliability-safety-and-trust)). Sync removals wait for an interactive human admin (`9dc58a76b`, `8d4d8c255`); `human_review` is withheld, as removal review is not write review. The audit trail moved to a hash-chained Postgres table. Extraction and forget-everywhere are unchanged. The test figure counts functions in test-path files; the earlier file count included every file with a test function. Screened: the same three auto-run surfaces, 44 build-time execution points, 41 unpinned surfaces, 22 files inside the cooldown, `CLAUDE.md` as data; nothing installed or run.

**2026-09-30** — [`2b88c1c2e590b7a534574a6de72b8dcc1de6c92f`](https://github.com/mrveiss/AutoBot-AI/commit/2b88c1c2e590b7a534574a6de72b8dcc1de6c92f) — first reading, at the head of `main`, a commit from the same day. Four marks: `trust_state`, `scope_enforced`, `audit_log`, `negative_eval`. Screened before reading: three auto-run surfaces (`.claude/hooks/`, `.claude/settings.json`, `.vscode/settings.json`), 30 build-time execution points, 39 unpinned dependency surfaces and 50 dependency files inside the cooldown — every file in a depth-1 clone dates to the tip — with `CLAUDE.md` recorded as data. Read with `grep` and `sed`; nothing installed, built or run. The platform outside its memory stores is not covered.
