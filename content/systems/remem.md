---
title: "remem"
eyebrow: "Never silently pick a side"
description: "A local-first Rust memory server for Claude Code and Codex whose truth projection returns no claim when two surviving claims refute each other."
root: ../..
page_kind: system
source_name: "majiayu000/remem"
source_url: https://github.com/majiayu000/remem
archive_name: "majiayu000--remem"
revision: fb19277ad6e63f4a27adcf736d2a5990691de32f
revision_url: https://github.com/majiayu000/remem/commit/fb19277ad6e63f4a27adcf736d2a5990691de32f
analyzed_at: 2026-12-23
licence: "MIT, in LICENSE and Cargo.toml; no rider against analysis"
size: "406,283 lines of Rust in 1,322 files, 253,069 of them outside test modules under src/; 2,818 tracked files in all"
activity: "1,990 commits from 17 February to 23 December 2026 by 7 author identities, two of which wrote all but 20; release 0.7.25"
tests: "4,732 Rust test functions beside the modules and under tests/, a golden retrieval eval with abstention cases under eval/, and six CI workflows; I ran none of it"
capabilities: "tombstone, trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  tombstone: "value-keyed suppressions applied on the read path | src/migrations/v051_memory_suppressions_feedback.sql:3-36, src/memory/suppression.rs:126-155, :216, src/cli/actions/memory_policy.rs:8-25, src/context/hybrid_context.rs:439-441, src/dream/candidates.rs:32 | `remem memory suppress` writes a durable, revocable row keyed on a memory id or on a value: a `topic_key`, an entity name, or a text pattern matched case-insensitively against title and content. `memory_policy_filter_sql` excludes every memory a live suppression matches, by NOT EXISTS, on the context, search, store and dream-candidate reads, so a memory re-extracted under the same topic key or carrying the same phrase stays out of context | src/memory/service/search.rs:319 and the entity and pattern case in src/memory/suppression.rs. This is the suppressed form: nothing on the save or approval path refuses the value, so the copy is stored and then hidden, and the MCP search and context tools take `include_suppressed`, so the agent can read past it on request"
  trust_state: "stored candidate and memory status, filtered on every read | src/memory/types.rs:192-212, :413, src/memory_candidate/review.rs:212, src/memory/governance.rs:33-40, src/context/hybrid_context.rs:431-437 | `memory_candidates.review_status` holds pending_review, quarantined, approved, rejected, auto_promoted or discarded, and a candidate reaches `memories` only through approval or auto-promotion. `memories.status` holds active, stale, rejected, deleted or archived, and `memory_current_filter_sql` admits only an unexpired `status = 'active'` row on the hybrid context and the other read paths. The `ValidityState` the CurrentTruth projection assigns is computed per read and stored nowhere, so it is not the basis of the mark | src/memory/governance/tests.rs. The agent holds `govern_memory` on MCP and can move a memory to rejected or stale itself"
  bitemporal: "world validity on facts, read on the retrieval path | src/migrations/v013_memory_temporal_facts.sql:23-24, :34-37, :45, src/context/hybrid_context.rs:485-491, src/memory/facts.rs:126-136, :157, src/memory/current_state.rs:327 | `memory_facts` carries `valid_from_epoch` and `valid_to_epoch` beside `created_at_epoch` under a CHECK that the window not run backwards. The hybrid context admits a fact only when its window overlaps the query's, and a supersession closes the old fact at the new fact's `valid_from_epoch` rather than at write time | none read for the overlap. `current_state.rs:327` composes `COALESCE(valid_from_epoch, created_at_epoch)`, so a fact with no world time is filtered on its record time"
  scope_enforced: "owner scope and project set composed into the context and projection reads | src/context/filters.rs:14-38, src/context/hybrid_context.rs:442, src/truth/adapter.rs:28-31, :123-132 | `push_owner_included_filter_indexed` composes `owner_scope = 'repo' AND owner_key IN (paths)`, a `target_project` branch and a legacy project branch that excludes `scope = 'global'` into the hybrid context, and the CurrentTruth adapter writes the same three branches into its own SQL | src/memory/procedure/list.rs:156, `procedure_list_ignores_inactive_and_other_projects`"
  audit_log: "governance transitions recorded as events | src/memory/governance.rs:747-789, :404-436, src/memory/events/write.rs:4-12, src/memory/events/cleanup.rs:17-26 | every `govern_memory` delete, reject or stale, and every web archive or restore, inserts a `memory_governance` event in the transaction that changes the row, holding the memory id, title, previous and new status, reason and actor. The event type is outside `EPHEMERAL_EVENT_TYPES`, so the 30-day cleanup cannot select it, and no UPDATE or DELETE on `events` outside tests reaches it | src/memory/governance/tests.rs. The stream covers status transitions only: saves, updates and supersessions go to `memory_operation_log`, which two paths UPDATE in place, and the MCP actor is a string the caller supplies, defaulting to 'mcp'"
  negative_eval: "a suppressed memory absent from a search that finds it when asked | src/memory/service/search.rs:319-385, src/context/tests/render_poisoning.rs:75 | `search_hides_suppressed_memories_unless_explicitly_included` seeds two matching memories, suppresses one, asserts that the default search omits it and that the same query with `include_suppressed` returns it, so the exclusion cannot pass on an empty result. The poisoning suite panics with 'quarantined observations must not reach candidate generation' | runs under cargo test, and I ran none of it"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory row with an `owner_scope`, a `status` and a `state_key`, plus subject/predicate/object facts carrying a world-time window; claims are projected over both at read time"
  storage: "SQLCipher-encrypted SQLite with sqlite-vec, an immutable `captured_events` evidence ledger, `memory_edges` for typed relations and a versioned migration chain"
  retrieval: "A retrieval router over lexical and vector arms, filtered by status, owner scope and value suppressions, assembled into a context bundle at SessionStart with the CurrentTruth projection's abstentions removed"
  write: "Captured events become candidates in `pending_review`, or `quarantined` when an instruction pattern matches; approval through the CLI or the REST API promotes them, and the planner records add, update, noop or defer in `memory_operation_log`"
  update_delete: "`govern_memory` moves a memory to rejected, stale or deleted under an expected version and logs the transition; supersedes and conflicts are typed edges written by a background pass and a graph bridge, which the projection reads"
  scoping: "`owner_scope` and `owner_key` plus a resolved project set, composed into the context reads and the projection query"
  integration: "Hooks for Claude Code and the Codex CLI, an MCP server, a CLI, a token-gated localhost REST API, and a Codex plugin whose skill tells the agent how to review candidates"
  background: "A dream pass that detects conflicts and writes pairwise conflict edges, session rollups, summarization, a spill queue, and a 30-day cleanup of ephemeral events"
  trust: "Stored `review_status` on candidates and `status` on memories, read as filters; `ValidityState` computed per read, where Contradicted withholds both claims; value suppressions on the read path"
  strengths: "A projection that refuses to rank two claims that refute each other and removes both from the bundle; value-keyed suppressions honoured by the background passes as well as the reads; retention and truth kept on separate enums; and a governance log that records every status transition beside the change"
  risks: "The shipped Codex skill tells the agent to approve candidates with `remem review approve`, and the citation that marks a human confirmation is optional; the agent can reject or stale memories over MCP; suppression hides a value without refusing it; and the per-write operation log is updated in place"
