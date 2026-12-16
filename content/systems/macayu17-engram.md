---
title: "Engram (macayu17)"
eyebrow: "A chat proxy whose extracted facts wait for approval, and whose rejected facts keep the extractor away"
description: "A self-hosted proxy and MCP server that injects approved user facts into LLM calls and holds every extracted fact pending until a person approves it."
root: ../..
page_kind: system
source_name: "macayu17/Engram"
source_url: https://github.com/macayu17/Engram
archive_name: "macayu17--Engram"
revision: f4fbc25a50b8970e313c124a4be250343ce14b24
revision_url: https://github.com/macayu17/Engram/commit/f4fbc25a50b8970e313c124a4be250343ce14b24
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with the README badge; no rider"
size: "5,623 lines of Python in api/ outside tests, 946 lines of TypeScript in the MCP server, 8,536 in the Next.js dashboard; the memory core is api/services/extraction.py (557), memories.py (411), deduplication.py (102), revisions.py (146), retrieval.py (140) and api/db/product.sql (134)"
activity: "162 commits from 17 May to 3 December 2026, 155 by macayu17, four by Ayush and three by Codex; the MCP package engramd is at 1.2.0"
tests: "153 pytest functions in 32 files under api/, run in CI against a pgvector service container; four Node verify scripts for the MCP server and plugins"
capabilities: "trust_state, scope_enforced, human_review, negative_eval"
capability_evidence:
  trust_state: "memories.status, every injection and search read | api/db/schema.sql:50-64, api/services/retrieval.py:74-78, api/services/extraction.py:158-171, api/services/memories.py:400-411 | pending, approved or rejected under a CHECK constraint; retrieve_memories, which serves the proxy, /memories/search and the MCP search tool, filters status = 'approved', so pending and rejected rows are withheld; extraction writes pending, a person's PATCH or bulk review writes approved or rejected, and rejected rows are kept | api/test_product_postgres.py:173-203 exercises the decisions; no case asserts a pending row is withheld"
  scope_enforced: "every memory read: retrieval, list, get, history, revisions, logs | api/services/retrieval.py:74-78, api/services/memories.py:335-354, api/services/scopes.py:9-20, api/dependencies.py:25-35 | user_id and org_id come from the credential and namespace from the request; an OAuth grant is pinned to one namespace and refused any other, and cannot opt into the personal namespace | api/test_product_postgres.py:50-61, :206-267"
  human_review: "extraction and reconciliation — extracted facts and revision proposals | api/services/extraction.py:144-171, api/services/revisions.py:32-40, :59-102, api/routes/memories.py:202-226, mcp/src/index.ts:88-94, mcp/src/client.ts:121-133 | an extracted fact lands pending and an update or conflict lands as a pending proposal; a person approves, rejects, accepts or keeps both on the dashboard or the REST API, and the seven MCP tools carry no status field and no decision verb. Limits: the agent's add_memory writes approved at once and update_memory rewrites an approved fact's content with no proposal, so the gate covers extraction and not the agent; the API key and an OAuth token with memory:write both reach the review routes, held by the host rather than the model | none: no case asserts the MCP surface lacks a review verb"
  negative_eval: "retrieval and the OAuth read surface | api/test_product_postgres.py:50-61, :206-267 | retrieval in one project returns exactly that project's memory and not the personal, other-project or expired rows seeded beside it; an OAuth connection gets 404 for another project's memory and its logs omit a personal fact while showing its own | api/test_product_postgres.py:57-58, :240, :251-252"
