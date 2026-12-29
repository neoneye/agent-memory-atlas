---
title: Governed Write Gateway
eyebrow: Pattern · Governance
description: Route every durable belief mutation through one transactional path that enforces actor, trust, conflict, provenance, and tombstone policy.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Make one backend operation responsible for the invariants of durable memory, regardless of whether a write originates from chat, an agent tool, an API, a review screen, or background extraction.

## The problem

Memory systems often grow several write paths. One creates evidence, another checks duplicates, a third allows an assistant to overwrite an active fact, and a background worker bypasses all three. Policy then depends on which interface happened to receive the write.

## The pattern

Expose narrow adapters but converge on one governed command:

```mermaid
%% caption: every writer — command, tool, review UI, background extractor — reaches the store through one gateway that applies actor, scope and trust policy before an atomic write
flowchart TD
    A["User command"] --> G["Governed write gateway"]
    B["Agent tool"] --> G
    C["Review UI"] --> G
    D["Background<br/>extractor"] --> G
    G --> P["Actor + scope +<br/>trust policy"]
    P --> K["Dedupe, conflict,<br/>tombstone checks"]
    K --> T["Atomic claim, evidence,<br/>relation, audit write"]
```

The gateway accepts an explicit actor, scope, candidate value, evidence, source, and intent. Inside one transaction it:

1. Normalizes identity and value.
2. Checks authorization and sensitivity.
3. Searches same-key and near-duplicate memory.
4. Checks rejected-value tombstones.
5. Chooses create, corroborate, conflict, supersede, or refuse.
6. Assigns trust state according to actor and evidence.
7. Writes provenance and audit events.

Correction should use the same invariants and atomically supersede the old claim while creating or activating the replacement.

## Why it works

One gateway makes policy auditable and testable. New integrations inherit existing safeguards instead of reimplementing them. Atomicity prevents half-corrections such as superseding an old claim without successfully creating its replacement.

## Tradeoffs

The gateway can become a monolith. Keep storage, normalization, and policy components separate behind the command boundary. High-contention keys may need locks or serializable transactions. Not every note deserves belief governance; distinguish low-risk archival capture from claims that influence behavior.

## Cost to adopt

**Build:** one transactional path all mutations pass through, plus enforcement
that they cannot bypass it — a private store, a lint rule, or a type that only
the gateway can construct.

**Forces elsewhere:** the gateway becomes a bottleneck for feature work, and
every new write path is a negotiation with it. Its failure mode is a design
decision, not an accident: fail-closed loses writes during an outage, fail-open
admits ungoverned ones.

**Ongoing:** policy lives here and needs review as policy, not as code.

**Skip it if** there is exactly one writer. A gateway in front of a single
caller is ceremony.

## Seen in the atlas

### Read these first

- [RainBox](../../systems/rainbox/) — the reference: one locked path running dedupe, tombstone checks, conflict detection and actor trust in a single transaction, with an atomic correction beside it.
- [OpenSRE](../../systems/opensre/) — a small complete instance, and the lesson that the policy inside the gate matters more than the gate: every check after the model's proposal is deterministic.
- [Aura](../../systems/aura/) — authorize the snapshot, issue a receipt for staged bytes, then publish. Check the receipt again on read.
- [Osiris](../../systems/osiris/) — exclusivity stated as the contract, and the system's own housekeeping writing around it.
- [ruflo](../../systems/ruflo/) — the read-side half of the threat a write gateway answers.

### Every instance

[RainBox](../../systems/rainbox/) is the reference: `record_belief` is the
single path, taken under a Postgres advisory lock, running dedupe, tombstone
checks, lattice-aware conflict detection, and actor-based trust in one
transaction, with `correct_belief` as its atomic correction counterpart.

Several systems reach the same shape with a narrower policy inside the gate.

[Aura](../../systems/aura/)'s `ConcreteMemoryWriteGateway` checks active
governance or consults the configured authority. Without either it denies
the write. It also denies on a handled authority failure. It stages the
authorized snapshot, emits a receipt for its bytes, then replaces the target.
A failed receipt leaves the old target alone. A failed replacement can
leave a receipt without a published record.

`MemoryFacade.add_memory` uses this gateway by default. A preliminary
constitutional check can relax 5 missing-service blocks for internal,
non-explicit writes without an orchestrator. That leaves the gateway check
in place. Selecting legacy storage takes a separate setting,
`AURA_MEMORY_WRITES_UNGOVERNED`. The panel's governed edits target the vault
directly.

[Osiris](../../systems/osiris/) states exclusivity as the contract of its actions
layer — *"the only mutation path into the ontology"*, with the domain write, its
`audit_log` row and any outbox rows committed in one transaction, and *"No
bypassing."* Its own daily housekeeping deletes audit rows and redundant
assertion rows through raw SQL outside that layer, and a source's own assertion
writes no audit row, so the stated contract holds for the writes agents make and
not for the maintenance the system runs on itself. [runar-forge](../../systems/runar-forge/) routes MCP saves, prompt
capture, extraction and its crawler through one `propose`, which strips private
blocks and redacts secret patterns before it bounds content, then stamps the
author and dedupes on a topic key. [Neuron](../../systems/neuron/) refuses a
missing required field or an invalid enum value at one `enforceFieldSchema`
before the row lands. [kannaka-memory](../../systems/kannaka-memory/) sends every
wire-to-store absorb through `absorb_gate`, which forces the hallucination flag to
the local default because a remote peer must not be able to set or clear its own
verdict.

[OpenSRE](../../systems/opensre/) is a small complete instance, and what it puts in the gate matters more than the gate itself.
Two writers — an agent tool and an automatic post-turn extractor — reach one
`save_memory`, which takes a directory lock, preserves `created_at`, writes
through a temp file and an atomic replace. The policy in front of it is what
distinguishes it: a closed type vocabulary, a **model-free grounding check**
requiring an extracted infrastructure or incident claim to share distinctive
tokens with text the user typed, a refusal of anything extracted from a
transcript containing the product's own demo scenarios, and a secret filter whose
rejection names the rule rather than echoing the value. Only the proposal step is
a language model; every gate after it is deterministic and testable, which is
what makes the committed negative cases possible.