---
## 1. Executive Summary

remem is a local-first memory server for Claude Code and the OpenAI Codex CLI.
It is written in Rust over one SQLCipher-encrypted SQLite file, and it reaches
agents through hooks, MCP, a CLI and a localhost REST API.

**Six marks:** `tombstone`, `trust_state`, `bitemporal`, `scope_enforced`,
`audit_log` and `negative_eval`. `human_review` is withheld.

The centre of the design is a read-side projection called CurrentTruth. Its
header states the question it answers: *"as of a given time, within a given
scope, which claims does the system currently consider true, which conflict, and
what evidence supports each conclusion?"* It is deterministic, it never writes,
and it *"never lets model-generated enrichment or stored confidence numbers
decide truth."* When two surviving claims refute each other it returns
`claim: None` with `validity: Contradicted`, under the comment *"never silently
pick a side,"* and the context bundle then drops both memories rather than
showing either.

The weakness is in who approves. Candidates wait in `pending_review`, and the
Codex plugin's own skill tells the agent to run `remem review approve <id>`. A
citation of the user's confirming message is checked when it is given, and an
approval without one goes through. Correction is also on the agent's surface:
`govern_memory` lets it reject, stale or delete a memory over MCP.

## 2. Mental Model

Nothing an agent produces becomes memory directly. Hooks capture events into the
`captured_events` ledger, and extraction turns them into candidates whose
`review_status` defaults to `pending_review`. A candidate whose text matches an
instruction pattern is `quarantined` instead, and an agent-facing save cannot
acknowledge the pattern. Approval moves a candidate into `memories` with
`status = 'active'`. Every read admits only active, unexpired rows in the
caller's owner scope, and none that a live suppression matches.

