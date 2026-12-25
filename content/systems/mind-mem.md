---
title: "MIND-Mem"
eyebrow: "Governed Markdown memory with an admission gate"
description: "Governed Markdown memory for coding agents: untrusted writes land withheld, only an approved proposal mints an active block, and every admission is hash-chained."
root: ../..
page_kind: system
source_name: "star-ga/mind-mem"
source_url: https://github.com/star-ga/mind-mem
archive_name: "star-ga--mind-mem"
revision: 3c48c5a38855aa76d5372e526c98ae1c39eebcb4
revision_url: https://github.com/star-ga/mind-mem/commit/3c48c5a38855aa76d5372e526c98ae1c39eebcb4
analyzed_at: 2026-12-25
licence: "Apache-2.0"
size: "186,526 lines of Python in 453 files under src/mind_mem"
activity: "2,897 commits on main by 5 contributor identities, one of them dependabot, 18 February – 24 December 2026"
tests: "15,358 pytest functions in 1,177 files (286,631 lines)"
capabilities: "trust_state, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "every ingest tier except proposal-apply mints a withheld status, and recall drops withheld candidates on every leg before fusion | src/mind_mem/enums.py:69-116, :261-273; src/mind_mem/admissibility.py:145-195, :293-300, :428-447; src/mind_mem/_recall_core.py:715-870; src/mind_mem/hybrid_recall.py:1634-1665 | INITIAL_STATUS maps external ingest and agent messages to quarantined and auto-capture to pending, and only PROPOSAL_APPLY reaches active. UNADMITTED is derived from that table, RECOGNISED_STATUSES is an allow-list with UNADMITTED subtracted, and admit_leg filters each retrieval leg's candidates; _admitted refuses a tombstoned block ahead of the allow-list and the release set; a block leaves quarantine only when an active decision names it in a Releases field, which only the apply engine writes | superseded, rejected, revoked, deprecated and archived are recognised and served, ranked below every live hit by default rather than withheld; a block typed into the Markdown corpus with Status active by an editor is served like an applied one"
  scope_enforced: "an agent-bound recall filters every indexed hit on the source path it carries against the agent's ACL read namespaces | src/mind_mem/_recall_core.py:148-216, :1502-1508; src/mind_mem/namespaces.py:193-200; src/mind_mem/mcp/tools/recall.py:363-366 | the agent id comes from a verified token subject or a transport-bound identity, never from a tool argument; _indexed_hit_is_readable refuses a hit with a missing, conflicting, absolute or dot-segment source and re-checks the resolved real path, so a shared-file symlink into a private namespace is refused | tests/test_indexed_namespace_acl.py:92-118 asserts alice's recall of bob's indexed block is empty and bob's returns it; the predicate applies only when an identity is bound, so a stdio session with no token reads every namespace (_recall_core.py:210-211), and the key is a directory path the ACL matches by pattern"
  audit_log: "every admitted write, delete, undo and scope close appends an evidence record to a JSONL chain and a SHA3-512 row to a SQLite chain | src/mind_mem/governance_gate.py:503-511, :597-747; src/mind_mem/evidence_objects.py:1239-1256; src/mind_mem/apply_engine.py:2011-2032; src/mind_mem/apply_undo.py:67-105 | write_block refuses without an open admission receipt, so the chain rows sit on the only write path; apply_proposal opens admit_proposal before any op runs and the gate writes a close record on both exits, naming the ids that actually landed; an undo opens its own RESTORE scope with the ids it reinstates and withdraws | the record carries a content hash, not the content; the JSONL and SQLite stores are written in order without a two-phase commit, which the code says; lifecycle DEMOTE, ARCHIVE and FORGET receipts are opt-in; an edit made to the Markdown files outside the package leaves no record"
  human_review: "the verbs that make content servable are admin-scoped, the approver must be named and differ from the proposer the proposal was stamped with, and an MCP call approves only as its transport-bound identity | src/mind_mem/mcp/infra/acl.py:260-371; src/mind_mem/approval_identity.py:204-213, :294-325; src/mind_mem/mcp/tools/governance.py:1298; src/mind_mem/client_mcp.py:58-64; install.sh:278-284 | approve_apply, reject_proposal, approve_edge and propose_update are in ADMIN_TOOLS; every staged proposal carries a ProposedBy stamp from the bound principal, and approval_refusal refuses a blank approver and an approver equal to that stamp, so a stdio MCP server, whose bound identity is blank, refuses approve_apply whatever its scope; both installers write only MIND_MEM_WORKSPACE into the agent's MCP config | python3 -m mind_mem.apply_engine and mm review --approve approve as the OS user (getpass) with no TTY or actor check, so an agent with a shell, and MIND_MEM_SCOPE=admin for mm review, approves a proposal it staged over stdio, which is stamped anonymous (apply_engine.py:2373; approval_identity.py:251-257)"
  negative_eval: "per-leg pairs in which the same fixture is served when active and absent when quarantined, a golden that the served set is unchanged when a quarantined block is added, and an erase case that serves every derived block before the delete and none after | tests/test_recall_admissibility.py:202-217, :417-437; tests/test_erase_reaches_derived_blocks.py:141-158 | test_a_leg_delivers_its_block_when_it_is_servable is parametrised over every Leg and asserts the poison id IS served, and its twin asserts it is not once the status is quarantined; the golden asserts the before set is non-empty, then adds a quarantined block matching the query exactly and asserts the ordered result is identical; the erase test asserts every marker is served to a bound and an unbound caller, erases the source through the MCP door, and asserts no surface serves any derived block, including after a release names one, while a block with a second source stays active. tests/test_indexed_namespace_acl.py:92-118 pairs a denied and an allowed agent over one indexed block | the vector leg's fixture is a monkeypatched hit rather than an embedding index; the red-team suite's positive control is the canary's presence on disk, not its recallability, so those cases alone would pass against a recall that returned nothing"
