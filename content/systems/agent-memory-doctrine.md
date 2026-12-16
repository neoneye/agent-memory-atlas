---
title: "Agent Memory (MythologIQ)"
eyebrow: "Governed memory with a residue partition"
description: "A governed-memory doctrine with a SQLite reference runtime: every change is a PAMA proposal, and correction, dispute and deletion are distinct states recall admission reads."
root: ../..
page_kind: system
source_name: "MythologIQ-Labs-LLC/agent-memory"
source_url: https://github.com/MythologIQ-Labs-LLC/agent-memory
archive_name: "MythologIQ-Labs-LLC--agent-memory"
revision: 02204983b9889bdecde46cd4aead370b2e0712b9
revision_url: https://github.com/MythologIQ-Labs-LLC/agent-memory/commit/02204983b9889bdecde46cd4aead370b2e0712b9
analyzed_at: 2026-12-16
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml and CITATION.cff; NOTICE scopes the grant to original material, and CONTRIBUTING.md takes contributions under the same terms"
size: "64,154 lines of Python in 344 files under reference/agentmem_ref (29,675 in 112 at 5a110df by the same count), 57,789 in 270 test files and 25,024 in 117 runner and validation scripts; 98,920 lines of Markdown in 454 files, 43 numbered ADRs; 793 committed files under reports/benchmarks"
activity: "1,861 commits from 6 July to 15 December 2026, 1,093 of them after 16 September; 1,539 under the owner's two author names, 298 with Claude as author and 24 from bots; package version 0.2.0"
tests: "2,526 test functions in 270 files under reference/tests (1,215 at c80f068 by the same count) and 52 more under integrations/ and tests/; 86 workflow files; none run for this reading"
capabilities: "tombstone, trust_state, bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  tombstone: "the governed SQLite runtime — a rejected-value registry consulted before admission | reference/agentmem_ref/core/readmission.py | `RejectedValueRegistry` (:187) stores a SHA-256 fingerprint of the case- and whitespace-normalised value; `_supersede_current` writes it on every error correction (`runtime/adapter.py:527`), `_readmission_blocked` consults it on every commit (:470) and refuses with `rejected_value_requires_reconciliation` (:451) unless a correction carries a proposal-bound attestation; the registry is exported into the SQLite governance checkpoint (`runtime/restart_runtime.py:353`) | reference/tests/test_rejected_value_readmission.py"
  trust_state: "the governed SQLite runtime — a disputed state withheld at admission | reference/agentmem_ref/runtime/adapter.py | `governed_dispute` (:1142), reached from `AgentMemory.dispute` (`api/surface.py:774`) through PAMA, adds the fact to `_disputed`, which `_admission_refusal` turns into the refusal `disputed` in every admission mode (:1024) and which the checkpoint persists (`runtime/restart_runtime.py:349`); the fact, its text and its history stay on record | reference/tests/test_durable_governed_dispute.py, test_historical_evidence_admission.py"
  bitemporal: "the governed SQLite runtime — caller-declared validity separate from record time, applied by as-of admission | reference/agentmem_ref/runtime/adapter.py | `remember` and `correct` take `valid_from`/`valid_until`; a `state_change` correction records the prior fact's window in `_record_replacement` (:1028), and `_historical_evidence_refusal` (:1053) admits it only under explicit as-of or historical intent inside that window, while an `error_correction` is refused as `corrected_as_false`; the `valid_at` column itself is the write clock | reference/tests/test_historical_evidence_admission.py"
  scope_enforced: "the governed SQLite runtime — tenant on discovery, then domain, compartment, membership, project and task at admission | reference/agentmem_ref/runtime/adapter.py | `eligible_search` passes `group_ids=[tenant]` to every substrate search (:168) and `_domain_identity_refusal` (:1079) returns `isolation_domain_mismatch`, `required_isolation_domain_missing`, `shared_space_non_member`, `project_scope_mismatch` or `task_scope_mismatch`; a fact with no scope record is `unknown_scope` | reference/tests/test_isolation_domains.py"
  audit_log: "the governed SQLite runtime — receipts and audit events per mutation in a hash-chained log | reference/agentmem_ref/state/sqlite_substrate.py | the adapter appends `memory.propose`, `memory.authorize` and the transition event per mutation, validated against `memory-audit-event.schema.json`; the SQLite store appends them to `governance_log` (:527) with `chain` linking each row to the previous head, and recovery recomputes every link | reference/tests/test_durable_governed_dispute.py"
  negative_eval: "the public facade — corrected, disputed and out-of-scope facts asserted absent from populated recalls | reference/tests/ | `test_error_correction_is_never_presented_as_historically_true` asserts the wrong value is not admitted under historical intent; `test_explicit_as_of_respects_the_validity_interval` pairs an inside-window admit with an outside-window refusal; `test_dispute_is_durable_without_any_intervening_operation` asserts the disputed fact absent after restart beside `admitted == [new]`; the isolation tests refuse wrong-project and wrong-task facts by name | reference/tests/test_historical_evidence_admission.py, test_durable_governed_dispute.py, test_isolation_domains.py"
