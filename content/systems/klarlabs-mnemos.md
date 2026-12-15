---
title: "Mnemos (klarlabs)"
eyebrow: "Evidence-backed claims that a retracted source withdraws"
description: "A Go memory server that stores claims linked to evidence episodes, surfaces contradictions, and withdraws the claims a retracted source alone supported."
root: ../..
page_kind: system
source_name: "klarlabs-studio/mnemos"
source_url: https://github.com/klarlabs-studio/mnemos
archive_name: "klarlabs-studio--mnemos"
revision: bb82faa6c5a0668b8e9b6934b73c6993aed0bd1f
revision_url: https://github.com/klarlabs-studio/mnemos/commit/bb82faa6c5a0668b8e9b6934b73c6993aed0bd1f
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, copyright 2026 Felix Geelhaar; no rider. SECURITY.md asks for vulnerabilities by email, not public issues"
size: "157,270 lines of Go in 596 non-test files, sqlc-generated code included; 6,074 lines of Python in benchmarks/; 49 ADRs under docs/adr"
activity: "981 commits from 12 April to 9 December 2026, 873 by Felix Geelhaar; the pin is tagged v0.140.2"
tests: "615 Go test files, 99,893 lines and 2,479 func Test declarations by grep; the Postgres and MySQL integration suites need a live database. Not run for this report"
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "claims.status on every recall path | internal/domain/types.go:93-110, internal/query/admission.go:85-96, :235-238, internal/query/contextblock.go:222-230 | active, contested, resolved and deprecated are a stored column; recallPopulation drops deprecated before ranking on both the recall path and the Context Block, and hop expansion goes through the same gate. Writers: extraction and negative feedback set contested, memory_resolve_dissonance sets resolved and deprecated, forget, memory_deprecate, retraction and semantic-dedupe merges set deprecated. Limits: contested is recalled and only re-ordered, so the one withholding state is deprecated; the agent holds every verb that moves a claim in or out of it | internal/query/engine_test.go:1614 TestAnswerExcludesDeprecatedClaims"
  scope_enforced: "recall admission and Postgres tenancy | internal/query/admission.go:139-143, internal/domain/lesson.go:42-56, internal/store/postgres/schema.sql:702-727 | the per-claim context (service, env, team) is matched in Go against the caller's filter before ranking, on direct hits and hop expansion alike; on Postgres every memory table carries a tenant column and a FORCE ROW LEVEL SECURITY policy on the mnemos.tenant setting. Limits: the context filter applies only when a caller passes one and the recall hook passes none; SQLite, MySQL and local libSQL isolate tenants by physical namespace rather than a key | internal/query/hop_admission_test.go:140 TestHopExpansion_RespectsScopeVisibilityLifecycleAndTime"
  negative_eval: "recall of a corrected value, and of a retracted episode | internal/query/engine_test.go:1614-1648, internal/query/retracted_test.go:21-80 | a deprecated 'cache backend is Memcached' must not be recalled beside an active 'cache backend is Redis', which must be; an episode retracted as wrong must leave the current timeline while the live episode stays, and a read recorded before the retraction must still see it. Both fixtures hold the control the negative assertion is checked against | internal/query/engine_test.go:1614 TestAnswerExcludesDeprecatedClaims"
