---
title: "Memoria"
eyebrow: "One local daemon, one database per agent, and a review queue an agent can still close"
description: "A local multi-agent memory daemon for macOS: per-agent and shared SQLite scopes, hybrid recall under one hard filter, and imported memories held for review."
root: ../..
page_kind: system
source_name: "Primo-Studio/openclaw-memoria"
source_url: https://github.com/Primo-Studio/openclaw-memoria
archive_name: "Primo-Studio--openclaw-memoria"
revision: 99baf09f4112d84a3deb2c1514dcb3963dd4238f
revision_url: https://github.com/Primo-Studio/openclaw-memoria/commit/99baf09f4112d84a3deb2c1514dcb3963dd4238f
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE (Primo Studio), agreeing with every package.json; no rider"
size: "68,011 lines of TypeScript in 226 files under packages/*/src, excluding UI translations; the engine is packages/core (39,019 lines), whose src/engine/memoria.ts alone is 6,748; a frozen predecessor plugin sits under legacy/"
activity: "565 commits from 25 March to 12 December 2026 on memoria-v1, 540 of them by Hello-Primo under two spellings; package version 0.1.0, OpenClaw adapter 4.0.0"
tests: "189 vitest files (38,340 lines, about 1,880 cases) under packages/*/test, run in CI on Ubuntu and macOS across Node 20, 22 and 24 after a strict build and before a daemon boot test"
capabilities: "trust_state, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "fact lifecycle on every agent read path | packages/core/src/storage/content-schema.ts:53, packages/core/src/storage/content.ts:79 and :456-461, packages/core/src/vector/hybrid.ts:45-56, packages/core/src/engine/memoria.ts:1742-1745 and :6505-6517, packages/core/src/cognition/graph.ts:149 | `lifecycle_state` is a CHECK-constrained column, and `dormant` is documented as awaiting review and excluded from recall. The FTS search, the vector re-filter, graph-neighbour expansion and the triage reads behind memoria_ideas all require `active`, and the recall route hard-codes `includeDormant: false`. A person moves a row out of `dormant` through the review or triage routes, or rejection deletes it. Limits: under the default `auto-private` mode agent writes are born `active`, so `active` means not awaiting review rather than checked; the human `faux` verdict on a triage row filters memoria_ideas and promotion but never reaches memoria_recall | packages/core/test/recall-leak.test.ts:40-41, :64-70; packages/core/test/review.test.ts:61-90"
  scope_enforced: "per-agent and shared SQLite stores, recall and brief | packages/core/src/storage/registry.ts:599-607, packages/core/src/engine/memoria.ts:6423-6446, packages/core/src/storage/content.ts:466-469, packages/core/src/vector/hybrid.ts:57-60, packages/core/src/engine/scoring.ts:113-116 | readableScopes joins `assistant_scope_policy` with `can_read = 1` for the caller's assistant; resolveReadTargets keeps only the caller's own private scope, drops `legacy_to_review`, and hands each database its scope ids; both the FTS query and the vector re-filter append `f.scope_id IN (...)`, and a client-tagged fact is dropped unless the declared context names that client. Each agent's private facts also sit in their own file | packages/core/test/recall-leak.test.ts:45, :64-70; packages/core/test/benchmark.test.ts:103-127"
  audit_log: "registry.sqlite, engine mutations | packages/core/src/storage/registry-schema.ts:122-132, packages/core/src/storage/registry.ts:811-816 | `audit_log` is commented append-only and content-free; its one writer is an INSERT, a scope move excludes it from the column rewrite, and nothing in the tree updates or deletes it. store_fact, store_fact_dedup, capture_turn, fact_correct, fact_merge, fact_pin, fact_expiry, forget, review_accepted, review_rejected, triage_promote, share_facts and the revision and pattern decisions each write a row with a hashed target. Limits: the target is a hash and the text is never kept, so a row says that something changed and not what; pin, expiry, correct and merge are written as actor user/local whichever token called them | none"
  negative_eval: "recall, graph expansion | packages/core/test/recall-leak.test.ts:40-47, :57-70 | a witness case shows the neighbour fact surfaces through the graph; the parametrised case then hides it six ways (dormant, critical, superseded, expired, another scope, another client) and asserts the result is exactly `[seedId]` and that its text appears nowhere in the response. A second block asserts no item, link or via_entity passes through a hidden bridge fact | packages/core/test/recall-leak.test.ts:64-70"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A one-sentence fact row with category, confidence, source, sensitivity, scope, client and project ids, lifecycle, supersession pointer, pin and expiry; beside it procedures, topics, entities and relations from a cognition pass, and a triage row with genre, author, importance and a human verdict"
  storage: "SQLite through better-sqlite3: one memory.sqlite per agent instance, one shared database per scope (user, org, client, project), and registry.sqlite for agents, scopes, policies, audit and settings; FTS5 tables kept by triggers, sqlite-vec indexes named by model and dimension, a WAL table for raw turns"
  retrieval: "FTS5 over an index holding only active, unsuperseded facts, scored by query coverage and bm25; optional sqlite-vec KNN re-filtered in SQL and fused by RRF at k=60; two-hop entity-graph neighbours under the same hard filters; recency, usage, pin and context boosts; a 0.3 relative cutoff, 12 items and 1,500 tokens by default"
  write: "Agents call store_fact or capture_turn; capture writes each message to a WAL, then one LLM extraction call per turn, exact and near-duplicate checks per scope, and secret redaction before insert. Transcript and ChatGPT imports and the user-message pass write dormant facts with a pending review item"
  update_delete: "Correction and merge supersede with a pointer and keep the old row; expiry stops recall without deleting; review rejection and forget hard-delete the row with its vectors, topics and projection; forgetting a replacement un-supersedes the original"
  scoping: "A policy table grants each assistant read and write per scope; private scope per agent instance in its own file; shared user, org, client and project scopes filtered by scope id on every read; client-tagged facts need the declared client context"
  integration: "A Node daemon on 127.0.0.1 with admin and per-agent tokens; a 14-tool MCP server per agent (Claude Code, Codex and others), an OpenClaw plugin that injects recall before each prompt and captures after each turn, a CLI, a local web UI and a Tauri menu-bar app"
  background: "Debounced embedding indexing and a serialised cognition pass after writes (entities, topics, clusters, patterns); WAL replay at boot; person-started LLM triage of pending facts; optional LAN sync of shared scopes between Macs"
  trust: "Lifecycle active or dormant, with dormant held out of every agent read until it is approved through admin-token routes or an agent restates it; a derived origin label (declared, extracted, inferred, confirmed); pending revision proposals flag a recalled fact as contested; a human faux verdict on triage rows"
  strengths: "One hard filter shared by the FTS, vector and graph paths, with a leak test per hidden state; an import pipeline that never writes an active fact; WAL-first capture with receipts the agent can poll; secrets redacted before any write; a content-free append-only audit"
  risks: "Rejection and forget leave no record of the value, so the next capture can re-assert it; forgetting a correction restores the corrected original; the human faux verdict does not reach recall; agent declarations are labelled stated; audit rows attribute agent corrections to the user; sync tombstones have no local producer"
