---
title: "VERA (KKloudTarus)"
eyebrow: "A governed fact store with two clocks and a review queue the agent's credential cannot reach"
description: "A self-hosted Postgres memory service whose facts carry a review state, two clocks and evidence, fed by connectors and agent proposals over MCP."
root: ../..
page_kind: system
source_name: "KKloudTarus/vera"
source_url: https://github.com/KKloudTarus/vera
archive_name: "KKloudTarus--vera"
revision: 75f925e856f0a07dff2cd8d05d096fcb9fc48a29
revision_url: https://github.com/KKloudTarus/vera/commit/75f925e856f0a07dff2cd8d05d096fcb9fc48a29
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml and NOTICE; no rider. SECURITY.md asks for private vulnerability reports"
size: "27,381 lines of Python in 207 modules under src/vera, 20,856 lines of tests, 15,850 lines of evaluation harness under evals/, and 40 Alembic migrations"
activity: "75 commits from 27 August to 4 September 2026 by three authors; the pin is the 0.2.2 release commit, and nothing was committed after it up to this reading"
tests: "658 test functions in 96 files under tests/ and evals/tests; integration cases need Postgres and Neo4j and skip when the database is unreachable, and llm-marked cases need an OpenAI key and are excluded from CI"
capabilities: "trust_state, bitemporal, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "fact store, lifecycle column | src/vera/domain/knowledge/fabric.py:35-41, src/vera/adapters/persistence/repositories/passage_index.py:303-312, src/vera/adapters/persistence/repositories/pgvector_index.py:212-216, src/vera/entrypoints/knowledge/service.py:1027-1041 | facts.lifecycle_state holds proposed, active, disputed, superseded, retracted or expired; the current view admits only active and disputed, and every view excludes proposed. Producers: knowledge_propose, and the compatibility memory_propose that calls it, writes proposed into facts in every write mode; lower-trust reconciliation writes proposed in dual or fabric mode; the REST review routes write active or retracted. Default path: holds in the legacy default, where agent proposals and the coding profile's search and context both use facts | tests/integration/test_governance.py::test_promote_and_reject_require_admin_and_review_queue_lists_proposals pins the transition; no committed case asserts a proposed fact stays out of a read"
  bitemporal: "fact store, revision history | src/vera/adapters/persistence/models/fabric.py:140-146, :189-218, migrations/versions/5a7b8c9d0e1f_harden_fact_revision_history.py:58-93, src/vera/adapters/persistence/repositories/passage_index.py:133-145 | valid_from is the source record's own timestamp, or the ingest time when it has none (artifact_versions.reference_time, lane_pool.py:437, curation/service.py:294); system_from and system_to are written to fact_revisions by a SECURITY DEFINER trigger the runtime roles cannot write; /v2/knowledge/search takes as_of on the valid axis and known_as_of on the system axis. Opt-in path: writer-supplied valid time reaches this store only when VERA_MEMORY__FABRIC_WRITE_MODE is dual or fabric (lane_pool.py:295-307), a switch docs/remaining-risks.md:13 documents and the evaluation configs set; in the legacy default the store holds agent proposals, which carry no valid_from, and only the system axis is written | tests/integration/test_knowledge_api.py::test_knowledge_contracts_end_to_end (known_as_of before and after recording); tests/integration/test_retrieval.py::test_fact_candidate_source_respects_as_of"
  scope_enforced: "fact store and graph search, group_id | src/vera/entrypoints/knowledge/service.py:279-294, src/vera/adapters/persistence/repositories/passage_index.py:146 | the server resolves the caller's group from its authenticated principal and every fact, passage and vector query filters group_id; the knowledge tables also carry forced row-level security on vera.group_id. Default path: holds in the legacy default, on the fact store and on the legacy graph search alike | tests/integration/test_api_identity.py::test_two_workspaces_cannot_see_each_others_memory"
  audit_log: "fact store, knowledge_events ledger | src/vera/adapters/persistence/models/fabric.py:351-383, src/vera/adapters/persistence/repositories/fabric.py:679-712 | append-only by code: reconciliation, proposal, self-retraction, promotion, rejection, expiry and source retraction each append an event with actor, previous and next state and reason; no statement updates or deletes the table, though the migration grants UPDATE and DELETE to the app role. Default path: proposal, self-retraction, promotion and rejection append in the legacy default; reconciliation events need dual or fabric | tests/integration/test_governance.py::test_promote_and_reject_require_admin_and_review_queue_lists_proposals asserts FACT_ACTIVATED on the timeline"
  human_review: "fact store, review queue | src/vera/entrypoints/api/routers/knowledge.py:345-371, src/vera/entrypoints/knowledge/service.py:1268-1346, src/vera/adapters/identity/composite.py:22-29, src/vera/adapters/mcp/auth.py:34-55 | every agent write is a proposed fact in the personal group, excluded from search and context; promote and reject are REST routes requiring ADMIN on the fact's group. The MCP JWT is HS256 under the MCP secret with audience https://mcp.vera.local (identity.py:244-251), while REST takes an API key with the vera namespace prefix or an OIDC token verified against api.oidc_audience, https://api.vera.local by default, with RS256 and the API signing key or JWKS (oidc.py:99-107); no MCP profile and no local-principal mode registers a verb that sets a fact active. Default path: holds in the legacy default. Limits: the approver is the personal group's owner on a separate API-key or OIDC credential, so the check is the credential boundary rather than an actor check, and an operator who configures the REST OIDC verifier with the MCP secret, algorithm and audience would merge the two; tier-1 and tier-2 episodes are stamped human_verified without review (section 9) | tests/integration/test_governance.py::test_promote_and_reject_require_admin_and_review_queue_lists_proposals"
  negative_eval: "graph search and fact store, scope and time | tests/integration/test_api_identity.py:232-343, tests/integration/test_mcp.py:252-276, tests/integration/test_knowledge_api.py:178-199 | two workspaces each hold one fact and each caller's search asserts its own fact present and the other absent; a fact searched with known_as_of before it was recorded is asserted absent beside the same search after recording, which finds it. Default path: the two scope cases run on the legacy graph search in the default write mode, and the known_as_of case on facts seeded directly | the three cases cited"