A memory stops being believed in three ways, and they sit at different layers.
`govern_memory` changes the stored status to `rejected`, `stale` or `deleted`,
and records the transition as an event. A suppression hides any memory carrying
a given topic key, entity or phrase, including one extracted later. The
CurrentTruth projection withholds both sides of a refutes conflict on each read,
and stores nothing.

Storage posture and epistemic posture are separate axes, and the code says so:
`RetentionState` carries the comment *"`Archived` does not mean false."*

```mermaid
%% caption: captured events become candidates in pending_review or quarantined; a person at the CLI, any holder of the REST token, or the agent following the shipped skill can approve, with an optional citation of a user message; active memories pass status, owner-scope and suppression filters on every read; govern_memory moves a memory to rejected, stale or deleted and logs the transition; the CurrentTruth projection drops both sides of a refutes conflict from the bundle
flowchart TD
    EV[("captured_events<br/>evidence ledger")] --> CAND["memory_candidates<br/>pending_review<br/>or quarantined"]

    subgraph APPROVERS["who can approve"]
        direction TB
        A1["remem review approve<br/>a person, or the agent<br/>the Codex skill directs"]
        A2["REST candidates/id/approve<br/>any holder of the token"]
        A1 ~~~ A2
    end
    CAND --> APPROVERS

    APPROVERS --> CITE{"--confirmed-by-event<br/>given?"}
    CITE -->|"user prompt, same<br/>project, within 2 h"| ATT["attested approval"]
    CITE -->|"absent"| UNATT["unattested approval<br/>below-floor rows<br/>kept out of context"]
    ATT --> MEM
    UNATT --> MEM

    MEM[("memories<br/>status = 'active'<br/>owner_scope · owner_key")]
    MEM -->|"govern_memory<br/>MCP, CLI or REST"| GOV["rejected · stale<br/>deleted · archived"]
    GOV --> AUD[("events: memory_governance<br/>old and new status<br/>reason · actor")]

    MEM --> READ["every read:<br/>status and expiry<br/>owner and project<br/>NOT EXISTS suppression"]
    SUP[("memory_suppressions<br/>memory · topic_key<br/>entity · pattern")] --> READ

    READ --> PROJ{"CurrentTruth<br/>computed per read"}
    PROJ -->|"survivors refute<br/>each other"| ABST["claim = None<br/>both memories<br/>dropped"]
    PROJ -->|"one winner"| BUNDLE["context bundle<br/>with the reason<br/>the winner won"]
    ABST --> BUNDLE
```

## 3. Architecture

One binary, `remem`, does everything. `remem install --target <host>` sets up
the integration for Claude Code or Codex. The hooks run the binary once per
event, and the MCP server is the same binary over stdio (`rmcp`). `remem api --port 5567` serves the REST API (`axum`) on `127.0.0.1`
behind a bearer token kept in `~/.remem/.api-token`. The store is SQLite through
`rusqlite` with vendored SQLCipher, plus `sqlite-vec` for the vector arm and an
optional local embedder (`fastembed` over `ort`). The README is plain about what
the encryption protects: the key file sits beside the database, so it guards a
copied database file and not anyone acting as the user.

Background work runs from the same binary: a dream pass that writes conflict
edges, session rollups, summarization, a spill queue, and maintenance that
deletes ephemeral events older than 30 days (`src/memory/events/cleanup.rs`).
There is no server to keep running beyond the optional REST API.

## 4. Essential Implementation Paths

**The refusal.** In `src/truth/projection.rs:271-299`, a refutes relation
between two survivors returns a `CurrentTruthView` with `claim: None`,
`validity: ValidityState::Contradicted`, both claims under `conflicting_claims`,
and `selected_reason: TruthSelectionReason::UnresolvedConflict`.
`abstained_memory_ids` (`src/context_bundle/current_truth.rs:67-80`) collects
the memories behind every such view, and `src/context/render.rs:549` and
`src/context/bundle_candidates.rs:341` exclude them from the bundle.