[PLUR1BUS](../../systems/plur1bus/) shows what a gate can demand of a correction,
and which caller should be allowed past it. `lib/safe-update.js` refuses a content
change missing either `updateSource` or `updateEvidence`, refuses new text with no
new embedding, deduplicates on a hash of the change rather than of the row, and
appends the outcome to a reconsolidation event log — five checks in one function,
each of which a caller cannot skip. The sixth is a **semantic drift gate**: the
correction is rejected outright if the new embedding sits more than 0.45 cosine
from the old, on the reasoning that a replacement meaning something else is
corruption rather than correction. The two callers in the tree take opposite sides of it. The automated
conflict apply, behind a `confirm === true` check, calls `safeUpdate` with the
gate on and turns a drift refusal into `review_only` instead of a write. The
user's `/correct` command passes `skipDriftGate: true`, with the reasoning at the
call site: a nonce-confirmed user correction is exactly the case where large drift
is intended, the confirmation dialog shows the old and new text in full, and the
gate throws rather than warns. A skipped gate does not skip the measurement — the
drift is recorded on the audit event. That split is the part worth carrying: a
gate can meaningfully refuse a correction on semantic grounds, and the caller
that should pass it is the one a person has confirmed, not the one a resolver
chose.

[Memory Palace](../../systems/memory-palace/) shows the write-side version with a
degradation rule most gateways lack. `write_guard` runs a semantic and a lexical
search before a write and returns `ADD`, `UPDATE` or `NOOP` — and when the
embedding provider has degraded to a hash fallback and fail-open is not explicitly enabled, it returns `NOOP` with the
reason instead of a decision. A duplicate gate that falls through to "not a
duplicate" whenever its evidence is bad is the failure this avoids.

[ClawMem](../../systems/clawmem/) gates the *destructive* branch on the quality of
the classifier that would select it: `resolveEffectiveContradictionPolicy`
downgrades a configured `supersede` policy to a non-deactivating `link` whenever
no audited judge is configured, warns once per process, and emits a
`merge_supersede_blocked` audit event per occurrence. The comment gives the
reason — "an unaudited heuristic whose number-mismatch score sits exactly at the
default action threshold must never select deactivation".

[Hermes Agent](../../systems/hermes-agent/) routes memory mutations through a
staged write-approval gate, per subsystem and off unless configured, that can allow, block, or hold a write for human
approval — but the gate **fails open** if its module cannot be imported, which is
documented in the code and worth noticing: a gateway's failure mode is part of
its design.

[Hestia](../../systems/hestia/) declines the gateway for one adapter on purpose.
The diagram above routes background extraction into the same governed command as
every other caller; Hestia routes it somewhere else. `brain/note_taker.py`
extracts durable facts from conversation and they *"land in a review inbox
(`memory/inbox/*.md`), NOT straight into the live memory store"* — the queue is
deduplicated against both live memory and its own pending entries, and
a person promotes or drops each one with `review_notes.py` or a tap on an
e-ink board. The module states that *"deployment environment variables cannot
bypass this gate"*, and a test sets the legacy `HESTIA_NOTETAKER_AUTOWRITE=1`
and asserts the fact reaches the inbox, not the store. The gate rests on
recall not reading the inbox directory, so `HESTIA_INBOX_DIR` pointed at the
memory directory undoes it. The direct write path still goes through one governed function with a `type`
whitelist that raises rather than coercing, and returns the error text to the
model so it can retry. So this is not a system without a gateway; it is one that
decided the *least* trustworthy adapter should not have a machine-decided verdict
at all. Worth weighing against the cost: the queue defers the judgement rather
than deciding it, and nothing downstream can mark a promoted fact wrong.

[Lobu](../../systems/lobu/) separates the gate from the writer completely. Its entity-mutation surfaces are described in their own comments as policy-blind: each builds one mutation request, calls the gate, and acts on the decision without importing any policy module. The one shipped interceptor consults a write-policy table whose action and effect rows resolve to auto, approval, deny or disabled, and an approval turns the write into a deferred mutation whose queue closure the core runs strictly post-commit — the repository's stated invariant that approvals never ride the caller's transaction. Two details make the gate hold rather than merely exist: the approval context check rejects any context carrying an agent, client, MCP session, acting Automation or token-derived session and requires a user id, so an automation cannot approve the run it queued, and the queued proposal carries the snapshot it was built on, so a field a human edited in the meantime is skipped as stale instead of being clobbered by the approval. The gate had one hole beside the check: the MCP App card resolved approvals by redeeming a "human pressed Approve" capability, and until 17 November 2026 that capability was handed to any connected client, which could read it and approve its own queued write; it is issued only to hosted web clients after that date.

[yantrikdb-mcp](../../systems/yantrikdb-mcp/) is a counterexample: a gate that is thorough and not exclusive. `skill(action="define")` runs a write gate off by default and frozen at import, schema validation, content scanners, a namespace allowlist, attribution, an audit line and a stamped hash, while the generic `remember` tool writes into the same `skill_substrate` namespace with any metadata. The catalog reader filters on namespace and a metadata tag and accepts a missing hash as a legacy row, so a skill written past the gate is served. The server's own cluster-mode warning states the fix — "the MCP server's gate alone is not sufficient" — and it applies in embedded mode too.

[MEX](../../systems/mex/) builds the gateway and then routes the ordinary loop around it. `mex wiki apply` is the only module that writes Wiki Markdown, re-plans against the current tree, blocks on the subject's content hash, and journals an intent and a completion line to a committed, body-free ledger. The GROW checklist its setup installs tells the agent to edit `context/` files directly after every task, and the ledger's own header says manual edits leave no entry. The gateway's guarantees therefore cover the rare path, and the repository's own ledger holds two agent operations beside 130 migration lines.

[MIND-Mem](../../systems/mind-mem/) makes exclusivity a property of the store rather than of the callers. Every `BlockStore.write_block` implementation calls `require_admission` and raises when no receipt from the governance gate is open, the receipt names an ingest tier whose row in `INITIAL_STATUS` fixes the status the write may carry, and `tests/test_governed_write_paths.py` parses the source tree and fails on any new raw caller, with a negative control on its own matcher. What the gateway cannot see is the store itself: the corpus is Markdown, and a block written by an editor enters recall with no receipt at all.

[Cortex (Obelyth)](../../systems/obelyth-cortex/) runs two write paths with
opposite governance into one store. A guest's `brain_propose` lands in a Redis
queue that only the passcode console or a trusted MCP door can drain, and
acceptance commits the note and a receipt keyed on the proposal id in one Git
operation, so a retried accept resolves instead of applying twice. The trusted
door's `brain_write` reaches the same `writeNote` with none of that: no
review, no receipt, and a `replace` retry that overwrites a concurrent write.
The gateway exists, and only the untrusted caller is routed through it.

