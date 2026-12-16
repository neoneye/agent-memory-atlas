---
title: "Memwyre"
eyebrow: "A hosted memory vault whose inbox gates the indexer, and whose own MCP server holds the approve verb"
description: "A FastAPI memory vault over Postgres and Pinecone that extracts dated fact triples, scopes reads by user and project, and queues captures in an inbox."
root: ../..
page_kind: system
source_name: "memwyreai/Memwyre"
source_url: https://github.com/memwyreai/Memwyre
archive_name: "memwyreai--Memwyre"
revision: e7f083d8516909ce66c8491d317f901f747209a1
revision_url: https://github.com/memwyreai/Memwyre/commit/e7f083d8516909ce66c8491d317f901f747209a1
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE with a NOTICE, agreeing with backend/pyproject.toml and the cli and grok-plugin manifests; no rider"
size: "13,956 lines of Python in 90 modules under backend/app plus an 867-line MCP server; the memory core is retrieval_service_v2.py (816 lines), retrieval_service.py (523), the two Celery workers (366 and 432), fact_service.py (242) and memory_service.py (153); a Vue site of about 31,000 lines beside it"
activity: "255 commits from 23 November 2025 to 16 September 2026, all by one author under two spellings of his name"
tests: "10 pytest functions in three files under backend/tests, none on retrieval, scope or deletion, and an end-to-end script with positive checks against a running server; 24 scripts under backend/test_scripts that print results and assert nothing; the CI workflows build and deploy without running tests"
capabilities: "scope_enforced"
capability_evidence:
  scope_enforced: "memory chunks and facts on every search_memories path | backend/app/services/retrieval_service_v2.py:260-262, :377-383, :707-713, backend/app/services/retrieval_service.py:65-67, :148-154, backend/mcp_server.py:296-313 | the user id from the authenticated key or JWT, and a project id resolved from a workspace name, go into the Pinecone metadata filter and into the SQL hydration of facts and chunks. Limits: the project is whatever workspace name the caller passes, created on first use, or the server process's working-directory name; a deleted memory's orphaned chunks and facts keep both keys and are still served; MCP update_memory re-indexes with no project_id | none"
stack_storage: "postgres, sqlite, pinecone"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory row of captured text with a review status, its chunks with LLM summaries and generated questions, subject-predicate-object fact triples with an event date, and per-entity JSON profiles merged by a model"
  storage: "SQLAlchemy tables in Postgres or a SQLite file; chunk and fact vectors in one Pinecone index with user_id, project_id and type as metadata; Redis as the Celery broker"
  retrieval: "One Pinecone query per search filtered by user and project, split into facts and chunks; facts hydrated from SQL and ranked by vector rank plus a recency step, chunks chosen by MMR; v2 adds a Pinecone or NVIDIA rerank and prepends entity profiles matched by name"
  write: "MCP save_memory, REST routes, the browser extension, an agent drop token and a Claude Code or Grok Stop hook create memory rows; approved rows are chunked, enriched, embedded and mined for facts by a Celery worker"
  update_delete: "An LLM gatekeeper marks a fact DUPLICATE, SUPERSEDE or NEW against its three nearest facts; delete removes the memory row and at most one vector, leaving chunks, facts and the other vectors in place"
  scoping: "user_id on every row and vector; project_id from a workspace name, applied in the Pinecone filter and the SQL hydration; an API key carries mcp:read and mcp:write scopes that only the MCP server checks"
  integration: "A FastMCP server over stdio or streamable HTTP with twelve tools, a FastAPI REST API, a Node CLI, a Grok or Claude Code plugin with SessionStart and Stop hooks, and a web dashboard"
  background: "Celery workers for metadata extraction, ingestion with fact extraction, duplicate and conflict checks, entity profile updates and transcript signal extraction"
  trust: "A pending, approved, discarded or archived status that decides whether a memory is indexed; the agent's MCP server can approve and discard, and four read surfaces ignore the status"
  strengths: "Fact triples dated by the event the text describes rather than by ingest; one user and project filter applied in both the vector query and the SQL hydration; an inbox that keeps unapproved captures out of the vector index"
  risks: "Deletion through MCP never reaches Pinecone and through REST reaches one vector, so deleted text and its facts stay retrievable; the agent approves its own captures; v2 serves superseded facts; an mcp:read key writes through REST; no test covers memory"
---

## 1. Executive Summary

