---
title: "Mímir (sandro1123)"
eyebrow: "An event-sourced SQLite memory service for a fleet of named agents, where every fact carries an owner, grants and a status, and most writes wait as candidates"
description: "A self-hosted Python memory service for several named agents: one event-sourced SQLite store, outbox-fed FTS, graph and Chroma projections, and an LLM-triaged candidate queue."
root: ../..
page_kind: system
source_name: "sandro1123/mimir-memory"
source_url: https://github.com/sandro1123/mimir-memory
archive_name: "sandro1123--mimir-memory"
revision: 7ec2f4727d4dfbfa85e96bdb22b45af5c1f322b0
revision_url: https://github.com/sandro1123/mimir-memory/commit/7ec2f4727d4dfbfa85e96bdb22b45af5c1f322b0
analyzed_at: 2026-12-19
licence: "MIT in LICENSE, agreeing with pyproject.toml; no NOTICE file and no rider; SECURITY.md asks for private reports"
size: "28,133 lines of Python in 82 files under mimir_v8, 28,423 lines of tests in 173 files, and about 9,100 lines across the dashboard, adapters, Hermes plugin and scripts"
activity: "388 commits from 18 August to 2 December 2026, 377 by sandro1123 and 11 under three other names; version 1.10.0, marked unreleased in the changelog, schema version 21"
tests: "1,480 test functions in 173 files; CI runs pytest on Python 3.11 and 3.12 with ruff, bandit and pip-audit; one live evaluation file is skipped unless MIMIR_LIVE_EVAL=1"
capabilities: "trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "fact lifecycle status on query hydration | mimir_v8/query.py:477-489 | facts.status is active, disputed, archived, superseded, retracted or tombstoned; search keeps only active unless include_superseded adds superseded and retracted; conflict resolution writes disputed, supersession writes superseded or retracted, the decay worker writes archived | tests/test_p44_supersede.py:242-252"
  bitemporal: "fact valid time beside record time | mimir_v8/store.py:195-198 | valid_from and valid_to are caller-supplied on POST and PATCH /v8/facts and kept apart from recorded_at and updated_at; every snapshot in the immutable fact_versions table carries them; reads halve the weight of a fact past valid_to and flag one whose valid_from is in the future | tests/test_v12_insight.py:126-139"
  scope_enforced: "owner and resource_grants checked per fact at read hydration | mimir_v8/store.py:2302-2373 | can_access combines owner and alias match, an isolated-tenant wall, a read-only team share, a technical-domain share and allow or deny grants with deny winning; query, get, recent and the session bootstrap call can_read per fact | tests/test_p15b_cross_agent_sharing.py:36-58"
  audit_log: "memory_events and fact_versions guarded by SQLite triggers | mimir_v8/store.py:888-906 | create, update, tombstone, supersede, restore, dispute and decay each insert a memory_events row; versioned changes add a fact_versions snapshot with the previous version's hash; BEFORE UPDATE and BEFORE DELETE triggers abort any change to either table | tests/test_lineage_hash_chain.py:120-129"
  negative_eval: "superseded fact absent from default search beside its successor | tests/test_p44_supersede.py:242-252 | the test writes two facts, supersedes one, and asserts the successor is in the results and the old fact is not; a second test asserts the same through POST /v8/query and that include_superseded returns it with status superseded | same; tests/test_p44_supersede.py:340-358"
stack_storage: "sqlite, chroma"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "One canonical fact with content, summary, domain, fact type, owner principal, visibility, sensitivity, egress policy, status, a human review label, confidence, valid time and a decay tier; candidates wait in a separate table until committed"
  storage: "One SQLite canonical.db holding facts, versions, events, grants, audit, outbox, candidates and tombstone snapshots; FTS5 trigram, graph and core-memory projections in their own SQLite files; Chroma with bge-m3 embeddings under cosine distance"
  retrieval: "Reciprocal rank fusion with k 60 over vector, FTS and graph-neighbour lanes, plus an anchor lane for iron rules and preferences and a layer sweep by fact type; status and ACL are checked per fact at hydration; confidence, freshness and decay scale the fused score"
  write: "Agent writes, hook captures and corrections become candidates that an LLM triage routes to auto-reject, provisional or human_review; a reviewer approves and commits; POST /v8/facts and the MCP write tool create an active fact directly"
  update_delete: "PATCH edits a fact in place with a new version; supersede marks the old fact superseded or retracted; tombstone sets a status and snapshots the row for restore; no path deletes fact text"
  scoping: "Owner principal on every fact, resolved from a bearer token, with aliases, one isolated tenant, a read-only team share, a technical-domain share and per-fact allow or deny grants; project_id is stored and filters nothing"
  integration: "FastAPI REST service, a stdio MCP server, a Hermes memory-provider plugin with five tools and per-turn prefetch, a Claude Code hook, a pi adapter and a dashboard"
  background: "Outbox-driven projector loop every 0.25 seconds; worker subcommands for LLM extraction, governance triage, fast-track commit, decay archive, trust update, conflict detection and review requeue, scheduled outside the repository"
  trust: "Six fact statuses filtered at read; a separate human_status label that no agent read path consults; LLM governance after deterministic noise and sensitivity rules; a token-overlap conflict detector whose conflicts a manager resolves"
  strengths: "An event ledger and version chain the database refuses to rewrite; ACL applied per fact on the query, get, recent and bootstrap reads, with deny grants and an isolated tenant; a status filter with a non-vacuous test; supersession committed in one transaction with the new fact"
  risks: "Agents hold approve and commit tools and a direct write path past the queue; tombstone restore skips the version row and the projection outbox; forgotten text stays in three tables; the anchor and layer budgets are filled across principals before the ACL"
