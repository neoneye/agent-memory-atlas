---
title: "Textrawl"
eyebrow: "A personal knowledge server whose default tool surface can write a memory and has no verb to forget one"
description: "A self-hosted TypeScript MCP and REST server over Postgres and pgvector: documents, an entity-observation memory graph, saved conversations and LLM insights, searched hybrid."
root: ../..
page_kind: system
source_name: "jeffgreendesign/textrawl"
source_url: https://github.com/jeffgreendesign/textrawl
archive_name: "jeffgreendesign--textrawl"
revision: 463a3e701c7cab0bc999093198ba33db2ae92fd0
revision_url: https://github.com/jeffgreendesign/textrawl/commit/463a3e701c7cab0bc999093198ba33db2ae92fd0
analyzed_at: 2026-12-19
licence: "MIT in LICENSE, agreeing with package.json and desktop/package.json; no rider; no SECURITY.md"
size: "22,426 lines of TypeScript in 111 source files under src, 4,946 lines of SQL in 28 setup and migration scripts, 11,009 lines of CLI converters under scripts/cli and 16,049 lines of dashboard and desktop TypeScript"
activity: "563 commits from 31 December 2025 to 21 November 2026, 311 by Jeff Green and 239 under the author name Claude; version 0.4.1 by release-please, the pin four commits after the textrawl-v0.4.1 tag"
tests: "44 vitest files under src with 389 it() cases, the memory ones with every database and model call mocked; ci.yml runs them through pnpm verify on pushes and pull requests to main; a separate dashboard vitest file"
capabilities: ""
stack_storage: "postgres"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "An observation: one sentence about a named, typed entity, with a source label, confidence 1.0, valid_from and an optional valid_until; directed relations between entities; beside them conversation summaries with turns, LLM insights and chunked documents"
  storage: "Postgres with pgvector, set up by hand from SQL scripts: memory_entities, memory_observations with a generated tsvector and HNSW index, memory_relations, conversation_sessions and conversation_turns, proactive_insights, documents and chunks; an unwired claims table"
  retrieval: "Postgres functions fuse ts_rank_cd full text and pgvector cosine by reciprocal rank at k 60, dropping observations past valid_until; ask merges documents, memory, conversations and insights by raw score, with insights at a fixed 0.5"
  write: "The model calls remember with facts and relations; optional Claude Haiku extraction from notes, clipped URLs, uploads and an extract_memories tool; exact-text or cosine 0.95 dedupe per entity; no write is reviewed"
  update_delete: "No update. forget_entity deletes a whole entity found by ILIKE with LIMIT 1 and cascades; it and delete_conversation exist only under MCP_TOOLSET full or legacy; observation, relation and turn deletes have no caller"
  scoping: "One owner per deployment behind one bearer token or Google OAuth; no scope key on any memory row; an audience argument chooses which source types ask and search read, defaulting to the owner"
  integration: "Streamable HTTP MCP with three tool surfaces, seven workflow tools by default; read-only REST memory routes; an A2A task endpoint; a Next.js dashboard and an Electron uploader"
  background: "Memory extraction on document ingest when enabled; an insight scan driven by an external cron through POST /insights/scan that synthesises connections with Claude Sonnet; no consolidation, decay or expiry sweep"
  trust: "None on memory. Confidence is 1.0 on every write path; source is a label the caller picks; insights carry new, seen and dismissed, and ask returns dismissed ones; a claims table with review states has no writer"
  strengths: "An entity-observation-relation schema with hybrid search done entirely in SQL; a default MCP surface that keeps destructive tools off family-facing clients, asserted by a test; MCP elicitation before deletes"
  risks: "On the default surface nothing a model or person can reach corrects or forgets a memory; the family audience is a caller argument that two read paths skip; forget_entity matches by ILIKE and can delete an entity other than the one named"
---

## 1. Executive Summary

Textrawl is a single-owner knowledge server. It keeps imported documents, an
entity-observation memory graph, saved conversation summaries and LLM-written
insights in Postgres, and serves them over MCP, REST and A2A. Its memory is
the reference MCP knowledge-graph shape moved into SQL. Facts are
observations about typed entities, searched by reciprocal-rank fusion of full
text and pgvector inside Postgres functions. The notable engineering is the
tool-surface split: the default `normal` surface advertises seven workflow
tools and keeps every destructive tool off it, and a test asserts the split.
The weak part is that the same split leaves nothing able to correct or forget
a memory. On the default surface `remember` writes, and no tool or route
deletes, expires or edits an observation. Where `forget_entity` is
reachable, it removes a whole entity found by an unescaped `ILIKE`.

