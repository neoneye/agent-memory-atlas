---
title: "ELIOT Memory OS"
eyebrow: "A promotion checked field by field against its own receipt"
description: "A Rust memory control plane over SurrealDB whose claim cards leave candidacy only through a human-operator profile, re-checked against the write receipt."
root: ../..
page_kind: system
source_name: "UnknownAlienHuman/eliot-memory-os"
source_url: https://github.com/UnknownAlienHuman/eliot-memory-os
archive_name: "UnknownAlienHuman--eliot-memory-os"
revision: 1c19f33dbd8ca5278cea283ccecfaa073b9f8ac9
revision_url: https://github.com/UnknownAlienHuman/eliot-memory-os/commit/1c19f33dbd8ca5278cea283ccecfaa073b9f8ac9
analyzed_at: 2026-12-16
licence: "MIT in LICENSE, agreeing with the workspace Cargo.toml; the Claude Desktop bundle's licence note says MIT OR Apache-2.0; the SurrealDB 3.1.4 server it runs is BSL-1.1"
size: "2,638,669 lines of Rust in 2,472 files across crates/ and bins/, 1,979,966 of them in twenty directories under crates/ (1,172,006 lines at the first reading's pin, 905dbe6, by the same count); crates/kernel holds 426,718, crates/smart 377,873 and crates/governor 165,096"
activity: "5,357 commits from 21 July to 5 November 2026, 3,465 of them after 3590b34 and 2,960 in September; the last change to a Rust file is dated 11 October 2026, and the commits after it are V3 documentation; workspace version 0.1.0, no release tag"
tests: "10,098 #[test] and #[tokio::test] attributes under crates/ (6,142 at 905dbe6 by the same count), 12,688 across the tree; the live-store suites return early unless four ELIOT_TEST_SURREAL_* variables are set, and no CI workflow sets them"
capabilities: "trust_state, scope_enforced, audit_log"
capability_evidence:
  trust_state: "claim store (eliot-store) — epistemic status on claim_card, filtered by the context-packet compiler | crates/eliot-types/src/memory.rs:44-54, crates/eliot-engine/src/context.rs:438-468, :2812-2821, :1529-1534, crates/eliot-store/src/canonical_store.rs:893-897 | `EpistemicStatus` has nine values. `is_admissible_packet_claim_status` admits Verified, Supported, Candidate, Observed and Unknown, so a Contested, Superseded, Stale or Rejected claim is dropped before bucketing in `compile_unfinalized_with_cues`, which the MCP tool `eliot_compile_packet_l3` reaches through `ContextCompiler::compile_plan`; `resolve_memory_applicability` takes Verified claims only. Candidate is written by `dispatch_observe` and `dispatch_agent_candidate_submit`, Supported by `admit_claim_support`, Verified by the operator promotion and the completion proof | unknown"
  scope_enforced: "claim store (eliot-store) — project id on every row, applied in the recall and fetch queries | crates/eliot-store/src/surql/load_recall_candidates.surql:48-53, crates/eliot-app/src/mcp_stdio/dispatch.rs:352-377 | every arm of `load_recall_candidates.surql` selects `WHERE project_id = $project_id` before ranking, and `enforce_bound_tool_scope` fills the bound project into an omitted argument and refuses a different one with PROJECT_SCOPE_MISMATCH for a Governor-bound host session | crates/eliot-store/tests/memory_retrieval.rs:525-548 (live SurrealDB only), crates/eliot-app/src/mcp_stdio/protocol_tests.rs:43-53"
  audit_log: "claim store (eliot-store) — one memory_transition and one write_receipt row per write, in the transaction that writes claim_card | crates/eliot-store/src/surql/apply_write_envelope.surql:1, :446, :538-547, :566-597 | `apply_write_envelope.surql` opens `BEGIN TRANSACTION`, is the only SurrealQL that writes `claim_card`, and in the same transaction upserts `memory_transition` and `write_receipt` keyed on the write id, carrying command kind, project, task, scope, revision, sequence and the ids it created; no SurrealQL or Rust in `crates/eliot-store` updates or deletes either table. The rows record that a write happened, not the claim text it replaced | unknown"
