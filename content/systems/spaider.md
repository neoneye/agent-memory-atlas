---
title: "SpAIder"
eyebrow: "A self-hosted Neo4j knowledge graph that retires updated facts by LLM verdict, per knowledge base"
description: "A self-hosted Neo4j memory server that extracts text into a per-KB knowledge graph, retires replaced facts by LLM verdict, and gates cross-KB merges."
root: ../..
page_kind: system
source_name: "Spaider-studio/spaider"
source_url: https://github.com/Spaider-studio/spaider
archive_name: "Spaider-studio--spaider"
revision: d7fec08f2a314ea5c30f88129ef3de23a3ece921
revision_url: https://github.com/Spaider-studio/spaider/commit/d7fec08f2a314ea5c30f88129ef3de23a3ece921
analyzed_at: 2026-12-15
licence: "AGPL-3.0-only for backend and frontend, Apache-2.0 for cli and the SDKs, each in its own LICENSE and agreeing with the manifests; no rider. Contributions are taken under a CLA that lets the maintainers sell a commercial licence"
size: "32,139 lines of Python in 114 modules under backend/app and 13,450 lines of TypeScript under frontend/src; the memory core is query_service.py (2,441 lines), graph_service.py (1,928), sleep_service.py (732), knowledge_pr.py (459), supersession.py (343), ingest_pipeline.py (345) and recall_service.py (170)"
activity: "94 commits from 17 June to 30 November 2026, 88 by one author and 6 by dependabot; backend 0.5.2 and spaider-cli 0.3.0"
tests: "582 test functions in 51 modules under backend/tests (15,751 lines), run in CI against a real Neo4j with SPAIDER_REQUIRE_INTEGRATION=1 so a missing database fails instead of skipping; 787 test functions across backend, cli, sdk and benchmarks"
capabilities: "bitemporal, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  bitemporal: "episode event time beside record time, both filtered by recall; edges carry valid and record intervals read together by as_of | backend/app/services/episode_store.py:56-66, :99, backend/app/services/recall_service.py:31-38, backend/app/api/v1/memory.py:37-52, :78-99, sdk/edge/spaider_edge/memory.py:268-281, backend/app/core/temporal.py:28-47 | an episode's occurred_at comes from the caller through POST /memory/episodes, the TypeScript SDK and the edge SDK's offline sync, and recorded_at is the server clock; recall applies since and until to occurred_at and as_of to recorded_at in one predicate. On RELATION edges edge_visible needs both valid_from..valid_to and recorded_at..expired_at to contain as_of. Limits: MCP remember takes no occurred_at, so agent episodes carry record time twice; on edges valid_from is the write clock except through an edges-only POST /ingest/graph, because EntityResolver.resolve rebuilds every edge without valid_from or valid_to (entity_resolver.py:307-323), and supersession closes valid_to and expired_at to the same instant | backend/tests/core/test_fast_paths.py:97-107 test_recall_filters, backend/tests/core/test_episodes_and_time.py:189-247"
  scope_enforced: "every graph, recall and MCP read, keyed on the KB id (agent_id) with a clearance ceiling | backend/app/services/graph_service.py:1189-1202 vector_search, :984-1040 get_subgraph, backend/app/services/recall_service.py:31-38, :135-147, backend/app/services/federation.py:42-48 policy_predicate, backend/app/api/v1/mcp_server.py:313-321 | the MCP key is bound to one KB in the ASGI wrapper and each tool is authorised on it; vector, fulltext and episode reads filter agent_id and clearance_level, and federation widens a read only through an approved grant whose node types and clearance the predicate applies | backend/tests/core/test_isolation.py test_traverse_cannot_walk_through_a_hidden_node, backend/tests/core/test_episodes_and_time.py:276-286 test_traverse_does_not_cross_into_another_kb, backend/tests/core/test_fast_paths.py:87-94"
  audit_log: "AuditEvent nodes in Neo4j, or spaider.workflow_events in ClickHouse when Kafka is configured | backend/app/services/audit_store.py:55-81, backend/app/api/v1/delete.py:80-99, backend/app/services/knowledge_pr.py:61-64, backend/app/services/ingest_pipeline.py:281-294, backend/app/services/purge_service.py:88-109 | record_event only CREATEs; node deletion records actor, node id and label; Knowledge PR open, apply, reject and revert record the actor; a synchronous ingest records counts and a node-id digest; KB erasure deletes the KB's events and leaves one kb_purged event. No code path SETs an AuditEvent. Limits: supersession, every sleep pass, Hebbian feedback, BYOV and Kafka ingest write no event; ingest events carry counts, not content; with Kafka set, ingest events go to ClickHouse while delete and KPR events stay in Neo4j | backend/tests/core/test_isolation.py:190-215 test_deleting_a_kb_erases_everything_and_leaves_one_tombstone"
  human_review: "Knowledge Pull Requests, the only path by which one KB's nodes enter another | backend/app/services/knowledge_pr.py:68-104, :219-222, :260-291, backend/app/api/v1/federation.py:74-101, backend/app/core/authz.py:61-67, cli/src/spaider_cli/lib/clientkeys.py:67-69 | a proposal waits as status open, outside the target KB, until a principal with kb.manage on the target applies it; the proposer is refused unless an org admin; approved_by is the authenticated principal. The MCP server registers no KPR verb, and the key spaider mcp add issues is a contributor on one KB, which can neither propose (needs read on the source and write on the target) nor approve. Limits: an org admin approves their own proposal, a steward service account an operator creates passes, and writes inside a KB are never reviewed | backend/tests/core/test_federation.py:436-453"
  negative_eval: "recall, graph views, traversal and the device snapshot, against clearance, KB and supersession | backend/tests/core/test_fast_paths.py:87-94, :313-322, backend/tests/core/test_isolation.py:90-134, backend/tests/core/test_episodes_and_time.py:276-299 | test_recall_hides_episodes_above_clearance writes a public and a secret note and asserts the low reader's recall and listing equal exactly the public one; the snapshot test seeds open, secret, superseded and archived nodes and asserts the list is exactly open; graph and stats views assert the secret label absent with the node count at 2; traverse skipping a superseded edge is paired with an as_of control that sees it. test_recall_excludes_archived_and_skills asserts an empty result with no control | test_recall_hides_episodes_above_clearance, test_snapshot_applies_clearance_and_skips_retired_nodes, test_graph_views_hide_nodes_above_clearance, test_traverse_skips_superseded_edges"