Memwyre is a hosted memory vault for chat clients and coding agents: FastAPI
over Postgres and Pinecone, reached by an MCP server, REST, a CLI, a browser
extension and a Grok or Claude Code plugin. A capture is chunked, enriched and
mined for subject-predicate-object facts dated by the event they describe, and
every `search_memories` call filters on user and project in both Pinecone and
SQL. The weak
part is correction. Delete through MCP calls the vector store without `await`
and removes nothing from Pinecone. Delete through REST removes one vector. In
both cases the memory's chunks and facts stay and are served.

The design's bet is a review inbox in front of the index: with `auto_approve`
off, a capture from an external source waits as `pending` and is never
embedded. The same MCP server that writes it registers `approve_memory`, and a
caller that names its source `user` skips the inbox. The default engine is v1
(`backend/app/core/config.py:118`); v2 adds reranking and entity profiles and
drops the filter on superseded facts.

**Licence.** Apache-2.0 with a NOTICE, and the tree withholds two components
the README tells a reader to install from it. The setup steps say to load the
Chrome extension from the `extension/` folder *"from the root of this
project"* (`README.md:308`), and list an `openclaw-plugin/` module
(`README.md:99`); neither directory has a tracked file at this commit. The
README's LoCoMo figure of 73.5% (`README.md:237`) has no harness, run or result
in the tree. The NOTICE still names the earlier
`ramblinghermit0403/Memwyre` location.

## 2. Mental Model

A memory is a row of captured text with a status. It becomes retrievable only
when it is `approved`: approval queues `ingest_memory_task`, which chunks the
text, has a model write a summary and questions per chunk, embeds the chunks
into Pinecone and extracts fact triples. Until then it is `pending`, shown in
the inbox and absent from every vector read
(`backend/app/services/memory_service.py:57-71`, `:136-148`).

Whether a capture waits depends on two things. The user's `auto_approve`
setting defaults to true. A capture whose `source` is one of `user`,
`user-upload`, `web-app`, `extension-manual` or `manual`, or whose tags
include `manual`, is approved regardless. The agent drop route,
`POST /inbox/drop/{token}`, is the one writer that always queues, and marks its
rows `trusted=False` (`backend/app/routers/inbox.py:296-306`); nothing reads
`trusted`.

**A fact is the belief layer.** Each chunk batch yields triples with
`valid_from`, a location and a model-set confidence. Before writing, a model
"Fact Gatekeeper" sees the three nearest existing facts in the same user and
project and answers `DUPLICATE`, `SUPERSEDE` with a target id, or `NEW`
(`backend/app/services/fact_service.py:135-216`). `SUPERSEDE` sets the target's
`valid_until` to now and `is_superseded` to true; `DUPLICATE` drops the new
triple (`:59-71`). Two other paths flip `is_superseded` without a validity end:
the v2 dedupe job, when a model says a new memory `UPDATES` a fact, and a
retrieval-time cleanup of near-identical facts
(`backend/app/services/dedupe_job_v2.py:92-113`,
`backend/app/services/retrieval_service_v2.py:524-532`). The README describes
supersession as a subject-and-predicate match (`README.md:258`). That function,
`_supersede_old_facts`, has no caller (`fact_service.py:219-240`).

A superseded fact leaves the v1 state search. In v2 it is never
withdrawn, since both predicates are commented out of the hydration query
(`retrieval_service_v2.py:377-383`). It is never deleted by any route.

```mermaid
%% caption: A capture is indexed only once approved, and the agent's own MCP server can approve it; deletion removes the row and leaves chunks, facts and vectors that search still serves
flowchart TD
  mcp["MCP save_memory,<br/>REST save, extension"]
  mcp --> gate{"auto_approve on, or<br/>source named user<br/>or manual?"}
  gate -->|"no"| pend["pending:<br/>not embedded"]
  drop["Agent drop token"] --> pend
  gate -->|"yes"| appr["approved"]
  pend -->|"approve_memory MCP<br/>or dashboard inbox"| appr
  appr --> ingest["Celery ingest:<br/>chunk, enrich,<br/>embed to Pinecone"]
  ingest --> extract["Model extracts triples,<br/>valid_from from text"]
  extract --> judge{"Fact Gatekeeper<br/>vs 3 nearest facts"}
  judge -->|"NEW"| fact["fact row<br/>and vector"]
  judge -->|"SUPERSEDE"| closed["old fact:<br/>valid_until = now"]
  fact --> search["search: user_id and<br/>project_id in Pinecone<br/>and SQL"]
  closed --> eng{"engine"}
  eng -->|"v1"| hidden["withheld"]
  eng -->|"v2"| served["served beside<br/>its replacement"]
  search ~~~ hook
  hook["Plugin Stop hook:<br/>transcript signals"] --> rows["approved rows,<br/>never embedded"]
  rows --> start["SessionStart: 10 newest<br/>rows, any status"]
  pend -.-> start
  start ~~~ del
  del["MCP delete_memory"] -->|"delete not awaited"| orphan["chunks, facts, vectors<br/>stay and are served"]
```