stack_storage: "graph, kv"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A claim card with a nine-value epistemic status, an eleven-value lifecycle status, a statement, a payload, a write id and a memory revision; beneath it evidence atoms, tool observations, source snapshots and verification runs"
  storage: "SurrealDB 3.1.4 for canonical state — `claim_card`, `evidence_atom`, `tool_observation`, `source_snapshot`, `verification_run`, `write_receipt`, `memory_transition`, `canonical_record` — every table SCHEMALESS, behind a redb control write-ahead log holding pending writes, failed writes and dead letters"
  retrieval: "Keyword recall over a multi-kind projection filtered by project and lifecycle before ranking, exact L2 fetch by handle, and an L3 context packet that drops Contested, Superseded, Stale and Rejected claims and buckets the rest by status"
  write: "Typed semantic commands admitted by `WriteAdmissionService`, submitted to a single writer actor through the control WAL, and applied in one SurrealDB transaction that also writes a write receipt and a memory transition"
  update_delete: "A claim card is replaced by upsert on its id; an operator reject, demote or archive is a state-transition record; the lifecycle enum names Forgotten, HardDeleted and Deleted, and only Active is constructed outside tests"
  scoping: "Project id and task id on every record, applied as a predicate in every recall arm; a Governor-bound host session has its project filled in and a different explicit project refused"
  integration: "A stdio MCP facade over Windows named-pipe IPC with thirteen access profiles, each a fixed tool list; a Claude Code plugin with hooks and an agent bridge; a .NET operator app that connects as human_operator"
  background: "A governor crate of 165,096 lines, cognitive projection outboxes, a search outbox written in the same transaction as each write, restart windows and runtime checkpoints"
  trust: "Epistemic status filtered at context assembly; candidate promotion only from the human_operator profile with a Reviewer lease, re-verified against its receipt; a completion proof writes Verified decisions behind a git-lineage gate"
  strengths: "A candidate claim leaves candidacy through one verb that no agent profile is offered, and the promotion is re-read afterwards against its own receipt — status, write id, both flags, the cognitive run, call, number, host, session and body hash, and a verification run whose authority must read human_operator. Scope is a predicate in every recall arm rather than a tag. The architecture auditor has three dispositions, and tracked debt is malformed without a positive issue number, a reason and a removal condition"
  risks: "The project's README designates this code V1/V2 donor material for a V3 that exists only as documentation, and no Rust file changed after 11 October 2026. Every table in `crates/eliot-store`'s SurrealQL is SCHEMALESS, so the status vocabularies are Rust enums over free strings. The two status axes overlap on Superseded and Stale. The live-store test suites skip themselves unless four environment variables are set, and nothing in the tree sets them"
---

## 1. Executive Summary

ELIOT Memory OS is a Rust memory control plane for coding agents: claim cards
in SurrealDB, written through a single-writer actor and a redb write-ahead log,
read back as keyword recall and a compiled context packet. Its strongest idea
is the candidate path — an agent's observation is stored as `Candidate`, only
the human-operator MCP profile can promote it, and the promotion is re-checked
against its write receipt. Its weakness is status: the project's own README
calls this code donor material for a V3 that has no runtime yet.

The README at this pin opens *"The V3 documentation baseline is on `main`; it
is not a released runtime"* and calls the V1/V2 source *"retained as donor
material"*. The V3 implementation guide names `bins/eliot-v3` as the planned
runtime and says *"It does not exist yet"* (`docs/v3/IMPLEMENTATION.md:1476-1482`).
So this report reads the donor code, which is the only code in the tree. The
last change to a Rust file is dated 11 October 2026.

A claim carries two status fields. `EpistemicStatus` — `Observed`,
`Candidate`, `Supported`, `Verified`, `Contested`, `Superseded`, `Stale`,
`Rejected`, `Unknown` — says how well founded it is. `LifecycleStatus` has
eleven values: `Active`, `Dormant`, `Suppressed`, `Archived`, `Quarantined`,
`Forgotten`, `Restored`, `HardDeleted`, `Superseded`, `Stale`, `Deleted`
(`crates/eliot-types/src/memory.rs:44-70`). The two axes overlap on
`Superseded` and `Stale`, so the separation is real but not clean.

