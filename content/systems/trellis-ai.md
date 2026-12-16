---
title: "Trellis"
eyebrow: "A self-hosted memory service for agent teams whose corrections wait for a person and whose packs say what they withheld"
description: "A self-hosted Python memory service whose governed write pipeline audits each mutation and whose packs withhold archived, demoted, unconfirmed and above-clearance items."
root: ../..
page_kind: system
source_name: "ronsse/trellis-ai"
source_url: https://github.com/ronsse/trellis-ai
archive_name: "ronsse--trellis-ai"
revision: 8843860de1ec9167a4077572eca3a214b88691b2
revision_url: https://github.com/ronsse/trellis-ai/commit/8843860de1ec9167a4077572eca3a214b88691b2
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. A vendored Cytoscape carries its own LICENSE and NOTICE, the bundled fonts OFL. SECURITY.md asks for private disclosure by email"
size: "220,810 lines of Python in 518 files under src, 150,188 of them in the core trellis package; the memory core read here is mutate/, retrieve/, mcp/, stores/sqlite and feedback/corrections.py"
activity: "1,267 commits from 17 April to 6 December 2026, 1,232 by Nate Ronsse under two names, 19 by Claude and 15 by dependabot; last tag v0.12.0 dated 13 November 2026"
tests: "17,858 test functions in 1,049 files under tests; eight committed eval reports whose harness moved to another repository on 12 July 2026"
capabilities: "trust_state, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "graph entities minted by memory extraction | src/trellis/schemas/extraction.py:22-33, src/trellis/extract/draft_policy.py:163-180, src/trellis/retrieve/strategies.py:2577, :2606-2617, src/trellis/mcp/tools/lookup.py:559-593 | a fresh mint is stamped extraction_status unconfirmed and epistemic_status mentioned; GraphSearch drops unconfirmed nodes on both its query and subgraph branches and get_file_context does the same, unless the caller passes include_unconfirmed. Limits: no verb confirms a mint, confirmation is a generic entity.update property merge any mutate-scoped caller can send, the agent on stdio included, and get_graph and find_entity do not read the field | tests/unit/retrieve/test_strategies.py test_unconfirmed_mints_excluded_by_default"
  audit_log: "the operational event log, one table for every governed mutation | src/trellis/stores/sqlite/event_log.py:76-88, :168-198, src/trellis/mutate/executor.py:858-900, :148-187 | SQLiteEventLog._append is an INSERT and nothing in src updates or deletes an events row; MutationExecutor emits mutation.executed or mutation.rejected for every command, handlers add semantic events such as document.overwritten with content digests, and the MCP tools, the generic REST batch route and the CLI commands read here build their writes through the executor. Limits: an emit that fails is logged and stated on the result while the write stands, and the feedback loop's noise demotion writes through put_document with no event of its own | tests/unit/mutate/test_evidence_overwrite_record.py test_the_mutation_executed_payload_is_unchanged"
  human_review: "agent-proposed corrections to stored documents | src/trellis/mcp/tools/correction.py:39-136, src/trellis/mutate/__init__.py:210-231, src/trellis/mutate/handlers/factories.py:167-181, src/trellis_cli/curate_corrections.py:156-175, :376, :515 | propose_correction records a pending proposal as one correction.proposed event and changes nothing served; correction.resolve and correction.apply_start are registered only in build_correction_executor, whose callers are that tool and trellis curate corrections, so execute_mutation and POST /commands/batch answer no handler registered and no REST route names a correction. Limits: the CLI has no terminal check, so an agent with a shell can run it; and the agent's own save_memory(supersedes=...) replaces the same document directly, so the queue reviews proposals and not corrections | tests/unit/mcp/test_propose_correction.py test_target_and_pack_are_the_same_before_and_after, test_apply_withholds_the_target_only_pairwise"
  negative_eval: "pack assembly across the lifecycle, extraction-status and correction gates | tests/unit/ingest_corpus/test_move_keeps_lifecycle.py:167-186, tests/unit/retrieve/test_strategies.py:1236-1261, tests/unit/mcp/test_propose_correction.py:101-123 | a moved archived document is first asserted served, then asserted absent from the pack and named in its withheld report; GraphSearch over three nodes must return exactly the two that are not unconfirmed; a pending correction's text must not reach get_context while the target still does | tests/unit/ingest_corpus/test_move_keeps_lifecycle.py test_a_moved_archived_document_is_still_archived_and_withheld"