---

## 1. Executive Summary

Memoria is a local memory service for several assistants on one Mac. One Node
daemon owns a SQLite database per agent instance and one per shared scope.
Claude Code, Codex and others reach it through an MCP server, and OpenClaw
through a hook plugin. The notable part is the read path. One set of hard
filters, covering scope, lifecycle, sensitivity, expiry and client, is applied
to full-text hits, vector hits and graph neighbours alike. A committed test
hides a neighbour six ways and asserts the exact result. The weak part is
correction. Rejecting or forgetting a memory deletes the row and keeps nothing
of its value, and forgetting a correction brings back the fact it corrected.

The README describes this as V3, a rebuild of an earlier OpenClaw plugin kept
under `legacy/` since 10 June 2026. Code comments and the design documents
under `docs/v3/` are in French. The installer and the launchd integration are
macOS only.

## 2. Mental Model

A memory is a **fact**: one self-contained sentence with a category, a
confidence, a source and a scope. A model extracts it from conversation, an
agent declares it, or an import brings it in from transcripts. Procedures,
topics, entities, relations and clusters are derived from facts by a
background cognition pass. They are not separate beliefs.

**How a fact becomes one.** The global capture mode decides
(`packages/core/src/engine/memoria.ts:1388-1398`). Under `auto-private`, the
default (`:5086-5090`), an agent's declaration and a captured turn's
extraction are inserted `active` and recallable at once. Under `review-first`
they are inserted `dormant` with a `pending` item in `memory_import_items`
(`:3911-3921`). Under `incognito` nothing is written. Transcript and ChatGPT
imports, and the pass over the user's own messages, always write `dormant`
whatever the mode (`packages/core/src/migration/import-transcripts.ts:70-71`,
`:1584-1598`; `memoria.ts:6000-6006`).

**What `dormant` means.** The column is CHECK-constrained to `active`,
`dormant` or `archived` (`packages/core/src/storage/content-schema.ts:53`),
and `dormant` is documented as awaiting review
(`packages/core/src/storage/content.ts:79`). Every agent read requires
`active`. A person moves a dormant fact to `active` through the Review or
Triage screen, or rejects it, which hard-deletes it (`memoria.ts:4015-4079`).
`archived` is written only when a synced tombstone arrives
(`content.ts:419-429`).

**How a fact stops being one.** Four ways, and one way back.

- *Supersession.* `correctFact` inserts the new text and sets `superseded = 1`
  and `superseded_by` on the old row, keeping it (`memoria.ts:3205-3216`).
  `mergeFacts` does the same for duplicates. Accepting a revision proposal does
  it for a contradiction.
