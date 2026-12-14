---
title: "MIRIX"
eyebrow: "Multi-agent typed memory"
description: "A multi-agent memory service: six typed tables behind a tested scope key, an optional Neo4j hypergraph read by user alone, and versioned skills."
root: ../..
page_kind: system
source_name: "Mirix-AI/MIRIX"
source_url: https://github.com/Mirix-AI/MIRIX
archive_name: "Mirix-AI--MIRIX"
revision: df4dacd7f8f5f27404da806c9aadbb5bd3514454
revision_url: https://github.com/Mirix-AI/MIRIX/commit/df4dacd7f8f5f27404da806c9aadbb5bd3514454
analyzed_at: 2026-12-14
licence: "Apache-2.0 in LICENSE and the package manifests; a CLA.md that no contributing guide or workflow invokes claims to withhold commercial use from contributors"
size: "109,454 lines of Python in 288 files under mirix/ and 78,088 lines of tests in tests/, in a 654-file repository; the optional graph layer is about 6,250 lines across neo4j_client.py, graph_memory_manager_v7.py (841), graph_retriever_v7.py (1,080), five reconsolidators, five retrieval policies, the frame extractor and the entity resolver"
activity: "429 commits from 12 April 2025 to 7 December 2026 under 19 author names; the 46 after 8cb06a6 merged the graph-memory research line and the skill-learning pipeline"
tests: "2,673 test functions in 123 files under tests/; CI runs four unit files and six integration files, the integration step with continue-on-error, and none of the scope-read, deletion-filter or skill-history suites; the Postgres and Neo4j integration files skip without a disposable database; none run for this reading"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "every flat document-memory read path, including the Redis index and the SQLite in-memory fallbacks, behind an authenticated principal; not the graph path | mirix/services/episodic_memory_manager.py:881, :921, :947 (Redis) and :995, :1038 (SQL), mirix/database/filter_tags_query.py:63-67, :111-120, mirix/database/redis_client.py:913-949, mirix/server/rest_api.py:610-648, :3632-3657 | each manager builds its query from `organization_id`, `user_id` and `apply_memory_filters`, which adds `is_deleted = false` and a `filter_tags.scope IN (...)` clause that matches nothing when the scope list is empty; Redis searches take the same arguments and every hit is re-checked against the database under the same filter. The middleware authenticates a JWT or API key on every private route and overwrites `X-Client-Id`/`X-Org-Id` with the verified principal; `_retrieval_user` returns nothing for another organization's user. With `MIRIX_ENABLE_GRAPH_MEMORY=true`, episodic and semantic retrieval goes through `graph_retriever_v7.py`, which filters on `user_id` and `is_deleted` only | tests/test_scope_read_consistency.py:427-446 (`test_bm25_scope_filtering`), :466-484 (`test_fuzzy_scope_filtering`), tests/test_security_regressions.py:78 (`test_verified_key_overrides_spoofed_routing_headers`), tests/test_multi_scope_access.py"
  negative_eval: "raw-memory search, cross-user search, the scoped fallbacks, deleted rows in five managers and the cache, and deleted skills — each beside a row that must remain | mirix/services/raw_memory_manager.py (`search_raw_memories`), mirix/services/*_memory_manager.py, mirix/database/redis_client.py:913 | `test_filter_tags_db.py` finds a raw memory under scope `test-ft` and asserts it absent under `other-scope`; `test_search_all_users.py` asserts user3 (other scope) and user4 (other organization) absent from a four-user search; `test_scope_read_consistency.py` asserts per manager a scoped id present and an unscoped id absent, a live id present and a deleted id absent, and that a stale Redis hit for a deleted row is dropped; `test_skill_history.py` asserts a soft-deleted skill absent from four search methods while a kept one is present. No case covers the graph read path | tests/test_filter_tags_db.py:344, :354, tests/test_search_all_users.py:408-411, tests/test_scope_read_consistency.py:388-389, :394-419, :445-446, :483-484, tests/test_skill_history.py:868-906"
stack_storage: "sqlite, postgres, redis, graph"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Six typed rows — episodic event, semantic concept, procedural skill, resource, knowledge-vault secret, core block — plus raw_memory evidence, verbatim conversation messages and sessions, and distilled skill experiences; skills carry a version history; with graph memory on, entity anchors and n-ary fact frames that cite episodic and semantic row ids"
  storage: "Postgres with pgvector, or SQLite with FTS5; Redis Stack as a search-capable cache; optionally Neo4j 5.23 or later for a per-user provenance hypergraph"
  retrieval: "Per-type search by embedding, BM25 or full-text, or string match, chosen by the caller; skills by BM25 and embedding fused by reciprocal rank; with graph memory on, episodic and semantic enter through hypergraph anchors and frames and Postgres fetches only the cited ids"
  write: "Queued — POST /memory/add enqueues turns for a worker that steps a meta agent, which routes them to specialist writer agents; with graph memory on, every episodic and semantic insert is also indexed into the hypergraph; task sessions feed a distiller and a curator that edit skills under a budget"
  update_delete: "Episodic and semantic replace is hard delete then insert; skills soft-delete and restore through recorded versions; with graph memory and conflict resolution on, a superseded semantic value moves into a prior_values list on the row; no deletion reaches Neo4j"
  scoping: "organization_id, user_id, client_id and a filter_tags scope on every flat read path including the cache, behind an authenticated principal; the graph path filters by user_id only"
  integration: "REST API, Python client, outbound MCP client, read-only React dashboard"
  background: "auto_dream through POST /memory/auto_dream and a skill-learning trigger on pending task sessions; with graph memory on it merges duplicate anchors and leaves rows alone, with it off an agent merges and hard-deletes up to 500 items per type"
  trust: "None on the six types; prior_values entries are labelled superseded or corrected as history, not as a filter; skill experiences carry importance and credibility scores"
  strengths: "Scope enforced across schema, flat queries, cache and fallbacks, with tests on each; an authenticated principal on every private route; a content-addressed skill history with restore; deleted rows tested absent beside live ones"
  risks: "The graph read path drops client scopes; deletion and erasure never reach Neo4j; the flat auto_dream can hard-delete a correction; credentials stored as plaintext in knowledge_vault; until November 2026 a bare X-Client-Id header chose whose memory a search read"