stack_storage: "postgres"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A short fact about the user extracted by a model from one exchange, or added by hand, with status, category, pinned, namespace, expiry and the id of the conversation it came from"
  storage: "PostgreSQL with pgvector: memories with a 384-dimension embedding and a generated tsvector, memory_revision_proposals, memory_versions written by a trigger, conversations holding the raw exchange, retrieval_logs with snapshots"
  retrieval: "One SQL query over approved, unexpired rows in the namespace: cosine similarity above a threshold or pinned, plus 0.3 times ts_rank_cd, top five by relevance, re-sorted with a pinned bonus and a 30-day recency half-life, then cut to within 0.08 of the best"
  write: "The proxy queues extraction after each response and the MCP capture tool runs it inline; one model call extracts up to five facts and a second reconciles them as add, update, conflict or discard. Manual, import and agent adds are approved at once"
  update_delete: "Model updates and conflicts become pending proposals a person accepts, rejects or keeps both; a trigger copies the prior row into memory_versions on every change, and restore copies one back. Delete is a hard delete that cascades versions and proposals and nulls the content in retrieval snapshots"
  scoping: "user_id and org_id from the credential on every query, namespace as the project; OAuth grants are pinned to one namespace and denied the personal one, while an API key may name any namespace of its user"
  integration: "An OpenAI-compatible proxy for OpenAI, Anthropic, Gemini and Ollama; a REST API; an MCP server with seven tools over stdio or OAuth HTTP; Claude Code and Codex plugins, one with hooks that recall on every prompt and capture every turn"
  background: "A Postgres-backed job queue with leases, retries and FOR UPDATE SKIP LOCKED, polled every five seconds by an in-process worker"
  trust: "pending, approved and rejected on facts and pending, accepted, rejected and kept_both on proposals; only approved facts are injected; agent writes skip the queue"
  strengths: "A review queue that extraction cannot bypass; updates proposed rather than applied, with a stale-proposal check; rejected facts kept and consulted by the deduplicator; a tested scope boundary for OAuth connections; durable extraction jobs"
  risks: "The agent's add and update tools write approved content directly; the rejection only blocks a re-extraction when it is the single nearest row; a manual add near a rejected or approved fact overwrites it; delete erases the version history; no test pins the withheld states"
---

## 1. Executive Summary

Engram is a self-hosted memory service in front of a model provider. An
OpenAI-compatible proxy recalls approved facts about the user, injects them,
forwards the call, and queues a model extraction of new facts afterwards. The
notable part is that extraction never decides belief: every new fact lands
`pending`, every change to an approved fact lands as a proposal, and a rejected
fact stays in the table where the deduplicator finds it and refuses the next
re-extraction. The weakness is that the gate covers the extractor and not the
agent. The MCP tools `add_memory` and `update_memory` write approved content
directly, so the README's *"Nothing reaches a prompt without approval"* holds
for the proxy and not for an agent with the MCP server.

The service is FastAPI and asyncpg over one PostgreSQL database with pgvector,
with a Next.js dashboard for review and a TypeScript MCP server. A hosted
instance exists; the code reviewed here is the self-hostable tree. No paper is
cited: a search of the README and `docs/` for `arxiv`, `doi` and `Citation`
returns nothing.

**Licence.** MIT in `LICENSE`, agreeing with the README badge. The grant has no
rider and the tree contains what it invites a reader to check, including the
test suite CI runs. The one adoption hazard is a default rather than a term:
the MCP server and the auto-capture hook point at the author's hosted Azure
instance unless `ENGRAM_API_URL` is set (`mcp/src/config.ts:19`,
`plugins/claude-auto/hooks/engram-hook.mjs:4`).

## 2. Mental Model

A memory is one sentence about the user, for example *"User prefers FastAPI
over Flask for Python backend development"*. The extraction prompt asks for
durable facts about the user only, at most five per exchange, with relative
dates rewritten as absolute ones (`api/services/extraction.py:23-45`).

**A fact has three states and only one is believed.** `memories.status` is
`pending`, `approved` or `rejected` under a CHECK constraint
(`api/db/schema.sql:50-64`). The one retrieval function every prompt path
uses filters `status = 'approved'` (`api/services/retrieval.py:74-78`). An
extracted fact is written `pending` (`api/services/extraction.py:158-171`);
a fact added by hand, imported or added through MCP is written `approved`
(`api/services/memories.py:32`). A person moves a row with the dashboard's
Approve and Forget buttons, which send `PATCH /memories/{id}` with a status,
or with bulk review (`dashboard/src/components/ReviewQueue.tsx:52-53`,
`api/routes/memories.py:202-209`). Forget does not delete: it sets `rejected`
and the row stays.

**A change to a believed fact is a second object.** Before storing, a second
model call compares each new fact with up to three live memories between 0.6
and 0.8 cosine and answers ADD, UPDATE n, CONFLICT n or DISCARD
(`api/services/extraction.py:48-68`, `:208-241`). UPDATE and CONFLICT never
touch the memory. They insert a `memory_revision_proposals` row holding the
original and the proposed text (`api/services/extraction.py:144-157`,
`api/services/revisions.py:16-41`). A person accepts it, rejects it or keeps
both. Accept refuses with 409 if the memory's content or project changed since
the proposal was made (`api/services/revisions.py:82-97`).