stack_storage: "postgres, graph"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A Fact: subject entity, predicate from a governed ontology, object and qualifiers, keyed by a SHA-256 of those parts within the scope; supported or refuted by per-source Assertions, each with Evidence quoting an exact chunk span. Raw chunks of every ingested artifact are retrievable as passages beside the facts"
  storage: "PostgreSQL 18 with pgvector as the source of truth (facts, assertions, evidence, fact_revisions, knowledge_events, chunks, candidate_claims, published_episodes), raw artifacts in S3 or MinIO, a Graphiti projection on Neo4j or FalkorDB, Valkey for caches and rate limits"
  retrieval: "/v2 context assembly: Postgres full-text over facts, passages and code under the simple configuration, optional pgvector arms, a six-signal weighted blend and an optional cross-encoder, bounded by a token budget; as_of and known_as_of select the valid and system clocks. Legacy /memory search runs Graphiti hybrid RRF per group"
  write: "Connectors pull records into versioned artifacts; an LLM or structured extractor makes claims; trust tier 1 and 2 publish, tier 3 waits, tier 4 is stored only; a Postgres outbox feeds a lane-pooled worker that reconciles into facts in dual or fabric write mode and into Graphiti. Agents propose into their personal scope over MCP"
  update_delete: "Supersession by authority or valid time closes the old fact's valid_to; equal authority disputes both; source withdrawal retracts unsupported facts; ontology TTL expires them; DELETE /memory/sources retracts a published source and, with erase, deletes evidence, chunks, snapshots, packs, candidate claims and raw bytes"
  scoping: "group_id per organisation, workspace, project or personal scope, resolved server-side from the principal's memberships; forced row-level security on the knowledge tables; proposals always land in the proposer's personal scope"
  integration: "FastAPI REST, an MCP server with coding, advanced and compatibility tool profiles over OAuth 2.1 resource-server tokens, and adapters with hooks for Claude Code, Codex and OpenCode"
  background: "Worker lane pool draining the outbox per group, scheduled connector sync, fact expiry, embedding backfills, community builds, and a nightly CronJob that recalibrates rerank weights from feedback"
  trust: "Source trust tier decides publication; a fact's lifecycle state gates reads; reviewer promotion and rejection on REST behind an admin role; every published legacy episode is stamped human_verified, including tier 1 and 2 auto-publishes"
  strengths: "System time written by a trigger the application roles cannot write; both clocks queryable on the public search route; a review verb absent from every MCP profile; content-keyed fact identity; evidence that must quote an exact span before it is stored; erasure that names what it deletes"
  risks: "Source facts reach the governed store only outside the default legacy write mode; tier-3 claims with clean provenance wait in a table nothing drains; passages from every tier enter context unfiltered; a rejected value is returned by historical as_of reads; promotion skips slot reconciliation; no commit after 4 September 2026"