- *Expiry.* A past `expires_at` zeroes the recall score
  (`packages/core/src/engine/scoring.ts:57-59`).
- *Rejection and forget.* Both hard-delete the row, its vectors, topics and
  map position (`content.ts:514-536`).
- *Not by age.* No local path moves an active fact to `dormant` or `archived`
  (Recorded searches), and recency has a floor of 0.15 (`scoring.ts:24`,
  `:61`). Feedback moves `relevance_weight` between 0.3 and 1.6, which ranks.
- *The way back.* Forgetting a replacement resets `superseded` on every row
  that pointed to it (`memoria.ts:4566-4580`). A corrected fact returns.

**Labels that rank or warn, and do not filter.** `origin` is derived on read
from `source`, `fact_type` and usage: `declared`, `extracted`, `inferred` or
`confirmed` (`packages/core/src/engine/origin.ts:36-56`). A pending revision
proposal marks a recalled fact `contested` with its replacement id
(`memoria.ts:6457`). A human `faux` verdict on a fact's triage row
(`packages/core/src/triage/schema.ts:57`) removes it from `memoria_ideas`, from
promotion and from team sharing, and leaves it in `memoria_recall`.

```mermaid
%% caption: How a Memoria fact enters recall, waits for a person, and leaves it; a forgotten correction restores what it corrected
flowchart TD
  subgraph IN["Writers"]
    direction TB
    agent["Agent: store_fact,<br/>capture_turn"]
    imp["Transcript, ChatGPT<br/>and user-message passes"]
    agent ~~~ imp
  end
  agent --> mode{"Capture mode"}
  mode -->|"auto-private<br/>(default)"| active
  mode -->|"review-first"| dormant
  mode -->|"incognito"| none["Nothing written"]
  imp --> dormant["dormant fact<br/>+ pending review item"]
  dormant --> gate{"Admin token only:<br/>Review or Triage screen"}
  gate -->|"approve or promote"| active["active fact"]
  gate -->|"reject"| gone["Hard delete<br/>no value kept"]
  active --> recall["Recall: FTS + vector<br/>+ graph, one hard filter"]
  dormant -.->|"never read"| recall
  active --> fix["Correct or merge:<br/>superseded pointer"]
  fix --> forget["Forget the<br/>replacement"]
  forget -->|"resets superseded"| active
  gone -.->|"next capture can<br/>extract it again"| mode
```

## 3. Architecture

Seven packages in one npm workspace. `@memoria/core` is the engine. It opens
the databases and runs capture, recall, cognition, triage, import, secrets and
sync. `@memoria/daemon` is the one process that holds the databases. It serves
HTTP on `127.0.0.1` with a singleton lock, and its writes are serialised
because better-sqlite3 is synchronous on one thread
(`packages/daemon/src/server.ts:1-12`). `@memoria/mcp` is a stdio MCP server
per agent that relays to the daemon. `@memoria/cli`, `@memoria/web` (React and
shadcn/ui, served by the daemon under `/ui/`), the OpenClaw adapter and a Tauri
menu-bar app under `apps/desktop` are clients.

**Storage.** `registry.sqlite` holds governance only: users, assistants and
instances, organisations, projects, scopes, the per-assistant scope policy,
pairings, audit, settings and sync peers
(`packages/core/src/storage/registry-schema.ts:8-155`). Each agent instance has
`assistants/<id>/memory.sqlite`, and each shared scope has
`shared/<scope>.sqlite` (`content-schema.ts:1-17`). Facts carry FTS5 tables
maintained by triggers. A second FTS5 table, `facts_recall_fts`, indexes only
active, unsuperseded rows (`content-schema.ts:400-463`). Vectors live in an
`embeddings` table keyed by model and dimensions, and in sqlite-vec indexes
named per model.

**Auth.** Three levels (`server.ts:345-357`). `/v1/health` and pairing
completion are open. `/v1/admin/*` needs the admin token, regenerated at each
daemon start and written to `daemon.json` with mode 600
(`packages/daemon/src/state.ts:35-43`). `/v1/memory/*` needs an instance token
issued at pairing and stored hashed. The daemon refuses non-loopback `Host` and
foreign `Origin` headers.

**Sync.** Shared scopes can sync between Macs, hub and spoke, over the LAN
with per-peer tokens, nonces and last-writer-wins by origin machine and
revision (`packages/core/src/sync/engine.ts`, `merge.ts`). Only active,
normal-sensitivity facts without a client travel (`sync/engine.ts:528-534`,
`:1086-1096`).

### Deployment and ergonomics