stack_storage: "graph, clickhouse, redis, sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Three kinds in Neo4j per knowledge base: an Episode holding raw text with event and record time; extracted entity nodes and RELATION edges; and a FACT node holding each ingested text verbatim, linked by MENTIONS to its entities. Sleep adds LESSON and SKILL nodes and compaction summaries"
  storage: "Neo4j 5 with APOC, a vector index on node embeddings, a hash-embedding vector index on episodes and one fulltext index; Redis for answer and extraction caches; ClickHouse and Kafka in the full profile for audit and analytics; Postgres for connector state; SQLite on an edge device"
  retrieval: "query: per-sub-question vector and fulltext seeds fused by RRF, an optional learned reranker, 1-hop expansion and an LLM verifier loop, then an LLM answer. recall: episode hash-vector search and node fulltext fused by RRF with no model call. Every arm filters KB and clearance; the node arms also drop superseded and archived nodes, the episode arm only compacted ones"
  write: "ingest_fact and /ingest/sync extract with an LLM while the caller waits; remember and /memory/episodes store text with no model and leave extraction to a sleep run; BYOV posts a ready graph. Every path ends in EntityResolver, a Neo4j MERGE and a background supersession pass"
  update_delete: "Per-KB supersession, off by default, marks an older edge and its FACT node superseded with valid_to and expired_at when an LLM judge says a new state assertion replaces it. Nodes are hard-deleted one at a time or with the whole KB; sleep archives idle nodes and prunes orphans"
  scoping: "Org, workspace and KB; agent_id on every node, edge and episode; five KB roles and a clearance level 1 to 5 per principal and per node; cross-KB reads through approved, expiring federation grants"
  integration: "Streamable-HTTP MCP server with nine tools, REST, Python and TypeScript SDKs, a CLI that writes a per-client key and a skill into seven coding clients, an edge SDK with offline SQLite, and a ROS 2 bridge"
  background: "Ten sleep passes under a per-KB Neo4j lease: extract, contradictions, fusion, decay, archive, prune, lessons, skills, compaction, ranker. Scheduled per KB, off by default; also on demand"
  trust: "superseded is a boolean filter and archived a decay status; nothing marks a fact candidate or verified; cross-KB merges wait for a steward; clearance withholds nodes from lower readers"
  strengths: "A cheap state-or-event gate before the supersession judge, with strictly-older candidates so one document cannot retire itself; scope, clearance and supersession applied on every read arm with populated negative tests; Knowledge PRs with per-field before values and order-independent revert"
  risks: "Supersession and scheduled sleep both ship off; a superseded sentence stays in its episode and is returned by recall; the resolver drops caller valid time; the per-KB write lock is per process; most automatic mutations leave no audit event"
---

## 1. Executive Summary

SpAIder is a self-hosted memory server for agents. It extracts text into a
Neo4j knowledge graph per knowledge base (KB) and serves it over MCP, REST and
SDKs. Its notable mechanism is ingest-time supersession: a cheap LLM gate asks
whether a new sentence is a current-state assertion, and only then a judge
picks which older facts it replaces. The weakness is reach. Supersession ships
switched off, and when on it never touches the raw episode, so the no-model
recall path still returns the replaced sentence.

The rest is unusually complete for a one-author project of five months. Scope
is an org, workspace and KB hierarchy with five roles and a clearance level
per node, and every read arm applies both. Cross-KB merges go through Knowledge
Pull Requests that a steward other than the proposer approves, with per-field
before values that make revert exact. CI runs 582 backend test functions
against a real Neo4j and fails when it is absent. The weakest parts are the
defaults and the edges of each mechanism: scheduled sleep is off, so episodes
written by `spaider.remember` are never extracted until someone runs it, and
the audit log covers deletes and merges but not supersession or consolidation.

