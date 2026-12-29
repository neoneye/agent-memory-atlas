---
title: "Aura"
eyebrow: "When a graph and a ledger disagree"
description: "Aura persists belief disputes and checks memory receipts on recall, but its world graph can accept a replacement the belief ledger refused."
root: ../..
page_kind: system
source_name: "youngbryan97/aura"
source_url: https://github.com/youngbryan97/aura
archive_name: "youngbryan97--aura"
revision: f3c0db487a7ba71d32a572486ef878334034f8dc
revision_url: https://github.com/youngbryan97/aura/commit/f3c0db487a7ba71d32a572486ef878334034f8dc
analyzed_at: 2026-12-29
licence: "All rights reserved with a revocable research grant for 2 named papers. No redistribution, products, derivative works or model training."
size: "3,989,412 lines in 13,774 tracked Python files including archives and scratch files, 1,433,568 lines under tests/ and 39,593 in 131 files under core/memory/"
activity: "18,544 commits on main by 9 author names, 23 February to 28 December 2026"
tests: "66,509 test functions in 6,597 Python files under tests/. I ran none at this pin. The 16 audit-chain tests passed at the first pin."
capabilities: "trust_state, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "Constitutional belief ledger and strict executive write gate | core/constitution.py:141, core/belief_authority.py:183-321, :378-410, core/executive/executive_core.py:841-858, :1526-1584 | A fresh contested key can defer a matching autonomous write. Saved disputes survive restart. The graph independently decides which edge to keep. | tests/test_what_she_believes_outlasts_a_restart.py, tests/test_contested_belief_gate_is_relevant.py:31"
  scope_enforced: "Conversation recall through MemoryFacade | interface/routes/chat_preflight.py:1141-1155, interface/routes/chat.py:6959-7017, core/memory/memory_facade.py:392-447, :1383-1391, :1510-1540, core/conversation/transcript_scope.py:96 | Chat stores principal, surface and session on episodes. Bound search filters personal records and checks transcript origin before delivery. Shared knowledge remains eligible. | tests/test_memory_facade_runtime.py:1602-1642, tests/test_what_she_was_asked_to_keep_is_recalled_by_meaning.py:52"
  audit_log: "Memory gateway publication and receipt chain | core/memory/memory_write_gateway.py:135-185, core/runtime/receipts.py:596-683, :980-1015, core/runtime/audit_chain.py:326, :528 | The gateway emits an immutable MemoryWriteReceipt for the staged bytes before replacement. The store appends linked entries to _chain.jsonl and verifies them against receipt bodies. | tests/test_audit_chain.py:95, :169, :219, tests/test_memory_write_gateway_hardening.py:109"
  negative_eval: "Episodic revisions, scoped facade search, gateway index and latent-cortex admission | core/memory/episodic_memory.py:1011-1043, core/memory/memory_facade.py:1598-1611, core/memory/gateway_record_index.py:235, core/brain/llm/latent_cortex/epistemic_memory.py:671 | The corrected episode survives while its obsolete version disappears, including on out-of-order arrival. Other fixtures retain a matching transcript, a non-quarantined record and a fresh uncontested note. | tests/test_episodic_memory_runtime_hardening.py:227-265, tests/test_memory_facade_runtime.py:1630, tests/test_recall_follows_the_disk.py:62, tests/test_rlc_epistemic_memory.py:146"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "seeded"
matrix:
  memory_unit: "A scoped exchange revision, a vault chunk, a gateway record, a sealed pin, a profile fact or a belief keyed by namespace and key"
  storage: "SQLite episodes, an encrypted vault, JSON gateway records, a bounded belief snapshot and a receipt store with a SHA-256 chain"
  retrieval: "Hybrid vault search, lexical gateway index with an archive, episodic recall and a separate semantic reader for owner pins"
  write: "Facade writes default to a gateway that authorizes a snapshot, receipts its staged bytes and publishes by replacement. The panel mutates the vault directly."
  update_delete: "The latest exchange revision wins even on late delivery. The panel edits, deletes, freezes or hides one vault record. Profile corrections retain superseded value digests."
  scoping: "Chat binds principal, surface and transcript. Shared knowledge stays eligible and the owner can retain desktop continuity across sessions."
  integration: "Python daemon with a desktop client, chat and voice routes, an executive and a local memory panel"
  background: "Deferred belief snapshots, episodic consolidation, profile learning, vault retention and a gateway index with background refresh"
  trust: "Tentative, active, trusted and contested beliefs survive a completed snapshot. Counterevidence can reopen trust. Fresh disputes gate matching autonomous writes."
  strengths: "Gateway recall verifies the exact record against its receipt. Episode tests check both the surviving revision and the exclusion of its predecessor."
  risks: "A graph edge can change after the ledger refuses the change. Vault controls do not address independently stored pins or gateway records."
---

## 1. Executive Summary

Aura is a self-hosted Python agent. It can remember a dispute across restarts,
and a person can remove a memory from vault recall without destroying it.
Whether a correction holds depends on **which store answers the next question**.

