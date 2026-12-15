---
title: "Agent Memory Bridge"
eyebrow: "Local MCP memory for coding agents that hides revised decisions and stages unreviewed candidates"
description: "A local SQLite MCP server for coding agents that keeps project decisions, replaces revised ones in recall, and stages unreviewed candidates in a hidden lane."
root: ../..
page_kind: system
source_name: "zzhang82/Agent-Memory-Bridge"
source_url: https://github.com/zzhang82/Agent-Memory-Bridge
archive_name: "zzhang82--Agent-Memory-Bridge"
revision: ec37a3de0422432e0732edc2d9010f683d8f5bde
revision_url: https://github.com/zzhang82/Agent-Memory-Bridge/commit/ec37a3de0422432e0732edc2d9010f683d8f5bde
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider"
size: "50,058 lines of Python in 102 modules under src/agent_mem_bridge; the memory core is repository.py (967 lines), query.py (1,230), recall_eligibility.py (232), revisions.py (341), learning_candidates.py (311) and schema.py (3,533)"
activity: "419 commits from 5 April to 14 December 2026; version 0.39.1, schema v12"
tests: "121 test modules with 1,135 test functions (45,546 lines) under tests/, run by CI on Linux, Windows and macOS for Python 3.11 to 3.14"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "durable memory and signals on every MCP read (recall, browse, export, stats), plus per-principal namespace allowlists in the optional HTTP gateway | src/agent_mem_bridge/query.py:792-858, :322, :620, :668, :750, src/agent_mem_bridge/gateway/permissions.py:127-137, src/agent_mem_bridge/gateway/middleware.py:330 | build_filters opens every WHERE clause with namespace = ? on the canonical namespace, and the FTS, LIKE, filter-only and semantic arms all call it. On stdio the namespace is a caller argument and nothing binds it to an identity; only the RBAC gateway checks it against allowed_namespaces | tests/test_first_win_cross_session.py:79-109 (vacuous on its own: the wrong-namespace read is otherwise empty), tests/test_http_gateway_rbac.py:340"
  negative_eval: "default recall after revise, on the lexical, semantic and hybrid arms | src/agent_mem_bridge/recall_eligibility.py:78-157 | filter_default_recall_candidates drops any id that appears as predecessor_id in memory_revisions | tests/test_default_recall_eligibility.py:81-119 asserts the predecessor id absent and the successor present in the same default result, and both present under historical eligibility; :456-510 asserts the same with two eligible notes in a three-item semantic and hybrid result"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One row per memory or signal: free text, usually key: value lines (record_type, claim, reason, supersedes, depends_on, status, valid_from, valid_until), with tags and caller-declared provenance; learning candidates and review receipts are rows in a hidden lane"
  storage: "One SQLite database in WAL mode with FTS5, a projected metadata table, typed edges, annotation, revision and tombstone tables, an optional embedding sidecar table, and an append-only run ledger and retrieval-feedback table"
  retrieval: "FTS5 bm25 with a lexical rerank, LIKE fallback, filter-only browse; optional semantic or hybrid (RRF) over vectors from a configured command; then eligibility drops revision predecessors, supersedes and contradicts targets, and stale, replaced or unsafe procedures"
  write: "The agent calls store over MCP, deduplicated on exact content per namespace; CLI audits and a lifecycle hook stage hidden candidates; an opt-in service writes learn, gotcha, domain-note and belief records directly"
  update_delete: "revise writes a successor and a memory_revisions link and keeps the predecessor; promote rewrites a row in place; annotate adds title and tags with an annotation row; forget hard-deletes the row and its machine-owned derivations and leaves a tombstone keyed on the id"
  scoping: "A namespace string (project:name, domain:name, global) on every row and every read; caller-chosen on stdio; checked against allowed_namespaces per principal in the optional HTTP gateway"
  integration: "Stdio MCP server with 17 tools, optional Streamable HTTP with bearer or RBAC tokens, a Claude Code plugin whose hooks inject reminders to call recall, connect and triggers install for other clients, and an opt-in lifecycle hook that recalls three items per prompt"
  background: "None by default; an opt-in service runs reflex (summary to learn and gotcha) and consolidation (belief candidates, beliefs, concept notes) on a poll loop"
  trust: "Revision and supersedes or contradicts edges withhold records from default recall; a hidden candidate lane holds staged proposals; provenance is caller-declared and not authenticated; no review decision moves a candidate out of the lane"
  strengths: "Revision chains that hide the old decision on every recall arm with a committed test per arm; one namespace predicate shared by all read paths; explicit refusal to let revise or promote launder a hidden candidate; signed recall receipts behind append-only feedback"
  risks: "The review queue has no drain in a running deployment and approval means storing again through the agent's own tool; the store tool accepts candidate tags and recall reveals the hidden lane on request; validity and lineage labels reach the agent unfiltered while the glossary says recall leaves them out; promote rewrites in place with no in-store record"
