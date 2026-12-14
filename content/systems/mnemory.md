---
title: "mnemory"
eyebrow: "fsck for a memory store"
description: "A self-hosted MCP memory server whose consistency checker regex-screens stored memories for injection before any model reads them, over a per-user revision journal."
root: ../..
page_kind: system
source_name: "cognisrun/mnemory"
source_url: https://github.com/cognisrun/mnemory
archive_name: "cognisrun--mnemory"
revision: bc48ee53fbd15654d0f214aa47e45a6b4129f34c
revision_url: https://github.com/cognisrun/mnemory/commit/bc48ee53fbd15654d0f214aa47e45a6b4129f34c
analyzed_at: 2026-12-14
licence: "LICENSE is headed Apache License 2.0 and pyproject.toml declares Apache-2.0, but the text is reworded: section 4 closes with MIT grant language and section 8 excludes exemplary rather than consequential damages; two plugin manifests declare MIT"
size: "39,878 lines of Python under mnemory/ beside 36,340 lines of tests in 44 files; memory.py 5,866, prompts.py 5,403, revisions.py 4,309, fsck.py 3,191"
activity: "287 commits from 16 February 2026 to 10 December 2026 under three author names, 31 of them by an OpenClaw Codex identity; version 1.17.1; moved from fpytloun to the cognisrun organization on 9 December 2026"
tests: "1,646 test functions in 44 files; the end-to-end cases need an LLM key and pyproject.toml deselects them by default; no workflow runs pytest; none run for this reading"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "the Qdrant memory read path | mnemory/storage/vector.py:73-95, :97-107, :546-586, :750-759, :1041-1044 | `user_id` or the owner as a `must` condition inside every Qdrant search and browse, the creation-ordered browse included, an owner condition for memories shared beyond their author, and beside them an active-revision condition that admits only `revision_state: active` or rows written before the field existed | tests/test_memory.py:3482 (an agent-scoped memory is absent from a shared query, with the positive control in the sibling test), :3597"
  negative_eval: "the Qdrant memory read path | mnemory/storage/vector.py:97-107 | `_active_revision_condition` on list and search, so a retracted or revised revision is not returned | tests/test_e2e.py:1195 (a memory listed before the delete is absent from `list_memories` and `search_memories` after the retract while history returns its text), :1124 (a revised memory's predecessor is absent from `list_memories` beside its successor); both `pytest.mark.e2e`, deselected by default"
stack_storage: "qdrant"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A fact with a category, importance and memory type as a revision in a lineage in Qdrant — a revision state, a validation state and count, a fact hash, a source kind and fingerprint, evidence root ids — optionally pointing at a larger artifact held separately"
  storage: "Qdrant for vectors and for the `_mnemory_operations` journal, S3 or MinIO for artifacts; fsck issue lists, a write-through session cache and TTL caches held in the serving process"
  retrieval: "Multi-query semantic search with temporal awareness, a score threshold, an active-revision condition in the query, and a recall penalty applied to raw and superseded layers rather than an exclusion; a model-generated date range only adds candidates; a validation-aware slow decay when enabled"
  write: "With infer=true, the default, one LLM call extracts facts, classifies metadata and deduplicates against existing memories, resolving contradictions in the same pass, into ADD, CONFIRM, UPDATE or SKIP actions, each an operation in the journal; with infer=false the text is stored as written after one embedding call"
  update_delete: "A revision model: an update is a successor revision with the predecessor marked `superseded`, a delete is a `retract` that keeps the content under a retracted state, consolidation marks its inputs `source`; every transition writes an operation record with actor, reason and fingerprints, guarded by `If-Match` preconditions; a privacy erase, a parameter on the agent's delete tool, deletes a lineage and its journal rows and keeps no receipt; no record of a rejected value, and a retracted fact can be re-added"
  scoping: "`user_id` as a `must` condition on every Qdrant query, with a separate owner scope for shared memories, and a per-user lease that serializes trusted semantic decisions"
  integration: "An MCP server with nineteen tools, eighteen registered by default, plus a REST API with an OpenAPI spec, plugins for ten-plus clients, a built-in management UI, and two signed-request routes for trusted user events and evidence that ordinary API keys cannot use"
  background: "A three-phase consistency check runnable on a schedule with auto-fix, journaled per action; an apply interrupted mid-issue is diagnosed and blocked for an operator rather than replayed; consolidation into layers; TTL expiry; slow decay with a longer half-life for confirmed memories"
  trust: "`revision_state` — active, superseded, source, retracted, aborted — filtered to active on every read; `validation_state` unverified or confirmed with a bounded count of independent evidence roots, used to extend TTL and slow decay and never as a filter; an importance score; a source kind on every revision"
  strengths: "The consistency check screens for injection with a regex before any LLM reads the memory and re-screens what was already stored; every ordinary mutation leaves an operation record and a lineage history a client can read; a retracted memory keeps its content; an interrupted fsck apply is blocked rather than replayed, for a reason the project measured"
  risks: "A row superseded under the older layer model is penalised in ranking rather than excluded; a retracted fact carries no bar on re-assertion; the agent's delete tool can erase a lineage's journal rows with no receipt; fsck proposals live in one process; provenance and confirmation reach only the two signed routes; the LICENSE text is a reworded Apache 2.0; fsck's own accuracy is unmeasured"
---

## 1. Executive Summary

mnemory is a self-hosted MCP memory server. Qdrant holds the vectors and an
operations journal, S3 or MinIO holds larger artifacts, and the MCP transport
runs as stateless HTTP, which is the shape you want if you intend to run it on
Kubernetes rather than a laptop.

The repository moved from `fpytloun/mnemory` to `cognisrun/mnemory`, the
Cognis organization, on 9 December 2026. GitHub keeps the repository id and
redirects the old address. `7ed910e`, committed that day as *"prepare public
repository for organization transfer"*, repoints the package metadata, the
images and `AGENTS.md`. The move is incomplete in two places: the OpenClaw and
OpenCode npm packages keep the `@fpytloun` scope, and the changelog keeps its
old links.

With `infer=true`, the default, the write path is one LLM call doing three
jobs: extract facts from the turn, classify their metadata, and deduplicate
against what is already stored — resolving contradictions in the same pass,
so *"I drive a Skoda"* followed later by *"I bought a Tesla"* updates rather
than accumulating. With `infer=false`, which `ALLOW_CLIENT_INFER` permits by
default, the text is stored as written after one embedding call
(`memory.py:2780-2790`).