The epistemic status is a filter. The context-packet compiler drops a
`Contested`, `Superseded`, `Stale` or `Rejected` claim before it buckets
anything, and only `Verified` claims feed the applicability section
(`crates/eliot-engine/src/context.rs:2812-2821`, `:1529-1534`). Recall ranks by
an authority weight derived from the same field — `verified` 80, `supported`
50, `candidate` 10 (`crates/eliot-store/src/surql/load_recall_candidates.surql:33-36`).

Promotion out of `Candidate` is `eliot_operator_command`, a tool listed in
`OPERATOR_TOOLS` and in no agent profile's list, behind a filter applied to
both `tools/list` and dispatch (`crates/eliot-app/src/mcp_stdio.rs:790-813`).
After promotion, `require_exact_reciprocal_promotion` re-reads the claim and
fails unless its status, write id, both flags and seven cognitive-run fields
agree with the receipt, and the verification run names `human_operator` as its
authority (`crates/eliot-app/src/mcp_stdio.rs:2532-2616`).

Every claim write also writes a `memory_transition` and a `write_receipt` row in
the same SurrealDB transaction, and recall applies the project id in every arm
of its query. The architecture is checked the same way:
`audit-architecture-boundaries.py` reports HARD_VIOLATION, TRACKED_DEBT or
AUDIT_SIGNAL against the Cargo manifests, and rejects a debt entry without a
positive issue number, a reason and a removal condition.

**Licence.** The workspace is MIT (`LICENSE`, `Cargo.toml:231`), but the
licence note shipped inside the Claude Desktop bundle says the bundled
executable is under *"the workspace's declared dual license, `MIT OR
Apache-2.0`"* (`integrations/claude/claude-desktop/mcpb/LICENSES/README.md:3-4`),
a dual licence no manifest in the tree declares. A reader taking the bundle's
word would claim an Apache-2.0 grant the copyright holder has not made. The
store also requires a SurrealDB 3.1.4 server executable, which
`config/dependency-policy.toml:47-52` records as BSL-1.1, a source-available
licence with a use restriction, run as a local loopback service.

## 2. Mental Model

A **claim card** is a statement with a payload, a write id and a memory
revision, filed under a project and usually a task. It is what the system
believes, to the degree its epistemic status says.

How a claim becomes a belief depends on who wrote it:

- **An agent observation** (`eliot.observe`, `eliot_agent_candidate_submit`) is
  written as `Candidate` with taint `ExternalAgent`
  (`crates/eliot-app/src/mcp_stdio/verification.rs:21`, `:297`, `:117`, `:533`).
- **An operator promotion** turns a candidate into `Verified` through a
  `ClaimVerify` command whose verification run is stamped `"authority":
  "human_operator"` (`crates/eliot-app/src/mcp_stdio/operator.rs:3978-4013`).
- **A completion proof** with a `SaveDecision` writes a new claim directly as
  `Verified`, gated on git handoff lineage, a source, evidence, and non-empty
  where-applicable, where-not-applicable and freshness fields
  (`crates/eliot-app/src/mcp_stdio/task.rs:654-667`,
  `crates/eliot-engine/src/admission.rs:516-545`). The controller profile holds
  that tool.
- **A support command** with a statement writes `Supported`
  (`crates/eliot-engine/src/admission.rs:568-582`).

How a belief stops being one: the operator's `reject`, `demote` and `archive`
dispositions do not touch `claim_card.status`. They write a state-transition
record carrying a forgetting operator — `Suppress`, `Demote` or `Archive`
(`crates/eliot-app/src/mcp_stdio/operator.rs:4083-4120`). The context packet
drops the four negative epistemic values; recall drops four lifecycle values
read from the claim card itself.

"Operator" is a profile, not a person the code can see. The profile is a
string in the named-pipe handshake, authenticated by a token file the daemon
publishes locally (`crates/eliot-app/src/named_pipe_ipc.rs:1037-1052`). The
.NET operator app is the shipped client that requests it, after a broker step
its own comments say proves the Windows user, session and process
(`apps/Eliot.Operator/Services/GovernorPipeClient.cs:681-698`).

```mermaid
%% caption: agents write candidates; only the human_operator profile holds the promotion verb, which is re-verified against its receipt; a completion proof writes Verified directly behind a lineage gate; the packet compiler filters on epistemic status
flowchart TD
    subgraph W["writers"]
      direction TB
      OBS["eliot.observe ·<br/>eliot_agent_candidate_submit<br/>(agent profiles)"]
      CP["completion proof<br/>SaveDecision<br/>(controller profile)"]
      OBS ~~~ CP
    end
    OBS --> CAND["claim_card<br/>status = Candidate<br/>taint = ExternalAgent"]
    CP -->|"git lineage, evidence,<br/>applicability fields"| VER["claim_card<br/>status = Verified"]
    CAND --> GATE{"eliot_operator_command<br/>in OPERATOR_TOOLS only;<br/>Reviewer lease required"}
    GATE -->|"promote"| VER
    GATE -->|"reject · demote · archive"| TR["state-transition record<br/>Suppress · Demote · Archive"]
    VER --> RECHK{"reciprocal check:<br/>status, write_id, flags,<br/>run, call, number, host,<br/>session, body hash,<br/>authority = human_operator"}
    RECHK -->|"any mismatch"| BAIL["bail"]
    VER --> PKT["L3 packet admits<br/>Verified · Supported ·<br/>Candidate · Observed · Unknown"]
    CAND --> PKT
    PKT --> APP["applicability section:<br/>Verified only"]
    DROP["Contested · Superseded ·<br/>Stale · Rejected"] -.->|"dropped before bucketing"| PKT