stack_storage: "sqlite, postgres, graph, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Several kinds in one substrate: documents (saved memories, evidence, trace summaries) with a lifecycle and a sensitivity label in metadata; immutable agent traces; graph entities and edges versioned SCD-2; precedents promoted from traces; observations; and an event log of every governed mutation and every assembled pack"
  storage: "SQLite for every store by default (FTS5 documents, brute-force cosine vectors, SCD-2 graph, traces, event log) and local files for blobs; Postgres with pgvector, ArcadeDB, Neo4j and S3 as configured alternatives per store"
  retrieval: "PackBuilder fans out keyword, semantic and graph strategies, dedupes by item id, reranks, and fits a token budget (2,000 by default on get_context); gates at the collect seam withhold archived, noise-demoted and above-clearance items, supersession is pairwise, and a pack states what it withheld"
  write: "Every write is a Command through MutationExecutor: validate, policy gate, idempotency, handler, audit event. save_memory dedupes by content hash and MinHash, and can classify, embed and run LLM entity extraction inline behind flags"
  update_delete: "Supersession stamps the old document by id (save_memory supersedes=, an applied correction, a reconcile verdict); retention.prune archives and retention.restore reverses; redaction.apply blanks a row and leaves a tombstone keyed on its id; graph updates close the current SCD-2 version"
  scoping: "No user, project or tenant key on a read. A caller-chosen domain filter passes domain-less items; a per-key clearance withholds documents labelled above it on every read surface; stdio and auth-off callers read everything"
  integration: "MCP server with twenty tools over stdio or bearer-authenticated HTTP, a FastAPI REST API and web UI, a Python SDK over HTTP, a CLI, installable Claude Code skills and a printable system prompt"
  background: "Operator-run or scheduled passes: effectiveness feedback tags low-success items noise, advisory fitness, precedent mining and promotion, parameter tuning behind a sample-size and effect-size gate, retention prune, enrichment and session capture"
  trust: "Extraction mints are stamped unconfirmed and kept off the graph axis; agent corrections wait for a person at the CLI; noise and archival withhold by default; sensitivity labels bound what a key reads; no rejected value is remembered by value"
  strengths: "One governed write path that every surface shares and audits, with destructive operations behind an admin scope; a correction queue the agent cannot resolve; a pack that reports what it withheld and why; feedback attributed to the items served"
  risks: "The agent holds save_memory supersedes, which replaces a document without the correction queue; nothing confirms an unconfirmed mint but a generic property update the agent can send; stdio grants every scope; validity time is record time; a large surface to operate"
---

## 1. Executive Summary

Trellis is a self-hosted Python memory service for agents that share a store:
documents, immutable traces, a versioned entity graph and promoted precedents,
behind MCP, REST, an SDK and a CLI. Two things are notable. Writes on every surface
are commands run by one executor class that validates, applies policy,
deduplicates and appends an audit event. And a context pack withholds archived,
noise-demoted, unconfirmed and above-clearance items and says so in the pack.
The weakness is that its strongest gate guards a tool rather than an outcome: an
agent's correction waits for a person, while the same agent can replace the same
document directly with `save_memory(supersedes=...)`.

The design bets on attribution. Each pack carries a `pack_id` and per-item refs,
feedback names the items that helped, and background passes turn that into
noise tags, advisory confidence and tuned retrieval parameters. That loop is
the product the README sells; the memory mechanisms this report reads sit
underneath it.

**Licence.** MIT in `LICENSE`, agreeing with `pyproject.toml`, with no rider.
The tree does not hold what produced its own evaluation: the eight reports in
`eval/reports/` were generated by scenarios that commit `385ff8d2` relocated to
a separate `trellis-evals` repository on 12 July 2026, so none of them can be
regenerated from this checkout. The vendored Cytoscape under
`src/trellis_api/static/vendor/cytoscape/` carries its own `LICENSE` and
`NOTICE.md`, and the web fonts ship with `OFL.txt`.

## 2. Mental Model

Memory is anything an agent might be served in a pack: a saved document, a
trace summary, a graph entity, a precedent. Nothing becomes a belief by being
extracted. What decides whether a stored item is served is a set of per-item
states, each with its own writer, and a pack builder that applies them all at
one seam.