---

## 1. Executive Summary

MIRIX is a multi-agent memory service for assistants: a Postgres (or SQLite)
backend behind a REST API, with six typed memory tables — episodic, semantic,
procedural, resource, knowledge vault and core blocks — each written by its own
agent, and a meta agent that routes incoming turns to them. Notable: the scope
key is applied in the SQL, the Redis index and the fallbacks behind an
authenticated principal, and skills keep a content-addressed version history.
Weak: episodic and semantic correction hard-deletes, and the optional
Neo4j hypergraph reads by user alone, dropping the client scopes the flat path
applies.

The lineage is visible: `mirix/orm/` carries `sqlalchemy_base.py`,
`organization.py`, `block.py` and an actor-scoped `read()`, which is
[Letta](../letta/)'s shape, and `LICENSE` keeps Letta's copyright line. What
MIRIX adds is the typing — one table, one manager, one agent, one prompt per
memory kind — and a multi-tenant scope model stronger than Letta's.

**Graph memory is the MIRIX-2.0 layer, and it is off by default.** With
`MIRIX_ENABLE_GRAPH_MEMORY=true`, each episodic and semantic insert is indexed
into a per-user hypergraph in Neo4j: entities become anchors, each extracted fact
becomes an n-ary frame whose arms name the role each anchor plays, and every
frame cites the row ids it came from (`mirix/services/graph_memory_manager_v7.py:218`,
`:482`). Episodic and semantic retrieval then enters through the graph, and
`auto_dream` merges duplicate anchors instead of rewriting rows
(`mirix/services/auto_dream_manager.py:1399-1450`). This is the system
[arXiv:2611.12068](https://arxiv.org/abs/2611.12068) describes.

**The scope discipline is the reason to read this report, and its history shows
where it leaks.** Every flat read filters on the scope key in the query and in
the Redis index lookups, and the tests assert that a memory written under one
scope is absent under another. Commit `6ae9271` (15 July 2026) brought the SQLite
BM25 fallback and the fuzzy-match candidate loads, which had filtered on
`user_id` alone, onto the scoped base query. Commit `8025a1a` (9 November 2026)
made every private route authenticate its caller: before it, a bare
`X-Client-Id` header with no credential chose the client whose scopes a search
applied. The graph read path filters on `user_id` and `is_deleted` only, so
there the client's `read_scopes` do not apply (section 9).

**What is weakest is that nothing above the row can be trusted, and only skills
can be repaired.** There is no trust state, no confidence and no tombstone on
the six memory types. Episodic and semantic correction is
`episodic_memory_replace` or `semantic_memory_update`: a loop of `hard_delete`
followed by a loop of `insert`. Skills are the exception: every change writes a
`skill_version` row, a delete is soft, and a REST route restores any version.
With graph memory off, `auto_dream` lets an agent merge and hard-delete up to 500
items per type under a prompt that asks it to keep both sides of a conflict.

**Licence.** `CLA.md` §2c states that the agreement *"does not grant You or
Your employer any right to commercially use"* the project except as Yu Wang
permits in writing (`CLA.md:28-29`). `LICENSE` is Apache-2.0, whose §2 grants
every recipient the right to use, reproduce and distribute the work, commercial
use included, and §1 of the CLA itself describes the project as released under
an OSI-approved licence. The two texts disagree, and nothing in `CONTRIBUTING.md` or
`.github/workflows/` asks a contributor to sign the CLA. Where it is signed, §2b
gives one named person a perpetual, irrevocable, sublicensable licence to
commercialise each contribution. `pyproject.toml`, `setup.py` and the samples
package all declare Apache-2.0.

## 2. Mental Model

A memory in MIRIX is a **typed row that an agent decided to write**, and its type
is a routing decision made once, at write time, by a classifier agent.

The six types are not interchangeable:

| Type | What a row holds |
| --- | --- |
| `core` | A block of always-in-context persona or user text |
| `episodic` | An event — `occurred_at`, `actor`, `event_type`, `summary`, `details`, `source_refs` |
| `semantic` | A named concept — `name`, `summary`, `details`, `source`, `source_refs`, `prior_values` |
| `procedural` | A skill — `name`, `entry_type` (`workflow`, `guide`, `script`), `description`, `instructions`, `triggers`, `examples`, a semver `version`, and a version history |
| `resource` | A document or file reference |
| `knowledge` | A credential, bookmark or API key — `sensitivity` plus `secret_value` |

Several tables sit beside them rather than among them. `raw_memory` holds the
unprocessed task-context string, which is evidence rather than belief and not a
routing destination. `conversation_message` and `conversation_session` hold
verbatim turns, tool calls included. `skill_experience` holds lessons a
distiller extracts from task sessions, and `skill_version` and `skill_object`
hold every version of every skill. `retrieval_log` records reads.

**Sessions are routed by tag.** A `conversation` session is extracted into
episodic and semantic memory. A `task` session skips extraction and is stored
for skill learning: once enough task sessions are pending, a learning run
distils them into `skill_experience` rows and a curator agent creates, edits or
deletes skills under an edit budget, citing the experiences behind each change
(`mirix/services/skill_learning_trigger.py:1-19`).

`raw_memory` is a cheap instance of
[evidence before belief](../../patterns/evidence-before-belief/): the raw context
string is stored, embedded and searchable, so a bad extraction into
`semantic_memory` does not destroy the material it came from.

Two state machines run side by side, and only one of them remembers:

```mermaid
%% caption: episodic and semantic rows have two states and a hard delete between them; a skill writes a version for every change and comes back from a soft delete
stateDiagram-v2
    direction TB
    [*] --> Row: specialist agent writes
    Row --> Gone: replace or update tool<br/>hard delete + insert
    Row --> Gone: flat auto_dream merge<br/>hard delete
    Gone --> [*]
    [*] --> Live: skill_create<br/>version 1
    Live --> Live: skill_edit<br/>new version
    Live --> Deleted: skill_delete<br/>delete version, row kept
    Deleted --> Live: REST restore<br/>restore version
    Live --> Purged: REST hard delete<br/>history removed
    Deleted --> Purged: REST hard delete
    Purged --> [*]
```

An episodic or semantic row is never a candidate, never disputed, never
rejected — the vocabulary does not exist in the schema. The one exception is
semantic conflict resolution, which needs graph memory and a per-ingest
`source_meta`: a fact named `"<entity> / <relation>"` keeps its displaced values
in `prior_values`, each labelled `superseded` (section 5).

`semantic_memory.source` is a free-text string whose documented examples are
"book, article, or movie" (`mirix/orm/semantic_memory.py:67-68`). With graph memory on, `source_refs` adds structured
pointers to the ingest units a row came from (turn, chunk, `occurred_at`), and
the hypergraph's frames cite row ids, so provenance runs from fact to row to
ingest unit.

## 3. Architecture

Four services in `docker-compose.yml`, and a fifth behind the `graph` profile:

```mermaid
%% caption: a queued write fans out to six specialist agents; Postgres holds every row, Redis indexes four types, and Neo4j, when on, indexes episodic and semantic rows and fronts their retrieval
flowchart TD
    C["client or SDK<br/>JWT or API key"] --> API["FastAPI server :8531<br/>auth middleware"]
    D["React dashboard"] --> API
    API --> Q["message queue<br/>in-process or Kafka"]
    Q --> META["meta memory agent"]
    META --> SPEC["six specialist<br/>memory agents"]
    SPEC --> PG[("Postgres + pgvector<br/>or SQLite + FTS5")]
    SPEC --> R[("Redis Stack<br/>cache + search index")]
    SPEC -. "graph on" .-> NEO[("Neo4j<br/>anchors + frames")]
    API --> S["search and<br/>retrieve routes"]
    S --> R
    S --> PG
    S -. "episodic, semantic<br/>graph on" .-> NEO
    DREAM["auto_dream manager"] --> SPEC
    DREAM -. "graph only" .-> NEO
```

- **Persistence** is Postgres with `pgvector` (`ankane/pgvector:v0.5.1`) when
  `MIRIX_PG_URI` is set, and SQLite with an FTS5 virtual table otherwise.
- **Redis Stack** holds a searchable index per memory type and serves vector,
  text and recency queries, with Postgres as the fallback; every hit is checked
  against the database before it is returned (`mirix/database/redis_client.py:913-949`).
- **Neo4j** (5.23 or later, for `CALL (a, row) { ... }` subqueries) holds
  `V7Anchor` and `V7Fact` nodes when graph memory is on. Compose starts 5.26
  under `--profile graph` and requires `MIRIX_NEO4J_PASSWORD` to be set.
- **Background** is `auto_dream_manager.py`, run through
  `POST /memory/auto_dream`, and the skill-learning trigger, which fires after a
  task-session write, an explicit session close or a background sweep once
  enough task sessions are pending.

### Deployment and ergonomics

Deployment is expensive. `docker compose up` brings up Postgres, Redis Stack,
the API server and the dashboard, and refuses to start until
`MIRIX_JWT_SECRET_KEY`, `MIRIX_PG_PASSWORD` and `MIRIX_REDIS_PASSWORD` are set;
every published port is bound to `127.0.0.1`. The first dashboard account
bootstraps, and later registrations need an administrator's token
(`rest_api.py:7959-7985`). An LLM API
key is required to store anything: every write goes through a meta agent and a
specialist agent, so there is no [zero-LLM capture](../../patterns/zero-llm-capture/)
path. Graph memory adds Neo4j, a separate driver install and a migration for
the provenance columns.

The store is inspectable by hand (it is SQL) and the dashboard renders it, but
repairing it by hand means writing SQL against six tables. Redis re-checks a
hit's id against the database, so a row deleted in SQL stays out, while a row
edited in SQL can still be served from the cached copy.

## 4. Essential Implementation Paths

**Ingest** — `POST /memory/add` enqueues the turns, in-process or on Kafka
(`QUEUE_TYPE`), for a worker that calls `server.send_messages` on the meta agent
(`mirix/server/rest_api.py:2946`, `mirix/queue/worker.py:156-330`);
`POST /memory/add_sync` runs the same step inline. `TemporaryMessageAccumulator`,
the screenshot and voice batching class with an image-upload gate, is exported
from `mirix/agent/__init__.py` and constructed nowhere in the tree.

**Routing and extraction** — the meta agent calls `trigger_memory_update()`
(`mirix/functions/function_sets/memory_tools.py:2652`) with a list of memory
types, which fans out to the specialist agents. Each specialist has its own
system prompt under `mirix/prompts/system/base/`.

**Write** — the specialist tools in `memory_tools.py`: `episodic_memory_insert`
(122), `episodic_memory_merge` (185), `episodic_memory_replace` (243),
`resource_memory_insert` (378), `skill_create` (1277), `skill_edit` (1423),
`skill_delete` (1973), `semantic_memory_insert` (2210), `semantic_memory_update`
(2308), `knowledge_vault_insert` (2405) and `finish_memory_update` (2950) as the
terminator. The three skill tools go through
`ProceduralMemoryManager.apply_skill_change` (`procedural_memory_manager.py:1051`).

**Graph index** — after a Postgres insert commits, `insert_event` calls
`V7GraphManager.process_memory` (`episodic_memory_manager.py:689-718`), which
extracts frames with a model call, canonicalises entity names against the user's
existing anchors, and merges anchors and `V7Fact` frames keyed by user
(`graph_memory_manager_v7.py:218-310`, `:482-600`). A failed graph write leaves
the row in place.

**Retrieval** — `list_episodic_memory()` (`episodic_memory_manager.py:802`) is
representative of the flat path: it takes `search_method`, `filter_tags`,
`scopes`, a date range and an optional `similarity_threshold`, tries Redis first,
and falls through to `_postgresql_fulltext_search()` (line 1207), the vector
path, or an in-memory BM25 on SQLite. With graph memory on, `GET /memory/search`
skips the flat episodic and semantic searches and calls
`GraphRetrieverDispatcher().retrieve_rows(query, user_id, agent_state)`
(`rest_api.py:4544`, `:5006-5013`). The agent-facing entry point is
`search_in_memory` (`mirix/functions/function_sets/base.py:85`), which stays on
the flat path.

**Correction/delete** — `episodic_memory_replace` reads every id, runs the merge
coverage gate, then calls `delete_event_by_id()` per id and inserts the new items
(`memory_tools.py:243-338`). `delete_event_by_id` (`episodic_memory_manager.py:398`)
evicts the Redis key and calls `hard_delete(session)` at line 412.

**Background** — with graph memory on, `auto_dream` defaults to `graph_only`:
it verifies candidate anchor pairs with a model and merges confirmed pairs by a
value union and edge rewiring (`auto_dream_manager.py:4-7`, `:1182-1214`). With it off,
the legacy pass fetches the newest 500 episodic events and up to 500 rows of
each other type and steps the `AutoDreamAgent` over them (`:433-467`, `:253-265`).

## 5. Memory Data Model

Every memory table carries the same scope trio: `organization_id` and `user_id`
from the mixins, `client_id` as an explicit foreign key, plus a `filter_tags`
JSON whose `scope` key is separately indexed (`ix_episodic_memory_org_filter_scope`).
That is four levels of boundary on every flat table.

**The hypergraph is keyed by user and nothing finer.** `V7Anchor` carries
`user_id` and `organization_id`, with a uniqueness constraint on
`(user_id, name_lower)`; `V7Fact` carries `user_id`, a predicate, role-typed arms,
literal values, an event `timestamp`, a `mentioned_at`, `created_at` and the cited
`memory_ids` (`graph_memory_manager_v7.py:436-455`, `:557-575`). No node carries a scope or a
client id, so two clients writing about one user share anchors.

**Bi-temporal validity is withheld, and the graph does not change that.** Frames
hold event time and mention time beside a creation time, and episodic rows keep
`occurred_at` beside `created_at`. The column's docstring reads
"Timestamp when the event occurred *or was recorded*", nothing expires a frame,
and no read path filters by either time. The retrieval policy uses them to
order results and to collapse near-duplicate episodes
(`retrieval_policy_v724.py:343-350`, `:456-461`). `neo4j_client.py:19-21` documents
`valid_at`, `invalid_at` and `expired_at` on an `EP_RELATES` edge that no code in
the tree creates, and nothing writes or reads them.

**`prior_values` is the nearest thing to supersession.** When graph memory is
on, a semantic insert named `"<entity> / <relation>"` with `source_meta` is
routed to `upsert_with_conflict_resolution` (`semantic_memory_manager.py:1089-1099`);
the meta-agent flag `enable_conflict_resolution` adds the prompt that asks for
that naming (`mirix/agent/meta_agent.py:160-175`). The
value with the later source order wins; the loser moves into `prior_values` with
its `source_refs`, a `moved_at` stamp and status `superseded`
(`:1371-1402`). Nothing passes `status="corrected"`, and no read path consults
the list. It is history inside a row that a hard delete removes with the row.

**The skill history is the one append-only record.** `skill_version` holds one
row per change with `change_type` (`baseline`, `create`, `edit`, `delete`,
`restore`), `parent_version_id`, `actor_kind`, `reason`, a curator `run_id` and
the sha256 of each versioned field; the content sits zlib-compressed in
`skill_object`, deduplicated per organization (`mirix/orm/skill_version.py:30-83`,
`mirix/services/skill_history.py:1-12`). Its foreign key cascades, so a hard
delete of a skill removes its history, and so does user, client or organization
erasure (`procedural_memory_manager.py:3136`, `:3179`). Section 9 weighs it
against `audit_log`.

`last_modify` on the other types is a JSON column updated in place on every
write. It records the last modification, not a history.

`knowledge_vault` stores `secret_value` — "the actual credential or data value" —
as a plain `String`, with a `sensitivity` column beside it
(`mirix/orm/knowledge_vault.py:75`). The value is embedded and indexed like every
other row, so a credential is reachable by semantic similarity.

## 6. Retrieval Mechanics

Flat retrieval is per-type and caller-selected: you name the memory type, the
search method and the field. Skills are the exception: their default is a hybrid
of BM25 and embedding lanes fused by reciprocal rank
(`mirix/services/skill_retrieval.py:32`).

The Redis path handles three shapes: `search_recent` (sorted by `occurred_at_ts`
for episodic), `search_vector` against a named embedding field, and `search_text`
over `["details", "summary"]`. All three take `user_id`, `organization_id`,
`filter_tags` and `scopes` as arguments that become index filter clauses, and
`_live_memory_documents` drops any hit the database no longer shows under the
same filter (`redis_client.py:950`, `:1093`, `:1235`, `:913-949`).

**The graph path is a different read with a different predicate.** It embeds the
query, finds the user's anchors by vector and exact name, collects the frames
around them, expands through Postgres to neighbouring rows of the same chunks,
and fetches the cited rows with `WHERE user_id = :u AND NOT is_deleted`
(`graph_retriever_v7.py:341-440`, `:780-872`, `:940-1037`). `scopes`,
`filter_tags`, `start_date` and `end_date` reach the flat path and are not passed
to `retrieve_rows` (`rest_api.py:5010-5013`). A frame whose cited rows are all
deleted is dropped (`graph_retriever_v7.py:514-521`). If the graph call raises,
the route falls back to the flat search, scopes included.

The failure mode to expect is over-recall. `limit` defaults to 50 and
`similarity_threshold` is optional and unset by default, and nothing decides that
a turn needs no memory — there is no
[gate on the expensive path](../../patterns/gate-the-expensive-path/).

## 7. Write Mechanics

Writes are **queued and LLM-mediated**, and both halves matter.

Queued: `POST /memory/add` returns once the turns are on the queue, and the
memory is retrievable after a worker has stepped the meta agent and each
specialist agent has written. With graph
memory on, each insert adds a frame-extraction call and Neo4j writes; the
project's own record of its runs puts ingest at 12.8 seconds a chunk without the
graph and 61.6 with it (`evals/RESULTS.md` at `0e2dbc2`).

LLM-mediated: every write goes through at least two model calls — the meta agent
choosing types, then each specialist agent choosing rows. A write is never cheap
and never possible offline.

Deduplication is advisory. `check_semantic_memory` and `check_episodic_memory`
(`memory_tools.py:2177`, `:341`) let an agent fetch rows by id before deciding,
but nothing requires it — that is the
[tool descriptions as policy](../../overview/#tool-descriptions-as-policy)
antipattern in its ordinary form.

**Correction is destructive, and part of the policy is a mechanism.** The flat
`auto_dream` prompt asks the model to keep both sides of an uncertain conflict
(`mirix/prompts/system/base/auto_dream_agent/experience.txt:8`). With graph
memory on, `enforce_merge_coverage` refuses an `auto_dream` replace or update
whose new text drops a number, date, month, word-number or multi-word proper
name found in the rows it deletes, and says so before anything is deleted
(`mirix/services/merge_coverage.py:81-122`). It applies to the `auto_dream`
agent only, outside the graph pipeline only when
`MIRIX_MERGE_COVERAGE_GATE` is set, and a single lowercase word stays
prompt-guarded.

### Operational cost

- **Synchronous?** No for `/memory/add`, yes for `/memory/add_sync`.
- **Lag?** A queue wait plus at least two model calls, plus frame
  extraction with graph memory on.
- **Whole-store passes?** The flat `auto_dream` loads up to 500 items per memory
  type and loads material it has processed before on every run; inside the
  graph pipeline its legacy path raises that to 10,000. The graph-only pass
  verifies at most 80 anchor pairs drawn from the semantic rows a request
  names; a final pass adds anchors never examined, up to 120 pairs and a
  60-pair repair round (`graph_reconsolidator_v719.py:1-17`).
- **Read path?** Bounded by `limit` per type; core blocks are always in context.

## 8. Agent Integration

The API is REST plus a Python client (`mirix-client`). MCP appears in
`mirix/functions/mcp_client/`, but it is an **outbound** client letting MIRIX's
agents call external tools, plus `mcp_marketplace.py` and `mcp_tool_registry.py`.
MIRIX does not expose its memory as an MCP server.

Agency over memory is total and unsupervised. The specialist agents insert,
update, replace and delete; `trigger_memory_update_with_instruction`
(`memory_tools.py:2577`) lets one agent direct another's rewrite; the curator
creates, edits and soft-deletes skills. No approval step sits on those paths.

`human_review` is withheld. `dashboard/src/pages/dashboard/Memories.tsx` renders
six memory types and sends no `POST`, `PUT`, `PATCH` or `DELETE`; it is a viewer.
The skill restore and hard-delete routes, and the episodic and semantic `PATCH`
routes, are REST calls a person or an integration makes after a write has
landed. No memory waits in a pending state for anyone.

## 9. Reliability, Safety, and Trust

Trust is not represented on the six types: no status field, no confidence, no
attestation, and `semantic_memory.source` is prose. `trust_state` is withheld.
The near-misses are elsewhere: `prior_values` labels displaced values
`superseded`, derived from source order and never read as a filter, and
`skill_experience.status` is a work queue (`pending`, `consumed`, and a
`superseded` written only by `mark_superseded`, which has no caller).

Prompt injection has a large surface, because the server accepts screenshots and
voice transcripts as message content. Text from any window a capture client
sends is read by a meta agent and by specialists holding `episodic_memory_replace`
and `knowledge_vault_update`. Captured screen content and user speech reach the
meta agent through the same message path, with no trust label on either.

**Multi-tenancy is the strong part of the flat path.** Four scope levels apply in
the SQL, the Redis queries, the SQLite fallbacks and the tests, with
`read_scopes` and `write_scope` distinguished on the client. Since `8025a1a`
(9 November 2026), middleware verifies a JWT or API key on every private route,
replaces the routing headers with the verified principal, and refuses any
mutation from a read-only client (`rest_api.py:563-648`). Before it,
`get_client_and_org` accepted `X-Client-Id` and `X-Org-Id` with no credential,
and `GET /memory/search` fell through to that header when authentication failed
(at `8cb06a6`, `rest_api.py:407-409` and `:3250-3258`).

**The graph path drops the client's scopes.** With graph memory on, a search for
a user reads every episodic and semantic row the graph cites for that user,
whatever its `filter_tags.scope` (`graph_retriever_v7.py:956`, `:969`, `:1003`,
`:1016`; `rest_api.py:5010-5013`). A read-only integration scoped to one
`read_scopes` list sees rows another client wrote under a different scope for
the same user. The organization boundary holds, because `_retrieval_user`
returns nothing for another tenant's user before any read (`rest_api.py:3632-3657`).
This is the same predicate drift `6ae9271` fixed in the SQLite fallbacks.

**Deletion does not reach the graph.** No erasure route and no memory manager
touches Neo4j. A deleted row's frames keep their predicate, anchor names and
literal values (dates, prices, counts), and anchors keep their names and name
embeddings; retrieval hides a frame once every row it cites is deleted
(`graph_retriever_v7.py:514-521`). `maintain_graph`, which sweeps references to
deleted rows, has no caller, though the `auto_dream_manager.py` docstring lists
structural maintenance as step 2 of the default flow (`graph_memory_manager_v7.py:613`, `auto_dream_manager.py:8-11`).

**`audit_log` is withheld, and the skill history is the near miss.** Every
create, edit, soft delete and restore of a skill writes a `skill_version` row in
the same transaction, carrying `change_type`, `parent_version_id`, a
server-set `actor_kind`, `reason` and `run_id`, and no statement updates one
(`mirix/orm/skill_version.py:30-83`, `procedural_memory_manager.py:1051`,
`:1601`, `:1655`, `:1733`). It records one of seven memory types: episodic,
semantic, resource, knowledge-vault, core and raw memory keep only an in-place
`last_modify`. Its rows have a delete path: `DELETE /memory/procedural/{id}` and
user, client or organization erasure remove them and leave no receipt
(`procedural_memory_manager.py:3136`, `:3179`). The tests at
`tests/test_skill_history.py:359`, `:395`, `:951` and `:1131` cover both halves.

**Data loss on the flat path is concentrated in `auto_dream` plus
`hard_delete`.** There is no soft delete on the memory-replace path, no
tombstone and no audit row for the six types. If a flat pass merges two events
badly, the originals are gone; `raw_memory` may still hold the source context,
but nothing links the deleted event back to it.

## 10. Tests, Evals, and Benchmarks

130 entries under `tests/`, and the emphasis is on boundaries and on the skill
pipeline: `test_multi_scope_access.py`, `test_filter_tags_db.py`,
`test_search_all_users.py`, `test_scope_read_consistency.py`,
`test_security_regressions.py`, `test_skill_history.py`, the skill-curator and
distiller suites, and an offline OpenAI-compatible fake server
(`tests/fakes/fake_llm_server.py`).

**This is where MIRIX earns `negative_eval`, several times over.**
`tests/test_filter_tags_db.py:344` finds a raw memory under scope `test-ft`, and
`:354` asserts it absent under `other-scope`. `tests/test_search_all_users.py:408-411`
asserts that user3 (another scope) and user4 (another organization) do not
appear in a four-user search. `tests/test_scope_read_consistency.py` asserts per
manager that a scoped id is present and an unscoped id absent (`:445-446`,
`:483-484`).

The same file asserts the deletion boundary the same way: a live row present and
a deleted row absent in BM25 and fuzzy search for five managers (`:388-389`), and
a stale Redis hit for a deleted row dropped (`:394-419`).
`tests/test_skill_history.py:868-906` asserts a soft-deleted skill absent from
four keyword-search variants, the recent list, the organization list and the count, while
a kept skill is present.

**The graph path has no case of that shape.** `tests/test_graph_owned_search.py`
asserts that the flat episodic and semantic searches are not called when graph
memory is on, and no test runs a graph search across two scopes.
`tests/test_security_storage_integration.py:94` and `:219` assert that graph
fetches hide deleted rows, and skip without a disposable Postgres and Neo4j.

CI runs four unit files and six integration files on push; the integration step
is `continue-on-error`, and none of the files above is in either list
(`.github/workflows/tests.yml:48-51`, `:74-86`).

**Two papers describe MIRIX.** [arXiv:2507.07957](https://arxiv.org/abs/2507.07957)
(Wang and Chen, submitted 10 July 2025), which the README links, describes the
six-type design, reports 85.4% on LOCOMO, and evaluates on ScreenshotVQA. No
ScreenshotVQA harness is in the tree. [arXiv:2611.12068](https://arxiv.org/abs/2611.12068)
(Huang, Zhang, Nan, Xia and Wang, submitted 9 November 2026), which the README
does not link, describes MIRIX-2.0: the provenance hypergraph, `auto_dream` and
skill distillation.

Its ablation is three configurations that add components in groups — M0 flat,
M1 graph, M2 graph with `auto_dream` — at 85.7, 88.4 and 91.4% on LoCoMo and
58.8, 70.0 and 72.6% on 300 LongMemEval-S questions. Its own limitations
section says the grouping does not isolate the individual components. `evals/GRAPH_MEMORY.md` names the same three switches, and the
LoCoMo and MemoryAgentBench drivers are committed.

**No scored result is committed to `main`.** The project's results record,
`evals/RESULTS.md`, was removed by `c6ff2ab` on 7 November 2026 and is reachable
at `0e2dbc2`. Its best LoCoMo graph run is 1380/1540 (89.61%); M0's 85.7% equals
its `ab_nograph_r1` row. No record in the history carries 91.4% or a 300-question
LongMemEval-S run. The commit names a `graph-research-archive` branch, and the
agent-task harness behind the ALFWorld, WebShop and MetaClaw-Bench tables went to
`skill-bench-public-repro` (`09bcca5`); neither branch is on the upstream.

**Three of the paper's stated settings differ from the committed harness.** The
paper judges LoCoMo and LongMemEval-S by majority of three gpt-4o-mini calls;
`evals/llm_judge.py:44-61` makes one call per question. The paper reports
user-memory results as single runs, while `RESULTS.md` measured same-config
reruns 9 to 15 questions apart on 1,540. The paper names `text-embedding-3-small`;
`mirix/embeddings.py:577-583` builds `OpenAIEmbedding` without a model argument,
and `RESULTS.md` records that every store it measured was therefore ada-002.

The test I would want before trusting the graph layer: one that writes a row
under scope A and another under scope B for one user, searches with
`read_scopes=["A"]` and graph memory on, and asserts the B row absent.

## 11. For Your Own Build

### Steal

- **Put the scope key in the cache query, and re-check cache hits against the
  database.** MIRIX passes `user_id`, `organization_id` and `scopes` into every
  Redis search call, then drops any hit the database no longer shows under the
  same filter, so a failed invalidation cannot leak a deleted row.
- **Test a boundary by asserting exclusion beside inclusion.** Create the row,
  query under a key that should not see it, assert the id absent and a control
  id present. MIRIX does it for scope, organization and deletion.
- **Resolve identity once, in middleware, and overwrite the routing headers.**
  `inject_client_org_headers` makes every downstream `X-Client-Id` read the
  verified principal's, so no route can re-derive identity from what the caller
  sent.
- **Version procedural memory like source code.** One transaction writes the
  skill row and a `skill_version` row whose fields are content-addressed objects,
  so every edit is recoverable and a restore is itself a recorded change.
- **Keep a raw-context table beside the typed ones.** `raw_memory` costs one
  table and makes a bad extraction survivable.

### Avoid

- **Do not add a second read path without the predicate.** The graph retriever
  takes `user_id` and nothing else, so the scope filter every flat path carries
  is absent exactly where the newest retrieval runs.
- **Do not index into a second store that deletion never visits.** Neo4j keeps
  a deleted row's entity names and literals, and the sweep that would repoint
  them has no caller.
- **Do not run a periodic pass that can hard-delete.** The flat `auto_dream`
  rewrites and deletes, and the coverage gate that refuses lossy merges is on
  only in the graph pipeline.
- **Do not store secrets in the same embedded, semantically searchable table as
  everything else.** A `sensitivity: 'high'` column that changes no code path is
  documentation.

### Fit

MIRIX suits a team building a *hosted, multi-tenant* assistant that has already
decided to run Postgres and Redis and wants the flat tenancy model right from
the start, with skills that need an edit history. The flat scope model, the
authentication middleware and the skill store are the parts worth taking.

It does not suit anyone who needs episodic or semantic memory to be correctable:
no trust state, no tombstone, and hard delete on the correction path. Turn graph
memory on only after adding the scope predicate to the graph read path and a
deletion path into Neo4j; without both, the layer the paper evaluates weakens the
two boundaries the flat path holds. Walk away if you cannot run four or five
services, or need any write to succeed without a model call.

## 12. Open Questions

- **Who calls `POST /memory/auto_dream` in the hosted product, and with
  `graph_only` set how?** The blast radius of the flat mode depends on it.
- **Is `raw_memory` cleanup scheduled anywhere?** `mirix/jobs/cleanup_raw_memories.py`
  deletes raw memories older than 14 days and says it should run nightly from
  cron or Celery beat; `POST /memory/raw/cleanup` runs it on demand, and nothing
  in the tree schedules it.
- **Does a row edited directly in SQL reach the Redis copy?** The id re-check
  catches deletions; whether a reconciliation job refreshes edited text was not
  established.
- **Which commit produced the paper's 91.4% and 72.6%?** The results record
  reachable in the history stops below both, and the branches the commits name
  are not published.
- **Is `secret_value` encrypted at any layer above the ORM** — in the hosted
  product, or by a Postgres extension in a deployment not represented here?

## Appendix: File Index

**Storage/schema** — `mirix/orm/episodic_memory.py`, `semantic_memory.py`,
`procedural_memory.py`, `resource_memory.py`, `knowledge_vault.py`,
`raw_memory.py`, `skill_version.py`, `skill_object.py`, `conversation_session.py`,
`retrieval_log.py`, `mixins.py`, `sqlalchemy_base.py`,
`scripts/migrate_add_graph_provenance_columns.sql`

**Auth and routes** — `mirix/server/rest_api.py` (middleware `:563-648`,
`_retrieval_user` `:3632`, search `:4339`, graph pass `:5006`)

**Graph memory** — `mirix/database/neo4j_client.py`,
`mirix/services/graph_memory_manager_v7.py`, `graph_retriever_v7.py`,
`graph_retriever_dispatcher.py`, `graph_reconsolidator*.py`,
`retrieval_policy_v72*.py`, `frame_extractor.py`, `entity_resolver.py`,
`evals/GRAPH_MEMORY.md`

**Skills and sessions** — `mirix/services/procedural_memory_manager.py`,
`skill_history.py`, `skill_retrieval.py`, `skill_learning_trigger.py`,
`session_experience_distiller.py`, `skill_experience_curator.py`,
`skill_experience_manager.py`, `conversation_session_manager.py`

**Write path** — `mirix/queue/`, `mirix/agent/meta_memory_agent.py`,
`mirix/agent/meta_agent.py`, `mirix/functions/function_sets/memory_tools.py`,
`mirix/services/merge_coverage.py`, `mirix/services/semantic_memory_manager.py`,
`mirix/prompts/system/base/`

**Retrieval path** — `mirix/services/episodic_memory_manager.py`,
`mirix/database/redis_client.py`, `mirix/database/filter_tags_query.py`,
`mirix/functions/function_sets/base.py`

**Background** — `mirix/services/auto_dream_manager.py`,
`mirix/agent/auto_dream_agent.py`, `mirix/prompts/system/base/auto_dream_agent/*.txt`,
`mirix/jobs/cleanup_raw_memories.py`

**API/SDK** — `mirix/functions/mcp_client/`, `mirix/services/mcp_tool_registry.py`,
`dashboard/src/pages/dashboard/Memories.tsx`

**Tests/evals** — `tests/test_filter_tags_db.py`, `tests/test_search_all_users.py`,
`tests/test_scope_read_consistency.py`, `tests/test_security_regressions.py`,
`tests/test_security_storage_integration.py`, `tests/test_graph_owned_search.py`,
`tests/test_skill_history.py`, `.github/workflows/tests.yml`, `evals/`

### Recorded searches

Run from the repository root at the pinned commit with `/usr/bin/git grep`.

- **The graph read path takes no scope.** `git grep -n -i -E 'scope|filter_tags' -- mirix/services/graph_retriever_v7.py mirix/services/graph_retriever_dispatcher.py`
  returns a comment at `:207` ("user-scoped"), a comment at `:838` and a
  `filter_tags->'source_meta'` chunk clause at `:842`, and no scope clause.
- **No deletion or erasure path reaches Neo4j.**
  `git grep -n -E 'get_neo4j_driver|neo4j_client|V7GraphManager' -- mirix`
  returns the driver module, `process_memory` and the uncalled `maintain_graph`
  in the graph manager, the retriever, driver start and stop in
  `rest_api.py:225-284`, the `auto_dream` graph pass and the two insert hooks in
  the episodic and semantic managers; no delete, replace or erasure path is
  among them.
- **`maintain_graph` and `_graph_memory_ids` have no caller.**
  `git grep -n -E '_graph_memory_ids|maintain_graph\(' -- mirix tests`
  returns their two definitions only.
- **Nothing writes the documented edge validity fields.**
  `git grep -n -E 'valid_at|invalid_at|expired_at' -- mirix tests evals scripts`
  returns the `neo4j_client.py:20-21` docstring and one unrelated OpenAI schema
  field.
- **Nothing passes a `corrected` status.** `git grep -n 'status="corrected"' -- mirix evals`
  returns only the docstring at `semantic_memory_manager.py:1305-1306`, and the
  one caller of `upsert_with_conflict_resolution` (`:1099-1112`) passes no
  status.
- **`mark_superseded` has no caller.** `git grep -n 'mark_superseded' -- mirix`
  returns the definition at `skill_experience_manager.py:898` and a docstring
  mention at `:11`.
- **`TemporaryMessageAccumulator` is never constructed.**
  `git grep -n 'TemporaryMessageAccumulator(' -- .` returns nothing at this pin
  or at `8cb06a6`.
- **No encryption in the knowledge vault.**
  `git grep -n -i -E 'encrypt|fernet|cipher' -- mirix/orm/knowledge_vault.py mirix/services/knowledge_vault_manager.py mirix/schemas/knowledge_vault.py`
  returns nothing.
- **No MCP server.** `git grep -n -E 'FastMCP|from mcp.server|@mcp.tool' -- mirix`
  returns nothing.
- **The dashboard memory page sends no mutation.**
  `git grep -n -i -E "method: *'(post|put|patch|delete)'|\.(post|put|patch|delete)\(" -- dashboard/src/pages/dashboard/Memories.tsx`
  returns nothing.
- **No contributing guide or workflow invokes the CLA.**
  `git grep -n -w 'CLA' -- . ':!CLA.md'` returns nothing.
- **No read path filters on `prior_values`.** `git grep -n 'prior_values' -- mirix`
  returns the ORM and schema fields, the column migration in `server.py:520`,
  a column projection at `semantic_memory_manager.py:905`, the writer at
  `:1371-1402` and prompt text; none is a `where` clause.
- **No graph test crosses two scopes.**
  `git grep -l -E 'enable_graph_memory|graph_pipeline' -- tests`, then
  `git grep -l -E 'read_scopes|scopes=' --` over those files, returns only
  `tests/test_graph_owned_search.py`, whose one scope is a single client's
  `read_scopes=["test"]` at `:14`.
- **No ScreenshotVQA harness or committed result.**
  `git grep -l -i -E 'screenshotvqa|screenshot_vqa' -- .` returns nothing, and
  `git ls-tree -r --name-only HEAD evals | grep -i -E 'result|metrics'` returns
  only `evals/organize_results.py`.
- **The committed judge makes one call.** `evals/llm_judge.py:44-61` defines
  `evaluate_llm_judge` with a single `chat.completions.create`, and
  `git grep -n -i -E 'majority|votes' -- evals` returns nothing.
- **Nothing in the tree schedules raw-memory cleanup.**
  `git grep -n -E 'delete_stale_raw_memories|cleanup_raw_memories' -- mirix scripts`
  returns the job module, its package docstring and the endpoint.
- **The upstream does not publish the named branches.**
  `gh api repos/Mirix-AI/MIRIX/branches/graph-research-archive` and
  `.../branches/skill-bench-public-repro` both returned 404 on 2026-12-14.

## History

**2026-12-14** — [`df4dacd7f8f5f27404da806c9aadbb5bd3514454`](https://github.com/Mirix-AI/MIRIX/commit/df4dacd7f8f5f27404da806c9aadbb5bd3514454) — 46 commits on, merged 7 December 2026. Screened at the new pin with the same counts as before. The skill version history was weighed for `audit_log` and withheld as partial, with a delete path ([section 9](#9-reliability-safety-and-trust)). Both marks stand; `scope_enforced` now names the graph path that drops scopes ([section 9](#9-reliability-safety-and-trust)). The previous reading missed that `8cb06a6` let a bare `X-Client-Id` header choose whose memory a search read, fixed in `8025a1a`. It also described `TemporaryMessageAccumulator`, constructed nowhere at either pin, as the capture path, and called `raw_memory` unpruned over a cleanup job present at both. "No test asserts a deleted value stays deleted" became false. Both papers, [arXiv:2507.07957](https://arxiv.org/abs/2507.07957) and [arXiv:2611.12068](https://arxiv.org/abs/2611.12068), now cited ([section 10](#10-tests-evals-and-benchmarks)). Census measured by one method at both pins. Read only; nothing installed, built or run.

**2026-09-15** — [`8cb06a62bbb7c478beb33dd4f2815696a72df482`](https://github.com/Mirix-AI/MIRIX/commit/8cb06a62bbb7c478beb33dd4f2815696a72df482) — ten commits on, the last merged 2026-08-20, adding about 18,000 lines. Screened before reading: two auto-run surfaces (`.cursorrules`, `.vscode/settings.json`), three build-time execution points and three unpinned surfaces, none inside the cooldown; nothing was installed or run. Two defects present at the previous pin were fixed after it, and the first reading missed both. `DELETE /users/{user_id}/memories` and `DELETE /clients/{client_id}/memories` performed cross-table hard deletes with no authentication or tenant check (fixed in `b115588`, with a 404 anti-probing follow-up in `9f7f8b4`). And the scope predicate the report praised as reaching the cache had not reached the SQLite in-memory BM25 fallback or the fuzzy-match candidate loads, which filtered on `user_id` alone, nor Redis searches given scopes without `filter_tags` (fixed in `6ae9271`, with a per-manager test). Both marks stand, now with evidence records. Added since the pin: procedural memory as versioned skills, verbatim `conversation_message` storage, a session distiller producing `skill_experience` rows with evidence and credibility, a curator that evolves skills under an edit budget, and `session_tag` routing between conversation and task memory. `auto_dream` is corrected from a periodic pass to one run through its endpoint or a procedural-mode trigger. Corpus-ranking sentences were removed.

**2026-07-29** — [`51f3342d5366b0e215439581f92e0323227146af`](https://github.com/Mirix-AI/MIRIX/commit/51f3342d5366b0e215439581f92e0323227146af) — first reading.