```

## 3. Architecture

| Area | Role |
| --- | --- |
| `crates/eliot-types/src/memory.rs` | The status vocabularies, semantic commands and write envelope |
| `crates/eliot-engine/` | Write admission, the writer actor, the context-packet compiler |
| `crates/eliot-store/` | `CanonicalStore` and the SurrealQL it runs |
| `crates/eliot-app/src/mcp_stdio*` | The MCP surface: profiles, tool lists, operator, verification and task handlers |
| `crates/storage/eliot-store-surreal-adapter/` | A second SurrealDB adapter with its own erasure scrub |
| `apps/Eliot.Operator/` | The Windows operator client that connects as `human_operator` |
| `integrations/claude/eliot/` | A Claude Code plugin: an MCP server and hooks through `eliot-agent-bridge.exe` |
| `scripts/audit-architecture-boundaries.py` | Boundaries checked against the Cargo manifests |

### Deployment and ergonomics

The runtime is Windows-first: named-pipe IPC, a Windows operator app, and a
SurrealDB server pinned to `surreal.exe` 3.1.4 with a recorded SHA-256
(`config/dependency-policy.toml:47-60`). The stdio MCP facade refuses to start
with a database credential in its environment and brings up the daemon if
none is running (`crates/eliot-app/src/mcp_stdio.rs:886-956`). Storing
anything requires the SurrealDB server. The store is JSON-shaped and readable with
SurrealDB's own tools; its tables are schemaless (section 5).

## 4. Essential Implementation Paths

**Candidate write.** `dispatch_agent_candidate_submit` builds a `ClaimPropose`
with status `Candidate`, which `admit_claim_propose` refuses if any other
status is supplied (`crates/eliot-app/src/mcp_stdio/verification.rs:297-533`,
`crates/eliot-engine/src/admission.rs:550-564`).

**Apply.** `apply_write_envelope.surql` opens a transaction, upserts each claim
card at line 446, then a `memory_transition` row (`:538-547`), a search outbox
row and a `write_receipt` row (`:566-597`).

**Promotion.** `execute_operator_candidate_review` requires the disposition
actor, then `promote_operator_candidate` refuses anything that is not an
undispositioned `Candidate` and submits a `ClaimVerify`
(`crates/eliot-app/src/mcp_stdio/operator.rs:4029-4053`, `:3924-4026`).

**Re-verification.** `require_exact_reciprocal_promotion`
(`crates/eliot-app/src/mcp_stdio.rs:2532-2616`).

**Context.** `dispatch_compile_packet_l3` → `ContextCompiler::compile_plan` →
`compile_unfinalized_with_cues`, which filters by status and the current-state
allowlist, then buckets (`crates/eliot-app/src/mcp_stdio/task_handlers.rs:183`,
`:399-401`; `crates/eliot-engine/src/context.rs:438-468`, `:1475-1523`).

## 5. Memory Data Model

Canonical state lives in SurrealDB: `claim_card`, `evidence_atom`,
`tool_observation`, `source_snapshot`, `verification_run`,
`failure_fingerprint`, `write_receipt`, `memory_transition`, `canonical_record`
and projection tables. A claim card carries project, task, scope, status,
lifecycle status, visibility, taint, authority, statement, payload, revision,
sequence and write id (`crates/eliot-store/src/surql/apply_write_envelope.surql:446-466`).

Every one of the 57 `DEFINE TABLE` statements in `crates/eliot-store`'s
SurrealQL is `SCHEMALESS`, and those files define no fields. `EpistemicStatus`
is an enum in Rust and a free string in the database, so the invariants hold
exactly as far as the typed write path does.

`canonical_record.rs` describes itself as *"a read-only lossless wire
projection with no canonical authority"* (`crates/eliot-store/src/canonical_record.rs:4`).
Projection modules carry the same boundary in their headers: reports are
generated from canonical state, *"prose not truth"*.

Lifecycle is written from the envelope. Outside test files, `Active` is the
only `LifecycleStatus` variant constructed in Rust; the other ten appear once
each, in `normalized_memory_lifecycle`
(`crates/eliot-store/src/canonical_store.rs:646-659`). A value can also
arrive by deserialising a caller's command JSON, which this reading did not
trace.

## 6. Retrieval Mechanics

Recall (`eliot_recall_l0`) pages through claims, evidence, observations,
verification runs and canonical cards by kind, each arm filtered by project and
by lifecycle — `archived`, `quarantined`, `forgotten` and `hard_deleted` are
excluded unless the caller asks for `lifecycle_audit`
(`crates/eliot-store/src/surql/load_recall_candidates.surql:48-53`). Ranking is
in Rust over integer features, lexical overlap and the authority weight among
them, and returns bounded handles with a rank trace.

L2 fetch returns exact records by handle and separates `missing_handles` from
`forbidden_handles`, the second being a handle that exists in another project.

The L3 context packet is the place status becomes a filter. Claims outside the
current-state allowlist or with a negative epistemic status are dropped; the
rest are bucketed into verified, supported and weak-or-candidate lists, with
candidates also listed as open questions
(`crates/eliot-engine/src/context.rs:1500-1523`).

## 7. Write Mechanics

Writes are typed semantic commands. `WriteAdmissionService` validates shape and
size, requires scope and authority, and maps each command to records; the
writer actor applies them through the control WAL, where a write that cannot be
applied becomes a dead letter. The agent blocks on the commit and receives a
receipt.

The SurrealDB transaction also writes a search outbox row, so the search
projection lags the commit until the outbox is drained. A claim card is
upserted on its id with `CONTENT`, so a later write to the same claim replaces
the statement and payload; the receipts keep the sequence of command kinds,
not the replaced text.

## 8. Agent Integration

Thirteen MCP access profiles each map to a fixed tool list, checked when the
tool list is built and again at dispatch (`crates/eliot-app/src/mcp_stdio/catalog.rs:584`,
`crates/eliot-app/src/mcp_stdio/dispatch.rs:463`). Hosts are paired with
profiles: a `claude` or `codex` host cannot request `human_operator`, and a
Codex controller needs a Governor-bound session and role lease
(`crates/eliot-app/src/mcp_stdio.rs:827-858`, `:934-941`).

The Claude Code plugin starts `eliot-agent-bridge.exe` as its MCP server and
registers SessionStart, PreToolUse, PostToolUse and Stop hooks on Bash, Edit,
Write and NotebookEdit. Its own description says it is installed at user scope,
so every hook fires in every Claude session on the machine and defers when the
session is not attached to an ELIOT task.

The repository carries `AGENTS.md` and a documentation protocol addressed to
reading agents. Both were read as data and not followed.

## 9. Reliability, Safety, and Trust

**`human_review` — withheld.** There are two routes to `Verified`. The first
is the operator promotion: no agent profile is offered the disposition verb,
so the agent that wrote a candidate cannot clear it through its own tool
surface, and the operator path also needs one active Reviewer role lease for
its session (`crates/eliot-app/src/mcp_stdio/verification.rs:1683-1712`). The
second is the completion proof: the `CodexController` profile, an agent, calls
`eliot_submit_completion_proof`, and a `SaveDecision` becomes a new claim
written directly as `Verified` behind a deterministic lineage gate
(`crates/eliot-app/src/mcp_stdio/task.rs:654-667`,
`crates/eliot-engine/src/admission.rs:516-545`). The second route decides the
mark: the top trust tier is reachable by an automated path with no person in
it, so the operator queue is one door to that state and not the only one.

**`audit_log` — present, on the receipts.** Each claim write leaves a
`write_receipt` and a `memory_transition` row, and nothing in `crates/eliot-store`
updates or deletes them. The separate adapter in `crates/storage` scrubs an
erased subject out of its own `write_receipt` rows
(`crates/storage/eliot-store-surreal-adapter/src/apply/atomic_write.rs:76-86`).

**`negative_eval` — withheld.** The one populated case asserting that a
foreign-project claim is refused by L2 fetch and absent from recall
(`crates/eliot-store/tests/memory_retrieval.rs:525-548`) returns early unless
four `ELIOT_TEST_SURREAL_*` variables are set (`:15-26`), and nothing in the
tree sets them. The skill exclusions that run without a database guard
`visible_for_normal_l3`, reached only from `compile_with_skills`, which has no
caller.

**`tombstone` and `bitemporal` — not present.** Rejection is a lifecycle
transition on a record. The only tombstone-named field in the memory crates is
`rollback_or_tombstone_ref`, a reference on that transition
(`crates/eliot-types/src/lifecycle.rs:391`), so a re-proposed statement is a
new candidate. Claims carry a revision and a sequence, and neither the claim
types nor the write envelope name a validity interval.

The auditor's tracked-debt rule is one line —
`if not isinstance(issue, int) or issue <= 0 or not reason or not removal`
(`scripts/audit-architecture-boundaries.py:2592`) — and it states its own reach:
*"A clean result is static source evidence only. It is never runtime or
Product Proof."*

## 10. Tests, Evals, and Benchmarks

There are 10,098 `#[test]` and `#[tokio::test]` attributes under `crates/`.
Profile filtering is unit-tested without a database, including that a
restricted profile does not offer `eliot_operator_command`
(`crates/eliot-app/src/mcp_stdio/protocol_tests.rs:1833`), and so is the
bound-scope refusal (`:43-53`).