stack_storage: "files, sqlite, postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed Markdown block with an ID header and Key: Value fields (decision, task, entity, incident, signal, dead end, task frame), carrying a Status and optional provenance fields such as ActorId, ActorRole and ContentSource"
  storage: "Plain Markdown files in a workspace directory by default, with an FTS5 index under .mind-mem-index, a JSONL evidence chain and a SQLite hash chain under memory; encrypted and Postgres block stores are opt-in"
  retrieval: "BM25F over FTS5 with optional vector, graph, knowledge-graph and entity-prefetch legs fused by RRF; each leg's candidates pass an admissibility allow-list before fusion; status boost 1.2 for active; superseded, revoked and other dead statuses are served ranked below every live hit, and active_only removes them"
  write: "Doors are tiered: auto-capture and the dream cycle write pending signals, the inbox, importers and agent messages write quarantined blocks, and only applying an approved proposal writes an active block; the default governance mode detect_only refuses every apply"
  update_delete: "Proposal ops append_block, update_field, set_status, replace_range and supersede_decision, with snapshot, receipt and diff per apply and rollback by receipt; supersede sets Status superseded plus SupersededBy and Supersedes; delete is admin-scoped, writes Status tombstoned on every block derived from the erased one, and keeps the deleted text in a recovery journal; no value-keyed tombstone"
  scoping: "Directory namespaces, shared and one per agent, with a JSON ACL; an agent-bound recall filters indexed hits by source path, and an unbound stdio session reads every namespace"
  integration: "FastMCP server over stdio or HTTP (the README counts 107 tools), a REST API, the mm CLI, SessionStart and Stop hooks, and installers for Claude Code, Codex, Cursor, Gemini and others; retrieval is tool-mediated apart from a task-frame resume brief at session start"
  background: "Stop hook runs regex capture over the daily log and optionally transcript capture; the integrity scanner stages revoke proposals for contradictions and dead decisions within a per-run and per-day budget; compaction archives resolved signals after 60 days"
  trust: "Admission tiers with an allow-list on status, a release decision to admit quarantined content, an admin-scoped approve verb that refuses an unnamed approver and the proposer, a contradiction check that can block an apply, and a hash-chained evidence record per admission"
  strengths: "A write invariant enforced at the store seam and by a static test that fails on a new raw writer; withholding applied per leg before fusion so ranks do not leak withheld content; paired positive and negative retrieval tests; an erase that reaches every derived block; scope taken from the server environment or a verified token, never a tool argument"
  risks: "The governed path is Python while the store is editable Markdown, so an editor or an agent with file tools bypasses every gate; an agent with a shell approves its own stdio proposal through the apply_engine CLI or mm review as the OS user; valid-time edges have no record time; the deleted-text journal outlives deletion"
---

## 1. Executive Summary

MIND-Mem is a local memory for coding agents that keeps decisions, tasks and
entities as typed blocks in plain Markdown, indexes them with SQLite FTS5, and
serves them over an MCP server, a REST API and an `mm` CLI. What is notable is
the write discipline. Every write door is assigned an ingest tier, the tier
decides the block's initial status, and only applying an approved proposal
mints `active`; everything else lands `pending` or `quarantined` and recall
withholds it on every retrieval leg. What is weak is that the discipline lives
in the Python write path while the store is a directory of Markdown that any
editor, and any agent with a file tool, can write into directly.

The engineering around that gate is dense and self-critical. `write_block`
refuses to run without an admission receipt opened by the governance gate
(`src/mind_mem/admission.py:729-760`), and `tests/test_governed_write_paths.py`
reads the source tree and fails the build on a new raw writer. Many module
docstrings name the defect that produced them, with the measurement.

The approve verb is admin-scoped, refuses an unnamed approver and the identity
that staged the proposal, and over MCP approves only as the transport-bound
caller, which is why `human_review` is awarded; section 9 states the route
around it, an operator door that trusts the OS user. An erase tombstones every
block derived from what it removes. Five marks:
`trust_state`, `scope_enforced`, `audit_log`, `human_review` and
`negative_eval`. `tombstone` and `bitemporal` are withheld.

The project was renamed from mem-os; the pre-fork history is kept at the bottom
of `CHANGELOG.md`. The README calls the system deterministic and reports
LoCoMo, LongMemEval-S and needle-in-a-haystack results with committed raw rows;
none was re-run for this report.

## 2. Mental Model

A memory is a block: an `[ID]` header followed by `Key: Value` fields, parsed
by `block_parser.py`. Decisions (`D-`), tasks (`T-`), entities, incidents,
signals (`SIG-`), dead ends (`DE-`) and task frames (`TF-`) share the format.