## 3. Architecture

The backend is one FastAPI application (`backend/app/main.py`) with 24
routers, a Celery worker on Redis, and a FastMCP server
(`backend/mcp_server.py`) that runs over stdio or, through
`mcp_server_app.py`, streamable HTTP. A feature flag picks the engine:
`worker_router.py:3-18` binds the v1 or v2 task set, and each read route
imports `retrieval_service` or `retrieval_service_v2` by the same flag.

SQL holds users, API keys, projects, memories, documents, chunks, facts, entity
profiles, clusters, chat sessions and billing. SQLite is the default when
`DATABASE_URL` is unset (`backend/app/core/config.py:59-65`). Vectors live in
one Pinecone index for every user, separated by metadata
(`backend/app/services/vector_store.py:12-33`); ChromaDB appears in the README
and in comments, and no client for it is imported. Models are NVIDIA NIM
(Kimi K2.6) by default, Azure OpenAI, Gemini or Bedrock, through LangChain.

### Deployment and ergonomics

Running it needs the API, a Celery worker, Redis, a Pinecone index and keys
for an embedding model and an LLM. Pinecone is the only vector store
implemented, so nothing is retrievable without it, and there is no offline
mode. A Docker image is built from
`backend/Dockerfile` and pushed to ECR by `.github/workflows/deploy.yml`. The
hosted service at `server.memwyre.tech` is what `server.json` registers for
MCP clients. The SQL store is readable; the vector side holds the only copy of
enriched chunk text and is not repairable by hand.

## 4. Essential Implementation Paths

- **Capture.** `MemoryService.create_memory`
  (`backend/app/services/memory_service.py:12-150`) sets the status, writes the
  row, and queues metadata extraction, ingestion when approved, and the dedupe
  check in every case. MCP `save_memory` calls it with a project from
  `get_or_create_project` (`backend/mcp_server.py:243-282`, `:205-241`). The
  extension's `POST /llm/save_memory` repeats the status logic inline and is
  the only writer of an `AuditLog` row (`backend/app/routers/llm_api.py:24-118`).
- **Ingestion.** `ingest_memory_task_v2` (`backend/app/worker_v2.py`) calls
  `IngestionServiceV2.process_text` (`backend/app/services/ingestion_v2.py:46-140`),
  which chunks under 500, 3,000 and above-3,000 character rules, batches chunks
  to about 10,000 characters, and runs enrichment and fact extraction
  concurrently. Facts go through `FactService.create_facts`
  (`backend/app/services/fact_service.py:17-133`).
- **Plugin capture.** The Stop hook posts a transcript to `/plugin/capture`
  (`backend/app/routers/plugin.py:60-80`); `process_plugin_transcript_task_v2`
  has a model pick "high-value signals" and writes each as a `Memory` with no
  status, so the column default `approved` applies, and queues no ingestion
  (`backend/app/worker_v2.py:416-421`, `backend/app/models/memory.py:29`).
- **Retrieval.** `search_memories` with `view="auto"` makes one Pinecone query,
  splits facts from chunks, ranks facts in `_search_state` and chunks in
  `_search_semantic`, reranks, and prepends matching entity profiles
  (`backend/app/services/retrieval_service_v2.py:10-165`).