The privacy boundary the code calls central is an argument the caller
chooses. `ask` and `search` accept an `audience`, default it to the owner, and
accept an `allowCrossProfile` override on the same call. `daily_briefing` and
the A2A task route read private sources without consulting it. No paper is
cited. `docs/research/memory-systems.md` and `TODO.md` survey Mem0, Graphiti
and others and plan bi-temporal lineage as future phases. No benchmark
harness or result is committed.

**Licence.** MIT in `LICENSE`, copyright "Textrawl Contributors", matching
the `license` fields in `package.json` and `desktop/package.json`. Nothing
in the tree narrows the grant.

## 2. Mental Model

A memory is an observation: one string attached to an entity row, where the
entity is unique on `(name, entity_type)` and the type is one of seven values
(`scripts/setup-db-memory.sql:9-19`, `:24-35`). Relations join two entities
by a free-text type (`scripts/setup-db-memory.sql:40-50`). The model writes
both through `remember`, and an optional Claude extraction pass writes them
from notes, clipped pages and uploaded documents
(`src/tools/remember.ts:38-152`, `src/services/memory-extraction.ts:392-402`).

An observation has no state. Every write path stores it with `confidence`
1.0 and leaves `valid_from` to the column default `NOW()`
(`src/db/memory-observations.ts:50-62`). It is searchable at once and every
reader treats it as true. `source` is one of `conversation`, `note`,
`document`, `manual` or `extraction`, and on `remember` the caller picks it
(`src/tools/remember.ts:52-55`).

A memory leaves search in three ways, none of them on the default surface:

- **Expiry.** `remember_fact`, a legacy tool, takes a `validUntil` date, and
  the search functions drop a row once it passes
  (`src/tools/memory.ts:280-285`, `scripts/setup-db-memory.sql:172`, `:185`).
  The row is deleted only by `cleanup_expired_observations()`, whose schedule
  is a commented `pg_cron` line (`scripts/setup-db-memory.sql:321-338`).
- **Entity deletion.** `forget_entity` deletes the entity and cascades to
  every observation and relation on it (`src/tools/memory.ts:837-935`).
- **Direct SQL.** `deleteObservation`, `expireObservation`,
  `deleteObservationByContent`, `deleteRelation`, `updateRelationStrength`,
  `deleteTurn` and `deleteTurnsAfter` exist in the data layer, and nothing in
  the tree calls them (Recorded searches).

Nothing records that a memory was removed. The next `remember` or extraction
that states the same fact creates it again.

The diagram follows one fact from its write to its only exits.

```mermaid
%% caption: A fact is written with no state and found at once; on the default surface nothing removes it, and where forget_entity exists the next extraction can write it back
flowchart TD
  w["remember, or Claude<br/>extraction from a note,<br/>URL or upload"]
  w --> ent["getOrCreateEntity:<br/>upsert on<br/>name + type"]
  ent --> dup{"same text on this<br/>entity, or cosine 0.95<br/>in the global top 10?"}
  dup -->|"yes"| skip["reported duplicate,<br/>nothing stored;<br/>an expired row<br/>counts as a match"]
  dup -->|"no"| obs["observation row:<br/>confidence 1.0,<br/>valid_from NOW,<br/>no state"]
  obs --> read["ask, search,<br/>query_memory: RRF of<br/>FTS and vector,<br/>expired rows hidden"]
  read --> out{"how it leaves"}
  out -->|"normal surface"| none["no verb: REST<br/>memory routes<br/>are GET only"]
  out -->|"full or legacy"| fe["forget_entity: first<br/>ILIKE match, whole<br/>entity, cascade"]
  out -->|"remember_fact<br/>validUntil"| exp["hidden after the<br/>date; deleted by a<br/>cron left commented"]
  fe --> back["no record kept:<br/>the next extraction<br/>writes it again"]
```

## 3. Architecture

One Node 22 process built with esbuild. `src/index.ts` mounts Express with
the MCP Streamable HTTP endpoint at `/mcp` behind `bearerAuth`
(`src/index.ts:104`), the REST routers under `/api`
(`src/index.ts:139-143`), an A2A agent card and task route, and OAuth routes
when `GOOGLE_CLIENT_ID` is set (`src/index.ts:61-65`).