**Licence.** The Contributor License Agreement is the issue: per
`CONTRIBUTING.md:15-19`, it grants the maintainers *"an additional, separate
license to redistribute your contribution under other terms"*, naming the
commercial licence and *"a relicense if the project's needs change"*. The
agreement's text is not in the tree; it says it mirrors the Apache ICLA. The
core is AGPL-3.0-only (`LICENSE`, `backend/LICENSE`, `frontend/LICENSE`), so
the maintainers may sell what a contributor may only share under copyleft
(`docs/licensing.md:5-9`). The CLI and SDKs are Apache-2.0.

## 2. Mental Model

A memory starts as an **Episode**: the verbatim text, its kind, an `occurred_at`
the caller may supply and a `recorded_at` the server stamps, status `new`
(`backend/app/services/episode_store.py:56-66`). Extraction turns the text
into entity nodes and RELATION edges and adds a **FACT** node holding the same
text, linked by `MENTIONS` to each entity, so a terse sentence the extractor
found nothing in is still retrievable
(`backend/app/services/ingest_pipeline.py:55-78`). The episode moves to
`extracted`, and later to `compacted` when a sleep pass folds it into a summary
episode (`backend/app/services/sleep_service.py:597-664`).

Nothing is a candidate. Every extracted node and edge is current on write.
A fact stops being current in one of three ways:

- **Superseded.** If the KB's `supersede` flag is on, a background pass asks
  an LLM whether the new sentence is a single-valued current state. If so, a
  judge reads up to ten strictly older edges sharing an endpoint and names the
  ones the new fact makes outdated. Those edges and the FACT nodes containing
  their source text get `superseded = true`, `superseded_by`, `valid_to` and
  `expired_at` (`backend/app/services/supersession.py:50-76`, `:150-216`). An
  entity's copied role description is cleared when no other live FACT supports
  it (`:84-100`).
- **Archived.** The sleep archive pass sets `status = 'archived'` on nodes that
  are low-energy, idle, used at most once and linked at most once
  (`backend/app/services/sleep_service.py:399-424`). Any later write that
  merges into the node sets it `active` again
  (`backend/app/services/graph_service.py:141`).
- **Deleted.** A person with the editor role deletes one node, or a KB owner
  erases the whole KB.

The flag is per KB and the design names the two settings: an *archive* KB keeps
"Idris was CEO" and "Priya is CEO" both current, a *working* KB keeps only the
newer (`docs/architecture.md:43-52`). The default for a new KB is archive:
`default_supersession` is `False` (`backend/app/config.py:310-313`).

The episode is outside that machine. `_MARK_CYPHER` marks edges and FACT nodes
and nothing else, and the episode filter on recall excludes only `compacted`
(`backend/app/services/recall_service.py:31-38`). The sentence a working KB
retired is returned by `spaider.recall` as an episode until compaction folds
it, and then the summary carries it.

```mermaid
%% caption: SpAIder retires a replaced fact on the graph and leaves the episode holding its sentence on the recall path
flowchart TD
  subgraph W [" "]
    direction TB
    w1["spaider.ingest_fact<br/>POST /ingest/sync"] ~~~ w2["spaider.remember<br/>POST /memory/episodes"]
  end
  W --> ep["Episode, status new<br/>verbatim text"]
  ep --> ext{"Extracted when?"}
  ext -->|"ingest_fact: now,<br/>caller waits"| graph
  ext -->|"remember: when a<br/>sleep run reaches it"| graph
  graph["Entities, RELATION edges,<br/>FACT node with the text"] --> flag{"KB supersede flag<br/>default off"}
  flag -->|"off"| keep["Older fact<br/>stays current"]
  flag -->|"on"| gate{"LLM: current state<br/>or event?"}
  gate -->|"event"| keep
  gate -->|"state"| judge["LLM judge over older<br/>edges sharing an endpoint"]
  judge --> sup["Edge and FACT node:<br/>superseded, valid_to,<br/>expired_at = now"]
  sup --> hid["Hidden from query,<br/>traverse, node recall"]
  hid ~~~ stale
  ep -.->|"never marked"| stale["Episode keeps the<br/>replaced sentence"]
  stale --> rc["spaider.recall episode arm<br/>until compaction folds it"]
```

## 3. Architecture

A FastAPI backend (`backend/app/main.py`) serves REST under `/api/v1` and a
streamable-HTTP MCP server, with Neo4j as the only memory store. The `lite`
compose profile runs the backend and Neo4j with Kafka, Redis, ClickHouse and Postgres unset
(`docker-compose.yml:131-150`). The `full` profile adds Kafka for async ingest,
scalable `backend-worker` processes, Redis, Postgres for connector credentials,
ClickHouse for audit and analytics, Kong and the Next.js Studio
(`docker-compose.yml:24-276`). Airflow is optional, for a fleet-wide weekly
consolidation DAG (`backend/airflow/dags/graph_maintenance_dag.py`).