A Mac with Node 20 or newer. The README's installer is one `curl … | sh` that
installs packages, registers a launchd agent and opens the UI.
`better-sqlite3` and `sqlite-vec` ship prebuilt. Storing a declared fact needs
no key. Extracting facts from conversation needs an LLM: OpenAI, Anthropic,
OpenRouter, Ollama or LM Studio. Without one, captured turns stay in the WAL and
nothing is extracted. Everything is local SQLite, readable with `sqlite3`, and
`memoria export` writes Markdown. Per the README, two test files need the
logged-in user's Keychain and a quiet machine.

## 4. Essential Implementation Paths

**Declare.** MCP `memoria_store_fact` → `POST /v1/memory/store_fact`
(`server.ts:1516-1533`) → `Memoria.declareFact` (`memoria.ts:1388-1398`) →
`storeFactInternal` (`:1415-1557`). That function resolves the target scope.
It refuses another agent's private scope, checks `can_write` or the team-space
guards, and redacts secrets into the vault before anything is stored
(`:1440-1468`). It deduplicates by normalised hash within the scope, inserts,
quarantines in the same transaction when asked, audits `store_fact`, and
schedules embeddings and cognition (`:1530-1556`).

**Capture.** `memoria_capture_turn` or the OpenClaw `agent_end` hook →
`captureTurn` (`memoria.ts:1998-2033`) → `CapturePipeline`
(`packages/core/src/engine/capture.ts`). Each message is redacted and appended
to `wal_buffer` before any model call. One extraction call per turn returns
JSON facts (`capture.ts:106-112`), and each goes through `storeCaptured` with
near-duplicate matching on (`memoria.ts:3896-3903`). The agent gets `wal_ids`
and can poll `memoria_capture_status`.

**Import.** `importTranscripts`, `importChatGpt` and the user-message pass
(`packages/core/src/triage/user-messages.ts`) extract windows of past
conversations. They record each window's text hash in
`transcript_window_state`, so a window is extracted once, and write dormant
facts with provenance in `memory_sources` and `memory_import_items`
(`import-transcripts.ts:1584-1598`).

**Recall.** `POST /v1/memory/recall` → `recallSemantic`
(`memoria.ts:1664-1693`) → `performRecall` (`:1715-1991`).
`resolveReadTargets` (`:6423-6446`) yields each readable database with its
scope ids. `searchFacts` (`content.ts:451-497`) or `hybridSearchFacts`
(`packages/core/src/vector/hybrid.ts:30-106`) runs per database. Client
isolation and scoring follow, then graph expansion, cross-database
deduplication, cutoff, token budget, usage counters, contested labels and
enrichment.

**Review.** `GET /v1/admin/review`, `POST /v1/admin/review/approve` and
`/reject` (`server.ts:419-428`, `:856-865`) → `listReview` and
`reviewDecision` (`memoria.ts:3956-4079`). The Triage screen promotes through
`POST /v1/admin/triage/promote` → `promoteTriaged` (`:5699-5885`).

**Correct, merge, pin, expire, forget.** Agent routes `/v1/memory/correct`,
`/merge`, `/pin` and `/expiry` (`server.ts:1552-1602`), with admin twins.
`forget` is admin and CLI only (`server.ts:1171-1179`,
`memoria.ts:4485-4596`).

**Background.** `scheduleEmbeddings` (250 ms debounce) and `scheduleCognition`
(1.5 s, serialised) run after writes (`memoria.ts:1559-1605`). The WAL is
replayed at boot. Cognition catch-up, triage, styles and user-message passes
run on admin routes.

**Tests.** `packages/*/test`, 189 files. See section 10.

## 5. Memory Data Model

`facts` (`content-schema.ts:35-63`) carries `scope_id NOT NULL`,
`assistant_instance_id`, `user_id`, `org_id`, `client_org_id`, `project_id`,
`sensitivity` (`normal`, `sensitive`, `critical`), `visibility`,
`lifecycle_state`, `superseded` and `superseded_by`, usage counters,
`relevance_weight`, `created_at`, `updated_at` and `last_accessed_at`. Later
migrations add `origin_machine_id`, `origin_rev`, `content_hash` and
`deleted_at` for sync (`:218-221`), `pinned` and `expires_at` (`:281-282`), and
`norm_hash` for indexed exact deduplication (`:331-342`).

**Scopes.** `memory_scopes.type` is one of `private`, `user`, `org`, `client`,
`project`, `shared_topic` or `legacy_to_review`. `assistant_scope_policy`
grants `can_read`, `can_write`, `can_share` and a secret-access level per
assistant and scope (`registry-schema.ts:90-110`). Private scopes are per
instance and live in the instance's own file. `legacy_to_review` quarantines
an adopted legacy database and is never read by recall
(`memoria.ts:6437-6439`).

**Provenance.** `memory_sources` holds an import's type, path and hash.
`memory_import_items` links a source to a fact with a status of `pending`,
`accepted`, `rejected` or `duplicate`, plus `reviewed_by` and `reviewed_at`
(`content-schema.ts:186-207`). `fact_triage` adds genre, author, the author's
evidence, conversation date, cluster, `sensible`, `secret_found`, `verdict`,
model and prompt version (`triage/schema.ts:30-65`).