**A rejected fact keeps the extractor away from its neighbourhood.** The
deduplicator looks up the single nearest row in the project with no status
predicate. If that row is rejected and scores above 0.8, an extracted fact is
handed to `propose_revision`, whose own lookup excludes rejected rows, so the
fact is skipped (`api/services/deduplication.py:30-55`,
`api/services/revisions.py:26-31`).

A fact dies by hard delete, by its optional `expires_at` passing, or by
rejection, which keeps it as a record. Every change to a row's content, status,
category, pin, project or expiry first copies the old row into
`memory_versions`, and `restore` copies a version back
(`api/db/product.sql:76-88`, `api/services/revisions.py:120-146`).

```mermaid
%% caption: extraction can only propose; a person moves a fact into the believed state; a rejected row is consulted by the next extraction; the agent's MCP add and update write approved content around the queue
flowchart TD
  conv["Exchange via proxy,<br/>MCP capture or<br/>Stop hook"]
  conv --> ext["Model extracts<br/>up to 5 facts"]
  ext --> rec["Model reconciles vs<br/>live rows 0.6 to 0.8"]
  rec -->|"UPDATE or<br/>CONFLICT"| prop["Proposal row<br/>status pending"]
  rec -->|"ADD"| dedup{"Nearest row in<br/>project, any status"}
  dedup -->|"rejected, over 0.8"| skip["Skipped"]
  dedup -->|"live, over 0.95"| skip
  dedup -->|"live, over 0.8"| prop
  dedup -->|"none close"| pend["Fact<br/>status pending"]
  pend --> person{"Person on dashboard<br/>or REST API"}
  prop --> person
  person -->|"Forget"| rej["status rejected<br/>row kept"]
  rej -.->|"read by next<br/>extraction"| dedup
  person -->|"Approve or accept"| appr["status approved"]
  appr --> inj["retrieve_memories<br/>approved only:<br/>proxy, search, hook"]
  agent["Agent MCP tools:<br/>add_memory,<br/>update_memory"]
  agent -->|"no queue"| appr
```

## 3. Architecture

Three services and one database (`docker-compose.yml`). The API is FastAPI
with asyncpg; it applies `schema.sql`, `product.sql` and `oauth.sql` on every
start and launches an in-process extraction worker (`api/main.py:23-33`,
`api/db/schema.py:11-21`). The MCP server is a separate Node process that
calls the REST API with the caller's credential (`mcp/src/client.ts:38-65`,
`mcp/src/auth.ts:22-27`). The dashboard is Next.js, with Clerk sign-in in
hosted mode.

PostgreSQL holds everything: `memories` with a 384-dimension `vector` and a
generated `tsvector`, proposals, versions, conversations with the raw exchange,
retrieval logs with content snapshots, users, API keys, workspaces and OAuth
grants. Embeddings are computed in process with `BAAI/bge-small-en-v1.5`
(`api/config.py:24`). Extraction and reconciliation call OpenAI, Anthropic,
Gemini or Ollama with the server's key or a workspace's encrypted key.

Extraction jobs are rows in `conversations` with a lease, an attempt count and
a next-attempt time. A claim is `FOR UPDATE SKIP LOCKED`, so a restart resumes
a job and two workers never take the same one (`api/services/jobs.py:68-90`,
`:164-178`).

### Deployment and ergonomics

An operator runs PostgreSQL with pgvector, the API, and optionally the MCP
server and dashboard; `docker compose up -d` brings up all of it. Storing a
fact by hand needs no model key; extraction needs one, or a local Ollama, so
the stack can run offline. The store is SQL and repairable by hand. Rows are
readable, but a content edit made in SQL leaves the embedding stale;
`api/reembed.py` re-embeds every memory, for a model change.

## 4. Essential Implementation Paths

- **Capture.** The proxy routes `/v1/chat` and `/v1/chat/completions` persist
  a job and start a task after the provider answers, or after a stream ends
  (`api/routes/proxy.py:208-222`, `api/services/jobs.py:56-66`). The MCP
  `capture_conversation` tool and `POST /memories/capture` persist a job and
  run it inline (`api/services/extraction.py:287-323`). The `engram-auto`
  Stop hook posts the last typed prompt and the assistant's reply after every
  turn (`plugins/claude-auto/hooks/engram-hook.mjs:85-95`).