---

## 1. Executive Summary

VERA (Verified Episodic Recall for Agents) is a self-hosted Python service:
a FastAPI API, an MCP server and an ingestion worker over one Postgres
database. It keeps a shared, multi-tenant fact store for agents, fed by
source connectors and by agent proposals. What is notable is how the
store is governed. Every fact carries a lifecycle state that reads honour.
System time is written by a database trigger the application roles cannot
write. The approve verb is a REST route behind an admin role that no MCP
profile exposes and the MCP token cannot authenticate to. What is weak is the wiring: in the default
`legacy` write mode no source fact reaches that store, tier-3 claims with clean provenance
wait in a table nothing drains, and raw passages from every tier reach the
agent's context unfiltered.

Agent proposals and the default MCP reads use the fact store in every
write mode, so the lifecycle, scope, event and review marks hold on the
default path. Writer-supplied valid time does not: it arrives only with source
facts, behind the documented `VERA_MEMORY__FABRIC_WRITE_MODE` switch.

The repository is one week of work: 75 commits from 27 August to
4 September 2026, the last being the 0.2.2 release commit. Nothing was committed between
that date and this reading on 15 December 2026, three months later. Its own
`docs/remaining-risks.md` calls the cutover to the authoritative fact store
*"an explicit rollout decision"*. The design documents (`docs/adr/`) are
numbered phases of a migration from a legacy episode model to a
Fact/Assertion/Evidence model, and both models are live in the tree.

## 2. Mental Model

A memory is a **Fact**: a subject entity, a predicate from a governed
ontology, an object and qualifiers. Its identity is content-derived:
`fact_key` is a SHA-256 over scope, subject entity id, predicate,
normalised object and canonical qualifiers, and `slot_key` drops the object
so a single-valued predicate can detect a replacement (ADR 0002,
`src/vera/domain/knowledge/fabric.py:134-170`). A fact is supported or
refuted by **Assertions**, one per source version, and an assertion's
**Evidence** must quote an exact span of a stored chunk or carry a
structured record (`src/vera/adapters/persistence/models/fabric.py:221-326`).

The state is `facts.lifecycle_state`: `proposed`, `active`, `disputed`,
`superseded`, `retracted` or `expired` (`src/vera/domain/knowledge/fabric.py:35-41`).

```text
source claim, tier 1-2 ──auto──▶ active ──newer valid time / higher authority──▶ superseded
source claim, tier 3-4, or      ──equal authority / refuting source──▶ disputed
  failed quote / rule violation   ──last supporting assertion withdrawn──▶ retracted | expired | disputed
agent proposal (personal) ──▶ proposed ──REST promote (admin)──▶ active
                                       ──REST reject (admin) / agent retract──▶ retracted
active ──ontology TTL──▶ expired
```

How a thing becomes a belief is decided by the **source's trust tier**,
not by the claim: tiers 1 and 2 publish automatically, tier 3 needs review
and tier 4 may only propose (`src/vera/domain/curation/trust.py:26-31`).
Reconciliation makes a fact `active` only when its source is auto-publishing
and the proposition passed the quote and ontology checks; otherwise it is
`proposed` (`src/vera/application/curation/reconciliation.py:237-241`). A
single-valued slot is settled by authority first and valid time second: a
lower-authority newcomer is `proposed`, a later `valid_from` supersedes and
closes the rival's `valid_to` at its own start, and a tie disputes both
(`:282-347`).