**A document is current until something stamps it otherwise.** `retention.prune`
stamps `Lifecycle.state="archived"` and `retention.restore` clears it. A
supersession stamps `superseded` with the successor's id, and the loser is
withheld only while its successor is a candidate in the same pack
(`src/trellis/retrieve/lifecycle.py:1-40`). The feedback loop tags a document
`signal_quality="noise"` when its post-hoc success rate falls, and noise is
withheld from every axis by default (`src/trellis/retrieve/noise.py:1-30`).

**An extracted entity starts as a mention.** Memory extraction stamps each fresh
mint `extraction_status: unconfirmed` and `epistemic_status: mentioned`, because
*"extraction from prose can only attest that something was mentioned"*
(`src/trellis/schemas/extraction.py:22-33`,
`src/trellis/extract/draft_policy.py:163-180`). The graph axis drops unconfirmed
nodes unless the caller asks for them (`src/trellis/retrieve/strategies.py:2606-2617`).
Nothing in `src` writes `confirmed`; the schema comment says a human or a
downstream process confirms through `entity.update`, which merges properties
(`src/trellis/mutate/handlers/graph.py:705`).

**An agent's correction is a proposal.** `propose_correction` records the
proposed text in one event and changes nothing served. A person at
`trellis curate corrections apply` turns it into a new document that supersedes
the target; `reject` records a verdict and writes nothing else. A repeat of the
same text for the same target returns the existing proposal and its status.

**A label decides who may read.** A document labelled `confidential` or
`restricted` is withheld from a key that lacks the clearance, on every read
surface (`src/trellis/retrieve/sensitivity.py:1-20`).

```mermaid
%% caption: Trellis withholds by state at one pack seam, and routes an agent's correction through a person; the agent's own supersede reaches the same stamp without one
flowchart TD
  agent["Agent over MCP"]
  agent --> save["save_memory<br/>content, supersedes"]
  save --> exec["MutationExecutor<br/>validate, policy,<br/>idempotency, handler"]
  exec --> ev[("events table<br/>INSERT only")]
  exec --> doc["Document row<br/>lifecycle, label"]
  save -->|"extraction flag on"| mint["Entity minted<br/>unconfirmed, mentioned"]
  agent --> prop["propose_correction"]
  prop --> pend["correction.proposed<br/>pending, nothing served"]
  pend --> cli{"trellis curate<br/>corrections"}
  cli -->|"reject"| rej["correction.rejected<br/>nothing written"]
  cli -->|"apply"| succ["New document<br/>supersedes target"]
  save -->|"supersedes=id,<br/>no review"| succ
  succ --> doc
  doc --> seam{"PackBuilder<br/>collect seam"}
  mint --> seam
  seam -->|"archived, noise,<br/>above clearance,<br/>loser beside successor,<br/>unconfirmed mint"| held["Withheld and<br/>named in the pack"]
  seam -->|"rest, in budget"| pack["Pack served<br/>with pack_id"]
```

## 3. Architecture

Trellis is one Python package (`trellis-ai`) holding six import roots: the core
`trellis`, `trellis_api` (FastAPI and a web UI), `trellis_cli`, `trellis_sdk`
(an HTTP client), `trellis_workers` and `trellis_wire`. Stores are split into a
knowledge plane (graph, documents, vectors, blobs) and an operational plane
(traces, event log), each bound to a backend in `~/.trellis/config.yaml`.

Every mutation is a `Command` executed by `MutationExecutor`. The executor is
built per surface by a factory that chooses the handler set: the curate set
backs MCP `execute_mutation` and REST `POST /commands/batch`, and settings,
classify rules, API keys, schedules and corrections each get a separate
executor so the generic surfaces cannot reach them
(`src/trellis/mutate/__init__.py:56-231`). Reads go through `PackBuilder` and
its strategies (`src/trellis/retrieve/pack_builder.py`,
`src/trellis/retrieve/strategies.py`).

### Deployment and ergonomics

SQLite backs every store by default and blobs go to local files, so a single
`pip install trellis-ai` and `trellis admin init` give a working store with no
service and no API key. Embedding, classification, extraction and
reconcile-on-write are each behind a flag and need a provider when on. Postgres
with pgvector, ArcadeDB, Neo4j and S3 are per-store alternatives; changing a
backend does not copy data, and only the graph has a migration command. The
SQLite files are inspectable, but state is spread across several stores and an
event log, so repair by hand is not the intended path.

## 4. Essential Implementation Paths