`createMcpServer` picks one of three tool surfaces from `MCP_TOOLSET`, which
defaults to `normal` (`src/utils/config.ts:108`, `src/server.ts:89-110`):

- **`normal`**: `ask`, `search`, `get_document`, `capture`,
  `daily_briefing`, `timeline`, and `remember` when `ENABLE_MEMORY` is true
  (`src/server.ts:131-145`). `EXPOSE_ADMIN_TOOLS` adds health, stats, the
  insight tools and Postgres analysis (`src/server.ts:152-165`).
- **`full`**: the above plus the granular legacy tools, which include
  `remember_fact`, `query_memory`, `relate_entities`, `forget_entity`,
  `extract_memories`, `build_knowledge` and the conversation tools
  (`src/server.ts:171-182`).
- **`legacy`**: the granular tools alone (`src/server.ts:188-215`).

Storage is Postgres with pgvector. Neon is the documented host, and any
pgvector Postgres works. There are no migrations in code. The operator runs
`scripts/setup-db.sql`, then `setup-db-memory.sql`,
`setup-db-conversation.sql`, `setup-db-insights.sql` and others with `psql`,
choosing the variant whose vector width matches the embedding provider.
Embeddings come from OpenAI, Google or Ollama. Extraction uses Anthropic's
API with `claude-haiku-4-5` by default, and insight synthesis uses
`claude-sonnet-5` (`src/utils/config.ts:80-94`). Large uploads go through
Google Cloud Storage and Cloud Tasks when those are configured.

### Deployment and ergonomics

It needs a Postgres with pgvector and an embedding provider before
`remember` will store a fact (`src/tools/remember.ts:98-105`). With Ollama
and a local Postgres it runs offline, with extraction and insights off,
since both need an Anthropic key. The install path is `pnpm install`, an
interactive `pnpm setup`, several `psql -f` runs and `pnpm dev`; there is a
Dockerfile and two compose files. When neither `API_BEARER_TOKEN` nor
`GOOGLE_CLIENT_ID` is set, `bearerAuth` lets every request through
(`src/api/middleware/auth.ts:24-27`). The store is ordinary SQL tables, so a
person can repair or delete a fact by hand with `psql`. For the memory
tables that is the only per-fact correction path the tree offers.

## 4. Essential Implementation Paths

**Capture.** `remember` validates up to 50 facts and 50 relations and hands
them to `runBuildKnowledge`, which loops `runRememberFact` and `runRelate`
and collects per-item errors (`src/tools/remember.ts:107-126`,
`src/tools/memory.ts:196-242`). `runRememberFact` upserts the entity, embeds
the observation, checks for a duplicate and inserts
(`src/tools/memory.ts:89-121`). `runRelate` infers a missing entity type
from `findEntityByName`, else `concept` (`src/tools/memory.ts:141-166`).

**Extraction.** `extractMemoriesFromText` truncates to 30,000 characters,
sends one prompt asking for explicitly stated facts as JSON, and filters the
result by shape (`src/services/memory-extraction.ts:56-90`, `:128-131`,
`:177-217`). `storeExtractedMemories` writes entities, deduplicated
observations and relations, creating relation endpoints as `concept` when
absent (`src/services/memory-extraction.ts:251-387`). It is reached from the
note and URL cores behind `capture`, `add_note` and `save_url` when
`extractMemories` is set, from the legacy `extract_memories` tool, and from
`onDocumentIngested` after an upload when `ENABLE_MEMORY_EXTRACTION` is on (`src/tools/note.ts:74`,
`src/tools/url.ts:208`, `src/tools/memory.ts:1025`,
`src/services/pipeline.ts:38-71`).

**Retrieval.** `hybridMemorySearch` calls `memory_hybrid_search`, which takes
the top `2 × limit` from full text and from cosine distance and fuses them by
RRF at k 60 (`src/db/memory-search.ts:115-161`,
`scripts/setup-db-memory.sql:139-207`). `query_memory` has search, entity and
list modes (`src/tools/memory.ts:528-716`). `ask` runs documents, memory,
conversations and insights in sequence and sorts the union by score
(`src/tools/ask.ts:78-158`).

