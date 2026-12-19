---
title: "Agent Memory (agent-memory-lab)"
eyebrow: "A Python library where a typed fact is published only when an authorised source quotes it, and a contradiction makes the slot unknown"
description: "A Python memory library with a zero-dependency SQLite core that publishes typed facts only from authorised quoted sources and answers unknown on conflict."
root: ../..
page_kind: system
source_name: "agent-memory-lab/agent-memory"
source_url: https://github.com/agent-memory-lab/agent-memory
archive_name: "agent-memory-lab--agent-memory"
revision: 87154e98511c06a38b223b85f53365e6633f0983
revision_url: https://github.com/agent-memory-lab/agent-memory/commit/87154e98511c06a38b223b85f53365e6633f0983
analyzed_at: 2026-12-19
licence: "Apache-2.0 in LICENSE and in an identical LICENSE in each of the six packages, agreeing with all seven pyproject.toml files; the text is reflowed and ends in a filled notice, which GitHub labels NOASSERTION; no rider"
size: "81,007 lines of Python in 270 files under src/agent_memory, 14,760 in 67 files across six packages, 11,610 in 51 experiment files and 25 PostgreSQL migrations; 158 Markdown documents under docs"
activity: "291 commits from 6 September to 11 December 2026, 289 by cccll and 2 by chenlianggood8520-sketch; version 0.1.2, tagged v0.1.2 at 53fc18c on 31 October 2026, 49 commits before the pin"
tests: "2,902 test functions in 364 files under tests and packages/*/tests; ci.yml runs them on pushes to main and pull requests across Ubuntu, macOS and Windows, with a postgres-live job against a pgvector PostgreSQL 17 service"
capabilities: "trust_state, bitemporal, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "typed atom admission records on every current-state and retrieval read | src/agent_memory/consolidation/admission_runtime.py:516-532 | each admission record carries an action of ACCEPT, PENDING_VERIFICATION, CONTESTED, REJECT or L0_ONLY; project_records publishes only ACCEPT rows and returns no value for a slot holding an in-force CONTESTED row; the candidate's source event is withheld from event search | tests/test_atom_admission.py:164-191, :245-261"
  bitemporal: "admission record versions for atoms, claim_versions for legacy claims | src/agent_memory/retrieval/atom_state.py:55-85 | an atom's valid_from and valid_to live in its payload while each saved version carries recorded_at; select_record_snapshots picks the newest version recorded by known_at and project_records evaluates validity at valid_at; claim_versions keeps system_from and system_to beside valid_from and valid_to | tests/test_atom_admission.py:194-228"
  scope_enforced: "events, claims, artifacts and admission records on every native read | src/agent_memory/sqlite.py:3520-3531 | MemoryScope carries tenant, namespace, user, agent, workspace and session; _visible_scope_clause and _admission_scope_clause require tenant and namespace equality and each narrower key to match or be NULL; the MCP server takes the scope from a static or HMAC-verified identity, never from tool arguments | tests/test_native_query_anchors.py:155-190"
  negative_eval: "native lexical search over events | tests/test_native_query_anchors.py:155-190 | a query whose anchor word appears only in another user's event and in an erased event must return exactly the one visible event, after the fallback search | same; tests/test_atom_admission.py:245-261"
stack_storage: "sqlite, postgres"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "An immutable source event; a typed single-state atom candidate with subject, predicate, value, quote, interval and change kind; a legacy key-value claim; blocks, episodes and procedures as artifacts"
  storage: "One SQLite file by default with events, claims, claim_versions, admission_records, admission_versions, tombstone, retention and purge-journal tables; an optional PostgreSQL provider with 25 migrations and an optional pgvector sidecar"
  retrieval: "Scoped BM25 over a term index of events, artifacts and claim versions, query anchors with one full-query fallback, reciprocal rank fusion, admitted atoms matched in memory, a token-budgeted bundle re-authorised in a fresh snapshot before delivery"
  write: "Host-supplied claims in event metadata, active at once; typed atoms through AdmissionEngine.admit against a registered predicate and an authenticated SourceAuthority; an optional model generator and reviewer that propose atoms"
  update_delete: "A new atom value replaces only with its own start time and contests otherwise; resolve and retract are host calls with a verification event; forget archives or erases by source, tombstones the event id, journals the deletion and drops admission versions"
  scoping: "Tenant, namespace, user, agent, workspace and session on every row; reads include broader rows whose narrower keys are NULL; MCP scope comes from the process configuration or HMAC-signed gateway headers"
  integration: "Python facade, a Python SDK with a durable outbox, an MCP server over stdio and Streamable HTTP with fifteen core tools and optional additions, a LangGraph lifecycle adapter, and an evolution package for procedure candidates"
  background: "Optional consolidation outbox, SQLite worker queue, domain-verification worker, refresh scheduler for derived pages and views, and index repair; none runs unless the host starts it"
  trust: "Five admission actions, of which only ACCEPT publishes; a contested slot answers unknown; source quotes must occur in the saved event; a verification needs its own event and authority; legacy claims carry no admission state"
  strengths: "A typed admission engine that refuses to guess, both clocks on atoms and legacy claims, deletion that survives a backup restore through a pinned journal, a final delivery re-check, and a large test suite run on two backends"
  risks: "Two memory paths with different trust, the ungoverned one being the simple one; no person-facing review surface; forgetting deletes the version history of every record in the affected slot; tombstones are keyed on sources, not values"
