---
title: "Membrick"
eyebrow: "Current-state retrieval over captured coding-agent sessions"
description: "A Rust memory layer for coding agents, formerly Lint-AI, that captures each turn by hook and hides superseded evidence before ranking, inferred from regex-extracted claims."
root: ../..
page_kind: system
source_name: "RooAGI/Membrick"
source_url: https://github.com/RooAGI/Membrick
archive_name: "RooAGI--Membrick"
revision: 1db28b7b3a6ea9fd8d369d5538fdf3229b650597
revision_url: https://github.com/RooAGI/Membrick/commit/1db28b7b3a6ea9fd8d369d5538fdf3229b650597
analyzed_at: 2026-12-16
licence: "Apache-2.0"
size: "about 100,000 lines of Rust outside test modules, 17,359 of them in benchmark and server binaries; about 14,000 lines of Python extractors, bindings and benchmark scripts"
activity: "670 commits on main by 7 contributors, 5 April – 11 December 2026"
tests: "1,354 Rust test functions outside the vendored lru crate and 130 Python test functions"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "memory API: memory_user_id stamped on every API row and applied as an index filter on search and an ownership predicate on get, list, update, delete and supersede | src/memory_api.rs:1367; src/memory_api/search.rs:84-95; src/pipeline/persistence.rs:204-206; src/memory_api.rs:2332-2334 | USER_FILTER and owns_memory. search_cannot_cross_user_boundaries (src/memory_api/tests.rs:812-850) asserts the result is non-empty before asserting every hit is user A's; identical_request_ids_are_isolated_between_users (:853-899) | covers the HTTP, Python and MCP memory-tool surface only. An empty user_id skips the filter on search, and under a static --server-token without --tenant-id the request body names the user. Hook-captured turns carry no user key; they are partitioned by the project's .membrick/memory directory, and hook search passes none"
  audit_log: "memory API mutation journal: mutations.jsonl, append-only and content-free (time, action, user, request id, memory ids), opened 0600 and fsynced per entry, written by add, add_batch, update, delete, supersede, expire and every resident hook capture | src/memory_api.rs:540-546, :788-824, :828-842; src/bin/server_writer.rs:359-395 | MutationAuditRecord, append_mutation_audit, record_capture_mutation; persistent_api_mutations_write_content_free_audit_entries (src/memory_api/tests.rs:515-568) | the resident's staged add path, which serves MCP add_memory and HTTP /add, records an adjudication receipt in receipts.jsonl instead, fail-open; enrich_doc, which can retire a document by explicit supersession, writes to neither journal"
  negative_eval: "a superseded document must not be returned to a current-state query, each case after a positive control, with history queries returning it labelled and a two-direction over-suppression harness | src/internal_tests/integration.rs:57-101; tests/cli_supersession.rs:27-102; src/memory_api/tests.rs:1196-1232, :1876-1922; src/semantic_audit.rs:229-322, :341-364 | semantic_policy_hides_automatically_superseded_documents_and_exposes_history asserts current.md is returned and legacy.md is not, then that a what-changed query returns legacy.md as Historical; the CLI test asserts one result and no --llm-context chunk from decision-a.md; supersession_is_scoped_to_the_requesting_user points user B's link at user A's real row id and asserts it survives | no case runs a captured Claude Code turn through supersession end to end; the hook's conflicted filter is tested on hand-built JSON (src/integrations/mcp_tools.rs:1925-1954)"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A SourceDocument: for Claude Code and Codex capture, one turn document holding every transcript message since the last capture with bounded tool blocks, plus a session-context document linking it; for the memory API, one message per row; for the workspace, one file. Claims are regex-extracted from its sentences at refresh"
  storage: "Per-project directories under .membrick owned by one resident process: memory for captured sessions and API rows, workspace-memory for indexed project files. Each holds records.json, a binary core, a segment manifest, Tantivy segments, a staged write journal and, for the API, mutations.jsonl and receipts.jsonl"
  retrieval: "Tantivy BM25 over a query augmented with focus terms and entities, per-session segment routing, temporal scoring, optional conversational rerank and spaCy relation facts. Superseded, expired and API-superseded documents are removed from the candidate set before ranking unless the query reads as historical"
  write: "Automatic: lifecycle hooks submit the transcript slice since the last capture to a durable resident queue with a cursor. Explicit: MCP add_memory, HTTP /add, Python and Node bindings. enrich_doc lets the agent add key phrases, headings, links, a session conclusion and an explicit supersession to an existing document"
  update_delete: "HTTP, Python and MCP delete_memory act on rows owned by a user id; HTTP and Python also update, supersede and expire. Hook-captured turns carry no user id, so delete cannot reach them; enrich_doc can retire one by explicit supersession inside its semantic scope. Supersession is also inferred at refresh from claim chains, correction words and timestamps"
  scoping: "Physical per project for agent memory, with provider as an optional filter; Claude Code and Codex turns share a project semantic scope for claim chaining. memory_user_id is a keyed filter on the memory API, skipped on search when empty"
  integration: "Capture and recall hooks for Claude Code, Codex, Gemini CLI, Antigravity and OpenClaw, capture-only hooks for Muse Code, a Hermes plugin over the HTTP API, a RooAGI AgentFlow runtime; per-provider MCP servers with search, memory tools, review and feedback tools, enrich_doc and extension tools; a loopback-by-default HTTP server; Python and Node bindings"
  background: "A resident per project publishes staged writes every 250 ms or 512 documents and checkpoints every 30 s; a durable transcript-capture worker; a key-phrase worker; incremental rebuild of claims, relations and the temporal fact table on every refresh"
  trust: "A derived SemanticStatus of current, superseded, conflicted or historical per document, recomputed from content at refresh. Superseded is filtered before ranking; conflicted is shown on MCP search results and excluded from hook-injected context"
  strengths: "One prepared-query executor reached by every entry point, so the supersession filter cannot be skipped; history queries invert the filter; automatic injection excludes conflicted hits and labels the rest with their status; a durable capture queue independent of hook lifetimes; a two-direction over-suppression harness; a test that fails the build on a store bypass"
  risks: "Inferred supersession retires only single-claim documents, so an older captured turn with one changed claim becomes conflicted and drops out of automatic recall whole; the over-suppression harness counts conflicted as safe while the hook removes it; staged adds and enrich_doc supersession skip mutations.jsonl; the temporal fact table has no shipped reader; the LoCoMo headline has no committed result file"