**Temporal fields.** `created_at`, `updated_at`, `last_accessed_at`,
`expires_at` and the triage row's `conversation_at`. None is a validity
interval. `expires_at` is a stop-recall date that a person or an agent sets.

**Secrets.** Values detected at write go to the macOS Keychain or an
AES-256-GCM vault, and the fact keeps a `[secret:<name>]` reference
(`packages/core/src/secrets/`).

## 6. Retrieval Mechanics

**Lexical.** `toFtsQuery` builds an OR query. `searchFacts` matches it against
`facts_recall_fts` once that index is backfilled, else `facts_fts`. It applies
`superseded = 0`, lifecycle, sensitivity and `scope_id IN (...)` in the same
SQL (`content.ts:451-470`). Relevance is query-token coverage times
`0.3 + 0.7 × bm25`, normalised per database so scores compare across
databases (`:480-496`).

**Vector.** With an embedding provider, the query is embedded and sqlite-vec
returns twice the limit from the index named for that model. The ids are
re-filtered with the same SQL conditions (`hybrid.ts:45-63`). RRF at k=60
fuses the two lists, and lexical coverage modulates the result, so a
vector-only hit keeps 40% (`:66-105`). A query the sensitive gate flags is not
sent to the embedder. A failed embedding falls back to FTS and returns a
`degraded` notice (`memoria.ts:1664-1709`).

**Graph.** Up to eight seeds per database expand two hops through entities to
eight neighbours. `READABLE_SQL` in the expansion and `passesRecallHardFilters`
afterwards apply the same conditions (`packages/core/src/cognition/graph.ts:149`,
`memoria.ts:6505-6517`).

**Scoring.** `relevance^1.8 × recency (90-day half-life, floor 0.15) ×
confidence × capped usage × lifecycle × hot-tier × context boost (capped ×2) ×
feedback weight × procedure boost × pin boost` (`scoring.ts:47-104`). A
relative cutoff of 0.3 of the top score keeps at least three items. The token
budget then applies: 1,500 tokens and 12 items by default, 600 tokens in the
OpenClaw adapter. `dropped` reports what fell to cutoff, budget or limit.

**Formatting.** Flat JSON with `origin`, `matched_by`, topic, entities,
status and revision, or `blocks` text grouped by topic with the newest as
`now`. `memoria_brief` is a 30-item `blocks` recall.

**Failure modes.** A fact marked `faux` at triage still ranks in recall. A
memory an agent declared is labelled `declared`, which the tool description
renders as stated explicitly. Client isolation trusts the client the agent
declares with `memoria_set_context`.

## 7. Write Mechanics

**Creation.** Declarations are hot path: the HTTP call returns after the
insert. Captures write the WAL first, make one extraction call per turn inside
the same request, and return `wal_ids`. A timed-out call can be checked rather
than repeated. With no LLM reachable, entries stay pending and `doctor` counts
them.

**Deduplication.** Exact by `norm_hash` within a scope, dormant rows included
(`packages/core/src/engine/selective.ts:72-80`). Near-duplicate by Jaccard
over FTS candidates, for capture only, since a correction is close to its
original by construction (`:98-116`). An exact duplicate in another client or
project context is a new fact. An expired exact duplicate is revived.

**Update and delete.** Correction and merge supersede within one database.
Pin and expiry are column updates. `forget` hard-deletes and refuses a bulk
delete without `confirm_bulk` (`memoria.ts:4485-4492`). The sync design keeps
`forget` local: *"`forget` hard-delete reste une action locale explicite"*
(`docs/v3/SYNC-INTER-MACHINES.md:436`).

**Conflict.** `RevisionEngine.propose` finds an older fact contradicted or
duplicated by a newer one in the same scope and inserts a `proposed` row. It
never supersedes on its own (`packages/core/src/cognition/revision.ts:1-33`).
`decideRevision` applies or dismisses it on an admin route.

**Agent-generated facts.** Treated as declarations. Facts the cognition layer
derives carry a `cluster:`, `pattern:`, `observation:` or `dialectic:` source
and are labelled `inferred` (`origin.ts:36-56`).

### Operational cost

A capture blocks its HTTP request on one LLM call. The OpenClaw adapter sends
it fire-and-forget after `agent_end`. A new fact is recallable by text at once
and by vector after the 250 ms embedding debounce and the embedding call. The
cognition pass runs 1.5 s later and calls the extraction model per fact when
one is set. No scheduled pass rewrites the whole store. A person starts the
triage pass, which sends pending facts to a model. A schema comment records a
review queue of 72,538 pending facts against 1,288 recallable on one
installation (`content-schema.ts:404-410`). Recall returns at most 1,500 tokens
by default. OpenClaw's `before_prompt_build` hook prepends up to 600 tokens to
each prompt, ahead of the user turn and different on every turn.