[Flowly](../../systems/flowly/) puts one admission function in front of every writer but Obsidian ingest, and lets the writer pick its queue. `gate.admit` takes the chat tool, the graph hook, the dreamer, the importer and voice notes alike, and admits only a proposal whose quote is found in one of the owner's own messages, carrying the owner's numbers and no close match to an owner rejection. A governed `memory_append` writes no file line: `MEMORY.md` is rendered from active items. Whether a quoted write is active or queued turns on the writing model's own `stated` or `asked` label, so the gateway verifies the evidence and not the reading. `write_file` to `MEMORY.md` reaches the injected manual region with no gate at all.

[Global Agent Memory](../../systems/global-agent-memory/) converges every adapter — MCP tool, CLI, dashboard — on one `MemoryService` over one `VaultRepository`, and that gateway enforces idempotency by request id, compare-and-set on `updated_at`, a pure lifecycle transition table and an append-only audit line. It enforces no actor. The same `approve` is reached from the agent's tool list and the owner's dashboard, and `supersede` activates a candidate replacement without passing the transition table. Its invariants are all about consistency and none about authority.

[Commonly](../../systems/commonly/) governs the writer rather than the write. Its memory routes resolve identity from the token, stamp every derived field, refuse `system_exchanges` as read-only and `cycles` as append-only, and on a public seat refuse any write whose token lacks a marker minted only when the owner woke the turn (`backend/routes/agentsRuntime.ts:3140-3146`). Five writers reach the document through separate code, though. The hosted agents' append tool has no owner-woken rule, and the sync route's `full` mode `$set`s `sections` to the agent's payload, so the sections it refused a moment earlier are deleted along with every omitted section's history (`:3592-3600`). A read-only rule enforced by validating the payload holds only for writes that merge.

[Cartographer](../../systems/cartographer/) makes the gateway the only committer and judges the final diff. Every concept tool runs inside one wrapper that pulls under a per-KB git lock, runs the handler, regenerates indexes, lints the changed pages against `HEAD` in a quarantine object store and rolls back any new finding the write could have avoided, so a refused write leaves not even a blob; no setting lowers it (`internal/mcpserver/gitwrap.go:51-170`, `internal/mcpserver/writegate.go:114`). Two things reach history around it. The wrapper first commits whatever changed in the working tree, ungated, as external changes (`gitwrap.go:354-367`), and the pull brings in whatever anyone pushed to the remote. And the gate judges form only, links, contracts and secrets, so a well-linked wrong page is served to every agent from its commit.

[Mem-Forever](../../systems/mem-forever/) puts the gateway in a git pre-commit hook and gates on a field the writer fills in. `brain.py review --staged` compares every staged file under `soul/`, `memory/` and `handoff/` with `HEAD`, rejecting a new boundary or anti-pattern without an owner source and an owner block edited by any other (`tools/brain.py:3848-3905`). The owner sources are values of `by:`, and two of the three, `owner_confirmed` and `legacy`, are accepted with no evidence, so a writer that types either passes every rule (`:2295`, `:3883-3896`). The gate also checks base blocks only for boundaries, so a deleted owner fact or a deleted memory file goes through (`:3867-3872`, `:3921-3926`), and `--no-verify` reaches history around it.

[Cogiforge](../../systems/cogiforge/) puts a stricter gateway in the same place, and the same place is the limit. Its hook judges the memory file from the index and each cited source from `HEAD`, blocks on any exit other than 0, and fails closed when it cannot tell what is staged (`.githooks/pre-commit:77-95`, `core/memory.py:488-562`). The agent writes the file with its own tools and `CLAUDE.md` imports it from the working tree, so every later session reads a line before, or without, any commit (`CLAUDE.md:25-27`). **A gate at commit governs history; the gate that governs memory sits where the file is read.**

[AtMem](../../systems/atmem/) puts a deterministic gateway between a model and the store and leaves a second door beside it. On the control plane, AtBot's proposals reach `submit_proposal`, which admits one `active` only when its source is a host-authenticated message, the action is an add, sensitivity is ordinary, no active record conflicts on the fact key and no related record is tainted, and otherwise stores it `quarantined` with taint labels; a secret or a "do not remember" signal is refused before anything is written (`atmem/memory.py:492-720`). The host's control MCP refuses every tool outside an eleven-name allow-list, so it cannot review or activate (`atmem/control/server.py:127-128`, `:358-374`). The engine's own `atmem mcp` server, offered for any MCP host, takes `source_type` from the model with `user_message` in its enum, `subject_id` as an argument, and registers `memory_promote` (`atmem/mcp/server.py:128-150`, `:214`, `:954-960`).

[Vellis](../../systems/vellis/) has the single gateway and a parameter that lowers it. Every graph mutation goes through `_apply_normalized_change_batch`, which resolves references, writes a ledger row, validates the batch against the live schema and constraints and restores a preimage if applying it fails (`components/rtg/controller/implementation.py:277-344`). The method takes `validation_mode`, and four MCP write tools pass the agent's value through, so `"skip"` applies a batch unchecked; the next start replays it and refuses to open if the graph no longer validates (`apps/rtg_knowledge_graph/starter_schema.py:81-92`). The live lane also flips a staged candidate live without the cutover that would have validated it, since it refuses only `live: false` (`implementation.py:2015-2029`). Where [Cartographer](../../systems/cartographer/) has no setting that lowers its gate, this one is an argument.

[NodeDB Lite](../../systems/nodedb-lite/) has two doors into one document store and only one keeps its invariants. The `NodeDb` trait's `document_put` and `document_delete` append a version to a bitemporal collection's history and ask the host's `SyncGate` whether the document may leave the device (`nodedb-lite/src/nodedb/trait_impl/document.rs:64-190`). The SQL path's insert and delete branch only on whether the collection is strict and write the CRDT row (`nodedb-lite/src/query/document_ops/writes/insert.rs:156-176`, `nodedb-lite/src/query/document_ops/writes/delete.rs:46-58`), while the SQL scan of a bitemporal collection reads the history (`nodedb-lite/src/query/engine_read.rs:28-56`). The gate is also skipped by `document_put_with_valid_time`, the batch path and `vector_insert`, so which writer was called decides both what a later read returns and what reaches the server.

[Concilium](../../systems/concilium/) gates one tier and leaves the tier beside it open. An agent's change to its own profile goes through `propose_agent_update`, which strips the autonomy flag and stores a `proposed` row the served profile does not read, and only an `agents:manage` principal that covers the agent's scopes and collections applies it (`src/mcp_rag_api/core/agents.py:416-469`, `:487-510`). The same agent writes memories with `remember` at once, including a `procedure` at importance 5, and `load_agent` hands those to every later session beside the reviewed prompt (`src/mcp_rag_api/core/memory.py:26-70`, `:101-164`). The review verb is itself an MCP tool on every manager connection, so a manager agent can approve another agent's prompt with no person in the loop. A gateway on the instructions an agent may follow needs to cover every store that reaches the same context.