The store suites that exercise retrieval need a live SurrealDB. Each opens with
an `isolated_config()` that returns `None` without the four environment
variables, and the test returns `Ok(())`; no workflow under `.github/` sets
them. I did not run any suite. The repository cites no paper of its own, and
no LongMemEval, LoCoMo or `benches/` harness is committed.

## 11. For Your Own Build

### Steal

Re-verify an approval against its receipt. Recording `admitted_by_operator:
true` is a flag; re-reading the claim and failing unless the status, the write
id, both flags, the run identifiers and the verifier's authority all match is a
verification that survives a bug in the path that wrote the flag.

Keep the approve verb off every agent's tool list by profile, and check the
profile at both list time and call time.

Give a boundary checker three dispositions, and make the middle one cost an
issue number, a reason and a removal condition.

### Avoid

Two status enums that share values. `Superseded` and `Stale` on both axes leave
a reader unsure which field decides.

A lifecycle filter on a field the reject path does not write. Recall filters
`claim_card.lifecycle_status`, and an operator rejection writes a separate
state-transition record instead.

### Fit

Study it; do not adopt it. The project has moved its product definition to a V3
design with no code, and this tree is the donor it will draw from. The
candidate-and-receipt pattern and the profile-scoped tool lists transfer to any
MCP memory. The runtime assumes Windows, a pinned SurrealDB executable and a
maintainer's appetite for two million lines of Rust.