For a revised chat reply, Aura keeps both versions and can retrieve just the
winner even when the obsolete version arrives last. For a world fact, the
belief ledger can retain the old value as trusted while the graph replaces
it. Both decisions happen inside one call to `BeliefGraph.update_belief`.
[Section 2](#2-mental-model) traces that call.

The memory panel operates on the vault. The default `MemoryFacade.add_memory`
write goes to a separate gateway. An explicit request to remember something
can also create a sealed pin that has its own retrieval path. The distinction
matters when interpreting a successful Delete or Mark False response.

**Licence.** The `LICENSE` research grant names 2 papers, *A preregistered
test of computational subjecthood in a running AI system* and *The Universal
Floor*. The code availability statement in [*Make the System the Calculator*](https://zenodo.org/records/25714286)
says readers may run the code to check its results. That title and DOI are
absent from the grant at this pin. The grant permits testing other systems
through the named papers' tests and publishing findings with attribution.
It is personal and revocable, limits modifications to those needed to run
the code and excludes redistribution, products, derivative works and model
training. The source is available for review and study.

## 2. Mental Model

**Follow one changed fact through both decision makers.** Suppose a kettle
moves from the pantry to the garage. Use a functional relation such as
`location`, with the old edge at confidence 0.6 and the old ledger value
trusted at 0.82 on 5 references. The graph and ledger each track confidence separately.
Assume equal centrality, no overriding state fact and an approved
executive check.

This example uses the kettle from the restart fixture as a hypothetical
input to the graph API. The graph asks `BeliefAuthority.review_update`
about the proposed target, passing a note made from confidence, centrality
and goal status. A single contrary note leaves the ledger at **pantry** with
`allowed=False`. The graph discards the return value. At incoming confidence
0.9 its own comparison favours **garage**, removes the pantry edge and saves
the graph (`core/belief_authority.py:279-318`,
`core/world_model/belief_graph.py:195-346`).

```mermaid
%% caption: A permitted update can produce two answers to the same question about location.
flowchart TD
    U["Proposed location<br/>garage, confidence 0.9"] --> G{"Executive permits<br/>the update?"}
    G -->|no| S["Stop before review"]
    G -->|yes| R["Review against the ledger<br/>pantry trusted on 5 references"]
    R --> C{"Enough contrary<br/>references?"}
    C -->|one| K["Keep pantry trusted<br/>allowed = false"]
    C -->|five| D["Keep pantry contested<br/>allowed = false"]
    K --> W["Graph compares its own weights<br/>confidence × (1 + centrality)"]
    D --> W
    W --> E["Equal centrality<br/>0.9 beats 0.6"]
    E --> F["Replace pantry with garage<br/>and save the edge"]
```

**The tool-result path can disagree in the other direction.** On a
successful tool call, the incoming handler invokes
`ExpectationEngine.update_beliefs_from_result` at its default confidence
of 0.8. The extractor handles file existence and type. Consider 2 admitted
observations of one path, first present and then missing, with no prior
entry or state override. The ledger takes the new value as contested
because the first value started at 0.35. The graph sees equal weights.
Its strict greater-than test fails, so it keeps **present** and raises
its confidence from 0.8 to 0.82. The contrary observation counts as one
more piece of evidence for the old edge
(`core/orchestrator/mixins/incoming_logic.py:1230-1241`,
`core/world_model/expectation_engine.py:131-152`, `:196-223`,
`core/world_model/belief_graph.py:318-346`).

Both examples are code traces. Other callers use the review result.
`SelfModel.update_belief` passes the reviewed key and value on to its own
decision (`core/self_model.py:389-419`).

## 3. Architecture

The service container gives `memory_vector`, `vector_memory`,
`semantic_memory` and `blackhole_vault` the same `BlackHoleVault` singleton
(`core/providers/memory_provider.py:90-111`). The following stores have
different identities and different correction rules.

| Store | Identity | What a change affects |
| --- | --- | --- |
| Vault | `bhv-` id per chunk | The panel replaces or removes that chunk, or changes its marks |
| Gateway | Family and record id | Publication replaces the file at that address |
| SQLite episodes | Conversation scope, session, exchange and revision | Higher revision supersedes a reply in the same exchange |
| User profile | User, category and statement key | A new statement can displace several prior facts |
| Session pin ledger | Sealed statement with principal, surface and session | A pin appends to a bounded list |
| Constitutional ledger | Namespace and normalized key | The retained value, evidence and dispute state |
| World graph | Source, relation and target | An edge can win or lose a conflict by weight |

`WorldModelEngine` has its own `data/world/beliefs.json`. Its `BeliefNode`
averages confidence for matching claim text and `get_context_injection`
selects up to 5 claims by confidence. Its schema has no constitutional
status (`core/final_engines.py:41-114`).

## 4. Essential Implementation Paths

| Question | Follow |
| --- | --- |
| Which beliefs come back? | `core/constitution.py:141` → `core/belief_authority.py:124-179` → `core/runtime/file_write_gateway.py:1648-1671` |
| Who acts on a dispute? | `core/executive/executive_core.py:841-858` and `:1045-1057` → `_intent_touches_contested_topic` |
| What does the operator see? | `interface/server.py:1258-1265` → `interface/memory_ui.py:159-170` → `interface/static/memory_panel.html:834-883` |
| What does the operator change? | `interface/routes/memory.py:406-510` → `core/memory/black_hole_vault_controls.py:50-164` |
| What makes a gateway record readable? | `core/memory/gateway_record_index.py:123` → `core/memory/gateway_record_format.py:27-70` |
| Where does a chat correction land? | `interface/routes/chat_preflight.py:1141-1155` → `core/memory/chat_turn_logger.py:245-328` → `core/memory/episodic_memory.py:1000-1052` |

## 5. Memory Data Model

**A snapshot keeps the current judgement.** `ConstitutionalCore` passes
`state_root() / "data" / "constitution" / "beliefs.json"` to
`BeliefAuthority`. Construction reads it back. A bare `BeliefAuthority()`
has no file. The 300-entry history deque starts empty in both cases.

A change to the retained judgement queues `write_text_behind(..., defer=True)`. The writer takes the
most recent `long_term_retention_policy().max_items` records by
`recorded_at` and omits values changed by a JSON round trip. A tuple, for
example, would come back as a list and contradict itself. The default cap
ranges from 10,000 to 75,000 with RAM and `AURA_LTM_MAX_MEMORIES` overrides
it. A returned review can precede the disk write
(`core/belief_authority.py:81-179`, `core/memory/retention_policy.py:90-116`,
`core/runtime/atomic_writer.py:454-536`).

**What changes a trusted answer?** With no state override, a new value starts
`tentative` at 0.35. Agreement adds 0.12 once per call containing fresh
evidence. Trust needs at least 2 distinct references and confidence of at
least 0.75. Otherwise agreement sets `active` with a ceiling of 0.70.
The evaluator counts distinct strings, including `note`. Changing a reported
confidence can thus count as fresh evidence from the same graph caller.

For a trusted belief, `against` groups objections by the first 180 characters
of the proposed value. It retains up to 10 alternatives with up to 10
references each. A challenger needs as many distinct strings as the incumbent
holds, with a minimum of 2. The threshold-crossing call keeps the incumbent,
lowers it to 0.70 and sets `contested`. An `IMMUTABLE` or `HARD_FACT` answer
from `StateAuthority.get_truth` takes precedence and sets `settled_as_fact`.
Ordinary objections cannot reopen such a record
(`core/belief_authority.py:183-321`, `core/state/state_authority.py:54-81`).

**The next call matters more than the tie.** At 0.70 a different value
enters through `contested_update`. Even a third location with no references
can take the value slot and remain contested. Repeating the incumbent with
no fresh evidence instead sets it `active` and removes the dispute from the
executive gate. Neither transition requires `reconcile`. A dispute and a
decision about which challenger won are separate operations here.

## 6. Retrieval Mechanics

**Chat filters by who is speaking and where.** The chat route binds
`SharedPastScope` to the request. The turn logger receives the principal,
surface, session, exchange and revision, and records the admitted turn as an
episode. `MemoryFacade.search` builds an admission predicate and applies it to
results before adding them to the response. The vault and gateway index can
also apply it before ranking (`interface/routes/chat.py:6959-7017`,
`interface/routes/chat_memory_state.py:2390-2417`,
`core/memory/memory_facade.py:1483-1591`).

The predicate distinguishes shared knowledge from personal records. A
different principal fails, as does a different recorded surface. Personal
records missing a principal or surface have an owner fallback. Conversation
records must match the transcript, with continuity across desktop epochs
when the owner scope names the same host. An unbound asynchronous search
without explicit scope arguments does not impose the chat boundary
(`core/memory/memory_facade.py:392-447`, `:1383-1391`,
`core/conversation/our_shared_past.py:60-80`,
`core/conversation/transcript_scope.py:87-108`).

**Ranking depends on the store.** Vault search combines 0.6 dense cosine
and 0.4 lexical cosine when embeddings are available, falls back to TF-IDF
and adds up to 0.25 for an exact substring. The gateway index scores query
terms against content and metadata words. The facade sorts the combined
candidates by code verification state, preserving retrieval order within a
state. A stale code reference can rank last and remain visible
(`core/memory/rag.py:413-489`, `core/memory/gateway_record_index.py:441-457`,
`core/memory/memory_facade.py:1636-1665`).

**An episode has a second route back.** After a SQLite commit,
`_index_episode` sends the description to the configured vector store with
`type="episode"` and `episode_id`. The provider passes the vault into the
episodic singleton. The resulting vault chunk has its own id
(`core/providers/memory_provider.py:228-233`,
`core/memory/episodic_memory.py:1098-1128`, `:2141-2146`).

The facade skips direct delivery of these chunks. Episodic search uses a
vector hit to fetch the authoritative SQLite row. When vector results fall
short or exact wording matters, it can also search SQLite by keyword.
Recent recall queries SQLite directly. That protects against a stale vector
copy after a reply is revised. It also means **editing, hiding or deleting
the vault copy leaves the original episode eligible** under the same scope
and revision rules (`core/memory/memory_facade.py:1551-1566`, `:1598-1619`,
`core/memory/episodic_recall.py:199-244`, `:276-321`,
`core/memory/episodic_memory.py:1958-2054`).

**Latent reasoning has an additional admission check.**
`SelectiveMemoryBridge._normalize` refuses expired records, a top-level
`contested` flag and mismatching tenant, user or session keys.
`EpistemicFirewall` clusters overlapping evidence and checks numerical and
polarity conflicts. If the verdict calls for abstention, cognitive ingress
passes on no admitted candidates (`core/brain/llm/latent_cortex/epistemic_memory.py:662-685`,
`core/brain/epistemic_firewall.py:277-368`, `core/brain/cognitive_ingress.py:744-762`).

## 7. Write Mechanics

**The gateway issues a receipt before publishing the record.** Both
`commit_interaction` and `_add_memory_result` take this path by default.
`AURA_MEMORY_WRITES_UNGOVERNED` selects legacy backends when set to `1`,
`true` or `yes`. A separate preliminary check can relax 5 missing-service
blocks for non-user-facing, non-explicit writes without an orchestrator.
That relaxation alone does not select the legacy backends
(`core/memory/memory_facade.py:67-109`, `:471-503`, `:1192-1204`, `:1905-1938`).

`ConcreteMemoryWriteGateway.write` snapshots the request, checks active
governance or calls the configured authority, then writes a pending file.
It fingerprints the staged bytes, emits a `MemoryWriteReceipt` and replaces
the target. A receipt failure leaves the prior target in place. A failure at
the final replace can leave a receipt for bytes that never became current
(`core/memory/memory_write_gateway.py:120-192`, `:299-367`).

**Revision order beats arrival order.** For chat episodes with positive
revisions, SQLite compares revisions within a session, exchange and
conversation scope under `BEGIN IMMEDIATE`. An older arrival goes into
history. A higher revision sets `source_authoritative=0`, `superseded_at`
and `superseded_by` on the displaced row. Consolidation selects authoritative
rows (`core/memory/episodic_memory.py:1000-1052`, `:1174`). A separate turn
about a changed fact has a different exchange id and needs its own
correction rule.

**Personal preferences have such a rule.** On a consented profile,
`ProfileManager` compares each extracted user statement with the facts
held before the turn. `what_it_replaces` requires contradiction in both
directions. If the inference reader is unavailable, the manager treats the
replacement list as empty. A newly worded statement has its own key and
can coexist with the old one (`core/memory/profile_manager.py:45-62`,
`:118-179`, `core/cognition/what_a_person_tells.py:252-274`).

`UserProfile.add_or_update_fact` removes the named facts and carries their
value digests forward. It checks for duplicate *evidence* on the current
fact. I found no comparison of a proposed value against
`superseded_value_digests` to prevent an old statement returning under a
fresh key (`core/memory/user_profile.py:285-402`).

## 8. Agent Integration

**The buttons reach the registered vault.** The panel loads up to 100
semantic rows including hidden ones. After an internal request check and
a Will decision, the route calls the vault's `_AnswersToAPerson` methods.
Edit recomputes term frequencies and splits long text into chunks. Delete
removes the selected record. Freeze blocks the other controls until lifted.
The mutation saves a vault snapshot (`interface/routes/memory.py:153-179`,
`:406-494`, `core/memory/black_hole_vault.py:65`, `:355-381`,
`core/memory/black_hole_vault_controls.py:42-77`, `:130-164`).

Contest and Mark False set both a boolean and an entry in
`marked_by_a_person`. Vault similarity search and `get()` without ids
exclude either human mark. The panel, export and direct id reads retain
access so a person can inspect or undo the decision. Both consolidation
readers skip marked records (`core/memory/marks_by_a_person.py:10-22`,
`core/memory/black_hole_vault.py:548-556`, `:628-669`,
`core/memory/semantic_defrag.py:300`, `core/brain/cognitive/memory_management.py:440`).

The distinction is visible in the UI. Aura's own welfare check can set
`contested=True` without the human mark. The panel reads the boolean and
offers **Uncontest** on such a row even though vault recall admits it.
The latent bridge refuses it (`core/memory/memory_facade.py:2180`,
`interface/static/memory_panel.html:857-883`).

**A request to remember has a separate reader.** The chat route seals
the statement and sends a placeholder with the sealed envelope to the
facade. It also appends to a ledger bounded at 500 entries. Given an
encoder, `pins_asked_about` scores every readable pin belonging to the
speaking owner. Two retained pins about the same location can both enter
ranking. The panel controls address only vault records
(`interface/routes/chat_memory_state.py:840-870`, `:1010-1105`,
`core/memory/what_she_was_asked_to_keep.py:45-90`, `:122-136`,
`core/phases/memory_retrieval.py:1232-1266`).

## 9. Reliability, Safety, and Trust

**A receipt is checked again on read.** For schema 2,
`read_committed_memory_payload` requires the receipt id, family, record id,
schema, length and SHA-256 digest to match. Copying an otherwise valid
file to another id fails. Schema 1 records without a write receipt id
retain legacy behaviour (`core/memory/gateway_record_format.py:27-70`).

The receipt store rejects different bodies under the same id. It appends
`seq`, `content_hash`, `prev_hash` and `entry_hash` to `_chain.jsonl`.
Verification checks links and re-hashes stored bodies. A caught chain
append failure leaves the durable receipt and reports the discrepancy.
The gateway's record check looks up that receipt independently of whole-chain
verification (`core/runtime/receipts.py:596-683`, `:980-1015`,
`core/runtime/audit_chain.py:326`, `:528`).

**Freshness gates action.** The strict executive defers matching non-user
`WRITE_MEMORY` and `UPDATE_BELIEF` intents below priority 0.9. Autonomous
research instead gets provisional metadata. After 6 hours a contest leaves
the gate while remaining contested. The summary counts all fresh disputes
but supplies only the first 32 sorted keys. A shared namespace can trigger
a match, and an omitted key can miss one. Empty keys or empty comparison
text trigger a global block when the count is positive
(`core/belief_authority.py:327-410`, `core/executive/executive_core.py:841-858`,
`:1333-1346`, `:1526-1584`).

**Affirmation takes a belief id, with no proposed value.** The web
interlocutor persists verified revisions after a causal check.
`_register_belief_revision` submits a revised status, then calls
`reconcile(..., resolution="affirmed")` without checking which value
survived. If that call to `review_update` just reopened a trusted belief,
affirmation activates the incumbent and attaches evidence for the revision.
Retirement removes the key entirely (`core/capabilities/web_interlocutor.py:2860`,
`core/capabilities/conversation_revision.py:418-432`, `:478-496`, `:531-546`,
`core/belief_authority.py:329-353`).

The [rubric](../../methodology/atlas-rubric/) leaves 3 marks unawarded.
Panel edits happen after admission and the agent can resolve disputes
(`human_review`). A supersession timestamp records a change in the store,
without a separate interval for when the fact held (`bitemporal`).
The profile digests, vault marks and belief objections do not enforce a
[rejected-value tombstone](../../patterns/rejected-value-tombstone/).

## 10. Tests, Evals, and Benchmarks

I read the tests at this pin and ran none of Aura's code. I ran
`python -m pytest tests/test_audit_chain.py` at the first pin,
[`e8866f43c54677d3f2877820cd74cf915af6fbb7`](https://github.com/youngbryan97/aura/commit/e8866f43c54677d3f2877820cd74cf915af6fbb7),
on Python 3.14 with `pydantic`, `pydantic-settings` and `psutil`.
All 16 passed. The file at this pin has 17 tests, including a comparison
of canonical encoder bytes with the legacy encoding.

**What the regression tests establish**

- `tests/test_what_she_believes_outlasts_a_restart.py` flushes deferred
  writes and reconstructs the authority. Its kettle case reopens trust on
  objection 5 and moves the value on objection 6. It also checks ageing,
  retirement, damaged input, hard facts and the actual `ConstitutionalCore`
  constructor. A flushed reconstruction leaves abrupt termination untested
  by this fixture.
- `tests/test_the_memory_panel_changes_the_memory.py` mounts the routes
  on FastAPI, overrides `_require_internal` and registers a real vault
  directly. It checks hiding and restoring a kettle, deleting it while
  retaining a bicycle tire, editing, freezing, provenance and export.
  The fixture seeds `vault.add_memory` directly. There is no corresponding
  SQLite episode in that test.
- `tests/test_episodic_memory_runtime_hardening.py:227-298` checks both
  arrival orders. Recent recall returns only the corrected reply, keyword
  search finds the correction and excludes the obsolete text, and
  consolidation boosts only the winner. `tests/test_memory_facade_runtime.py:1409-1423`
  checks that the current episode wins over a stale vector copy.
- `tests/test_memory_facade_runtime.py:1602-1642` puts a different reader
  and another transcript ahead of the desired record. Synchronous search
  keeps the matching and shared rows. Asynchronous search inherits the
  bound transcript with no scope arguments and returns the matching row
  at limit 1.
- `tests/test_memory_write_gateway_hardening.py:42-145` covers receipt
  failure with and without a prior file, then copied, altered, unacknowledged
  and restored bytes. `tests/test_recall_follows_the_disk.py:62-67`
  pairs a quarantined record with a visible one.
  `tests/test_rlc_epistemic_memory.py:118-164` pairs scope mismatches,
  expiry and contest with admitted controls.

**What the papers measured**

Bryan A. Young's [*Make the System the Calculator*](https://zenodo.org/records/25714286)
(28 December 2026, pp. 39–40) credits the Agent Memory Atlas for identifying
the restart and Delete defects. It explains why tests of the isolated
components passed. The author contributions statement attributes the design
and evidence criteria to Young and the code, tests and measurement scripts
to coding agents working under his direction.

The preprint's Table 3 compares answer confidence on the same questions
across 3 versions. On 400 search queries the first version cleared 80%
confidence 96 times and got 31 right. The third cleared it 9 times and got
7 right. That measures how often the system risks a confident answer. It
does not measure whether a corrected belief survives the next extraction.

[*A preregistered test of computational subjecthood in a running AI system*](https://zenodo.org/records/24075466)
(9 November 2026) reports 24 confirmatory criteria on matched copies of
saved state. All 3 papers by Young discussed here are non-peer-reviewed preprints.
The separate [Chen et al. audit](https://arxiv.org/abs/2610.41604)
(30 October 2026) examined Aura's Φ computation. Its intervention did
not test memory correction.

### Reusing a solution after the names change

[*The Universal Floor*](https://zenodo.org/records/25708440) (27 December 2026,
§4.9 and Table 11) tests whether Aura can recognize a solved game under
new names. What crosses between games is a set of **checked outcomes**.
Aura groups positions by whose turn it is, terminal value and the set of
successor groups. It stores an anonymous graph and a certificate in SQLite.
On reuse it verifies the certificate and groups the stored and incoming
positions together. A shared group supplies the value and steps left.
The solver derives the best moves in the incoming game's vocabulary
(`core/cognition/finite_outcome_memory.py:91-115`, `:162-240`,
`core/cognition/finite_state_abstraction.py:353-371`, `:407-455`, `:885-948`).

**A whole game under new names.** The [first replay](https://github.com/youngbryan97/aura/blob/efd95e2dc7149301e7d3dba40e57957f012909e8/tools/replay_outcome_transfer.py#L51-L86)
trains on a complete 18-position table. Separate processes reopen the same
per-seed database. The renamed input lists every legal move and every
transition as an observation. The script requires 16 decisions reused,
then 0 when position 2 changes sides. Every higher position has a path
through position 2, so the change reaches every decision. An independent
solver checks value, steps and all optimal moves in both conditions.

The script fixes the range at **16 seeds**. Young reports 1,000 seeds,
16,000 decisions reused before the change and 0 after, with all 18,000
positions correct in each condition. The script does not implement the
paper's empty-memory timing comparison. Young reports 5.81 ms with memory
against 4.67 ms without at 18 positions, 13.11 against 9.22 at 60, and
no retention at 200. The [storage limit](https://github.com/youngbryan97/aura/blob/efd95e2dc7149301e7d3dba40e57957f012909e8/core/cognition/finite_outcome_memory.py#L25-L35)
is 128 **groups**. A game with 200 positions can fit if enough positions
are equivalent.

**Two familiar games inside a larger one.** The [second replay](https://github.com/youngbryan97/aura/blob/044fc573c961da4424fee1bb1546f3974845b53a/tools/check_worlds_inside_a_world.py#L91-L159)
accepts `0 1000` for seeds 0 through 999. It stores two 9-position games
and 15 distractors, then joins the pair under 4 new positions. The changed
case starts from a copy of the database made before solving the joined game.
In [Young's rerun](https://github.com/youngbryan97/aura/discussions/21#discussioncomment-20854050),
all 22,000 positions agreed with the independent solver in each condition.
Reuse fell from 13,641 decision groups to 9,825 after one position changed
sides. Median time was 3.84 ms with memory and 0.28 ms without.

The second script checks each answer but compares reuse **counts** summed
over seeds. Equal totals alone cannot show that every reused group was
the intended one. A stronger test would compare the expected and reused
sets of decision groups for each seed, especially after the change.
I read both pinned scripts and ran neither. All measurements above are Young's.

## 11. For Your Own Build

### Steal

- **Test both arrival orders.** Write revisions 1 and 2, then repeat with
  2 first. Check the winning id, the losing id and what consolidation
  strengthens. Aura's episode fixture does all 3.
- **Bind a receipt to bytes and identity.** Test a valid record copied
  under a different id as well as altered content under the right id.
- **Reopen the service that production constructs.** A passing round trip
  through a test-supplied path says little about a missing path at boot.

### Avoid

- Counting changes in a confidence annotation as independent witnesses.
  Aura's own `InquiryEngine` offers a useful comparison. `told_answer`
  checks for shared addresses or digests before counting another telling
  (`core/epistemics/inquiry_engine.py:253-289`).
- Confirming a revision by key alone. Carry the expected incumbent and
  proposed replacement into adjudication, then check which value became
  active.

### Fit

For a personal agent, separate the right to inspect disputed material from
the right to use it in a reply. The vault offers a small example. For a
change in the world, keep the old answer available at the time it held.
[CtxVault](../ctxvault/) distinguishes superseding a fact from revising the
record and supports separate `valid_at` and `known_at` reads.

## 12. Antipatterns / Risks

- **Record identity stops at a store boundary.** A marked vault chunk can
  disappear from semantic search while its source episode remains current.
- **A tie reopens the question without binding the next answer.** A
  third value can occupy the contested slot without any of the evidence
  that reopened it.
- **A weaker objection can strengthen the disputed edge.** Counting that
  observation as corroboration makes the next correction harder.

## 13. Build-vs-Borrow Takeaways

For a correction that spans stores, start with the source record. Give each
projection its source id and revision, resolve that identity before serving
it, and decide explicitly whether a control changes the source or just one
view. Aura's episode reads demonstrate the lookup. The next step is to
apply the same identity on the way back from the panel.

## 14. Open Questions

These are proposed regression cases. I have not run them.

1. Store a chat episode through `record_episode` with the provider's vault
   attached. Mark its projection false through the route. Reopen both stores
   and query the original words through the vault, `recall_recent` and
   `MemoryFacade.search`. Should the episode remain eligible? Keep a second
   episode visible so an empty result cannot pass.
2. Drive the [kettle example](#2-mental-model) through the graph with the
   authority registered. After a flush and reopen, compare the ledger's
   value and status with `get_beliefs_about`. Which one may inform an action?
3. At the fifth objection, branch the test. Repeat the old value without
   evidence, submit a third value without evidence, or affirm the proposed
   correction. Which value should each branch release to the executive?

## 15. Appendix: File Index

| File | Role |
| --- | --- |
| `core/constitution.py`, `core/belief_authority.py` | Production path, snapshots, counts and transitions |
| `core/world_model/belief_graph.py`, `core/self_model.py` | Callers that use different parts of the review result |
| `core/capabilities/conversation_revision.py` | Receipt and reconciliation after a verified challenge |
| `core/memory/memory_facade.py`, `core/memory/episodic_recall.py` | Scoped delivery, episode lookup and keyword fallback |
| `core/memory/episodic_memory.py`, `core/memory/chat_turn_logger.py` | Revision selection, indexing and background profile learning |
| `core/memory/profile_manager.py`, `core/memory/user_profile.py` | Replacement candidates and superseded value digests |
| `core/memory/what_she_was_asked_to_keep.py`, `interface/routes/chat_memory_state.py` | Sealed pin writes and semantic recall |
| `core/memory/black_hole_vault_controls.py`, `core/memory/marks_by_a_person.py` | Record mutation and recall exclusions |
| `core/memory/memory_write_gateway.py`, `core/memory/gateway_record_format.py` | Publication and receipt validation |
| `core/runtime/receipts.py`, `core/runtime/audit_chain.py` | Immutable receipts, link verification and export |
| `LICENSE`, `CITATION.cff`, `CLAIMS_MATRIX.md` | Research grant, preprints and local falsification criteria |

### Recorded searches

From the full checkout at the pinned revision. For size, count newline bytes
in tracked `.py` blobs, including empty files in the file count.

- `git ls-tree -r --name-only HEAD | grep -E '[.]py$'` and `git cat-file --batch` on the corresponding `HEAD:path` entries. Activity uses `git rev-list --count HEAD` and `git shortlog -sn HEAD`.
- `git grep -c -E '^[[:space:]]*(async[[:space:]]+)?def test_' -- 'tests/*.py' | awk -F: '{n++; s+=$NF} END {print n, s}'` counts functions and files containing them.
- `git grep -nE 'BeliefAuthority[(]|[.]review_update[(]|[.]reconcile[(]|fresh_contested_keys|settled_as_fact'` traces the boot path, graph and revision callers.
- `git grep -nE 'marked_by_a_person|marks_of[(]|out_of_recall[(]|shown_on_the_panel|_index_episode|_keyword_search|_get_semantic_memory'` separates vault exclusions from episode reads.
- `git grep -niE 'tombstone|rejected_values?|superseded_value_digests|[.]against|[.]contradictions|what_it_replaces'` finds profile history and objections. Neither supplies a value veto on re-extraction.
- `git grep -niE 'valid_(from|to|until|at)|valid_time|bitemporal|event_time|occurred_at|superseded_at'` distinguishes episode revision time and health expiry from fact validity.
- `git grep -niE 'pending_review|awaiting_approval|human_review|review_queue|[.]quarantine[(]|contest_memory|mark_false'` finds post-write controls. I found no memory admission queue requiring a separate human decision.
- `git grep -nE 'principal_surface|bind_shared_past_scope|recall_matches_transcript|_memory_visible_to_principal'` also checked at the November revision for the stored principal and its reader.

## History

**2026-12-29** — [`f3c0db487a7ba71d32a572486ef878334034f8dc`](https://github.com/youngbryan97/aura/commit/f3c0db487a7ba71d32a572486ef878334034f8dc) — 5,069 commits since the November pin. `1da80e33f` persisted the constitutional ledger and reopened trust on counterevidence. `76876d70d` connected the panel to the vault. [Section 6](#6-retrieval-mechanics) follows the surviving SQLite source and [section 2](#2-mental-model) the graph's independent decision. Added `scope_enforced`. The November report missed the existing principal filter and described the facade's optional fallback as its default. Commit `a5ddc3395` expanded the research grant on 28 December. [Section 10](#10-tests-evals-and-benchmarks) covers the regression cases and 3 preprints. Screened before reading. No auto-run or fresh dependency findings, 9 build-time execution points and 6 unpinned surfaces. I installed and ran nothing from Aura.

**2026-11-16** — [`19cf16e8450f30396013e3ccaefdf9fdbad03b77`](https://github.com/youngbryan97/aura/commit/19cf16e8450f30396013e3ccaefdf9fdbad03b77) — re-read 3,673 commits on; `negative_eval` added, on tests committed since 22 July 2026. Four statements were wrong at every earlier pin. The persisted `contested` key has a reader, the latent-cortex ingress, and [section 10](#10-tests-evals-and-benchmarks) cites its must-not-admit cases. Repetition has not promoted a belief to `trusted` since 2 August. `reconcile` has a caller. And the operator's memory panel exists, dispatching to methods the registered service lacks ([section 1](#1-executive-summary)). The licence gained a research-use grant on 9 November and the project published a preprint. Screened first, two manifests inside the cooldown; nothing installed or run. [Section 10](#10-tests-evals-and-benchmarks) also records an outside audit of the φ core, [arXiv:2610.41604](https://arxiv.org/abs/2610.41604), and the upstream fix that cites it.

**2026-10-01** — [`cf84a733c4bcf174646bc2a955d996ed170b990e`](https://github.com/youngbryan97/aura/commit/cf84a733c4bcf174646bc2a955d996ed170b990e) — read again at the same commit; no mark moved. Sections 1 and 10 said *"I ran it"* without naming the commit: the 16 audit-chain tests ran at the first pin, `e8866f4`, and later readings ran nothing. The test file is byte-identical here, while `core/runtime/audit_chain.py` grew from 611 to 692 lines, so the run predates the module. The page called this the only hash-chained audit in the atlas; [aimee](../aimee/) and [Midas](../midas/) carry chains too, and the claim is now scoped to Aura. Section 1 and section 10 gave two different test censuses, neither from this pin; both now give 46,060 functions in 4,077 files, by the method under Recorded searches.

**2026-09-19** — re-pinned to [`cf84a733c4bcf174646bc2a955d996ed170b990e`](https://github.com/youngbryan97/aura/commit/cf84a733c4bcf174646bc2a955d996ed170b990e), read as part of a corpus re-test of `trust_state` against the filtering-versus-ranking line. **The mark holds, and the vocabulary was under-reported.** The gate itself is where it was and still fails closed: an autonomous `WRITE_MEMORY` or `UPDATE_BELIEF` intent below priority 0.9 whose topic matches a contested key is deferred (`core/executive/executive_core.py:858-871`), and `_intent_touches_contested_topic` returns true — the global block — when contests exist but no keys or no comparable text are available. What the previous record missed is that `BeliefMutationRecord.status` defaults to `tentative` (`core/constitution.py:115`, assigned at `:171`), so the vocabulary is four values rather than the three the record named; `trusted`, `active` and `contested` are then assigned by the evaluator at `:190-249`. The two qualifications already on the record were re-checked and stand: the status filters writes rather than reads, and it does not survive a restart. Every cited line was re-mapped. Screened again first; nothing installed or run.

**2026-09-14** — [`165f29a83b47362fccf0cddca4b3322fcb597a7a`](https://github.com/youngbryan97/aura/commit/165f29a83b47362fccf0cddca4b3322fcb597a7a) — second reading, 5,339 commits on. Screened first: no auto-executing surface, nine build-time execution points, two dependency manifests inside the seven-day cooldown; nothing was installed and nothing was run, so unlike the first reading the audit-chain suite was read rather than executed. The pin is an ancestor of `HEAD` and the history was not rewritten — the drift is real, and the authorship table behind it is now in section 1. All three central findings hold at this commit and their line numbers are corrected: `self._beliefs` is still a bare dictionary with no `save` or `load`, `BeliefNode` still has no status field, and the persisted provenance `contested` flag still has no reader. Both marks were re-tested at the producer and both hold, and each now carries the evidence record it had been asserted without; `trust_state` is recorded as guarding the *write* path, which is where the gate sits. The gate itself is the addition: it defers only intents that touch a contested key, under a docstring naming the live hour when the global form deferred 71 unrelated writes.

**2026-07-31** — [`e8866f43c54677d3f2877820cd74cf915af6fbb7`](https://github.com/youngbryan97/aura/commit/e8866f43c54677d3f2877820cd74cf915af6fbb7) — first reading.