---

## 1. Executive Summary

Membrick is a Rust memory layer for coding agents, published until 13 October
2026 as Lint-AI; the repository moved from `RooAGI/Lint-AI` to
`RooAGI/Membrick` and the state directory from `.lint-ai/` to `.membrick/`.
Lifecycle hooks in Claude Code, Codex, Gemini CLI, Antigravity and OpenClaw
capture each turn into a project-local store and inject relevant records at
the next prompt. MCP servers expose search over those records and the
project's own files.

What is notable is the current-state policy. At every refresh it extracts
claims from each document, links claims on one subject into chains, and marks
a document superseded when an explicit link, a correction word or a later
timestamp replaces its only claim. A superseded document leaves the candidate
set before ranking, on every entry point, and a history query brings it back
labelled.

What is weak is the unit the policy retires. A captured turn holds many
claims, so an inferred replacement marks it `Conflicted`, and the hooks drop
every conflicted hit from automatic context. One changed claim removes the
whole turn from recall; the agent sees it only by searching.

One resident process per project owns the stores, takes writes through a
staged journal, and drains hook captures from a durable queue. A second API,
shaped like mem0's add and search, serves the HTTP server, Python and Node
bindings and a Hermes plugin with per-user rows, explicit `supersedes_id`,
expiry and delete.

Three marks: `scope_enforced` on the API's `memory_user_id` filter,
`audit_log` on a content-free mutation journal, and `negative_eval` on
committed suppression cases. Section 9 names the four withheld, including
`bitemporal` on a temporal fact table no shipped surface reads.

## 2. Mental Model

A memory is a `SourceDocument`: a captured turn, an API message, or a project
file. It becomes retrievable when the resident publishes it, within 250 ms by
default; there is no candidate state and no extraction model. Belief is then
decided at query time, per document, by a status the store derives and does
not store as authored.