Retrieval runs inside Neo4j: a vector index on node embeddings, an episode
vector index over a deterministic hash embedding, and one fulltext index shared
by every KB (`backend/app/core/fulltext.py:1-18`). Each KB is a `SystemAgent`
node; tenancy is `(:SystemAgent)-[:IN_WORKSPACE]->(:Workspace)-[:IN_ORG]->(:Org)`
(`backend/app/core/authz.py:159-175`).

Background work is a per-KB sleep cycle of ten passes under a lease node with a
heartbeat (`backend/app/services/sleep_service.py:35-38`, `:100-127`), run by
`REMSleepWorker` on each KB's `consolidation_interval_hours`
(`backend/app/workers/rem_sleep_worker.py:1-30`), by `POST
/agents/{id}/sleep`, or for compaction alone by the `spaider.compact` tool.

The edge SDK keeps episodes in SQLite on a device, recalls offline and pushes
unsynced rows to `/memory/episodes` in order (`sdk/edge/spaider_edge/memory.py:16-31`,
`:268-295`).

### Deployment and ergonomics

`spaider init` asks for an LLM provider, starts the Docker stack, creates a KB
and registers an MCP client (`README.md:25-36`). Neo4j is mandatory, and an LLM
is needed to extract, to answer `spaider.query` and to supersede. With Ollama
the whole stack runs locally. Storing an episode needs no model at all. The
store is a graph database, inspectable through the Studio and a read-only
Cypher route for org admins on a single-org instance
(`backend/app/api/v1/query.py:241-283`), not a file a person can repair by hand.

## 4. Essential Implementation Paths

**Capture.** `spaider.ingest_fact` calls `ingest_text_sync`
(`backend/app/api/v1/mcp_server.py:476-511`), which runs
`IngestPipeline.ingest_text`: record the episode before any model call, extract,
attach the FACT node, resolve entities under `kb_write_lock`, write, then
`_finish` (`backend/app/services/ingest_pipeline.py:156-169`, `:189-207`,
`:298-313`). `spaider.remember` writes an Episode and returns
(`mcp_server.py:431-447`). `POST /ingest` queues to Kafka or an in-process job
queue (`backend/app/api/v1/ingest.py:273-320`).

**Extraction.** `SemanticCompressor.extract` sends
`backend/app/prompts/compressor_system.txt` to the configured model and caches
the parsed payload in Redis by a hash of the text
(`backend/app/services/compressor.py:441-475`, `:505-606`). `EntityResolver.resolve`
merges new nodes into existing ones by embedding and fuzzy label, then rebuilds
every edge onto canonical ids (`backend/app/services/entity_resolver.py:122-148`,
`:307-323`).

**Write.** `write_graph_batch` MERGEs nodes and edges keyed on `(id, agent_id)`
and stamps `created_at`, `recorded_at` and `valid_from = coalesce(row.valid_from,
$now)` on a new edge (`backend/app/services/graph_service.py:586-609`).

**Supersession.** `_finish` spawns `resolve_supersession` after the write, so
ingest latency excludes it (`ingest_pipeline.py:275-280`). It reads the KB flag,
classifies each distinct sentence with `_is_state_update`, and for each state
edge runs the candidate query, the judge, `_MARK_CYPHER` and
`_NEUTRALIZE_CYPHER` concurrently (`supersession.py:219-343`). A failed model
call leaves the edge unchecked for the sleep `contradictions` pass to retry
(`:254-274`; `sleep_service.py:340-374`).

**Retrieval.** `QueryService._query_nl_impl` is the `spaider.query` path: cache
lookup keyed on question, KB, clearance and a write generation; vector and
fulltext seeds per sub-question fused by RRF; an optional learned rerank;
1-hop expansion; an LLM verifier loop; and an LLM answer
(`backend/app/services/query_service.py:1387-1715`). `RecallService.recall` is
the `spaider.recall` path with no model call
(`backend/app/services/recall_service.py:69-170`).

**Update, delete, correction.** `DELETE /node/{id}` detach-deletes one node and
its `NodeVersion` rows and records an audit event
(`backend/app/api/v1/delete.py:35-102`, `graph_service.py:1340-1360`). `DELETE
/agents/{id}` revokes roles and calls `purge_kb`, which runs twice with a pause
to catch writes already in flight (`backend/app/services/purge_service.py:88-109`).

**Background.** `SleepOrchestrator.run` executes the passes in order and saves a
report of counts (`sleep_service.py:218-280`).

**Integration.** `mcp_app` resolves the bearer token to a principal and binds
its KB in a context variable for the tool callbacks
(`mcp_server.py:778-817`). `call_tool` authorises each call at READ, WRITE or
MANAGE (`:313-321`).

**Tests.** `backend/tests/core/` holds the integration suites:
`test_isolation.py`, `test_federation.py`, `test_episodes_and_time.py`,
`test_fast_paths.py`, `test_ingest_pipeline.py` and `test_learning_loop.py`.

## 5. Memory Data Model

All memory is Neo4j labels. `SpaiderNode` carries `id`, `agent_id`, `label`,
`type`, `description`, `source_text`, `embedding`, `clearance_level`,
`energy_level`, `retrieval_count`, `status` and `superseded`. `RELATION` edges
carry `relation`, `agent_id`, `utility_weight` and the four time fields
(`backend/app/models/schemas.py:90-118`). Node ids are unique per KB, not
globally (`backend/tests/core/test_isolation.py:48-59`).