[Infinity Context](../../systems/infinity-context/) builds the gateway's permission split and hands the agent the key above it. The server requires `memory:capture` to create a suggestion and `memory:govern` to approve one, confines a govern token to its memory scope, and refuses `/v1/suggestions` to repository tokens (`packages/infinity_context_server/infinity_context_server/api/auth.py:248-289`, `:411-416`). The installer writes the agent's MCP config with the root service token, which matches before any permission check (`auth.py:67`, `packages/infinity_context_cli/infinity_context_cli/mcp_config.py:32-39`), and the MCP server registers `memory_approve_suggestion` beside `memory_suggest_fact`, allowed in the default `suggest` mode. With no scoped token, the reviewer recorded is the request body's `actor_id`. **Provision the narrow credential in the installer, not in a follow-up step the user is asked to take.**

[MemoryOS (memengine)](../../systems/memengine-memory-api/) governs the write path and leaves the edit path beside it. Every extraction goes through the resolver, which writes the memory, its claim revision, a version, an audit row and a vector outbox row in one transaction, and the operator decision re-reads all of it under row locks against the preview's versions (`api/services/conflict_resolver.py:2919-3036`, `api/services/service_correction_service.py:225-299`). `update_memory`, behind PATCH and the MCP `correct` route, assigns the new text, records a `manual_edit` version and commits with no claim and no audit row (`api/services/memory_service.py:628-722`); the read gate compares claim to revision and not to the text, so the edit is served as the claim's winner, and the operator path then refuses the record because the revision no longer matches its content (`api/services/service_correction_service.py:151`).

[Provena](../../systems/provena/) puts the gateway's last check in PostgreSQL. The handler requires a `human` credential to change a claim's status, and underneath it a trigger refuses any claim update without a `memory_action` row carrying the same version and statuses, while another refuses that row unless an active human credential signed it; the event, evidence, action and relationship tables refuse update and delete outright (`alembic/versions/ccc08f8f4372_initial_evidence_model.py:173-194`, `alembic/versions/b7e34c1f6a20_human_status_guard.py:14-26`). A committed test tries the direct SQL route and requires it to fail. What the gateway does not govern is first delivery: every candidate is retrievable, labelled, before anyone reviews it.

[Cairn (dsh-memory)](../../systems/dsh-memory/) puts the deletions behind the gateway too, and leaves a background pass outside it. With `confirmBeforeWrite` on, every tool verb, `memory_remove`, `memory_forget`, `memory_pin` and `memory_unpin` included, and every extraction route write a proposal carrying an action and a target, which no recall path reads; only the panel's `suggestAdopt` and `suggestReject` remote methods resolve it, and none of the ten agent tools does (`src/tool/index.ts:300-326`, `src/store/index.ts:1129-1194`, `src/remote/index.ts:620-665`). The switch defaults to off, adoption is a no-op for entry proposals on the SQLite backend (`src/store/sqlite.ts:620-646`), and the opt-in consolidation sweep updates and supersedes entries without reading the switch (`src/review/sweep.ts:270-310`). **A gate on a write path covers every writer, background maintenance included.**

[Gnosys](../../systems/gnosys/) gates one verb by process role and leaves its effect ungated. `GnosysDB.deleteMemory` calls `assertMemoryDeletionAllowed`, which refuses in any process that marked itself an agent surface before it reads a grant or the override; the MCP server and the sandbox socket mark themselves at load (`src/lib/db.ts:1228-1233`, `src/lib/memoryDeleteGuard.ts:71-76`, `src/index.ts:100`, `src/sandbox/server.ts:672`). Elsewhere a person types the id at a terminal for a one-shot grant. The agent still holds `gnosys_update` with `superseded_by` and `status: archived`, and `maintain` with `autoApply`, each of which takes a memory out of recall as surely as a delete (`src/lib/supersession.ts:10-80`, `src/lib/maintenance.ts:465-475`). **Guard the outcome you are protecting, not the one verb that names it.**

[DeepLaw](../../systems/deeplaw/) puts the gateway in a different process from the read tool. The agent's `knowledge_support` server is annotated read-only and holds no write verb. Writes go through a `knowledge_sink` server started for one grant, whose tool enum is the grant's operation list and whose handler re-checks the grant, an owner-only token file, scope, sensitivity ceiling and rate on every call (`src/deeplaw/knowledge_sink_mcp_server.py:782-783`, `:1334-1341`; `src/deeplaw/knowledge_autonomy.py:2881-2897`). Each write needs an idempotency key and the revision it expects. The gateway checks a grant and not a person: backfill promotion behind it takes `evaluator_type: user` from the request of the grant that proposed the draft (`src/deeplaw/backfill/service.py:391-440`, `:680-692`). Process separation keeps a reading model from writing; it does not make a write reviewed.