**Claims are regex matches, and chains are keyed on scope, subject and
predicate.** `extract_claims` runs a personal-claim span extractor, then tries
ownership (*"X owns Y"*), assignment, usage (*"use X for Y"*) and scalar
settings of the form *"name: 5"* on each sentence
(`src/semantic_relations.rs:1161-1232`). Claims sharing scope, subject and
predicate form a chain in timestamp order.

**Three things decide a relation between neighbours on a chain.** An equal
value is `Confirms`. A later document carrying one of eight correction cues,
such as *"instead of"* or *"formerly"*, aimed at the prior value is
`Supersedes` at 0.95; a cue naming another value is `ConflictsWith` at 0.85. A
strictly later date from the same source kind is `Supersedes` at 0.90.
Anything else is `ConflictsWith` at 0.75 (`:716-809`, `:1560`). An explicit
`supersedes_id`, from frontmatter, the API or `enrich_doc`, is `Supersedes` at
1.0 when both documents share a semantic scope (`:211-236`, `:693-711`).

**Only a whole-document match hides anything.** `document_state_for` marks the
target `Superseded` when the relation is explicit, or when the target's text
is exactly the replaced claim. Otherwise the target becomes `Conflicted`, as
do both sides of a `ConflictsWith` (`:995-1053`).

**The status is recomputed, not held.** Nothing writes `Current` or
`Conflicted` to a row; the relation store rebuilds the affected chains from
content on every refresh. A document stops being believed when a later
document replaces it, and comes back if that document is removed or edited.

```mermaid
%% caption: how a Membrick document becomes current, conflicted or superseded, and which read path shows which
flowchart TD
    H["hook capture:<br/>turn since last Stop"] --> D["SourceDocument published"]
    A["add_memory, HTTP /add,<br/>bindings"] --> D
    F["project file indexed"] --> D
    D --> X["refresh: regex claims per sentence,<br/>chains on scope, subject, predicate"]
    E["enrich_doc or supersedes_id:<br/>explicit link, same scope"] --> SE["Supersedes 1.0"]
    X --> R{"relation to the prior<br/>claim on the chain"}
    R -- "same value" --> CF["Confirms"]
    R -- "cue at the prior value,<br/>or later date, same source kind" --> SI["Supersedes 0.90 or 0.95"]
    R -- "otherwise" --> CW["ConflictsWith"]
    SI --> O{"target text is only<br/>the replaced claim?"}
    O -- "yes: a one-line decision file" --> SUP["Superseded"]
    O -- "no: a captured turn" --> CON["Conflicted"]
    SE --> SUP
    CW --> CON
    SUP --> Q{"query reads<br/>as historical?"}
    Q -- "no" --> GONE["removed before ranking"]
    Q -- "yes" --> HIST["returned as Historical"]
    CON --> MCP["MCP search:<br/>returned with status"]
    CON --> HOOK["hook injection:<br/>dropped whole"]
```

## 3. Architecture

One crate, `membrick`, builds a CLI, a resident server (`src/bin/server.rs`),
per-provider MCP servers and hook commands behind cargo features, and optional
PyO3 and napi bindings. Every production path opens a `MemoryService` over an
`IndexStore`; `tests/no_store_bypass.rs` fails the build if other code
touches `IndexStore` directly.

**Storage.** An `IndexStore` directory holds `records.json`, `core.bin`,
`segments.json` and Tantivy segments (`src/pipeline/store.rs:40-42`).
Documents are grouped into segments by `group_id`, which for captured memory
is one session. `IndexStore::upsert` stamps a `membrick_recorded_at` filter
with the ingestion time and keeps it when content, source and timestamp are
unchanged (`:1397-1418`).

**One resident per project.** `.membrick/runtime/workspace-owner.lock` gives
one process ownership of `.membrick/memory` (captures and API rows) and
`.membrick/workspace-memory` (project files) (`src/state_paths.rs`). Hooks,
MCP servers and the bindings reach it over a local IPC stream that carries the
same HTTP routes as the optional TCP listener (`src/local_ipc.rs`). Writes go
to a staged journal and publish every 250 ms or 512 documents; a checkpoint
every 30 s reclaims the journal (`src/bin/server.rs:66-74`,
`src/memory_api/staged.rs`).