## 8. Agent Integration

**MCP.** `packages/mcp/src/serve.ts:817-1062` registers fourteen tools:
`memoria_recall`, `memoria_brief`, `memoria_store_fact`,
`memoria_capture_turn`, `memoria_correct`, `memoria_pin`,
`memoria_set_expiry`, `memoria_capture_status`, `memoria_feedback`,
`memoria_set_context`, `memoria_get_context`, `memoria_ideas`,
`memoria_identify_interlocutor` and
`memoria_identify_or_create_interlocutor`. The README says twelve. The
descriptions tell the agent to recall before answering, store as soon as it
learns something, report useful and noisy ids, and treat inferred and
contested items as doubtful. No tool forgets, approves, rejects, shares or
changes the capture mode.

**Hooks.** The OpenClaw plugin calls recall in `before_prompt_build` and
returns `prependContext`. It captures only the latest turn on `agent_end`,
which OpenClaw blocks for non-bundled plugins unless the installer sets
`allowConversationAccess` (`packages/adapter-openclaw/src/index.ts:1-28`,
`:718-765`).

**Pairing.** `memoria pair <agent>` or the UI issues a one-time code. The
agent exchanges it at `/v1/pairing/complete` for an instance token, which the
MCP server stores per instance.

**Interlocutors.** An agent on a messaging channel can identify the person it
talks to by phone, e-mail or handle, and create a person on first contact.
Recall then carries facts about that person.

Adapting it to another agent needs only the MCP server and a pairing code.
Automatic injection exists only for OpenClaw. Other hosts recall when the
model calls the tool.

## 9. Reliability, Safety, and Trust

**The read filter is one filter.** The conditions that keep a fact out of
recall are written once per path and tested together.
`passesRecallHardFilters` exists *"pour qu'un chemin d'accès de plus ne
devienne pas une fuite"* (`memoria.ts:6498-6504`). The recall route
hard-codes `includeDormant: false`, because the flag once arrived from the
HTTP body and let any client read pending facts (`:1742-1745`). Sync accepts
only active facts from a peer, since review is local
(`sync/engine.ts:1094-1095`).

**Scope authority comes from the registry, not the caller.** The scope list is
derived from the authenticated instance's assistant and the policy table, and
a private scope must carry the caller's instance id to be read or written
(`memoria.ts:1444-1448`, `:6430-6436`). Client isolation is the exception. It
depends on the client an agent declares, and an agent that declares none sees
no client facts. That is a relevance default, not an authority check.

**Provenance labels overstate agent writes.** `factOrigin` returns `declared`
for `source = 'manual'` (`origin.ts:52-54`). `storeFactInternal` defaults the
source to `manual`, and the MCP tool passes none. So an agent's own sentence is
returned as stated, the highest label, which the recall description defines as
*"stated explicitly"*. `confirmed` is reached through the agent's own
`memoria_feedback` with `useful`.

**Audit.** `audit_log` is append-only by construction: one INSERT, excluded
from the scope-move rewrite (`packages/core/src/storage/registry.ts:230`), and
no UPDATE or DELETE anywhere (Recorded searches). It holds a hashed target and
counters, never content. Two limits follow. A row cannot say what changed. And
`setPinned`, `setExpiry`, `correctFact` and `mergeFacts` write
`actor_type: 'user', actor_id: 'local'` whichever token called them
(`memoria.ts:3224-3225`, `:3269-3271`, `:3312-3314`, `:3346-3347`). All four
are also on the agent's route list.

**Review.** The queue's resolver sits behind the admin token, and the agent's
token cannot reach `/v1/admin/*` (`server.ts:345-357`). The Review screen calls
`/v1/admin/review/approve` and `/reject` (`packages/web/src/api.ts:954-958`).
Three limits apply. Under `auto-private`, the default, agent writes skip the
queue, which then holds imports and the user-message pass. In that mode
`storeFactInternal` activates a dormant exact duplicate and closes its item as
accepted by `local` (`memoria.ts:1480-1482`, `:1607-1622`), which the
docstring calls *"déclarer = confirmer"* (`:1402-1408`). And the admin token is
a file readable by the OS user the agents run as.

**`human_review` is withheld on the second of those limits.** The admin
routes are a real door that the agent's token cannot open, but in the default
mode an agent that writes a pending fact's exact text activates it and closes
its review item as accepted by `local`. The queue can be resolved by the
agent, which is the question the mark asks.

**Deletion.** Hard deletion removes FTS rows by trigger, embeddings, topics,
both projection tables and every named sqlite-vec index
(`content.ts:514-536`). It leaves the `memory_import_items` row, so a rejected
item keeps its status and a dangling fact id. No local path sets `deleted_at`.
The two writers of that column apply data received from a peer
(`content.ts:381`, `:425`), so the tombstone half of sync is a receiver with no
sender. Facts forgotten on one Mac stay on the others, as the sync document
states.