---

## 1. Executive Summary

Mímir is a self-hosted memory service for a small fleet of named agents that
share one operator. A FastAPI process owns one SQLite `canonical.db`. Every
fact change appends an event, and versioned changes add an immutable snapshot.
An outbox written in the same transaction drives an FTS5 trigram index, a graph
file and a Chroma collection (`mimir_v8/runtime.py:216-219`,
`mimir_v8/store.py:2134-2191`). Reads fuse those lanes, then hydrate each
candidate from the canonical row, where status and access are decided
(`mimir_v8/query.py:470-513`). Agents reach it over REST, an MCP server, a
Hermes plugin and a Claude Code hook.

Three mechanisms are worth studying. The event and version tables carry SQLite
triggers that abort any update or delete (`mimir_v8/store.py:888-906`). Access
is a function of owner, alias, an isolated tenant, a team share and per-fact
grants with deny winning. It runs per fact on the query, get, recent,
timeline, awareness and bootstrap paths (`mimir_v8/store.py:2302-2373`). A supersession can run on the caller's
connection, so the API commits it with the new fact in one transaction
(`mimir_v8/store.py:1928-1947`).

The candidate queue is the weak point. The MCP server hands an agent
`mimir_review_candidate` and `mimir_commit_candidate`, and `mimir_write`
creates an active fact with no candidate at all (`mimir_v8/mcp.py:103-104`,
`:187-201`). Restoring a tombstone writes an event and no version or outbox row
(`mimir_v8/store.py:1702-1720`). No path removes forgotten text.

## 2. Mental Model

Think of a ledger with an index beside it. A **fact** is one row in `facts`:
content, summary, domain, fact type, an owner principal, a visibility, a
sensitivity, an egress policy, a status, a `human_status` label, a confidence
and an optional valid-time window (`mimir_v8/store.py:179-210`). The row is the
current state. The history is in `memory_events`, one row per change, and in
`fact_versions`, one canonical-JSON snapshot per version carrying the previous
snapshot's hash (`mimir_v8/store.py:212-241`).

A **candidate** is a proposed fact in `candidate_facts`. It starts as
`review_required`, and governance or a reviewer moves it to `provisional`,
`human_review`, `approved`, `rejected` or `committed`
(`mimir_v8/store.py:417-443`). A committed candidate becomes a fact whose
`human_status` is `confirmed` when the reviewer is not a `service:` principal
(`mimir_v8/candidates.py:449-450`).

A **principal** is a bearer-token identity such as `mentor`, `thor` or
`jarvis`. Each fact gets default **grants** at creation: owner read and write,
admin manage, and authenticated read when visibility is `all`
(`mimir_v8/store.py:1428-1442`).