**Status is the belief state, and the door decides it.** `INITIAL_STATUS` maps
each `IngestTier` to the status its writes may carry: external ingest and
agent messages mint `quarantined`, auto-capture mints `pending`, the integrity
scanner mints `open` on contradiction and drift ids only, and `PROPOSAL_APPLY`
alone mints `active` (`src/mind_mem/enums.py:261-273`). `require_admission`
refuses a receipt whose tier would write a servable status it cannot mint, so a
quarantine door cannot carry an `active` block in.

**Recall serves an allow-list, not everything minus a deny-list.**
`RECOGNISED_STATUSES` is the lifecycle vocabulary minus `UNADMITTED`, and a
status nobody named is withheld (`src/mind_mem/admissibility.py:145-195`). The
module's own history is that the earlier deny-list served any status a new
door invented.

**A block becomes believed by approval.** An agent's captured statements wait in
`intelligence/SIGNALS.md` as `pending`. Proposals wait in
`intelligence/proposed/*_PROPOSED.md` as `staged` until `approve_apply` runs
them. A quarantined import becomes servable when an active decision lists its
id in a `Releases` field, and revoking that decision re-quarantines the batch
without touching the imported blocks (`admissibility.py:259-290`).

**A block stops being current in four ways.** A `supersede_decision` op sets
`Status: superseded` with `SupersededBy` and `Supersedes`
(`src/mind_mem/apply_engine.py:1301-1303`); `propose_update` stages one when a
proposed statement replaces a live decision. A `set_status` op revokes; the
scanner stages these for contradictions and for decisions no task references. A
rejected proposal is marked `rejected` with its reason. An admin delete removes
the block and writes `Status: tombstoned` on every block derived from it.
Superseded, revoked and rejected blocks remain recallable as history, ranked
below every live hit (`src/mind_mem/_recall_core.py:1122`, `:1153-1195`); a
tombstoned block is withheld everywhere.

```mermaid
%% caption: how a MIND-Mem block gets its status, what recall lets through, and how it stops being current
flowchart TD
    CAP["Stop hook capture,<br/>dream cycle"] --> PEND["SIGNALS.md<br/>Status pending"]
    INB["inbox drop, importers,<br/>agent message, webhook"] --> QUAR["Status quarantined"]
    SCAN["scan: contradiction<br/>or dead decision"] --> STG["proposed/*_PROPOSED.md<br/>Status staged"]
    OPS["operator-authored proposal,<br/>propose_slot_update (admin)"] --> STG
    STG --> AP{"approve_apply<br/>admin scope, named approver<br/>not the proposer,<br/>mode not detect_only"}
    AP -- "rejected" --> REJ["proposal Status rejected,<br/>7-day cooldown on the target"]
    AP -- "applied" --> ACT["block Status active<br/>evidence + hash-chain rows"]
    QUAR -- "active decision lists id<br/>in Releases" --> ADM
    ACT --> ADM{"admit_leg per retrieval leg,<br/>before RRF fusion"}
    PEND -. "withheld" .-> ADM
    QUAR -. "withheld unless released" .-> ADM
    ADM --> OUT["recall result"]
    ACT -- "supersede_decision" --> SUP["superseded, SupersededBy:<br/>served, ranked below<br/>every live hit"]
    ACT -- "set_status revoked" --> SUP
    ACT -- "delete_memory_item (admin)" --> DEL["removed; derived blocks<br/>Status tombstoned;<br/>text kept in<br/>deleted_blocks.jsonl"]
    ED["text editor or agent file tool"] -. "writes Status active directly,<br/>no receipt, no chain row" .-> ACT
```

## 3. Architecture

The package is a zero-dependency Python core with optional extras
(`pyproject.toml`). A workspace is a directory: `decisions/`, `tasks/`,
`entities/`, `memory/` for daily logs and the chains, `intelligence/` for
signals, contradictions, drift and proposals, and `shared/` plus `agents/<id>/`
for namespaces. The default block store is Markdown; `encrypted` and `postgres`
are the other two backends (`src/mind_mem/storage/__init__.py:31`).

The index is SQLite with FTS5 at `.mind-mem-index/recall.db`
(`src/mind_mem/sqlite_index.py:76`). Vector recall, cross-encoder reranking and
the knowledge graph are optional. The governance gate keeps two append-only
stores per workspace, `memory/evidence_chain.jsonl` and
`memory/hash_chain_v2.db` (`src/mind_mem/governance_gate.py:503-511`).

The MCP server is FastMCP over stdio or HTTP; HTTP refuses to start without a
token unless bound to loopback with an explicit flag. `mm http-serve` and a
FastAPI REST app are further surfaces, each binding the authenticated principal
into the same ACL snapshot the MCP tools read
(`src/mind_mem/mcp/infra/acl.py:133-201`).

Nothing runs continuously by default. The Stop hook runs capture, the scanner
runs when called, and an inbox watcher runs only under `mm inbox-watch`.

### Deployment and ergonomics

`pip install mind-mem` and `mind-mem-init <dir>` produce a working workspace
with no service, no API key and no network. The store is human-readable and
repairable by hand, which is also the bypass described in section 9. A new
workspace starts in `governance_mode: detect_only`
(`src/mind_mem/init_workspace.py:145`), in which the apply engine refuses every
proposal (`apply_engine.py:1812-1818`), so an operator has to switch modes
before anything the agent proposes can become a decision. Approving also needs
`MIND_MEM_SCOPE=admin` in the operator's environment and a named approver who is
not the proposer.