**Injection.** Secrets are redacted before the WAL and before every insert. A
sensitive gate keeps flagged text away from a cloud embedder. Several tool
descriptions label recalled text as stored data. Nothing checks extracted
facts against their source, so an instruction in a captured turn becomes an
`extracted` fact under `auto-private`.

**Withheld marks that came close.**

- `tombstone` — withheld. Rejection and forget delete the row. The surviving
  `memory_import_items` row is keyed on a fact id that no longer exists, and no
  writer reads it. `transcript_window_state` stops the same window text being
  extracted twice. A new conversation stating the rejected value creates a new
  fact, active under the default mode. Forgetting a correction goes further
  and restores the corrected original (`memoria.ts:4566-4580`).
- `bitemporal` — withheld. `expires_at` ends recall on a date a person or an
  agent chooses, and `fact_triage.conversation_at` records when something was
  said. Neither pairs with a validity start, and supersession has no time of
  its own beyond `updated_at`.

## 10. Tests, Evals, and Benchmarks

There are 189 vitest files under `packages/*/test`, with about 1,880 `it` and
`test` call sites. CI runs a strict `tsc` build, the suite and a daemon boot
test on Ubuntu and macOS across Node 20, 22 and 24
(`.github/workflows/ci.yml`). I did not run them. The README's
*"1091 tests / 121 files"* is dated 28 August 2026.

**Negative retrieval.** `packages/core/test/recall-leak.test.ts` is the
strongest file. A witness case shows a neighbour fact arriving through the
graph (`:57-62`). The parametrised case hides that neighbour as dormant,
critical, superseded, expired, out of scope or under another client. It
asserts the result is exactly `[seedId]` and that the neighbour's text appears
nowhere in the JSON (`:40-47`, `:64-70`). A second block asserts that no item,
link or `via_entity` passes through a hidden bridge fact.
`benchmark.test.ts` counts cross-client leaks over five queries and asserts
zero (`:103-127`). That loop has no positive control of its own and would pass
on empty results; sibling cases in the file show the same seed is recallable.

**Review.** `review.test.ts` captures into `review-first`, asserts the fact is
dormant and absent from recall, approves it and asserts it appears (`:69-90`),
and asserts rejection hard-deletes (`:103`).

**Other coverage.** Sync isolation (`sync-isolation.test.ts`, 865 lines), team
space, review counts, transcript import gates, redaction patterns, secrets,
contradiction clusters, triage passes, a recall-quality benchmark and HTTP
contract tests.

**Missing.** No case asserts that a rejected value stays out after
re-extraction. No case covers recall of a fact whose triage verdict is
`faux`. No case checks the audit actor on an agent's correction. There is no
paper and no published benchmark result. The benchmark file is a fixture over
47 synthetic facts.

## 11. For Your Own Build

### Steal

- **One predicate function for every path a hidden row could take.** Apply it
  in SQL where possible and once more in code for rows read by id. Test it per
  hidden state with an exact-list assertion and a witness case.
- **An FTS table that indexes only recallable rows.** Triggers keyed on
  lifecycle and supersession keep a large review queue from costing every
  query, and a guard on the docsize table stops a `delete` on an unindexed
  row from corrupting the counts.
- **Quarantine in the same transaction as the insert,** so a crash cannot
  publish an unreviewed fact.
- **WAL before model, with receipts.** Append raw turns before extraction,
  return their ids, and give the agent a status call instead of a retry.
- **Name the vector index by model and dimensions** and refuse a KNN without a
  model, so two embedding spaces never mix.

### Avoid

- **A rejection that deletes the only record of the value.** Keep a hash of
  the rejected text per scope and consult it in deduplication.
- **Un-superseding on delete.** Forgetting a correction should not resurrect
  what the person corrected. Decide which heir a chain falls back to.
- **A provenance label defaulted from a column the caller does not set.**
  Derive `declared` from the route, not from an absent `source`.
- **A human verdict stored on a side table the main read does not join.**
- **Audit actors written as literals.** Pass the authenticated principal
  through.

### Fit

This suits one person, or a small team on Macs, who runs several assistants
and wants one local store with per-agent privacy and a shared profile. It
assumes macOS, a model for extraction, and a person who visits the Review and
Triage screens; imports can queue tens of thousands of facts. It is not a
library to embed: the engine is one 6,748-line class behind a daemon. Teams
that need corrections to survive re-extraction, or deletion to reach every
synced copy, would have to add both.

## 12. Open Questions

- Will rejection keep a value-keyed record that capture and import consult?
- Should forgetting a replacement restore the original, or leave the chain
  closed?