**Background work.** A transcript-capture worker drains queued hook captures
with a per-session cursor (`src/memory_api/transcript_capture.rs`). A
key-phrase worker runs a spaCy subprocess and fails open when Python is
absent.

### Deployment and ergonomics

`cargo install`, a PyPI wheel or an npm package installs one binary; nothing
else is required to store and retrieve. `Cargo.lock`, `uv.lock` and the Node
`package-lock.json` are tracked. spaCy is optional. No API key is needed. The
HTTP server binds loopback unless `--allow-non-loopback` or `server.toml`
says otherwise, and that option requires a token or JWT
(`src/bin/server.rs:2160-2165`). `records.json` is readable by hand, and a
dashboard shows stores, providers and search reviews.

## 4. Essential Implementation Paths

**Capture (hooks).** `PreCompact`, `Stop`, `SessionEnd` and `SubagentStop`
submit the transcript slice since the last capture to the resident's queue.
`build_capture_documents` writes one turn document of *"Message N [role]"*
blocks, tool inputs capped at 1,000 bytes and outputs at 2,000, each line
checked against eleven credential markers and private-key blocks
(`src/integrations/claude_code/hooks/mod.rs:603-689`, `:728-756`, `:815-853`;
`src/integrations/capture_text.rs:25-27`). It sets `semantic_scope` to
`project:{id}`, so turns from different sessions meet on a chain (`:660-661`).
A `session-context` document links the turn.

**Capture (API).** `MemoryService` validates ids, rejects a reused
`request_id` with different content, and writes one document per message with
`memory_user_id`, `request_id`, a fingerprint and optional `expires_at_ms` and
`supersedes_id` filters (`src/memory_api.rs:1367`). MCP `add_memory` uses the
fixed user `"mcp"` and accepts `supersedes_id`.

**Refresh.** `prepare_pending_changes` rebuilds records for changed documents,
drops removed ones, rebuilds the temporal fact table and updates semantic
relations incrementally.

**Retrieval.** Hooks call `search_hook_documents_with_backend`, which asks the
resident for 15 hits, drops conflicted ones, and keeps five
(`src/integrations/mcp_tools.rs:583-655`, `:954-976`; hooks
`:383-428`). MCP search and the HTTP server call the API search. All reach
`execute_prepared_on_snapshot_parts`, where filters and semantic suppression
are intersected before ranking (`src/pipeline/persistence.rs:204-206`).

**Injection.** The hook formats up to five excerpts of at most 800 bytes
within 8,000 bytes, each with source, type, capture time, *"Memory status"*
and relation evidence (`src/integrations/claude_code/hooks/mod.rs:474`).

**Correction.** `delete`, `supersede` and `expire` act on owned rows
(`src/memory_api.rs:2226-2322`). `enrich_doc` attaches an explicit
supersession to any document in the same backing store and semantic scope,
given its source hash (`src/memory_api/enrich.rs:143-186`).

## 5. Memory Data Model

`SourceDocument` carries `doc_id`, `source`, `content`, `concept`, `group_id`,
`headings`, `links`, `timestamp`, `author_agent` and a string-to-string
`filters` map. Everything memory-specific is a filter key: `provider`,
`project_id`, `session_id`, `document_type` and `semantic_scope` on captures;
`memory_user_id`, `request_id`, `request_fingerprint`, `expires_at_ms` and
`supersedes_id` on API rows; `membrick_recorded_at` on every document.

**Derived state.** `SemanticClaim` holds subject, predicate, object, evidence
sentence, `effective_at`, scope, an assertion status
(planned, ongoing, completed, negated) and confidence. `SemanticRelation` holds
kind, claim and document ids, confidence, method and evidence.
`DocumentSemanticState` holds the status, `superseded_by`, confidence and
evidence. None of it is authored; all of it is rebuilt from content.

**Scope is a string derived in order.** `semantic_scope` returns an explicit
`semantic_scope` filter; else a session-context key; else `user:` plus
`memory_user_id`; else `capture:{provider}:{project}:{session}` for a provider
capture; else `store` (`src/semantic_relations.rs:1447-1489`). Claude Code and
Codex turns take the first branch at project scope. Gemini CLI, Antigravity
and OpenClaw captures take the capture branch, so their sessions never chain
(`captured_session_claims_do_not_chain_across_sessions`, `:2053`).