**Two clocks, applied unevenly.** On edges, `valid_from`/`valid_to` are world
time and `recorded_at`/`expired_at` are belief time, and `edge_visible` requires
both to contain an `as_of` instant (`backend/app/core/temporal.py:1-47`). The
extractor never produces a valid time: its prompt puts a `"temporal"` string
into properties, which nothing maps to `valid_from`
(`backend/app/prompts/compressor_system.txt:17`, `:28`). A caller can send
`valid_from` on BYOV edges, and the resolver drops it whenever the payload
contains a node, because it rebuilds each `Edge` from five fields
(`entity_resolver.py:307-323`). Only an edges-only `POST /ingest/graph` reaches
the write with it, since `resolve` returns a node-less payload unchanged
(`:147-148`). Supersession sets `valid_to` and `expired_at` to the same instant
(`supersession.py:69-70`). On episodes the split is real: `occurred_at` comes
from the REST body, the TypeScript SDK or the edge SDK's device clock, and
`recorded_at` is the server's (`episode_store.py:99`, `memory.py:37-46`).

**Scope.** Org, workspace, KB, with roles reader, contributor, editor, steward
and auditor mapped to `kb.read`, `kb.write`, `kb.edit`, `kb.manage` and
`kb.audit` (`authz.py:43-67`). Clearance is an integer 1 to 5 on principals,
nodes and episodes. Knowledge drawn from a clearance-3 episode is raised to at
least 3 (`ingest_pipeline.py:258-273`), and a query's answer episode takes the
highest clearance among the nodes it was built from
(`backend/app/services/learning.py:61-88`).

**Correction records.** `superseded_by` points at the replacing edge id. A
Knowledge PR keeps its whole diff on the `KnowledgePR` node and one `KPRChange`
per applied node or edge with each field's before and after
(`backend/app/services/knowledge_pr.py:337-345`). `NodeVersion` snapshots exist
behind `MEMORY_VERSIONING_ENABLED` (`graph_service.py:569-575`).

## 6. Retrieval Mechanics

`spaider.query` is hybrid and agentic. For each sub-question (decomposition is
a setting) it runs `vector_search` and `_fulltext_seed_search` in parallel and
fuses them by reciprocal rank (`query_service.py:1455-1467`). With
`memory_mode` on, a per-KB logistic-regression ranker fitted during sleep
reorders the seeds without adding or removing any
(`backend/app/services/recall_ranker.py:1-6`). Each loop iteration strips seeds
above the caller's clearance, expands 1 hop with `get_subgraph`, and asks an
LLM verifier whether the context suffices and what to search next
(`query_service.py:1502-1617`). The answer is cached in Redis under a key that
includes clearance and a generation bumped on every write and supersession
(`:560-566`; `ingest_pipeline.py:251-256`).

Every read arm filters scope, clearance and supersession in Cypher.
`vector_search` overfetches because the Neo4j vector index cannot pre-filter,
then keeps `agent_id`, not superseded and `status = 'active'`
(`graph_service.py:1145-1206`). `get_subgraph` drops a path through any node
above the ceiling and any superseded node or edge (`:984-1040`). Fulltext
queries carry a Lucene `agent_id:` clause as well as the Cypher filter, so a
busy KB cannot crowd a small one out of the shared index
(`backend/app/core/fulltext.py:15-18`).

`spaider.recall` fuses two lists by reciprocal rank, with no model call:
episodes by cosine over the hash embedding, and nodes by fulltext
(`recall_service.py:86-170`). The episode list is where a retired fact
survives, as section 2 describes. It also returns every past `spaider.query`
answer: `record_exchange` stores the question and the model's answer as
episodes of kind `query` and `answer`, and recall's default `kinds` is all of
them (`learning.py:82-88`, `recall_service.py:31-38`). The hash embedding
matches shared words, not paraphrase (`backend/tests/core/test_episodes_and_time.py:36-40`).

Injection is the client's choice. The `SKILL.md` tells a coding agent to call
`spaider.list_recent` and `spaider.query` at session start for non-trivial
work (`cli/src/spaider_cli/skills/spaider/SKILL.md:29-45`). `list_recent`
filters KB and clearance and not `superseded` (`mcp_server.py:513-532`).

## 7. Write Mechanics

**Hot path.** `spaider.ingest_fact` blocks the agent on one extraction call
and entity resolution; the write follows under the KB lock. Supersession runs
after the response in a spawned task: one classification per distinct
sentence, then one judge call per state edge that has candidates, bounded by
`supersession_max_concurrency` (`supersession.py:276-343`). The lag before a
replaced fact disappears is those two calls.