**The ladder.** `src/truth/types.rs:149-159` lists five reasons in order:
`OnlySurvivingClaim`, `ExplicitSupersedes`, `VerifiedEvidencePreferred`,
`MostRecent` and `UnresolvedConflict`. Every projection carries the one that
applied.

**The conflict producers.** `src/dream/conflict.rs:60` and
`src/graph_candidate/conflict_bridge.rs:48` both call
`insert_pairwise_conflict_edges`. It writes `conflicts` edges carrying evidence
event ids, a source operation id, a confidence and a reason, and
`src/truth/adapter.rs:539` maps the edge type to `ClaimRelationKind::Refutes`.

**The read filter.** `src/context/hybrid_context.rs:431-442` composes three
predicates onto every memory read: `memory_current_filter_sql` (active and
unexpired, `src/memory/types.rs:200-212`), `memory_policy_filter_sql` (no live
suppression matches, `src/memory/suppression.rs:126-155`), and the owner-scope
branches from `src/context/filters.rs:29-38`.

**The approval.** `approve_candidate_cited` (`src/memory_candidate/review/attestation.rs:226-243`)
is the single entry point for the CLI and both REST approve routes. The actor it
records is `default_review_actor`: `REMEM_REVIEW_ACTOR`, else `$USER`, else
`cli` (`src/memory_candidate/review.rs:106-112`).

**The governance write.** `govern_memories` (`src/memory/governance.rs:488`)
updates `memories.status` under an expected version and calls
`insert_audit_event` (`:747-789`) inside the same transaction.

## 5. Memory Data Model

`memories` carry `owner_scope`, `owner_key`, `status`, `state_key_id` and
`expires_at_epoch`. `memory_candidates` carry `review_status` with
`DEFAULT 'pending_review'` (`src/memory/types.rs:413`), a risk class, a
confidence and the evidence event ids. `memory_facts` are
subject/predicate/object with `valid_from_epoch` and `valid_to_epoch` under a
CHECK that the window not run backwards, indexed as
`(project, subject, predicate, valid_from_epoch, valid_to_epoch)`.
`captured_events` is the evidence ledger the projection cites.

`memory_suppressions` (`src/migrations/v051_memory_suppressions_feedback.sql:3-36`)
has `target_kind` in `memory`, `user_claim`, `user_candidate`, `topic_key`,
`entity`, `pattern` and `summary`. CHECK constraints require an id for the first
three kinds and a value for the next three, and `status` is `active` or
`revoked`, with a reason and an actor on every row. `memory_feedback` sits
beside it and records relevance verdicts without changing anything.

Relations between claims come in five kinds: `Supports`, `Refutes`,
`Supersedes`, `DerivedFrom` and `AppliesTo`. They are projected from
`memory_edges`, trusted `graph_edges`, and
`user_context_claims.supersedes_claim_id`.

## 6. Retrieval Mechanics

A retrieval router runs lexical (FTS5) and vector (`sqlite-vec`) arms and
assembles a context bundle at SessionStart and at prompt submit. Every arm reads
through the same three predicates: status, owner scope and suppression. A
below-floor memory is admitted only when a deterministic proof shows it came
from a chat-confirmed single approval whose cited event still satisfies the
rules (`src/memory_candidate/chat_confirmation_proof.rs:35-51`). The
CurrentTruth projection then runs over the admitted claims, and its abstentions
are subtracted from the bundle.

Fact reads admit a fact only when its world window overlaps the query's
(`src/context/hybrid_context.rs:485-491`). `src/memory/current_state.rs:327`
falls back to record time where no world time was supplied.

## 7. Write Mechanics

Writes do not block the agent on review. A hook-captured event is written at
once. Extraction turns events into candidates, and a candidate is retrievable
only after approval or auto-promotion. A direct `save_memory` over MCP goes
through the same activation route classified as `McpAgent`, with source trust
`ExternalContent` and provenance `mcp:agent-unattested`
(`src/memory/service/save/activation.rs:20-48`). Text that matches an
instruction pattern is refused: *"agent-facing save_memory cannot issue human
instruction-pattern acknowledgement"* (`src/memory/service/save.rs:410-418`).

The planner records each write decision in `memory_operation_log`, with the
actor, the planner version, the candidate and memory ids, the superseded and
conflicting ids, and a reason for a noop or a defer. Scope cleanup later updates
those rows in place to attach an activation id and a receipt
(`src/memory/scope_cleanup/plan.rs:285`, `receipt.rs:15`). No background pass
rewrites the whole store. The dream pass adds edges, and cleanup deletes
ephemeral events only.