- **Session start.** The plugin's `inject-memory.js` calls `GET
  /plugin/context` and writes the result as *Past Memories*
  (`grok-plugin/plugin/scripts/inject-memory.js:116-134`); the route returns
  the ten newest rows in the project with no status predicate
  (`backend/app/routers/plugin.py:41-45`).
- **Review.** Dashboard `POST /inbox/{id}/action` approves, discards or edits
  (`backend/app/routers/inbox.py:67-159`). MCP `approve_memory` and
  `discard_memory` do the same from the agent's tool list
  (`backend/mcp_server.py:357-458`).
- **Delete.** REST `DELETE /memory/{id}` (`backend/app/routers/memory.py:429-480`),
  MCP `delete_memory` (`backend/mcp_server.py:611-677`), and the extension's
  archive (`backend/app/routers/llm_api.py:192-221`).

## 5. Memory Data Model

`memories` carries `user_id`, `project_id`, `content`, `tags`, `source_llm`,
`status`, `show_in_inbox`, `trusted`, `version` and `created_at`
(`backend/app/models/memory.py:8-42`). `chunks` belongs to a memory or a
document and holds the text, its Pinecone id, a summary, generated questions,
entities, a `feedback_score` the feedback route moves and a `trust_score` that
nothing writes (`backend/app/models/document.py:30-50`). `facts` holds the
triple, `confidence`, `source_memory_id`, `source_chunk_id`, `valid_from`,
`valid_until`, `location`, `is_superseded` and `project_id`
(`backend/app/models/fact.py:6-49`).

Neither `Chunk.memory` nor `Fact.memory` declares a delete cascade
(`document.py:50`, `fact.py:48`); only `Document.chunks` does (`document.py:28`).
SQLAlchemy's default for a backref without one is to null the child's foreign
key when the parent is deleted, so a deleted memory's chunks and facts survive
with `memory_id` empty. A document delete removes its chunks, and the facts
extracted from them keep their text with `source_chunk_id` nulled.

`memory_history` (old and new content, actor, actor type, change type) is
declared and has no writer; the extension's update route says
`# TODO: Create History entry` where it would go (`backend/app/models/history.py:5-16`,
`backend/app/routers/llm_api.py:169`). `audit_logs` has no user column and one
writer, on one create route. `memory_clusters` rows are written `pending` by
the v1 dedupe job and read by no route.

## 6. Retrieval Mechanics

Every engine path starts with one Pinecone query whose filter is
`{"user_id": str, "project_id": str}`, at ten times `top_k`
(`retrieval_service_v2.py:252-269`). Fact hits are hydrated in SQL with the
same user and project, scored as confidence plus a rank bonus of up to 2.0 plus
a recency step of 0.5, 0.3 or 0.1 by the age of `valid_from`, fuzzily
deduplicated, and labelled *"This event took place on"* their date
(`:319-540`). In v2 a similarity below 0.2 is dropped. Chunk hits go through MMR
at λ 0.7, are hydrated with a project predicate on the parent, and rescored by
feedback, the constant trust score and a recency term (`:575-814`).

**A vector hit with no hydrated chunk is served anyway.** When the chunk row is
missing or its parent fails the project test, the fallback returns the text
stored in the Pinecone metadata (`retrieval_service_v2.py:772-780`,
`retrieval_service.py:508-516`). That is the path every orphan of a deletion
takes.

v2 reranks with Pinecone's `bge-reranker-large`, then falls back to NVIDIA's
reranker. The fallback reads `settings`, which `retrieval_service_v2.py` never
imports (`:96`), so it raises `NameError` into the outer handler, and the list
is returned in facts-then-chunks order whenever Pinecone's rerank returns
nothing. Profiles matched by entity name in the query are prepended after
reranking at score 1.0 (`:167-250`). The README's Ebbinghaus logarithmic decay
is the step bonus above; no logarithm is applied.

`view="episodic"` on `POST /retrieval/search` runs an `ILIKE` over memory
content with no status predicate (`retrieval_service_v2.py:542-573`). MCP
`generate_prompt` bypasses all of this: `context_builder` returns the raw
Pinecone texts for the user and project, superseded facts included
(`backend/app/services/context_builder.py:9-48`).

## 7. Write Mechanics

Writes return at once; everything a search needs is deferred to Celery. A new
approved memory is retrievable after chunking, one enrichment call per batch,
one fact-extraction call per batch, embedding and upsert, and the per-fact
gatekeeper call against Pinecone. That is several model round trips, seconds
to a minute per memory. Each fact's gatekeeper decision runs in parallel and
the writes run in sequence (`fact_service.py:41-118`). No pass rewrites the
whole store.

The dedupe task runs on every new memory, pending or not
(`memory_service.py:148`). In v2 it asks a model whether the memory updates any
of five nearby facts and marks those superseded
(`dedupe_job_v2.py:54-113`). An unreviewed capture can therefore retire an
approved fact before anyone opens the inbox.

