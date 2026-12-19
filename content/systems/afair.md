---
title: "afair"
eyebrow: "One append-only personal vault for every MCP client, where a correction is a new event and the agent that saves memories also drains the review queue"
description: "A self-hostable Python MCP server giving all of one person's AI tools a single append-only SQLite vault that background workers organise into entities and syntheses."
root: ../..
page_kind: system
source_name: "afairai/afair"
source_url: https://github.com/afairai/afair
archive_name: "afairai--afair"
revision: 9cbebc0aedab52d993db779e71f32021ff4f4c18
revision_url: https://github.com/afairai/afair/commit/9cbebc0aedab52d993db779e71f32021ff4f4c18
analyzed_at: 2026-12-19
licence: "AGPL-3.0 in LICENSE, the unmodified licence text, agreeing with pyproject.toml and CITATION.cff as AGPL-3.0-or-later; CONTRIBUTING.md takes contributions under the same terms with no CLA; no rider"
size: "42,062 lines of Python in 121 files under afair, 42,319 lines of tests in 122 files and 4,388 lines under scripts; the dashboard that drives the operator routes lives in a private repository and is not in the tree"
activity: "480 commits from 25 May to 6 December 2026, 429 under the author names gowry and Gowrynath, 36 by github-actions and 15 by dependabot; version 0.1.33, tagged v0.1.33 at 11055da, with one lockfile bump after the tag"
tests: "1,629 test functions in 122 files under tests, four of them conditional skips; ci.yml runs ruff, ruff format, mypy and pytest with coverage on Python 3.12 and 3.13, and a Docker build"
capabilities: "audit_log, negative_eval"
capability_evidence:
  audit_log: "events table and the derived-layer decision tables | afair/substrate/schema.py:21-56 | events carries BEFORE UPDATE and BEFORE DELETE triggers that abort; a correction is an appended invalidate event naming the target hash with a reason, and merges, retractions, edge reviews and edge invalidations are rows with an actor and a reason under the same triggers | tests/test_substrate.py:314-343"
  negative_eval: "retracted entity, merged-away entity and superseded article on the recall path | tests/test_corrections.py:642-686 | the overlay test asserts an entity present before retract_entity and absent after; the merge test asserts the survivor is in the names handlers.recall(by_id) returns and the merged-away name is not; the article test asserts an exact order with the invalidated article absent | same; tests/test_recall_entity_enrichment.py:441-490; tests/test_recall_article_first.py:56-69"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One remembered or observed event, content-addressed by a hash over kind, origin, payload and parents; background workers derive interpretations, entities, edges, temporal classes, daily consolidations and cited living syntheses from it"
  storage: "One SQLite file per vault, SQLCipher-encrypted on Linux when a key is set, with FTS5 and a sqlite-vec table; large payloads spill to an AES-256-GCM object store on disk; most tables carry triggers that refuse UPDATE and DELETE"
  retrieval: "FTS5 OR-of-tokens fused by reciprocal rank with a vector search and an exact entity-name match; temporal and invalidation factors reorder hits without removing any; superseded syntheses are dropped; a coverage block lists caveats"
  write: "remember and observe write an event at once and schedule a language-model extraction on a four-thread pool; the vector is stored after extraction; eighteen cold-path workers canonicalise, score, resolve conflicts and synthesise on timers"
  update_delete: "No delete verb. remember with invalidates appends an invalidate event per target; an operator route can correct an event or suppress a synthesis key point; queue decisions append merges, retractions, edge reviews and invalidations"
  scoping: "One vault per process by design; the recall scope argument is documented as a no-op; actor and asserted_by are caller-supplied payload fields; the authenticated client is stamped in a separate provenance table"
  integration: "FastMCP server over stdio or HTTP with three tools, remember, recall and observe, and a session-start resource; OAuth, bearer and scoped API tokens; operator HTTP routes for decide, correct and a Memory Mirror view"
  background: "Pruner, orphan-blob sweep, extraction recovery and retry, expectation checker, entity audit, conflict resolver, consolidator, canonicaliser, deduplicator, edge scorer, living syntheses, temporal, salience, schema evolver, mode switcher, tuner and rollback monitor"
  trust: "A computed confidence label on graph edges; invalidated events are floored in rank and labelled, not withheld; retracted entities and invalidated edges leave the overlay; every review queue is decided through recall(decide=...) on the agent's own tool surface"
  strengths: "Database-enforced append-only substrate with reasons on every correction; edges require a verbatim quote from the source; synthesis key points must cite records; a deterministic retrieval gate with forbidden-leak checks in CI"
  risks: "The agent that writes memories can confirm or reject every proposal, recorded as operator; a superseded memory is served in recall and in the session-start block; a suppressed synthesis claim is held back only by prompt text"
---

## 1. Executive Summary

afair is a memory server for one person's AI tools. Claude, a coding agent and
any other MCP client connect to the same vault and use three tools,
`remember`, `recall` and `observe`. Every write is an event in one SQLite file,
and a set of background workers reads those events to build entities, typed
edges, temporal classes, daily consolidations and summaries per topic. The
hosted service at afair.ai and a self-hosted container run the same code.