**Forget.** `forget_entity` resolves the name with `findEntityByName`, offers
a dry run, then calls `confirmDestructive` and `deleteEntity`
(`src/tools/memory.ts:870-911`). `delete_conversation` follows the same shape
for a session (`src/tools/conversation.ts:632-687`).

**Background.** `runInsightScan` fetches recent chunks, finds cross-document
neighbours and outliers, asks the model for insights, embeds them, drops
near-duplicates and stores the rest (`src/services/insight-analysis.ts:79-180`).
An external scheduler drives it through `POST /insights/scan`
(`src/api/insight-routes.ts:83`).

**Tests.** Mocked unit tests for the tools and services; see section 10.

## 5. Memory Data Model

`memory_entities` holds `name`, `entity_type`, `description`, an embedding
and metadata, unique on `(name, entity_type)`
(`scripts/setup-db-memory.sql:9-19`). The constraint compares names
case-sensitively and every lookup compares them case-insensitively.
`memory_observations` carries `content`, `source`, `confidence`,
`valid_from`, `valid_until`, an embedding, metadata, `created_at` and a
generated English `tsvector` (`scripts/setup-db-memory.sql:24-35`, `:77-79`).
`memory_relations` is unique on `(from, to, relation_type)`, with a
`strength` that every writer leaves at 1.0
(`scripts/setup-db-memory.sql:40-50`, `src/db/memory-relations.ts:71`).

No memory row carries a user, project, agent or audience. The RLS block in
the memory schema is commented out, and `scripts/security-rls-memory.sql`
denies the Supabase `anon` and `authenticated` roles rather than
partitioning by owner (`scripts/setup-db-memory.sql:297-316`,
`scripts/security-rls-memory.sql:6-7`).

The temporal columns are declared wider than they are used. `valid_from` has
a default and no writer, so it equals the insert time on every row
(`src/db/memory-observations.ts:50-53`). No read returns it:
`get_entity_context` returns `created_at` (`scripts/setup-db-memory.sql:236-242`).
`valid_until` is an expiry, not a validity interval. Only `remember_fact`
sets it, from a caller string, and `remember` and extraction write null
(`src/tools/memory.ts:111`, `src/services/memory-extraction.ts:308`). The
documents table has a `content_date` column whose comment separates it from
ingestion time (`scripts/migration-temporal.sql:4-9`). Nothing writes it.
The `timeline` tool reads a `metadata.content_date` key instead, which
nothing writes either (`src/tools/timeline.ts:59-65`).

Conversations are a `conversation_sessions` row with a title, a rolling
summary and its embedding, and `conversation_turns` unique on
`(session_id, turn_index)` (`scripts/setup-db-conversation.sql:9-35`).
Insights are `proactive_insights` rows with a type, title, summary, evidence
JSON, entities, an embedding and `status` in `new`, `seen` or `dismissed`
(`scripts/setup-db-insights.sql:34-51`).

`claims` is the most governed table in the tree, and it is declared and
unwired. It anchors a claim to a verified span of one chunk and carries
`status` in `unreviewed`, `approved` or `rejected`, `state` in `current`,
`stale`, `conflicting` or `superseded`, `superseded_by` and `sensitivity`
(`scripts/setup-db-claims.sql:38-92`). Its header says nothing in the server
reads or writes it. A search of `src`, `scripts/cli`, `dashboard` and
`desktop` finds no reference outside a text test of the SQL
(`scripts/setup-db-claims.sql:6-10`, `src/db/__tests__/claims-schema.test.ts:1-15`).

## 6. Retrieval Mechanics

Every memory read is lexical plus vector inside one SQL function. Full text
uses `websearch_to_tsquery` and `ts_rank_cd`; the vector arm orders by
pgvector cosine distance over an HNSW index; each takes `2 × match_count`.
A full outer join adds `1/(k + rank)` per arm at weight 1.0 and k 60
(`scripts/setup-db-memory.sql:162-206`). Both arms exclude expired
observations unless `include_expired` is passed, and the hybrid caller has
no such argument (`src/db/memory-search.ts:132-143`). `entity_types` is the
only other filter. There is no recency term, reranker or token budget.
Results are capped at 50 and cut to 500 characters in `ask`
(`src/tools/memory.ts:540-549`, `src/tools/ask.ts:112`).

Entity mode returns one entity by `LOWER(name) = LOWER(target) LIMIT 1`,
with no `ORDER BY` and no type. When `Ada` exists as a person and as a
concept, the one returned is whichever Postgres reads first
(`scripts/setup-db-memory.sql:226-231`).