## 8. Agent Integration

Hooks for Claude Code and Codex capture events and inject the bundle. The MCP
server registers fifteen tools across `src/mcp/server/*_tools.rs`. Most are
read-only. The mutating ones are `save_memory`, `govern_memory` (delete, reject
or mark stale, with `dry_run`, `confirm_destructive`, a reason and
`expected_versions`), and a workstream update. No MCP tool approves a candidate.

Approval sits on two other surfaces. The CLI carries `Commands::Review` and
`Commands::GraphReview` (`src/cli/dispatch.rs:121-122`). The REST API carries
`/api/v1/candidates/{id}/approve`, `/reject` and `/edit`, plus versioned
`/review/` variants (`src/api/server.rs:42-61`), behind the bearer-token
middleware. The Codex plugin at `plugins/remem/skills/remem/SKILL.md:43-59`
tells the agent how to use the first of them: list the candidates, show the user
each one, and *"approve only after the user explicitly confirms in their own
message, then cite that message"* with `--confirmed-by-event`.

## 9. Reliability, Safety, and Trust

**`trust_state`.** Two stored fields carry it. `memory_candidates.review_status`
holds a candidate out of memory until approval. `memories.status` takes
`rejected`, `stale`, `deleted` or `archived`, and the read paths admit only
`active`. `ValidityState`, with Current, Superseded, Contradicted, Stale,
Expired and Unknown, is the richer vocabulary. It is computed by the projection
on every read and stored nowhere, and on its own it would not carry the mark.

**`tombstone`, in its suppressed form.** A suppression on a `topic_key`, an
entity or a phrase is keyed on the value, outlives the memory it was written
against, and is applied by NOT EXISTS on the context, search, store and dream
reads. A later extraction that reasserts the value is stored, then hidden. The
write path never consults it, so the copy accumulates. The agent's search and
context tools take `include_suppressed`, so the suppression governs what is
injected rather than what the agent may look up. The writer is
`remem memory suppress`, and no MCP tool creates one.

**`bitemporal`.** `valid_from_epoch` and `valid_to_epoch` against
`created_at_epoch`, constrained, indexed, read on the retrieval path, and closed
by a supersession at the new fact's world time (`src/memory/facts.rs:157`).

**`scope_enforced`.** `owner_scope` and `owner_key`, with a resolved project set,
are composed into the context reads and the projection query by one helper each.

**`audit_log`.** Every governance transition writes a `memory_governance` event
inside the transaction that changes the row. The cleanup that deletes events
selects only the seven ephemeral types, so these rows survive. The log covers
transitions only. Saves and supersessions go to `memory_operation_log`, which is
updated in place. The actor on an MCP transition is whatever the caller passed,
or `mcp`.

**`human_review` is withheld.** The queue is real and the default is in the
column, but the approver is whoever runs the verb. The shipped skill directs the
agent to run `remem review approve`. The REST approve routes accept any holder
of the token, which sits in the user's home directory. Nothing at either surface
checks that a person is present: there is no terminal check and no principal
beyond `$USER`. The citation is the project's answer, and its own module header
states the limit: *"The citation shows the user said something in that project
at that time, not which candidates they meant."* It is also optional.
*"An approval without `--confirmed-by-event` still works,"* and only
below-floor memories stay out of context when it is missing.

## 10. Tests, Evals, and Benchmarks

The suite is large and sits beside the modules: 4,732 Rust test functions, plus
`tests/` at the root (`e2e_eval.rs`, `benchmark.rs`, `api_public.rs` and others)
and six workflows under `.github/workflows/`. I installed nothing and ran
nothing. Six manifests sit inside the seven-day cooldown.

The must-not cases that earn `negative_eval` are about retrieval.
`search_hides_suppressed_memories_unless_explicitly_included`
(`src/memory/service/search.rs:319-385`) suppresses one of two matching memories
and asserts that the default search omits it. It then asserts that the same
query with `include_suppressed` returns it, which is the control that keeps the
exclusion from passing on an empty result. `src/context/tests/render_poisoning.rs:75`
panics with *"quarantined observations must not reach candidate generation"*.
`src/context/tests/current_truth_activation.rs:557` drives the projection through
a seeded `("conflicts", 75, 76)` edge.