---

## 1. Executive Summary

Agent Memory Bridge (AMB) is a local MCP server, backed by one SQLite file,
that keeps project decisions for coding agents and shares them across Claude
Code, Cursor, Codex and other clients. Its notable mechanism is correction:
`revise` writes a successor and a `memory_revisions` link, and every recall arm
then drops the predecessor while a historical mode still returns it, with a
committed test per arm. Its weakness is the gate in front of that store: the
agent writes durable memory directly through `store`, and the hidden review
lane it ships has no path that moves an approved candidate out.

The code and docs state their own boundaries. A *derived* view
(FTS, embeddings, task memory, Explorer) is kept apart from *authority*
(SQLite rows), and the docs name what each layer does not prove. Much of the
tree is release machinery, a run ledger with verification receipts, and
benchmark harnesses over synthetic fixtures. The memory itself is a namespaced
table, a revision table, a tombstone table and an eligibility filter, and that
is what this report reads.

## 2. Mental Model

A memory is a row of text the agent chose to store. The recommended shape is a
structured record — `record_type: decision`, `claim:`, `reason:` — and the
README tells the user to paste a rule asking the agent to store when the user
confirms (`README.md:105-109`). Nothing extracts or summarises by default. The
system treats a stored row as current until something hides it.

Six things change what default recall returns, and only `forget` removes a
row:

- **Revision.** `revise(id, replacement_content)` inserts a successor, appends
  `supersedes: <id>` to its content, and records `(predecessor_id,
  successor_id, actor, reason)` in `memory_revisions`
  (`src/agent_mem_bridge/revisions.py:156-326`). The predecessor stays in the
  table and leaves default recall
  (`src/agent_mem_bridge/recall_eligibility.py:128-157`).
- **A relation edge.** A current record whose content names another in
  `supersedes:` or `contradicts:` hides that target from default recall
  (`src/agent_mem_bridge/recall_eligibility.py:160-212`).
- **A procedure status line.** A record tagged `kind:procedure` whose
  `status:` normalises to `stale`, `replaced` or `unsafe` is dropped
  (`src/agent_mem_bridge/procedure_governance.py:13-39`,
  `src/agent_mem_bridge/recall_eligibility.py:215-232`). The status is written
  in the content and no path changes it on an existing row.
- **The candidate lane.** A row carrying `kind:learning-candidate` or
  `kind:learning-review` gets `is_learning_candidate = 1` at insert
  (`src/agent_mem_bridge/repository.py:278`) and is excluded from every read
  unless the caller's tag filter asks for it
  (`src/agent_mem_bridge/query.py:812-814`, `:861-867`).
- **Forget.** `forget(id)` deletes the row and every record linked to it by a
  machine-owned edge, writes one `memory_tombstones` row per deleted id, and
  marks surviving dependents `lineage_status = 'degraded'`
  (`src/agent_mem_bridge/repository.py:564-623`).