**Deferred path.** `spaider.remember` costs one Neo4j write and no model. Its
episode is extracted by the sleep `extract` pass, which takes episodes at least
`sleep_extract_min_age_seconds` (300) old (`sleep_service.py:282-298`). That
pass runs only when a KB has a nonzero `consolidation_interval_hours`, someone
calls `POST /agents/{id}/sleep` (`backend/app/api/v1/agents.py:584`), or someone runs `spaider sleep` (`cli/src/spaider_cli/commands/memory.py:65`). Every new KB
gets interval 0 (`config.py:291-294`, `agents.py:353-357`). On a default
install, remembered episodes are recallable by their words at once and become
graph knowledge only when a person runs sleep.

**Failure handling.** The episode is written before extraction, so a provider
outage loses nothing. The extract pass tells an outage from a bad input by
error text, stops the batch on an outage without spending attempts, and backs
off 300 s doubling for a bad input, marking it `failed` after three
(`sleep_service.py:56-63`, `:316-337`).

**Deduplication.** `EntityResolver` merges by embedding and label similarity.
Episodes dedupe on an idempotency key, by default the hash of KB, source and
text (`ingest_pipeline.py:144-145`). The sleep `fusion` pass merges near-
duplicate nodes (`backend/app/lib/consolidation.py:229-337`).

**Whole-store passes.** Decay rewrites `energy_level` on every node in the KB
per sleep run (`sleep_service.py:379-397`). Compaction reads up to 2,000 old
episodes and makes one LLM call per group (`:597-664`). The lessons pass makes
one call per answer marked wrong, and a verdict flipped to right deletes the
lesson (`:431-503`).

**Agent-generated content.** Nothing distinguishes a fact the agent asserts
through `ingest_fact` from one a person typed; `source` is a free string
defaulting to `claude-code-session` (`mcp_server.py:484`). The model's own
answers are stored as episodes, labelled by kind.

## 8. Agent Integration

The MCP server exposes nine tools: `query`, `list_recent`, `ingest_fact`,
`feedback`, `remember`, `recall`, `sleep_report`, `compact` and `status`
(`mcp_server.py:121-310`). The agent can write, recall and nudge Hebbian edge
weights. It cannot delete, supersede by hand, change its KB's settings or touch
federation; `status` says the settings are *"governed by a human operator in the
Studio"* (`:300-310`).

`spaider mcp add <client>` creates a service account per client with role
`contributor` on one KB (`cli/src/spaider_cli/lib/clientkeys.py:67-69`), so
`compact`, which needs `kb.manage`, is refused to it by default. The CLI writes
configuration for Claude Code, Cursor, opencode, Codex, VS Code, Gemini CLI and
Claude Desktop, and prints a snippet for Windsurf and Zed (`CHANGELOG.md:57-60`).

Nothing hooks session start or compaction. Context arrives only when the agent
follows the skill and calls a tool. Adapting the server to another agent is a
matter of pointing an MCP client at it; the REST API and SDKs cover the rest.

## 9. Reliability, Safety, and Trust

**Scope is the strongest part.** `authorize` is the one decision point and every
router dependency requires a principal (`authz.py:1-12`, `:200-212`). Denials
read the same whether a KB is forbidden or absent. Federation is a grant a
steward of the source approves, optionally narrowed by node type, relation type,
clearance and expiry (`backend/app/api/v1/federation.py:25-71`), applied by
`policy_predicate` on the read (`federation.py:42-56`). Raw Cypher is limited
to org admins on a single-org instance, run in a read transaction behind a
label allowlist (`query.py:241-283`).

**Human review is limited to merges between KBs.** A Knowledge PR records a
diff from the source and waits `open`; applying it needs `kb.manage` on the
target and a principal other than the proposer, unless the proposer is an org
admin (`knowledge_pr.py:219-265`). Apply checks every field's `before` against
the target and refuses a changed one, so a stale diff is re-reviewed (`:293-303`).
Revert restores each field unless a later KPR or a manual edit changed it, and
a node a later KPR relies on survives until that KPR is reverted
(`:349-459`). Inside a KB nothing waits: every write lands current.

**Supersession trusts one model call per edge.** The state-or-event gate and
the judge both run at temperature 0 on `supersession_judge_model` or the fast
model, and a parse failure counts as "not a state", the conservative side
(`supersession.py:128-174`). Candidates are only strictly older edges, so two
facts from one document cannot supersede each other
(`backend/tests/core/test_ingest_pipeline.py:186-205`). The judge's verdict is
final: `superseded` has no reviewer, and nothing restores an edge a wrong
verdict retired except a direct write.

**Concurrency.** `kb_write_lock` is an `asyncio.Lock` in a module dictionary,
one writer per KB *"inside this process"* (`backend/app/core/kb_lock.py:1-26`).
Only `ingest_text` and `ingest_payload` take it (`ingest_pipeline.py:308`,
`:322`). The Kafka worker, the BYOV batch route and the sleep extract pass call
`prepare_text`, `commit` or `commit_many` without it
(`backend/app/services/kafka_consumer.py:239`, `:322`;
`backend/app/api/v1/ingest.py:1414-1416`; `sleep_service.py:306-314`). The
operations guide scales `backend-worker` to N replicas (`docs/operations.md:87-90`).
Two writers can each resolve a new entity, find nothing and both create it,
which the lock's docstring names as the failure it exists to prevent.
The sleep lease is a Neo4j row lock and holds across processes
(`sleep_service.py:100-127`).