## 12. Open Questions

Whether an operator `reject` removes a claim from `eliot_recall_l0`. The
disposition writes a state transition; recall filters the claim card's own
lifecycle field, which the envelope sets.

Whether `Contested`, `Superseded`, `Stale` and `Rejected` ever reach a stored
claim card. The packet filter excludes them; the producers traced here write
`Candidate`, `Supported` and `Verified`.

What V3 keeps. Its implementation guide treats V1/V2 binaries as donors, and
which of the mechanisms above survive is not determinable from this tree.

## Appendix: File Index

| Path | What to read it for |
| --- | --- |
| `crates/eliot-types/src/memory.rs:44-70` | The two status enums |
| `crates/eliot-engine/src/context.rs:438-468`, `:1475-1534`, `:2812-2821` | Status as a packet filter |
| `crates/eliot-store/src/surql/load_recall_candidates.surql:48-53` | Project and lifecycle predicates on recall |
| `crates/eliot-store/src/surql/apply_write_envelope.surql:446`, `:538-597` | Claim card, transition and receipt in one transaction |
| `crates/eliot-app/src/mcp_stdio.rs:694-719`, `:790-858` | Profiles and their tool lists |
| `crates/eliot-app/src/mcp_stdio/operator.rs:3924-4053` | Promotion and its refusal |
| `crates/eliot-app/src/mcp_stdio.rs:2532-2616` | The promotion re-checked against its receipt |
| `crates/eliot-app/src/mcp_stdio/task.rs:654-667` | Completion proof writing `Verified` |
| `scripts/audit-architecture-boundaries.py:1-12`, `:2592` | Three dispositions and the debt rule |
| `config/architecture-boundaries.toml:7-28` | Forbidden dependencies per package |