stack_storage: "sqlite, postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "An episode (one timestamped piece of a transcript, document, git commit or API write) and the claims extracted from it, each a short typed statement linked to the episodes that evidence it; lessons, playbooks, decisions and outcomes are derived records over claims"
  storage: "SQLite by default at ~/.local/share/mnemos/mnemos.db, Postgres with optional pgvector, MySQL, local or remote libSQL, or in-memory; claims carry trust inputs, valid time, scope, visibility, lifecycle and durability columns beside history and closed-interval side tables"
  retrieval: "Episodes ranked by BM25 (FTS5 or ts_rank_cd) and cosine over stored embeddings, fused by RRF with k=60; claims reached through evidence links, optionally widened over relationship edges by hop expansion; one admission function filters every candidate before ranking"
  write: "Claude Code hooks capture transcript chunks at Stop, PreCompact and SessionEnd; extraction is rule-based or by an LLM; a restatement of a live claim adds an evidence link instead of a row; 75 MCP tools, REST and gRPC write through a governed kernel"
  update_delete: "Status moves through active, contested, resolved and deprecated with a history row each; forget is deprecate; retract_episode deprecates claims left with no live evidence and unretract restores them; restore reopens a forgotten belief; delete-claim and delete-event hard-delete with their history"
  scoping: "Per-tenant database file or namespace, or Postgres row-level security; a global brain plus a per-repository overlay brain merged at recall; per-claim service, env and team context and a personal, team or org visibility tier filtered at admission; run-restricted tokens"
  integration: "Single Go binary: CLI, MCP over stdio or Streamable HTTP, REST and gRPC behind JWT, a Go library facade, and Claude Code hooks installed by mnemos init for recall before each prompt and capture after"
  background: "A daily detached sleep pass started from the SessionStart hook, and every 20h under mnemos serve: semantic dedupe, trust recompute, credit assignment from outcomes, salience, replay, forgetting by closing valid time or archiving, lesson and playbook synthesis"
  trust: "A stored trust score from confidence, corroboration and freshness gates recall only when a caller sets min_trust; deprecated claims never reach recall; contested ones are shown and demoted; retraction of an episode withdraws every claim it alone supported"
  strengths: "Retraction that withdraws the beliefs resting on a bad source and lists what it touched; recorded-as-of reads that rebuild the evidence a belief had; one admission gate shared by direct hits, hop expansion and the Context Block; a fail-closed AST guard against writes that skip the governed surface"
  risks: "A deprecated belief re-extracted later returns as a new active claim; the agent holds the resolve, deprecate, promote and lifecycle verbs; the full mutation record is off by default and a hard delete erases a claim's history; memory_escalate records nothing"
---

## 1. Executive Summary

Mnemos is a self-hosted memory server for coding agents and applications,
written in Go and shipped as one binary. It stores episodes, extracts short
claims from them, links each claim to the episodes that evidence it, and
answers recall from those claims. The notable part is what happens when a source
turns out wrong: retracting one episode withdraws every claim that rested on it
alone, rescores the rest, and the read path can still answer what the brain held
before the retraction. The weak part is the other direction. A belief the agent
deprecated comes back as a new active claim the next time extraction produces
its text, and the agent itself holds every verb that resolves, promotes or
retires a belief.

Two other projects in the atlas share the name: [mnemos](../mnemos/), a Go
document index over MCP, and [mnemos-mcp](../mnemos-mcp/), a Python store for
one agent's own memories. This repository is neither, under a different author
and module path (`go.klarlabs.de/mnemos`).

The codebase is unusually self-documenting about its own defects. Most
mechanisms carry a comment naming the bug that motivated them, with an issue or
ADR number, and many of those comments say which earlier version leaked. That
makes the code easy to audit and means the history of a filter is usually one
paragraph above it.

**Licence.** MIT, a single file with no rider, matching the module and the
README. SECURITY.md asks for vulnerability reports by email and not in public
issues. Its authentication table says HTTP reads are open by default, and its
threat model, above the table, says reads require a token by default.

## 2. Mental Model

**An episode is evidence; a claim is a belief derived from it.** An episode is
immutable once stored: a chunk of a Claude Code transcript, a git commit, a
document, or an API write, with a source timestamp (`domain.Episode`,
`internal/domain/types.go`). Extraction turns episodes into claims, by rules
when no model is configured and by an LLM when one is. Each claim keeps
`claim_evidence` links back to its episodes, and trust is computed from those
links, confidence and freshness.

**A claim already held absorbs its restatement.** Before writing, the pipeline
looks up live claims with the same normalised text, scope and audience, and
links the new evidence to the existing claim instead of adding a row, at most
one link per capture session or document (`internal/pipeline/known_claims.go:14-39`).
Repetition is not corroboration.

**Status is the belief state.** `active`, `contested`, `resolved` and
`deprecated` are a stored column (`internal/domain/types.go:93-110`).
Extraction marks two claims `contested` when they overlap on a subject and
differ in polarity or in a key value (`internal/extract/engine.go:440-489`), and
repeated negative feedback contests one (`internal/beliefops/feedback.go:102-104`).
`memory_resolve_dissonance` makes a winner `resolved` and a loser `deprecated`.
`forget`, `memory_deprecate`, retraction and semantic-dedupe merges deprecate.
`restore` reopens a deprecated belief to the status it held before.

**A belief stops being one in three ways, and only one is status.** Deprecated
claims are dropped before ranking on every recall path
(`internal/query/admission.go:85-96`). The sleep pass closes `valid_to` or sets
`archived_at` on stale, low-trust or refuted claims without touching status, and
admission drops those too unless the caller asks for history (`:182-203`).
Claims an LLM judged session-local are dropped at recall and kept in the store
(`:101-124`).