**Audit.** Covered in the `audit_log` record: deletes, KPR decisions, sync
ingests and erasure. Supersession, archive, prune, fusion and Hebbian updates
leave only counts in a sleep report or a log line. Stewards may append arbitrary
events through `POST /replay/events` (`backend/app/api/v1/replay.py:140-168`).

**Prompt-injected memory.** Extraction treats ingested text as data inside a
JSON-extraction prompt, and there is no provenance tier: a sentence an agent
ingests can supersede one a person wrote, if the judge agrees.

**Defaults that change the product.** The README's *"outdated facts retire"*
holds only on a KB someone switched to working memory, and *"a nightly sleep
cycle"* only on a KB given a cadence (`README.md:17-20`; `config.py:291-313`).

## 10. Tests, Evals, and Benchmarks

The backend suite is integration-heavy: fixtures start from a wiped Neo4j and
mount the real router with authentication on (`backend/tests/conftest.py:46-60`,
`:138-151`). CI sets `SPAIDER_REQUIRE_INTEGRATION=1`, so the database-dependent
cases fail rather than skip when Neo4j is missing (`.github/workflows/ci.yml:154-159`; `backend/tests/conftest.py:25-30`).

Negative cases are populated. `test_recall_hides_episodes_above_clearance`
asserts the low reader's recall equals exactly the public note
(`backend/tests/core/test_fast_paths.py:87-94`). The device snapshot test seeds
open, secret, superseded and archived nodes and asserts exactly `["open"]`
(`:313-322`). `test_traverse_skips_superseded_edges` is paired with an `as_of`
control that sees the edge (`test_episodes_and_time.py:289-299`). One case is
vacuous: `test_recall_excludes_archived_and_skills` asserts an empty result
with nothing in the KB that should match (`test_fast_paths.py:142-147`).

KPR coverage is thorough: exact revert, revert order, a manual edit surviving
revert, a stale diff refused, the author refused, an editor refused, and
concurrent approvals applying once (`backend/tests/core/test_federation.py:289-491`).
Supersession tests stub the judge to replace everything and assert the ordering
rules (`test_ingest_pipeline.py:186-205`). No committed test asserts that
`spaider.recall` withholds a superseded sentence.

**Benchmarks.** `benchmarks/reports/scorecard_acmeai_0.5.md` reports GEval
0.961 [0.89, 1.00] with SpAIder against 0.000 for `gpt-4o-mini` alone, on 16
private questions judged by `gpt-4o`. `COMPARISON_SYSTEMS.md` puts SpAIder,
Mem0 and Cognee within each other's intervals on the same corpus. It also shows
`spaider-native`, the system answering for itself as `spaider.query` does,
scoring 0.88 at 7,908 tokens a question against 0.97 at 568 for
`spaider-fixed`, where a shared reader answers from SpAIder's retrieval. The
per-row run files are not committed: `benchmarks/runs/` holds a `.gitignore`
and a `.gitkeep`, so the headline cannot be recomputed from the tree. The
architecture page's *"83 real business facts"* supersession result has no
artifact in the tree. `benchmarks/continual/ab_supersession.py` tells the
operator to toggle `SUPERSESSION_ENABLED`, a name no backend file reads; the
setting at this pin is `DEFAULT_SUPERSESSION`, applied to new KBs only. No
paper is cited.

## 11. For Your Own Build

### Steal

- **Gate supersession on a cheap state-or-event question.** Most sentences in
  a work log are events, and an event never invalidates anything. Asking once
  per sentence before searching for candidates removes most false updates and
  most judge calls.
- **Make candidates strictly older than the new fact.** Facts written together
  share a timestamp and cannot retire each other, and a slow judge cannot
  retire a newer fact.
- **Write the episode before the model call.** An outage costs a retry, not
  the observation, and outage errors should not spend an input's attempts.
- **Key the answer cache on clearance and a write generation.** A cached answer
  built from secret nodes never reaches a lower reader, and a write retires
  every cached answer for the KB without enumerating keys.
- **Record each merged field's before value.** Revert becomes exact and
  order-independent, and a later manual edit can be detected and left alone.

### Avoid

- **Retiring a fact in the index and not in the source text.** If raw text is
  also retrievable, the correction has to reach it, or one read arm serves
  what the other hides.
- **Shipping the correction mechanism off.** A default the README does not
  mention decides what most deployments believe.
- **A process-local lock guarding a multi-process writer.** Move the lock into
  the store or make entity creation an idempotent MERGE on a canonical key.
- **Rebuilding a model object field by field.** The resolver's five-field
  `Edge(...)` silently dropped the validity interval the API accepts.

### Fit

This suits a team that wants a self-hosted, multi-tenant knowledge graph with
real roles, clearance and governed sharing between KBs, and can run Neo4j and
an LLM. It is heavier than a coding agent needs for one person's notes, and its
correctness features need configuring: supersession and sleep must be switched
on per KB. Anyone who needs every correction reviewed should look elsewhere;
review here covers merges between KBs, not writes within one.

## 12. Open Questions