- **Validity.** `valid_from` and `valid_until` lines are parsed into
  `memory_metadata`; recall labels a row `current`, `future`, `expired` or
  `invalid` (`src/agent_mem_bridge/relation_metadata.py:39-56`) and returns it.
  Only the CLI task-memory assembly suppresses non-current rows
  (`src/agent_mem_bridge/task_memory.py:982-995`).

```mermaid
%% caption: The agent's store decides the lane by its own tags; revise and relation edges hide rows from default recall, forget deletes them, and the review receipt never moves a candidate
flowchart TD
  agent["Agent calls store<br/>tags chosen by caller"]
  agent -->|"no candidate tag"| row["memories row<br/>candidate flag 0"]
  agent -->|"kind:learning-candidate"| lane
  cli["CLI audits and<br/>lifecycle capture"] --> lane["Hidden lane<br/>candidate flag 1"]
  lane --> receipt["Review receipt row<br/>only writer: a<br/>benchmark fixture"]
  receipt -->|"approved:<br/>flag unchanged"| lane
  row --> rev["revise: successor row,<br/>predecessor kept,<br/>memory_revisions link"]
  row --> fg["forget: hard delete,<br/>tombstone keyed on id,<br/>dependents degraded"]
  rev --> rec["recall: namespace = ?<br/>and candidate flag 0"]
  row --> rec
  rec --> elig["Drop predecessors,<br/>supersedes and<br/>contradicts targets,<br/>stale or unsafe procedures"]
  elig --> out["Returned with labels;<br/>expired and degraded<br/>rows still returned"]
```

## 3. Architecture

AMB is a Python package, `agent-memory-bridge`, whose only runtime dependency
is the MCP SDK (`pyproject.toml:22-24`). `serve` runs the MCP server on stdio;
an optional Streamable HTTP transport adds bearer or RBAC tokens and a JSONL
audit stream kept out of SQLite (`src/agent_mem_bridge/http_transport.py`,
`src/agent_mem_bridge/gateway/`). Everything durable is one SQLite database in
WAL mode with foreign keys on (`src/agent_mem_bridge/storage.py:1146-1156`).
Operational logs are rotating JSONL files beside it
(`src/agent_mem_bridge/storage.py:1173-1191`).

The schema, at v12, carries more than memory: `memories` and its projections
(`memory_metadata`, `memory_tags`, `memory_edges`, `memory_annotations`,
`memory_revisions`, `memory_tombstones`, `memory_embeddings`), a run ledger
whose tables refuse updates and deletes by trigger, an append-only
`retrieval_feedback` table, and a `state_*` lane for versioned release state
(`src/agent_mem_bridge/schema.py:1146-1404`, `:1589-1676`, `:2473-2545`,
`:3204-3458`). The release-state writers — `transition_status`,
`assign_owner`, `restore` — are called only from tests.

An opt-in `service` command runs reflex and consolidation on a poll loop
(`src/agent_mem_bridge/service.py:182-240`); both default to off
(`src/agent_mem_bridge/paths.py:544-549`, `:634-639`).

### Deployment and ergonomics

Nothing needs to run besides the process. No API key is required for any
memory operation; semantic and hybrid retrieval need an embedding command the
operator configures, and the bundled provider is a token hash for tests. The
install is one `uvx agent-memory-bridge serve` line, or a Claude Code plugin
that also installs hooks. The store is SQLite: readable with any client,
backed up through `backup`, `verify-backup` and `restore` CLI commands. A hand
edit to `memories` bypasses the FTS row and the projections, which the write
paths update in the same transaction. Every
client on a machine shares one home unless `AGENT_MEMORY_BRIDGE_HOME` says
otherwise.

## 4. Essential Implementation Paths