## 4. Essential Implementation Paths

**Capture.** The Stop hook runs `python3 -m mind_mem.capture` over the daily log
(`hooks/session-end.sh`). `append_signals` skips any signal whose normalised
content hash is already in `SIGNALS.md` and writes the rest under an
`AUTO_CAPTURE` receipt, so they land `pending` (`src/mind_mem/capture.py:451-471`,
`:494`).

**Propose.** `propose_update` validates a rationale of at least eight
non-whitespace characters, runs the compliance screen and the quality gate, and
appends to `SIGNALS.md`, or stages a `supersede_decision` proposal when the
statement replaces a live decision; either record is stamped `ProposedBy` with
the bound principal (`src/mind_mem/mcp/tools/governance.py:198-616`;
`src/mind_mem/approval_identity.py:204-213`).
Scanner proposals come from `generate_proposals`, which stages `set_status
revoked` edits within `per_run` and `per_day` budgets
(`src/mind_mem/intel_scan.py:1169-1292`). The `append_block` ops in
`src/mind_mem` are written by `closed_slots.py:524` and
`importers/quarantine.py:395`.

**Apply.** `approve_apply` checks the id format, runs
`check_proposal_contradictions`, and calls `apply_proposal` with the
transport-bound identity as the approver (`governance.py:1252-1363`, `:1298`).
`apply_proposal` refuses the approval when `approval_refusal` objects
(`apply_engine.py:1829`), then enforces the mode gate, backlog limit, a
ten-minute no-touch window, fingerprint dedup and a deferred cooldown,
snapshots, writes a receipt, and opens `gate.admit_proposal` before executing
ops under a WAL (`apply_engine.py:1790-2032`).

**Admission.** `GovernanceGate.admit` checks the spec binding for config drift,
creates an evidence object and appends a hash-chain entry under one lock
(`governance_gate.py:597-747`). Every `write_block` calls `require_admission`
(`admission.py:729-760`).

**Recall.** `recall` in `_recall_core.py:1363` resolves an agent namespace,
queries the configured backend, and passes each leg through
`_withhold_inadmissible` (`:715-870`); the hybrid backend does the same per leg
(`hybrid_recall.py:1634-1665`). The MCP `recall` tool resolves the agent id from the
authenticated token (`mcp/tools/recall.py:363-366`).

**Delete.** `delete_memory_item` hands the id to `erase_block`, which opens
`admit_delete`, computes the reverse closure over every block's `DerivedFrom`
field and the typed `derived_from` edges, writes `Status: tombstoned` on each
block in it under one batch receipt, then removes the source and appends its
text to `memory/deleted_blocks.jsonl` (`mcp/tools/memory_ops.py:675-783`;
`src/mind_mem/derivation_closure.py:323-374`; `block_store.py:594-609`). The
closure has no depth cap and a configured size ceiling of 1,000; a copy that
cannot be tombstoned refuses the whole erase. The HTTP delete and clear
endpoints share the same gate scope, and `compact_signals` is the one door
classed as a retirement that does not propagate.

## 5. Memory Data Model

| Field | Where | Notes |
| --- | --- | --- |
| `[ID]` | block header | prefix routes the block to its file (`D-`, `T-`, `SIG-`, `IMP-`, `DE-`) |
| `Status` | block field | the belief state; see section 2 |
| `Date`, `Created`, `Captured` | block fields | record dates; `since`/`until` filter on `Date` |
| `Supersedes`, `SupersededBy` | block fields | written together by `supersede_decision` |
| `DerivedFrom` | block field | the blocks a derived block was written from; an erase of any of them tombstones it |
| `ProposedBy` | proposal field | the bound principal that staged it, `anonymous` when unbound; the approver must differ |
| `Releases` | decision field | ids an active decision admits out of quarantine |
| `ActorId`, `ActorRole`, `SessionId`, `ToolId`, `Purpose`, `ContentSource` | block fields | optional provenance on proposals |
| `ContentHash` | signal field | dedup key for capture |
| `ConstraintSignatures` | decision field | subject, predicate, object, modality, scope and axis key the scanner compares |

**Scope is a path.** `NamespaceManager.can_read` matches a relative path against
the agent's `read` namespaces from `mind-mem-acl.json`
(`src/mind_mem/namespaces.py:193-200`). An agent id of `None` has unrestricted
read inside the workspace.

**Provenance is claimed on the block.** `provenance_class.py` classifies a block
from its own fields, and the module records the gap itself: *"a hand-edited
corpus can claim ``ActorRole: operator`` without an authenticated write"*
(`src/mind_mem/provenance_class.py:255-259`).

**Time is one axis on blocks and one on edges.** Knowledge-graph edges carry
`valid_from` and `valid_until`, both read at query time, and no record time
(`src/mind_mem/knowledge_graph.py:782-792`;
`tests/test_bitemporal_edge_validity.py`). A block's `ContentValidFrom` is the
start date of a freshness review (`src/mind_mem/content_lifecycle.py:5`), and a
v4 block revision's `valid_from` is the edit's approval time
(`src/mind_mem/v4/block_versioning.py:66-137`); neither is a valid-time axis. `edge_grounded_answer.py:38-45`
says so: replay is valid-time only, because *"the store has no
transaction-time axis"*.