- **Capture.** MCP `save_memory` (`src/trellis/mcp/tools/memory.py:339-347`)
  checks the supersede target, deduplicates by content hash and then MinHash
  under a lock, and stores through an `evidence.ingest` command. With
  `TRELLIS_ENABLE_MEMORY_EXTRACTION` on and the document not labelled above
  `internal`, it runs `run_memory_extraction` inline
  (`src/trellis/mcp/tools/memory.py:148-162`,
  `src/trellis/extract/memory_ingest_hook.py:124-180`). `save_experience`
  ingests a trace, `save_knowledge` an entity and relationship.
- **Governed mutation.** `MutationExecutor.execute` runs validate, policy,
  idempotency and the handler, then `_emit` appends `mutation.executed` or
  `mutation.rejected` (`src/trellis/mutate/executor.py:350`, `:858-900`).
  `execute_mutation` refuses any operation outside
  `NON_DESTRUCTIVE_OPERATIONS` without the admin scope
  (`src/trellis/mcp/tools/mutation.py:237`,
  `src/trellis/mutate/immutable_core.py:220-262`).
- **Correction.** `propose_correction` (`src/trellis/mcp/tools/correction.py:39-136`)
  derives the proposal id from target and content digest
  (`src/trellis/feedback/corrections.py:150-153`); the handler refuses a repeat
  and emits `correction.proposed` (`src/trellis/mutate/handlers/corrections.py:45-70`).
  `apply_correction` and `reject_correction` live in the CLI
  (`src/trellis_cli/curate_corrections.py:376`, `:515`).
- **Retrieval.** `get_context` (`src/trellis/mcp/tools/context.py:597-607`)
  builds a pack through `build_pack_builder`; strategies are keyword (FTS5),
  semantic (cosine over stored vectors) and graph (seeded neighbourhood).
  `exclude_archived` and `exclude_noise` run at the collect seam and
  `partition_superseded` over the merged pool
  (`src/trellis/retrieve/lifecycle.py:163`, `:205`,
  `src/trellis/retrieve/noise.py:170`).
- **Forget.** `retention.prune` archives with `dry_run` defaulting true;
  `redaction.apply` blanks a document and leaves a tombstone row that
  `put_document` refuses to overwrite without `reingest_redacted`
  (`src/trellis/core/document_write.py:98-127`).
- **Feedback.** `record_feedback` writes per-item attribution;
  `run_effectiveness_feedback` screens noise candidates and calls
  `apply_noise_tags` (`src/trellis/retrieve/effectiveness.py:435`, `:480-497`,
  `src/trellis/classify/feedback.py:42`).

## 5. Memory Data Model

Documents carry content, a content hash and free metadata in which three keys
govern serving: `lifecycle` (`current`, `archived`, `superseded`, `deprecated`,
`draft`, plus `demoted` on precedents), `content_tags.signal_quality` and
`data_classification`. Graph nodes and edges are SCD-2: an update closes the
current version's `valid_to` and inserts a new version
(`src/trellis/stores/sqlite/graph.py:104-116`, `:434-470`). `node_role` is a
three-value enum, immutable across versions, and `structural` nodes are kept
off the graph axis.

Time is record time. Every `valid_from` and `valid_to` is written as
`utc_now()` (`src/trellis/stores/sqlite/graph.py:386-387`), so `as_of` answers
what the store held, not when a fact held. An observation's `observed_at`
defaults to now and `record_observation` takes no argument for it.

The event log row has `event_type`, `source`, `entity_id`, `occurred_at`,
`recorded_at`, a payload and metadata (`src/trellis/stores/sqlite/event_log.py:76-88`).
Correction proposals have no table: a proposal and its verdict are events, and
status is derived from them.

There is no user, project or tenant column on a read. A trace written over MCP
is stamped with the server's project, and neither `strategies.py` nor
`pack_builder.py` filters on it (`src/trellis/mcp/wiring.py:64-78`).

## 6. Retrieval Mechanics

A pack is assembled fresh per call. Strategies run in parallel axes, results
are deduped by item id, reranked, and fitted to a token budget that defaults to
2,000 on `get_context`. Items served to the same session in the previous 60
minutes are dropped (`src/trellis/retrieve/pack_builder.py:200`). Recency
decay, importance and domain boosts are tunable per `(component, domain)` cell.