`ask` mixes scores that are not on one scale. Documents, memory and
conversations each return RRF sums, which cannot exceed `2/61`, about 0.033
(`scripts/setup-db.sql:122-123`, `scripts/setup-db-conversation.sql:200-201`).
Insights enter with a fixed score of 0.5 (`src/tools/ask.ts:136-153`).
After the sort and the cut to `2 × limit`, every insight returned outranks
every document, fact and conversation. A query that matches ten insights at
`limit` 5 returns only insights (`src/tools/ask.ts:157-158`). The insight
search passes no status, so dismissed insights are among them
(`src/tools/ask.ts:138-140`, `scripts/setup-db-insights.sql:149`).

`search` fuses differently. `unifiedSearch` multiplies memory scores by
`memoryWeight` and conversation scores by `conversationWeight`, both caller
arguments, before merging with documents (`src/services/search.ts:113`,
`:162`, `:175`).

## 7. Write Mechanics

Writes are hot-path and tool-mediated. `remember` blocks on one embedding
call per fact and two or three queries for dedupe. Extraction adds one
Anthropic call of up to 4,096 output tokens per text
(`src/services/memory-extraction.ts:142-157`). A new observation is
retrievable as soon as the insert commits. During a bulk upload, extraction
can be deferred to a bounded queue the upload processor drains
(`src/services/pipeline.ts:63-70`).

Dedupe is per entity and has two gaps. Stage one is an exact `content` match
on the entity with no expiry clause. Restating a fact whose `valid_until`
has passed returns `duplicate: true` and stores nothing, while search hides
the expired row (`src/db/memory-observations.ts:288-295`). Stage two calls
`memory_semantic_search` for the global top 10 and keeps a hit only if it
belongs to this entity at cosine 0.95 or more. A near-duplicate ranked below
ten other entities' observations is missed
(`src/db/memory-observations.ts:298-330`). Nothing makes `(entity_id,
content)` unique, so two concurrent identical writes can both pass the check
(`scripts/setup-db-memory.sql:24-35`).

Nothing is updated in place. A correction is a second observation beside
the first, and both are returned. An entity upsert can overwrite
`description` and `metadata` when a caller supplies them, and no write path
in the tree supplies them (`src/db/memory-entities.ts:95-101`).

A conversation save overwrites the session summary when it differs, and
appends the supplied turns after the highest existing index. Saving the
same `recentTurns` twice stores them twice
(`src/tools/conversation.ts:109-116`, `:137-140`,
`src/db/conversation-turns.ts:148-156`).

Extracted facts carry `source` `document`, `note` or `extraction` and no
pointer to the document they came from, because `storeExtractedMemories`
passes no metadata (`src/services/memory-extraction.ts:303-309`). The server
has no document delete either (Recorded searches). A fact extracted from a
document can be traced to it only by its wording.

### Operational cost

No background pass rewrites memory. The insight scan reads the chunks since
the last scan, capped at 200 by default, or the whole corpus with
`fullScan`. It makes one synthesis call per scan plus one embedding and one
dedupe query per insight (`src/services/insight-analysis.ts:79-104`,
`:153-171`). Nothing is injected into a prompt automatically. Every read is
a tool call whose result size is set by `limit`.

## 8. Agent Integration

The model holds the write verb and, on the default surface, no correction
verb. `remember` is annotated idempotent and non-destructive and accepts any
`source` label (`src/tools/remember.ts:45-83`). There is no session hook, no
automatic recall and no compaction handling. A client has to call `ask` or
`search` itself.

`forget_entity` and `delete_conversation` ask for a human through MCP
elicitation when the client advertises it, and otherwise accept the model's
own `confirm=true` (`src/tools/lib/confirm.ts:19-62`). The dry run and the
confirmation text both show the name the caller typed, not the name of the
row found (`src/tools/memory.ts:887-900`). `findEntityByName` passes that
name unescaped to `ILIKE ... LIMIT 1` with no `ORDER BY`
(`src/db/memory-entities.ts:179-182`). A name containing `%` or `_` matches
other entities, and a name shared by two types matches either. A deletion
confirmed for `"Ada_"` can remove `Adam`.