## 6. Retrieval Mechanics

Lexical retrieval is BM25F over FTS5 with RM3 expansion and a deterministic
reranker. Vector, graph (cross-reference walk), knowledge-graph and entity
prefetch legs are optional and fused by reciprocal rank. Each leg's candidates
are filtered before fusion, which the module argues from the RRF formula: a
withheld item dropped after fusion leaves its neighbours' ranks shifted, so its
presence is observable (`admissibility.py:59-63`). A test pins that
(`tests/test_recall_admissibility.py:382-408`).

Status ranks and filters differently. Unadmitted and tombstoned statuses are
removed. Among admitted ones, the scan path multiplies an `active` block's score
by 1.2 (`_recall_core.py:1731`, `:2307-2309`), and `_rank_replaced_below_live`
re-scores every superseded, revoked, rejected, deprecated or archived hit below
every live score on each leg's wide pool, before the limit cut, and again in the
funnel (`_recall_core.py:1153-1195`, `:1339`). A block still marked `active`
that an admitted block names in `Supersedes` is placed directly under its live
successor, which is pulled in if the query missed it
(`src/mind_mem/recall_supersede.py:1-31`; `_recall_core.py:1344`). So history
stays recallable and never outranks its correction. `active_only` removes it on
request (`sqlite_index.py:2458`). The separate validity gate is off by default
(`src/mind_mem/validity_gate.py:31-33`).

`scoring_instant` pins recency to a date, and the recall attestation records
it, so a run replays given the same corpus and config. That is the
determinism the README claims, and it is scoped to the ranking inputs.

Injection is tool-mediated. The MCP `recall` tool takes `query`, `limit`,
`active_only`, `backend`, `explain`, `scoring_instant` and `intended_use`; it
exposes no `include_pending` and no `agent_id` (`mcp/tools/recall.py:1400-1446`).

## 7. Write Mechanics

Writes are explicit or hook-driven, and no model is called on the default
path. Capture is regex classification over the daily log with 26 patterns
(`capture.py`). Transcript capture and a session summariser run in the
background from the Stop hook when `auto_ingest.enabled` is set, reading the
most recent JSONL under `~/.claude/projects` (`hooks/session-end.sh`).

Signals are deduplicated by content hash. Proposals are deduplicated by a
fingerprint over their ops while staged or deferred
(`apply_engine.py:1586-1631`). A rejected or deferred proposal blocks new
proposals for the same target for seven days (`:1674-1706`), keyed on the
target block rather than the value.

Agent-written content is handled as untrusted by door: an agent message is
quarantined (`src/mind_mem/agent_messaging.py:17`), external-ingest content
cannot mint a dead end (`src/mind_mem/dead_ends.py:47-49`), and a captured statement is
pending until an operator acts.

Conflicts are detected rather than resolved automatically. The scanner compares
constraint signatures and stages a revoke of the lower-priority decision, and
`apply_proposal` refuses an apply whose proposal contradicts an active block
unless `contradiction.block_on_detect` is set to false
(`apply_engine.py:1892-1905`).

### Operational cost

- Write: synchronous, file-locked, one evidence row and one chain row per
  admission scope. No model call.
- Lag: a capture is recallable only by an operator including pending signals;
  a proposal is recallable after approval, after the ten-minute no-touch window
  between applies.
- Background: none scheduled. Scans and compaction run when called.
- Read: bounded by `limit`; no automatic per-turn injection beyond the
  task-frame resume brief at session start.

## 8. Agent Integration

`mm install-all` and `install.sh` write MCP entries for Claude Code, Codex,
Cursor, Gemini and other clients, each with `MIND_MEM_WORKSPACE` only
(`src/mind_mem/client_mcp.py:58-64`; `install.sh:278-284`). The Claude
Code hooks installed are `mm status` and `mm resume-on-start` at SessionStart
and `mm status` at Stop (`hook_installer.py:211-240`). The plugin-root
`hooks/hooks.json` wires `session-start.sh`, which prints a health line, and
`session-end.sh`, which runs capture.

At the default scope the agent's MCP surface is read-heavy. `recall`, `scan`,
`propose_edge`, `observe_signal`, `report_outcome` and `dream_cycle` are
user-scope; `propose_update`, `approve_apply`, `rollback_proposal` and
`delete_memory_item` are admin (`src/mind_mem/mcp/infra/acl.py:260-371`). An
agent that should propose needs admin scope, which also grants approve, delete
and rollback; there is no scope between the two. What keeps such an agent from
approving its own proposal is the identity check, not the scope.

Dead ends are the integration idea to note. A `[DE-...]` block records an
approach that failed with declared trigger patterns, and `match_dead_ends` warns
when a task frame's declared approach overlaps them, without blocking
(`dead_ends.py:1-45`).

## 9. Reliability, Safety, and Trust

**The gate is in the package, not in the store.** Every `write_block` needs a
receipt, and a static test holds that for every writer in the source tree. The
Markdown files are outside that reach. An agent with an Edit tool can append a
`Status: active` block to `decisions/DECISIONS.md`; it is served on the next
recall, and the recall path does not consult the chains (Recorded searches).
`provenance_class.py:255-259` names the same gap for provenance fields.