The gates are the interesting part. Archived and noise items are removed at the
collect seam, so a strategy added later cannot skip them. Supersession runs
over the merged pool, so a loser is withheld only when its successor is also a
candidate. The sensitivity gate runs after that, and a `public` caller sees only
documents carrying the exact public label record. Each removal becomes a
`RejectedItem`, and the pack text states what was withheld and why
(`src/trellis/retrieve/withholding.py:1-60`).

`domain` narrows a read only when the caller passes it, and a domain-less item
always passes (`src/trellis/retrieve/strategies.py:915-942`). The unconfirmed
and structural filters on the graph axis drop rows before a `PackItem` exists,
so the withheld report cannot count them; the module says so itself.

## 7. Write Mechanics

Writes are synchronous and on the hot path. `save_memory` stores the
document, with optional classification, LLM extraction under `asyncio.run` and
embedding, all before it returns; each optional step is fail-soft. With extraction on,
the agent waits on a model call per save. A document is keyword-retrievable
when the call returns, and semantically retrievable only if
embed-on-ingest is on or after `trellis admin reindex-vectors`.

Deduplication is exact hash then MinHash. With
`TRELLIS_ENABLE_RECONCILE_ON_WRITE` a local model decides ADD, UPDATE,
SUPERSEDE or NOOP against a near match instead
(`src/trellis/mcp/tools/memory.py:412`). An explicit `supersedes=` skips the
judge. Traces are immutable once stored.

### Operational cost

The read path makes no chat-model call in the paths read here; the semantic
axis embeds the query when an embedder is configured, and the rerankers were
not read. Background
passes are operator-run or scheduled, and the effectiveness pass reads pack and
feedback events over a window of days rather than the whole store. Packs are
injected as markdown in a tool result, so prefix caching is the client's
concern.

## 8. Agent Integration

The MCP server registers twenty tools in a fixed roster
(`src/trellis/mcp/tools/__init__.py:12-26`): four pack tools and `search`, three
save tools, five lookups, `record_feedback`, `propose_correction`, two
observation tools, `execute_mutation`, and two admin key tools. The model is expected to retrieve before a task, record after it, and grade the
pack; `trellis admin install-skills` and `trellis admin show-prompt` ship that
loop as skills and as a system prompt.

Transport decides authority. On stdio, `caller_has_scope` is always true and
`current_clearance` is `restricted`, so the local agent holds every scope and
reads every label (`src/trellis/mcp/auth.py:311-336`, `:368-387`). Over HTTP
with enforcement on, the bearer key's scopes and clearance apply, and
`requested_by` is the key id rather than the caller's `actor` string
(`src/trellis/mcp/tools/mutation.py:255-260`).

## 9. Reliability, Safety, and Trust

**Human review holds for the queue and not for the outcome.** The correction
operations are registered only in `build_correction_executor`, whose callers
are `propose_correction` and the CLI
(`src/trellis/mutate/__init__.py:210-231`,
`src/trellis/mutate/handlers/factories.py:167-181`). Submitting
`correction.resolve` through `execute_mutation` reaches the curate executor,
which has no handler for it and fails (`src/trellis/mutate/executor.py:458`).
No REST route names a correction. The agent cannot clear its own proposal.
It does not need to: `save_memory(content=..., supersedes=TARGET)` stamps the
target superseded with no proposal at all, and the project's own test does
exactly that (`tests/unit/mcp/test_propose_correction.py:487-511`). The CLI has
no `isatty` check, so an agent with a shell could also run
`trellis curate corrections apply`.

**The extraction floor has a reader and no confirmer.** The unconfirmed stamp
is read by GraphSearch and `get_file_context`; `get_graph` and `find_entity`
do not read it. Promotion out of it is a property merge through
`entity.update`, which is in `NON_DESTRUCTIVE_OPERATIONS`, so any mutate-scoped
caller, the stdio agent included, can confirm a mint. That is the `trust_state`
mark's limit, not a reason to withhold it: the field is discrete, epistemic and
filters.

**The audit covers the executor.** `SQLiteEventLog._append` is an INSERT, and no
statement in `src` updates or deletes an `events` row. The write paths read here, on MCP, REST
and the CLI, go through the executor, so the log names each governed mutation
with its actor.
Two things fall outside. A failed emit is logged at error and stated on the
result while the write stands (`src/trellis/mutate/executor.py:148-187`). And
`apply_noise_tags` demotes documents through `put_document` directly, leaving
only a structured log line (`src/trellis/classify/feedback.py:135`,
`src/trellis/retrieve/effectiveness.py:480-497`).