---

## 1. Executive Summary

Agent Memory, from the `agent-memory-lab` organisation, is a Python 3.13
library that a host embeds to give an agent durable, scoped memory. The core has
no third-party runtime dependency and stores everything in one SQLite file.
Optional packages add PostgreSQL, an MCP server, an SDK, LangGraph and a
procedure-evolution gate. No language model runs on the default write path.

The notable mechanism is typed atom admission. A candidate fact names a
registered predicate, a subject and a quote, and it is published only when the
quote occurs in the saved event and a host-supplied `SourceAuthority` covers the
subject and predicate (`src/agent_memory/consolidation/admission.py:97-149`).
Everything else waits as `PENDING_VERIFICATION`. Two overlapping values for the
same slot become `CONTESTED`, and the slot then returns no value at all rather
than either one (`src/agent_memory/consolidation/admission_runtime.py:516-532`,
`src/agent_memory/retrieval/atom_state.py:123-135`). Both clocks are kept.

The weakness is that this engine sits beside a second, simpler memory path. A
claim in an event's metadata becomes an active claim at once under the default
policy, with no admission state, and that is the path the quickstart uses
(`src/agent_memory/kernel.py:442-511`, `src/agent_memory/providers.py:427-432`).
Resolving a pending atom is a host API call with no person in it.