- Is the `faux` verdict meant to reach `memoria_recall` and `memoria_brief`?
- Will agent writes carry a source other than `manual`, so that `declared`
  means what the tool description says?
- Is a local tombstone producer planned for shared scopes, given the receiver
  exists?
- How large do review queues grow on installations other than the one the
  schema comments measure?

## Appendix: File Index

- **Storage and schema:** `packages/core/src/storage/content-schema.ts`,
  `registry-schema.ts`, `content.ts` (`searchFacts`, `hardDeleteFacts`,
  `applyTombstone`, `upsertSyncedFact`), `registry.ts` (`readableScopes`,
  `audit`), `packages/core/src/triage/schema.ts`.
- **Write path:** `packages/core/src/engine/memoria.ts` (`declareFact`,
  `storeFactInternal`, `activateFact`, `quarantineForReview`, `correctFact`,
  `mergeFacts`, `forget`), `engine/capture.ts`, `engine/wal.ts`,
  `engine/selective.ts`, `migration/import-transcripts.ts`,
  `secrets/redaction.ts`.
- **Retrieval:** `memoria.ts` (`performRecall`, `resolveReadTargets`,
  `passesRecallHardFilters`, `pendingRevisionsFor`), `vector/hybrid.ts`,
  `vector/vec-table.ts`, `engine/scoring.ts`, `engine/origin.ts`,
  `engine/recall-format.ts`, `cognition/graph.ts`.
- **Review and triage:** `memoria.ts` (`listReview`, `reviewDecision`,
  `promoteTriaged`, `triageAgentRows`), `triage/service.ts`,
  `triage/store.ts`, `packages/web/src/screens/Review.tsx`, `Triage.tsx`.
- **Background:** `cognition/index.ts`, `cognition/revision.ts`,
  `sync/engine.ts`, `sync/merge.ts`.
- **API and MCP:** `packages/daemon/src/server.ts`, `state.ts`,
  `packages/mcp/src/serve.ts`, `packages/adapter-openclaw/src/index.ts`.
- **Tests:** `packages/core/test/recall-leak.test.ts`, `benchmark.test.ts`,
  `review.test.ts`, `cross-agent.test.ts`, `sync-isolation.test.ts`.

Read only to headers: `legacy/`, the cognition layers other than graph and
revision, the triage prompts and passes, the LLM providers, the Tauri app, and
the web screens other than Review.

### Recorded searches

Run from the tree root at the pinned revision. Each pattern was first run
against a term it ought to match.

- `git grep -n -E "UPDATE[[:space:]]+audit_log|DELETE[[:space:]]+FROM[[:space:]]+audit_log" -- packages apps legacy` — no match; control `git grep -n -E "INSERT[[:space:]]+INTO[[:space:]]+audit_log" -- packages` — `registry.ts:814`, the one writer.
- `git grep -n "'rejected'" -- packages apps`, outside tests and UI strings — the CHECK at `content-schema.ts:203`, the `reviewDecision` signature and the reject route; nothing reads a rejected item.
- `git grep -n "fact_triage" -- packages/core/src/storage packages/core/src/vector` — no match; control `git grep -c "lifecycle_state" -- packages/core/src/storage/content.ts packages/core/src/vector/hybrid.ts` — 13 and 1.
- `git grep -n -E "SET lifecycle_state = 'dormant'|lifecycle_state='archived'" -- packages/core/src packages/daemon/src` — `memoria.ts:3912` (quarantine), `import-transcripts.ts:1590` (import) and `content.ts:425` (`applyTombstone`); no decay writer.
- `git grep -n -E "SET deleted_at|deleted_at=@deleted_at" -- packages` — `content.ts:381` (`upsertSyncedFact`) and `:425` (`applyTombstone`), plus two tests; the callers of both are in `sync/`.
- `git grep -n -i -E "valid_from|valid_to|valid_at|invalid_at" -- packages apps` — no match; control `git grep -c "expires_at" -- packages/core/src/storage/content-schema.ts` — 2.
- `grep -c "server.registerTool(" packages/mcp/src/serve.ts` — 14.
- `grep -rn -i -E "arxiv|bibtex|doi.org|CITATION" README.md docs packages/*/README.md` — no match.

## History

**2026-12-15** — [`99baf09f4112d84a3deb2c1514dcb3963dd4238f`](https://github.com/Primo-Studio/openclaw-memoria/commit/99baf09f4112d84a3deb2c1514dcb3963dd4238f) — first report, at 99baf09 (a transcript-import fix on `memoria-v1`, dated 12 December 2026). Four marks: `trust_state`, `scope_enforced`, `audit_log` and `negative_eval`, `human_review` withheld, with their limits in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, one build-time execution in `apps/desktop/src-tauri/build.rs`, eight manifests with unpinned ranges beside three lockfiles, nothing inside the cooldown. Read with `git grep` and `sed`; nothing installed, built or run.