```mermaid
%% caption: Writes enter as candidates or direct facts, each change lands as an event, a version and outbox rows, and reads hydrate every hit through status and ACL
flowchart TD
  agent["Agent: MCP, Hermes,<br/>hook or REST"]
  agent -->|"remember, correct,<br/>session end"| cand["candidate_facts:<br/>review_required"]
  agent -->|"mimir_write or<br/>POST /v8/facts"| create["create_fact"]
  cand --> gov{"governance:<br/>rules, then LLM"}
  gov -->|"noise"| rej["auto_rejected"]
  gov -->|"low risk"| prov["provisional"]
  gov -->|"high risk or<br/>LLM down"| hr["human_review"]
  prov --> review["review_candidate:<br/>review scope and<br/>owner or alias"]
  hr --> review
  review --> commit["commit_approved"]
  commit --> create
  create --> tx["one transaction"]
  tx --> fact["facts row"]
  tx --> ev["memory_events:<br/>no UPDATE, no DELETE"]
  tx --> ver["fact_versions:<br/>hash-linked snapshot"]
  tx --> ob["outbox row<br/>per projector"]
  ob --> proj["FTS5 trigram,<br/>graph, Chroma"]
  query["POST /v8/query"] --> lanes["RRF over vector,<br/>FTS, graph, anchor,<br/>layer sweep"]
  proj --> lanes
  lanes --> hyd{"hydrate: status<br/>active, then<br/>can_read"}
  fact --> hyd
  hyd --> out["results with an<br/>untrusted-data wrap"]
```

## 3. Architecture

`build_runtime` opens four SQLite files and a Chroma directory under one data
root: `canonical.db`, `fts.db`, `graph.db` and `core_memory.db`, with
`BAAI/bge-m3` as the default embedding model (`mimir_v8/runtime.py:197-219`).
The Chroma collection uses cosine distance (`mimir_v8/runtime.py:138-142`).
`ProjectorSupervisor` polls the outbox every 0.25 seconds when idle
(`mimir_v8/runtime.py:62`, `:112-121`).

**Canonical store.** `CanonicalStore` in `mimir_v8/store.py` owns the schema
and every fact mutation. A fact write inserts the fact, an event, version 1
with an empty previous hash, grants, an audit row and one outbox row per
projector (`mimir_v8/store.py:1290-1415`). Later versioned changes go through
`_insert_version_and_side_effects`, which writes the version, the audit row and
the outbox rows together (`mimir_v8/store.py:2134-2191`).

**Projectors.** The FTS projector deletes the fact's row and re-inserts it only
when the status is `active` (`mimir_v8/projector.py:140-150`). The vector
projector deletes the Chroma entry of any non-active fact
(`mimir_v8/vector_projector.py:40-44`). The graph projector keeps nodes and
edges for active facts only (`mimir_v8/graph_projector.py:92-120`).

**API.** `mimir_v8/api.py` is a FastAPI app with a bearer-token dependency per
route, `scoped(...)`. The `X-Mimir-Agent` middleware only registers agent names
and grants nothing (`mimir_v8/api.py:647-660`).

**Workers.** `mimir_v8/worker.py` is a CLI with subcommands for extraction,
governance, fast-track commit, decay scan, trust update, review requeue and
conflict detection (`mimir_v8/worker.py:50-150`). The architecture document
describes timers for them; the two committed under `scripts/systemd` run
capture jobs.

### Deployment and ergonomics

`scripts/init.sh` mints agent tokens with `read` and `write` and an admin token
with every scope (`scripts/init.sh:72`, `:77`). `mint_principal` defaults to
the same two scopes (`mimir_v8/auth.py:134`). The dashboard under `dashboard/`
is a separate FastAPI backend and was read only where it touches review.

`docs/ops/ROLES.md` is the production roster. It gives `mentor` and `thor` the
`review` scope beside `write` (`docs/ops/ROLES.md:13-14`). That is a document,
not code, and section 9 returns to it.

## 4. Essential Implementation Paths

**Remember.** `POST /v8/learning/remember` requires `write` and the right to act
as the owner, then creates a candidate (`mimir_v8/api.py:1701-1707`,
`mimir_v8/learning.py:289-302`). `create_candidate_in_transaction` checks
idempotency and applies a lineage rule: a candidate that supersedes a fact
inherits that fact's stricter visibility, sensitivity and egress values. It
stores a duplicate hint that fails open and inserts the row as
`review_required` (`mimir_v8/candidates.py:126-314`).

**Govern.** `run_governance_once` takes up to 50 `review_required` candidates,
oldest first (`mimir_v8/governance.py:291-294`). `assess_candidate` applies
deterministic noise and sensitivity rules, then an LLM, then an echo guard on
the model's reasoning (`mimir_v8/governance.py:225-269`). `make_decision` maps
the result to `auto_reject`, `human_review`, or `provisional` for low risk at
confidence 0.7 or above (`mimir_v8/governance.py:275-288`). The status is set
by a direct UPDATE with no memory event (`mimir_v8/governance.py:360`, `:364`).