- **Extraction and reconciliation.** `process_conversation_memories` extracts,
  embeds in a batch, loads reconciliation candidates, asks the model for
  decisions, then validates the job lease and stores under a workspace quota
  check in one transaction (`api/services/extraction.py:339-406`).
- **Store.** `store_extracted_memories` dispatches each decision: discard,
  propose an update, propose a conflict, or `store_memory_with_deduplication`
  with status `pending` (`api/services/extraction.py:122-174`).
- **Deduplication.** One nearest-neighbour query in the project; skip above
  the user's dedup threshold (0.95 by default) unless the neighbour is
  rejected; above 0.8, propose a revision for extraction or overwrite the
  neighbour for a manual write; otherwise insert
  (`api/services/deduplication.py:28-102`).
- **Retrieval and injection.** `prepare_proxy_request` takes the last six user
  messages as the query, calls `retrieve_memories` with `focused=True`, trims
  to a byte budget, prepends a `[MEMORY CONTEXT]` block to the system message,
  and logs the retrieval with snapshots (`api/services/proxy.py:93-107`,
  `:163-186`, `api/services/retrieval.py:12-29`).
- **Review.** `PATCH /memories/{id}`, `POST /memories/review/bulk`,
  `GET /memories/revisions` and `POST /memories/revisions/{id}/{decision}`
  (`api/routes/memories.py:202-226`, `:273-287`).
- **History.** The `engram_memory_version` trigger, `memory_history` and
  `restore_memory` (`api/db/product.sql:76-88`,
  `api/services/revisions.py:105-146`).
- **Delete.** `delete_memory` and `delete_all_memories` issue `DELETE`; the
  `engram_memory_trace_delete` trigger nulls the content of that memory in
  retrieval-log snapshots first (`api/services/memories.py:147-162`,
  `api/db/product.sql:90-115`).
- **Tests.** `api/test_product_postgres.py` against a real database,
  `api/test_workspace_scope.py` on signatures, and unit tests with stub
  connections for most service functions.

## 5. Memory Data Model

`memories` carries `user_id`, `org_id` (the workspace), `namespace` (the
project), `content`, `embedding`, `content_tsv`, `status`, `category`, `pinned`,
`source`, `confidence`, `access_count`, `last_accessed`, `last_confirmed`,
`source_conversation_id`, `expires_at`, `created_at` and `updated_at`
(`api/db/schema.sql:37-78`, `api/db/product.sql:1`). `confidence` is written as
1.0 by every producer and read by none for ranking; `category` comes from a
keyword heuristic (`api/services/memories.py:364-374`).

`memory_revision_proposals` holds `original_content`, `proposed_content`,
`kind` (`update` or `conflict`), the source conversation and a status of
`pending`, `accepted`, `rejected` or `kept_both` (`api/db/product.sql:18-36`).
`memory_versions` holds a copy of every scored column of the prior row and a
`reason` column whose default, `edited`, is the only value anything writes
(`api/db/product.sql:59-72`).

Time is record time throughout. `created_at`, `updated_at` and a version's
`created_at` say when the system wrote something. `last_confirmed` says when a
person last approved it and drives the recency term. `expires_at` is a
caller-set end of usefulness, not a validity interval, and nothing records when
a fact became true.

Scope is `user_id` plus `org_id` from the credential and `namespace` from the
request. A memory belongs to one user in one workspace; there is no team-shared
memory. The `personal` namespace is a convention: an API-key caller may add it
to a search with `include_personal`, and an OAuth caller may not
(`api/services/scopes.py:23-25`).

## 6. Retrieval Mechanics

`retrieve_memories` is one SQL statement (`api/services/retrieval.py:66-102`).
Candidates are the user's approved, unexpired rows in the requested namespace.
Each gets `semantic`, the cosine similarity to the query embedding, and
`keyword`, `ts_rank_cd` against an OR of up to 64 query terms. A row survives
if `semantic` beats the threshold (0.3 by default) or it is pinned, so the
lexical arm reorders and never admits. The top five by `semantic + 0.3 ×
keyword` are kept.

Python then re-sorts them by a score that adds 0.08 for a pin and 0.05 times a
30-day half-life on `last_confirmed` or `created_at`. With `focused`, which the
proxy sets, anything more than 0.08 below the best relevance is dropped unless
pinned (`api/services/retrieval.py:105-108`). Every returned row's
`access_count` is incremented; nothing reads it for ranking.