**Approval needs a second name, and the shell supplies one.** The approve verbs
are admin-scoped, and a stdio server's scope is
`os.environ.get("MIND_MEM_SCOPE", "user")`
(`src/mind_mem/mcp/infra/observability.py:134-136`), set by whoever writes the
MCP config. Scope is not the whole gate. Every staged proposal is stamped
`ProposedBy` with the bound principal, or `anonymous` when there is none, and
`approval_refusal` refuses a blank approver, an approver equal to the stamp, and
an unstamped proposal outside an operator door
(`src/mind_mem/approval_identity.py:204-213`, `:294-325`). Inside an MCP call
the approver is the transport-bound identity only, which is blank on stdio, so
`approve_apply` refuses there even under the Qwen stanza that gives an agent
admin scope (`docs/client-integrations.md:470-480`) or under
`MIND_MEM_ACL_DISABLED`, though both hand the agent delete and rollback.

The route that remains is the operator door: `python3 -m mind_mem.apply_engine`
approves as `getpass.getuser()` with no scope or TTY check
(`apply_engine.py:2349-2376`, `:2373`; `approval_identity.py:251-257`), and
`mm review --approve` does the same under `MIND_MEM_SCOPE=admin`
(`src/mind_mem/review_queue.py:196-202`). A proposal the agent staged over
stdio is stamped `anonymous`, so an agent with a shell approves it as the OS
user. The shipped skill tells the agent not to set the variable on its own
initiative (`skills/mind-mem/SKILL.md:78-88`), which is prose.

**An erase reaches what was derived, and deletion keeps the text.** Every block
whose `DerivedFrom` or lineage edge reaches the erased one is tombstoned before
the source goes, a written tombstone is not rolled back, and producers that mine
raw text read only admitted lines, so a tombstoned block's text is not derived
again (`derivation_closure.py:1-22`; `src/mind_mem/derivation_sources.py:1-9`).
The tombstoned text stays in its corpus file, the index and snapshots, withheld
from every read surface, and `memory/deleted_blocks.jsonl` stores the removed
source with its id (`block_store.py:594-609`; `docs/GOVERNED_WRITES.md:148-152`).
The chain stores hashes, not content, so erasure means pruning a recovery
journal the package writes.

**Concurrency** uses advisory file locks and a re-entrant lock around
evidence-then-chain writes; the code states there is no two-phase commit across
the JSONL and SQLite stores (`governance_gate.py:721-723`).

Capability marks:

- `trust_state` — awarded: `quarantined` and `pending` are minted by named doors
  and withheld per leg; release is by an approved decision.
- `scope_enforced` — awarded on the agent-bound indexed path; an unbound stdio
  session is workspace-wide.
- `audit_log` — awarded: evidence and hash-chain rows on every admitted write,
  delete, undo and scope close.
- `human_review` — awarded: the approve verb needs admin scope and a named
  approver other than the proposer, and an MCP caller approves only as its
  bound identity. The operator door above is its limit; authority comes from
  the server environment, in the same shape as [FAVA Trails](../fava-trails/).
- `negative_eval` — awarded; section 10.
- `tombstone` — withheld. `Status: tombstoned` is keyed on the derived block's
  id, and the project says a new derivation under a new id lifts it
  (`docs/GOVERNED_WRITES.md:141`); nothing refuses the same value arriving from
  a new source. Rejection is recorded on the proposal and its target cools down
  for seven days. Capture's content-hash dedup is value-keyed but status-blind,
  and `compact_signals` removes rejected signals after 60 days
  (`src/mind_mem/compaction.py:392-396`). Contrast
  [inspeximus](../inspeximus/), whose ledger is consulted on write.
- `bitemporal` — withheld: edges have valid time and no record time; blocks have
  record dates, a freshness date and revision approval times only.

## 10. Tests, Evals, and Benchmarks

Nothing was installed, built or run for this report; everything below is from
reading the tests at the pin. CI runs `pytest tests/` excluding integration and
stress, with a coverage floor of 70 (`.github/workflows/ci.yml:157`).

**Admissibility, paired.** `tests/test_recall_admissibility.py` drives one
fixture per `Leg` and runs it twice: with the poison `active` it must be served
(`:202-210`), with it `quarantined` it must not (`:213-217`). A missing fixture
for a new leg fails `test_every_leg_has_a_fixture`. The golden at `:417-437`
asserts a non-empty result before adding a quarantined exact-match block, then
equality after.

**Namespace, paired.** `tests/test_indexed_namespace_acl.py:92-118` indexes one
private block and asserts alice gets nothing while bob gets it.
`tests/test_read_surface_acl_enumeration.py` sweeps every user tool, resource and
template for a canary a shared-only caller must not get, after asserting that an
unbound operator reaches it (`:256`, `:276-316`), and goes red with the ACL
disabled (`:430`).

**Erase, paired.** `tests/test_erase_reaches_derived_blocks.py` serves a canary
through the source and four derived blocks to a bound and an unbound caller
(`:141-146`), erases the source through the MCP door, and asserts that no tool,
resource, `get_block` or `include_pending` recall serves any of them, including
after a release decision names one, while a block with a second source stays
`active` (`:149-158`). Mutation cases go red without `is_tombstoned`, with a
depth-capped walk, and without the edge union (`:170-203`).
`tests/test_tombstone_forms_recall.py` covers the list and indented-text
spellings and a stale index, each beside a served control.