**Review and commit.** `review_candidate` accepts `approve`, `reject` or
`needs_more_evidence` on a candidate in one of four open statuses, consults the
duplicate gate, and writes an event and a `review_actions` row
(`mimir_v8/candidates.py:316-428`). `commit_approved` creates the fact and, for
a correction, two `relations` rows stamped with the commit time
(`mimir_v8/candidates.py:430-516`). `fast_track_commit_all` commits provisional
candidates only when `MIMIR_GOVERNANCE_AUTO_APPROVE=1`
(`mimir_v8/governance.py:72`, `:377-378`).

**Direct write.** `POST /v8/facts` requires `write`, refuses a non-admin who
asks for `human_status="confirmed"`, and creates an active fact
(`mimir_v8/api.py:1489-1498`). With `supersedes`, the API runs the flips inside
the same transaction as the insert (`mimir_v8/api.py:1538`).

**Forget.** `POST /v8/learning/forget` requires `delete` and calls
`tombstone_fact` (`mimir_v8/api.py:1709-1715`, `mimir_v8/learning.py:304-311`).
`tombstone_fact` snapshots the row into `tombstone_snapshots` with a 30-day
`expires_at`, sets the status and writes a version
(`mimir_v8/store.py:1783-1823`).

**Query.** `POST /v8/query` builds a `QueryRequest` and calls
`QueryKernel.search` (`mimir_v8/api.py:1334`, `mimir_v8/query.py:344`).

## 5. Memory Data Model

The `facts` table is `STRICT`, with `CHECK` constraints on status, visibility,
sensitivity, egress policy, human status and decay tier, and one cross-field
rule: a `restricted` fact must be `local_only` (`mimir_v8/store.py:179-210`).
`valid_from` and `valid_to` sit beside `recorded_at` and `updated_at`
(`mimir_v8/store.py:195-198`).

| Table | Role | Written by |
| --- | --- | --- |
| `facts` | current state | create, update, supersede, tombstone, restore, dispute, decay, trust, evolve |
| `fact_versions` | snapshot per version, hash-linked | every versioned change except tombstone restore |
| `memory_events` | event per change, with payload hash | every fact change except the trust-score update |
| `resource_grants` | allow or deny per principal or role | creation defaults, explicit grants |
| `audit_log` | request-level record | create and versioned changes |
| `outbox` | projector work queue | create and versioned changes |
| `candidate_facts`, `review_actions` | proposals and decisions | candidate service, governance |
| `tombstone_snapshots` | pre-delete copy | `tombstone_fact` |

The table definitions are at `mimir_v8/store.py:212-340`, `:417-453` and
`:788-810`.

Two declared fields carry less than they say. `can_access` never reads
`visibility`. It acts only through the grants made with the fact, and `shared`
grants the role `federated_agents`, which no committed code assigns
(`mimir_v8/store.py:1439-1442`). A `shared` fact therefore reads as an
`owner_only` one does. `project_id` is stored, indexed and copied into the
projections, and no read path filters on it (`mimir_v8/store.py:852`).

`expires_at` on `tombstone_snapshots` is written and indexed
(`mimir_v8/store.py:1783-1786`, `:811-812`). `restore_fact` takes the newest
snapshot without reading it (`mimir_v8/store.py:1686-1693`), and nothing
deletes from the table.

## 6. Retrieval Mechanics

`search` runs up to five lanes into one ranked map. Vector and FTS run first.
The graph lane expands from the current top seeds. The anchor lane pulls active
iron rules and user preferences straight from the canonical table, and the
layer sweep pulls the depth's fact types the same way
(`mimir_v8/query.py:399-445`). Lane weights are vector 1.0, FTS 0.85, graph 0.6
and anchor 0.5, fused by reciprocal rank with `k` 60
(`mimir_v8/query.py:201`, `:238`).

Hydration decides what returns. For each ranked id the kernel loads the fact,
keeps it only if its status is `active`, applies caller filters, drops layer-1
atoms at standard depth, then calls `can_read` (`mimir_v8/query.py:470-513`).
The final score multiplies the fused rank by confidence, freshness and a decay
factor (`mimir_v8/query.py:514-521`). The decay factor halves a fact past its
`valid_to`, decays by the tier's half-life and adds a recall boost
(`mimir_v8/query.py:1230-1296`). The response carries an
`injection_safe_wrap` instruction (`mimir_v8/query.py:116`, `:640`).