The REST memory routes are four `GET`s behind the same bearer token
(`src/api/memory-routes.ts:68`, `:96`, `:124`, `:181`). The dashboard's
memory page reads them. Besides uploads, its one write is
`PATCH /insights/:id/status`, which marks an insight seen or dismissed
(`dashboard/lib/api.ts:817-821`, `src/api/insight-routes.ts:125`).

The A2A task route runs `unifiedSearch` with memories and conversations on
whenever their feature flags are on (`src/api/a2a.ts:87-92`).

## 9. Reliability, Safety, and Trust

**The audience boundary is the caller's declaration.** The access policy
says it is enforced *"on the central routing path — NOT via prompt
instructions"* (`src/services/access-policy.ts:4-9`). What it enforces is a
filter on source types. The key is an `audience` the tool call supplies and
defaults to `private_jeff`, and `allowCrossProfile` on the same call lifts it
(`src/services/access-policy.ts:65-104`, `src/tools/ask.ts:37-46`). The
authenticated principal never reaches it: no handler reads the OAuth email
or the token (Recorded searches). The policy runs on `ask` and `search`.
`daily_briefing`, on the same default surface, returns new insight titles
and summaries with no audience input (`src/tools/briefing.ts:79-94`). The
A2A route reads memory and conversations with none (`src/api/a2a.ts:87-92`).

**A stored audience nothing reads.** `capture` writes an `audience` tag into
document metadata *"for later filtering"*, and no read path filters on it. A
`family_shared` ask returns notes tagged `private_jeff`
(`src/tools/capture.ts:51-54`, `src/tools/note.ts:42`, `src/tools/ask.ts:79-84`).
This is why `scope_enforced` is withheld: neither the tag nor the audience is
a key applied to memory rows on a read.

**OAuth admits any Google account unless an allowlist is set.** The callback
rejects an email only when `OAUTH_ALLOWED_EMAILS` is non-empty, and the
README lists that variable as optional (`src/api/oauth/routes.ts:137-145`,
`README.md:204`). An admitted caller reaches the whole store.

**Prompt-injected memory.** With `extractMemories` on, URL capture sends the
fetched page to the extraction prompt and stores what comes back as facts
about entities, with `source` `document` (`src/tools/url.ts:203-208`).
Nothing marks those facts as third-party, and `ask` returns them beside the
owner's own.

**Withheld marks.**

- **Tombstone: withheld.** `forget_entity` leaves no record, and observation
  dedupe compares only against rows present at write time. The nearest shape is
  insight dedupe. It compares a new insight's embedding with every stored
  insight at cosine 0.92 whatever its status, so a dismissed insight's
  near-duplicate is not created again (`src/services/insight-analysis.ts:188-227`,
  `src/db/insights.ts:299-311`). It blocks a repeat of any stored insight,
  not of a rejected one, and `ask` keeps serving the dismissed row.
- **Trust state: withheld.** Observations have none. `new`, `seen` and
  `dismissed` on insights record whether the owner has looked, and `ask`
  ignores them. The `claims` status and state columns would qualify and have
  no writer.
- **Bi-temporal: withheld.** `valid_from` is never written apart from its
  default and never returned.
- **Audit log: withheld.** No table records a memory mutation. `events` is an
  in-process emitter for the WebSocket feed (`src/services/events.ts:1-35`).
- **Human review: withheld.** No memory waits for anyone. The elicitation
  prompt gates a delete, falls back to the model's own `confirm`, and is not
  a review of content.

## 10. Tests, Evals, and Benchmarks

I read the test files' imports, mocks and case names, and the bodies of the
memory, audience, insight-dedupe and tool-surface tests. I ran nothing: the
read was static, and nothing was installed, built or run.

`vitest.config.ts` includes `src/**/__tests__/**/*.test.ts`: 44 files with
389 `it` cases. `ci.yml` runs them through `pnpm verify` on pushes and pull
requests to `main`, after lint and typecheck (`package.json:22`). Every
memory-related test mocks `pg-client` or the `db/*` modules, and the schema
tests read SQL as text. No committed memory test runs the SQL functions, the
dedupe queries or the cascade.

- `src/__tests__/server-surface.test.ts` builds the server under each
  `MCP_TOOLSET`. It asserts the exact seven-tool default, and that
  `forget_entity` and `delete_conversation` stay off `normal` with admin
  tools on (`src/__tests__/server-surface.test.ts:34-53`).