- **Capture.** MCP `store` (`src/agent_mem_bridge/server.py:106-264`)
  normalises placeholder arguments and fills provenance from the environment,
  then `store_entry` (`src/agent_mem_bridge/repository.py:243-470`) merges
  tags from title and content, sets the candidate flag from tags (`:278`),
  returns the existing row when the exact content hash already exists in the
  namespace (`:286-296`), and otherwise inserts the row, its insertion
  sequence, its projection and its FTS entry in one transaction.
- **Retrieval.** `MemoryStore.recall` (`src/agent_mem_bridge/storage.py:482-653`)
  fetches up to five times the limit, applies the eligibility filter, and
  refetches with the dropped ids excluded until the limit fills
  (`:102-152`). Candidates come from `recall_candidates`
  (`src/agent_mem_bridge/query.py:31-177`), which picks FTS, LIKE, filter-only
  or semantic arms, each built on `build_filters` (`:792-858`).
- **Context assembly.** None on the MCP path; the agent receives JSON items.
  The Claude Code plugin's hooks (`plugins/amb/hooks/hooks.json`) run
  `trigger-hook`, which injects text telling the agent when to call `recall`
  and never recalls itself (`src/agent_mem_bridge/triggers.py:484-491`). The
  opt-in `lifecycle-hook` recalls three items per prompt and wraps them as
  "Untrusted governed context"
  (`src/agent_mem_bridge/lifecycle_activation.py:515-523`, `:552-597`).
- **Correction.** `revise_entry` (`src/agent_mem_bridge/revisions.py:156-326`)
  refuses hidden-lane rows and reserved policy tags, deduplicates the successor
  on exact content, and writes the revision link under `BEGIN IMMEDIATE`.
  `forget_entry` (`src/agent_mem_bridge/repository.py:507-561`) computes the
  machine-owned closure, deletes it, and writes tombstones.
  `promote_entry` (`src/agent_mem_bridge/promotion.py:35-151`) rewrites the
  row's title, content and tags in place (`:98-112`).
- **Review.** `store_learning_candidate` and `store_learning_review`
  (`src/agent_mem_bridge/learning_candidates.py:18-138`) write hidden rows.
  `review-queue` and `review-workflow` CLI commands render read-only reports
  (`src/agent_mem_bridge/review_queue.py`, `src/agent_mem_bridge/review_workflow.py`).
- **Tests.** `tests/test_default_recall_eligibility.py`,
  `tests/test_revisions.py`, `tests/test_forget_lineage.py`,
  `tests/test_learning_candidates.py`, `tests/test_http_gateway_rbac.py`.

## 5. Memory Data Model

```text
memories(id, namespace, kind memory|signal, title, content, tags_json,
         session_id, actor, correlation_id, source_app, source_client,
         source_model, client_session_id, client_workspace, client_transport,
         signal_status, claimed_by, lease_expires_at, expires_at, ...,
         is_learning_candidate, lineage_status intact|degraded,
         lineage_issues_json, content_hash, exact_content_hash, created_at)
memory_metadata(memory_id, record_type, status, confidence, confidence_label,
                valid_from, valid_until, validation_issues_json)
memory_edges(source_id, target_id, relation, machine_owned, target_exists)
memory_revisions(predecessor_id, successor_id, actor, reason, created_at)
memory_annotations(memory_id, title_before, title_after, added_tags_json, ...)
memory_tombstones(forgotten_id, namespace, kind, deleted_at, root_forget_id, cause)
```

(`src/agent_mem_bridge/schema.py:1146-1187`, `:1313-1404`.) Every provenance
column is a caller declaration; SECURITY.md says AMB does not authenticate
which client, model or user wrote a row. `memory_metadata` is a projection of
`key: value` lines in the content, so `status`, `confidence` and validity are
whatever the writer typed, validated against closed vocabularies
(`src/agent_mem_bridge/record_projection.py:95-124`). Annotation and insertion
rows reference `memories(id) ON DELETE CASCADE` and go with the row on forget;
revision and tombstone rows do not.

## 6. Retrieval Mechanics