**Retraction runs backward from the source.** `retract_episode` records one
journal row per retraction and deprecates every claim left with no live
evidence; claims with other evidence lose the link and are rescored
(`internal/domain/retraction.go:73-120`). The report lists dependent episodes,
associations and decisions that cited a withdrawn belief, for review rather
than judgement. `unretract_episode` restores what the retraction took.

**A retired belief has no memory of being rejected.** A deprecated claim never
absorbs a restatement. When extraction produces the same text again, it
becomes a new active claim, linked `derived_from` the retired one
(`internal/pipeline/known_claims.go:24-31`, `:40-47`).

```mermaid
%% caption: How a Mnemos claim becomes a belief and stops being one; a deprecated claim's text, extracted again, becomes a new active claim
flowchart TD
  ep["Episode: transcript chunk,<br/>git commit or document"]
  ep --> ext["Claim extraction<br/>rules, or an LLM"]
  ext --> fold{"Live claim with the<br/>same text, scope<br/>and audience?"}
  fold -->|"yes"| link["Evidence link added<br/>once per origin"]
  fold -->|"no"| active["active<br/>valid_from: earliest<br/>evidence timestamp"]
  active -->|"contradiction found"| contested["contested<br/>recalled, demoted"]
  contested -->|"resolve: winner"| resolved["resolved"]
  contested -->|"resolve: loser"| dep
  active -->|"forget, deprecate,<br/>retraction, merge"| dep["deprecated"]
  dep -->|"same text<br/>extracted again"| relearn["new active claim<br/>derived_from the old"]
  dep -->|"restore"| active
  active -->|"sleep: low trust,<br/>refuted, superseded"| closed["valid_to closed<br/>or archived_at set"]
  closed ~~~ admit
  admit["Recall admission drops<br/>deprecated, session-local,<br/>closed and archived"]
```

## 3. Architecture

One Go module builds the `mnemos` binary (`cmd/mnemos`), a Go library facade
(`memory.go`, `memory_impl.go`), an HTTP client, and the servers. The binary is
a CLI, an MCP server over stdio or Streamable HTTP (`cmd/mnemos/mcp.go`), a REST
server and a gRPC server (`mnemos serve --grpc-port`), all reading one store
through the same query engine (`internal/query`).

Storage is pluggable behind repository ports (`internal/ports`). SQLite is the
default; Postgres (with an optional pgvector column), MySQL, local and remote
libSQL and an in-memory store are the others (`internal/store/*`). The SQLite
runtime schema is created in `internal/store/sqlite/db.go`;
`sql/sqlite/schema.sql` is the sqlc codegen reference and says it is never
applied to a live database (`sql/sqlite/schema.sql:84-95`).

Every durable write goes through an axi-go kernel. `internal/govwrite` and the
library's `governed_writes.go` register one action per write kind, each
auto-approved as `EffectWriteLocal`, each emitting an evidence record
(`internal/govwrite/govwrite.go:1-25`, `:50-53`). An AST test fails closed on
any repository method called from a delivery adapter that is not on a read-only
allow-list (`cmd/mnemos/no_bypass_test.go:14-27`).

Tenancy is per request under `serve --require-tenant`. Postgres isolates by row
with a `tenant` column and row-level security; SQLite, MySQL and local libSQL by
a namespace derived from the tenant id; remote libSQL and memory refuse
multi-tenant mode (`internal/store/tenancy.go:9-60`). Locally, a global brain and
a per-repository overlay brain are separate databases merged at recall
(`cmd/mnemos/hook.go:259-312`).

### Deployment and ergonomics

Nothing has to run besides the binary and a database file. `brew install`,
`go install` or Docker, then `mnemos init` wires the Claude Code hooks. No API
key is needed to store or recall: extraction and contradiction detection have
rule-based paths and recall falls back to BM25. An LLM or embedding provider
adds LLM extraction, embeddings and grounded answers. The store is SQLite and
inspectable with any SQLite client; `mnemos audit` exports episodes, beliefs,
evidence and associations as JSON (`cmd/mnemos/audit.go:13-27`). A hosted
deployment needs a JWT secret, TLS at the ingress and, for row-level tenancy,
Postgres.

## 4. Essential Implementation Paths

- **Capture.** `hookCapture` drains the transcript in 20 KiB chunks at
  SessionEnd; Stop and PreCompact capture incrementally
  (`cmd/mnemos/hook.go:662-690`). `process_text`, `remember_episode` and the
  REST `/v1/episodes` write episodes directly. `runGitContextIngest` turns
  commits into episodes timestamped with the committer date
  (`cmd/mnemos/gitcontext.go:286-291`).