**Temporal facts.** `TemporalFact` has `valid_from`, `valid_to`, `is_latest`
and `recorded_at`, documented as the time the fact entered the store and
distinct from valid time (`src/temporal_fact.rs:23-50`). `valid_from` is the
evidence date; `recorded_at` comes from `membrick_recorded_at`. `ingest_fact`
closes `valid_to` when a later fact changes value, and `as_known_at` rebuilds
validity from the facts recorded by a cutoff (`:315-374`, `:399-430`).

## 6. Retrieval Mechanics

Lexical retrieval is Tantivy BM25 over sections and chunks, with sparse entity
and term tables, query expansion, a BART subword tokenizer, and temporal
scoring whose window depends on the query's inferred tense. The hooks and MCP
use a segmented layout that routes each query to the most distinctive
segments.

**Suppression happens before ranking.** `semantic_allowed_doc_ids` returns
every document not `Superseded`, intersected with the caller's filter set
before the index is queried (`src/query_plan.rs:246-273`). The API's
`is_visible` check for expiry and API supersession runs the same way when
either feature is in use (`src/memory_api/search.rs:217-238`), and
`expired_high_ranked_memory_does_not_consume_top_k_slot` asserts it.

**The history switch is word matching.** `is_historical_query` looks for 14
markers such as *"history"* or *"timeline"* in a word window and, when one
matches, disables suppression and relabels superseded hits `Historical`
(`src/semantic_relations.rs:1740-1769`).

**What the agent sees differs by path.** MCP search returns
`semantic_status`, `superseded_by`, relation evidence and per-claim states for
each hit (`src/integrations/mcp_tools.rs:860-905`). The hook drops conflicted
hits before formatting and labels the rest with their status. A hook that
fetched 15 hits can therefore inject fewer than five when most are
conflicted; the injected block does not say how many were dropped.

**Failure mode.** The hook query is what the person typed, stripped of
injected memory blocks (`src/integrations/capture_text.rs:106`). A question
about a superseded decision that does not read as historical retrieves the
replacement alone.

## 7. Write Mechanics

Hook capture is automatic and model-free: every message since the prior
capture is stored in source order, with bounded tool blocks. A line containing
a credential marker is replaced with `[REDACTED]`. Nothing extracts facts or
deduplicates across turns.

Explicit writes are `add_memory` (MCP), `/add` and `/add/batch` (HTTP) and the
bindings. In the resident they go through the staged writer, which journals
them, answers with an adjudication receipt, and publishes them on the next
cycle (`src/bin/server_writer.rs:257-330`).

**Updates and deletes.** The API `update` replaces content under the same id.
`delete` removes the row and rebuilds the API supersession set, so a deleted
replacement restores its predecessor at once (`src/memory_api.rs:2226-2264`).
`supersede` sets `supersedes_id` on the replacement. `expire` removes the
caller's expired rows. All four require the row's `memory_user_id` to equal a
non-empty caller id, and MCP `delete_memory` reaches `delete` as user `"mcp"`.

**Enrichment.** `enrich_doc` lets the agent add key phrases, headings, links,
a session conclusion and `supersedes_document_id` to an existing document,
citing evidence and the expected source hash (`src/memory_api/enrich.rs:595`).
It is the only agent verb that can retire a hook-captured turn.

### Operational cost

Hooks run against a budget of 5,000 ms by default, set in
`.membrick/settings.toml` and clamped to 1,000–10,000 ms, with 2 s more for
capture (`src/integrations/hook_settings.rs:5-22`). A capture that outlives
the hook stays in the resident's queue; the cursor advances only after the
write succeeds, and a retry reuses the same document ids
(`src/memory_api/transcript_capture.rs:501`). Injection is bounded at five
records and 8,000 bytes and goes into the hook's `additionalContext`, after
the cached prefix. Every refresh rebuilds the temporal fact table.

## 8. Agent Integration