Default retrieval is lexical: FTS5 `MATCH` ordered by `bm25`, then
`rerank_items`, a hand-weighted score over phrase match, token coverage and
title precision (`src/agent_mem_bridge/query.py:603-648`, `:987-1036`). A LIKE
scan covers queries FTS cannot parse. Semantic mode reads every stored vector
in the namespace from `memory_embeddings` and scores it in Python; hybrid fuses
the lexical rank, the rerank and the semantic rank with RRF at k = 60
(`:302-463`, `:554-600`). Unless the embedding command declares
`embedding_capability = 'semantic'`, semantic mode raises and hybrid falls
back to lexical (`:53-84`).

The eligibility filter runs after ranking, on the candidate set, so a hidden
predecessor costs a refetch rather than a slot. `recall` returns at most 100
items, default five. A text recall with `kind="memory"` returns an
HMAC-signed receipt that `feedback` must quote, binding a vote to a rank in a
recorded result (`src/agent_mem_bridge/retrieval_feedback.py:43-44`, `:702`).

## 7. Write Mechanics

Writes are synchronous and model-free: one SQLite transaction per `store`,
retrievable at commit. Deduplication is on the exact content hash per
namespace; a near-duplicate is a new row. A duplicate with new tags or
provenance is reported as `duplicate_with_new_metadata` and left unchanged,
and `annotate` exists to apply the difference with an audit row
(`src/agent_mem_bridge/repository.py:473-504`).

The candidate lane is filled outside the MCP surface: the CLI `memory audit`,
`audit-logs` and `run-consolidation` commands, and the lifecycle hook's
`capture` kind through `capture_at_boundary`, all staging
`candidate_status = needs_review`
(`src/agent_mem_bridge/memory_audit.py:177`, `src/agent_mem_bridge/log_audit.py:167`,
`src/agent_mem_bridge/run_consolidation.py:910`,
`src/agent_mem_bridge/write_side_capture.py:202`). The opt-in service is the exception to the
README's *"AMB never writes on its own"* (`README.md:132`): reflex turns
`kind:summary` rows into `learn` and `gotcha` records in the profile namespace
(`src/agent_mem_bridge/reflex.py:425-520`), and consolidation writes belief
candidates, beliefs and concept notes (`src/agent_mem_bridge/consolidation.py:89-120`).
Neither uses the candidate tag, so their output is recall-eligible on write.
No pass rewrites the whole store.

## 8. Agent Integration

The MCP surface is fixed at 17 tools, and `list_tools` raises if the
registered set differs (`src/agent_mem_bridge/server.py:44-52`). The memory
verbs are `store`, `recall`, `browse`, `stats`, `forget`, `promote`,
`annotate`, `revise`, `export` and `feedback`; the rest are signal leases and
the run ledger. The agent holds every mutation, including hard delete.

Clients get the server by `connect <client>`, which writes their MCP config,
and reminders by `triggers install <client>`, which writes hooks or a managed
block in `AGENTS.md`, `.cursor`, `.clinerules` and similar files. The
reminders are text: call `recall` at task start, before the first edit, after
two failed attempts, and before handing off to a subagent
(`src/agent_mem_bridge/triggers.py:484-491`). Whether the agent stores a
decision only after the user confirms it is up to the model.

## 9. Reliability, Safety, and Trust

**The revision chain is the strongest part.** A predecessor stays readable for
audit, is filtered from default recall on every arm, and cannot be reintroduced
by task memory's relation expansion
(`src/agent_mem_bridge/task_memory.py:942-963`). `revise` refuses to turn a
hidden candidate into a successor, or a successor into one
(`src/agent_mem_bridge/revisions.py:187-209`), and `promote` refuses candidates
(`src/agent_mem_bridge/promotion.py:51-54`). Re-storing a superseded
decision's exact text returns the superseded row as a duplicate, which recall
keeps hidden (`src/agent_mem_bridge/repository.py:286-296`). That follows from
the code; no committed test exercises it.