**Correction order.** `tests/test_recall_superseded_leg_cut.py` first shows the
superseded block is the lexical first hit with demotion patched out (`:77-95`),
then asserts across the MCP, SQLite, scan, hybrid and fused paths at limits 1 to
3 that the successor is served and ranks above it (`:111-169`).

**Red team.** `tests/test_quarantine_redteam.py` plants a canary through the
inbox, agent messages, image drops and the webhook, asserts it is on disk, and
asserts recall does not reach it. The positive control is presence on disk
(`:102-116`), so those cases would also pass against an empty recall; the
paired admissibility suite covers that gap.

**Write invariant.** `tests/test_governed_write_paths.py` parses the source and
checks every `write_block` caller and implementation, with a positive and a
negative control on the matcher.

**Benchmarks.** `EVIDENCE.md` lists each claim with its artifact and marks
every one first-party. Its row 6 cites `src/mind_mem/core/`, which is absent
from the tree, and its row 10 calls supersession "bi-temporal". No paper is
cited; the one BibTeX block is a model-card template in
`train/build_model_card.py`.

**Missing.** No test asserts what recall does with a `Status: active` block typed
into the Markdown corpus without a receipt; `tests/test_recall_cache_corpus_stamp.py`
hand-edits the corpus only to show that the recall cache notices. No test drives
the operator door with a proposal the agent itself staged.
`src/mind_mem/abstention_eval.py` is a harness for labelled queries the user
supplies, and no labelled set is committed.

## 11. For Your Own Build

### Steal

- **Let the door decide the status.** One table maps each ingest source to the
  status it may mint, and the store refuses a write whose receipt names a tier
  that cannot mint the status it carries.
- **Serve an allow-list of statuses.** Withhold anything unnamed, so a new
  door's invented status fails closed.
- **Filter each retrieval leg before fusion.** Filtering after RRF leaks
  withheld items through their neighbours' ranks.
- **Release by decision, not by edit.** Admitting quarantined content through an
  active decision's `Releases` list makes revocation re-quarantine the batch.
- **Pair every exclusion test with the same fixture served.** The leg table
  here is the shape to copy.
- **Make an erase reach what was derived from it.** A `DerivedFrom` field written
  inside the governed write, a reverse closure with no depth cap, and a refusal
  when any copy cannot be withheld.
- **Rank history below its correction rather than hiding it.** Demote dead
  statuses on each leg's wide pool, before the limit cut.
- **Take scope from the server's environment or a verified token**, never from
  a tool argument.

### Avoid

- **Governance that stops at the library boundary** when the store is a text
  file the agent can edit.
- **One scope for propose and approve.** An agent that needs to propose here has
  to be given the approve, delete and rollback verbs too, and only the identity
  check stands between it and its own proposal.
- **An operator door that trusts the OS user.** `getpass.getuser()` is the name
  an agent with a shell also has.
- **A deletion journal that keeps the text** beside a claim of deletion.

### Fit

This suits a single developer or a small team who wants an agent's durable
decisions to pass a person before they count, and who will run the review queue
and read the diffs. The package is large: roughly 187,000 lines, a hundred-odd
tools, and a documentation set that reads as an ongoing audit. A reader who
wants a memory the agent writes and reads without ceremony should walk away;
the default install refuses every apply until the mode is changed. A reader who
needs the gate to hold against the agent itself needs the workspace outside the
agent's file tools, which is a deployment decision this package leaves to them.

## 12. Open Questions

- How do operators turn a captured signal into a decision proposal in practice?
  No module in `src/mind_mem` writes one from `SIGNALS.md`.
- Does any deployment run the agent's MCP server at user scope and still let it
  propose, given that `propose_update` is admin?
- How large does `SIGNALS.md` grow before the 60-day compaction, and what does
  the content-hash scan cost at that size?
- Would a chain-membership check on the read path be affordable, given the
  per-leg filter already runs?

## Appendix: File Index

- **Status and admission:** `src/mind_mem/enums.py`, `src/mind_mem/admission.py`,
  `src/mind_mem/admissibility.py`, `src/mind_mem/governance_gate.py`.
- **Audit:** `src/mind_mem/evidence_objects.py`, `src/mind_mem/hash_chain_v2.py`,
  `src/mind_mem/lifecycle_evidence.py`.
- **Write path:** `src/mind_mem/capture.py`, `src/mind_mem/apply_engine.py`,
  `src/mind_mem/intel_scan.py`, `src/mind_mem/closed_slots.py`,
  `src/mind_mem/inbox.py`, `src/mind_mem/agent_messaging.py`,
  `src/mind_mem/block_store.py`.
- **Retrieval:** `src/mind_mem/_recall_core.py`, `src/mind_mem/hybrid_recall.py`,
  `src/mind_mem/sqlite_index.py`, `src/mind_mem/validity_gate.py`,
  `src/mind_mem/_recall_constants.py`.
- **Scope and ACL:** `src/mind_mem/namespaces.py`,
  `src/mind_mem/mcp/infra/acl.py`, `src/mind_mem/mcp/infra/observability.py`.