The chat agent defers fact extraction to `extract_chat_facts_task`
(`backend/app/services/agent_service.py:620-621`). Both versions build `Fact`
with `content` and `source`, columns `Fact` does not have, so the constructor
raises and the task's own `except` swallows it (`backend/app/worker.py:77-86`,
`backend/app/worker_v2.py:82-91`). Chat never produces a fact.

**Updates do not reach the index on two of three routes.** MCP `update_memory`
changes the SQL content, then calls `vector_store.delete` and
`vector_store.add_documents` without `await`, so neither runs
(`backend/mcp_server.py:576-606`). Its metadata also omits `project_id`. The
extension's update route sets content and status and, for a newly approved row,
reaches a `pass` where ingestion should be (`llm_api.py:166-179`). Only the
dashboard's `PUT /memory/{id}` re-ingests in `replace` mode, which deletes every
old chunk vector before writing (`backend/app/worker.py:133-164`). None of the
three removes the memory's old facts; the dashboard route only adds new ones
beside them.

## 8. Agent Integration

The MCP server registers `save_memory`, `search_memwyre`, `get_inbox`,
`approve_memory`, `discard_memory`, `get_document`, `generate_prompt`,
`update_memory`, `delete_memory`, `list_memories`, `search_by_date` and
`get_all_tags`, plus an inbox resource and two prompts. `save_memory`'s
docstring tells the model to save when the user asks or when it meets
important information; `search_memwyre` says to use it before any question
that might need personal context. Every tool takes an optional
`workspace_name`; without one, the project is the basename of the server
process's working directory (`mcp_server.py:205-219`), which over HTTP is the
same for every client.

The Grok plugin wires SessionStart to inject the ten newest project rows and
Stop to post the transcript for signal extraction
(`grok-plugin/plugin/hooks/hooks.json`). Adapting it to another client is a
matter of the two scripts and an API key.

## 9. Reliability, Safety, and Trust

**`bitemporal` is withheld: the window ends in record time.** A fact's
`valid_from` is the event date the extractor reads from the text, beside a
server-stamped `created_at` (`backend/app/services/llm_service_v2.py:361-364`,
`backend/app/models/fact.py:27-41`). Its end is the supersession instant,
`valid_until = now()` (`backend/app/services/fact_service.py:62-71`); the
dedupe job and the retrieval cleanup set `is_superseded` with no end at all;
and no read asks an as-of question on either clock, with the v2 engine's
validity predicates commented out
(`backend/app/services/retrieval_service_v2.py:379-380`).

**Deletion leaves the memory retrievable.** MCP `delete_memory` deletes the
row and calls `vector_store.delete` un-awaited, for a memory or for each chunk
of a document (`mcp_server.py:640-670`). Pinecone keeps every vector, and the
fallback serves their text. REST delete awaits but removes only
`memory.embedding_id`, the first chunk's vector (`memory.py:461-464`,
`worker.py:219-224`). In every case the memory's facts stay in SQL with their
user and project and in Pinecone, and the state search returns them. The inbox
discard and MCP `discard_memory` have the same un-awaited delete
(`inbox.py:117`, `mcp_server.py:449`), so discarding an already-indexed memory
leaves it searchable.

**The status is a gate on the indexer, not on readers.** Pending rows are kept
out of Pinecone, and the dashboard's list, review, compose and insight routes
filter `status == "approved"` (`memory.py:171`, `context.py:45`). Four
surfaces read memory rows with no status predicate: `/plugin/context`, MCP
`list_memories` and `search_by_date`, and the episodic view. So a pending, discarded or archived memory reaches a coding agent's
session start verbatim. The plugin's own transcript extracts are written
approved and never embedded, so they reach the next session without passing
the inbox, whatever `auto_approve` says.

**The agent clears its own review.** `approve_memory` is a registered MCP tool
whose only check is the `mcp:write` scope the same key used to save
(`mcp_server.py:357-413`). A `save_memory` call with `source="user"` or a
`manual` tag is approved at write. Under v2, MCP approval still imports the v1
ingestion task (`mcp_server.py:396`).

**API key scopes bind the MCP server only.** `get_current_authenticated_user`
accepts a `bv_sk_` key behind every REST route that depends on it, and never
reads its scopes
(`backend/app/api/deps.py:31-53`). A key minted with `mcp:read` alone can
create, edit, approve, delete and change `auto_approve` over REST. The repository's
`frontend/docs/security.md` describes privacy practice and gives no private
disclosure route.