**The capped lanes fill before the ACL.** `_layer_sweep_ids` and
`_anchor_fact_ids` select active facts of the given types across every owner,
order by `updated_at` descending and stop at 10 and 20 rows
(`mimir_v8/query.py:1085-1116`, `:1118-1163`). The ACL runs only at hydration.
When other principals hold newer iron rules or patterns, they take the budget
and are then dropped, so the caller's own anchors can be missing. The Hermes
plugin's query sends no `owner_principal`
(`hermes-plugin/mimir_memory_provider/tools.py:153`). The pending-recall scan
has the same shape over 2,000 rows (`mimir_v8/pending_recall.py:82-105`), and
so does the awareness feed over four times its limit
(`mimir_v8/api.py:853-875`).

`include_provisional` adds `provisional` to the visible statuses
(`mimir_v8/query.py:477-478`). No fact can hold that status under the table's
`CHECK` (`mimir_v8/store.py:183`), so the flag changes nothing.

`include_pending` is off by default. It returns open candidates and the last 24
hours of redacted conversation messages, filtered by `default_read_allowed`, a
copy of `can_access` without grants (`mimir_v8/pending_recall.py:43-59`,
`:82-147`; `mimir_v8/api.py:917`).

## 7. Write Mechanics

Several doors write facts. The candidate path runs through governance and
review. `POST /v8/facts` and the MCP `mimir_write` create an active fact for any
token with `write` (`mimir_v8/api.py:1489-1498`, `mimir_v8/mcp.py:424-429`).
`mimir_write` defaults visibility to `all`, which grants every authenticated
principal read (`mimir_v8/mcp.py:428`, `mimir_v8/store.py:1439-1440`). Internal
crystallisation and autoskill create facts with `human_status="confirmed"`
(`mimir_v8/crystallize.py:407`, `mimir_v8/autoskill.py:286`).

**Update.** `update_fact` refuses a tombstoned fact, merges changed fields,
bumps the version and writes an event and a version through the shared helper
(`mimir_v8/store.py:1463-1607`). PATCH `/v8/facts/{id}` reaches it for an owner
with `write` (`mimir_v8/api.py:1550-1560`).

**Supersede.** `_supersede_fact_on` refuses cross-domain pairs, a version
mismatch, and a fact already superseded or tombstoned. It then writes an event,
flips the status and adds a version (`mimir_v8/store.py:1948-2030`).

**Conflict.** `ConflictDetector.detect` compares active facts pairwise by token
Jaccard at 0.6 and stores open conflicts (`mimir_v8/conflict.py:55-90`).
Resolving marks the loser `disputed` with a version, an event and outbox rows
(`mimir_v8/conflict.py:159-213`, `:236-281`). The conflict detect and resolve
routes require `manage` (`mimir_v8/api.py:2341-2343`, `:2390`, `:2407`).

**Writes outside the helper.** Three paths change a fact without
`_insert_version_and_side_effects`. `TrustScorer.update_from_signals` rewrites
`confidence_score` and `updated_at` with no event (`mimir_v8/trust.py:141`).
`decay_scan` archives a fact after three half-lives with an event and no
version or outbox row (`mimir_v8/worker.py:1041-1063`), leaving it in the
projections for hydration to drop. The tombstone branch of `restore_fact`
writes an event and an UPDATE only (`mimir_v8/store.py:1702-1720`).

### Operational cost

Governance makes one LLM call per candidate in batches of 50, and extraction
calls a model per ingested conversation. Conflict detection is quadratic in the
number of active facts. Every query hydrates each ranked id with its own
`get_fact` and `can_read`, and `can_access` opens its own connection
(`mimir_v8/query.py:470-513`, `mimir_v8/store.py:2316`).

## 8. Agent Integration

**MCP.** `mimir_v8/mcp.py` registers tools for search, timeline, write,
remember, forget, correct, feedback, candidate listing, review, commit and
conflict resolution, among others (`mimir_v8/mcp.py:103-280`). The client sends
the agent's own token.

**Hermes plugin.** `mimir_memory_provider` exposes five tools: search,
remember, recent, reflect and feedback
(`hermes-plugin/mimir_memory_provider/__init__.py:74-143`). It prefetches five
results at `depth="deep"` on each turn and reads a token file named for exactly
one principal, with no fallback
(`hermes-plugin/mimir_memory_provider/__init__.py:45`, `:212-219`;
`hermes-plugin/mimir_memory_provider/tools.py:75-87`). Its remember goes to the
candidate queue.

**Claude Code hook.** `adapters/claude-code/mimir_auto_capture.py` calls
`/v8/hooks/session-start` to inject iron rules and preferences and posts the
transcript tail to `/v8/hooks/session-end`
(`adapters/claude-code/mimir_auto_capture.py:203`, `:418`). The session-end
route requires `ingest` and creates a candidate (`mimir_v8/api.py:1640-1662`,
`mimir_v8/learning.py:228-262`). The bootstrap filters each row by status and
`can_read` (`mimir_v8/api.py:979-990`).