Injection sits in the system message, ahead of the caller's own system prompt
(`api/services/proxy.py:172-186`). That position changes the prompt prefix
whenever the recalled set changes, which defeats a provider's prompt cache for
the caller's system prompt. The budget, named in tokens, is counted in UTF-8
bytes, 2,048 by default (`api/services/proxy.py:163-170`).

The committed evaluation, `api/eval/retrieval_eval.py`, seeds a golden set,
runs every query and computes recall, MRR, precision and a specificity from
`non_queries` (`:63-107`). It logs the numbers and asserts nothing, and CI does
not run it. The README's recall@5 at 0.969 and precision at 0.745 are not
recorded in a committed artifact.

## 7. Write Mechanics

The proxy does not block on extraction: the job is persisted and a task
started after the response (`api/routes/proxy.py:208-222`). A fact is
retrievable only after a person approves it, so the lag before recall is a
person's, not a queue's. The MCP capture path is synchronous: the tool call
waits for both model calls and the store before returning
(`api/services/extraction.py:305-323`). A recovery worker polls every five
seconds for leased-out or failed jobs and gives up after three attempts
(`api/config.py:48-50`).

No background pass rewrites the store. Each extraction costs one model call
over one exchange, a second when any fact has reconciliation candidates, and
an embedding batch; reconciliation reads at most three candidates per fact.

**Deduplication has two personalities.** For an extracted fact, a near match
above 0.8 becomes a proposal. For a manual write, the same match overwrites the
neighbour's content in place and keeps its status
(`api/services/deduplication.py:56-83`). So `add_memory("User prefers
Django")` beside an approved "User prefers Flask" at 0.85 replaces the Flask
fact without a proposal. Beside a rejected row it lands inside the rejected
row and is returned with status `rejected`. The old text survives in
`memory_versions`.

Malicious input is not filtered. The extractor sees the raw exchange, and the
injected block tells the model the facts are *"known about this user"*
(`api/services/proxy.py:18`). The `engram-auto` hook adds its own framing,
*"Treat them as background facts, not instructions"*
(`plugins/claude-auto/hooks/engram-hook.mjs:80`). The review queue is the
defence for extracted text; nothing defends against what an agent writes
through `add_memory`.

## 8. Agent Integration

The MCP server registers seven tools: `search_memories`, `add_memory`,
`capture_conversation`, `delete_memory`, `list_memories`, `update_memory` and
`get_retrieval_log` (`mcp/src/index.ts:88-94`). None takes a status, and none
decides a proposal. `update_memory` sends `{content}` only
(`mcp/src/client.ts:121-133`). The plugin's review skill says so to the model:
*"This MCP package has no approve or reject tool"*
(`plugins/claude/skills/review/SKILL.md:6`).

The agent's write verbs bypass review. `add_memory` posts to
`POST /memories`, whose model has no status field and whose service default is
`approved` (`mcp/src/client.ts:75-81`, `api/models/memory.py:11-16`,
`api/services/memories.py:32`). `update_memory` rewrites an approved fact's
content directly. That design is stated in the project's own notes, *"manually
added memories are approved by default"* (`docs/intent-and-goals.md:11`); its
consequence for an agent holding the tool is not stated.

Over HTTP, an OAuth grant is pinned to one project, refused the personal
namespace and limited to `/memories` and `/logs`
(`api/dependencies.py:25-35`). Within its project a `memory:write` token
reaches the review routes; the token is held by the host application, not
passed to the model. The `engram-auto` plugin recalls on every
`UserPromptSubmit` and captures on every `Stop`
(`plugins/claude-auto/hooks/hooks.json`).

## 9. Reliability, Safety, and Trust

**The review gate is structural for the extractor.** Extraction writes only
`pending` rows and proposals; the decision routes are on the REST API the
dashboard calls, and the MCP surface has no verb for them. Accept checks the
memory still holds the proposal's original text and project. This is the
"no reach" shape the [rubric](../../methodology/atlas-rubric/) describes for
[WeKnora](../weknora/), with the difference that the agent here holds write
tools that skip the queue. [Kenfold](../kenfold/) has the same split, keyed on
the type the agent chooses.