**Unauthenticated MCP falls back to the environment.** With no key in the
request, `get_current_user` uses `MEMWYRE_API_KEY`, then `MEMWYRE_USER_EMAIL`
or `MEMWYRE_USER_ID` (`mcp_server.py:145-147`, `:186-199`). That is correct for
stdio. On an HTTP deployment with any of those set, every header-less caller
becomes that user.

The scope filter itself is sound on the paths that use it: the user comes from
the key, and `resolve_project_id` checks a numeric project id against the user
(`deps.py:175-180`). Guardrails screen `/llm/chat` queries for injection
phrases and do not touch memory writes (`backend/app/routers/llm.py:44`).

## 10. Tests, Evals, and Benchmarks

The committed pytest suite has 10 functions: input length and injection
guardrails, a budget rejection, email verification, and markdown
normalisation of agent output. None exercises capture, retrieval, scoping,
supersession or deletion. `backend/tests/check_backend_e2e.py` walks
registration, capture, inbox approval, upload, search and document delete
against a running server with positive checks only, and does not search after
the delete. `backend/test_scripts/test_workspace_isolation.py`
writes one fact in each of two projects and searches from each, which is the
right negative case, but prints the results and asserts nothing, and runs
against whatever database and first user it finds.
`test_memory_proposition.py` prints `SUCCESS` or `FAILURE` for supersession.
`scripts/evaluate_rag.py` scores the REST search against
`tests/data/rag_gold_dataset.json` and needs a running server.

The README's LoCoMo table, 73.5% overall against 43.7% for flat vector RAG on
1,540 questions (`README.md:230-238`), has no harness, configuration or result
file in the tree. What is committed are hooks a harness would use:
`create_memory` skips a repeated `MemoryBench Session` title and accepts a
backdated `created_at` for a `memorybench` tag (`memory_service.py:33-40`,
`:107-112`), and the chat agent logs a *"LocoMo Misroute"* warning
(`agent_service.py:368`). No paper is cited.

Before trusting it I would want: delete then search, for a memory, its facts
and a document; an MCP update followed by a search for the old text; a
pending capture against `/plugin/context`; and the isolation script with
assertions.

## 11. For Your Own Build

### Steal

- **Date a fact by what it describes, with the capture date as the fallback,**
  and keep the row's own `created_at` apart. Give the extractor the reference
  date so a relative date resolves against it.
- **Put the user and project in the vector filter and again in the SQL
  hydration.** A filter missed on one side is caught on the other, for the
  paths that hydrate.
- **Keep unreviewed captures out of the index entirely** rather than filtering
  them at read time; a read path you forget cannot serve what was never
  embedded.
- **A separate drop token for external agents** that can only enqueue,
  never approve.

### Avoid

- **Fire-and-forget calls to an async store.** A delete that is never awaited
  passes every manual test that checks the SQL row. Assert on the vector store.
- **A fallback that serves a vector's stored text when its row is gone.** It
  turns every incomplete delete into a live memory.
- **Deleting the parent and leaving derived facts.** Cascade to every artifact
  mined from a memory, in SQL and in the index.
- **An approve verb on the producer's tool list,** and a source string the
  producer chooses deciding whether review happens.
- **A status the indexer honours and the context injector ignores.**

### Fit

This suits a single user who wants one vault shared across chat clients and
coding tools, accepts a hosted stack of Postgres, Redis, Celery and Pinecone,
and treats memories as add-mostly. It does not suit anyone who needs a delete or
a correction to hold, or a review step the agent cannot pass on its own.
Running it on the default v1 engine keeps superseded facts out of search; v2
does not. Without memory tests in the tree, each of those properties is
something an adopter has to verify against a live deployment.

## 12. Open Questions

- Which engine does the hosted service run? The README's environment example
  sets v2 (`README.md:368`) and the code defaults to v1.
- Were the v2 superseded-fact predicates disabled for the LoCoMo run, and is
  that the intended production behaviour?
- Is the LoCoMo result reproducible from a harness outside this repository?
- Are `mcp:` scopes meant to bind the REST API?
- Where do the browser extension and the OpenClaw plugin live?

## Appendix: File Index

- **Storage and schema:** `backend/app/models/memory.py`, `fact.py`,
  `document.py`, `history.py`, `audit.py`, `entity_profile.py`,
  `api_key.py`; `backend/app/services/vector_store.py`, `vector_store_v2.py`.