**Removal is by record.** A rejected correction keeps its verdict under an id
derived from the target and the proposed text's digest, so the same proposal is
refused again, but only `propose_correction` consults it. A redaction tombstone
is keyed on the document id. Neither stops `save_memory` storing the rejected
or redacted text under a new id. That is why `tombstone` is withheld.

**Scope is clearance, not identity.** A key's clearance withholds labelled
documents on every read surface, and a malformed label reads as `restricted`.
That is an access tier: two keys at one clearance read the same store, and
`domain` is a filter the caller chooses. `scope_enforced` is withheld.

`bitemporal` is withheld for the reason in section 5: SCD-2 here is record time
only.

## 10. Tests, Evals, and Benchmarks

The suite is large: 17,858 test functions over 418,381 lines. I ran nothing,
so this section reports what the tests assert, not that they pass.

The negative assertions are populated. The moved-archive case asserts the
document is served while current, then absent and named `archived` in the
withheld report, before and after a move
(`tests/unit/ingest_corpus/test_move_keeps_lifecycle.py:167-186`). The graph
case seeds three nodes and asserts exactly the two not unconfirmed come back
(`tests/unit/retrieve/test_strategies.py:1236-1261`). The correction case
asserts the pending text reaches no pack while the target still does
(`tests/unit/mcp/test_propose_correction.py:101-123`). Sensitivity tests assert
a withheld id is absent from a whole response and answers as not found.

There is no paper, and no LoCoMo or LongMemEval result. The committed
`eval/reports/` are synthetic convergence scenarios (one reports 101 noise tags
over six effectiveness runs). Their harness is not in this tree.

## 11. For Your Own Build

### Steal

- **One executor, separate handler sets.** Build the executor per surface and
  leave privileged operations out of the generic dict, so a generic mutate tool
  answers "no handler" instead of relying on a check.
- **Withhold at one seam and say so in the pack.** A gate at the collect seam
  covers strategies added later; a withheld report stops an empty pack reading
  as an empty store.
- **Supersession as a pairwise rule.** Keep the loser retrievable and refuse
  only to serve both sides at once.
- **A floor on extracted claims.** Stamp what extraction can attest
  (`mentioned`), not what the model believes.
- **Derive a proposal id from target and content digest,** so a repeat is the
  same proposal and its verdict is found by recomputing the id.

### Avoid

- **A review queue beside an agent verb that reaches the same outcome.** Gate
  the stamp, not the tool that usually produces it.
- **A trust floor with no dedicated exit.** If confirmation is a generic
  property write, the agent that minted the claim can confirm it.
- **A write that withholds items without an event.** A demotion that only logs
  cannot answer why an item stopped being served.

### Fit

Trellis suits a team running several agents against one self-hosted store
that wants an operator to see, through events, what changed and what was
withheld. It assumes someone runs the feedback, retention and correction
passes; without that, it is a document store with a careful pack builder. A
single developer on stdio gets every scope by design and none of the review
boundaries. Anyone who needs per-user isolation, event-time validity or a
value that stays rejected should look elsewhere.

## 12. Open Questions

- Should `save_memory(supersedes=...)` refuse a target that has a pending
  correction proposal, or file one instead?
- Is a dedicated confirm verb for extraction mints planned, kept off the agent
  surface?
- Should `apply_noise_tags` emit an event per demoted item?
- Will `trellis-evals` publish the scenarios at a commit that matches the
  committed reports?

## Appendix: File Index

- **Storage/schema:** `src/trellis/stores/sqlite/event_log.py`,
  `src/trellis/stores/sqlite/graph.py`, `src/trellis/stores/sqlite/document.py`,
  `src/trellis/schemas/extraction.py`, `src/trellis/schemas/classification.py`.
- **Write path:** `src/trellis/mcp/tools/memory.py`,
  `src/trellis/mutate/executor.py`, `src/trellis/mutate/__init__.py`,
  `src/trellis/mutate/handlers/factories.py`, `src/trellis/mutate/immutable_core.py`,
  `src/trellis/core/document_write.py`, `src/trellis/extract/draft_policy.py`,
  `src/trellis/extract/memory_ingest_hook.py`.