[engram (kasimlohar)](../../systems/kasimlohar-engram/) builds the gateway as a command beside the write rather than in front of it. `write-gate` runs five stages against a candidate (ingress flags resolved, source and claim-span hashes matching, a trust tier no higher than the cited sources' receipts, a review JSON naming two different models, no open conflict), quarantines a failure, and on success prints PASS and writes nothing (`src/engram/write_gate.py:212-248`, `:331`). The agent writes the page with its own file tools, and the installed pre-write hook refuses only edits under `_sources/` and `_archive/` (`src/engram/hook.py:172-179`). `merge-queue` reruns four of the stages on the rebased tree before a fast-forward, which catches a skipped gate at integration but cannot rerun the review, since no review artifact is committed (`src/engram/write_gate.py:251-275`, `src/engram/merge_queue.py:122-130`). A gate the writer is asked to call is a checklist; the hook that sees the write is where it binds.

[Hermeneutic](../../systems/hermeneutic/) makes the gateway a signature check with nothing for the caller to choose. `confirm` is the only writer of `active`: it rebuilds a request from the record, the store's absolute path, its revision and its SHA-256, then verifies a detached OpenSSH signature against the allowed-signers file at the store's path plus `.reviewers`, with the verifier, principal and namespace as literals (`src/hermeneutic/lessons.py:531-545`, `:554-573`, `:576-588`). A signature made before any other write fails, which a test pins (`tests/test_lessons.py:462-478`). The gateway covers activation only: `revoke` takes no signature, the status field is outside the content id, and the reviewer list is a file in the directory `learn` writes. **A gate that verifies a key is as strong as the place the key list is kept.**


[Mímir (sandro1123)](../../systems/mimir-memory/) builds a candidate queue with a model in front of it and leaves two doors around it. Agent remembers, corrections and hook captures enter `candidate_facts` as `review_required`, and governance applies deterministic rules and an LLM to route each to `auto_reject`, `provisional` or `human_review` (`mimir_v8/governance.py:225-288`). The review route needs the `review` scope and the right to act as the candidate's owner, which makes the proposing agent an eligible reviewer (`mimir_v8/api.py:1898-1918`). The MCP server registers `mimir_review_candidate` and `mimir_commit_candidate` for agents, and `mimir_write`, which creates an active fact with no candidate (`mimir_v8/mcp.py:103-104`, `:187-201`). Its Hermes plugin offers propose without approve. **A reviewer check that accepts the owner admits the producer.**

[Hippo](../../systems/hippo-memory/) checks who wrote the note even after checking the review grant. On the shared server, a flagged instruction from a member waits in a quarantine scope. `refuseOwnFlagged` bars that member from both approving the note and editing it into an active successor. The owner can decline it. An admin can release it. The distinction matters when the same team members contribute and review.

### Gates on something other than a write

These are analogies rather than instances. Each puts one gate, or one stated
rule, in front of a decision that is not a durable memory write, and each is
worth borrowing for the shape.

[MetaClaw](../../systems/metaclaw/) governs the *policy* rather than the claim.
A candidate retrieval policy is replayed against real past turns and promoted
only if it does not regress on eight measured deltas over at least ten samples,
with an explicit cap on additional zero-retrieval cases. It is the same shape —
one gate, several checks, an auditable decision — applied one level up.

[Atomic Agent](../../systems/atomic-agent/) governs by **stated invariant**: its
schema comments cite numbered cross-phase rules back into a design document
(never auto-execute a procedure; at most one LLM call per consolidator cluster;
keep the vote prompt off the main KV cache). Rules that are cited can be reviewed
as rules; rules that are merely implemented are indistinguishable from accidents.

[MateClaw](../../systems/mateclaw/) gets a chokepoint from framework
conventions rather than a lock: turn lifecycle events flow through a `MemoryLifecycleMediator`
to every registered provider, so the write path is observable in one place. Its
decorators (`MetricsMemoryProvider`, `RetryableMemoryProvider`) add resilience
and instrumentation to every backend without per-plugin code.

[Magic Context](../../systems/magic-context/) enforces the negative form —
**fail-closed**: if persistent storage is unavailable, the plugin refuses to
register rather than running without it.

[Memora](../../systems/memora/) applies the idea to a bulk mutation rather than a
single write: its supersession sweep takes `dry_run: bool = True`, so the pass
that would hide superseded memories reports its proposals by default and mutates
only when explicitly asked. The flag is a parameter of an MCP tool the model
calls, so the default invites a preview without requiring a person. A gateway
concentrates writes so they can be
governed; a dry-run default lets them be *reviewed* first, which is the one
control this pattern otherwise lacks for operations whose blast radius is
unknowable in advance.

[Midas](../../systems/midas/) applies the same idea one step later — a gateway on
*use* rather than on write. `decide_memory_use` crosses a four-value provenance
vocabulary with a four-value intended-use vocabulary: planning may rest on
anything, an answer may not rest on an internal plan, and an external or
destructive action requires `user_confirmation` and nothing else. Two refinements
are worth lifting whole. A `forbidden_action` rule is stamped user-confirmed and
would therefore be valid authorizing evidence, so it is explicitly excluded from
the supporting set — "a prohibition is a gate, not an authorization" — and a live
prohibition in the same evidence set *vetoes* any confirmation beside it, closing
the approve-around attack. Currency is re-checked at the gate rather than trusted
from recall, because, in the code's words, the guard "verifies currency itself
rather than trusting recall to have filtered the stale record".

[Verel](../../systems/verel/) gates promotion rather than writing;
[engram](../../systems/engram/) surfaces conflict candidates for judgment.

### The gateway that is not yours

Every gateway above is inside the memory system it governs. AEGIS, from the
token-cost corpus, puts one *outside*, in front of the agent, and ruflo below
holds the read-side half of the same threat. AEGIS is worth naming although it is
not a memory system and gets no report here.

[AEGIS](https://github.com/Justin0504/Aegis), MIT, examined on 2026-08-09 at
[`82b7501cf3491a105362a10a059e33d0e949d4d3`](https://github.com/Justin0504/Aegis/commit/82b7501cf3491a105362a10a059e33d0e949d4d3),
is an MCP gateway with a pre-execution detector chain, and one of its built-ins is
`memory-poison-detector.ts`. Its threat model is stated exactly as this atlas
would state it: *"an adversary tricks the agent into persisting attacker-
controlled instructions into long-term storage that subsequent sessions retrieve
and treat as authoritative."*

The interesting part is how it finds the write path it is supposed to gate.
Sitting outside every memory system, it cannot know which tool is a memory write,
so it pattern-matches the *tool name* — `^(write|save|store|put|append|persist|remember|memorize)_?(memory|state|context|note|fact|scratchpad)`,
`^(upsert|insert)_?(vector|embedding|document|memory|fact|chunk)`, `^memory_(set|store|write|put|append|add)`,
and two more — then inspects the payload for imperatives, role overrides and known
jailbreak phrasing. It calls itself *"heuristic, not perfect — a determined
adversary can paraphrase"* and pairs itself with a request-side injection
classifier and cross-agent detectors.

That naming convention is the whole trick and the whole weakness. A gateway
outside the system can only recognise a write it can name, so **a memory system
whose write tool is called something else is ungoverned by construction** — and
several in this atlas are. The lesson runs the other way for a builder: if you
want an external policy layer to be able to protect your memory, name your write
tool the boring, guessable thing.

[ruflo](../../systems/ruflo/) is the read-side half of the same idea and the one
that does have a report: `agentdb-retrieval-guard.ts`, off unless an environment variable turns it on, screens chunks *coming out*
of the store before they are assembled into context. Write-side screening catches
the payload as it lands; read-side screening also catches whatever was already in
the store when you turned the guard on. They are not substitutes, and a system
with a governed write gateway of its own has the better version of the first
half — because it knows which writes are writes.

[Engramory](../../systems/engramory/) meets AEGIS's problem from inside the host and turns it into a test. Its dsh plugin gates one property, the size of the memory index, through dsh's tool guard, so it too recognises only the writes it can name: `write`, `edit`, `str_replace`, `insert` and `str_replace_editor`'s write commands (`adapters/dsh/plugin/index.js:62-72`, `:2794-2801`). Its end-to-end harness lists every tool a real dsh release offers and fails the run on any not in `REVIEWED_TOOLS`, or on a reviewed non-writer whose schema has grown both a path and a body argument (`tests/dsh_e2e/run.py:89-115`, `:423-429`). The shell tools sit in that list as documented bypasses, so the test keeps the list current without closing the gap.

[MAMA](../../systems/mama/) has the gate and shows where its policy stops.
Every `decisions` mutation outside migrations and a member's erasure runs inside
`appendJudgmentOnAdapter`, which checks scopes and amendment targets against the
caller's admitted set, strips caller provenance in favour of host-attested
session facts, and writes the row, scope bindings, a `memory_events` row and a
payload-hashed receipt in one transaction; the dispatcher refuses secret-shaped
input on every action declared a recallable write. A guard in front of it checks
the turn for one class of record: replacing or retiring a rule first saved in an
owner-chat turn is refused unless the current turn is one
(`packages/standalone/src/runtime/owner-authority.ts:248-257`). Saving a new
rule is not, so a turn driven by connector content can add one, labelled
`[learned]` when later turns are shown it.

[Pluribus](../../systems/pluribus/) puts its strongest gate on one of four write paths. The deterministic harmful-advice screen that stores safety-negating advice as `quarantined` has one caller, the inline formation behind `record_experience`. `memory_create`, `memory_promote` and `curation_materialize` reach `memory.Service.Create` without it, and under the shipped hive defaults a governing constraint written through `memory_create` lands active at authority 4, above the enforcement binding floor of 3. A screen placed inside the shared `Create` would have covered every path at the same cost.

[Browsentic](../../systems/browsentic/) implements the gateway as a location rather than a status. The producing agent's only write verb stages into `.staging/<uuid>/`; the loader never reads dot-prefixed entries, so an unreviewed map is not merely unused but never opened; and the commit is a rename that only a frame from the paired extension's panel can trigger (`src/daemon/daemon.ts:491-499`). The agent side is closed structurally rather than by prompt: the mapping run's tool gate admits seventeen read actions and no page code (`src/daemon/agent/mapping.ts:21-60`), each agent CLI but Antigravity is spawned with its own file and shell tools denied, and page navigation refuses non-http(s) URLs, so the panel is out of reach. The limit is that the gate is per path: recordings reach the prompt through another door, with no review.

[Shoggoth](../../systems/shoggoth/) is the counterexample to a gateway on one tool only. Its `save_skill` card is a sound review: the agent's turn blocks, the card carries the stored bytes, and only the UI's authenticated answer route resolves it (`shoggoth/pi/shoggoth-skillsmith.js:118-144`). The store it guards is a directory the same agent can write with `write` and `edit`, and skills there are on unless switched off, so the gateway is one door into a room with another (`shoggoth/pi/shoggoth-gate.js:254-271`, `shoggoth/skills.py:178-184`). The gateway holds only when the store's directory is outside the agent's write reach, or when enablement is written by the review path alone.

[JAZ](../../systems/jaz-lang/) shows the same gap with the bypass written down by its authors. `write_jaz_file` is a sound gateway for the agent's own instructions: a diff, a terminal-only answer, a refusal with no terminal (`src/jaz/_console.py:1401-1461`, `:1495-1598`). The store's other door is the agent's own interpreter. The sandbox enforces paths by rebinding `open` and allows every import, and the TODO beside it reads *"writes in ~/.jaz that way or by `os.replace` into it"* (`:1238-1240`), while the gateway's docstring tells the model its code cannot (`:1405`). A gateway in the same process as unrestricted agent code is advisory, and stating so to the model is cheaper than the docstring that says otherwise.

[Senrelay (ContextCore)](../../systems/contextcore/) has the gateway, `reconcile_long_term_memory`, which runs regex admission, a tombstone check and a comparison with active memories that ends in a no-op, a supersession or a pending conflict. Its tool surface shows how a gateway is bypassed by its own callers. MCP `save_memory` sets any authoritative origin an agent claims to none and passes `is_user_correction=False`; `auto_summarize_memory`, on the same surface and into the same function, copies the agent's `origin_authority` and `user_confirmed` through, and a claimed confirmation supersedes a protected decision without a conflict. `edit_memory` calls the update path directly, which checks tombstones and skips admission and contradiction detection. One gateway with per-door trust rules is two policies.

[memory.cpp](../../systems/memory-cpp/) is the divergence this page opens with, inside one engine. `remember` refuses secret-like content and applies reject policies; `remember_candidate` adds the inbox queue and the manual-review policy; `restore_snapshot` and `import_persona` call `persist_memory` directly, pass neither check and write no version row (`crates/memory-core/src/engine.rs:63-164`, `:751-767`, `:865-879`). The write firewall, `screen_write`, sits on no write path at all. The MCP candidate tool its docs call non-mutating queues only below a 0.55 confidence the agent may set and defaults to 0.8, so on the read-only server an agent's writes land `active`.

[Agents Remember](../../systems/agents-remember/) has the gateway's checks without its exclusivity. `knowledge_write` is one writer for cards, records and judgment rows: it validates against the exact code and memory trees, refuses in the same run every row the closeout gate would refuse, writes nothing on a refusal and undoes a partial write, and the validator runs again at every commit route with no argument that skips it. What it does not check is who is writing. It reads no seat binding and accepts any non-blank `authorizationRef`, and the role capsule tells an agent whose admitted writes are all refused to make the write by hand, so "only the Curator writes memory" is an instruction and the commit-time validator is the boundary that holds.

[Dictator for Windows](../../systems/dictator-win/) gates the agent's memory writes on session taint and leaves its background writer outside the gate. `InjectionGuard.check` asks the user before `remember`, `update_memory` or `forget` only once the session has read private data and others' text, and remembers a yes for six hours of that session (`src/dictator/proxy/guard.py:1805-1843`, `:1540-1561`). The daily review reads the same forwarded text and writes past the guard: code applies its JSON operations directly to the store (`src/dictator/memory/store.py:848-942`). The dialog's wording comes from the call's `text` argument for every memory verb, so a `forget` asks *"Let the agent remember this?"* over an empty string (`guard.py:1764-1766`). A gate keyed on the caller's exposure governs one door; the writer that never makes a tool call needs its own bound, which here is a removal budget.

[MemVault](../../systems/dreamor-memvault/) builds the gateway's queue and puts its exit on the producer's surface. `propose_memory_edit` saves the change as a pending row and leaves the target injecting, and the module header names the threat, one compromised agent rewriting a binding MUST (`crates/memvault-core/src/proposal.rs:11-16`). `review_memory` approves it from the same MCP server, behind `authenticate_admin`, which accepts any registered agent presenting its own key (`crates/memvault-mcp/src/server.rs:2023`, `crates/memvault-core/src/router.rs:723-744`); the shipped review skill tells the agent to approve. A gateway whose approve verb authenticates the producer's credential is a queue, and the fix is a different door, not a stronger key.

[Mnemosyne Hermes](../../systems/mnemosyne-hermes/) inherits the same shape from its upstream provider and says so to the model. With `memory.write_approval` on, `mnemosyne_remember` and `mnemosyne_batch` stage a JSON file under `pending/memory/` and answer *"Write staged for approval. Use mnemosyne_apply_pending to commit."*; `mnemosyne_apply_pending` is a registered tool whose docstring says it bypasses the gate (`hermes_memory_provider/__init__.py:4515-4532`, `:5557-5562`). The local patch on it, an exclusive `.applying` claim so two applies cannot commit one record twice, hardens the exit without moving it. Under the default four tools nothing in the tree drains the queue.

[Lemory](../../systems/lemory/) has a gateway the agent cannot open and several it can walk around. With `memory_approval` on, `save_memory` writes the note with `lemory: false` and `lemory_pending: true`, the indexer and every read verb refuse it, and only the CLI, the console or an HTTP route approves it; no MCP tool does (`src/lemory/ingestion/memory.py:223-229`, `:471-490`). `remember`, `reflect` and the session hook route through it. `append_note` to a new path, `capture` and a belief re-remembered under its title do not, and each indexes at once from the same tool surface (`src/lemory/ingestion/memory.py:291-298`, `src/lemory/brain/inbox.py:220-236`, `src/lemory/ingestion/fragments.py:117-122`). The mode is off by default (`src/lemory/config.py:365-372`). A gateway covers the store only when every agent write verb passes through it.

[Daemonkey](../../systems/daemonkey-agent/) shows a gateway whose fence was written against file names. `update_owner_note` reroutes dated text, caps entry length, enforces per-cell token budgets, appends a changelog row and reindexes (`agent_tools/update_bro_note.py:743-994`). `notebook_guard` refuses file tools and scripts that write the profile, and its docstring names the second entry point it was built to close (`workers/notebook_guard.py:1-21`). Its pattern lists `soul/OWNER-NOTEBOOK.md` and three other single files (`:30-34`). Since 30 September 2026 the profile is one file per cell under `soul/notebook/`, which the pattern does not match, and the guard's test checks only the old names (`tests/test_notebook_guard.py:18-30`). Both file tools rate `soul/` as `CONFIRM`, which the default policy approves without a question (`agent_tools/write_file.py:112-133`, `daemon_api.py:1752`). A gateway fenced by path needs the fence on the directory, and a test that writes a new file into it.

[Lumina](../../systems/lumina/) puts the gate inside the writers instead of in front of them. `_store_in_conn` and `_store_hall_in_conn` take no admission argument and refuse any layer below 2 before writing a row, so no caller can ask for a privileged layer; only `_insert_closet_row` and `_insert_hall_row` accept a `PrivilegedAdmission`, an object a module-private token constructs and a weak set registers (`tools/palace.py:294-424`). Its own docstring states the limit: the capability closes the tool and argument path, *"not hostile in-process Python or direct database access"* (`core/palace_promotion.py:32-34`), and the agent holds `run_command`. A gateway inside the writer closes every caller in the process and none outside it.

[kgg](../../systems/knowledge-graph-governance/) is a gateway that sits in front of someone else's store and ships one of its own. Every item in a writer's YAML file is graded by fourteen deterministic checks; held items wait in a proposal file whose approvals count only under the same file content hash and schema fingerprint, and an apply writes in one transaction before one hash-chained audit entry (`kgg/engine.py:156-217`, `kgg/proposals.py:127-150`). Its override is the part to avoid: the changed-belief hold lifts on `supersede: true`, a key in the item the producer wrote, and `--approve-all` on the writing command lifts the others with nothing in the audit entry (`kgg/checks.py:399-407`, `:587`, `kgg/engine.py:203-210`).

[Tapper](../../systems/tapper/) builds its gateway as a cap on the agent's surface and leaves a second surface uncapped by design. MCP calls carry the session's pinned flight, which is checked against the keg before it opens and sent to the hub as a header (`pkg/tapper/tap.go:240-249`, `pkg/keg/keg_remote.go:214-218`). CLI commands set `BypassFlightRestrictions` on every call, and tests pin a read outside the cover and a write above a viewer cap (`pkg/cli/keg_target_flags.go:24-27`, `pkg/cli/cmd_root_flags_test.go:75-96`). The fence is `tapper-guard`, a PreToolUse hook that parses shell strings, calls itself *"not a shell security boundary"*, and has tests recording its gaps (`pkg/cli/cmd_hook.go:111-112`, `pkg/cli/cmd_hook_test.go:66-67`). When two doors share one credential, cap the credential, not the door.

[Piia Engram](../../systems/piia-engram/) caps the door by origin rather than by tool list. `_locked_engram_call` wraps every store call from an MCP tool in a context variable set to `mcp` (`src/piia_engram/mcp_server.py:71-86`, `src/piia_engram/write_provenance.py:91-102`), and promote, approve, reject, confirm and tier edits of a staged row refuse under it with `local_review_only` (`src/piia_engram/review_boundary.py:21-66`, `src/piia_engram/reports_review.py:573-574`). A test drives approve, reject and archive through the real MCP tools and asserts an unchanged store digest (`tests/test_mcp_review_local_only.py:87-100`). The gate in front of it is weaker: outside strict mode a substring classifier decides what is staged, and the rest is written `verified` (`src/piia_engram/core.py:1335-1399`).

[Nyx](../../systems/nyx/) sends every write through one allocator and lets the caller name the actor. `memid.allocate` inserts the hub row, binds provenance and appends the journal line under one lock, and every derived store reads the signal it bound (`nexsandglass/core/memid.py:570-690`, `nexsandglass/core/provenance.py:189-209`). The actor is the `sender` string. The Hermes provider sets it from the turn author; the MCP `memory_observe` takes it as an argument whose schema lists `user`, and `sandglass_import` reads it from each line of the file it imports (`nexsandglass/interfaces/sandglass_mcp.py:222-226`, `:361-363`, `nexsandglass/features/sandglass_vault.py:736-740`). Either way the gateway binds an owner statement the owner never made, and every check after it trusts the binding.

[MCP Engram Memory](../../systems/mcp-engram-memory/) wraps every MCP call in a gateway that audits and, in the shipped server, cannot refuse. `ConstitutionMcpFilter` denies an unmapped tool name, then builds each envelope with no inputs, no target and a payload digest it computes itself (`src/McpEngramMemory/ConstitutionMcpFilter.cs:144-179`, `:214-234`). The one registered rule checks that digest and cross-tenant references (`src/McpEngramMemory.Core/Services/Constitution/AuditEnvelopeConstitutionRule.cs:26-39`), and the root constraints allow every operation kind. The refusals happen in `NamespaceAccess`, outside the gateway. A gateway is only as strong as the facts its envelope carries; one that sees no target cannot decide anything about one.

[Cortex (MOCA)](../../systems/cortex-app/) builds one door for every mutation and lets the caller say who it is. `WriteGateway` owns the schema, and every evidence and belief write checks quotes, tombstones and scope policy before a row lands (`packages/core/src/gateway.ts:1-5`, `packages/core/src/engine.ts:5983-6230`). The check that stops an agent claiming human authority keys on the signer's kind (`engine.ts:5994-5999`). The daemon signs every MCP call with an identity whose kind defaults to `human` (`packages/cli/src/identity.ts:184`, `packages/cli/src/commands.ts:3574`), and the record route passes a caller's `integrity` and `assertedBy` through (`packages/cli/src/server.ts:970-979`). A gateway is only as strict as the identity it is handed.

[Graphiti Local](../../systems/graphiti-local/) puts the gateway in front of an LLM writer, so it governs the input and not the mutation. The agent's MCP surface has no write verb, a proposal passes deterministic gates, and `kg-workspace approve` binds the approval to a SHA-256 of the proposal's content before a drain lands it (`src/kg_mcp/workspace.py:230-298`, `:493-520`). The drain then hands the approved sentence to graphiti-core's extraction, which may end existing facts the reviewer never saw, and the dry run shows only the episode body (`workspace.py:478-490`). The project's published run records a small model ending an unrelated fact that way (`docs/local-demo-results.md:109-111`). `kg-ingest --apply` reaches the same writer with no gateway at all.

[Agora KB](../../systems/agora-kb/) puts the model inside the gateway rather than in front of it. Every capture is an immutable inbox event, and only the curator writes the wiki: a model's plan in six ops is graded by `validate_plan`'s ten checks, `apply_plan` performs every write, and the run fails if the final diff touches a path `is_allowlisted_path` refuses (`src/agora_kb/curator/plan.py:323`, `src/agora_kb/curator/apply.py:1203`, `src/agora_kb/curator/worker.py:2035`). One commit publishes by compare-and-swap (`src/agora_kb/curator/worker.py:1285`). The gate bounds what the model may write, not whether it is right: no op deletes or deprecates, so a wrong merge stays.

[Trellis](../../systems/trellis-ai/) builds the gateway once and varies what each door may ask it to do. Every surface sends a `Command` to `MutationExecutor`, which validates, applies a policy gate, checks idempotency, runs the handler and appends an audit event (`src/trellis/mutate/executor.py:350`, `:858-900`). The generic doors, MCP `execute_mutation` and REST `POST /commands/batch`, get the curate handler set; correction resolve, settings, classify rules and API keys each get a separate executor, so a generic call for them fails with no handler registered rather than passing a check (`src/trellis/mutate/__init__.py:56-231`, `src/trellis/mutate/handlers/factories.py:167-181`). Over authenticated HTTP the actor is the key id and a claimed `actor` is kept beside it as a claim (`src/trellis/mcp/tools/mutation.py:255-260`); over stdio every scope is granted. The gap is a second door to the same outcome: `save_memory(supersedes=...)` stamps the document a pending correction targets. **A gateway that separates verbs must also separate the outcomes those verbs share.**

[Memwyre](../../systems/memwyre/) puts its gate in front of the indexer, and gives the producer three ways through it. With `auto_approve` off, an external capture is written `pending` and never chunked or embedded, so no vector read can serve it until approval queues ingestion (`backend/app/services/memory_service.py:57-71`, `:136-148`). The MCP server that registers `save_memory` also registers `approve_memory` (`backend/mcp_server.py:357-413`); `save_memory` takes a `source` argument, and `user` or a `manual` tag skips the queue; and REST accepts the same API key without reading its scopes (`backend/app/api/deps.py:31-53`). The SessionStart route reads rows of any status, so a pending capture reaches the next session anyway (`backend/app/routers/plugin.py:41-45`). A gate on the indexer covers the readers that go through the index, and nothing else.

[THOR](../../systems/thor-memory-bible-for-ai/) refuses at the gateway what the read path could never serve. `remember` and `revise` run a shape gate, a near-duplicate check against live items, a capacity check that refuses a binding which can never win one of four slots, and a trial that decides whether the item's check refuses a bad form, before `append_created_unless_live` or `append_mutate_checked` writes (`thor2/mcp/src/tools_declare.rs:6-40`, `thor2/model/src/store/declare.rs:174`, `:228`, `thor2/CONTRACT.md` R1). A stale parent comes back as a typed `MutateConflict` carrying the current heads. The one owner gate on the agent's surface is a new pin, which needs a quote the prompt hook witnessed (`thor2/mcp/src/pins.rs:59-70`); a pin that stands passes at the first branch (`pins.rs:51-53`), so its text is revised without the owner.


[legends-empire](../../systems/legends-empire/) makes the gateway a transaction engine and the operation type its authority boundary. Every product write is a bundle of creates and replaces, each pinned to the target's expected prior hash; `save`, `markdown` and `generic` may touch only `wiki/`, `capture` may only create content-addressed `.raw/captured/` files, and journals and indexes are reserved from every bundle (`claude_empire/transaction.py:80-114`, `:3363-3491`). `apply_bundle` re-checks every hash under a vault lock, journals and backs up before the first write, and rolls back on failure (`claude_empire/transaction.py:4915-5276`). The gap is who approves: `inspect` prints the approval hash to the caller that later passes it to `apply` (`claude_empire/cli.py:79-110`). **A plan digest binds an approval to bytes; it does not say who approved them.**

## Tests to require

- Exercise every adapter against the same invariant suite.
- Race two conflicting writes and verify one coherent outcome.
- Prove model-originated writes cannot acquire human authority.
- Roll back the entire correction if replacement creation fails.
- Verify tombstone and scope checks cannot be bypassed.
- Confirm audit events and evidence commit atomically with the claim.

## Related patterns

- [Rejected-value tombstone](../rejected-value-tombstone/)
- [Trust-state machine](../trust-state-machine/)
- [Append-only memory audit](../append-only-memory-audit/)