**Shipped skill.** `adapters/hermes-skill/mimir-system/SKILL.md` tells the agent
to call the REST API with the admin token for deletion and verification
(`adapters/hermes-skill/mimir-system/SKILL.md:118`, `:176`). It also says
`visibility` takes no part in read authorisation (`:100`). The code disagrees
for `all`, which adds an authenticated read grant
(`mimir_v8/store.py:1439-1440`).

## 9. Reliability, Safety, and Trust

**Scope.** `can_access` returns early for admins. It denies everything but an
owner's delete on a tombstoned fact, and walls off an isolated principal unless
a principal grant allows. It lets team members read each other's non-restricted
facts and any authenticated agent read technical-domain references, then
applies grants with deny winning (`mimir_v8/store.py:2313-2373`). The
technical-domain share overrides `owner_only`, and a test pins that as intended
(`tests/test_p15b_cross_agent_sharing.py:23-34`). The mark covers reads only.

**Trust state.** `facts.status` withholds five of six values from default
search (`mimir_v8/query.py:477-489`). `human_status` is a second axis that no
agent read path consults; the dashboard uses it to list unreviewed facts
(`dashboard/backend/main.py:1854`). Confidence is a ranking float.

**Human review is withheld.** Candidates wait in a state, and the review route
needs the `review` scope plus the right to act as the candidate's owner
(`mimir_v8/api.py:1898-1918`). That owner check makes the producing agent the
one principal besides an admin who may clear the candidate. The MCP server
gives every agent `mimir_review_candidate` and `mimir_commit_candidate`
(`mimir_v8/mcp.py:187-201`), so an agent holding `review`, as the roster gives
`mentor` and `thor`, approves its own proposal. `mimir_write` skips the queue
(`mimir_v8/mcp.py:424-429`), and governance resolves most candidates by model.
The Hermes plugin path is the near-miss: its agent can propose and cannot
approve.

**Tombstone is withheld.** The status is keyed on the fact. The duplicate check
consults active facts and `committed` candidates by content
(`mimir_v8/dedup.py:49-81`), so a forgotten fact whose candidate was committed
raises a strong warning when proposed again. It blocks only under
`MIMIR_DEDUP_GATE=block_strong` (`mimir_v8/dedup.py:86-104`). Rejected
candidates are never consulted, and the direct write path skips the check.

**Forgetting keeps the text.** A tombstone leaves content in `facts`, in every
`fact_versions` snapshot and in `tombstone_snapshots`. The triggers forbid
deleting versions, and the retention job tombstones facts rather than purging
them (`mimir_v8/retention.py:127-130`).

**Restore desynchronises.** The tombstone branch of `restore_fact` raises
`current_version` with no `fact_versions` row and no outbox rows
(`mimir_v8/store.py:1702-1720`). The FTS, vector and graph entries removed at
tombstone are not rebuilt until a later write. `verify_canonical` counts facts
whose version differs from their newest snapshot
(`mimir_v8/operations.py:121-126`). By reading, one restored fact makes it fail,
and `online_backup` then raises (`mimir_v8/operations.py:155-157`). No test
calls `verify_canonical` after a restore.

**Injection.** Results carry an instruction to treat content as data
(`mimir_v8/query.py:116`), and governance runs an echo guard on the model's
reasoning (`mimir_v8/governance.py:269`). Neither filters stored text.

## 10. Tests, Evals, and Benchmarks

I installed, built and ran nothing. This is a static read of the test sources
with `git grep` and `sed`, and no test is claimed to pass. The screen found no
auto-run surface and four requirement files with floating ranges.

There are 1,480 test functions in 173 files. `.github/workflows/ci.yml` runs
`pytest tests/ -q` on Python 3.11 and 3.12, ruff over `mimir_v8`, bandit and
pip-audit (`.github/workflows/ci.yml:18`, `:40`, `:54`, `:67`).
`tests/test_r9_eval.py` is skipped unless `MIMIR_LIVE_EVAL=1` and a live API
answers (`tests/test_r9_eval.py:78-79`).

**Negative assertions.** `test_default_search_drops_the_superseded_record`
writes two facts, supersedes one, and asserts the successor present and the old
fact absent (`tests/test_p44_supersede.py:242-252`). The presence assertion
keeps the absence from passing on an empty result.
`test_query_endpoint_hides_superseded_by_default` does the same through
`POST /v8/query` and checks that `include_superseded` returns the old fact as
`superseded` (`tests/test_p44_supersede.py:340-358`). Two tests assert
`can_read` is false for another agent on a personal and a restricted fact
(`tests/test_p15b_cross_agent_sharing.py:36-58`). They test the predicate, not a
query result.