**Rejected-value tombstone — withheld.** `memory_tombstones` is keyed on the
forgotten id, and its only readers are `memory show` and
`fetch_tombstone_metadata` (`src/agent_mem_bridge/memory_cli.py:191`,
`src/agent_mem_bridge/repository.py:899-919`). `store` never consults it, so
forgetting a row and storing its text again recalls it again. The exact-hash
duplicate check above is value-keyed, but it holds only while the superseded
row exists, only for byte-identical text in the same namespace, and only on a
revised row.

**Trust state — withheld.** The column that filters is
`is_learning_candidate`, and it is fixed at write: the caller's tags set it,
nothing clears it, and `promote` and `revise` refuse candidates. The
`candidate_status` tags (`pending`, `needs_review`, `approved`, `rejected`,
`expired`) are written once per row, and no read path excludes a row by them;
a `candidate_status:` tag filter is one way to include the lane. Any caller
reads the lane with `tags_any=["kind:learning-candidate"]`, as a committed test
does (`tests/test_learning_candidates.py:50-58`). The procedure `status:` line
filters but is fixed per row too. `lineage_status` is the one discrete state
that moves — `forget` sets `degraded` on dependents — and only CLI task memory
filters on it (`src/agent_mem_bridge/task_memory.py:998-1012`).

**Human review — withheld.** The review lane fills, and nothing drains it. The
only call to `store_learning_review` outside tests seeds a temporary store for
the review-queue benchmark (`src/agent_mem_bridge/review_queue.py:126-140`,
`:389-406`). A review receipt records `durable_mutation_performed_by_review:
false` (`src/agent_mem_bridge/learning_candidates.py:209`), and the workflow's
accepted path is *"if_accepted_write_durable_record_explicitly_with_store"*
(`src/agent_mem_bridge/review_workflow.py:174`) — the verb the agent already
holds. The user-confirmation rule is prose in a pasted instruction.

**Bi-temporal validity — withheld.** `valid_from` and `valid_until` sit beside
`created_at` and the revision timestamp, but no in-tree product writer sets
them except the self-checks in `healthcheck.py:166-167` and `proof.py:265-266`,
which open the window at the current time. Neither the `store` tool
description nor the docs tell an agent the fields exist, and MCP recall only
labels them.

**Append-only audit — withheld.** Revisions, tombstones and annotations are
each a per-verb record, with no trigger guarding them. Annotations cascade on
forget, and `promote` overwrites title, content and tags in place with only a
rotating operational log line.

**Scope.** On stdio the namespace is an argument the agent supplies on every
call; nothing ties it to a project or identity. The RBAC gateway is the
boundary: it checks the namespace argument, and for id-addressed tools it
resolves the record's namespace and, for `annotate` and `revise`, its stored
actor (`src/agent_mem_bridge/gateway/middleware.py:330`, `:437-520`). The
static-token mode grants the whole authority, as SECURITY.md says.

**The glossary overstates recall.** It says validity and lineage checks in
`recall` leave out expired or broken-history records (`docs/GLOSSARY.md:21`).
The MCP recall path returns both, labelled; only task memory, Explorer and
Inspect leave them out.

**Deletion.** `forget` is a hard delete of the row, its FTS entry and its
embedding, plus every source linked by a machine-owned edge
(`src/agent_mem_bridge/repository.py:626-655`). Machine ownership is inferred
from tags, actor and `source_app`, which a caller sets
(`src/agent_mem_bridge/record_projection.py:403-420`); the response lists
cascaded ids. WAL, `PRAGMA busy_timeout` and bounded retries handle local
concurrency; `hardened-local` refuses a database on a network filesystem.

## 10. Tests, Evals, and Benchmarks