- **Correction:** `src/trellis/mcp/tools/correction.py`,
  `src/trellis/feedback/corrections.py`,
  `src/trellis/mutate/handlers/corrections.py`,
  `src/trellis_cli/curate_corrections.py`, `src/trellis/mcp/supersession.py`.
- **Retrieval:** `src/trellis/retrieve/pack_builder.py`,
  `src/trellis/retrieve/strategies.py`, `src/trellis/retrieve/lifecycle.py`,
  `src/trellis/retrieve/noise.py`, `src/trellis/retrieve/sensitivity.py`,
  `src/trellis/retrieve/withholding.py`.
- **MCP/API:** `src/trellis/mcp/tools/`, `src/trellis/mcp/auth.py`,
  `src/trellis/mcp/wiring.py`.
- **Feedback:** `src/trellis/retrieve/effectiveness.py`,
  `src/trellis/classify/feedback.py`.
- **Tests:** `tests/unit/mcp/test_propose_correction.py`,
  `tests/unit/retrieve/test_strategies.py`,
  `tests/unit/ingest_corpus/test_move_keeps_lifecycle.py`,
  `tests/unit/mutate/test_evidence_overwrite_record.py`.

Not read: the Postgres, ArcadeDB and Neo4j backends, the learning tuners and
precedent miner, the enrichment, session-capture and code-authoring workers,
most REST routes, the web UI and most of the test suite.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i 'correction' -- src/trellis_api` — no match; control `git grep -c -i 'retention' -- src/trellis_api/routes/mutations.py` matches 1.
- `git grep -n 'CORRECTION_RESOLVE' -- src` — the enum, its schema, `factories.py:180` in `create_correction_handlers`, the `NON_DESTRUCTIVE_OPERATIONS` entry and `curate_corrections.py:168`; `create_curate_handlers` (`factories.py:57`) names no correction operation.
- `git grep -n -E 'isatty' -- src/trellis_cli/curate_corrections.py` — no match; control `git grep -c 'isatty' -- src/trellis_cli` matches in `hooks.py`.
- `git grep -n -E 'EXTRACTION_STATUS_CONFIRMED' -- src` — the constant and three reads in `retention.py`; no writer.
- `git grep -n -i -E 'unconfirmed|extraction_status' -- src/trellis/mcp/tools/lookup.py` — lines 561, 576 and 593, all in `get_file_context`.
- `git grep -n -E 'DELETE FROM events|UPDATE events' -- src` — no match; control `git grep -c -E 'INSERT INTO events' -- src/trellis/stores/sqlite/event_log.py` matches 1.
- `git grep -n -i -E 'event' -- src/trellis/classify/feedback.py` — no match; control `git grep -c 'put_document' -- src/trellis/classify/feedback.py` matches 4.
- `git grep -n -E 'find_proposal|proposal_id_for' -- src` — only `correction.py`, `handlers/corrections.py`, `feedback/corrections.py` and `curate_corrections.py`; `memory.py` does not consult a proposal.
- `git grep -n -i -E 'blocklist|denylist|deny_list|rejected_value|forbidden_hash|never_store' -- src` — the entity-type anti-pattern blocklist only; control `git grep -c -i 'redaction_tombstone' -- src/trellis/core/document_write.py` matches 10.
- `git grep -n -i 'project' -- src/trellis/retrieve/strategies.py` — no match; in `pack_builder.py` the project is stamped on `PACK_ASSEMBLED` telemetry only (`:943-945`, `:3003`); control `git grep -c -i 'domain' -- src/trellis/retrieve/strategies.py` matches.
- `git grep -l 'agent_loop_convergence'` — `CHANGELOG.md` and four files under `docs/`; no scenario code.

## History

**2026-12-15** — [`8843860de1ec9167a4077572eca3a214b88691b2`](https://github.com/ronsse/trellis-ai/commit/8843860de1ec9167a4077572eca3a214b88691b2) — first report, at 8843860 (a test-isolation commit for the domain-resolution CLI test, dated 6 December 2026, after v0.12.0). Four marks: `trust_state`, `audit_log`, `human_review`, `negative_eval`; `tombstone`, `bitemporal` and `scope_enforced` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: one auto-run surface, a `PostToolUse` lint hook in `.claude/settings.json`, and build-time execution in two Makefiles and eleven `conftest.py` files; `AGENTS.md` and `CLAUDE.md` read as data. Read with `git grep` and `sed`; nothing installed, built or run.