Installers write hooks, MCP entries and skills per client. The MCP servers
register `search`, `info`, `list_memories`, `add_memory`, `get_memory`,
`delete_memory`, `review_search`, `search_feedback`, `enrich_doc`,
`record_session`, enable, disable and status controls, an updater that tells
the model to ask the person first, and extension tools such as a shared board
(`src/integrations/mcp_tools.rs:1477-1600`). Skills under
`.claude/skills/membrick-*` and `.agents/skills/membrick-*` tell the agent
when to call each.

In the Claude Code adapter, retrieval runs at `SessionStart` with a fixed
query, *"decisions unresolved work failures implemented changes"*, and at
prompt submission, prompt expansion and subagent start; tool hooks do not
retrieve. All providers share one project store, with provider kept per row.
Muse Code's hooks capture without retrieval. The Hermes plugin posts turns to
`/add/batch` and recalls through `/search` under a configured user id
(`src/integrations/hermes/plugin/__init__.py`).

## 9. Reliability, Safety, and Trust

**A captured turn is retired whole or not at all.** Delete cannot reach it,
since captures carry no `memory_user_id`. Inferred supersession marks an
older turn `Conflicted` when a later turn changes one of its claims, and the
hook then removes it from automatic context entirely, with every unchanged
claim it held. `enrich_doc` can retire it outright. The over-suppression
harness counts `Conflicted` as a safe outcome (`src/semantic_audit.rs:1-11`),
which the automatic read path does not.

**Scope.** The API filter is enforced on search, get, list, update, delete and
supersede. An empty `user_id` skips it on search. Under JWT the body's
`user_id` must equal `sub`; under a static token without a tenant id any
holder names any user (`src/bin/server.rs:2068-2090`). Hook search passes no
user key.

**The journals do not cover every write.** `mutations.jsonl` records captures
and API mutations and fails the write when it cannot append. Staged adds write
receipts to `receipts.jsonl` instead, and that append fails open
(`src/memory_api.rs:741`, `src/memory_api/staged.rs:318`). An `enrich_doc`
supersession leaves no record in either.

**Provenance.** Each captured turn keeps provider, project, session and turn
ids. The injected block shows source, type, capture time and status.

Capability marks:

- `scope_enforced` — awarded on the memory API. Agent memory is a physical
  per-project partition with no key on the read.
- `audit_log` — awarded on `mutations.jsonl`, with the two gaps above.
- `negative_eval` — awarded; section 10.
- `trust_state` — `SemanticStatus` withholds (`Superseded` from ranking,
  `Conflicted` from injection), and it is derived from content at every
  refresh rather than held; nothing can set or retain it. `assertion_status`
  is grammatical modality.
- `bitemporal` — `TemporalFact` keeps `valid_from` and `valid_to` from the
  evidence date and `recorded_at` from the ingestion time `IndexStore::upsert`
  stamps, and `as_known_at` rebuilds validity from the facts recorded by a
  cutoff (`src/temporal_fact.rs:23-50`, `:399-430`). Its readers are public
  `MemoryService` methods and tests (`src/memory_api.rs:1070-1140`); no HTTP
  route, MCP tool, binding, hook or retrieval path queries it, so the mark is
  withheld. For a captured turn the two axes coincide.
- `tombstone` — `IndexStore.tombstones` holds removed document ids for the
  incremental rebuild. Re-adding a deleted text restores it.
- `human_review` — writes are live on publication. `review_search`,
  `search_feedback` and `enrich_doc` are agent tools, and the dashboard's
  search-review view displays agent feedback without an approve verb.

### Licence

Apache-2.0 at the root and in `Cargo.toml`. `vendor/lru` carries its own MIT
licence. The BART-base vocabulary and merges in `tokenizers/bart/`, compiled
into the binary (`src/bart_tokenizer.rs:17-19`), ship without a licence or
provenance file beside them.

## 10. Tests, Evals, and Benchmarks

I built and ran nothing; everything below is from reading the tests and
committed results at the pin. CI runs `cargo test --all-targets` with default
features and with `agent-integrations` on pull requests and on pushes to
`main` touching `src/`, `tests/`, `Cargo.toml` or `Cargo.lock`
(`.github/workflows/full-test-matrix.yml:8-43`).