- `src/tools/__tests__/ask.test.ts` asserts that a `family_shared` call does
  not invoke the memory, conversation or insight search, and that a
  `private_jeff` call does (`src/tools/__tests__/ask.test.ts:60-82`). Every
  search mock returns `[]`. The case asserts which functions were called,
  not that material stayed out of a populated result, so it does not earn
  `negative_eval`.
- `src/tools/__tests__/forget-entity.test.ts` covers the dry run, a declined
  confirmation, a granted one and an unknown name, with `findEntityByName`
  and `deleteEntity` mocked.
- `src/services/__tests__/insight-dedup.test.ts` covers in-batch and stored
  duplicates against a mocked `searchInsights`.
- `src/db/__tests__/claims-schema.test.ts` reads the claims SQL as text and
  asserts its CHECK sets and constraints.

No retrieval-quality test, benchmark harness or result is committed. Tests I
would want first: a `remember` after `forget_entity` showing the fact
returns; a `forget_entity` on a name containing `%`; an `ask` with
`family_shared` against seeded private memory, asserting its absence; and
`daily_briefing` under the same audience.

## 11. For Your Own Build

### Steal

- **Separate the tool surface a model gets from the one an operator gets.**
  An environment switch that drops destructive tools from the default
  registration, with a test asserting the exact list, is cheap and survives
  refactors.
- **Do hybrid fusion in the database.** One SQL function per store that runs
  both arms, applies the same expiry predicate to each and returns fused rows
  keeps the filter from drifting between arms.
- **Elicit before deleting.** Asking the client for a human answer through
  MCP elicitation, after a dry run, is the right shape. Show the row that
  will go, not the string that was typed.

### Avoid

- **A write verb with no correction verb.** If the agent can store a fact
  about a person, something reachable on the same deployment has to be able
  to retract that one fact and remember that it did.
- **A privacy boundary keyed on an argument.** If the audience matters,
  derive it from the authenticated principal and apply it in every reader,
  briefings and agent-to-agent routes included.
- **Merging scores from different scorers by one sort.** A fixed constant
  beside RRF sums decides the ranking by itself.
- **`ILIKE` on a user-supplied name for a destructive lookup.** Escape the
  wildcards and require a unique match before deleting.

### Fit

This suits one person who wants self-hosted search over their own email,
PDFs and notes, with a small fact graph an assistant can add to, and who is
comfortable correcting rows in `psql`. It is wrong for anyone whose memory
must be correctable through the assistant. It is also wrong for a household
that needs the family assistant kept away from the owner's facts, since the
boundary is the family assistant's own argument. The cost is a Postgres and
several hand-run SQL scripts. That is reasonable for the document side and
heavy for a memory that cannot forget one sentence.

## 12. Open Questions

- Whether the family assistant is meant to run with its own credential, and
  how its audience would then be fixed, given that no handler reads the
  principal.
- Whether `TODO.md` Phase 12, bi-temporal observations with
  `invalidated_by`, is the intended path to correction, and what is meant to
  delete a fact before then (`TODO.md:142-158`).
- Whether the claims table will feed `ask`, and whether its `rejected`
  status will block re-extraction or only hide a row.
- How the fixed 0.5 insight score behaves on a real corpus. Answering that
  needs a run.

## Appendix: File Index

- **Schema:** `scripts/setup-db-memory.sql`, `scripts/setup-db-conversation.sql`,
  `scripts/setup-db-insights.sql`, `scripts/setup-db-claims.sql`,
  `scripts/setup-db.sql`, `scripts/migration-temporal.sql`,
  `scripts/security-rls-memory.sql`.
- **Memory data layer:** `src/db/memory-entities.ts`,
  `src/db/memory-observations.ts`, `src/db/memory-relations.ts`,
  `src/db/memory-search.ts`.
- **Write and extraction:** `src/tools/remember.ts`, `src/tools/memory.ts`,
  `src/services/memory-extraction.ts`, `src/services/pipeline.ts`,
  `src/tools/capture.ts`, `src/tools/note.ts`, `src/tools/url.ts`.
- **Retrieval and access:** `src/tools/ask.ts`, `src/tools/search.ts`,
  `src/services/search.ts`, `src/services/access-policy.ts`,
  `src/tools/briefing.ts`, `src/tools/timeline.ts`.
- **Conversations and insights:** `src/tools/conversation.ts`,
  `src/db/conversation-sessions.ts`, `src/db/conversation-turns.ts`,
  `src/services/insight-analysis.ts`, `src/db/insights.ts`,
  `src/tools/insights.ts`.