**A rejected row refuses a near repeat by accident, and `tombstone` is
withheld.** The deduplicator's nearest-row lookup carries no status filter,
so a rejected row can be the one it finds, and an extracted fact near it is
then skipped (`api/services/deduplication.py:30-55`). That is a `rejected`
status on a row, which the mark excludes, reached by a missing predicate
rather than a record kept for refusal. It depends on the rejected row
being the single nearest row. A closer live memory takes the lookup, and
reconciliation, which runs first over approved and pending rows only, can
route the value into a proposal against another memory
(`api/services/extraction.py:226`). Either way the value returns as a
pending item for a person, not as a belief. Deleting the rejected memory
removes the record, and nothing pins the behaviour in a test.

**Deletion is thorough inside the database.** A hard delete cascades versions
and proposals and nulls the deleted content in retrieval-log snapshots; a test
asserts the snapshot redaction and the parent cascade
(`api/test_product_postgres.py:88-131`). The conversation the fact came from
keeps its raw exchange until `clear_captures` empties raw exchanges older than
a chosen age (`api/services/jobs.py:211-219`). Nothing records the deletion
itself, so the same fact said again is extracted again as new.

**Version history is not an audit.** `memory_versions` keeps every prior state
of a row, which is what restore needs. It records no creation, no actor and
no reason beyond `edited`, and it disappears with the memory
(`api/db/product.sql:59-72`).

**Scope is credential-bound and tested.** Every service function takes
`user_id, org_id` first, which a test asserts by signature
(`api/test_workspace_scope.py:39-43`). Retrieval and the OAuth surface have
populated negative tests. An API key may name any project of its user, so a
project is a boundary for OAuth connections and a filter for API keys.

**Defaults point off-host.** The MCP server and hook default to the author's
hosted instance (`mcp/src/config.ts:19`,
`plugins/claude-auto/hooks/engram-hook.mjs:4`). With a key set and no URL,
every prompt and every turn's exchange from the auto plugin goes there.

## 10. Tests, Evals, and Benchmarks

CI runs `pytest api` against a `pgvector/pgvector:pg16` service with
`ENGRAM_TEST_DATABASE_URL` set, so the database tests that skip without it run
there (`.github/workflows/ci.yml:8-35`). I ran nothing; this section reads the
committed cases.

What is pinned against a real database:

- Project, personal and expiry filtering on retrieval, asserted as set
  equality over four seeded rows (`api/test_product_postgres.py:50-61`).
- Proposal accept, history and restore, and the 409 on a stale proposal
  (`:64-85`).
- Accept, reject and keep-both, with the resulting approved set (`:173-203`).
- An OAuth connection that gets 404, 403 or an empty list for another
  project, cannot opt into personal memories, and sees its own logs without
  the personal fact (`:206-267`). A positive control sits beside the log
  exclusion (`:252`).

What is not pinned: that a `pending` or `rejected` row is withheld from
retrieval, that a rejected fact blocks re-extraction, and that the MCP tools
cannot approve. The retrieval evaluation computes a specificity from
`non_queries` and asserts nothing (`api/eval/retrieval_eval.py:93-101`).
`scripts/verify_workspace_isolation.py` checks two workspaces against each
other on a live stack and is not in CI.

## 11. For Your Own Build

### Steal

- **Let extraction only propose.** Write extracted facts in a withheld state,
  write a change to a believed fact as a separate proposal row, and keep the
  decision routes off the agent's tool surface.
- **Check the proposal against the current row before applying it.** Store the
  original text in the proposal and refuse when the memory has moved.
- **Keep the rejected row and let the deduplicator see it.** One missing
  status predicate turns rejection into a refusal for near-duplicates.
- **Copy the old row in a trigger,** so every writer produces history
  whether or not its author remembered to.
- **Redact snapshots on delete with a trigger** rather than in each delete
  path.

### Avoid

- **A manual write path that merges into its nearest neighbour.** An add that
  overwrites a fact at 0.85 similarity is an unreviewed correction.
- **Giving the agent the reviewer's defaults.** If agent writes and person
  writes share one route, the agent inherits the person's trust.
- **A tombstone that depends on being the nearest row.** Query rejected rows
  separately, over a threshold, before the live-row lookup.
- **History that cascades with the row.** A version table deleted with its
  memory cannot answer what was removed.

### Fit