**Ledger.** `test_immutability_trigger_blocks_inline_tamper` asserts that an
UPDATE on `fact_versions` raises (`tests/test_lineage_hash_chain.py:120-129`).
The tamper-detection tests drop the trigger first and expect verification to
notice (`tests/test_lineage_hash_chain.py:131-160`).

**Restore.** `tests/test_c1_tombstone_restore.py` checks the round trip and the
event order (`tests/test_c1_tombstone_restore.py:57-88`). It checks neither a
version row nor `verify_canonical`.

**Benchmarks.** `docs/RESULTS.md` reports LoCoMo session retrieval on 1,977
questions: FTS-only hit@10 of 0.7461 with MRR 0.1802, and vector plus FTS hit@10
of 0.9560 with MRR 0.7137 (`docs/RESULTS.md:94-115`, `:166-180`). The dataset is
not committed and neither is a result file, so neither figure can be recomputed.
The golden run targets the live production API (`docs/RESULTS.md:75`).

There is no paper. One roadmap names an outside paper as an influence
(`docs/plans/2026-08-23-mimir-evolution-roadmap-v12-to-v14.md:72`).

## 11. For Your Own Build

### Steal

- **Triggers on the ledger.** `BEFORE UPDATE` and `BEFORE DELETE` triggers that
  `RAISE(ABORT)` make append-only a property of the file and not of the code
  (`mimir_v8/store.py:888-906`).
- **One helper for version, audit and outbox.** Every versioned change that
  calls `_insert_version_and_side_effects` keeps the projections in step
  (`mimir_v8/store.py:2134-2191`). The paths that skip it are where this system
  drifts.
- **ACL at hydration, deny wins.** Ranking may see anything; nothing is
  returned until `can_read` agrees on the canonical row
  (`mimir_v8/query.py:508-513`).
- **Lineage strictness.** A correction inherits the stricter of its parent's
  and its own visibility, sensitivity and egress
  (`mimir_v8/candidates.py:196-213`).

### Avoid

- **Approve verbs on the agent's tool surface.** A review scope means nothing
  if the tool that uses it is registered for the agent that proposed the memory.
- **A direct write beside the queue.** If one door creates active facts, the
  queue governs only the agents that choose the other door.
- **Capped candidate pools ordered across tenants.** Filter by the caller's
  scope inside the `LIMIT`, not after it.
- **Grants for a role nobody holds.** `shared` reads like a widening and acts as
  `owner_only`.

### Fit

Fits one operator running several named agents on one host who wants every
fact owned, every change kept, and an isolated tenant for outside users. It
does not fit a requirement that "forget" removes text, an approval the
proposing agent cannot clear, or scoping by project.

## 12. Open Questions

- Which worker subcommands run where the system is deployed, and how often. The
  timers are described and not committed.
- Whether `MIMIR_GOVERNANCE_AUTO_APPROVE` is set in deployment. A code comment
  says the production unit sets it (`mimir_v8/governance.py:71`).
- How often the anchor and layer budgets drop a caller's own anchors in a fleet
  with several active writers.
- Whether the LoCoMo figures hold with the graph lane on. The reported runs
  disable it.

## Appendix: File Index

| Path | Lines | Role |
| --- | --- | --- |
| `mimir_v8/store.py` | 3,321 | schema, triggers, every fact mutation, `can_access` |
| `mimir_v8/api.py` | 2,779 | REST routes, scopes, bootstrap, hooks |
| `mimir_v8/query.py` | 1,313 | lanes, fusion, hydration, decay |
| `mimir_v8/candidates.py` | 539 | candidate create, review, commit |
| `mimir_v8/governance.py` | 431 | triage rules, LLM decision, fast track |
| `mimir_v8/mcp.py` | 549 | MCP tool registry and dispatch |
| `mimir_v8/auth.py` | 272 | principals, aliases, team share, isolation, tokens |
| `mimir_v8/schema.py` | 428 | commands and enumerations |
| `mimir_v8/learning.py` | 464 | remember, forget, correct, session end |
| `mimir_v8/dedup.py` | 304 | duplicate tiers and gate |
| `mimir_v8/conflict.py` | 281 | detection and resolution |
| `mimir_v8/worker.py` | 1,377 | worker subcommands, decay, requeue |
| `mimir_v8/pending_recall.py` | 147 | pending candidates and conversations |
| `mimir_v8/projector.py`, `vector_projector.py`, `graph_projector.py` | 398, 87, 156 | projections |
| `mimir_v8/runtime.py`, `operations.py` | 281, 363 | runtime wiring, verify and backup |
| `mimir_v8/retention.py`, `trust.py`, `evolve.py` | 228, 158, 274 | retention, trust score, feedback counters |
| `hermes-plugin/mimir_memory_provider/__init__.py`, `tools.py` | 265, 219 | Hermes provider |
| `tests/test_p44_supersede.py` | 453 | supersession and the default filter |
| `tests/test_c1_tombstone_restore.py`, `test_lineage_hash_chain.py` | 107, 210 | restore and version chain |
| `tests/test_p15b_cross_agent_sharing.py`, `test_197_authz_read_acl.py`, `test_205_query_include_pending.py` | 62, 257, 345 | ACL tests |