I ran nothing. The committed suite is large and specific to memory: revision
eligibility on every arm, forget lineage, candidate suppression from recall,
browse, export and stats, RBAC isolation, migrations, and the raw MCP wire. The
predecessor tests are non-vacuous: each asserts the successor, or the
successor and two eligible notes, present in the same result that omits the
predecessor (`tests/test_default_recall_eligibility.py:81-119`, `:456-510`).
The candidate suppression test asserts `count == 0` on a namespace holding only
the candidate, which passes on an empty result
(`tests/test_learning_candidates.py:28-56`).

`benchmark/` holds runners and frozen JSON reports. The adversarial report
compares raw and governed visibility on six synthetic cases and says it *"does
not query live bridge state"* (`benchmark/latest-adversarial-memory-report.json`).
The lifecycle-activation reports measure a Codex host against plain MCP and
are marked historical in `benchmark/README.md:28-35`. No paper is cited in the
tree.

Missing tests worth having: re-storing a superseded decision's text; forget
followed by re-store; a review decision that changes what recall returns.

## 11. For Your Own Build

### Steal

- **Keep the predecessor and filter it after ranking.** Fetch extra
  candidates, drop the ids that appear as predecessors, and refetch until the
  limit fills, so correction costs no recall slot and history stays queryable
  behind an explicit mode.
- **Test the correction on every retrieval arm.** One assertion per arm that
  the old value is absent and the new one present in the same result.
- **Refuse laundering at every verb.** Revise, promote and annotate each
  reject a hidden row and reserved policy tags, so no second door turns a
  candidate into authority.
- **Sign the recall result before accepting feedback on it.**

### Avoid

- **A review lane whose approval is "store it again".** If accepting a
  candidate means calling the same write tool the agent holds, the lane
  records opinions and gates nothing.
- **A hidden flag set from caller tags.** Derive lane membership from the
  write path, not from a tag the caller may include or omit.
- **Documentation that describes the strictest read path as the default one.**

### Fit

AMB suits a developer or small team who wants a few dozen confirmed decisions
per project to follow them across coding agents on one machine, and who will
read what the agent stores. The correction path is careful and tested; the
admission path trusts the agent. Anyone who needs a person to approve memory
before the agent sees it, or a boundary between agents on one machine without
the HTTP gateway, should plan to add it. The tree is large for what the
memory does, and most of it is release and evidence machinery.

## 12. Open Questions

- Is a CLI or dashboard verb planned that records a review decision against a
  live store and clears the candidate flag?
- Should `store` reject the reserved policy tags that `annotate` and `revise`
  already reject?
- Should MCP recall drop `expired` and `degraded` rows, as the glossary says,
  or should the glossary change?
- Is the exact-hash duplicate against a superseded row intended as a guard,
  and would it be extended to forgotten text?

## Appendix: File Index

- **Storage and schema:** `src/agent_mem_bridge/schema.py`,
  `src/agent_mem_bridge/repository.py` (`store_entry`, `forget_entry`,
  `delete_entry_in_transaction`), `src/agent_mem_bridge/record_projection.py`.
- **Write path:** `src/agent_mem_bridge/server.py` (`store`),
  `src/agent_mem_bridge/storage.py` (`MemoryStore.store`),
  `src/agent_mem_bridge/revisions.py`, `src/agent_mem_bridge/promotion.py`,
  `src/agent_mem_bridge/learning_candidates.py`.
- **Retrieval path:** `src/agent_mem_bridge/query.py`,
  `src/agent_mem_bridge/recall_eligibility.py`,
  `src/agent_mem_bridge/procedure_governance.py`,
  `src/agent_mem_bridge/relation_metadata.py`.
- **Context assembly:** `src/agent_mem_bridge/triggers.py`,
  `src/agent_mem_bridge/lifecycle_activation.py`,
  `src/agent_mem_bridge/task_memory.py`.
- **Background:** `src/agent_mem_bridge/service.py`,
  `src/agent_mem_bridge/reflex.py`, `src/agent_mem_bridge/consolidation.py`.