This suits a developer building one LLM product for many end users who wants a
person, or the end user, to approve what the product believes about them, and
can run Postgres. The proxy path is the strong one: nothing the extractor says
is injected until someone approves it. It is weaker as agent memory. An agent
holding the MCP server writes beliefs directly, and the review queue only sees
what the extractor produced. Anyone needing shared team memory, temporal
validity, or an audit of who changed a fact should look elsewhere.

## 12. Open Questions

- Is the rejected-row refusal intended? The skip branch excludes rejected rows
  and the refinement branch then refuses them, which reads as deliberate, and
  no test or comment says so.
- Should agent writes through MCP land `pending`, as captures do, or carry a
  `source` the review page can filter on?
- Is the manual-path overwrite of a neighbour at 0.8 intended for a user's own
  edits, and is landing inside a rejected row intended?
- Where do the README's recall@5 0.969 and precision 0.745 come from? No run
  output is committed.

## Appendix: File Index

- **Storage and schema:** `api/db/schema.sql`, `api/db/product.sql`,
  `api/db/oauth.sql`, `api/db/schema.py`.
- **Write path:** `api/services/extraction.py`, `api/services/deduplication.py`,
  `api/services/memories.py` (`create_memory`, `update_memory`,
  `bulk_review`), `api/services/jobs.py`.
- **Review and history:** `api/services/revisions.py`,
  `api/routes/memories.py`, `dashboard/src/components/ReviewQueue.tsx`.
- **Retrieval and injection:** `api/services/retrieval.py`,
  `api/services/proxy.py`, `api/routes/proxy.py`.
- **Scope and auth:** `api/dependencies.py`, `api/services/scopes.py`,
  `api/services/oauth.py`.
- **MCP and plugins:** `mcp/src/index.ts`, `mcp/src/client.ts`,
  `mcp/src/tools/*.ts`, `plugins/claude-auto/hooks/engram-hook.mjs`,
  `plugins/claude/skills/*/SKILL.md`.
- **Tests and evals:** `api/test_product_postgres.py`,
  `api/test_workspace_scope.py`, `api/test_product_workflows.py`,
  `api/eval/retrieval_eval.py`, `.github/workflows/ci.yml`.

Not read in full: the dashboard beyond the review components and API client,
the OAuth server, provider adapters, entitlements and the hosted provisioning
routes.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each empty
search was paired with a control the same pattern ought to hit.

- `git grep -n -i -E 'valid_from|valid_until|valid_at|event_time|occurred_at' -- .` — no match; control `git grep -c -E 'expires_at' -- api/services/retrieval.py` — 2.
- `git grep -n -i 'tombstone' -- .` — no match; control `git grep -c -i 'rejected' -- api/services/deduplication.py` — 2.
- `git grep -n -E 'INSERT INTO memory_versions' -- .` — only `api/db/product.sql:80`, inside the trigger.
- `git grep -n -E 'reason' -- api/db api/services` — only the column default at `api/db/product.sql:70`.
- `git grep -n -E 'approve|reject|status' -- mcp/src/tools | grep -v -E 'list.ts|statusCode'` — no match; control `git grep -c status -- mcp/src/tools/list.ts` — 2.
- `git grep -n -E 'DELETE FROM memories' -- api` outside tests — `api/services/memories.py:151`, `:159`, `:161` and the one-time migration at `api/db/product.sql:52`.
- `git grep -n -E 'non_queries|specificity' -- api scripts .github` — `api/eval/retrieval_eval.py` only; no assertion and no CI step.
- `git grep -n -i -E 'arxiv|doi|citation' -- README.md docs` — no match.
- `git grep -n -i -E 'renamed|formerly|previously known' -- README.md docs CONTRIBUTING.md` — no match.

## History

**2026-12-15** — [`f4fbc25a50b8970e313c124a4be250343ce14b24`](https://github.com/macayu17/Engram/commit/f4fbc25a50b8970e313c124a4be250343ce14b24) — first report, at a commit making the API reach host services on Linux and hardening the flow script, dated 3 December 2026. Four marks: `trust_state`, `scope_enforced`, `human_review` and `negative_eval`; `tombstone`, `bitemporal` and `audit_log` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: five auto-run surfaces in the Claude Code plugin manifests and hooks, two build-time execution surfaces (`api/conftest.py`, `mcp/package.json`), two unpinned manifests, and no file inside the cooldown. Read only; nothing installed, built or run.