### Recorded searches

Run from the tree root at the pinned revision with `git grep`.

- `git grep -n 'DEFINE TABLE' -- 'crates/eliot-store/*.surql' | grep -v SCHEMALESS` — no match; control `git grep -c SCHEMALESS -- 'crates/eliot-store/*.surql'` — 57 across the files. `git grep -n 'DEFINE FIELD' -- 'crates/eliot-store/*.surql'` — no match; control, the same pattern over `crates/storage/eliot-store-surreal-adapter/src/schema.rs` — 188 lines, the first at line 201.
- `git grep -n -i -E 'DELETE[^;]{0,40}(write_receipt|memory_transition)|UPDATE[^;]{0,40}(write_receipt|memory_transition)' -- '*.surql' '*.rs'` — three lines, all in `crates/storage/eliot-store-surreal-adapter` (`apply.rs:1964`, `apply/atomic_write.rs:76`, `:86`), none in `crates/eliot-store`; control `git grep -n -E "UPSERT type::record\('(write_receipt|memory_transition)'" -- '*.surql'` — `apply_write_envelope.surql:538` and `:566`.
- `git grep -n -i -E '(UPDATE|UPSERT|DELETE|CREATE|INSERT)[^;]{0,60}claim_card' -- '*.surql' '*.rs'` — `apply_write_envelope.surql:446` and a map insert at `corpus_profile.rs:78`.
- `git grep -n '"eliot_operator_command"' -- crates/eliot-app/src` — `mcp_stdio.rs:704` inside `OPERATOR_TOOLS` (694-719), `catalog.rs:195`, `dispatch.rs:1153`, and the refusal assertion at `protocol_tests.rs:1833`.
- `git grep -n ELIOT_TEST_SURREAL -- .github` — no match; control `git grep -l ELIOT_TEST_SURREAL_ENDPOINT -- '*.rs' | wc -l` — 27 files.
- `git grep -n 'compile_with_skills' -- '*.rs'` — the definition at `context.rs:529` only.
- `git grep -h -o -E 'LifecycleStatus::[A-Za-z]+' -- 'crates/*.rs' 'bins/*.rs' ':!*tests*' ':!*/tests/*' | sort | uniq -c` — `Active` 34, each other variant 1.
- `git grep -n -i -E 'tombstone' -- crates/eliot-store/src crates/eliot-engine/src crates/eliot-types/src` — the `rollback_or_tombstone_ref` field at `eliot-types/src/lifecycle.rs:391` and its uses in `memory_lifecycle.rs` and `skill.rs`, nothing else.
- `git grep -n -i -E 'valid_from|valid_to|valid_at|valid_until' -- crates/eliot-types/src/memory.rs crates/eliot-store/src/surql/apply_write_envelope.surql` — no match; control `git grep -c memory_revision -- crates/eliot-store/src/surql/apply_write_envelope.surql` — 17.
- `git grep -n -i apache -- '*Cargo.toml' '*package.json' LICENSE` — no match; control `git grep -c -E '^license *= *"MIT"' -- Cargo.toml` — 1.
- `git log -1 --format=%ci -- '*.rs'` — 2026-10-11, commit `2d7230c`; control `git log -1 --format=%ci` — 2026-11-05.
- `git ls-files | grep -i -E 'longmemeval|locomo|(^|/)benches?/'` — no match; control `git ls-files | grep -c -i benchmark` — 1, a design document under `docs/architecture/`.
- `git ls-files | grep -i citation.cff` and `git grep -n -i -E 'bibtex|@article|@misc|arxiv' -- README.md docs` — no match; control `git grep -c -i citation -- docs/ADR/0014-unsafe-ownership-and-exceptions.md` — 3.