- **Extraction and persistence.** `internal/pipeline` runs extraction, then
  `CollapseKnownClaims` folds restatements onto live claims
  (`internal/pipeline/known_claims.go:72-90`, `:180-207`), sets `valid_from`
  from the earliest evidence episode (`internal/pipeline/pipeline.go:197-229`),
  and persists through the governed writer.
- **Retrieval.** `Engine.AnswerWithOptions` ranks episodes by BM25 and cosine,
  fused by reciprocal rank (`internal/query/engine.go:75-79`, `:685-758`),
  takes their claims, optionally expands over relationship edges
  (`:1410-1462`), and passes every candidate through `admitClaims`
  (`internal/query/admission.go:85-216`).
- **Context injection.** `hookRecall` runs before each prompt with a 12-second
  budget, queries the global and repository brains, demotes contested and
  session-local claims, and emits the block (`cmd/mnemos/hook.go:259-312`,
  `:394-436`). `memory_context` builds the same block on request through
  `BuildContextBlock`, which shares `recallPopulation`
  (`internal/query/admission.go:230-238`).
- **Correction.** `forget`, `memory_deprecate`, `memory_resolve_dissonance`,
  `restore`, `retract_episode` and `unretract_episode` are MCP tools
  (`cmd/mnemos/mcp.go:680-735`); retraction is in
  `internal/govwrite/retract.go` and `internal/retraction`.
- **Hard delete.** `cascadeDeleteClaim` deprecates first, strips edges,
  embedding and entity links, then removes the claim with every history row
  (`internal/govwrite/lifecycle.go:205-258`,
  `internal/store/sqlite/claim_repository.go:821-869`).
- **Background.** The SessionStart hook calls `maybeSleep`, a daily detached
  consolidation (`cmd/mnemos/hook.go:535-538`); `Memory.Consolidate` is the
  pass (`memory_impl.go:1121`).

## 5. Memory Data Model

`claims` holds the belief and its trust inputs: `status`, `confidence`,
`trust_score` with the model version and instant it was computed at,
`valid_from` and `valid_to`, `last_verified` and `last_confirmed`,
`half_life_days`, scope context (`scope_service`, `scope_env`, `scope_team`),
`visibility`, `lifecycle`, `durability`, `text_key` for the restatement check,
`merged_into` for dedupe redirects, and `archived_at`
(`internal/store/sqlite/db.go:96-157`). Test-result claims carry their own
pass and fail counts.

History is split by field rather than kept in one log. `claim_versions` takes a
numbered snapshot of text, confidence and status on every upsert;
`claim_status_history` a from/to row with reason and actor;
`claim_validity_history` every change to `valid_to` or `archived_at`;
`claim_credit_history` and `claim_trust_input_history` the trust inputs; and
`closed_claim_evidence` and `closed_relationships` the links that retraction
and merges ended (`internal/store/sqlite/db.go:219-320`, `:389-405`). Postgres
has every one of these except `claim_versions`
(`internal/store/postgres/claim_repository.go:362-366`).

`cognitive_journal` is an append-only table of what the learning mechanisms
did: consolidation passes, per-belief trust moves, health snapshots, and one
row per retraction and un-retraction (`internal/domain/journal.go:9-21`,
`internal/domain/retraction.go:10-33`).

`event_dependencies` records that one episode cites or copies another. Removing
a dependency by hand sets `removed_at` and leaves the row, and the detector's
`INSERT OR IGNORE` on the pair's key cannot re-add it
(`internal/store/sqlite/event_dependency_repository.go:38-45`, `:122-125`).
Revivals move the closed interval to `event_dependency_history`.

## 6. Retrieval Mechanics

Recall starts from episodes, not claims. BM25 over FTS5 (or `ts_rank_cd` on
Postgres) and cosine over stored embeddings each rank episodes, and RRF with
k=60 fuses the two lists without normalising their scales
(`internal/query/engine.go:670-758`). Without embeddings, BM25 alone ranks.
Claims linked to the top episodes become candidates; `hops` widens them over
`supports` and other relationship edges.

Every candidate passes one admission function, whichever way it arrived
(`internal/query/admission.go:10-26`), in this order (`:85-216`):

- drop deprecated and session-local claims, then rescore credibility;
- keep only an entity's claims, if asked;
- match the scope context, then apply the visibility tier;
- match lifecycle, if asked, and drop claims below `min_trust`, if set;
- drop claims whose valid time is closed or that were archived, unless history
  is requested or an `at` instant is given;