**The reason to read it is `fsck`.** `mnemory/fsck.py` is 3,191 lines under a
3,574-line test file, and it applies the filesystem-check metaphor to a memory
store: run a consistency check, get a list of issues, review them, apply the
fixes you accept. Manually, or on a schedule with auto-fix.

Three phases, and **the ordering is the finding**:

```text
Phase 0a  security scan       regex only, no LLM        0–3%
Phase 0b  security re-eval    one LLM call per flag     3–8%
Phase 1   duplicate detection vector clustering + LLM
Phase 2   quality check       LLM batch evaluation
```

Injection screening runs **before any model, and without one**
(`fsck.py:799-818`). Only material that survives a regex pass is handed to an
LLM for the duplicate and quality evaluations. That is the correct order and
it is rarely the order: a consistency checker that asks a model to evaluate
stored text is feeding that model attacker-controlled content, and doing the
cheap deterministic screen first means the expensive, steerable stage never
sees the worst of it.

**And it re-screens what was already accepted.** `build_fsck_security_reeval_prompt`
exists because a memory that passed the write-time filter can still be
malicious — the pattern list may have been wrong, or the material may only look
hostile in the context of what was stored later. Most systems in this atlas screen
once, at write, and never look again. Treating the store as something to
re-examine rather than something that was validated on the way in is a different
posture, and it is the one an operator of a long-lived store actually needs.

**The store writes down what it did.** Two commits of 6 and 7 September 2026
put a revision model under every memory: a lineage of revisions, each with a
`revision_state` of `active`, `superseded`, `source`, `retracted` or `aborted`,
and a second Qdrant collection, `_mnemory_operations`, that the code calls a
*"durable revision operation journal and audit store"* (`revisions.py:154`).
An update is `revise`, which creates a successor and marks the predecessor
superseded; a delete is `retract`, which keeps the text and the artifacts under
a retracted state (`:3718-3840`); consolidation marks its inputs `source`
(`:3840`). An fsck apply is checkpointed per action, and an apply interrupted
mid-issue is diagnosed and left for an operator rather than replayed
(`fsck.py:1136-1170`).

Every one of those writes an operation record with a kind, an actor kind, a
reason, request fingerprints and UTC times, and `GET /api/memories/{id}/history`
returns a lineage's revisions and operations (`api/memories.py:727`). The read
path admits only active revisions (`storage/vector.py:97-107`). Beside that, a
`validation_state` of `unverified` or `confirmed` with a count of independent
evidence roots, set only through two signed-request routes, extends a confirmed
memory's TTL and slows its decay — and filters nothing.