`eval/` holds a golden retrieval fixture, `golden.json`, run by `remem eval`,
whose metrics include abstention on no-answer and false-premise queries. It also
holds a LoCoMo harness with committed results, which its README calls
*"informational-only"*. No paper is cited in the README or `docs/`.

## 11. For Your Own Build

### Steal

- **Return no answer when two survivors refute each other, and drop both from
  the bundle.** Ranking a contradiction produces a confident wrong answer.
  Withholding both gives the agent nothing to repeat.
- **Name the reason the winner won.** You can argue with a projection that says
  `ExplicitSupersedes` rather than `MostRecent`. You cannot argue with one that
  returns only the winner.
- **Key a suppression on the value and apply it in the background passes too.**
  `src/dream/candidates.rs:32` applies the same filter as the reads, so
  consolidation cannot merge a suppressed memory back into view.
- **Keep retention and truth on separate enums, and say why in the type.**
- **Log the governance transition in the transaction that makes it.** The
  event cannot exist without the change, nor the change without the event.

### Avoid

- **A skill that tells the agent to approve.** A review queue whose verb the
  producer is instructed to run reviews nothing. A citation that is optional and
  does not name the candidates does not change that.
- **Giving the agent the reject verb without a person in the loop.**
  `govern_memory` is careful, with versions, a dry run and a reason. But the
  agent can still mark a true memory rejected, and the log will name it `mcp`.
- **Updating rows in the per-write log.** `memory_operation_log` has the content
  an audit wants and two `UPDATE` paths.

### Fit

Take it if you want per-project memory for Claude Code or Codex on one machine
and can live with a large, fast-moving Rust codebase: 97 schema migrations,
a specification for most changes, and two authors writing nearly every commit. The contradiction policy and the suppression filter are worth reading even
if you take nothing else. If what you need is a person's sign-off on what the
agent believes, look elsewhere or change the skill: the gate here is a
convention, not a check.

## 12. Open Questions

- Is the chat citation meant to become required for a single approval, or to
  stay advisory? The spec under `docs/specs/attested-human-review/` is where
  that decision would be written.
- Should a suppression on a pattern also be consulted at save time, so a phrase
  the user suppressed is refused rather than stored and hidden?
- Could the activation receipt be a second row in `memory_operation_log`, so the
  table becomes append-only?
- `COALESCE(valid_from_epoch, created_at_epoch)` turns a missing world time into
  record time. Which extraction paths supply world time?

## Appendix: File Index

| Path | What it holds |
| --- | --- |
| `src/truth.rs` | the projection's contract, stated in its module header |
| `src/truth/projection.rs` | the resolution ladder and the refusal to pick a side |
| `src/truth/types.rs` | `ValidityState`, `RetentionState`, `ClaimRelationKind`, `TruthSelectionReason` |
| `src/truth/adapter.rs` | the scope-composed claim query and the `conflicts` → `Refutes` mapping |
| `src/context_bundle/current_truth.rs` | `abstained_memory_ids`, which removes contradicted memories from the bundle |
| `src/context/hybrid_context.rs` | the composed status, suppression, owner and world-window predicates |
| `src/context/filters.rs` | the owner-scope SQL |
| `src/memory/suppression.rs` | `memory_policy_filter_sql`, `create_suppression` |
| `src/memory/governance.rs` | `govern_memories` and the `memory_governance` audit events |
| `src/memory/events/cleanup.rs` | the 30-day cleanup and its ephemeral-only predicate |
| `src/memory_candidate/review.rs`, `review/attestation.rs` | the review queue, the approval entry point, the citation rules |
| `src/memory/service/save/activation.rs` | caller classes and their trust and provenance |
| `src/mcp/server/write_tools.rs` | `save_memory` and `govern_memory` |
| `src/api/server.rs`, `src/api/auth.rs` | the REST routes and the bearer-token middleware |
| `plugins/remem/skills/remem/SKILL.md` | the skill that tells the agent how to approve |
| `src/migrations/v013_memory_temporal_facts.sql` | the validity columns, their CHECK and their index |
| `src/migrations/v051_memory_suppressions_feedback.sql` | the suppression and feedback tables |
| `src/migrations/v024_memory_operation_log.sql` | the per-write explanation layer |

## Appendix: Recorded Searches

Run from the root of the checkout at the pinned commit.