stack_storage: "sqlite, memory, delegated"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A fact in a temporal graph bound to a logical memory id, with caller-declared validity beside record time, plus a tier-3 projection that must declare what it was built from"
  storage: "SQLite in WAL mode as the one qualified single-host substrate, holding facts, typed relations, governance maps and a hash-chained event log in one file; an in-memory stub reproducing Graphiti's permissive defaults; Graphiti mapped through a driver"
  retrieval: "Token-overlap discovery over the tenant's rows, an opt-in ONNX vector route and a shared-evidence neighbour route; every candidate crosses one governed admission that refuses by name"
  write: "Every mutation is a proposal evaluated by PAMA into one of five outcomes before the substrate is touched; the facade builds the envelope and commits each operation as one serialised SQLite generation"
  update_delete: "Error correction supersedes and fingerprints the old value so its exact text cannot re-enter; a state change closes a validity window; dispute keeps the fact and refuses it; forget tombstones, and permanent deletion removes the row"
  scoping: "Tenant partition on discovery, then isolation domains, required compartments, shared-space membership, project and task checked at admission, each refusal named"
  integration: "A Python AgentMemory facade and an agent-memory diagnostics and benchmark CLI; a Hermes plugin and a host-neutral JavaScript recall adapter under integrations/; no MCP server"
  background: "None; no scheduler or consolidation pass, and the residue sweep and the derived-vector verification run when called"
  trust: "PAMA authority and source trust as separate axes; a governed disputed state withheld at admission; estimator confidence barred from reaching an outcome"
  strengths: "Admission reads lifecycle state, so a corrected value, a disputed fact and a closed state change are each refused by name, with committed tests on the public facade"
  risks: "The residue partition, the centre of the doctrine, runs from conformance runners rather than from the facade's forget; human review rests on a caller-built attestation"
---

## 1. Executive Summary

Agent Memory is a governed-memory doctrine from MythologIQ Labs with a working reference runtime: an `AgentMemory` facade over a single-host SQLite store, where every change is a proposal that PAMA, the repository's mutation-authority policy, must grant before the store moves. What is notable is that correction, dispute, state change and deletion are separate durable states, and recall admission refuses each by name. What is weak is that its most developed idea, a four-way deletion residue partition, runs from conformance runners and not from the facade's `forget`, and that its own committed benchmarks show recall-heavy, low-precision retrieval.

Its thesis is the README's: *"Probabilistic epistemics. Governed consequences. Uncertainty may propose. Authority constrains."* The README states the maturity boundary in the same place: *"executable governed runtime plus an active RC evidence program. Not a production 1.0 claim."* Only the SQLite profile is described as qualified.

**The deletion model is the most developed in this corpus.** `residue.py` treats deletion completeness as a four-way partition of everything derived from a purged source — `purged`, `declared_residual_controlled`, `declared_residual_uncontrollable`, `undeclared_residual` — with the last a hard gate its docstring calls *"disqualifying and un-averageable"*. Residue is permitted; residue you did not report is a failed deletion.