Four marks: `trust_state`, `bitemporal`, `scope_enforced` and `negative_eval`.
Withheld: `tombstone`, `audit_log` and `human_review`, each with its near-miss
in [section 9](#9-reliability-safety-and-trust).

The repository cites no paper of its own; one design document cites Mem0,
LongMemEval and RAPTOR as references (`docs/AGENT_MEMORY_ARCHITECTURE_PLAN.md:324`).

**Licence.** Apache-2.0, in `LICENSE` at the root and in byte-identical
`LICENSE` files in each of the six packages under `packages/`, agreeing with
`license = { text = "Apache-2.0" }` in all seven `pyproject.toml` files. The
text is the Apache 2.0 terms reflowed to 79 columns, ending with a filled
*"Copyright 2026 Agent Memory OSS contributors"* notice where the appendix
would be, which is why GitHub reports it as unmatched. No rider and no clause on
analysis or training. `CONTRIBUTING.md` adds no contributor agreement. The
bundled LongMemEval code licence and dataset card are MIT
(`experiments/public_longmemeval/licenses/LONGMEMEVAL_CODE_LICENSE`).

## 2. Mental Model

There are two kinds of memory with two different theories of belief, and a
reader has to keep them apart.

**Legacy claims are believed when written.** An event carries a `claims` list in
its metadata; `MetadataClaimExtractor` parses it, `TrustedMemoryPolicy` accepts
any claim with confidence at least 0.5 and non-empty text, and `_apply_claim`
writes it as `ClaimStatus.ACTIVE` (`src/agent_memory/providers.py:104-143`,
`:427-432`, `src/agent_memory/kernel.py:486`). A second claim for the same key
and scope supersedes the first with a version bump and a `state_deltas` row; an
identical value only adds a source (`src/agent_memory/kernel.py:452-466`,
`:495-511`). The `candidate` and `rejected` values of `ClaimStatus` exist in
the enum and are not set on this path (`src/agent_memory/domain.py:35-40`).

**Typed atoms are believed only when admitted.** An `AtomDraft` is one
single-state fact: subject, predicate, a JSON scalar value, a quote, a kind, a
modality, an optional validity interval and a change kind of `replace`,
`temporary_override` or `correct` (`src/agent_memory/domain.py:827-879`). The
host calls `admit` with a `SourceAuthority` it authenticated and an
`AdmissionPolicy` listing the predicates it registered. The policy returns one of
three actions: `ACCEPT`, `PENDING_VERIFICATION` with reasons such as
`source_quote_not_found` or `self_report_not_allowed`, or `L0_ONLY` for a
non-asserted modality or an unsupported kind
(`src/agent_memory/consolidation/admission.py:97-149`). The module docstring
says a matching quote *"does not establish semantic entailment or truth"*
(`:3-4`).

**A conflict is unknown, not a ranking problem.** An accepted candidate is then
reconciled against its slot, keyed on scope, subject and predicate and
independent of value (`src/agent_memory/consolidation/admission.py:61-68`). A
different value whose interval overlaps an accepted or contested one becomes
`CONTESTED`, unless the new draft states its own start time and that start
differs (`src/agent_memory/consolidation/admission_runtime.py:516-532`). So "I
moved to Shanghai" with an explicit date replaces, and the same sentence dated
only by when it was heard contests. A correction must name an accepted target,
and two corrections of one target in a batch both wait (`:476-494`).

The read projection publishes only `ACCEPT` rows. Any `CONTESTED` row in force
at the read time blocks the slot, and an expired replacement yields no value
rather than reviving the one it replaced
(`src/agent_memory/retrieval/atom_state.py:113-150`). `resolve` moves a pending
or contested candidate to `ACCEPT` or `REJECT` with a new verification event and
authority, under a version check. Accepting a contested value needs evidence for
its exact interval, and the losing peers with identical coverage become `REJECT`
or `L0_ONLY` (`src/agent_memory/consolidation/admission_runtime.py:581-748`).
`retract` closes an accepted interval with its own evidence
(`src/agent_memory/consolidation/retraction.py:14-103`). Forgetting a source
withdraws every record that depended on it.

```mermaid
%% caption: An atom is admitted only on a found quote, a registered predicate and an authorised subject; overlap leaves the slot contested, the host resolves pending and contested atoms, and a legacy metadata claim is active at once
flowchart TD
    E["Saved source event<br/>with host authority"] --> P{"AdmissionPolicy:<br/>quote found, predicate<br/>registered, subject<br/>authorised?"}
    P -- "no" --> PV["PENDING_VERIFICATION<br/>reasons recorded"]
    P -- "not asserted" --> L0["L0_ONLY<br/>kept as source only"]
    P -- "yes" --> R{"Overlapping other<br/>value in the slot,<br/>no own start time?"}
    R -- "yes" --> C["CONTESTED<br/>slot answers unknown"]
    R -- "no" --> A["ACCEPT<br/>published as a claim"]
    PV --> V{"resolve: host sends<br/>verification event,<br/>authority, version"}
    C --> V
    V -- "accept" --> A
    V -- "reject" --> RJ["REJECT"]
    A --> T["retract: valid_to<br/>set by new evidence"]
    A --> F["forget source:<br/>record erased,<br/>versions deleted,<br/>event id tombstoned"]
    LC["Legacy metadata claim"] --> LA["ACTIVE at once<br/>no admission state"]
```

## 3. Architecture

The core package, `agent_memory`, is a library. `AgentMemory.local` builds a
`MemoryKernel` over `SQLiteMemoryRepository` with the metadata extractor, the
trusting policy and a reciprocal-rank-fusion reranker
(`src/agent_memory/runtime.py:113-158`, `src/agent_memory/composition.py:27-72`).
`MemoryKernel` owns ingestion, admission, retrieval, proposals, blocks, feedback
records and forgetting (`src/agent_memory/kernel.py:115-1450`).
`src/agent_memory/sqlite.py` is the largest module at 3,579 lines and creates the
core tables (`src/agent_memory/sqlite.py:1372-1580`). Further tables come from the operations modules it
composes, such as the retention ledger and the purge journal
(`src/agent_memory/operations/sqlite_retention.py:8-38`,
`src/agent_memory/operations/sqlite_purge.py:7-42`).

Six optional packages sit under `packages/`: `agent-memory-postgres` with its
migrations and an opt-in pgvector index, `agent-memory-mcp`,
`agent-memory-sdk` with a remote client and a durable host outbox,
`agent-memory-langgraph`, `agent-memory-evolution` for procedure candidates and
promotion gates, and `agent-memory-local-models` for local Transformer
renderers. Above the L1 facts the core also builds derived layers under
`src/agent_memory/derived/`: Observations, versioned scenario pages, project
questions and a persona layer. Those were read at their headers only.

### Deployment and ergonomics

Nothing has to run besides the host process. The default store is one SQLite
file, no API key is needed to store or recall, and no embedding model is
required, because retrieval is lexical by default. PostgreSQL is a separate
provider package, and pgvector is used only by a host that constructs
`PgVectorIndex` and `PgVectorBlockMemory`
(`packages/postgres/src/agent_memory_postgres/vector.py:16`,
`packages/postgres/src/agent_memory_postgres/semantic.py:11`). The README's
install path is an editable `pip install -e .` into a Python 3.13 virtual
environment, and a container image packages the MCP server. The store is SQL with
JSON payloads and readable by hand. The admission records, versions, barriers
and indexes interlock closely enough that hand repair is not a realistic plan,
and the tree ships a doctor and repair-plan generator instead
(`src/agent_memory/operations/doctor.py`).

## 4. Essential Implementation Paths

**Legacy write.** `AgentMemory.remember` bounds content, claim count and
metadata size and calls `ingest_event` (`src/agent_memory/runtime.py:204-236`).
`ingest_event` refuses atom event types, returns the stored result for a known
idempotency key, extracts, filters through the policy and writes the event,
claims and state deltas in one unit of work (`src/agent_memory/kernel.py:345-425`).

**Atom write.** `AdmissionEngine.admit` deep-copies its inputs, fingerprints the
content, drafts, authority, policy and actor for idempotency, locks every
affected scope and appends the event
(`src/agent_memory/consolidation/admission_runtime.py:159-293`). It evaluates
each draft and keeps a model reinterpretation of a held source pending
(`:310-322`). It reconciles the whole batch before any claim is published
(`:375-378`), publishes accepted rows as `atom-claim:` claims (`:535-574`) and
saves each record at version 1 (`:405-407`).

**Model extraction.** `AgentMemory.extract_atoms` hands an event to an
`AtomExtractionPipeline` whose generator proposes and whose reviewer judges
fidelity. The review is folded into the policy through `_ReviewedPolicy`, and a
generated candidate may not set a correction or its own scope
(`src/agent_memory/runtime.py:304-325`,
`src/agent_memory/consolidation/atom_extraction.py:49-56`, `:130-146`).

**Read.** `MemoryKernel._retrieve` projects atoms at both clocks, reads legacy
claims, runs the repository search, removes atom source events and atom claims
from the candidates, packs within the token budget and ends in
`_finalize_retrieval`, which re-authorises the bundle in a new snapshot
(`src/agent_memory/kernel.py:836-995`, `:603-615`).

**Review.** `resolve` and `retract` are reached through `AgentMemory.resolve_atom`
and `retract_atom`, and through `admission_publisher`, which the domain
verification worker uses to resolve from a tool's finding
(`src/agent_memory/runtime.py:357-392`,
`src/agent_memory/operations/domain_verification.py:590-606`).

**Forget.** `forget` runs `_forget_on_connection`, which scrubs derived tables,
writes the deletion journal, withdraws dependent admission records and then
archives or erases events, claims and artifacts
(`src/agent_memory/sqlite.py:2621-2623`, `:2980-3080`).

**MCP.** `MCPMemoryTools.list_tools` declares the tool surface and
`_call_tool` dispatches it with the identity-derived `MCPRequestContext`
(`src/agent_memory/mcp.py:101-106`, `:127-423`, `:564-877`).

**Tests.** `tests/test_atom_admission.py` exercises admission, conflict,
resolution, deletion and lock order against SQLite and, with a DSN, PostgreSQL.

## 5. Memory Data Model

`MemoryScope` has `tenant_id`, `namespace` and four optional keys, `user_id`,
`agent_id`, `workspace_id` and `session_id`; `project` narrows it to a level,
and `partition_key` is the SHA-256 of its canonical JSON
(`src/agent_memory/domain.py:107-147`). Every core table stores the scope
columns and the partition key.

`events` is the source record, with content, metadata, `occurred_at`,
`ingested_at`, idempotency key, actor, sensitivity, retention class, content hash
and `archived_at` (`src/agent_memory/sqlite.py:1377-1399`). `claims` holds
legacy claims with `valid_from`, `valid_to`, `version`, `supersedes` and
`superseded_by` (`:1412-1435`), and `claim_versions` adds `system_from` and
`system_to` per revision (`src/agent_memory/retrieval/temporal_history.py:145-151`).

`admission_records` holds one row per atom candidate with a JSON payload and a
version, and `admission_versions` holds every saved version of it
(`src/agent_memory/sqlite.py:1446-1468`). The payload carries the draft, the
authority, the action and reasons, and a `decisions` list with the policy
version and configuration at each decision. It also carries the evidence entries
with their quotes, the source event ids and the published claim
(`src/agent_memory/consolidation/admission_runtime.py:322-340`, `:454-463`).

Two tombstone tables exist and both are keyed on identity.
`admission_tombstones` stores a forgotten event id and idempotency key
(`src/agent_memory/sqlite.py:1469-1479`). `memory_tombstones` stores erased
event, claim and artifact ids (`:1520-1529`). The purge journal
`retention_purges` stores a cursor, a source event id, an epoch and the mode
(`src/agent_memory/operations/sqlite_purge.py:11-16`). Blocks, episodes and
procedures share `artifacts` with a kind and status
(`src/agent_memory/sqlite.py:1500-1518`).

## 6. Retrieval Mechanics

Retrieval is application-driven: the host or the agent's tool asks, and the
kernel returns a `MemoryBundle` of current state, relevant memories, episodes,
procedures and citations. Defaults are eight items and 1,200 tokens
(`src/agent_memory/runtime.py:60-66`).

The lexical index stores terms and exact spans for `events`, `artifacts` and
`claim_versions` and ranks with a scoped BM25
(`src/agent_memory/retrieval/sqlite_lexical_index.py:1-27`, `:473`). Query
content anchors are required first. When every branch misses, the search runs
once more on the full query, and the test for that fallback also checks that
cross-scope and erased events stay out of it
(`src/agent_memory/sqlite.py:2292-2316`, `tests/test_native_query_anchors.py:155-190`).
The default reranker is reciprocal rank fusion across branches. An
`EmbeddingReranker` reranks only the supplied candidates when the host passes an
embedding provider (`src/agent_memory/providers.py:435-473`, `:475-484`,
`src/agent_memory/composition.py:46-55`).

Admitted atoms do not come from the index. They are projected from the admission
snapshot and matched against the query in memory
(`src/agent_memory/kernel.py:866-899`). The source event of any atom candidate,
accepted or pending, is removed from the search candidates, so a pending fact's
text cannot reach the bundle through raw event search
(`src/agent_memory/kernel.py:603-615`, `src/agent_memory/sqlite.py:2085-2105`).

The last step is `guard_delivery`, which re-reads claims, atoms, protected
sources and live events in a fresh SQLite snapshot and drops anything erased or
changed since ranking (`src/agent_memory/retrieval/sqlite_delivery_guard.py:22-60`).
The kernel calls it after every other await, with a comment that reranking and
trace persistence *"can yield to a completed erase"*
(`src/agent_memory/kernel.py:991-995`).

## 7. Write Mechanics

Writes are explicit. Legacy claims arrive in event metadata from host code or a
tool call; atoms arrive through `admit`, `extract_atoms` or a contribution
operation; blocks are written with an expected version. Nothing extracts from
plain text unless the host configures a generator.

Deduplication is by idempotency key on both paths. The atom path raises when a
key is reused with different input
(`src/agent_memory/consolidation/admission_runtime.py:280-281`); the legacy path
returns the first result and raises only on a changed lifecycle hash
(`src/agent_memory/kernel.py:350-357`, `:428-440`). Legacy claims supersede in
place with history in `claim_versions`; atoms append versions in
`admission_versions`.

Forget has two modes. `archive` sets `archived_at`, and `erase` deletes rows and
writes `memory_tombstones` (`src/agent_memory/sqlite.py:3170`, `:3063-3074`, `:2889-2899`).
Both modes write `admission_tombstones` for the targeted events, so a replay of
the same event id or idempotency key raises
(`src/agent_memory/sqlite.py:2639-2642`, `:237-249`, `:403-411`). Both modes
withdraw every admission record that cited a forgotten source or published a
forgotten claim, and every record in a slot so touched. Each payload is replaced
by terminal identity metadata and its versions are deleted, so an older value
cannot resurface once its successor is forgotten
(`src/agent_memory/sqlite.py:2728-2763`).

An agent-generated fact is a legacy claim if it arrives in metadata, and an atom
candidate if a model generator proposes it. A model reinterpretation of a
source that an omission audit held cannot shed the hold by changing its quote,
value or dates (`src/agent_memory/consolidation/admission_runtime.py:310-322`).

### Operational cost

The default write is synchronous and model-free: one SQLite transaction for the
event, claims and deltas, retrievable on commit. `extract_atoms` makes its
generator and reviewer calls outside the transaction and commits the result
with the event (`src/agent_memory/consolidation/atom_extraction.py:1-6`), so the
agent blocks on model calls only when the host chose that path. The optional
consolidation outbox drains one intent per ingest when a scheduler is configured
(`src/agent_memory/kernel.py:273-299`). No pass rewrites the whole store.
Injection is bounded by the bundle budget, and its place in the prompt is the
host's choice.

## 8. Agent Integration

The MCP server takes its identity from a `StaticIdentityResolver` built from
command-line flags for stdio, or from a `GatewayHeaderIdentityResolver` that
verifies an HMAC over the `x-agent-memory-*` headers within a 60-second skew
(`packages/mcp-server/src/agent_memory_mcp/identity.py:39-108`,
`packages/mcp-server/src/agent_memory_mcp/cli.py:47-62`). Scope is never a
tool argument, and the wrapper rejects unknown arguments
(`packages/mcp-server/src/agent_memory_mcp/server.py:71-75`).

The core surface is fifteen tools: ingest, retrieve, get state, block read,
write, search and forget, propose, forget, four feedback recorders, feedback
status and capabilities (`src/agent_memory/mcp.py:127-338`). Doctor, repair
plan, deletion audit, ontology reads, derived reads and project questions are
added when the host passes those services (`:341-404`). `erase` mode on either
forget tool needs `can_erase` in the context (`:676-678`, `:718-720`).

The atom path is not on the MCP surface: no tool admits, extracts, resolves or
retracts an atom (searched in the appendix). A host that wants governed memory
calls the Python API itself. The SDK and the LangGraph adapter were read at their
module headers only.

## 9. Reliability, Safety, and Trust

`SECURITY.md` asks for private reports of tenant-isolation, authorisation,
deletion, prompt-injection, credential and data-exposure issues. It states that
model-generated arguments are untrusted and that tenant and scope must come from
the host or an authenticated gateway. The marks are read against that model.

**`trust_state`: awarded.** The admission action is a stored, discrete field
with five values, and two of them, `PENDING_VERIFICATION` and `CONTESTED`, keep
a candidate out of every read
(`src/agent_memory/consolidation/admission_runtime.py:48`,
`src/agent_memory/retrieval/atom_state.py:113-135`). The writer is the host's
policy, not a confidence score.
`test_same_batch_conflicts_preserve_both_candidates_and_can_be_resolved`
asserts an empty state with one conflict, then the chosen value after
resolution, then `REJECT` on the loser (`tests/test_atom_admission.py:164-191`).
The mark covers atoms; legacy claims carry no such state.

**`bitemporal`: awarded.** Atom validity is in the payload and record time is on
each version. `select_record_snapshots` chooses by `known_at` and
`project_records` evaluates at `valid_at`
(`src/agent_memory/retrieval/atom_state.py:55-85`, `:87-150`). A test asserts no
value at valid day 11 known day 9 and the value at known day 11
(`tests/test_atom_admission.py:223-225`).

**`scope_enforced`: awarded.** Every native read applies tenant and namespace
equality and match-or-NULL on the narrower keys
(`src/agent_memory/sqlite.py:3520-3531`, `:1938-1948`). Reads include rows
stored at a broader level, which is the intended sharing.

**`tombstone`: withheld.** Both tombstone tables and the purge journal are keyed
on an event id, idempotency key or row id (`src/agent_memory/sqlite.py:1469-1479`,
`:1520-1529`). They stop a replayed source, and the journal is replayed into a restored
backup before it serves (`src/agent_memory/operations/purge_restore.py:1`). A new event stating the erased value
under a new key is admitted like any other. `REJECT` sits on one candidate row,
and `_reconcile` reads only `ACCEPT` and `CONTESTED` peers
(`src/agent_memory/consolidation/admission_runtime.py:516-532`).

**`audit_log`: withheld.** `admission_versions` gains a row on every save, and
each payload accumulates its `decisions` with the policy in force
(`src/agent_memory/sqlite.py:979-984`). It is the nearest thing to an audit
log, and it is not append-only. Both forget modes delete the versions of every
withdrawn record, slot-mates of the forgotten source included, and a test pins
that archive mode leaves none (`src/agent_memory/sqlite.py:2752-2756`,
`tests/test_atom_admission.py:263-284`). The purge journal records deletions
only. The HMAC-signed deletion receipts in
`src/agent_memory/operations/deletion_audit.py` are not wired by the shipped
CLI, which calls `create_server` without an auditor
(`packages/mcp-server/src/agent_memory_mcp/cli.py:106`).

**`human_review`: withheld.** Pending and contested atoms wait in a state, and
the agent's MCP surface cannot clear them. The resolver is host code with a
`SourceAuthority`, not a person. The one resolver shipped beside the API is
`admission_publisher`, which accepts or rejects from a verification tool's
`finding.disposition`
(`src/agent_memory/operations/domain_verification.py:590-606`). No CLI or
interface lists pending atoms for a person. The evolution package's approval
checks an `approver` string against a configured set
(`packages/evolution/src/agent_memory_evolution/policy.py:94-95`), which is a
name in the call.

Two further risks. Legacy claims are trusted by construction, and the default
policy's only test is confidence and non-empty text
(`src/agent_memory/providers.py:427-432`). A host that enables atom admission
and keeps the legacy path open has two memories with two trust rules in one
bundle. And forgetting one source can remove the history of values it never
touched, because withdrawal spreads through the slot
(`src/agent_memory/sqlite.py:2728-2750`).

## 10. Tests, Evals, and Benchmarks

I read the tree statically at the pin. Nothing was installed, built or run, so
no test result here is mine. The suite has 2,902 test functions in 364 files.
`ci.yml` runs it on Ubuntu, macOS and Windows, and its `postgres-live` job sets
`AGENT_MEMORY_TEST_POSTGRES_DSN` against a pgvector PostgreSQL 17 service
(`.github/workflows/ci.yml:151-203`). Without the DSN the PostgreSQL half of
each dual fixture skips (`tests/test_atom_admission.py:99-101`).

**`negative_eval`: awarded.**
`test_all_branch_miss_retries_once_without_cross_scope_or_deleted_evidence`
ingests a visible event without the anchor word, the anchor word in another
user's event, and the anchor word in an event it then erases. It asserts the
search returns exactly `["visible"]`, so the result is populated and the two
excluded items are the better lexical matches
(`tests/test_native_query_anchors.py:155-190`). The admission tests add a slot
withheld under conflict while the earlier knowledge time returns the old value
(`tests/test_atom_admission.py:245-261`).

One admission test is weaker than its name.
`test_accept_and_pending_are_separate_on_default_recall` asserts that no
relevant memory contains the pending marker, and that assertion holds on an
empty list (`tests/test_atom_admission.py:157-159`).

The README reports a closeout run of 3,931 passing tests, and design records
under `docs/design/` carry JSON validation files; those are the project's
claims. LongMemEval experiments are committed under
`experiments/public_longmemeval/` with three workflows that download the dataset
and score retrieval. Their `runs/` output is gitignored, so no result is
committed, and I did not open a hosted run.

Missing tests I would want: a re-assertion of an erased value under a new
idempotency key, a bundle mixing a legacy claim and a contested atom for the same
fact, and the version history of an untouched record after a slot-mate is
forgotten.

## 11. For Your Own Build

### Steal

- Make conflict a state that answers unknown. A slot with two overlapping,
  unresolved values returns nothing, and an expired replacement does not revive
  its predecessor, so ranking cannot pick a winner by accident.
- Require a change boundary to replace. A new value with its own start time
  replaces; one dated only by when it was heard contests.
- Treat the quote as a locator, not a proof, and say so in the code. The policy
  checks that the quote occurs in the saved source and leaves truth to the
  authority the host vouches for.
- Re-authorise the packed bundle in a fresh snapshot as the last awaited step,
  so an erase that lands during reranking is honoured.
- Journal deletions by source with a cursor, and replay the journal over a
  restored backup before serving it.

### Avoid

- Shipping a governed path beside an ungoverned one and making the ungoverned
  one the quickstart. The simplest call is the one an integrator copies.
- Deleting version history to implement forgetting. Redact the payload and keep
  the row with a receipt, or the audit trail leaves with the data.
- Keying tombstones only on source identity when "forget that" is meant to
  survive a restatement.

### Fit

This suits a team building a host that owns identity and can register its
predicates and source authorities: an enterprise assistant, a project tool, a
product where a wrong fact has a cost and "unknown" is an acceptable answer. It
assumes a maintainer willing to read a 3,579-line repository module and a large
set of versioned design documents. A single-user coding agent that wants notes
remembered will use only the legacy path and inherit none of the admission work.
Anyone who wants the agent itself to curate memory over MCP should look
elsewhere, because the governed verbs are deliberately off that surface.

## 12. Open Questions

- Does the PostgreSQL provider withdraw admission versions on forget exactly as
  SQLite does? `packages/postgres/src/agent_memory_postgres/admission.py:474`
  deletes them; the surrounding conditions were not compared.
- How do the derived Observation, page, question and persona layers inherit
  the atom states? They were read at their headers only.
- Is the legacy claim path meant to remain the default once atom admission is
  stable? The design documents under `docs/design/` would need reading in full.
- What do the CI LongMemEval runs score at this pin? That needs the workflow
  artifacts.

## Appendix: File Index

- **Storage/schema:** `src/agent_memory/sqlite.py`,
  `src/agent_memory/retrieval/temporal_history.py`,
  `src/agent_memory/operations/sqlite_retention.py`,
  `src/agent_memory/operations/sqlite_purge.py`, `src/agent_memory/domain.py`.
- **Write path:** `src/agent_memory/runtime.py`, `src/agent_memory/kernel.py`,
  `src/agent_memory/providers.py`, `src/agent_memory/composition.py`,
  `src/agent_memory/consolidation/admission.py`,
  `src/agent_memory/consolidation/admission_runtime.py`,
  `src/agent_memory/consolidation/retraction.py`,
  `src/agent_memory/consolidation/atom_extraction.py`.
- **Retrieval path:** `src/agent_memory/retrieval/atom_state.py`,
  `src/agent_memory/retrieval/sqlite_lexical_index.py`,
  `src/agent_memory/retrieval/sqlite_delivery_guard.py`.
- **Background workers:** `src/agent_memory/operations/domain_verification.py`,
  `src/agent_memory/operations/purge_restore.py`.
- **MCP/API/SDK:** `src/agent_memory/mcp.py`,
  `packages/mcp-server/src/agent_memory_mcp/server.py`,
  `packages/mcp-server/src/agent_memory_mcp/identity.py`,
  `packages/mcp-server/src/agent_memory_mcp/cli.py`,
  `packages/evolution/src/agent_memory_evolution/policy.py`.
- **Tests/evals:** `tests/test_atom_admission.py`,
  `tests/test_native_query_anchors.py`, `tests/test_phase_one.py`,
  `.github/workflows/ci.yml`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E 'resolve_atom|retract_atom|admit_event|extract_atoms' -- src/agent_memory/mcp.py packages/mcp-server/src packages/python-sdk/src packages/langgraph/src` — no match; control `git grep -c -E 'memory_propose' -- src/agent_memory/mcp.py` — 2.
- `git grep -n -E 'resolve_atom|admission_publisher' -- tools packages/*/src examples` — two lines, `examples/memory_host.py:25` and `:75`, which wire `admission_publisher` into the domain verification worker; control `git grep -c 'def admission_publisher' -- src/agent_memory/operations/domain_verification.py` — 1.
- `git grep -n -i -E 'rejected_value|denylist|blocklist|value_hash|value_digest' -- src packages` — three hits, all in `src/agent_memory/derived/question_*.py` on derived page content; control `git grep -c -E 'admission_tombstones' -- src/agent_memory/sqlite.py` — 10.
- `git grep -n -E '(DELETE FROM|UPDATE) (retention_purges|state_deltas|admission_versions|events)( |$)' -- src packages/*/src` — four lines: `src/agent_memory/sqlite.py:2678` and `src/agent_memory/sqlite.py:2755` on `admission_versions`, `src/agent_memory/sqlite.py:3170` and `src/agent_memory/sqlite.py:3184` on `events`.
- `git grep -n -E 'ForgetMode|request\.mode|\.mode ==' -- src/agent_memory/sqlite.py` — ten lines, none inside `src/agent_memory/sqlite.py:2625-2766`, the body of `_forget_admission_records`.
- `git grep -n -E 'deletion_auditor|DeletionAuditService' -- packages/mcp-server/src` — four lines, all in `server.py`; `packages/mcp-server/src/agent_memory_mcp/cli.py:106` passes no auditor.
- `git grep -n -E 'PgVectorBlockMemory\(|PgVectorIndex\(' -- src packages examples` — outside tests, only `packages/postgres/README.md:39` and `:41`; control `git grep -c 'class PgVectorIndex' -- packages/postgres/src/agent_memory_postgres/vector.py` — 1.
- `git grep -n -i -E 'arxiv|bibtex|@article|@misc|doi\.org' -- ':!docs'` — no match, and `git ls-files | grep -i -c citation` — 0; control `git grep -c -i 'arxiv' -- docs/AGENT_MEMORY_ARCHITECTURE_PLAN.md` — 1.
- `cat experiments/public_longmemeval/.gitignore` — `runs/`, `state/` and `data/` are ignored.

## History

**2026-12-19** — [`87154e98511c06a38b223b85f53365e6633f0983`](https://github.com/agent-memory-lab/agent-memory/commit/87154e98511c06a38b223b85f53365e6633f0983) — first report, at the head of `main`, an experiment commit dated 11 December 2026, 49 commits after the `v0.1.2` tag. Four marks: `trust_state`, `bitemporal`, `scope_enforced`, `negative_eval`; `tombstone`, `audit_log` and `human_review` are withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, no build-time execution, seven `pyproject.toml` files with no lockfile. Read only; nothing installed, built or run.