- drop claims recorded after `recorded_as_of`, if set.

The comment above the function records that hop results once bypassed every
one of these filters.

When a recall is insufficient, a corrective pass rescans the corpus if the
caller's deadline leaves room (`internal/query/engine.go:600-660`). Write-backs
on recall, Hebbian strengthening, reconsolidation and inhibition of losers are
options a caller turns on; the recall hook passes none
(`cmd/mnemos/hook.go:315-334`).

The hook's output is ordered, not filtered, by status: contested and
session-local claims move below the rest (`cmd/mnemos/hook.go:394-436`). With
`consumer=agent`, the engine resolves a contradiction by trust and drops the
loser from the returned set without writing anything
(`internal/query/engine.go:1022`).

## 7. Write Mechanics

The hook writes happen after the turn. Capture runs at Stop, PreCompact and
SessionEnd, so recall in the next prompt sees what the previous capture
finished extracting; an LLM extraction of a 20 KiB chunk is the lag. Recall
itself blocks the prompt for up to 12 seconds and fails open.

Writes append. A restatement adds an evidence link to the live claim; a new
belief adds a row; a status change rewrites the column and appends history.
Semantic dedupe in the sleep pass folds a near-duplicate into a winner and
leaves the loser as a deprecated redirect with its evidence links closed, not
deleted (`internal/pipeline/semantic_dedupe.go:349-450`,
`internal/store/sqlite/claim_repository.go:779-809`).

The sleep pass rewrites trust for the whole store on each run: recompute,
credit assignment from resolved expectations, salience, replay selection,
forgetting below a trust floor, forgetting refuted beliefs, and lesson and
playbook synthesis (`memory_impl.go:1121-1260`). Locally a SessionStart hook
starts it detached when 20 hours have passed since the last run, and
`mnemos serve` runs it every 20 hours by default
(`cmd/mnemos/sleep_schedule.go:29-32`, `cmd/mnemos/serve_sleep.go:70-81`). Its cost scales with the store.

Agent-generated facts are not separated from observed ones at write time.
`remember_belief` writes a claim the agent states, `process_text` extracts from
text the agent supplies, and `recall_exposures` records which beliefs the hook
showed to which session so a later capture repeating them can be told apart;
its own schema comment says nothing reads the rows into trust yet
(`sql/sqlite/schema.sql:333-338`).

## 8. Agent Integration

`mnemos mcp` registers 75 tools (`cmd/mnemos/mcp.go`, `mcp_*.go`). Reads
include `query_knowledge`, `recall`, `recall_at_time`, `search_passages`,
`memory_context`, `belief_history` and `belief_provenance`. Writes include
`remember`, `remember_belief`, `process_text`, `forget`, `memory_deprecate`,
`memory_resolve_dissonance`, `memory_promote`, `set_belief_lifecycle`,
`restore`, `retract_episode` and `unretract_episode`. The model holds every
correction verb.

For Claude Code, `mnemos init` installs hooks: recall on UserPromptSubmit, a
brief and the daily sleep on SessionStart, capture on Stop, PreCompact and
SessionEnd (`cmd/mnemos/hooks_install.go`, `cmd/mnemos/hook.go`). The agent
calls nothing for the default loop. Other agents use MCP, REST or gRPC, and the
README's five-line Python example uses REST with a bearer token.

`memory_escalate` is described as recording an escalation verdict so the audit
trail captures who escalated and why (`cmd/mnemos/mcp.go:694-699`). The handler
returns a verdict struct and writes nothing (`cmd/mnemos/mcp.go:2081-2098`,
`internal/query/engine.go:2769-2795`).

## 9. Reliability, Safety, and Trust

**Trust state.** `claims.status` carries the mark: `deprecated` is withheld from
recall and from the Context Block, and the gate is shared by direct hits and
hop expansion (`internal/query/admission.go:85-96`, `:235-238`;
`internal/query/contextblock.go:222-230`). `contested` is the epistemic state
the project chose not to withhold: the comment says hiding it would silently
pick a side (`internal/query/admission.go:92-96`). `lifecycle`
(`candidate`, `promoted`, `superseded`) filters only when a caller names a value,
and its own comment says mnemos enforces no transitions
(`internal/domain/types.go:112-123`).