## History

**2026-12-16** — [`1c19f33dbd8ca5278cea283ccecfaa073b9f8ac9`](https://github.com/UnknownAlienHuman/eliot-memory-os/commit/1c19f33dbd8ca5278cea283ccecfaa073b9f8ac9) — 3,465 commits on; Rust stopped changing on 11 October 2026 and the README recast the tree as V1/V2 donor code for a documentation-only V3. Two marks added, on mechanisms present at `3590b34` that no earlier reading checked: `scope_enforced` and `audit_log`. `human_review` was re-tested and stays withheld on a different reason: the 2026-09-19 entry said the tool list had no role filter, but `McpAccessProfile::allows` filtered it at `3590b34`; a controller agent's completion proof writes `Verified` directly ([section 9](#9-reliability-safety-and-trust)). `LifecycleStatus` had eleven values at both earlier pins, not four, overlapping the epistemic axis on `Superseded` and `Stale` ([section 1](#1-executive-summary)). Screened first: four plugin auto-run surfaces, present at `3590b34` and first flagged by the screen's nested-plugin check, five build-time execution points, two of them new, nothing inside the cooldown, no unpinned surface. Nothing was installed, built or run.

**2026-09-19** — re-pinned to [`3590b34422bdb55e4e3a899d6820f431e7e06329`](https://github.com/UnknownAlienHuman/eliot-memory-os/commit/3590b34422bdb55e4e3a899d6820f431e7e06329), 68 commits on. `human_review` is **withdrawn**. The previous record read the promotion path and the reciprocal verification carefully and did not read the tool catalogue: `eliot_operator_command` is a declared MCP tool in `mcp_stdio.rs:563` and `mcp_stdio/catalog.rs:195`, on the same flat list as `eliot_procedure_candidate_disposition`, `eliot_autonomy_approval_decide` and `eliot_meta_experiment_disposition`, with no role filter applied to what a session is offered. So the producing agent holds the disposition verb, and "operator" names a command surface rather than an actor the agent cannot be. What the verification machinery does buy is untouched and remains the best thing here: the promotion is re-read field by field against the receipt that recorded it — `write_id`, `candidate_only`, `admitted_by_operator`, the cognitive run, call, call number and host must all match — so the record cannot drift from what happened, whoever acted. `trust_state` stands on the nine-value `EpistemicStatus`, re-verified at `crates/eliot-types/src/memory.rs:44-62`. Screened again first; nothing was installed and no suite was run.

**2026-09-16** — [`905dbe68e0d72a75346958b89e525731f2eaa19d`](https://github.com/UnknownAlienHuman/eliot-memory-os/commit/905dbe68e0d72a75346958b89e525731f2eaa19d) — first reading, at a commit dated 15 September 2026, of a repository its own README calls pre-alpha and not ready for use. Screened before opening, from a shallow clone: 195 files scanned, no auto-run surfaces, three build-time execution points, no unpinned surfaces, and 187 dependency files inside the seven-day cooldown. The repository's documentation protocol and `AGENTS.md`, both addressed to reading agents, were read as data and not followed. Nothing was installed, built or run.