- **Write path:** `backend/app/services/memory_service.py`,
  `ingestion_v2.py`, `fact_service.py`, `llm_service_v2.py`
  (`extract_facts_from_text`, `evaluate_memory_relations`,
  `extract_plugin_signals`), `backend/app/worker.py`, `worker_v2.py`,
  `worker_router.py`.
- **Retrieval and context:** `backend/app/services/retrieval_service.py`,
  `retrieval_service_v2.py`, `context_builder.py`, `agent_service.py`
  (`_build_memwyre_context`).
- **Background:** `backend/app/services/dedupe_job.py`, `dedupe_job_v2.py`,
  `profile_service.py`.
- **MCP, API, plugins:** `backend/mcp_server.py`, `backend/app/api/deps.py`,
  `backend/app/routers/inbox.py`, `memory.py`, `llm_api.py`, `plugin.py`,
  `retrieval.py`; `grok-plugin/plugin/`.
- **Tests:** `backend/tests/`, `backend/test_scripts/`,
  `backend/scripts/evaluate_rag.py`.
- **Not read:** the Vue frontend beyond its settings toggle, the billing,
  Notion, YouTube and web ingestion services, the CLI beyond its size, and the
  alembic migrations beyond the foreign keys.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E '^[[:space:]]+vector_store\.(delete|add_documents)\(' -- backend | grep -v await` — six calls without `await`: `inbox.py:117`, `mcp_server.py:449`, `:584`, `:601`, `:644`, `:666`; control `git grep -n -E 'await vector_store\.delete' -- backend` returns eight awaited calls.
- `git grep -n -E 'AuditLog\(|MemoryHistory\(' -- backend` — the two model classes and `llm_api.py:98`; no `MemoryHistory` writer.
- `git grep -n -E '_supersede_old_facts' -- backend` — the definition at `fact_service.py:219` only; control `git grep -n 'create_facts' -- backend` finds both workers.
- `git grep -n -E 'delete\(Fact' -- backend` — `scripts/purge.py:27` only; no route deletes a fact.
- `git grep -n 'cascade' -- backend/app/models` — `Document.chunks`, chat messages, sessions and API keys; nothing on `Memory`'s children.
- `git grep -n 'MemoryCluster' -- backend/app` — the model, its export, an import in each dedupe job and one insert at `dedupe_job.py:163`; no router reads it.
- `git grep -n -E 'trust_score *=' -- backend` — the column default at `document.py:43` only.
- `git grep -n -E 'trusted' -- backend/app backend/mcp_server.py` — the column and `inbox.py:303`; no reader.
- `git grep -n -E 'settings' -- backend/app/services/retrieval_service_v2.py` — `:96` only; no import.
- `git grep -n -E 'ENABLE_BM25_FILTER|rank_bm25|BM25Okapi' -- backend/app backend/mcp_server.py` — `config.py:111` only; control `git grep -n -i 'bm25' -- backend/pyproject.toml` matches the unused dependency.
- `git grep -n -i -E 'ebbinghaus|log1p|math\.log|np\.log' -- backend/app` — no match; control `git grep -n 'recency_mod' -- backend/app` matches both retrieval services.
- `git grep -n -i 'locomo' -- backend` — the log line at `agent_service.py:368` only.
- `git grep -c -E 'assert' -- backend/test_scripts` — no file matches; control `git grep -c -E 'assert' -- backend/tests` counts four files.
- `git grep -n -i 'import chromadb'` — no match; control `git grep -n 'from pinecone import Pinecone' -- backend` matches both stores.
- `git ls-files | grep -c -E '^(extension|openclaw-plugin)/'` — 0; control `git ls-files | grep -c '^grok-plugin/'` — 6.

## History

**2026-12-15** — [`e7f083d8516909ce66c8491d317f901f747209a1`](https://github.com/memwyreai/Memwyre/commit/e7f083d8516909ce66c8491d317f901f747209a1) — first report, at e7f083d (a docs commit adding OpenCode to the integrations index, dated 16 September 2026). One mark, `scope_enforced`; `bitemporal`, `trust_state`, `human_review` and `audit_log` withheld for the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: `server.json` registers a remote MCP endpoint, `grok-plugin/package.json` carries a build-time script, `cli` and `frontend` have unpinned dependency ranges, and nothing sits inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.