**Human review is withheld.** The lifecycle comment calls `promoted` a value a
human sets, and the agent sets it through `set_belief_lifecycle`
(`cmd/mnemos/mcp_beliefops.go:75-80`). `memory_resolve_dissonance` lets the
agent pick a contradiction's winner (`cmd/mnemos/mcp.go:687-692`). The kernel's
approval gate engages only for `EffectWriteExternal`, and the test exercising it
says Mnemos has no such tool (`cmd/mnemos/axi_approval_test.go:14-21`). No
state waits for an actor the agent cannot be.

**Tombstone is withheld.** The store has a value-keyed tombstone, on the wrong
object. A removed source dependency stays as a row keyed on the episode pair, so
detection cannot re-add it (`sql/sqlite/schema.sql:286-292`), and a test pins
that re-detection does not resurrect it
(`internal/pipeline/late_citation_tombstone_test.go:13-19`). A deprecated claim
has nothing equivalent: the restatement lookup reads live claims only, and
a retired belief's text comes back as a new active claim
(`internal/pipeline/known_claims.go:24-31`). Forgetting a belief therefore lasts
until the next capture extracts it.

**Audit is withheld: three records, none complete.** `claim_versions` snapshots
text, confidence, status and writer on every SQLite upsert, and
`claim_status_history` takes a from/to row with reason and actor on every
status change (`internal/store/sqlite/claim_repository.go:164-186`,
`internal/store/sqlite/db.go:389-405`). Neither sees `SetLifecycle`, which
updates the row in place (`internal/store/sqlite/claim_repository.go:436-446`).
Postgres has no `claim_versions` table
(`internal/store/postgres/claim_repository.go:362-366`). `DeleteCascade` removes
the claim's version, status, validity, credit and trust history in the same
transaction as the row and leaves no receipt in the store (`:828-869`).

The kernel's JSONL evidence chain covers every governed write, deletes and
lifecycle changes included, appended `O_APPEND` and outside the tables a delete
clears (`internal/kernel/audit_open_unix.go:18-20`). It is off unless
`MNEMOS_AXI_EVIDENCE_LOG` or an operator path is set
(`internal/kernel/evidence_sink.go:15-19`, `:52-83`), so the default store keeps
no record a lifecycle change or a hard delete happened.

**Bitemporal is withheld: on the main write paths valid time is the ingest
clock.** A claim's `valid_from` is its earliest evidence episode's timestamp
(`internal/pipeline/pipeline.go:197-229`). For text, which is what the capture
hook and `process_text` send, that timestamp is the input's `CreatedAt`, set
from the clock at ingest (`internal/parser/normalizer.go:177`,
`internal/ingest/input_service.go:83`). The transcript time the hook passes as
`At` only anchors relative dates in the claim text (`cmd/mnemos/mcp.go:92-96`,
`cmd/mnemos/hook.go:775`). MCP `remember` stamps the episode and `valid_from`
with `now` and offers no valid-from field (`cmd/mnemos/mcp.go:2209-2215`,
`:2330-2352`).

A writer-supplied valid time reaches the store on secondary paths: git ingest
uses the commit date (`cmd/mnemos/gitcontext.go:290`), REST `/v1/episodes`
parses the caller's `timestamp` (`cmd/mnemos/serve.go:1526-1545`), and the
library's claim route takes `valid_from` (`http/handler.go:140-156`). Recall
filters valid time with `at` and record time with `recorded_as_of`
independently (`internal/query/admission.go:182-213`), and the closed-link
tables let a recorded-as-of read rebuild the evidence a claim had. The record
axis is real; the valid axis, for what the agent captures, repeats it.

**Scope.** The per-claim context filter runs in Go after rows return; the
schema says no SQL statement filters `claims.scope_service`
(`sql/sqlite/schema.sql:84-87`). On Postgres the tenant boundary is row-level
security on every memory table, failing closed when the connection has no
tenant (`internal/store/postgres/schema.sql:694-727`). The global and repository
brains are separate files.

**Provenance and injection.** Every claim traces to episodes and every episode
to a source input, so a poisoned source can be retracted and its beliefs
withdrawn. `internal/extract` and `internal/pipeline` hold no screen for
instruction-like text before extraction, and the agent can write claims
directly.

## 10. Tests, Evals, and Benchmarks

The test suite is large and often written against a named regression. The
negative cases that matter here have positive controls in the same fixture:
`TestAnswerExcludesDeprecatedClaims` asserts a deprecated "cache backend is
Memcached" is not recalled and the active "Redis" claim is
(`internal/query/engine_test.go:1614-1648`); `TestRecall_SkipsRetractedEpisodes`
asserts a retracted episode leaves the timeline while the live one stays, and
that a read recorded before the retraction still sees it
(`internal/query/retracted_test.go:21-80`). The hop-admission table asserts that
scope, visibility, lifecycle, valid time and record time each exclude a
neighbour while the seed survives (`internal/query/hop_admission_test.go:140-207`).