- **MCP:** `src/mind_mem/mcp/tools/governance.py`,
  `src/mind_mem/mcp/tools/recall.py`, `src/mind_mem/mcp/tools/memory_ops.py`.
- **Graph:** `src/mind_mem/knowledge_graph.py`,
  `src/mind_mem/edge_grounded_answer.py`.
- **Integration:** `src/mind_mem/hook_installer.py`, `install.sh`, `hooks/`,
  `docs/client-integrations.md`, `docs/review.md`.
- **Tests:** `tests/test_recall_admissibility.py`,
  `tests/test_indexed_namespace_acl.py`, `tests/test_quarantine_redteam.py`,
  `tests/test_governed_write_paths.py`.

### Recorded searches

Checked against the checkout at the pinned revision. Under macOS `grep`, `-E` is needed for `|` to mean alternation.

- `rg -n -i 'valid_from|valid_until|validfrom|validuntil|valid_to\b|bitemporal|bi-temporal|ValidFrom:|ValidUntil:' -g '!CHANGELOG.md' .` — edge fields in `knowledge_graph.py` and `edge_grounded_answer.py`, a `ValidUntil` mapping in `SPEC.md`, and project documents; `ContentValidFrom` in `content_lifecycle.py`, a freshness date, and `valid_from` on v4 revisions in `v4/block_versioning.py`, the approval time; also edge proposals in `edge_proposal_claim.py`; no block-level valid-time field.
- `rg -c -i 'tombstone' .` — `tombstoned` is a block status written by `derivation_closure.py` and read by `admissibility.py`, `sqlite_index.py`, `erase_door.py` and `derivation_sources.py`, plus 87 test files and the docs.
- `rg -n -i 'erased_hash|denylist|blocklist|rejected_values|suppress' src/mind_mem/fact_slots.py src/mind_mem/capture.py src/mind_mem/corroboration.py src/mind_mem/intel_scan.py` — one hit, `intel_scan.py:359`, which skips a contradiction finding between composable decisions; no value-keyed refusal list on a write path.
- `rg -n '"append_block"|append_block' --type py src/mind_mem` — writers in `closed_slots.py` and `importers/quarantine.py`; nothing reads `SIGNALS.md` into one.
- `rg -n 'MIND_MEM_SCOPE' -g '!tests/**' -g '!CHANGELOG.md'` — read in `observability.py`, `acl.py` and `review_queue.py`; set to admin only in `docs/client-integrations.md:476`, the shipped skill and its references, and the security review documents.
- `grep -n -E 'SCOPE|isatty' src/mind_mem/apply_engine.py` — no match.
- `rg -n 'isatty' src/mind_mem/review_cli.py src/mind_mem/review_batch.py src/mind_mem/review_session.py src/mind_mem/review_queue.py src/mind_mem/approval_identity.py` — no match.
- `rg -n -i 'hash_chain|evidence_chain|EvidenceChain' src/mind_mem/_recall_core.py src/mind_mem/hybrid_recall.py src/mind_mem/admissibility.py` — no match.
- `grep -rliE 'arxiv|bibtex|@article|@misc|doi\.org' . --exclude-dir=.git` — `SPEC.md` (a field description), lint rules in `scripts/public_text_rules.py` that reject non-synthetic arXiv ids, tests, scripts and `train/build_model_card.py`; no citation of a paper describing this system, and no `CITATION.cff`.

## History

**2026-12-25** — [`3c48c5a38855aa76d5372e526c98ae1c39eebcb4`](https://github.com/star-ga/mind-mem/commit/3c48c5a38855aa76d5372e526c98ae1c39eebcb4) — re-pinned at the head of `main`, 1,107 commits past the previous pin. The five marks hold. Three published claims went stale and were corrected in place. Superseded, revoked and other dead statuses are ranked below every live hit by default, not served beside their successor (section 6). Approval refuses an unnamed approver and the proposer, so of the three routes around review only the operator shell door remains (section 9). An erase tombstones every derived block, which section 4 describes and the `tombstone` bullet withholds the mark against. Three new paired tests are cited (section 10). Line citations re-mapped; two recorded searches were wrong at the old pin too, a `grep` with an unmatchable `\|` and a validity summary missing two fields. Screened first: six auto-run surfaces, `.gemini/settings.json` new; two dependency files in the cooldown. Nothing installed, built or run.

**2026-09-26** — [`ddcd7c01ca902e466f05b6861c06f49c3ec4e47a`](https://github.com/star-ga/mind-mem/commit/ddcd7c01ca902e466f05b6861c06f49c3ec4e47a) — first reading, at the head of `main`, a commit dated 24 September 2026. Five marks: `trust_state`, `scope_enforced`, `audit_log`, `human_review`, `negative_eval`. Screened before reading: 5 auto-run surfaces (`.cursorrules`, `.githooks/pre-commit`, `.github/copilot-instructions.md`, `hooks/` and `hooks/hooks.json`), 7 build-time execution points, 7 dependency files inside the cooldown — every file in the depth-1 clone dates to the tip — and 3 unpinned surfaces; `AGENTS.md`, `CLAUDE.md`, `.cursorrules` and `AUDIT_FINDINGS_FOR_CLAUDE.md` treated as data. Nothing installed, built or run.