Two constraints hold it up. *"Unknown is not a fourth bucket"*: state whose derivation cannot be enumerated is declared uncontrollable rather than omitted. And *"traversal completeness is itself the measurement"*: `independent_sweep` re-derives residual status from a freshness relation instead of asking the purge whether it finished. At the first reading I drove that path with my own script, and a one-hop purge was caught ([section 4](#4-essential-implementation-paths)).

**Recall admission reads state, not a score.** A fact corrected as wrong is refused as `corrected_as_false` even under historical intent. A fact replaced by a state change is admissible only as labelled historical evidence inside its declared validity window. A disputed fact stays on record and is refused in every mode. Committed tests drive all three through the public facade and assert the absent fact beside a present one.

**The substrate stub is unsafe on purpose.** `InMemoryTemporalGraph` reproduces the permissive semantics of the Graphiti substrate it maps — no tombstone, no actor check, partition filtering that *"defaults to unfiltered"* — because *"the negative paths need something real to escape through."* The qualified `SQLiteTemporalGraph` keeps the same unfiltered default, and the adapter supplies the tenant on every search.

Where it is weakest is the distance between the doctrine and the runtime path. The residue partition, the projection governor and the portable deletion evidence are exercised by runners and harnesses; the facade's `forget` writes a record-keyed tombstone that declares one derived projection id. Human review is withheld for the reason the code states itself: the attestation that discharges a high-risk review is built by the caller.

## 2. Mental Model

Two kinds of thing are stored, and the second is where the design departs from the corpus.

**Tier-1 canonical state** is a `Fact` bound to a logical memory id such as `memory:city`. One fact is current per id. The `Fact` carries `valid_at`, `invalid_at`, `created_at` and `expired_at`, and the facade's `remember` and `correct` take a caller-declared `valid_from`, `valid_until` and `observed_at` stored beside them. The `valid_at` column is the write clock; the declared window is what as-of admission reads.

**Tier-3 derived state** — indices, embeddings, caches, materialized views — is the part the architecture argues everyone else drops. `projections.py` opens with the finding: those artifacts *"are not memory units, so nothing obliges them to declare what they were built from, and that is exactly where deletion residue hides."* A `Projection` declares a `basis` mapping each source to the version read at build time, plus a `transform`, a `content_class`, a `rebuild` class and a `reachable` flag.

From that declaration a **freshness relation is computed rather than flagged**:

```text
current    basis versions match canonical
stale      a basis source moved      → a correctness problem recomputation may fix
residual   a basis source was tombstoned or purged → a governance problem only
           the deletion authority may resolve
```

Nothing sets a `stale` bit: *"a substrate that never self-invalidates is still governable."*

**A current fact leaves that state four ways, and each is a different epistemic claim.** An `error_correction` says the old value was wrong: the fact is invalidated and its normalised text fingerprinted into the `RejectedValueRegistry` (`runtime/adapter.py:527`). A `state_change` says it was true until the replacement's `valid_from`: the window is recorded and nothing is rejected. `dispute` says the store holds it and does not believe it: the fact, its text and its history stay, and its id enters `_disputed`. `forget` tombstones it; `permanent=True` deletes the row.

Admission turns those states into named refusals (`_admission_refusal`, `runtime/adapter.py:1007`). In current mode a superseded fact is `superseded_not_current` and a disputed one is `disputed`. Under explicit historical or as-of intent, `_historical_evidence_refusal` (:1053) refuses an error correction as `corrected_as_false`, refuses a state change outside its window as `outside_historical_validity`, and admits one inside it with `admit_with_warning`. An inferred historical intent never widens admission; only a declared one does.

That is what earns `trust_state`: `disputed` is a durable status, set by a governed transition from the public facade, persisted in the SQLite governance checkpoint (`runtime/restart_runtime.py:349`) and applied as a filter. The transition is not free. `AgentMemory.dispute` classifies the operation as PAMA `other`, so it parks at `require_review` without qualified evidence, and a committed dispute writes a `memory.dispute` audit event. A second vocabulary, `active | disputed | retracted` in `memory/epistemic_memory.py`, is reached from tests and fixtures only.

`human_review` is withheld, and the reason is written in the repository. ADR-037 closed the assertion route: `review_satisfied` plus arbitrary `approval_refs` returns `REVIEW_REQUIRES_QUALIFIED_EVIDENCE` and the proposal parks (`core/policy.py:300-324`). What discharges instead is `evaluate_with_qualified_evidence` (:478), and at high or critical risk that needs an `ExternalVerification` carrying `human_confirmation`. Its docstring states the limit (:175-180): *"this is still constructed by the caller, so an actor who can build a Proposal can build one."*

The same docstring names the missing piece — *"applying the RatificationRegistry pattern to attestations: written by the verifier, resolved rather than trusted. That is a further cycle and is not claimed here."* `attestation_refusal` (:383) catches an attestation whose verifier principal equals the actor, and does not catch an actor that writes a different principal id, because nothing resolves it. At low and medium risk the ladder is satisfied by `delegated_policy`, the repository's name for non-human authority. The facade's `remember`, `correct`, `dispute` and `forget` each accept an `attestation` argument from their caller.

Whether a memory may change is decided on its own axis. Every mutation is a `Proposal` evaluated into one of five outcomes ordered by strictness — `allow`, `allow_with_ledger`, `require_review`, `require_external_verification`, `block`. `policy.py` states the load-bearing property: estimator confidence is *"an input to evidence quality only"* and *"has no path to the outcome."*

```mermaid
%% caption: every change is a PAMA proposal; error correction, state change, dispute and forget leave a fact in different durable states, and recall admission refuses each by name
flowchart TD
  P["facade call: remember,<br/>correct, dispute or forget"] --> PAMA{"PAMA verdict:<br/>target, risk,<br/>authority floor"}
  PAMA -->|"review or<br/>verification"| PARK["parked with unmet criteria;<br/>qualified evidence and a<br/>caller-built attestation"]
  PAMA -->|block| X["refused"]
  PAMA -->|"allow"| RV{"normalised value matches<br/>a rejected fingerprint?"}
  RV -->|yes| RX["refused: reconciliation<br/>required"]
  RV -->|no| CUR["current fact, receipt,<br/>hash-chained audit event"]
  CUR --> T
  subgraph T["later transitions, each a proposal"]
    direction TB
    T1["error correction:<br/>old value fingerprinted"]
    T2["state change:<br/>validity window closed"]
    T3["dispute: fact kept,<br/>marked disputed"]
    T4["forget: tombstone;<br/>permanent deletes the row"]
    T1 ~~~ T2 ~~~ T3 ~~~ T4
  end
  T --> A{"recall admission"}
  A --> A1["current: the current,<br/>undisputed, in-scope fact"]
  A --> A2["as-of: a state change<br/>inside its window, labelled"]
  A --> A3["refused by name:<br/>corrected_as_false,<br/>disputed, tombstoned"]
```

## 3. Architecture

The runtime is a Python library that owns one directory. `AgentMemory.open(path, tenant=…, scope=…)` writes a packaged configuration profile, validates it against the runtime behaviour contract, and creates or recovers a `SQLiteConfiguredCompositionRuntime`. It refuses to recover a directory whose tenant differs from the one requested, and refuses a configuration binding without its database rather than starting empty.

- **`reference/agentmem_ref/api/`** — the facade (`surface.py`) and the versioned public contract (`contract.py`).
- **`reference/agentmem_ref/runtime/`** — the governing adapter (`adapter.py`), the restart-safe and SQLite runtimes, the multi-route recall planner, temporal intent, ranking policy, and the optional vector route.
- **`reference/agentmem_ref/state/`** — `substrate.py` (the port and its permissive stub), `sqlite_substrate.py`, `projections.py`, `residue.py`, `graphiti_driver.py`.
- **`reference/agentmem_ref/core/`** — PAMA (`policy.py`), receipts, the rejected-value registry, portable evidence.
- **`reference/agentmem_ref/evaluation/`** — benchmark lanes, scorecards and the Gauntlet harness, dispatched from the `agent-memory benchmark` and `agent-memory gauntlet` commands.
- **`docs/`, `docs/adr/`, `schemas/`, `fixtures/`** — 370 Markdown documents under `docs/`, 43 numbered ADRs (ten marked Proposed, ADR-027 among them), JSON schemas and 72 JSON scenario fixtures.
- **`rust/agent-memory-kernel-shadow/`** — a Rust crate for canonical JSON and a candidate prefilter, compared against the Python path in parity benchmarks.

`SQLiteTemporalGraph` opens one file with WAL and `synchronous = FULL`. It holds `facts`, `episodes` and `typed_relations`, a `runtime_journal` of generations, and a governance store whose maps (`current_fact_by_memory`, `fact_scope`, `tombstones` and two more) are bucket-hashed and whose `events` log is hash-chained (`state/sqlite_substrate.py:454`, `:527`). Each facade call runs under one serialisation lock and commits as one generation.

### Deployment and ergonomics

`python -m pip install .` from a checkout gives the package and the `agent-memory` console script. The core dependencies are `jsonschema`, `cryptography` and `rfc8785`; the `semantic` extra pins `onnxruntime` and `tokenizers` for the vector route, which is off by default and degrades to lexical when the pinned model is absent. Nothing needs a network or an API key. The `proposition_extractor` argument is the one opt-in to data egress, and the docstring on `open` says what it sends.

The store is one SQLite file plus a configuration binding, inspectable with any SQLite client, though governance state is JSON inside hash-committed rows rather than columns a person would edit. The cost of the doctrine is reading: 98,920 lines of Markdown, routed by an architecture index.

## 4. Essential Implementation Paths

### Write — `api/surface.py` to `runtime/adapter.py`

`AgentMemory.remember` (`api/surface.py:543`) builds a proposal envelope with isolation domains `(tenant, scope)`, the same pair as required compartments, and `project_ref = scope`, then calls `runtime.retain`. The adapter evaluates PAMA, checks the rejected-value registry, writes the fact and its scope record, and emits `memory.propose`, `memory.authorize` and a commit event with a receipt. `correct` (:636), `dispute` (:774) and `forget` (:952) follow the same envelope with different operations and default risk classes: `correct` medium, `forget` low and permanent deletion high.

### Read — `recall` to `_admission_refusal`

`AgentMemory.recall` (:826) resolves temporal intent, builds a recall context, and calls `multi_route_recall`. Discovery runs the lexical route through `eligible_search`, which always passes `group_ids=[tenant]` (`runtime/adapter.py:168`), plus exact identity, shared-evidence neighbours and, when enabled, the vector route. The deduplicated candidates cross one admission pass; ranking orders only admitted facts, and an optional budget truncates after ranking. The result carries every candidate's refusal, route provenance and ranking evidence.

### Deletion residue — `residue.py`, and what was run

`plan_purge` (`state/residue.py:64`) walks `store.derivation_closure(source_id)` and sorts each projection: reference-only state is purged, unreachable content — *"exports, third-party copies, model weights"* — becomes declared uncontrollable, policy-retained state becomes declared controlled. `apply_purge` (:94) then states the conflict most supersession designs leave implicit:

> *"Deletion dominates correction: a superseded version retained for reconstructability is, once its basis is purged, exactly the recoverable residue the deletion was meant to eliminate."*

`independent_sweep` (:110) iterates every retained version, keeps anything content-bearing whose freshness is `RESIDUAL`, subtracts what the receipt declared, and returns the remainder as undeclared.

At the first reading, on 11 August 2026, I imported `projections` and `residue` into a driver of my own on a scratch copy:

```text
derivation_closure(m1) = ('p1', 'p2')          # transitive, two hops
full plan_purge.purged = ['p1', 'p2']

--- a purge that traversed ONE hop only ---
undeclared_residual    = ['p2']                # re-derived, not reported by the purge
hard gate passed?       False
```

`residue.py` at this pin is the same blob (`911d25d`) that run exercised; `projections.py` has gained checkpoint export and restore and nothing on the freshness path. Nothing was run for this pin.

The partition is reached through `ProjectionGovernor.purge` (`runtime/projection_governance.py:178`), whose callers are `run_conformance.py`, `run_deletion_completeness.py` and `harness/benchmark_security.py`. The facade's `forget` reaches `governed_delete` (`runtime/adapter.py:1288`) instead, which writes a tombstone keyed on the fact id with the configured projection id as its declared derived reference. `undeclared_residue` (:1386) checks substrate facts citing the tombstoned id as an episode, and admission refuses those as `derived_from_tombstoned_source`.

### Authority — `policy.py`

Five outcomes with a strictness ordering, so composing constraints takes a maximum rather than a vote. ADR-038 adds `action_execution` — in the code's words, *"exercising authority already held to cause an externally meaningful action. Not a memory mutation"* — graded from `ALLOW_WITH_LEDGER` at low risk to `REQUIRE_EXTERNAL_VERIFICATION` at critical.

A decision carries the constraints that produced it, *"derived from the proposal rather than from the outcome, so a discharge cannot remove them."* The same comment separates two obligations sharing a name: *"`require_review` from a cell and `require_review` from the A4 floor are different obligations, and only the first is dischargeable on the action path"* (`core/policy.py:208-216`).

### Scope — `_domain_identity_refusal`

The adapter checks each candidate's stored scope record against the request (`runtime/adapter.py:1079`): no record is `unknown_scope`; no shared domain is `isolation_domain_mismatch`; a missing compartment is `required_isolation_domain_missing`; a shared space without the principal as member is `shared_space_non_member`; then project and task. `scope_governance.py` adds that scope is *derived* from a memory's sources, and `evaluate_scope_promotion` routes a widening through PAMA.

### The stub that is unsafe on purpose — `substrate.py`

`InMemoryTemporalGraph.search` (`state/substrate.py:539`) takes `group_ids: list[str] | None = UNFILTERED`, and the docstring names the hazard: *"`group_ids` defaults to unfiltered, so a caller that forgets the argument reads across every partition."* `SQLiteTemporalGraph.search` (`state/sqlite_substrate.py:906`) has the same signature and the same default. It is the defect this atlas documented in [Memora](../memora/)'s `follow`, [tdai-memory-mcp](../tdai-memory-mcp/)'s `session_key` and [OmniIntelligence](../omniintelligence/)'s `project_scope`. Here it is a modelled hazard, and the one production caller supplies the tenant.

### Evidence — `receipts.py` and `deletion_completeness.py`

The adapter emits a PAMA decision record, a decision receipt and audit events against schemas in `schemas/`. The justification is one line: *"The substrate under evaluation persists none of this, which is precisely why the adapter must."* `deletion_completeness.py` composes the residue partition into portable evidence carrying counts and cryptographic references, so that *"a content-free third party can distinguish those lifecycle outcomes without receiving the deleted memory."*

## 5. Memory Data Model

A `Fact` carries `uuid`, `fact_text`, `group_id` (the tenant), `episode_uuids`, the four temporal fields and an `attributes` map holding the declared temporal claim and write provenance; an `Episode` keeps source material verbatim. Outside the row the adapter keeps, per fact, a scope record (domains, required domains, project, task), the memory id it is bound to, and a replacement record of kind `error_correction` or `state_change` with `valid_from`, `valid_until` and `replaced_at`.

A `Projection` carries `projection_id`, `basis`, `transform` (`deterministic` or `estimator_mediated`), `content_class`, `rebuild`, `scope`, `version`, `superseded_by` and `reachable`. `requires_authority_to_rebuild` (`state/projections.py:91`) makes a rebuild authorizable only when the transform is deterministic and reproducible, because otherwise *"invalidation becomes a write channel."*

**The rejected-value tombstone** (ADR-027, Proposed) is a `RejectedValueRegistry` *"keyed by memory and exact value identity"* (`core/readmission.py:187`). It stores a SHA-256 fingerprint of the value after case-folding and whitespace collapse, never the raw value. `normalize_value` leaves punctuation, word order and paraphrase untouched, *"so this helper cannot quietly become a probabilistic equivalence oracle."* A reversal needs a correction carrying a proposal-bound attestation, and `readmit` (:288) marks the record readmitted rather than deleting it.

An optional `SemanticReadmissionAdapter` profile lets a caller-supplied similarity signal route a paraphrase to reconciliation. The facade does not use it.

## 6. Retrieval Mechanics

Lexical discovery is token overlap scored as matched query tokens over query tokens, computed in Python over every fact row in the tenant; an identity-first path reads only `uuid, group_id, fact_text` before materialising survivors. The SQLite schema carries no full-text index. The vector route, when enabled, embeds facts with a pinned ONNX sentence model, caches vectors in a derived store keyed by fact id and content hash, and returns cosine candidates above a minimum similarity.

Ranking policy 3.2.0 orders admitted facts by relevance and temporal stages first, with vector similarity subordinate to both. The facade's `recall_control="shadow"` mode runs a deterministic route planner beside the real one and reports what it would have done without changing the result.

The failure the project measures on itself is over-recall. On the committed AMB PrecisionMemBench lane the Agent Memory row has mean recall 0.95 and mean precision 0.18, and the README links its own issue on *"excessive irrelevant recall"*. A selective-context experiment that improved development cases *"lost required evidence in full LongMemEval and was rejected for integration."*

## 7. Write Mechanics

Every write is a proposal through PAMA, then a substrate mutation, then a receipt and audit events, committed as one SQLite generation with the governance root bound into the journal. A failed publication rolls the in-memory adapter back as well as the file, and a committed test injects that failure.

`remember` can record a typed proposition — subject, attribute, value, assertion and flags such as `hedged` or `negated` — declared by the caller or produced once by an opt-in extractor. It is evidence with `authority_effect: none`: it can raise a write-time `state_change` proposal that `apply_semantic_proposal` routes through an ordinary correction, and nothing applies one automatically. ADR-042, which would allow low-risk auto-application under PAMA, is Proposed and has no implementation in `reference/agentmem_ref`.

`shared_revocation.py` and `interchange_propagation.py` handle revoking a memory shared into another domain and propagating that across an interchange boundary. ADR-024 requires pre-write claims for shared memory.

### Operational cost

- **Writes are synchronous and model-free by default.** A write blocks on PAMA, schema validation and one SQLite generation; the extractor, when configured, runs inside `remember`.
- **No background pass.** There is no scheduler and no consolidation job; a committed fact is retrievable on the next call.
- **Discovery scales with the tenant.** Lexical search scans every row in the tenant per query. The committed search-performance figure for the identity-first path is p50 7.7 ms and p95 11.9 ms on the repository's own profile.
- **Audit volume scales with mutations**, and recall decisions are persisted too, so reads write.

## 8. Agent Integration

The integration surface is the Python facade. The tree carries no MCP server; the `agent-memory` command dispatches to configuration validation, discovery, `doctor`, benchmarks and the Gauntlet, not to memory operations. Under `integrations/`, a Hermes plugin routes durable mutations to an external governor command and raises when it *"could not return a valid decision"*, and a host-neutral JavaScript adapter re-implements scope admission and correction over three host-supplied storage methods.

The model's agency is whatever the host gives it. A host that exposes `remember`, `correct` and `dispute` to a model also hands it the `attestation` argument, which is why the review gate is no stronger than the host.

## 9. Reliability, Safety, and Trust

Strengths:

- **Admission refuses by named state**: `corrected_as_false`, `superseded_not_current`, `outside_historical_validity`, `disputed`, `tombstoned`, `derived_from_tombstoned_source`.
- **A wrong value and a past value are different things**, and only the second is ever returned as history.
- **The exact rejected value cannot re-enter** under a fresh identity without an attested correction.
- **Undeclared residue is a hard gate**, and the sweep re-derives it rather than asking the purge.
- **Confidence cannot reach an authority outcome.**
- **Invalidation is treated as a potential write channel.**
- **Recovery fails closed**: a tenant mismatch, a binding without a database, or a governance root that does not recompute is an error rather than empty memory.
- **The audit log is hash-chained** and recomputed in full on recovery.

Gaps:

- **The residue partition is off the facade's delete path.** `forget` declares one projection id; the transitive closure, the four buckets and the independent sweep run from runners and the benchmark-security harness.
- **The rejected-value block is exact up to case and whitespace.** A paraphrase passes unless a host wires the semantic profile.
- **Human review rests on a caller-built attestation**, as the code says itself.
- **One host, one writer.** The README limits the qualified profile to single-host SQLite; distributed persistence is listed as not established.
- **The governance comparators have runners and schemas and no committed result file** — the Mem0 P6 comparator and the deletion-completeness chain among them.

## 10. Tests, Evals, and Benchmarks

**What I ran: nothing.** The screen found `reference/requirements.txt` changed inside the seven-day cooldown and a build-time `setup.py`, so nothing was installed. The test counts are of `def test_` lines, and the benchmark figures below are read from committed files; I recomputed one row.

The suites that carry the marks drive the public facade against a real SQLite directory. `test_historical_evidence_admission.py` seeds a state change from Denver to Boston with declared validity and asserts that an as-of query inside 2020–2024 admits the old fact and one in 2025 refuses it as `outside_historical_validity`. It also asserts that an error correction is refused as `corrected_as_false` under historical intent. `test_durable_governed_dispute.py` closes the handle after a dispute, reopens it, and asserts the disputed fact refused beside `admitted == [new]`.

`test_rejected_value_readmission.py` holds the tombstone: a fresh identity cannot reintroduce the value, normalisation does not bypass it, and wrong-proposal or self-verified attestations block. `test_isolation_domains.py` refuses wrong-project and wrong-task facts by name against a matching control.

**Committed benchmark results exist** — 793 files under `reports/benchmarks`, with frozen lane definitions, execution identities and SHA-256 manifests. On LongMemEval_S, in a same-harness lane with Mem0 2.2.1 and a token-overlap baseline, the session-plane `recall_all@5` is 0.823 for Agent Memory, 0.809 for Mem0 and 0.730 for the baseline. On AMB PrecisionMemBench the Agent Memory row passes 4/43 active cases and 15/77 in total.

I recomputed that last row from the committed `single-turn.json`: the per-query `correct` flags give 15/77 and the `active_pass` flags give four, while the 43-case active denominator is not derivable from the rows. The dashboard says there is no aggregate score, and that BM25 and Mem0 rows are baselines rather than market claims.

**A `CITATION.cff` is present** — *"Agent Memory: A Reference Architecture for Governed Agentic Memory"* — citing the repository as software. Neither it nor the README carries an arXiv or DOI link.

## 11. For Your Own Build

### Steal

- **Make deletion completeness a partition, not a volume.** Purged, declared-controlled, declared-uncontrollable, undeclared — and make the last cell a hard gate.
- **Verify a deletion by re-deriving, never by asking the deleter.** A sweep that recomputes residual status from a basis relation catches a one-hop purge.
- **Give derived state a declaration surface.** A `basis` map and a computed freshness relation govern a substrate that never self-invalidates.
- **Keep "was wrong" and "was true until" as two correction kinds.** Only the second may be returned as history, and only under declared intent.
- **Make dispute a state, not a deletion.** The fact keeps its text and history; admission refuses it.
- **Refuse by name.** Every candidate's refusal in the recall result is what makes negative tests cheap to write.
- **Bar confidence from reaching authority**, and test the separation.
- **Build the unsafe stub on purpose**, so the governance layer has something to catch.

### Avoid

- **A headline mechanism off the product path.** A partition exercised by runners protects the runner; the delete a user calls needs the same closure.
- **An attestation the caller constructs.** Binding it to the proposal and comparing principals stops replay and naive self-approval, not an actor that names someone else.
- **A retrieval argument whose omission means everything.** Here it is a modelled hazard with one disciplined caller; a second caller of the SQLite substrate would inherit the default.
- **Exact-match rejection as the only block.** Case and whitespace normalisation is honest and narrow; a paraphrase walks through.

### Fit

This suits someone building governed memory for a regulated or multi-tenant setting who wants a reference to argue against, and someone who wants a small, inspectable single-host library with strict correction semantics. The runtime is real, local, model-free by default and fails closed on recovery. Its lexical discovery scans the tenant per query, and its own benchmarks report low precision.

Walk away if you need a service, concurrent writers, or good retrieval out of the box. The doctrine is large and the repository marks which parts are qualified; take the correction and admission semantics, and treat the residue machinery as a design to wire into your own delete path.

## 12. Open Questions

- Will `forget` and permanent deletion call `ProjectionGovernor.purge`, so the residue partition and the independent sweep run on the facade's delete path?
- What does the Mem0 P6 governance comparator report? The harness is pinned and credential-free; no result file is committed.
- Will attestations move to a verifier-written registry, which the `ExternalVerification` docstring names as the next step?
- Does lexical discovery get an index before tenants grow past the repository's own benchmark profiles?
- What evidence would move ADR-027 and ADR-021 from Proposed to Accepted?

## Appendix: File Index

- Facade and contract: `reference/agentmem_ref/api/surface.py`, `api/contract.py`.
- Governance and admission: `reference/agentmem_ref/runtime/adapter.py`, `core/policy.py`, `core/readmission.py`, `core/receipts.py`, `runtime/scope_governance.py`, `runtime/shared_revocation.py`.
- Durable runtime: `reference/agentmem_ref/state/sqlite_substrate.py`, `runtime/sqlite_runtime.py`, `runtime/sqlite_composition.py`, `runtime/restart_runtime.py`, `runtime/runtime_composition.py`.
- Retrieval: `runtime/vector_retrieval.py`, `runtime/representation_cache.py`, `runtime/ranking_policy.py`, `runtime/temporal_intent.py`.
- Deletion and derived state: `reference/agentmem_ref/state/residue.py`, `state/projections.py`, `runtime/projection_governance.py`, `memory/deletion_completeness.py`, `core/portable_evidence.py`.
- Substrate and comparators: `reference/agentmem_ref/state/substrate.py`, `state/graphiti_driver.py`, `harness/mem0_comparator.py`.
- Tests: `reference/tests/test_historical_evidence_admission.py`, `test_durable_governed_dispute.py`, `test_rejected_value_readmission.py`, `test_isolation_domains.py`.
- Benchmarks: `reports/benchmarks/dashboard/current.md`, `reports/benchmarks/amb/amb-precisionmembench-retrieval-v1/`.
- Doctrine: `docs/adr/README.md`, ADR-023, ADR-027, ADR-037, ADR-038, ADR-039, ADR-042.

Not read for this pin: the `evaluation/` package and Gauntlet internals, proposition semantics and extraction, `ranking_policy.py` and `recall_control.py` beyond their docstrings, the Rust kernel-shadow crate, `examples/`, the Hermes and JavaScript integration changes, 86 workflow files, most of the 270 test modules, nearly all of the 793 benchmark files and most of `docs/`.

### Recorded searches

Run from the tree root at the pinned revision with `git grep` or `git ls-files`.

- `git grep -n -E 'FastMCP|@modelcontextprotocol/sdk|from mcp(\.| import)' -- '*.py' '*.mjs' '*.js' '*.ts'` — no match; control `git grep -n 'class AgentMemory' -- '*.py'` — `api/surface.py:285` and six classes whose names extend it.
- `git grep -n -E 'projections\.purge|governor\.purge|gov\.purge|independent_sweep\(' -- reference/agentmem_ref/api reference/agentmem_ref/runtime/sqlite_composition.py reference/agentmem_ref/runtime/runtime_composition.py reference/agentmem_ref/runtime/sqlite_runtime.py` — no match; control, the same pattern over `reference/run_conformance.py reference/run_deletion_completeness.py` — three calls.
- `git ls-files | grep -i -E 'mem0-comparator|p6-mem0|deletion-completeness' | grep -v '\.py$'` — one document and two schemas, no result file; control `git ls-files reports/benchmarks | wc -l` — 793.
- `git grep -n -i -E 'auto_appl|auto-appl' -- 'reference/agentmem_ref/*.py'` — no match; control, the same pattern over `docs/adr/ADR-042-low-risk-state-change-auto-application-requires-pama.md` — 12 lines.
- `git grep -n -i -E 'arxiv\.org|doi\.org' -- CITATION.cff README.md` — no match; control, the same pattern over `docs` — 13 files.
- `git grep -n -i -E 'fts5|virtual table' -- reference/agentmem_ref/state/sqlite_substrate.py` — no match; control `git grep -c 'CREATE TABLE' -- reference/agentmem_ref/state/sqlite_substrate.py` — 13.
- `git grep -l epistemic_memory -- reference` — the module, its import shim, one fixture and three test files; none under `api/` or `runtime/`.

## History

**2026-12-16** — [`02204983b9889bdecde46cd4aead370b2e0712b9`](https://github.com/MythologIQ-Labs-LLC/agent-memory/commit/02204983b9889bdecde46cd4aead370b2e0712b9) — 1,093 commits on. Screened: one auto-run surface (`.github/copilot-instructions.md`), a build-time `setup.py`, three unpinned surfaces and `reference/requirements.txt` inside the cooldown; nothing installed, built or run. `trust_state` is **awarded**: `AgentMemory.dispute`, added 27 September, persists a disputed state admission refuses ([section 2](#2-mental-model)). The project added the SQLite substrate and the facade (23–24 September), as-of admission of state changes, which carries `bitemporal`, an opt-in vector route, and committed LongMemEval and AMB results ([section 10](#10-tests-evals-and-benchmarks)). Claims of an in-memory-only substrate, token-overlap-only retrieval and no committed output are withdrawn. Three were wrong at `c80f068`: the census, "no dependency manifest" beside a `pyproject.toml`, and a README quotation reading *repository* as *fixture*. Six marks.

**2026-09-19** — re-pinned to [`c80f068526562109490fba7a0f996078ae3d6d07`](https://github.com/MythologIQ-Labs-LLC/agent-memory/commit/c80f068526562109490fba7a0f996078ae3d6d07), 20 commits on. `human_review` is **withdrawn**, on the repository's own statement of its limit rather than against it. The discharge path was traced end to end this time instead of from the ADR summary. Assertion is genuinely closed — `review_satisfied` with arbitrary `approval_refs` now parks with `REVIEW_REQUIRES_QUALIFIED_EVIDENCE` (`core/policy.py:313-323`) — and what replaced it is `evaluate_with_qualified_evidence`, which at high or critical risk requires an `ExternalVerification` attestation. That dataclass's docstring says what the mark needs to know: *"this is still constructed by the caller, so an actor who can build a Proposal can build one"*, and it names the fix it has not yet applied — *"applying the RatificationRegistry pattern to attestations: written by the verifier, resolved rather than trusted."* The comparison of verifier principal to actor catches the naive case and not an actor that writes someone else's id, since nothing resolves it; at low and medium risk the ladder is satisfied by `delegated_policy`, which the repository defines as non-human authority. The parking machinery, the criteria report and the resumption re-evaluation are not in question and keep their credit. The other five marks stand. Screened again first; nothing was installed and no suite was run.

**2026-09-16** — [`194b58ce3fd3f12c0060e71d3e6d20fce7e49bcf`](https://github.com/MythologIQ-Labs-LLC/agent-memory/commit/194b58ce3fd3f12c0060e71d3e6d20fce7e49bcf) — re-read at a commit dated 12 September 2026, seven commits past the previous pin. All six marks re-tested and held. ADR-038 adds an `action_execution` row to the risk matrix, governing the exercise of authority already held as its own axis rather than as a memory mutation, and puts the active constraints on the decision itself — derived from the proposal so a discharge cannot remove them, and distinguishing a review obligation that came from a risk cell, which is dischargeable, from one that came from an authority floor, which is not. Screened before reading, from a full clone: one auto-run surface, one build-time execution point, three unpinned dependency surfaces and none inside the seven-day cooldown. Nothing was installed, built or run.

**2026-09-07** — [`4b0ed7546fd8220a89eb9de8b800317f77bac823`](https://github.com/MythologIQ-Labs-LLC/agent-memory/commit/4b0ed7546fd8220a89eb9de8b800317f77bac823) — re-pinned 53 commits on, version 0.2.0. `agentmem_ref` is restructured into seven subpackages — `contracts`, `core`, `crg`, `harness`, `memory`, `runtime`, `state` — with the old module paths kept as import shims, so every citation in this report moves: the adapter to `runtime/adapter.py`, PAMA to `core/policy.py`, receipts and portable evidence to `core/`, residue, substrate and projections to `state/`, deletion completeness to `memory/`, the rejected-value registry to `core/readmission.py`. ADR-037 (PRs #377 to #384) makes `require_review` fail closed once a remediation path exists: a refused proposal parks in `DurableDecisionRegistry` with its unmet criteria, evidence carries a class it cannot claim and a lineage it cannot escape, a bound human confirmation discharges, self-verification and unbound attestations are refused, and a parked proposal carries no standing authority; `test_verified_discharge.py` holds the twelve cases. Ledger session seals are anchored under `refs/seals/`. 1,124 tests, 98 doctrine documents. Six marks stand, `human_review` on wider evidence. Screened before reading: one auto-run surface (`.github/copilot-instructions.md`), three manifests inside the seven-day cooldown, nothing installed or run.

**2026-08-19** — [`5a110df1f552e417208e17357c3c590b50b519bf`](https://github.com/MythologIQ-Labs-LLC/agent-memory/commit/5a110df1f552e417208e17357c3c590b50b519bf) — re-read 30 commits on. Every appendix path still resolves and every mark re-verified against the reference implementation, which is where this doctrine's claims are testable; all six now carry evidence records, which this report did not have.

**The new material is an integration rather than a doctrine change.** `integrations/hermes-agent-memory/` adds 3,250 lines of a Hermes plugin — `plugin.py`, `provider.py`, `governor.py`, `evidence.py`, `mutation.py` and a `safe_plugin.py` beside them — and the piece worth naming is `governor.py`: an *external admission command transport*, which shells out to a configured governor and raises `GovernorError` when it *"could not return a valid decision"*. So the authority that admits a mutation is pluggable and its failure is an error rather than a default, which is the right direction for a doctrine whose whole argument is that admission is a governed act. The surrounding commits bind a Hermes integration profile to a research record and split durable from read-only tool calls in the classifier.

The screen reported no auto-run file and four manifests inside the cooldown; nothing was installed and no test was run, so the conformance runners were read rather than executed — the same standing limitation this report carries for the rest of the reference suite.

**2026-08-11** — [`bba0aa4cab8e04d11f5380b215b3eea6998fe119`](https://github.com/MythologIQ-Labs-LLC/agent-memory/commit/bba0aa4cab8e04d11f5380b215b3eea6998fe119) — first reading, on the `main` default branch, 331 commits from a repository created 6 July 2026. Screened before reading: `screen_repo.py` reported `NOTHING SCANNED` because the tree carries no dependency manifest at all, so the execution surface was established by hand — dependencies are declared in `.github/workflows/` and pinned in code. Nothing was installed. The seven `scripts/` validators were run as shipped, and the residue partition was exercised through a driver written for this review over copies of `projections.py` and `residue.py`, because the package `__init__` imports `jsonschema` transitively.