Store parity tests run the same assertions against each backend
(`internal/store/*_parity_test.go`), and the live Postgres and MySQL ones need a
database. `cmd/mnemos/no_bypass_test.go` and `internal/sourceguard` read the
source's AST to fail on drift between hand-kept lists and code.

`benchmarks/` is a Python harness with adapters for Mnemos, Mem0, Zep, Letta
and Cognee and suites for contradiction detection, LoCoMo, LongMemEval and a
real-trace recall seed. `benchmarks/RESULTS.md` records one head-to-head against
Cognee on local Ollama models, dated 1 December 2026, on in-tree seed fixtures
of five and three cases. Those sizes measure that the adapters run, not recall
quality. No paper accompanies the project; `docs/notes` cites papers as research
inputs. I ran none of it.

The suite pins relearning as intended:
`TestPersistArtifacts_RelearnedBeliefIsLinkedToTheRetiredClaim` asserts a
deprecated belief's text, captured again, comes back as a new claim linked
`derived_from` the old one (`internal/pipeline/known_claims_test.go:330-345`).
No committed case asserts what a person would want after `forget`: that the
sentence, captured again, stays out of recall.

## 11. For Your Own Build

### Steal

- **Retract the source, not the belief.** Withdraw an episode, deprecate every
  claim it alone supported, rescore the rest, and return the list of decisions
  that cited what was withdrawn.
- **Put every admission filter in one function** and route every entry into the
  answer set through it, hop expansion included.
- **Take valid time from the evidence.** The earliest source timestamp is a
  defensible `valid_from`, but only if the episode carries the source's time;
  a transcript line's timestamp is the one to keep.
- **Close links instead of deleting them,** with `closed_at` and a reason, so a
  read as of an earlier instant can rebuild the evidence a belief had.
- **Fail a test on any repository mutator not on a read-only allow-list,** so a
  new writer cannot skip the governed path silently.

### Avoid

- **Keying the restatement check on live claims only.** A retired belief's text
  becomes a new active claim; keep a value-keyed rejection the extractor
  consults.
- **Giving the agent the verbs that settle disagreement.** Resolve and promote
  are review decisions; put them where the producer cannot reach.
- **A complete audit behind an opt-in flag and a partial one by default.**
  Readers of the default store cannot tell a lifecycle change or a hard delete
  ever happened.
- **Stamping an episode with the ingest clock when the source has its own
  time.** Valid time then repeats record time on the path most writes take.
- **A tool description promising a record the handler does not write.**

### Fit

This suits a team that runs coding agents against shared repositories and wants
to correct what memory believes by fixing its sources: retract the bad
document, see what moved, read the brain as of an earlier date. It assumes an operator
who will read ADRs and tune a sleep pass whose cost grows with the store. It
does not suit anyone who needs a person to approve what the agent believes, or
who needs "forget this" to survive the next capture of the same sentence.

## 12. Open Questions