- Should supersession mark the source episode, or should recall drop an
  episode whose FACT node is superseded?
- Is `default_supersession = False` meant to stay the default, given the README
  leads with retiring outdated facts?
- Should `EntityResolver` carry `valid_from` and `valid_to` through, and should
  the extractor's `temporal` property set them?
- Will the Kafka worker and sleep extract take a cross-process lock, or will
  entity creation become idempotent?
- Will the benchmark run files and the 83-fact supersession evaluation be
  committed?

## Appendix: File Index

- **Storage and schema:** `backend/app/models/schemas.py`,
  `backend/app/core/schema.py`, `backend/app/core/temporal.py`,
  `backend/app/services/episode_store.py`, `backend/app/services/graph_service.py`.
- **Write path:** `backend/app/services/ingest_pipeline.py`,
  `backend/app/services/compressor.py`, `backend/app/services/entity_resolver.py`,
  `backend/app/services/supersession.py`, `backend/app/api/v1/ingest.py`,
  `backend/app/api/v1/memory.py`, `backend/app/core/kb_lock.py`.
- **Retrieval:** `backend/app/services/query_service.py`,
  `backend/app/services/recall_service.py`, `backend/app/services/recall_ranker.py`,
  `backend/app/core/fulltext.py`, `backend/app/services/federation.py`.
- **Background:** `backend/app/services/sleep_service.py`,
  `backend/app/workers/rem_sleep_worker.py`, `backend/app/lib/consolidation.py`,
  `backend/app/services/learning.py`.
- **Governance and audit:** `backend/app/core/authz.py`,
  `backend/app/services/knowledge_pr.py`, `backend/app/api/v1/federation.py`,
  `backend/app/services/audit_store.py`, `backend/app/services/purge_service.py`,
  `backend/app/api/v1/delete.py`, `backend/app/api/v1/replay.py`.
- **MCP, CLI, SDK:** `backend/app/api/v1/mcp_server.py`,
  `cli/src/spaider_cli/lib/clientkeys.py`, `cli/src/spaider_cli/commands/governance.py`,
  `cli/src/spaider_cli/skills/spaider/SKILL.md`, `sdk/edge/spaider_edge/memory.py`.
- **Tests and benchmarks:** `backend/tests/core/test_isolation.py`,
  `test_federation.py`, `test_episodes_and_time.py`, `test_fast_paths.py`,
  `test_ingest_pipeline.py`; `benchmarks/reports/`, `benchmarks/continual/`.

Not read: the Studio frontend beyond its API client and page list, the swarm
routes and listener, the synthesizer, fine-tuning and DPO export, connectors,
the Airflow DAG, the benchmark harness internals, and the TypeScript and ROS 2
SDKs.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'Episode' -- backend/app/services/supersession.py` — no match; control `git grep -c FACT -- backend/app/services/supersession.py` — 6.
- `git grep -n -E 'valid_from' -- sdk cli frontend ':!*openapi.json'` — no match; control `git grep -c valid_from -- backend/app` — matches in 5 files.
- `git grep -n -E 'record_event|fire_replay_event|AuditStore' -- backend/app/services/supersession.py backend/app/services/sleep_service.py backend/app/lib/consolidation.py` — no match; control `git grep -c AuditStore -- backend/app/services/knowledge_pr.py` — 2.
- `git grep -n 'AuditEvent' -- backend/app` — the two index statements in `core/schema.py`, the `CREATE` and two `MATCH` reads in `audit_store.py`, and the per-KB delete in `purge_service.py:35`; no `SET`.
- `git grep -n -i 'kpr' -- backend/app/api/v1/mcp_server.py` — no match; control `git grep -c -i kpr -- cli/src/spaider_cli/commands/governance.py` — 19.
- `git grep -n -i -E 'tombstone|blocklist|denylist|rejected_value' -- backend/app sdk cli/src` — the purge receipt's docstring and the Cypher write-keyword blocklist; no value-keyed rejection record.
- `git grep -n 'kb_write_lock' -- backend/app` — its definition and `ingest_pipeline.py:308`, `:322`.
- `git grep -n -i 'supersession_enabled'` — only the docstring of `benchmarks/continual/ab_supersession.py:6`.
- `git grep -n -E '83 (real|business)'` — `docs/architecture.md:54` only.
- `git ls-files benchmarks/runs` — `.gitignore` and `.gitkeep`.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org'` — no match.

## History

**2026-12-15** — [`d7fec08f2a314ea5c30f88129ef3de23a3ece921`](https://github.com/Spaider-studio/spaider/commit/d7fec08f2a314ea5c30f88129ef3de23a3ece921) — first report, at the v0.5.2 and spaider-cli 0.3.0 release commit dated 30 November 2026. Five marks: `bitemporal` on episodes, `scope_enforced`, `audit_log`, `human_review` on Knowledge PRs, and `negative_eval`; `trust_state` and `tombstone` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: `server.json` as an auto-run surface, build-time execution in the `Makefile` and two `conftest.py` files, seven manifests with floating ranges and three `uv.lock` files. Read with `git grep` and `sed`; nothing installed, built or run.