**The negative cases.**
`semantic_policy_hides_automatically_superseded_documents_and_exposes_history`
asserts the replacement ownership file is returned and the old one is not,
then that a *"what changed"* query returns the old one as `Historical`
(`src/internal_tests/integration.rs:57-101`). `cli_supersession.rs` runs the
binary on two retry-policy files and asserts one result and no
`--llm-context` chunk from the old file (`tests/cli_supersession.rs:27-102`).
The API cases assert the replacement alone returns, and that user B's link to
user A's real row leaves it visible (`src/memory_api/tests.rs:1196-1232`,
`:1876-1922`).

**Guards on the edges.**
`reveals_bug_superseded_claim_hides_unrelated_current_content` asserts a
multi-claim document stays visible as `Conflicted`
(`src/internal_tests/integration.rs:104-148`). `semantic_audit.rs` runs every
over-suppression case sequentially and batched, and
`audit_covers_both_directions` fails if no case expects supersession
(`src/semantic_audit.rs:341-364`). `search_cannot_cross_user_boundaries`
asserts a non-empty result before asserting isolation.

**Benchmarks.** The README's LongMemEval-S figures (500 questions, any-hit
Recall@5 96.6%, MRR 88.85%) match
`comparison/results/retrieval-longmemeval-500-2026-10-16-v0.6.1-32abbd6.json`:
I recomputed Recall@5, @10, @20, MRR, NDCG@10 and mean latency from its
per-question rows. They measure retrieval over each question's own haystack,
not hook capture. The README's LoCoMo 78.5% on 1,540 questions has no
committed result file; `docs/benchmark-results.md` reports a different
150-question run.

**Not covered.** No test exercises supersession on a real hook-captured turn
or counts what the hook drops as conflicted.

## 11. For Your Own Build

### Steal

- **Filter before ranking, and put the filter in the one executor every entry
  point reaches.** A hidden document never takes a slot.
- **Invert the filter for history instead of deleting.** A replaced value is
  evidence for *what changed* questions, and a label says so.
- **Queue captures in a process that outlives the hook**, and advance the
  transcript cursor only after the write lands.
- **Test over-suppression as well as leakage**, with a guard that fails when
  the harness stops expecting either.
- **Guard architecture with a test.** `no_store_bypass.rs` makes the single
  service boundary a build failure.

### Avoid

- **Whole-document retirement over records that are never one claim.** Decide
  what unit a supersession retires, and make the capture format produce it.
- **A harness whose definition of safe differs from the read path's.**
  `Conflicted` passes the audit and is removed by the hook.
- **Two write journals with different coverage and failure modes**, and a
  retirement verb in neither.
- **A derived table rebuilt on every write and read only by tests.**

### Fit

This suits a developer using several coding agents on one repository who
wants automatic, local recall of recent turns and of the project's decision
files, with no model call. The current-state machinery pays off on curated
Markdown decisions, one claim per file. On captured turns it acts as a coarse
exclusion. Per-user isolation and correction verbs live on the memory API,
not on what the hooks capture.

## 12. Open Questions

- What share of captured turns end up `Conflicted`, and so absent from
  automatic recall?
- Is `TemporalFactStore` meant for a query path that has not landed?
- Is `receipts.jsonl` meant to stand in for `mutations.jsonl` on staged adds?
- Which run produced the README's LoCoMo figure?

## Appendix: File Index

- **Storage and schema:** `src/source.rs`, `src/pipeline/store.rs`,
  `src/pipeline/persistence.rs`, `src/state_paths.rs`.
- **Current-state policy:** `src/semantic_relations.rs`, `src/query_plan.rs`,
  `src/temporal_fact.rs`, `src/semantic_audit.rs`.
- **Memory API:** `src/memory_api.rs`, `src/memory_api/`, `src/bin/server.rs`,
  `src/bin/server_writer.rs`, `src/bin/server_memory_routes.rs`,
  `src/bin/server_provider_routes.rs`.
- **Hooks:** `src/integrations/claude_code/hooks/mod.rs`,
  `src/integrations/codex/hooks/mod.rs`, `src/integrations/gemini_cli/hooks.rs`,
  `src/integrations/capture_text.rs`, `src/integrations/hook_settings.rs`.