- Relearning a retired belief is intended (#393). Would a forget by a person,
  as distinct from a merge or a sweep, warrant a value-keyed refusal the
  restatement lookup consults?
- Should `memory_escalate` persist the verdict its description promises, and
  should an escalated claim wait anywhere?
- Will the evidence chain become the default, or move into the store, so a hard
  delete leaves a receipt?
- Does any read path use `recall_exposures` in trust yet, or only diagnostics?
- Is `claim_versions` intended for Postgres?

## Appendix: File Index

- **Storage and schema:** `internal/store/sqlite/db.go`,
  `internal/store/sqlite/claim_repository.go`,
  `internal/store/sqlite/validity_history.go`,
  `internal/store/sqlite/event_dependency_repository.go`,
  `internal/store/postgres/schema.sql`, `internal/store/tenancy.go`,
  `sql/sqlite/schema.sql`.
- **Domain:** `internal/domain/types.go`, `internal/domain/retraction.go`,
  `internal/domain/journal.go`, `internal/domain/lesson.go`.
- **Write path:** `internal/pipeline/pipeline.go`,
  `internal/pipeline/known_claims.go`, `internal/pipeline/semantic_dedupe.go`,
  `internal/extract/engine.go`, `internal/govwrite/*.go`,
  `governed_executors.go`, `internal/kernel/*.go`.
- **Retrieval and context:** `internal/query/engine.go`,
  `internal/query/admission.go`, `internal/query/contextblock.go`,
  `internal/query/retracted.go`.
- **Background:** `memory_impl.go` (`Consolidate`),
  `cmd/mnemos/serve_sleep.go`, `internal/consolidate`.
- **Agent surfaces:** `cmd/mnemos/mcp.go`, `cmd/mnemos/mcp_beliefops.go`,
  `cmd/mnemos/hook.go`, `cmd/mnemos/gitcontext.go`, `http/handler.go`.
- **Tests and evals:** `internal/query/engine_test.go`,
  `internal/query/retracted_test.go`, `internal/query/hop_admission_test.go`,
  `cmd/mnemos/no_bypass_test.go`, `cmd/mnemos/axi_approval_test.go`,
  `benchmarks/RESULTS.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -i 'tombstone' -- '*.go' ':!*_test.go'` — the dependency-removal tombstone (`internal/domain/dependency.go`, `internal/govwrite/dependency_edit.go`) and the delete cascade's deprecate-first step (`internal/govwrite/lifecycle.go:147-192`); nothing keyed on claim text.
- `git grep -n -E 'INSERT INTO claim_(status_history|versions)' -- internal ':!*_test.go'` — `internal/store/sqlite/claim_repository.go:169`, `:183`, `internal/store/sqlite/claim_versions_repository.go:42`, `internal/store/mysql/claim_repository.go:135`; Postgres writes status history through a qualified name at `internal/store/postgres/claim_repository.go:140`. `SetLifecycle` is not among the writers.
- `git grep -c 'claim_versions' -- internal/store/postgres` — one hit, the comment saying Postgres has no such table.
- `git grep -n 'EffectWriteExternal' -- ':!*_test.go'` — `CHANGELOG.md` and `Roadmap.md` only; no action declares it.
- `git grep -n -E 'Escalat' -- internal/store ':!*_test.go'` — no match; control `git grep -n -E 'Escalat' -- internal/query` matches `engine.go:2769`.
- `git grep -n -E 'evidence_log|EvidenceLog|MNEMOS_AXI_EVIDENCE_LOG' -- ':!*_test.go' ':!CHANGELOG.md'` — configuration, options and docs; every `kernel.Build` caller passes `""` or an operator path, and `newEvidenceSink` returns nil when both are empty.
- `git grep -n -i -E 'prompt.injection|injection|instruction-like|sanitiz' -- internal/extract internal/pipeline internal/ingest cmd/mnemos/hook.go ':!*_test.go'` — hook comments about context injection and `sanitizeLLMJSON`, which strips model output formatting; no screen on episode text.
- `git grep -n -i -E 'relearn|#393|learned again' -- '*_test.go'` — restore tests (`internal/beliefops/restore_test.go`, `cmd/mnemos/mcp_memory_tools_test.go:157`) and `internal/pipeline/known_claims_test.go:292-345`, which asserts the relearned claim is written; no case recalls after a relearn.
- `git grep -l -i -E 'arxiv|bibtex|@article|doi\.org' -- README.md docs` — `docs/notes/RESEARCH-brain-enhancements.md` only; `git ls-files | grep -i citation` lists two pipeline test files and no CITATION file.
- `git grep -n -E 'ValidFrom *=[^=]|ValidFrom:' -- ':!*_test.go' ':!benchmarks'` — `cmd/mnemos/mcp.go:2352` and `cmd/mnemos/floatback.go:339` set `now`; `internal/pipeline/pipeline.go:224` the earliest evidence timestamp; `http/handler.go:154`, `governed_executors.go:264`, `info.go:115` and `cmd/mnemos/mcp_beliefops.go:269` a caller's value; the rest are reads, DTOs, a copy in `internal/govwrite/revise.go:174` and benchmark corpora.
- `git ls-files | grep -c -E '_test\.go$'` — 615. `git ls-files | grep -c -E '^bench'` — 48.

## History

**2026-12-15** — [`bb82faa6c5a0668b8e9b6934b73c6993aed0bd1f`](https://github.com/klarlabs-studio/mnemos/commit/bb82faa6c5a0668b8e9b6934b73c6993aed0bd1f) — first report, at bb82faa (*fix(cli): make missing evidence actionable*, #606, tagged v0.140.2, dated 9 December 2026). Three marks: `trust_state`, `scope_enforced` and `negative_eval`; `tombstone`, `human_review`, `audit_log` and `bitemporal` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: a Makefile, AGENTS.md and CLAUDE.md, and three unpinned dependency surfaces, with nothing executed. Read only; nothing installed, built or run.