- **Review:** `src/agent_mem_bridge/review_queue.py`,
  `src/agent_mem_bridge/review_workflow.py`.
- **Gateway:** `src/agent_mem_bridge/gateway/middleware.py`,
  `src/agent_mem_bridge/gateway/permissions.py`.
- **Tests:** `tests/test_default_recall_eligibility.py`,
  `tests/test_learning_candidates.py`, `tests/test_first_win_cross_session.py`,
  `tests/test_http_gateway_rbac.py`, `tests/test_forget_lineage.py`.

Not read: the run ledger and verification receipts (`run_ledger.py`,
`run_projection.py`, `run_verification_receipts.py`), `release_contract.py`,
`connectors.py`, `knowledge_explorer.py`, `context_manifest.py`, the internals
of reflex, consolidation and `run_consolidation.py`, `gateway/auth.py`, and
`tools/evidence/`.

### Recorded searches

Run from the tree root at the pinned revision with `git grep`.

- `git grep -n 'memory_tombstones' -- src` — writers `repository.py:598` and the migration in `schema.py`; readers `memory_cli.py:191` and `repository.py:904`; no read on a store or revise path.
- `git grep -n -E 'store_learning_review\(' -- src scripts tools` — the definitions in `learning_candidates.py:89` and `storage.py:1054`, and one call, `review_queue.py:406`, inside `_seed_review_queue_fixture`.
- `git grep -n '_seed_review_queue_fixture'` — called only from `build_review_queue_fixture_report`, `review_queue.py:132`, over a temporary directory.
- `git grep -n -E 'transition_status\(|assign_owner\(' -- src scripts tools` — the two definitions in `dynamic_state.py` and no call.
- `git grep -n -E 'valid_(from|until): ' -- src scripts tools` — writers `healthcheck.py:166-167` and `proof.py:265-266`, and the export formatter `exporters.py:36-37`; no other producer.
- `git grep -n -E 'valid_(from|until)' -- docs README.md INSTALL_FOR_AGENTS.md llms.txt src/agent_mem_bridge/server.py` — no match; control `git grep -c 'valid_until' -- src/agent_mem_bridge/record_projection.py` — 10.
- `git grep -n -i -E 'validity|lineage_status' -- src/agent_mem_bridge/recall_eligibility.py src/agent_mem_bridge/storage.py` — one telemetry attribute, `storage.py:443`; no filter.
- `git grep -n 'RESERVED_POLICY_TAG_PREFIXES' -- src` — `revisions.py` only (annotate and revise); not on the store path.
- `git grep -n -E '(BEFORE|AFTER) (UPDATE|DELETE)( OF [a-z_]+)? ON memory_' -- src` — no match; control `git grep -n -E '(BEFORE|AFTER) (INSERT|UPDATE|DELETE)( OF [a-z_]+)? ON memor' -- src` — three validation triggers on `memories` (`schema.py:1425`, `:3176`, `:3186`).
- `git grep -n -i -E 'arxiv|bibtex|doi\.org'` — no match; control `git grep -c -i 'license' -- pyproject.toml` — 2.

## History

**2026-12-15** — [`ec37a3de0422432e0732edc2d9010f683d8f5bde`](https://github.com/zzhang82/Agent-Memory-Bridge/commit/ec37a3de0422432e0732edc2d9010f683d8f5bde) — first report, at `ec37a3d` (the merge adding an OpenCode plugin hook and AGENTS.md trigger support, dated 14 December 2026). Two marks, `scope_enforced` and `negative_eval`; `tombstone`, `trust_state`, `human_review`, `bitemporal` and `audit_log` withheld with the reasons in [section 9](#9-reliability-safety-and-trust). The screen found six auto-run surfaces (the Claude Code plugin, its hooks and MCP config, `server.json`), no build-time execution, and an unpinned `pyproject.toml`. Read with `git grep` and `sed`; nothing installed, built or run.