How it stops being one: supersession, dispute, retraction when the last
supporting assertion is withdrawn (or expiry, or dispute, by the
predicate's absence policy), ontology TTL expiry, a reviewer's reject, or
the proposer's own retraction (`:584-632`). Nothing is hard-deleted except
by erasure.

The legacy model runs beside it. A published claim becomes a row in
`published_episodes` with `invalid_at` and `retracted_at` and is written to
Graphiti, which the `/memory` routes and the `memory_*` MCP tools search.
In the default write mode that is the only place a source claim goes.

```mermaid
%% caption: Source claims are routed by trust tier, reach the governed fact store only outside the default legacy write mode, and wait in a review queue whose verbs sit on REST behind an admin role
flowchart TD
  conn["Connector record<br/>source tier 1 to 4"]
  conn --> route{"Trust tier and<br/>quote alignment"}
  route -->|"tier 1-2,<br/>quote ok"| pub["published_episodes<br/>stamped human_verified"]
  route -->|"tier 3,<br/>quote ok"| stuck["candidate_claims pending<br/>no route drains it"]
  route -->|"quote failed"| revjob["Outbox review job"]
  pub --> mode{"Write mode<br/>default legacy"}
  revjob --> mode
  mode -->|"legacy"| graph["Graphiti projection only"]
  mode -->|"dual or fabric"| rec["Reconcile into facts"]
  rec --> facts["facts.lifecycle_state"]
  facts ~~~ agent
  agent["Agent over MCP<br/>knowledge_propose"]
  agent -->|"personal scope"| facts
  facts --> queue["GET /v2/knowledge/review<br/>proposed facts"]
  queue --> admin{"REST only, ADMIN<br/>on the fact's group"}
  admin -->|"promote"| active["active"]
  admin -->|"reject"| retr["retracted<br/>valid_to set to now"]
  active --> cur["Current read:<br/>active, disputed"]
  retr --> hist["as_of read: any state<br/>but proposed"]
  hist ~~~ trig
  trig["Every fact write:<br/>trigger appends<br/>fact_revisions"]
```

## 3. Architecture

A hexagonal modular monolith (`domain`, `application`, `adapters`,
`entrypoints`, enforced by import-linter) with three deployables from one
image: `vera-api` (FastAPI), `vera-mcp` and `vera-worker`. Postgres and S3
are authoritative; Graphiti on Neo4j or FalkorDB is a projection rebuilt by
`reprocess` (ADR 0003). Writes commit to Postgres with an outbox row, and a
hash-routed lane pool serialises each group's jobs under an advisory lock
(`src/vera/entrypoints/worker/lane_pool.py:244-307`). Embeddings come from a
deterministic offline hash, OpenAI or Voyage; extraction uses
`gpt-4.1-nano` and entity judging `gpt-4.1-mini` by default.

### Deployment and ergonomics

The full stack is Postgres 18 with pgvector (the compose file pins
`pgvector/pgvector:pg18`, and migrations call `uuidv7()`), MinIO or S3,
Neo4j or FalkorDB, Valkey, and the three processes. `docker compose
--profile app up` or the Helm chart stands it up. Defaults are conservative
and dark: the memory engine is `null`, vector search is off, the embedder
is the non-semantic hash, and `fabric_write_mode` is `legacy`
(`src/vera/config/settings.py:332-361`). Storing nothing needs no key;
extracting free text and judging entities needs an OpenAI key. The store is
relational and inspectable with SQL; the graph is disposable.

## 4. Essential Implementation Paths

- **Capture.** `ConnectorService` turns each connector record into an
  `IngestArtifact` (`src/vera/application/connectors/service.py:86-100`).
  `CurationService.ingest_artifact` stores raw bytes in S3, appends an
  artifact version whose `reference_time` is the source's own timestamp or
  else now (`src/vera/application/curation/service.py:294`), chunks the body
  and writes chunks (`:367`), then extracts claims.
- **Tier routing.** A claim whose quote does not align is held `pending`
  and queued for fabric review; tier 1-2 claims are verified and published;
  tier 3 claims are set `pending` and nothing else (`:425-465`).
  `publish_claim` writes the episode with `verification="human_verified"`
  whatever the tier (`:655-667`).
- **Reconciliation.** `LanePool._reconcile_to_fabric` builds an
  `ArtifactReconciliation` with `valid_from` from the version's
  `reference_time` (`src/vera/entrypoints/worker/lane_pool.py:421-437`,
  `:504-527`) and runs only when the write mode is not `legacy` (`:295`).
  `ReconciliationService.reconcile` withdraws dropped assertions, creates or
  reaffirms facts, settles slots and appends events
  (`src/vera/application/curation/reconciliation.py:174-283`).
- **Proposals.** `KnowledgeService.propose` writes a `proposed` fact and a
  `pending` assertion into the caller's personal group, with a daily or
  per-task quota and a refusal when the slot already holds another live
  value (`src/vera/entrypoints/knowledge/service.py:772-1102`).
- **Review.** `promote_fact` and `reject_fact` call `_transition_fact`,
  which checks ADMIN on the fact's group, requires `proposed`, sets the
  lifecycle and appends `FACT_ACTIVATED` or `FACT_RETRACTED` with the
  principal as actor (`:1268-1346`).
- **Retrieval.** `ContextAssembler.assemble` runs fact, passage and code
  candidate searches in one task group, blends, diversifies and packs
  (`src/vera/application/retrieval/context_assembler.py:324-420`).
- **Retraction and erasure.** `RetractionService.retract_source` withdraws
  the source's assertions, retracts facts left unsupported, writes events
  and an `audit_events` row, and on erase calls
  `erase_artifact_retrieval_inputs` (`src/vera/adapters/persistence/retraction.py:157-375`).

## 5. Memory Data Model

```text
facts            fact_key, slot_key, subject_entity_id, predicate, object, qualifiers,
                 lifecycle_state, authority, confidence,
                 valid_from, valid_to, expires_at, system_from, system_to
fact_revisions   one row per change of state, authority, confidence or validity;
                 system_from / system_to written by trigger only
assertions       fact_id, polarity, source, artifact version, verification_state,
                 state (active | needs_review | withdrawn), valid_from, recorded_at, withdrawn_at
evidence         assertion_id, chunk_id, quote_start, quote_end, quote_hash, excerpt
knowledge_events event_type, actor, previous_state, next_state, reason, policy_version
candidate_claims, reviews, published_episodes   the legacy pipeline
```

Scope is one `group_id` string with a prefix per level (`o:`, `w:`, `p:`,
`u:`). The knowledge tables enforce it twice: a `WHERE group_id` on every
query and a forced row-level-security policy on `vera.group_id`
(`migrations/versions/f3a1b2c4d5e6_knowledge_fabric_phase1.py:308-317`).
Only one active fact may exist per `fact_key` in a group, by a partial
unique index (`src/vera/adapters/persistence/models/fabric.py:171-177`);
retracted and superseded rows with the same key may coexist with it.

System time is the strongest part of the model. `fact_revisions` is filled
by `record_fact_revision()`, a `SECURITY DEFINER` function owned by a
`NOLOGIN` role, fired after every insert and every update that changes
state, authority, confidence or validity. The runtime roles hold `SELECT`
only (`migrations/versions/3e5f6a7b8c9d_fact_transaction_history.py:107-126`,
`migrations/versions/5a7b8c9d0e1f_harden_fact_revision_history.py:58-93`).
The application cannot rewrite what it believed and when.

The event ledger is append-only by code rather than by grant. Every
lifecycle path appends to `knowledge_events`, and no statement in the tree
updates or deletes it, but the migration grants the app role `UPDATE` and
`DELETE` on the table
(`migrations/versions/f3a1b2c4d5e6_knowledge_fabric_phase1.py:308-317`).

## 6. Retrieval Mechanics

The `/v2/knowledge` surface and the default MCP tools assemble context from
three candidate sources: facts, passages (chunks) and code chunks. Facts
match Postgres full-text under the `simple` configuration; with
`vector_search_enabled` a pgvector arm is fused in. Candidates are scored on
relevance, authority, verification, recency, feedback and confidence, then
packed under a token budget of 100 to 32,000
(`src/vera/entrypoints/api/routers/knowledge.py:38-54`).

The fact query reads each fact's revision current at `known_as_of`, or the
open revision when that is absent, and then applies the valid-time window
(`src/vera/adapters/persistence/repositories/passage_index.py:133-145`,
`:303-312`). With no `as_of` it admits `active` and `disputed` facts valid
now. With `as_of` it admits every state except `proposed`. A disputed fact
is returned with `conflict: true` unless the caller excludes conflicts.

Passages are not gated by trust. The passage query filters scope, the
newest visible artifact version and optional source filters; it reads no
claim status and no tier unless the caller passes `max_trust_tier`
(`:40-64`). A passage enters the blend at verification 0.7, above the 0.4
given to any non-active fact (`src/vera/application/retrieval/context_assembler.py:116-117`,
`:160-162`). The text of a tier-4 Slack message, or of a tier-3 page whose
claims await review, reaches the agent as a passage.

`_target_group` searches one group per call: the project named, else the
caller's only shared group, else the personal group
(`src/vera/entrypoints/knowledge/service.py:279-294`). A caller with one
shared workspace therefore does not see its own personal proposals, even
promoted ones, unless it names its personal group.

## 7. Write Mechanics

Source writes are asynchronous. The API or the connector scheduler ingests
and commits an outbox row; the worker reconciles and projects when it
drains that row, so the lag is the queue depth plus extraction time. Free
text costs one LLM extraction per chunk; entity resolution adds an
embedding blocker and an LLM judge for candidates between 0.55 and 0.86
cosine. Re-ingesting an unchanged record is a content-hash no-op. Nothing
rewrites the whole store except `reprocess`, which an operator runs per
group. Proposals are synchronous and visible on return.

Deduplication is structural: the same proposition from two sources is one
fact with two assertions. Contradiction in the fact store is the slot rule above, with no model in
it; the legacy publish path runs `SupersedePolicy`, which consults an LLM
contradiction judge for multi-valued predicates when one is wired
(`src/vera/application/curation/supersede.py:1-21`). A misaligned quote
sends the claim to review without synthetic evidence, and an ontology type
or qualifier violation does the same (`src/vera/application/curation/reconciliation.py:633-648`).

## 8. Agent Integration

The MCP server registers 29 tools. The default `coding` profile shows ten
`knowledge_*` tools: bootstrap, context, context pack, search, explain,
evidence, feedback, propose, retract proposal and proposal report
(`src/vera/entrypoints/mcp/profiles.py:11-20`). Each tool has an
authorisation class (read, propose, feedback, snapshot) that the token's
scopes must grant, input bounds and a per-principal quota
(`src/vera/entrypoints/mcp/policy.py:23-38`). The server is an OAuth 2.1
resource server; a REST-authenticated user may mint a non-expiring MCP
token for itself, read-only by default. `examples/integrations/` ships hook
adapters for Claude Code, Codex and OpenCode and a setup skill that
exchanges a REST key for an MCP token without writing the key into project
configuration.

The agent's agency over memory is small by design: it reads, gives
feedback and proposes into its personal scope. It cannot publish, promote,
reject or retract anything but its own pending proposal. The review routes
are on REST, which authenticates an API key or an OIDC token under its own
issuer and audience settings (`src/vera/bootstrap.py:132-146`); an agent
reaches them only if it is handed that credential. The MCP token cannot
serve as that credential, as section 9 sets out.

## 9. Reliability, Safety, and Trust

**The governed store is dark by default.** With `fabric_write_mode` at its
default `legacy`, the worker writes source claims to Graphiti and never to
`facts` (`src/vera/entrypoints/worker/lane_pool.py:295-307`). The `/v2`
routes and the default MCP profile read `facts`, so in a default deployment
they return passages and promoted proposals, and no source fact unless an operator
has run the `migrate_to_fabric` backfill. The
project states the gate in `docs/remaining-risks.md`; its evaluation configs
set `fabric` (`evals/docker-compose.eval.yml:14`).

**Tier-3 review has no reviewer.** A tier-3 claim with an aligned quote is
set `pending` in `candidate_claims` and nothing else
(`src/vera/application/curation/service.py:460-465`). The method that
approves it, `review_claim`, is called only from tests and the evaluation
adapter, and no REST or MCP route reaches it. The README's "Tier 3 holds the
claim for human review" describes a queue nothing drains. Apart from agent
proposals, the fabric queue receives only claims whose quote failed, rule
violations and outranked values.

**The verification label does not record verification.** `publish_claim`
stamps every published episode `human_verified`, so tier-1 and tier-2
auto-publishes carry it, and the `auto` label that the ranker scores at 0.8
has no writer (`:655-667`, `src/vera/application/queries/search_memory.py:60`).
The legacy ranker's verification signal is constant across published facts.

**A rejected value is true in the past.** `reject_fact` sets `retracted`,
and `set_lifecycle` closes `valid_to` at the rejection time when it is
open (`src/vera/adapters/persistence/repositories/fabric.py:364-384`). A
proposal has no `valid_from`. The `as_of` branch admits any state but
`proposed` (`passage_index.py:309-312`), so by the SQL a search with an
`as_of` before the rejection returns the rejected value as valid, scored
0.4 and with no lifecycle in the response. Retraction writes a system-time
instant onto the valid-time axis.

**Promotion changes one column.** `_transition_fact` sets the lifecycle and
appends an event (`src/vera/entrypoints/knowledge/service.py:1314-1340`). It
does not reconcile the slot, so promoting a value that was `proposed`
because a higher-authority rival held a single-valued slot leaves two
active values there. It also leaves a `needs_review` assertion in that
state, and the current view cites only `active` assertions
(`passage_index.py:282-286`), so the promoted fact is served without a
citation.

**Review holds at the credential boundary.** Every agent write is
a proposal: `knowledge_propose`, and the compatibility `memory_propose`
that calls it, writes a `proposed` fact into the caller's personal group
in every write mode (`src/vera/entrypoints/knowledge/service.py:811`,
`:1027-1041`), and search and context exclude `proposed` on both views.
Promotion needs ADMIN on the fact's group, which for a personal group is
its owner (`src/vera/adapters/persistence/repositories/scope.py:86-92`),
on REST. The MCP JWT is HS256 with audience `https://mcp.vera.local`
(`src/vera/entrypoints/api/routers/identity.py:244-251`); REST takes an
API key with the vera prefix or an OIDC token for `https://api.vera.local`
under RS256 (`src/vera/adapters/identity/composite.py:22-29`,
`src/vera/adapters/identity/oidc.py:99-107`). No MCP tool sets a fact
active. The check is a credential boundary, not an actor check: the event
records one principal for proposal and approval.

**SECURITY.md describes a path the code does not have.** It says
*"Promotion to shared memory requires human review"*. Promotion is in
place, in the fact's own group, and nothing copies a personal proposal into
a shared scope; the integration guide states `shared_promotion: forbidden`.

**Erasure is explicit about its reach.** It deletes evidence, chunks,
snapshots, context packs, candidate claims and raw bytes
(`migrations/versions/7c9d0e1f2a3b_erase_candidate_claims.py:1-8`). The
fact row is retracted, not deleted, so its subject, predicate and object
stay, as do the `knowledge_events` rows.

**Rejected-value tombstone: withheld, and close.** A rejected or
self-retracted fact keeps its content-derived `fact_key`. A second
proposal of the same value in that scope is refused as `conflicted`
(`service.py:972-991`), and reconciliation from a non-publishing tier lands
on the retracted row and leaves it retracted
(`src/vera/application/curation/reconciliation.py:272-275`). A tier-1 or
tier-2 source walks past it: `upsert` looks only for an active row with the
key and inserts a new active fact (`fabric.py:274-277`). The block holds
against the writers the review gate already holds back, and not against
the ones that publish.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific: 658 test functions across unit,
integration, characterisation and evaluator tests. Integration cases run
against Postgres, Neo4j, FalkorDB, Valkey and MinIO in CI, and skip when the
database is unreachable (`tests/integration/conftest.py:55`). The bitemporal
supersession case in `tests/integration/test_temporal.py` is marked `llm`
and excluded from CI because Graphiti reconciles the edges.

The negative cases that matter are populated and paired. Two workspaces
each hold one fact, and each caller's search asserts its own present and
the other's absent (`tests/integration/test_api_identity.py:342-343`). A
fact searched with `known_as_of` before it was recorded is asserted absent
beside the same search after recording, which finds it
(`tests/integration/test_knowledge_api.py:178-199`). Promotion, the review
queue and the admin check are pinned in
`tests/integration/test_governance.py:166-226`. No case asserts that a
`proposed` fact stays out of a read, that a rejected fact stays out of an
`as_of` read, or that a tier-3 claim is reachable by a reviewer.

`evals/` holds a scenario-and-checklist harness with judging rubrics and two
dated drift artifacts reporting search metrics (hit@5 0.987 on 1,416
samples, `evals/fixtures/drift/20260831-search-metrics.json`); the baselines
directory is empty. `datasets/retrieval/golden.json` is a 39-line golden set
for the CI retrieval gate. No public memory benchmark is run, and no paper
is cited. I ran none of it.

## 11. For Your Own Build

### Steal

- **Record system time in the database, under a role the application
  cannot assume.** A `SECURITY DEFINER` trigger into a history table the
  runtime roles can only read makes "what did we believe then" a fact the
  application cannot edit.
- **Expose both clocks on the public read.** `as_of` and `known_as_of` as
  separate parameters, answered by one query, stop the two questions from
  collapsing into one.
- **Key fact identity on content, and slot identity on content minus the
  object.** Re-statement reaffirms, and single-valued replacement is
  detectable without a model.
- **Refuse evidence that does not quote an exact span.** A misaligned quote
  goes to review instead of being stored as support.
- **Keep the approve verb off the agent's protocol entirely,** not behind a
  flag on it.

### Avoid

- **Gating facts and serving their raw text unfiltered.** A review state
  on the extracted claim means little if the passage it came from is
  retrieved beside it.
- **Writing system time onto the valid axis.** Closing `valid_to` at the
  moment of a rejection says the value was true until then.
- **A trust label set by the publish path rather than by who verified.**
- **An approval event that records the principal and not the channel.**
  When an owner approves their own agent's proposal, the log shows one
  actor for both.
- **A review state with a writer and no route.** Check that every queue a
  README names has a caller on a reachable surface.

### Fit

This is infrastructure for an organisation that wants agents to read
curated knowledge from Confluence, Jira, Git and a CMDB, with tenants,
admins and an operator who will run Postgres, a graph database, object
storage and a worker. It is not a personal memory, and an agent's own
observations are deliberately second-class. Adopt it only with the write
mode switched to `fabric` and the tier-3 path wired, and budget for owning
it: the history is one week long and ends on 4 September 2026.

## 12. Open Questions

- Was tier-3 review meant to move to the fabric queue, as tier-1 and
  tier-2 claims with failed quotes already do?
- Is the `legacy` default a rollout stage or the intended production mode,
  given that the default MCP profile reads the store it leaves empty?
- Should `reject_fact` set `valid_to` at all, given that a rejected value
  was never valid?
- Should promotion run the slot rule, or refuse while a higher-authority
  rival is active?

## Appendix: File Index

- **Schema:** `src/vera/adapters/persistence/models/fabric.py`,
  `models/knowledge.py`, `migrations/versions/3e5f6a7b8c9d_fact_transaction_history.py`,
  `5a7b8c9d0e1f_harden_fact_revision_history.py`, `7c9d0e1f2a3b_erase_candidate_claims.py`.
- **Write path:** `src/vera/application/curation/service.py`,
  `application/curation/reconciliation.py`, `entrypoints/worker/lane_pool.py`,
  `adapters/connectors/`.
- **Review and proposals:** `src/vera/entrypoints/knowledge/service.py`,
  `entrypoints/api/routers/knowledge.py`, `domain/curation/trust.py`.
- **Retrieval:** `src/vera/adapters/persistence/repositories/passage_index.py`,
  `repositories/pgvector_index.py`, `application/retrieval/context_assembler.py`.
- **MCP:** `src/vera/entrypoints/mcp/main.py`, `mcp/profiles.py`, `mcp/policy.py`.
- **Retraction:** `src/vera/adapters/persistence/retraction.py`.
- **Tests:** `tests/integration/test_governance.py`, `test_api_identity.py`,
  `test_mcp.py`, `test_knowledge_api.py`, `test_retrieval.py`.

### Recorded searches

Run from the tree root at the pinned revision; each pattern was checked
against a term it ought to match.

- `git grep -n 'review_claim('` — the definition at `src/vera/application/curation/service.py:542`, `evals/vera_local_adapter.py:4452`, and two tests; no route or tool calls it.
- `git grep -n -i -E 'promote|reject_fact|review_queue' -- src/vera/entrypoints/mcp` — no match; control `git grep -c -i -E 'knowledge_propose' -- src/vera/entrypoints/mcp` matches in `main.py` and `profiles.py`.
- `git grep -n -i -E 'promot' -- src` — docstrings and the REST promote route only; no path into a shared scope.
- `git grep -n -E "\"auto\"|'auto'" -- src` — only the ranker's score table, `search_memory.py:60`; no writer of the label.
- `git grep -n -i -E '(update|delete from)[[:space:]]+knowledge_events'` — no match; control `git grep -n -i -E 'insert into knowledge_events'` matches `snapshot.py:219`.
- `git grep -n -i -E 'FABRIC_ENABLED|FABRIC_WRITE_MODE|fabric_write_mode|fabric_enabled' -- . ':!src/vera/config'` — `docs/remaining-risks.md`, evaluation configs and tests; no deployment manifest sets it.
- `git ls-files | grep -i -E 'bench'` — `dedup_benchmark.py`, `benchmark_fabric.py` and its test; `git grep -c -i -E 'longmemeval|locomo'` — no match.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org'` — no match; no `CITATION` file in `git ls-files`.

## History

**2026-12-15** — [`75f925e856f0a07dff2cd8d05d096fcb9fc48a29`](https://github.com/KKloudTarus/vera/commit/75f925e856f0a07dff2cd8d05d096fcb9fc48a29) — first report, at 75f925e (the 0.2.2 release commit, dated 4 September 2026). Six marks; the tombstone is withheld as a near-miss ([section 9](#9-reliability-safety-and-trust)). Screened before reading: a Makefile and three `conftest.py` files, no auto-run surface found. Read only; nothing installed, built or run.