- **Server, auth, API:** `src/server.ts`, `src/index.ts`,
  `src/utils/config.ts`, `src/api/middleware/auth.ts`,
  `src/api/oauth/routes.ts`, `src/api/memory-routes.ts`, `src/api/a2a.ts`,
  `src/api/insight-routes.ts`, `src/tools/lib/confirm.ts`.
- **Tests:** `src/__tests__/server-surface.test.ts`,
  `src/tools/__tests__/ask.test.ts`, `src/tools/__tests__/forget-entity.test.ts`,
  `src/services/__tests__/insight-dedup.test.ts`,
  `src/db/__tests__/claims-schema.test.ts`, `vitest.config.ts`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `for s in expireObservation deleteObservation deleteObservationByContent updateRelationStrength deleteRelation deleteRelationsBetween deleteTurn deleteTurnsAfter; do git grep -n -w "$s" -- src dashboard desktop scripts/cli | grep -v 'export async function'; done` — no match; control `git grep -n -w deleteEntity -- src/tools/memory.ts` — the import and the call at `src/tools/memory.ts:911`.
- `git grep -n -E "claims|unreviewed" -- src scripts/cli dashboard desktop` — only `src/db/__tests__/claims-schema.test.ts`; control `git grep -c 'create table if not exists claims' -- src/db/__tests__/claims-schema.test.ts` — 1.
- `git grep -n -w audience -- src 'scripts/*.sql' scripts/migrations`, read past tests, OIDC and Cloud Tasks — writers in `capture.ts`, `note.ts` and `url.ts`, readers only the `ask` and `search` arguments, no SQL; control `git grep -c -w audience -- src/services/access-policy.ts` — 12.
- `git grep -n -E 'authInfo|req\.user|req\.auth|OAUTH_ALLOWED_EMAILS' -- src` — only `src/api/oauth/routes.ts:139` and `src/utils/config.ts:122`; control `git grep -c bearerAuth -- src/api/memory-routes.ts` — 6.
- `git grep -n -i 'delete from' -- src`, read past tests — memory, relation, observation, session and turn deletes and one recommendation string in `pg-analyze`, no `documents` or `chunks` delete; control `git grep -c -i 'delete from memory_entities' -- src/db/memory-entities.ts` — 1.
- `git grep -n -E 'valid_from|validFrom' -- src` — `src/types/database.ts:87` and the empty literal at `src/db/memory-observations.ts:323`; control `git grep -c valid_from -- scripts/setup-db-memory.sql` — 2.
- `git grep -l -E 'content_date|contentDate'` — `docs/mcp-tools/timeline.mdx`, `scripts/migration-temporal.sql` and `src/tools/timeline.ts`, no writer.
- `git grep -n -i -E 'audit|append-only|event_log|_history' -- 'scripts/*.sql' 'scripts/migrations/*' src`, read past `pg-analyze` and tests — no match; control `git grep -c -i audit -- docs/archive/security-audit-2026-02.md` — 4.
- `git grep -n -E 'confidence[?]?:' -- src`, read past tests and types — no writer passes a confidence; control `git grep -c confidence -- src/db/memory-observations.ts` — 8.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org|CITATION' -- ':!pnpm-lock.yaml'` — citations of other systems' papers under `docs/` only; `git ls-files | grep -i -E 'bench|eval|citation'` — no match; control `git grep -c -i arxiv -- docs/research/memory-systems.md` — 18.

## History

**2026-12-19** — [`463a3e701c7cab0bc999093198ba33db2ae92fd0`](https://github.com/jeffgreendesign/textrawl/commit/463a3e701c7cab0bc999093198ba33db2ae92fd0) — first report, at a Biome formatting commit on `main` dated 21 November 2026, four commits after the `textrawl-v0.4.1` tag. No mark; each is withheld with its reason in [section 9](#9-reliability-safety-and-trust), and the near-miss on `negative_eval` is in [section 10](#10-tests-evals-and-benchmarks). Screened before reading: auto-run `.claude` and `.cursor` harness files, `preinstall` and `prepare` lifecycle scripts, a non-registry `xlsx` tarball, floating ranges beside one committed lockfile, an inert `.husky` hook, and `AGENTS.md` and `CLAUDE.md` addressed to agents, read as data. Read only; nothing installed, built or run.