Two marks. `scope_enforced` is earned by the owner and active-revision
conditions inside every Qdrant read. `negative_eval` is earned by two
end-to-end cases asserting that a retracted memory and a superseded
predecessor are absent from list and search. `human_review` is withheld: no
memory waits for anyone, and the fsck proposals a person reviews live in a
dictionary in the serving process. `audit_log` is withheld because
`privacy_erase=true` on the agent's own `delete_memory` tool deletes a
lineage's journal rows and keeps no receipt. `trust_state` and `tombstone` are
withheld as [section 9](#9-reliability-safety-and-trust) sets out.

**Licence.** The file is not the Apache License 2.0 that its heading, the
README and `pyproject.toml` (`license = "Apache-2.0"`) name. `73f524c`, of
18 February 2026, replaced MIT with a reworded text. Section 8 excludes
*"exemplary"* damages where Apache excludes consequential ones. Section 4's
closing paragraph is MIT's grant — *"copy, modify, merge, publish, distribute,
sublicense, and/or sell"* — ending *"subject to the following conditions."* with
none following. The definition of *Contribution* has lost its noun, and 4(d)
drops Apache's exclusion of NOTICE text unrelated to a derivative. GitHub's
detector reports `NOASSERTION`. Anyone relying on the SPDX identifier relies on
a text the repository does not contain. The Hermes and OpenClaw plugin
manifests declare MIT, and no MIT text is in the tree. The file has not
changed since that commit.

## 2. Mental Model

A memory is a fact with metadata — a category from a predefined set, an
importance, a memory type — living as a revision in a lineage in Qdrant with
its text. When the content is large (a report, a code dump, a research note)
the searchable memory is a summary and the body goes to the artifact store,
fetched on demand. Two tiers, one searchable and one retrieved by reference.

Belief has two axes. The first is the revision state: a fact enters `active`
and leaves it by being superseded by a successor, marked as the source of a
consolidation, retracted, or aborted mid-transition, and only active
revisions are read. The second is validation: a fact enters `unverified`, and
becomes `confirmed` only when a trusted route delivers the same fact again
from an independent evidence root, which bumps a bounded count, extends the
TTL and slows the decay (`revisions.py:3234-3274`). An ordinary API-key
`remember` cannot confirm anything, so for most deployments every fact is
unverified for its whole life and the axis is a score input.

Layer is the older axis. `memory_layer` is `raw` or
`consolidated`; at recall both raw and superseded memories are **penalised in
score rather than excluded** — `recall_superseded_penalty` subtracts from the
result's score (`config.py:699-704`). So a corrected fact does not disappear;
it sinks. Whether that is right depends on whether you would rather
occasionally surface a stale fact or occasionally lose a true one, and mnemory
has chosen the first.

Death is by TTL (`ttl_days`, `expires_at`), by a retract that keeps the
content, or by a privacy erase that deletes the lineage and every journal
record naming it, from an active or a retracted head
(`revisions.py:4178-4309`). Superseded raw rows are kept: `gc_superseded_raw`
returns `{"deleted": 0}` under the docstring *"Retain raw evidence. Kept as a
compatibility no-op for old callers"* (`maintenance.py:35-43`).

```mermaid
%% caption: a write lands active at once; retract, revise and consolidation keep the old revision under another state, and only active rows are read; a privacy erase, reachable from the agent's delete tool, removes the lineage and its journal rows; fsck proposals wait in the serving process until applied by a person or by threshold
flowchart TD
  w["remember or add_memory<br/>infer=true: one LLM call<br/>infer=false: stored as written"]
  w --> act["active revision<br/>validation unverified"]
  act -->|"CONFIRM, signed routes only:<br/>count up, TTL longer"| act
  act -->|"revise"| sup["superseded<br/>text kept, not read"]
  act -->|"consolidation"| src["source<br/>kept as derivation input"]
  act -->|"retract"| ret["retracted<br/>text and artifacts kept"]
  act -->|"privacy_erase=true"| gone["lineage deleted,<br/>journal rows deleted,<br/>no receipt"]
  ret -->|"privacy_erase=true"| gone
  act -.->|"each transition"| j[("_mnemory_operations<br/>one record per operation")]
  read["search, list, browse:<br/>user or owner scope<br/>+ active-revision condition"] --> act
  f["fsck: regex scan, LLM re-eval,<br/>duplicates, quality"] --> q["issue list in a dict<br/>in the serving process"]
  q -->|"POST /api/fsck/id/apply<br/>or auto-fix thresholds"| act
```

Two mechanisms meet on a superseded row. Under the layer penalties a row the
older consolidation superseded by pointer can still be returned, discounted;
under the revision filter a `revise` predecessor cannot. Which one a caller
meets depends on whether the row carries a `revision_state` at all — rows
written before the field existed pass the filter as active.

## 3. Architecture

**Runtime.** A stateless HTTP service exposing both an MCP server and a REST
API with an OpenAPI spec, plus a built-in management UI. `server.py` defines
nineteen `@mcp.tool()` functions and removes `delete_all_memories` unless
`ENABLE_DELETE_ALL` is set (`server.py:2269-2278`), so eighteen are registered
by default; the README says 16 and `docs/mcp-tools.md` says 17. `uvx mnemory`
is the documented start. Plugins exist for Claude Code, ChatGPT, Open WebUI,
OpenClaw, Cursor, Windsurf, Cline, OpenCode and others.

**Persistence.** Qdrant for memories, revisions and the operations journal; S3
or MinIO for artifacts. The process holds the fsck issue lists, a write-through
session cache, TTL caches and in-memory counters (`fsck.py:9-10`,
`storage/session.py:135`, `metrics.py:4`). The MCP transport is stateless; a
fsck review is not.

**Dependencies.** An OpenAI-compatible endpoint for the LLM and the
embeddings, self-hosted servers such as vLLM and Ollama included, or
Cognis-managed inference with a service token read from a file per request
(`inference.py:11-48`).

**Auth.** API key or Cognis JWT, with session-level identity binding, and
per-user memory isolation enforced in the query filter. The two trusted routes
— `POST /api/user-events/remember/v1` and `POST /api/evidence/remember/v1` —
require a route-bound signed request; *"ordinary API keys cannot use either
route or supply trusted provenance"* (`docs/rest-api.md`).

**Observability.** A Prometheus `/metrics` endpoint with operation counters and
memory gauges, and a pre-built Grafana dashboard in the tree.

### Deployment and ergonomics

Two services and a model endpoint: Qdrant, an object store, and an
OpenAI-compatible API. That is more than a SQLite system and much less than the
hosted-service family, and the stateless transport means horizontal scaling is
not an afterthought — except for fsck, whose results a second replica cannot
see until they are applied.

What it costs you is a model on every write: one embedding call always, and
with the default `infer=true` an LLM call that extracts, classifies and
deduplicates. `infer=false` stores the text as written; a classification call
fills missing metadata when `AUTO_CLASSIFY` is on and falls back to defaults on
failure (`memory.py:2780-2865`). Budget fsck's per-flagged-memory calls on top
whenever the check runs.

The store is inspectable through the UI rather than by hand; Qdrant points and S3
objects are not something you read in an editor, and the journal is a second
collection of payload-only points.

## 4. Essential Implementation Paths

- **Write and extraction:** `mnemory/memory.py` (5,866 lines) — the
  single-call extract/classify/dedup pipeline; the `infer=false` path at
  `:2780`; the client-inference guard and the `ALLOW_ASSISTANT_VERBATIM`
  opt-in at `:512-540`. A new revision's initial metadata carries
  `revision_state: active`, `validation_state: unverified`, a `fact_hash`, a
  `source_kind` and `source_fingerprint` (`:2134-2149`, `:2217-2229`). The
  dedup actions call `revise` for an UPDATE (`:2248`) and `confirm` for a
  CONFIRM (`:2309`); the update and delete APIs call `revise` (`:5151`) and
  `retract` (`:5241`); history is served from `:5305`.
- **Revisions:** `mnemory/revisions.py` (4,309 lines) — `RevisionOperationStore`
  (`:153`) over `_mnemory_operations`: `write` upserts a checkpoint per
  operation token (`:243`), `claim` gives one concurrent winner with a lease
  (`:1706-1888`), `create_fsck_audit` binds an immutable audit (`:288`),
  `delete_lineage` erases records for a privacy delete (`:1976`), and
  `get_fsck_issue` and `diagnose_fsck` look up and annotate an fsck journal
  without changing its status (`:2026-2120`). `RevisionService` (`:2156`) has
  `confirm` (`:3095`), `revise` (`:3419`), `retract` (`:3718`), `mark_source`
  (`:3840`), `history` (`:3919`), `links` (`:4079`), `prepare_privacy_erase`
  and `finalize_privacy_erase` (`:4178-4309`). `_check_replay` refuses an
  idempotency key reused for a different request (`:3016`).
- **Prompts:** `mnemory/prompts.py` (5,403 lines) — including the fsck duplicate,
  content-quality, metadata-normalisation and security re-evaluation prompts.
- **Consistency check:** `mnemory/fsck.py` (3,191 lines) — the in-process
  `FsckStore` at `:180-235`; phases at `:799` (regex security) and `:811-818`
  (LLM re-evaluation), then duplicates and quality. An exact audit bound to one
  operation is at `:434-493` and `:638`; the blocked-issue branch of `apply_check` at
  `:1136-1170`; the journal record written at apply (`:1277`); a validation
  reconciliation pass that recomputes a memory's confirmation count from its
  evidence roots (`:1891-1919`).
- **Maintenance diagnosis:** `mnemory/maintenance_state.py` (50 lines) —
  `diagnose_operation` classifies a nonterminal journal without treating age as
  permission to resume; its module docstring reads *"Diagnosis never
  authorizes replay."*
- **Injection patterns:** `mnemory/sanitize.py` — `detect_injection_patterns`.
- **Vector store and scoping:** `mnemory/storage/vector.py` —
  `_build_owner_scope_condition` at `:73`, `_active_revision_condition` at
  `:97`, applied as `must` conditions at `:546-586`, `:750-759` and in
  `browse_active` at `:1041-1044`.
- **Consolidation:** `mnemory/consolidation.py` — reads only active revisions
  (`:138`, `:829`) and marks its inputs as sources through `mark_source`
  (`:556`, `:736`).
- **Trusted ingestion:** `mnemory/trusted_events.py` (497 lines) — `process`,
  `plan` and `apply_plan` under a `TrustedEventLease`; a budget rejection is
  committed to the journal before any write and replayed as the same HTTP 422
  afterwards; `mnemory/api/evidence.py` and `api/user_events.py` are the two
  routes.
- **Maintenance:** `mnemory/maintenance.py` — the scheduled auto-fsck and its
  threshold apply (`:495-522`); `gc_superseded_raw` is a no-op (`:35-43`).
- **Recall scoring:** `mnemory/memory.py:3131-3159` — the raw and superseded
  penalties, validation and slow decay widen the candidate set before
  reranking.
- **API:** `mnemory/api/` — `memories.py` (`PUT`, `DELETE`, `DELETE …/privacy`,
  `GET …/history`, `GET …/links` at `:605-780`), `recall.py`, `remember.py`,
  `fsck.py`, `sessions.py`, `ui.py`, `ui_projections.py`.
- **Migration:** `mnemory/migration.py` (1,423 lines) with its own 1,170-line
  test; legacy rows get `validation_state: unverified` and a provenance
  quality of `legacy_batch` (`:1170-1210`).
- **Benchmarks:** `benchmarks/locomo/` — ingest, answer, evaluate, report;
  `benchmarks/maintenance_fencing.py`, `maintenance_fsck.py`,
  `maintenance_scan.py` and `fsck_allocations.py` for the maintenance path.

## 5. Memory Data Model

A point in Qdrant carrying the memory text, a `user_id`, a category validated
against `PREDEFINED_CATEGORIES`, an importance, a memory type, `ttl_days` and
`expires_at`, an optional `event_date`, a `memory_layer`, an artifact
reference, and the revision fields: `lineage_id`, `revision`,
`revision_state`, `state_reason`, `revision_operation_id`, a `fact_hash` over
the normalised text, a `source_kind` and `source_fingerprint`,
`validation_state`, `validation_count`, `validation_strength`,
`evidence_root_ids` and `last_validated_at`. An operation in the journal
carries `operation_kind`, `status`, `actor_kind`, `user_id`, `owner_id`,
`agent_id`, `lineage_id`, the target and previous revision ids, an
idempotency key hash, a request fingerprint, a reason and the two timestamps;
the history response projects each as `HistoryOperationItem`
(`api/schemas.py:353-359`).

**Scoping is the strict form.** `_build_owner_scope_condition` produces a
`FieldCondition(key="user_id", match=MatchValue(value=user_id))` that goes into
`must_conditions` on the search and browse paths — a predicate in the query, not
a filter after it, with a separate owner condition for memories shared beyond
their author, and the active-revision condition beside it.

**Provenance is a source kind, and it is thin for most writers.** A
revision records what kind of source produced it and a fingerprint of the
source; only the two signed routes can assert a trusted source or confirm a
fact against an independent root. For everything that arrives through an API
key, the extraction is one LLM call over conversation text, and a fact
the model inferred and a fact the user stated are the same kind of row with the
same `unverified` state.

Temporal fields are `event_date`, `expires_at`, `ttl_days` and
`last_validated_at`. `event_date` is the date a memory is about, a single
point used by temporal recall; the other three are expiry and confirmation,
all record time. No validity interval, so *"the user lived in Berlin until
March"* has no place to be stored as such.

The artifact tier is the structurally interesting half: the searchable unit and
the retrievable body are different objects in different stores, so a large
document does not have to be chunked into the vector index to be recallable by
reference, and an artifact save or delete is an operation on the lineage.

## 6. Retrieval Mechanics

Multi-query semantic search over Qdrant with temporal awareness — the README's
example is *"What did I decide last week about the database?"* — plus a score
threshold that drops results below a floor, an active-revision condition in the
query, and the layer penalties applied after scoring. When validation or slow
decay is enabled the candidate set is widened to three times the limit, capped
at 500, before reranking (`memory.py:3137-3149`).

In `find_memories` a model-generated date range is used only when its
`source_text` appears in the question, is dropped if either bound is not an
ISO date, and only adds candidates: every query also runs unscoped, and
in-range hits are reserved the first places before the rerank cut
(`memory.py:3576-3602`, `:3664-3732`). A wrong range cannot hide a match.
Both bounds are exclusive at the next UTC midnight and apply to `event_date`,
or to `created_at` when a memory has none (`storage/vector.py:1966-2003`).

The penalty design is the part to weigh. A superseded memory and a raw
(unconsolidated) memory both lose points but stay eligible. That makes recall
robust to a bad consolidation — if the merge was wrong, the original is still
reachable — at the cost of making correction advisory. A caller asking a
question whose true answer was superseded can still be handed the old one, ranked
lower, with nothing in the result marking it as replaced unless the caller reads
the metadata. Under the revision model the predecessor of a `revise` is
superseded *and* filtered, so the penalty applies to rows the older
consolidation superseded by pointer and to rows without a revision state.

The artifact tier changes what a result *is*: a hit may be a summary whose body
must be fetched separately, so a consumer that renders search results without
following the reference sees less than the store holds.

Two failure modes are visible in the design. With `infer=true` everything
rests on one extraction call, so a bad classification is a bad category and a
bad category is a filter that excludes the memory later. The score threshold is a global
floor rather than a per-query one, so a query whose best match is genuinely
weak returns nothing rather than the best available.

## 7. Write Mechanics

With `infer=true`, one LLM call per remembered turn does extraction, metadata
classification, deduplication and contradiction resolution together. That is
efficient and it is also a single point of judgement: the same call decides
what is a fact, what category it belongs to, and whether it contradicts
something already held. `infer=false` skips extraction and deduplication;
for `role="assistant"` it is refused unless the operator sets
`ALLOW_ASSISTANT_VERBATIM`, off by default, because agent identity memories
are an injection target (`memory.py:512-540`).

Writes are synchronous with that call, so the agent waits for a model round trip
before the memory exists. There is no queue and no deferred path. What the call
decides is then a plan of `ADD`, `CONFIRM`, `UPDATE` or `SKIP` actions; *"similarity
alone does not authorize a write"* — a CONFIRM needs complete semantic
equivalence and an independent root, an UPDATE creates a successor revision,
and each action is journaled before and after it lands.

Every mutation through the revision service is claimed and journaled. `revise`
claims the current revision with a lease, writes a successor, marks the
predecessor `superseded` and completes the operation. `retract` sets
`revision_state: retracted` with a `state_reason` and keeps the content. Both
take an `expected_revision` or an `If-Match` header and return HTTP 409 on a
stale one; an idempotency key replays the same result and refuses a different
request under the same key. A crash between claim and completion leaves a
record in `prepared` or `claimed`, and the next caller recovers or aborts it
(`revisions.py:2344`); a retraction is not recovered when its memory or its
journal record is gone.

Consolidation is the background half: related memories merge, the survivors get
`memory_layer: consolidated`, and the inputs are marked `source` — retained as
derivation sources rather than deleted.

**fsck is the other write path, and it is the governed one.** `start_fsck` runs
the three phases and holds the issue list in the process with a TTL;
`get_fsck_status` returns it for review; `apply_fsck` applies the fixes a person
selected, and each issue applied writes a journal record with a checkpoint per
action (`fsck.py:1277`). An issue that already has a nonterminal journal is not
retried: `apply_check` annotates it with a diagnosis such as `retry_exhausted`
or `active_lease` and reports it `blocked` (`:1136-1170`). The reason is in
`docs/maintenance-recovery.md`: the project's own experiment,
`benchmarks/maintenance_fencing.py`, found Qdrant 1.16.2 accepting a stale
conditional write after an ownership transfer. The same pipeline can run on a
schedule with auto-fix, the ungoverned mode of the same machinery, with the
journal recording each action's actor kind.

**Anti-injection is applied in two places.** The extraction prompts carry
anti-injection instructions, and fsck phase 0a runs `detect_injection_patterns`
over stored text. A memory flagged and removed is a retract with a reason in
the journal, and its content stays readable through history.

## 8. Agent Integration

Nineteen MCP tools plus a full REST API over the same backend, and plugins
for ten-plus clients so recall and remember can be automatic rather than
model-initiated. The README is explicit that no system-prompt change is needed,
which is the right ambition for a memory layer: the agent should not have to be
taught to use it.

The model's authority is broad on the write side — it produces the facts, their
categories and their importance in one call, and its `delete_memory` tool
takes a `privacy_erase` flag that removes a lineage and its history
(`server.py:1269`, `:1298`). The human's authority is concentrated in the UI:
a memory browser with full CRUD, a relationship graph, and the fsck review
screen. A client that wants to know what happened to a memory has
`GET /api/memories/{id}/history` for the lineage's revisions and operations
and `GET …/links` for its supersession and derivation links; a client that
wants to confirm a fact against a second source needs a Cognis-signed request
on a trusted route.

The fsck review screen is inspect-then-apply over machine-proposed changes.
None of the nineteen tools and none of the OpenClaw, OpenCode and Hermes
plugins names an fsck verb; the cycle is HTTP only (`api/fsck.py:135`, `:256`,
`:283`). It is not an admission gate — memories enter without review — and the
exact-audit and re-evaluate endpoints let a person check an old fsck operation
against the current store without applying anything.

## 9. Reliability, Safety, and Trust

**`scope_enforced` — earned, in its strict form.** `user_id` is a `must`
condition inside the Qdrant query on the read paths, with a separate owner scope
for shared memories, and session-level identity binding in front of it. The
creation-ordered browse passes the same conditions into every scroll it makes
(`storage/vector.py:1041-1044`, `:1157-1337`).

**`negative_eval` — earned, on two end-to-end cases.** `test_delete_memory`
(`tests/test_e2e.py:1195`) finds a memory in `list_memories`, retracts it, and
asserts it absent from `list_memories` and from `search_memories` while
`get_memory_history` returns its text. `test_update_memory_content` (`:1124`)
revises a memory and asserts the predecessor absent from `list_memories` beside
the successor it checks. Both carry `pytest.mark.e2e`, which
`pyproject.toml:76` deselects by default and which skips without an LLM key, and
no workflow runs pytest. `38211f1`, of 19 October 2026, rewrote both to the
revision model; until then the delete case expected a `deleted` status that
`retract` did not return.

**`human_review` — withheld.** No memory waits in a state: every write lands
`active` and is served at once. What waits is an fsck issue list, in
`FsckStore._checks`, a dictionary in the serving process with a TTL of
`FSCK_CACHE_TTL`, 86,400 seconds by default (`fsck.py:180-235`,
`config.py:584-586`). A restart loses it, and another replica cannot find it,
because an issue's journal record is written only when it is applied
(`fsck.py:1277`). The producer half passes: no MCP tool or plugin reaches the
apply route. `POST /api/fsck/auto-run` and the scheduled maintenance apply
every issue above a confidence and severity threshold with no person
(`api/fsck.py:221`, `maintenance.py:495-522`).

**`audit_log` — withheld, on erasure.** `_mnemory_operations` holds one record
per operation with kind, actor kind, reason, fingerprints and times, upserted
as the operation moves (`revisions.py:243-262`), and retracted and superseded
revisions keep their content. The erase is what fails it.
`finalize_privacy_erase` deletes a lineage's revisions and then every journal
row naming the lineage (`revisions.py:4282-4309`, `:1976-2003`), and nothing
records that it happened: *"no personal tombstone is retained"*
(`docs/deletion.md`). The agent reaches it as `privacy_erase=true` on
`delete_memory`. `delete_all_memories`, off unless `ENABLE_DELETE_ALL` is set,
deletes every point for a user and writes no operation
(`memory.py:5350-5390`, `storage/vector.py:1432-1450`).

**`trust_state` — withheld, on the usage clause.** `revision_state` has five
values and the read path admits one, so a non-active revision is withheld; but
superseded, source, retracted and aborted are lifecycle outcomes of a mutation,
not verdicts on whether a fact is true. `validation_state` is the epistemic
axis — `unverified` or `confirmed`, with a count — and every read of it in the
tree extends a TTL, slows a decay or reconciles a count; none excludes a row.
A store where every API-key write is unverified forever and unverified rows
are served as freely as confirmed ones has a state with the right shape and
spends it as a score.

**`tombstone` — withheld.** A retracted revision keeps its `fact_hash`, and
nothing on the add path consults it: the dedup candidates are active revisions
only, so the next conversation that mentions the retracted fact adds it fresh
with a new lineage. The one thing the code calls a tombstone is retract's
retained transition token, which fences a later erase claim on that record
(`revisions.py:2933`); it is keyed on the revision, not the value.

**`bitemporal` — withheld.** `event_date` is the date a memory is about, a
single point; `expires_at`, `ttl_days` and `last_validated_at` are record
times. Nothing records when a fact stopped holding.

Other observations:

- **The security phase runs before the model does**, which is the correct
  ordering for a checker that reads attacker-influenced text.
- **Stored memories are re-screened**, not just incoming ones.
- **Provenance is real on two routes and nominal elsewhere.** A source kind is
  on every revision; a trusted one needs a signed request.
- **Auto-fix on a schedule** is the same machinery as the reviewed path with the
  human removed; the journal records the actor kind of each action.
- **A durable budget rejection.** A trusted event that exceeds an input,
  extraction, action or plan budget is committed to the journal as a rejection
  before any write and replayed as the same HTTP 422 without another model
  call, *"even after configuration changes"*; the source is the caller's to
  keep.
- **Erasure is documented as best effort.** `docs/deletion.md` states that
  Qdrant, artifacts, session stores and operation records are not one
  transaction, and that concurrent jobs, recovery and backups can retain or
  recreate content.

## 10. Tests, Evals, and Benchmarks

36,340 lines of tests across 44 files against 39,878 lines of source — close to
parity. The weighting tracks the risk: `test_memory.py` at 7,001 lines,
`test_fsck.py` at 3,574, `test_e2e.py` at 3,058, `test_revisions.py` at 2,598,
`test_prompts.py` at 1,831, `test_migration.py` at 1,170 beside a 1,423-line
migration module, and nine files for the revision layer — 153 cases across
`test_revisions.py`, `test_revisions_remote.py`, `test_fsck_journal.py`,
`test_trusted_rejection.py`, `test_validation_decay.py`,
`test_revision_preconditions.py`, `test_evidence_transport.py`,
`test_trusted_semantic.py` and `test_user_event_ingestion.py`. They test the
concurrency the design depends on — one claim winner, an expired claim
reclaimed, only the lease owner writes, a concurrent rejection unable to
override an execution and the reverse — and the properties the docs promise:
a confirmation idempotent and TTL-extending, a validation boost bounded, a
rejection replayed across both routes, an audit store immutable.

`test_fsck_journal.py` pins the refusal to replay: a journal at each action
boundary is left byte-for-byte as it was and diagnosed `retry_exhausted`
(`:115`), and a partially applied issue stays blocked with its second action
pending (`:185`). `test_revisions.py` erases a retracted lineage through an
older revision id (`:525`) and asserts a stale retraction cannot recreate an
erased journal (`:617`).

A prompts test file of that size is unusual and worth crediting: the prompts are
the system's actual logic, and testing them as artefacts rather than trusting
them is the right instinct.

`benchmarks/locomo/` is a complete harness — `ingest.py`, `answer.py`,
`evaluate.py`, `report.py`, `dataset.py`, `config.py`, `runner.py`, `search.py` —
so LoCoMo can be run against the store. **The README publishes the scores it
produced**: 63.1 single-hop, 53.1 multi-hop, 74.8 temporal, 78.2 open-domain,
73.2 overall, over 10 multi-session dialogues and 1,540 questions, with the
configuration named (`gpt-5-mini` for extraction, `text-embedding-3-small` for
vectors) and a second row for a cheaper `gpt-oss-120b` alternative at ~5× lower
cost.

**The table is a comparison the project does not win, and that is the notable
part.** Memobase is placed above it at 75.8 overall, with Mem0-Graph, Mem0, Zep
and LangMem below. Publishing a scoreboard whose top row belongs to someone else
is rare enough in this corpus to name — [Palazzo](../palazzo/) and
[ReMe](../reme/) are the other instances — and it is the strongest evidence a
reader has that the numbers were not tuned into existence.

What is not in the tree is the *artifact*. `benchmarks/README.md` shows the
harness's console output for one run, labelled v1.0.0: per-category correct
counts of 178/282, 51/96, 240/321 and 658/841, which sum to 1,127/1,540 and
match the published percentages. Its comparison block under that
gives mnemory 73.2 in the single-hop column, where the table above it reads
63.1. No per-question output or `results/` directory is committed, so the
figures are reproducible in principle by running the harness and not
recomputable from anything in the tree. That is the
published-numbers-without-committed-artifacts shape, one step better than
usual because the harness, the counts and the model configuration are here. The four maintenance scripts beside it are
experiments against a disposable Qdrant, and their findings are written up in
`docs/maintenance-recovery.md` and `docs/maintenance-performance.md` rather
than committed as output.

I ran nothing for this reading: nothing installed, built or tested.
`AGENTS.md` is addressed to a reading agent and was treated as data.

What is missing that the design would most benefit from: a measurement of the
fsck's own accuracy. Phase 0a is a regex list deciding what gets escalated, and
phases 1 and 2 are LLM judgements applied — optionally automatically — to a
user's stored memory. How often the check is right is the number that decides
whether auto-fix is safe, and it is not reported.

## 11. For Your Own Build

### Steal

- **Run the deterministic security screen before the model sees anything.**
  fsck's phase 0a is regex-only and precedes every LLM stage. A consistency
  checker that hands stored text to a model is handing it attacker-influenced
  input; screening first with something unsteerable costs nothing and removes the
  worst of it.
- **Re-screen what you already accepted.** A write-time filter reflects the
  pattern list you had that day. Periodically re-evaluating stored memories for
  injection treats the store as a live surface rather than something validated
  once at the door.
- **Retract, do not delete.** A delete that flips a state and records a reason
  keeps the content for a history endpoint and costs one field.
- **Journal the operation, not only the row.** A record per mutation with the
  actor kind, the reason and a fingerprint of the request is what makes a
  scheduled auto-fix answerable afterwards.
- **Block what you cannot fence.** When the journal and the target live in
  different collections, an interrupted apply is diagnosed and left for an
  operator, because a lease expiry does not stop a paused writer.
  `docs/maintenance-recovery.md` states the experiment behind that rule.
- **Separate the searchable unit from the retrievable body.** A summary in the
  vector index pointing at an artifact in object storage means a large document
  is recallable without being chunked into the index.
- **Make the checker's output reviewable before it is applied.** Run, cache,
  present, apply-selected is a better shape than a background pass that fixes
  things and tells you afterwards — and mnemory ships both, which makes the
  comparison easy to see.
- **Test your prompts as artefacts.** 1,831 lines of prompt tests, for a system
  whose logic is prompts.

### Avoid

- **Correction as a ranking penalty.** Discounting a superseded memory keeps it
  reachable, which protects you from a bad merge and also means a corrected fact
  can still be served. Choose deliberately, and tell the caller which they got.
- **A verified state nothing filters on.** `confirmed` versus `unverified` is
  the right distinction; spending it only as a TTL multiplier means an
  unverified fact and a confirmed one reach the model with the same standing.
- **An erase the agent can call that leaves no trace.** A privacy flag on the
  model's own delete tool that removes the history of what was erased makes the
  journal unable to answer the one question an erase raises.
- **Review state in the serving process.** A proposal list a restart loses, and
  a second replica cannot see, is a queue only as long as one process lives.
- **One LLM call deciding everything about a write.** Extraction, classification,
  dedup and contradiction resolution in a single judgement is efficient and gives
  you one failure to debug when any of the four is wrong.
- **Auto-fix as a config flag.** The reviewed path and the unreviewed path being
  the same machinery with a boolean between them makes it very easy to end up
  running the unreviewed one.

### Fit

This suits someone who wants a memory service rather than a memory library: an
MCP endpoint several clients share, per-user isolation, Prometheus metrics, a
management UI, and a history per memory, deployed on infrastructure they
control. Within that shape it is one of the more complete things in the corpus
— the plugin coverage, the REST and MCP parity, the UI and the journal are all
real.

It is not a fit if you want memory without a model in the loop; every write
needs an embedding call, and extraction needs an LLM. Provenance and
confirmation are real only for a deployment that can sign requests through
Cognis; everyone else gets a journal of what was done and no way to raise a
fact above unverified. And if you plan to run fsck on a schedule with
auto-fix, understand that you are letting an unmeasured LLM judgement edit a
user's memory unattended — recorded in the journal and unmeasured — which is a
product decision rather than a technical one.

## 12. Open Questions

- **How accurate is the fsck?** Phases 1 and 2 are LLM judgements that can be
  applied automatically to stored memories, and nothing measures how often they
  are right.
- **Will fsck results be persisted when a check completes?** The journal can
  rebuild a check from its records, and records exist only for applied issues,
  so an unapplied review dies with the process.
- **Will `validation_state` ever filter?** The field, the count and the evidence
  roots exist; every consumer scores. A recall option that returns confirmed
  facts only is one condition away.
- **Will a LoCoMo run be committed as an artifact?** The scores are published
  and the harness is here; a per-run report under `benchmarks/` would make them
  recomputable rather than reproducible, which is the difference between a
  reader checking the arithmetic and a reader paying for model calls.
- **How often does the regex phase flag a legitimate memory?** It gates
  escalation to the LLM stages and its false-positive rate is unreported.
- **Does anything reconcile the artifact store with the vector index?** Artifact
  saves and deletes are operations on the lineage; a memory pointing at a
  deleted object was not traced.
- **Why penalise rather than exclude a superseded memory?** The value is
  configurable, so the intent is deliberate; the reasoning is not stated, and
  the revision filter excludes what `revise` supersedes while the penalty
  governs the rest.

## Appendix: File Index

**Write and extraction**
- `mnemory/memory.py` (5,866) — the single-call pipeline; the client-inference
  guard at `:512-540`; initial revision metadata at `:2134-2149`; dedup actions
  at `:2248` and `:2309`; the `infer=false` path at `:2780-2865`; the recall
  candidate widening at `:3131-3159`; the generated date range at
  `:3576-3602` and `:3664-3732`; update, delete and history at `:5151-5324`
- `mnemory/prompts.py` (5,403) — extraction and fsck prompts
- `mnemory/consolidation.py` — merges; `mark_source` at `:556` and `:736`
- `mnemory/trusted_events.py` (497), `mnemory/api/evidence.py`,
  `mnemory/api/user_events.py` — the two signed routes
- `mnemory/inference.py` (48) — Cognis-managed inference

**Revisions and the journal**
- `mnemory/revisions.py` (4,309) — states at `:36-51`; `RevisionOperationStore`
  at `:153`; `delete_lineage` at `:1976`; fsck issue lookup and diagnosis at
  `:2026-2120`; `RevisionService` at `:2156`; `confirm` `:3095`, `revise`
  `:3419`, `retract` `:3718`, `mark_source` `:3840`, `history` `:3919`, `links`
  `:4079`, privacy erase `:4178-4309`
- `mnemory/maintenance_state.py` (50) — `diagnose_operation`

**Consistency check**
- `mnemory/fsck.py` (3,191) — `FsckStore` at `:180-235`; phases at
  `:799-818`; exact audit at `:434-493`; blocked issues at `:1136-1170`; the
  apply-time journal write at `:1277`; validation reconciliation at
  `:1891-1919`
- `mnemory/sanitize.py` — `detect_injection_patterns`
- `mnemory/maintenance.py` — scheduled auto-fsck; `gc_superseded_raw`, a no-op
- `docs/maintenance-recovery.md`, `docs/deletion.md`

**Storage**
- `mnemory/storage/vector.py` — Qdrant, `_build_owner_scope_condition` at `:73`,
  `_active_revision_condition` at `:97`, `browse_active` at `:1019`,
  `delete_all` at `:1432`
- `mnemory/migration.py` (1,423)

**Interfaces**
- `mnemory/server.py` (nineteen tools; `delete_memory` at `:1269`; the
  `delete_all_memories` removal at `:2269-2278`), `mnemory/api/`
  (`memories.py`, `recall.py`, `remember.py`, `fsck.py`, `sessions.py`,
  `ui.py`, `ui_projections.py`, `schemas.py`)
- `integrations/hermes/`, `integrations/openclaw/`, `integrations/opencode/`

**Tests and benchmarks**
- `tests/test_memory.py`, `test_fsck.py`, `test_e2e.py`, `test_revisions.py`,
  `test_fsck_journal.py`, `test_trusted_rejection.py`, `test_validation_decay.py`,
  `test_prompts.py`, `test_migration.py`, `test_temporal_search.py`,
  `test_maintenance_state.py`
- `benchmarks/locomo/`, `benchmarks/maintenance_*.py`

Searches behind the absence claims above, run from the repository root:

```sh
rg -n 'retracted' mnemory/memory.py                                   # none: the add path never consults a retracted fact
rg -n 'validation_state' mnemory --glob '*.py'                        # twelve hits; every read extends, decays or reconciles, none filters
rg -n -i 'tombstone|rejected_value|denylist' mnemory --glob '*.py'    # one: revisions.py:2933, a comment on retract's retained transition token
rg -n -i 'valid_from|valid_until|validity' mnemory --glob '*.py'      # none: no validity interval
rg -n 'def test_.*(retract|superseded)' tests/*.py                    # content preserved, crash recovery and erase cases; the recall-absence cases are test_e2e.py:1124 and :1195
find benchmarks -name '*.json' -o -name '*results*'                  # none: no committed LoCoMo result file
rg -n 'Accuracy|Overall' benchmarks/README.md                         # :124, :131, :134, the pasted console output for one run
rg -n -i 'accuracy|precision' benchmarks/maintenance_*.py docs/maintenance-performance.md   # none: the fsck benchmarks time fixed model replies and score no verdict
rg -n 'delete_lineage' mnemory/revisions.py                           # :1976 and its one caller at :4300, the erase of journal records
rg -n -A2 '@mcp.tool' mnemory/server.py | rg -i 'fsck|approve|apply|review'   # none: no tool among the nineteen reaches fsck
rg -n -i 'fsck' integrations -g '!**/grafana/**'                      # none: no plugin exposes an fsck verb
rg -n -i 'pytest' .github/workflows                                   # none: no workflow runs the suite
```

## History

**2026-12-14** — [`bc48ee53fbd15654d0f214aa47e45a6b4129f34c`](https://github.com/cognisrun/mnemory/commit/bc48ee53fbd15654d0f214aa47e45a6b4129f34c) — 33 commits on, through 1.17.1; the repository moved from `fpytloun` to `cognisrun` on 9 December 2026 ([section 1](#1-executive-summary)). `negative_eval` awarded on two end-to-end cases. `human_review` withdrawn: no memory waits, and the fsck queue is a process dictionary, a rubric clause dated after the previous reading. `audit_log` withdrawn: an agent-reachable erase deletes journal rows without a receipt ([section 9](#9-reliability-safety-and-trust)). Wrong at `c67b916`: `LICENSE` is a reworded Apache text; nineteen tools, not sixteen; `infer=false` writes without an LLM; superseded-row pruning was a no-op; fsck results live in the process; `benchmarks/README.md` carries one run's LoCoMo counts; a retracted lineage could not be erased until `38211f1`. An interrupted fsck apply is blocked, not resumed. Screened: no auto-run surface, two build-time exec paths, two unpinned surfaces, six files in cooldown. Read only; nothing installed, built or run.

**2026-09-18** — re-read at the same commit; nothing upstream has moved.
`human_review` stands, and the producer test is now written down. The MCP server
exposes nineteen `@mcp.tool()` functions in `mnemory/server.py` —
`add_memory`, `add_memories`, `update_memory`, `delete_memory`,
`delete_memories`, `delete_all_memories`, the search and artifact families and
the rest — and not one of them is an fsck verb. The review cycle lives on the
HTTP surface instead: `POST /api/fsck`, `/audit`, `/auto-run` and
`GET /api/fsck/{check_id}` (`mnemory/api/fsck.py:135`, `:189`, `:221`, `:255`).
`server.py` holds a lazy `_fsck_service` handle (`:118`, `:203-206`) and wraps
no tool around it. So the agent can add, update and delete memories at will, and
cannot start, review or apply an fsck. One qualification belongs beside the
mark: `POST /api/fsck/auto-run` runs the check *and* auto-applies every fix
meeting the configured confidence and severity thresholds, with no review step —
an operator can therefore choose the unreviewed path, which is a setting rather
than a default. No marks change.

**2026-09-07** — [`c67b9167e18f1730786c07c48f883674425dd681`](https://github.com/cognisrun/mnemory/commit/c67b9167e18f1730786c07c48f883674425dd681) — re-pinned nine commits on — fixes, a docs note and two merges, and two of 6 and 7 September that add a revision model, an operations journal, trusted signed-request ingestion and validation decay: 24,112 lines inserted, 4,158 of them in one new module. The published claim that no audit record of any mutation existed was true at the previous pin and is not true at this one; `audit_log` is awarded for the journal, with its checkpoint shape and its privacy-erase exception stated, and the section 9 and 12 text that pressed on the gap is replaced by what closed it. `trust_state` was checked against the new `validation_state` and stays withheld on the usage clause. Line anchors for the phases, the scope condition and the penalties were re-verified and moved; `stack_source` promoted from `seeded` to `reviewed` after checking the store and arm lists against the code. Screened first: no auto-run surface, two build-time execution paths, two unpinned surfaces, two manifests inside the seven-day cooldown, `AGENTS.md` treated as data; nothing installed or run, the read made from a full clone.

**2026-08-07** — same pin, corrected after the project's author reviewed the report. The published claim that no scored LoCoMo result existed in the tree was wrong at the pinned commit: `README.md` carries a `## Benchmark` section with a six-system comparison table, the configuration used, and mnemory placed second of six. The search behind that claim was scoped to `benchmarks/locomo/` — the directory that ought to hold results — and never grepped the README, which is the third instance of this atlas's *none-found-is-a-claim-about-a-search* hazard and the second caught by a maintainer. Section 10 now carries the figures and the distinction the original sentence was reaching for: the numbers are published and no per-run artifact is committed.

**2026-08-06** — [`cd196704bb3dd148c314a81a32d96752204be5c1`](https://github.com/cognisrun/mnemory/commit/cd196704bb3dd148c314a81a32d96752204be5c1) — first reading. The pinned commit is dated 9 June 2026. Screened before reading: 0 auto-run surfaces, 2 build-time exec paths, 2 unpinned dependency surfaces, none inside the seven-day cooldown, and an `AGENTS.md` addressed to a reading agent, treated as data. Nothing was installed, built or run.