Read in part or by signature only: `mimir_v8/migration.py`,
`mimir_v8/extraction.py`, `mimir_v8/crystallize.py`, `mimir_v8/autoskill.py`,
`mimir_v8/review_backlog.py`, `mimir_v8/federation/`,
`dashboard/backend/main.py`, `adapters/claude-code/mimir_auto_capture.py` and
`adapters/pi/mimir.ts`. Not read: the dashboard frontend,
`mimir_v8/benchmarks_external.py`, `mimir_v8/mex.py`, the document-publication
and knowledge tables, and most of `docs/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -i -E 'rejected_value|denylist|blocklist|never_again|do_not_store|forbidden_values' -- mimir_v8` — no match; control `git grep -c -i 'tombstone' -- mimir_v8/store.py` — 40.
- `git grep -n -E 'human_status' -- mimir_v8/query.py mimir_v8/knowledge.py mimir_v8/relevance.py mimir_v8/projection.py mimir_v8/pending_recall.py` — no match; control `git grep -c 'human_status' -- mimir_v8/store.py` — 9.
- `git grep -n -E 'project_id[[:space:]]*(=|IN)[[:space:]]*\?' -- mimir_v8` — no match; control `git grep -c 'owner_principal' -- mimir_v8/api.py` — 68.
- `git grep -n -i -E 'DELETE FROM (tombstone_snapshots|memory_events|fact_versions)' -- .` — no match; control `git grep -c -E 'DELETE FROM' -- mimir_v8/core_memory.py` — 2.
- `git grep -n 'federated_agents' -- .` — one code line, `mimir_v8/store.py:1442`, plus a changelog entry and an issue note; control `git grep -c '"authenticated"' -- mimir_v8/store.py` — 3.
- `git grep -n 'expires_at' -- 'mimir_v8/*.py'` — the tombstone snapshot column appears only in its definition, index and insert in `mimir_v8/store.py`; the other hits are the federation grant table and an API body field.
- `git grep -n -E 'UPDATE facts' -- 'mimir_v8/*.py'` — eleven lines: `mimir_v8/conflict.py:240`; `mimir_v8/evolve.py:151`, `:161`, `:268`; `mimir_v8/store.py:1555`, `:1661`, `:1716`, `:1805`, `:2009`; `mimir_v8/trust.py:141`; `mimir_v8/worker.py:1043`.
- `git grep -n -E 'valid_from|valid_to' -- dashboard adapters hermes-plugin scripts mimir_v8/client.py` — only `scripts/run_benchmarks.py`; control `git grep -c -E 'valid_until' -- mimir_v8/candidates.py` — 3.
- `git grep -n 'confirmed' -- mimir_v8/api.py` — one line, `mimir_v8/api.py:1494`.
- `git grep -n -i -E 'arxiv|bibtex|@article|@inproceedings|doi\.org|CITATION' -- .` — one roadmap line; control `git grep -c -i 'locomo' -- docs/RESULTS.md` — 5.

## History

**2026-12-19** — [`7ec2f4727d4dfbfa85e96bdb22b45af5c1f322b0`](https://github.com/sandro1123/mimir-memory/commit/7ec2f4727d4dfbfa85e96bdb22b45af5c1f322b0) — first report, at the head of `main`: the merge of the 1.10.0 release-preparation pull request, dated 2 December 2026. Five marks: `trust_state`, `bitemporal`, `scope_enforced`, `audit_log`, `negative_eval`; `human_review` and `tombstone` are withheld, with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, nothing inside the cooldown, no build-time execution, four requirement files with floating ranges. Read only; nothing installed, built or run.