| Claim | Command | Result at this pin |
| --- | --- | --- |
| No MCP tool approves a candidate | `grep -n -A3 '#\[tool(' src/mcp/server/*_tools.rs \| grep -i description`; control: the same pipeline finds `govern_memory` | Fifteen tools; the mutating ones are `save_memory`, `govern_memory` and a workstream update |
| The shipped skill directs the agent to approve | `grep -n 'remem review approve' plugins/remem/skills/remem/SKILL.md` | Line 51 |
| Nothing checks for an interactive terminal on the review path | `git grep -n -E 'is_terminal\|isatty' -- 'src/*.rs'` | Only `confirm_batch` in `src/cli/actions/review.rs:309`, for batch approvals, and the hook stdin reader |
| Conflict edges have live producers | `git grep -n insert_pairwise_conflict_edges -- src/dream src/graph_candidate` | `src/dream/conflict.rs:60`, `src/graph_candidate/conflict_bridge.rs:48` |
| The operation log is updated in place | `git grep -n -E 'UPDATE memory_operation_log' -- 'src/*.rs'` | `scope_cleanup/plan.rs:285`, `scope_cleanup/receipt.rs:15` |
| Governance events are never updated or deleted outside tests | `git grep -n -E 'UPDATE events\|DELETE FROM events' -- 'src/*.rs'`; control: `git grep -n 'INSERT INTO events' -- src/memory/governance.rs` returns two | Cleanup at `src/memory/events/cleanup.rs:42`, limited to ephemeral types; three UPDATEs, all in test code |
| No save or approval path consults suppressions | `git grep -n -E 'suppress' -- src/memory/service/save.rs src/memory/service/save src/memory_candidate src/memory/store/write.rs`; control: the same search over `src/memory/store` returns `read.rs:54` | Nothing |
| The validity window is read, not only declared | `git grep -n valid_from_epoch -- 'src/*.rs' \| grep -E '<=\|>='` | `context/hybrid_context.rs:490`, `memory/current_state.rs:327`, `:365` and the doctor |
| No paper is cited | `git grep -n -i -E 'arxiv\|bibtex\|doi\.org' -- README.md docs`; control: `git grep -n -i citation -- docs/ARCHITECTURE.md` returns lines | Nothing |
| The licence carries no rider | `head -3 LICENSE`; `grep -n -i -E 'may not\|prohibit' LICENSE` | Stock MIT, no match |

## History

**2026-12-23** — [`fb19277ad6e63f4a27adcf736d2a5990691de32f`](https://github.com/majiayu000/remem/commit/fb19277ad6e63f4a27adcf736d2a5990691de32f) — 293 commits past the previous pin. `human_review` is withdrawn: commit [`40b999263daa19cd1d32786766298b95dd0d2ef1`](https://github.com/majiayu000/remem/commit/40b999263daa19cd1d32786766298b95dd0d2ef1) (4 December) added chat-confirmed approvals and a skill line telling the agent to run `remem review approve`, and the REST approve routes, present at the first pin too, accept any token holder ([section 9](#9-reliability-safety-and-trust)). `tombstone` and `audit_log` are added. Value-keyed suppressions were applied on the read path at both pins and had been missed. The governance event stream is the audit. `trust_state` rests on the stored `review_status` and `memories.status`, not on the per-read `ValidityState`. Screened first: one auto-run surface, two build-time execution points, six manifests inside the cooldown, one floating range. Nothing installed or run.

'''

**2026-09-20** — [`335bb29440e829b233e2ae0302ca6f9710300e4c`](https://github.com/majiayu000/remem/commit/335bb29440e829b233e2ae0302ca6f9710300e4c) — first reading, at roughly 2,400 files. Screened before reading: one auto-run surface, two build-time execution points, three manifests inside the seven-day cooldown and no unpinned surface; nothing was installed and nothing was run, so the committed `eval/` harness and benchmark were read rather than executed. MIT. Five marks: `trust_state`, `bitemporal`, `scope_enforced`, `human_review` and `negative_eval`. `human_review` rests on reach rather than on a gate — candidates default to `pending_review` in the schema and the only surface that drains the queue is a terminal command the MCP tool list does not carry. `audit_log` is withheld over a per-write log with the right content and two in-place `UPDATE` paths, and `tombstone` over relations keyed on record pairs rather than on the value; each withholding rests on a search recorded in the appendix.