- **MCP:** `src/integrations/mcp_tools.rs`,
  `src/integrations/claude_code/mod.rs`.
- **Tests:** `src/internal_tests/integration.rs`, `tests/cli_supersession.rs`,
  `tests/no_store_bypass.rs`, `src/memory_api/tests.rs`.
- **Benchmarks:** `comparison/results/`, `benchmark/`,
  `src/bin/*benchmark*.rs`.

### Recorded searches

Checked against the checkout at the pinned revision, each with a control that
matches.

- `rg -n 'temporal_facts_as_of|temporal_facts_as_known_at|temporal_timeline|temporal_events_between|temporal_adjacent_pairs_between|temporal_timeline_window_around' . -g '*.rs' -g '*.py' -g '*.js' -g '*.ts' | grep -v -E '^\./src/(pipeline/store|memory_api|temporal_fact)\.rs'` — only `src/memory_api/tests.rs:2610-2612`; control: `rg -n 'temporal_facts_as_known_at' src/memory_api.rs` matches `:1081`.
- `rg -n 'memory_user_id|USER_FILTER' src/integrations/claude_code src/integrations/codex src/memory_api/transcript_capture.rs` — no match: captures carry no user key; control: `rg -n 'USER_FILTER' src/memory_api.rs` matches `:55`.
- `rg -n 'append_mutation_audit|record_capture_mutation|persist_receipts' src/memory_api/enrich.rs` and `rg -n 'append_mutation_audit' src/memory_api/staged.rs src/bin/server_writer.rs` — no match; control: the first pattern over `src/memory_api.rs` matches `:741`, `:788`, `:828`.
- `git grep -n 'merge-base' HEAD -- src` — no match; control: the same search at `a1919f1daac035068aa70311d091ad2a8286fd49` matches `src/integrations/claude_code/hooks/mod.rs:603`.
- `git grep -n -F '78.5%' HEAD` — `README.md:114` and two unrelated tool-call figures in `docs/`; no file under `comparison/results/`; control: `git grep -n -F '96.6%' HEAD -- README.md` matches `:109`.
- `git ls-tree -r --name-only HEAD tokenizers` — `vocab.json` and `merges.txt` only; control: `git ls-tree -r --name-only HEAD vendor/lru` lists `vendor/lru/LICENSE`.
- `git grep -l -i -E 'arxiv|bibtex|@article|@misc|doi\.org' HEAD` — no match; control: `git grep -c 'cff-version' HEAD -- CITATION.cff` returns 1, a software citation.

## History

**2026-12-16** — [`1db28b7b3a6ea9fd8d369d5538fdf3229b650597`](https://github.com/RooAGI/Membrick/commit/1db28b7b3a6ea9fd8d369d5538fdf3229b650597) — head of `main`, a merge dated 11 December 2026 UTC, 394 commits on. The project was renamed Membrick on 13 October 2026. Marks rose from two to three: `audit_log` on `mutations.jsonl`; temporal facts gained a record time that no shipped surface reads, so `bitemporal` is withheld. Upstream fixed expiry after ranking, a deleted replacement hiding its predecessor, both vacuous tests, and capture loss at the hook budget. Hooks label status and drop conflicted hits; branch and ancestry are gone from injection. Screened: 1 auto-run surface (`server.json`), 3 build-time execution points (one real build script), 9 dependency files inside the cooldown, 1 floating range with a lockfile. Nothing installed, built or run.

**2026-09-30** — [`a1919f1daac035068aa70311d091ad2a8286fd49`](https://github.com/RooAGI/Lint-AI/commit/a1919f1daac035068aa70311d091ad2a8286fd49) — first reading, at the head of `main`, a merge dated 30 September 2026 UTC. Two marks, `scope_enforced` and `negative_eval`. Screened before reading: no auto-run surface, 2 build-time execution points (both ordinary modules named `build.rs` under `src/`, not Cargo build scripts), 5 dependency files inside the cooldown — every file in a depth-1 clone dates to the tip — and no unpinned surface reported, although `Cargo.lock` is gitignored. `.claude/skills/lint-ai-memory/SKILL.md` and `INSTALL_FOR_AGENTS.md` were read as data. Nothing installed, built or run.