Three mechanisms stand out. The event log is enforced append-only by SQLite
triggers that abort any `UPDATE` or `DELETE` (`afair/substrate/schema.py:21-56`),
and the same triggers guard the entity, merge, retraction, review and
provenance tables. A graph edge is written only when the extraction quotes a
passage of at least ten characters that appears verbatim in the source text
(`afair/agents/entity_canonicalizer.py:961-970`, `:1363-1375`). A living
synthesis keeps only key points that cite at least one source record
(`afair/agents/living_syntheses.py:941-976`).

The review queue has one door the agent can open. Entity merges, retypes, edge
reviews, ontology revisions and conflict resolutions all wait as proposals, and
`recall(decide=...)` on the same MCP server that takes `remember` confirms or
rejects any of them (`afair/mcp/handlers.py:1755-1764`). The guard is a sentence
in the server instructions, and the decision is recorded as `operator`
(`afair/mcp/descriptions.py:65`, `afair/substrate/corrections.py:54`).
`human_review` is withheld for that reason ([section 9](#9-reliability-safety-and-trust)).

Two marks: `audit_log` and `negative_eval`. Withheld: `tombstone`,
`trust_state`, `bitemporal`, `scope_enforced` and `human_review`.

No paper describes the system. `VISION.md` and the ADRs cite other projects'
papers as related work (`VISION.md:431-437`).

**Licence.** AGPL-3.0. `LICENSE` is the unmodified licence text, and
`pyproject.toml:7` and `CITATION.cff` both state `AGPL-3.0-or-later`.
`CONTRIBUTING.md` says contributions are licensed under the same terms and asks
for no CLA. There is no rider and no clause about analysis or training. The
README describes the hosted service as one deployment of this code; the
dashboard that calls the operator routes is a separate private repository that
`CONTRIBUTING.md` names `afair-web`.

## 2. Mental Model

Think of a ledger that is never erased, with clerks who annotate it. An
**event** is one entry: a remembered fact, an observed action, an invalidation,
a consolidation or a synthesis. Its id is a hash over kind, origin, payload and
parents, with the timestamp left out, so the same call made twice is one event
(`afair/substrate/payload.py:26-50`).

An **interpretation** is a clerk's note on an event, written by a named
producer: the extractor's entities, the salience score, a conflict flag. The
**entity layer** is derived from interpretations: `entities`, `entity_mentions`,
`entity_edges`, and the decision tables that change what they mean without
editing them, `entity_merges`, `entity_retractions`, `edge_reviews` and
`edge_invalidations` (`afair/substrate/schema.py:195-470`).

A **correction** is a later entry, never an edit. `remember(invalidates=[hash])`
writes a new event and one `invalidate` event per target, carrying the target
hash and a reason (`afair/mcp/handlers.py:1360-1370`,
`afair/agents/invalidation.py:58-86`). Recall labels and demotes an invalidated
hit; it does not remove it (`afair/mcp/handlers.py:1453-1484`).

A **proposal** is a question a worker wants answered: two entities that look
like one, an edge with low confidence, two events that contradict. Proposals sit
in mutable queue tables until a decision appends the outcome.

```mermaid
%% caption: A write is an event at once; workers derive the graph and syntheses later; corrections and decisions append, and recall demotes rather than withholds
flowchart TD
  client["MCP client:<br/>Claude, coding agent,<br/>any MCP tool"]
  client --> verbs{"which verb"}
  verbs -->|"remember,<br/>observe"| ev["events row:<br/>content-hashed,<br/>triggers refuse<br/>UPDATE and DELETE"]
  ev --> fts["FTS5 row in the<br/>same transaction"]
  ev --> ext["extractor thread:<br/>model call,<br/>interpretation"]
  ext --> vec["vector stored<br/>after extraction"]
  ext --> canon["canonicaliser:<br/>entities, edges<br/>with a verbatim quote"]
  canon --> queue["proposal queues:<br/>merge, retype,<br/>edge, conflict,<br/>ontology"]
  verbs -->|"remember with<br/>invalidates"| inv["invalidate event:<br/>target hash, reason"]
  verbs -->|"recall"| search["FTS5, vector and<br/>entity-name match<br/>fused by RRF"]
  fts --> search
  vec --> search
  inv --> rerank["invalidated hit<br/>floored at 0.15,<br/>labelled, kept"]
  search --> rerank
  rerank --> hits["hits with overlay,<br/>caveats, coverage"]
  verbs -->|"recall with<br/>decide"| decide["decide_correction:<br/>decided_by operator"]
  queue --> decide
  decide --> rows["merge, retraction,<br/>edge review or<br/>invalidation row"]
```

## 3. Architecture

The package has four parts. `afair/substrate` owns the schema, event writes,
search, the entity layer, temporal records, the belief helpers and every
correction primitive. `afair/agents` holds the extractor and the cold-path
workers. `afair/mcp` holds the FastMCP server, the tool handlers and
descriptions, authentication and the operator HTTP routes. `afair/eval` holds
the retrieval and memory-quality scorers and a chronological replay harness.

**Server.** `afair/mcp/server.py` registers the three tools and a session-start
resource (`afair/mcp/server.py:244-355`), and mounts HTTP routes for OAuth,
token management, import, export, blob upload, the Memory Mirror view, the
correction list, `/internal/decide` and `/internal/correct`
(`afair/mcp/server.py:655-674`).

**Workers.** `build_cold_path_workers` returns eighteen workers, each with its
own interval: the canonicaliser every 120 seconds, the conflict resolver every
30 minutes, the living-synthesis worker every six hours
(`afair/mcp/server.py:103-147`, `afair/agents/entity_canonicalizer.py:293`,
`afair/agents/conflict_resolver.py:349`, `afair/agents/living_syntheses.py:259`).
The tuner is constructed with `promote_enabled=False`, so it records weight
proposals without applying them. `EntityArticleWorker` is not in the roster;
`scripts/rebuild_vault.py` runs it.

**Isolation.** `SECURITY.md` states one vault per process, single-tenant by
design, as invariant I8. Nothing in the vault distinguishes one user from
another.

### Deployment and ergonomics

A `Dockerfile` and `fly.toml.example` describe the container deployment, and
`.env.example` lists provider keys. The default extractor is
`anthropic/claude-haiku-4-5` and the default embedding model is
`openai/text-embedding-3-small` at 1,536 dimensions
(`afair/settings.py:138`, `:372`). A `fastembed/` prefix switches embeddings to
local ONNX inference (`afair/agents/embedding.py:367-378`). SQLCipher encrypts
the database only on Linux, where `sqlcipher3-binary` is a dependency
(`pyproject.toml:29`); blobs are encrypted with AES-256-GCM
(`afair/substrate/encryption.py:5`). Nothing was installed for this report, so
none of this was exercised.

## 4. Essential Implementation Paths

**Remember.** `remember` validates every `invalidates` target before writing
anything: it must exist and must not itself be an invalidation
(`afair/mcp/handlers.py:1167-1185`). `asserted_by` and `actor` go into the
payload and so into the hash (`afair/mcp/handlers.py:1313-1330`). The event is
written with origin `agent` through `write_event_with_status`, extraction is
scheduled on a fresh insert, and the client identity from the HTTP credential
is stamped in `event_provenance` either way
(`afair/mcp/handlers.py:163`, `:1336-1358`, `:1091-1113`). The invalidations
follow, with the new text as the reason (`afair/mcp/handlers.py:1360-1370`).

**Event write.** `write_event_with_status` hashes the identity, inserts with
`ON CONFLICT(content_hash) DO NOTHING RETURNING`, and writes the FTS5 row in
the same transaction (`afair/substrate/events.py:82-189`, `:140`).

**Extraction.** `schedule_extraction` hands the event to a four-thread pool
(`afair/agents/extractor.py:67`, `:205`). `_run_extraction` calls the model with
a tool schema, writes the interpretation, enriches the FTS row, embeds the
text, stores the vector and records links to similar events
(`afair/agents/extractor.py:590`, `:653`, `:666`, `:697-719`).

**Canonicalisation.** The canonicaliser resolves entity mentions and writes
edges. An edge is skipped when its predicate is vague, when its evidence quote
is absent from the text, when an endpoint was not surfaced in this event, and
when both endpoints were created by this event
(`afair/agents/entity_canonicalizer.py:958-1001`). It writes the edge with a
computed confidence prior (`afair/agents/entity_canonicalizer.py:1024-1031`).

**Decide.** `recall(decide=...)` takes up to 50 decisions and calls
`decide_correction` for each (`afair/mcp/handlers.py:1755-1764`,
`afair/mcp/schemas.py:587`). `decide_correction` dispatches on the proposal id
and kind to the ontology queue, the conflict queue, edge reviews, retractions,
merge reviews, retypes and merges (`afair/substrate/corrections.py:455-605`).
A conflict `confirm` invalidates the older event and `retract` the newer one
(`afair/substrate/conflict_resolutions.py:249-285`).

**Operator correction.** `/internal/correct` calls `correct_event`, which can
write a replacement event marked `corrects`, invalidates the target, deletes a
synthesis's FTS row and records an `observe` event
(`afair/mcp/correct_route.py:165`, `afair/substrate/content_corrections.py:150-297`).

## 5. Memory Data Model

**Events.** `events` holds id, `content_hash` unique, `created_at`, `origin`,
`kind`, `payload`, `parent_hashes` and `schema_version`, as a STRICT table
(`afair/substrate/schema.py:21-30`). `events_no_update` and `events_no_delete`
abort with *"substrate is append-only (Invariant I2)"*
(`afair/substrate/schema.py:46-56`). Kinds in use include `remember`,
`observe`, `invalidate`, `consolidation`, the living synthesis and the entity
article.

**Interpretations.** `interpretations` refuses every update, and refuses a
delete unless the producer starts with `extractor:`, which lets the pruner
remove stale failed extractions (`afair/substrate/schema.py:94-123`,
`afair/agents/pruner.py:230`).

**Entity layer.** `entity_edges` has subject, predicate, object,
`valid_from`, `valid_to`, `discovered_at`, `discovered_by`, the source event
and a confidence, unique per triple and source event
(`afair/substrate/schema.py:263-275`). `entity_retractions` requires a
`retracted_by` and a reason and allows one row per entity; `edge_reviews` has a
`confirm` or `reject` verdict and a `reviewed_by`
(`afair/substrate/schema.py:403-412`, `:437-444`). Each of these tables has the
same pair of abort triggers.

**Queues.** `proposed_corrections` carries a kind, the entity, evidence, a
confidence, a status of `proposed`, `confirmed`, `rejected`, `applied` or
`expired`, and `decided_by` (`afair/substrate/schema.py:539-559`).
`proposed_ontology_revisions` and `proposed_conflict_resolutions` carry the same
status, `decided_at` and `decided_by` columns (`afair/substrate/schema.py:1045`, `:1086`). These are mutable, and the
pruner deletes decided rows past a retention window
(`afair/agents/pruner.py:151`, `:167`).

**Provenance and time.** `event_provenance` records the authenticated client,
the auth kind and the verb per event, append-only
(`afair/substrate/schema.py:1152-1176`). `event_temporal` stores a class from
eight values, an inferred event time and a relevance horizon
(`afair/substrate/schema.py:783`, `afair/substrate/temporal.py:31-40`).

**Telemetry.** `pipeline_events` and `observability_snapshots` had their
append-only triggers dropped and are pruned by age
(`afair/substrate/schema.py:584-612`, `afair/agents/pruner.py:191-227`).

## 6. Retrieval Mechanics

`recall` has three modes: lookup by id or hash, browse with no query, and
search (`afair/mcp/handlers.py:1672-2100`).

**Arms.** A query of a few short tokens is first matched against entity
surface forms and canonical names, exactly and case-insensitively
(`afair/mcp/handlers.py:1001-1050`). FTS5 matches an OR of the quoted tokens
ordered by rank (`afair/substrate/search.py:59-84`). At depth `normal` the
query is embedded and searched in `events_vec`, and the three lists are fused
by reciprocal rank with k = 60 (`afair/substrate/search.py:87-144`,
`afair/mcp/handlers.py:1965-1990`). If the embedding does not return within
two seconds, recall serves FTS and entity hits and says so in a note
(`afair/mcp/handlers.py:193`, `:1941`).

**Reordering.** A query with temporal intent is resorted newest first.
Invalidations are attached to every hit, and unless depth is `deep`, each hit's
position is scaled by its temporal relevance, with an invalidated hit given a
0.15 factor (`afair/mcp/handlers.py:2004-2020`, `:1447-1484`). The
docstring states the rule: *"Never excludes anything"*. A superseded synthesis
or entity article is the one exception, and `_article_first_order` drops it
(`afair/mcp/handlers.py:1641-1668`).

**Overlay.** Each hit carries its canonical entities, resolved through merges,
with retracted entities skipped, and its non-invalidated edges with a trust
label and confidence (`afair/mcp/handlers.py:771-978`,
`afair/substrate/entities.py:1002-1033`). A coverage block lists caveats for
thin, stale, unresolved, invalidated or low-confidence evidence
(`afair/mcp/handlers.py:1541-1640`).

**Session start.** The resource returns the ten most salient events, eight open
threads and up to eight items coming due within 30 days, cached for 60 seconds
(`afair/mcp/resources.py:84-97`, `:129-183`). Neither `_read_top_salient` nor
`upcoming_temporal` reads invalidations, so a superseded memory with a high
salience score is presented as *"already-known context"*
(`afair/mcp/resources.py:242-291`, `afair/substrate/temporal.py:374-401`).

**Scope.** The `scope` argument is described as reserved and a no-op, and the
handler docstring agrees (`afair/mcp/descriptions.py:209-210`,
`afair/mcp/handlers.py:1711-1712`).

## 7. Write Mechanics

The hot path writes and returns. A remembered event is searchable through FTS5
as soon as the call commits; it reaches the vector arm and the entity layer
after the extractor has run (`afair/substrate/events.py:82-189`,
`afair/agents/extractor.py:697-719`).

**Grounding.** The extractor's relations reach the graph only through the
canonicaliser's gates. The evidence check normalises whitespace and case and
requires the quote as a substring of the event's text; shorter than ten
characters or empty fails closed (`afair/agents/entity_canonicalizer.py:1363-1375`).
The quote itself is not stored on the edge; the edge keeps its source event id
(`afair/substrate/schema.py:263-275`).

**Syntheses.** The living-synthesis worker selects source events that have no
invalidation, up to 40 per cluster and six syntheses per run
(`afair/agents/living_syntheses.py:66-77`). Each key point must cite a record
in the cluster or it is dropped (`afair/agents/living_syntheses.py:941-976`).
A new synthesis invalidates the prior one and deletes its FTS row
(`afair/agents/living_syntheses.py:1046-1078`).

**Conflicts.** The conflict resolver sends up to eight pairs per run to a
model, writes a `conflict_flag` interpretation and enqueues a proposal; it does
not invalidate anything itself (`afair/agents/conflict_resolver.py:59-65`,
`:579`, `:627`).

**Automatic invalidation.** The edge scorer expires edges that were never
served and have low confidence, and a noise sweep expires edges sourced from
observations or transient events, both as `edge_invalidations` with a named
producer (`afair/agents/edge_scorer.py:650-672`, `:745-770`). An invalidated
event cascades to the edges sourced from it
(`afair/agents/entity_canonicalizer.py:1408-1435`).

### Operational cost

Every remembered event costs one extraction call and one embedding call at the
defaults. The canonicaliser and temporal worker each allow up to eight model
calls per cycle, the conflict resolver eight pairs, and the synthesis worker
six syntheses (`afair/agents/entity_canonicalizer.py:159`,
`afair/agents/temporal.py:52`, `afair/agents/living_syntheses.py:77`). An
optional daily background budget in dollars is read from the environment
(`afair/settings.py:141-146`). No cost figure was measured here.

## 8. Agent Integration

The MCP surface is three tools and one resource. A golden file,
`tests/goldens/mcp_surface.json`, pins the tool schemas.

**Instructions.** The server instructions tell the model not to ask before
saving: *"Just save it."* (`afair/mcp/descriptions.py:57`). They say to fetch
proposals only when the user asks for a review and to apply the answers with
`recall(decide=...)`, ending *"Never decide without an explicit answer"*
(`afair/mcp/descriptions.py:61-65`). The session-start payload repeats this
(`afair/mcp/resources.py:159-165`). Both are requests to a model.

**Assertion fields.** `asserted_by` takes `user` or `model`, and the
description calls it *"Advisory provenance only"* that cannot raise a derived
fact's trust (`afair/mcp/descriptions.py:133-138`). The code agrees:
`assertion_entrenchment` maps `user` to a tier that the auto-confirm gate
treats exactly like a model's (`afair/substrate/belief.py:184-234`).

**Feedback.** `recall(feedback=...)` records which hits were useful into the
tuner's state, and a read-only token may send it
(`afair/mcp/server.py:299-305`).

**Hooks.** `scripts/claude_code_hooks/session_start.py` calls
`recall(stats=True)` and places the result in Claude Code's additional context.

**Write scope.** `enforce_write_scope` refuses a read-scoped token on
`remember`, `observe` and a non-empty `decide`. With no authentication
configured, it allows the call (`afair/mcp/auth.py:122-158`).

## 9. Reliability, Safety, and Trust

`SECURITY.md` asks for reports by email or GitHub private reporting, and
describes a single-tenant vault, SQLCipher at rest when a key is set and
authentication required in production. The marks are read against that model.

**`audit_log`: awarded.** `events` is a named table that cannot be updated or
deleted (`afair/substrate/schema.py:46-56`), with tests that issue the raw SQL
(`tests/test_substrate.py:314-343`). An agent's correction is an `invalidate`
event with target, reason and lineage; an operator correction adds a
`corrects` event and an `observe` event naming the action
(`afair/agents/invalidation.py:58-86`,
`afair/substrate/content_corrections.py:150-297`). Merges, retractions, edge
reviews and edge invalidations carry an actor and a reason under the same
triggers (`afair/substrate/entities.py:734-790`). Three limits. The queue
tables are mutable and pruned. Origin is a constant `agent` for every MCP write,
and an MCP decision is stamped `operator`, while `event_provenance` records the
authenticated client separately (`afair/mcp/handlers.py:163`,
`afair/substrate/corrections.py:54`).

**`negative_eval`: awarded.** See [section 10](#10-tests-evals-and-benchmarks).

**`human_review`: withheld.** Every queue is decided by `decide_correction`, and
the agent reaches it through `recall(decide=...)`, the same server and token
as `remember` (`afair/mcp/handlers.py:1755-1764`). A test confirms a retype
that way and asserts the kind changed (`tests/test_corrections.py:625-639`).
What stands between the model and the verb is the instruction quoted in
[section 8](#8-agent-integration). The dashboard route is authorised by the
master bearer or a dashboard session and stamps `operator:dashboard`
(`afair/mcp/internal_auth.py:81-84`, `afair/mcp/corrections_route.py:41`); it
is a second door, not a replacement. The comment on `DECIDED_BY_OPERATOR`
calls the MCP client the only decision path, beside that route
(`afair/substrate/corrections.py:51-54`).

**`trust_state`: withheld.** `TrustState` has `confirmed`, `auto_confirmed`,
`proposed` and `rejected`, but it is computed per edge at read time and its one
caller puts it in the overlay as a label (`afair/substrate/belief.py:48-55`,
`:237-266`, `afair/mcp/handlers.py:942-950`). An invalidated event is ranked
lower and served. What is withheld, retracted entities and invalidated edges,
is decided by the presence of a decision row against one record, which is
closer to a soft delete than to a status.

**`tombstone`: withheld.** An invalidation is keyed on one event's hash, and
that hash covers the payload with its context, actor and `asserted_by`
(`afair/substrate/payload.py:26-50`). A rejected edge is invalidated by id, and
the canonicaliser reads no edge review before writing the same triple from a
new event; the belief module says so, *"Re-asserting a retracted belief is a
fresh edge"* (`afair/substrate/belief.py:259-260`). The nearest mechanism is key-point suppression: a review keyed on
the SHA-256 of normalised point text, carried forward to later syntheses of the
same cluster (`afair/substrate/content_corrections.py:133-147`, `:502-598`). It
reaches the synthesis model as *"Do not restate any of them"*, and
`_resolve_key_points` does not compare its output with the suppressed digests
(`afair/agents/living_syntheses.py:822-849`, `:941-976`). Only the Memory
Mirror route reads the suppression for display
(`afair/mcp/memory_mirror_route.py:199`).

**`bitemporal`: withheld.** `entity_edges` declares `valid_from` and `valid_to`,
and the only call to `write_entity_edge` passes neither
(`afair/substrate/entities.py:360-417`,
`afair/agents/entity_canonicalizer.py:1024-1031`). `event_time` in
`event_temporal` is an inferred decay input, and there is no as-of query. The
`remember` docstring calls `invalidates` a *"bi-temporal correction"*; the
invalidation event records only when it was written
(`afair/mcp/handlers.py:1125-1126`).

**`scope_enforced`: withheld.** The vault is one process's database, a
physical partition. No read filters on a stored key, and the one scope argument
is a no-op.

**Untrusted content.** The extractor, canonicaliser, conflict, temporal and
synthesis prompts carry remembered text inside `wrap_untrusted`, which escapes
the closing tag, with a directive to treat it as data
(`afair/agents/untrusted.py:30`, `:42-49`). The both-endpoints-new rule in [section 4](#4-essential-implementation-paths)
is the code's own defence against a pasted passage inventing a relation between
two people.

**Deletion.** There is no erasure path in `afair/` at this commit. ADR-0001
describes per-item erasure as implementable within the invariants, and ADR-0009
calls it *"a separate, future, explicitly-named tool"*
(`docs/adr/ADR-0009-operator-content-correction.md:182`). `AGENTS.md:18` refers
to *"the documented right-to-erasure flow"*. A remembered event can be
demoted, corrected and hidden from syntheses, and cannot be removed.

## 10. Tests, Evals, and Benchmarks

I installed, built and ran nothing. `tests/conftest.py` executes on pytest
collection, so this is a static read of the test sources, and no test is
claimed to pass.

There are 1,629 test functions in 122 files. Four are conditional skips, two on
SQLCipher being importable and two behind `skipif`. CI runs ruff, a format
check, mypy and pytest with coverage on Python 3.12 and 3.13.

**Negative assertions on the recall path.**

- `test_recall_overlay_drops_retracted_entity` asserts the entity is in the
  overlay, retracts it, and asserts the overlay entry is gone
  (`tests/test_corrections.py:642-686`).
- `test_recall_resolves_canonical_through_merges` merges one entity into
  another and asserts `handlers.recall(by_id=...)` returns the survivor's name
  and not the merged-away one (`tests/test_recall_entity_enrichment.py:441-490`).
- `test_invalidated_article_is_dropped_not_hoisted` asserts an exact order of
  three ids with the invalidated article absent
  (`tests/test_recall_article_first.py:56-69`).

Each pairs the absence with a presence in the same assertion set, which keeps
it from passing on an empty result. Two others are weaker.
`test_recall_does_not_surface_invalidated_edges` asserts the edge list is empty
with no presence check in the same test
(`tests/test_recall_entity_enrichment.py:406-438`), and
`test_decide_reject_drops_edge_from_graph` uses `all(...)` over a list that
could be empty (`tests/test_edge_scorer.py:475-492`).

**Append-only.** Raw `UPDATE` and `DELETE` statements are asserted to fail for
events, entities, temporal records, retractions, edge serves, provenance and
the tuner state (`tests/test_substrate.py:314-343`,
`tests/test_entities.py:119-145`, `tests/test_event_provenance.py:65`).

**Retrieval gate.** `afair/eval/retrieval_quality.py` runs a committed fixture
of eleven cases in families that include `hard-negative` and
`stale-demotion`, through a shallow recall over seeded events, and fails on any
forbidden tag in the results (`afair/eval/retrieval_quality.py:25-33`,
`:116-173`, `:234-290`). `tests/test_eval_retrieval_quality.py:76-84` runs the
shipped fixture through the gate. The hard-negative case asks for a name
against two seeds that share no token with it, so under FTS its forbidden tags
cannot appear (`afair/eval/fixtures/retrieval_quality.jsonl:9`).

**Replay.** `afair/eval/chronological_replay.py` replays a frozen holdout of
seven cases, including a cross-client correction, an explicit withdrawal and a
negative control, through the production paths. Its documentation says offline
mode is a wiring baseline and that tests check honest scoring rather than a
perfect score. No result file for a provider run is committed.

There is no LongMemEval or LoCoMo run in the tree.

## 11. For Your Own Build

### Steal

- **Triggers, not convention.** Two `RAISE(ABORT)` triggers per table make the
  append-only rule a property of the database, checkable by one raw statement in
  a test (`afair/substrate/schema.py:46-56`).
- **A quote check before an edge.** Asking the extractor for a verbatim quote
  and refusing the edge when it is absent turns a prompt rule into a
  deterministic gate (`afair/agents/entity_canonicalizer.py:961-970`).
- **Refuse relations between two new names.** An edge must anchor on an entity
  the vault already knew, which blunts a pasted passage inventing relations
  (`afair/agents/entity_canonicalizer.py:986-1001`).
- **Cite or drop.** A synthesis key point without a resolved source record is
  removed before it is written (`afair/agents/living_syntheses.py:941-976`).
- **Validate invalidation targets before the write.** A bad target fails the
  whole call before anything commits (`afair/mcp/handlers.py:1167-1185`).
- **Provenance beside the hash.** The authenticated client goes in a side table,
  so two clients writing the same content keep one event and two stamps
  (`afair/mcp/handlers.py:1091-1113`).

### Avoid

- **A review verb on the writer's tool surface.** If a proposal is meant to wait
  for the user, the agent's token should not be able to settle it, and the
  decision should name who made it.
- **Demotion as the answer to supersession.** A memory the user replaced is
  served at a 0.15 factor in recall and unfiltered at session start.
- **Steering by prompt alone.** A claim marked wrong is passed to the next
  synthesis as text to avoid, and nothing checks the output against it.
- **Declared validity columns with no writer.** `valid_from` and `valid_to`
  look like bitemporal edges and are never set.

### Fit

Fits one person who wants every AI client on one memory, with a durable record
of what was said and how it was corrected, and who is content with a model
organising it in the background. It does not fit a requirement that a statement
be erasable, that a replaced fact stop being served, that review decisions come
only from a person, or that several users share one vault.

## 12. Open Questions

- Whether the salience worker or the temporal worker lowers a superseded event
  enough to keep it out of the session-start block in practice. Nothing reads
  invalidations there; a model-inferred `superseded` class might.
- How the private dashboard presents the queues, and whether it is the path a
  hosted user takes in place of `recall(decide=...)`.
- How often the evidence gate rejects a correct relation because the model
  paraphrased its quote. The counter exists in the worker stats; no committed
  data reports it.
- Whether a provider-mode replay has been run, and with what result.

## Appendix: File Index

| Path | Lines | Role |
| --- | --- | --- |
| `afair/substrate/schema.py` | 1,363 | every table, trigger and migration |
| `afair/substrate/events.py`, `payload.py` | 226, 218 | event write, content hash |
| `afair/substrate/search.py` | 144 | FTS5, vector search, RRF |
| `afair/substrate/entities.py` | 1,346 | entity layer, merges, retractions, reviews |
| `afair/substrate/belief.py` | 266 | entrenchment, `TrustState` |
| `afair/substrate/corrections.py` | 605 | `decide_correction` |
| `afair/substrate/content_corrections.py` | 748 | operator correction, key-point suppression |
| `afair/substrate/conflict_resolutions.py` | 471 | conflict queue decisions |
| `afair/substrate/temporal.py` | 401 | temporal classes, upcoming |
| `afair/mcp/server.py` | 800 | tools, resource, routes, worker roster |
| `afair/mcp/handlers.py` | 2,322 | remember, recall, observe |
| `afair/mcp/descriptions.py` | 458 | server instructions, tool descriptions |
| `afair/mcp/schemas.py` | 1,231 | argument models and limits |
| `afair/mcp/auth.py`, `internal_auth.py` | 357, 84 | write scope, operator routes |
| `afair/mcp/corrections_route.py`, `correct_route.py` | 209, 292 | dashboard decide and correct |
| `afair/mcp/resources.py` | 382 | session-start payload |
| `afair/agents/extractor.py` | 917 | warm-path extraction and embedding |
| `afair/agents/entity_canonicalizer.py` | 1,553 | entities, edges, evidence gate, cascade |
| `afair/agents/edge_scorer.py` | 925 | edge confidence, expiry, noise sweep |
| `afair/agents/living_syntheses.py` | 1,150 | cited syntheses, steering |
| `afair/agents/conflict_resolver.py` | 727 | conflict flags and proposals |
| `afair/agents/invalidation.py` | 151 | invalidate events |
| `afair/agents/pruner.py` | 271 | queue, telemetry and failure pruning |
| `afair/eval/retrieval_quality.py` | 294 | retrieval gate |

Read in part or by signature only: `afair/agents/salience.py`,
`entity_audit.py`, `entity_dedup.py`, `embedding.py`, `temporal.py`,
`consolidator.py`, `afair/eval/memory_quality.py` and
`chronological_replay.py`, `afair/settings.py`, `afair/mcp/memory_mirror_route.py`.
Not read: the tuner, schema evolver, mode switcher, rollback monitor, binder,
import and export routes, OAuth, binary extractors and most of `scripts/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git diff --stat 11055da 9cbebc0aedab52d993db779e71f32021ff4f4c18` — one file, `uv.lock`, three lines each way; `git tag --points-at 11055da` prints `v0.1.33`.
- `git grep -n -i -E 'DELETE FROM|DROP TRIGGER|DROP TABLE|UPDATE [a-z_]+ SET' -- afair scripts` — 36 lines, on `events_fts`, `events_vec`, `extraction_jobs`, `export_jobs`, the OAuth tables, the queue tables and a migration copy, `provider_usage`, `api_tokens`, the telemetry triggers, failed extractor interpretations through the pruner's `_delete_ids`, and a seed table in `scripts/encrypt_existing_vault.py`. None names `events`, `entities`, `entity_edges`, `entity_merges`, `entity_retractions`, `edge_reviews`, `edge_invalidations` or `event_provenance`.
- `git grep -n -E 'TrustState\.|resolve_trust\(|auto_confirm\(' -- afair ':!afair/substrate/belief.py'` — two lines, the call at `afair/mcp/handlers.py:942-945`.
- `git grep -n -E 'write_entity_edge\(' -- afair scripts` — the definition and one call, in `entity_canonicalizer.py`; control `git grep -c -E 'valid_from' -- afair/substrate/entities.py` — 6.
- `git grep -n -i -E 'as_of|point_in_time|time.travel|valid_at|asof' -- afair scripts` — one line, a docstring in `afair/agents/invalidation.py`.
- `git grep -n -i -E 'tombstone|blocklist|denylist|never_again' -- afair` — no match; control `git grep -c -E "'invalidate'" -- afair/agents/invalidation.py` — 2.
- `git grep -n -E 'edge_reviews|latest_edge_review' -- afair/agents/entity_canonicalizer.py` — no match; control `git grep -c -E 'edge_reviews' -- afair/substrate/entities.py` — 4.
- `git grep -n -E 'read_key_point_reviews\(|read_live_suppressions_for_steering\(' -- afair scripts` — two definitions and two calls, one in `memory_mirror_route.py` and one in `living_syntheses.py`.
- `git grep -n -E 'review_key_point\(|correct_event\(' -- afair scripts` — two definitions and two calls, both in `afair/mcp/correct_route.py`.
- `git grep -n -i -E 'tenant|user_id|org_id|namespace|workspace_id' -- afair/substrate` — producer-namespace prose in two files and one OAuth index on `user_sub`; no column keys a read; control `git grep -c -E 'topic_signal' -- afair/mcp/handlers.py` — 1.
- `git grep -n -i 'invalidat' -- afair/mcp/resources.py afair/agents/salience.py afair/agents/temporal.py` — three lines, two cache comments in `resources.py` and a docstring in `salience.py`; none reads an invalidation.
- `git grep -n -i -E 'erase|erasure|purge' -- afair` — one comment in the canonicaliser and the export-artifact purge in `afair/mcp/export_job.py`; control `git grep -n -i 'erasure' -- AGENTS.md` — one line.
- `git grep -n -i -E 'longmemeval|locomo' -- . ':!uv.lock'` — no match; control `git grep -c -i -E 'hard-negative' -- afair/eval/retrieval_quality.py` — 5.
- `git ls-files | grep -i -E 'result|report'` — one file, `.github/ISSUE_TEMPLATE/bug_report.yml`; no committed replay or benchmark result.
- `git grep -n -i -E 'arxiv|doi\.org|@article|@inproceedings' -- . ':!uv.lock'` — other projects' papers in `VISION.md` and two ADRs; `CITATION.cff` cites the software.

## History

**2026-12-19** — [`9cbebc0aedab52d993db779e71f32021ff4f4c18`](https://github.com/afairai/afair/commit/9cbebc0aedab52d993db779e71f32021ff4f4c18) — first report, at a dependabot lockfile bump dated 6 December 2026, one commit after the v0.1.33 tag and identical to it outside `uv.lock`. Two marks: `audit_log`, `negative_eval`; `human_review`, `trust_state`, `tombstone`, `bitemporal` and `scope_enforced` are withheld, with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, one build-time execution point in `tests/conftest.py`, a committed `uv.lock`, and `AGENTS.md` and `CLAUDE.md` addressed to coding agents. Read only; nothing installed, built or run.
