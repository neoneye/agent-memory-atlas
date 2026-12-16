---
title: "Continuity Plane"
eyebrow: "A project record for coding agents whose remembered preferences and lessons wait as candidates until adopted"
description: "A local Python project record for Claude Code and Codex: handoffs, lessons and member memory that enters a session only after adoption."
root: ../..
page_kind: system
source_name: "skyhua0224/continuity-plane"
source_url: https://github.com/skyhua0224/continuity-plane
archive_name: "skyhua0224--continuity-plane"
revision: 5f83be1d7da00821a43c8899de643e3ac73447a3
revision_url: https://github.com/skyhua0224/continuity-plane/commit/5f83be1d7da00821a43c8899de643e3ac73447a3
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with pyproject.toml and NOTICE; LICENSE.zh-CN.md is an explanatory note that defers to the English text; no rider"
size: "109,120 lines of Python in 172 modules under continuity_plane; the memory core is controller_memory.py (563 lines), controller_memory_cli.py (226), controller_session.py (364), the handoff and lessons in project_context.py (992), and the typed State store sqlite_state_store.py (1,645)"
activity: "55 commits from 9 August to 10 December 2026, 52 of them by SkyHua under two names; version 0.1.0a51"
tests: "96 unittest modules with 1,513 test functions (40,327 lines) under tests/, run by CI on Ubuntu with Python 3.12, plus a Windows subset"
capabilities: "trust_state, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "controller memory, member-private records injected by controller start | continuity_plane/controller_memory.py:93-148 (`remember`), :151-177 (`decide`), :180-216 (`records`), continuity_plane/controller_session.py:200-204, :285-292 (`start`) | every record is written `candidate`; `decide` moves it to `approved` or `revoked`; `records` drops revoked rows always and candidates unless a lister asks, and controller start calls it without that flag, so only approved, unexpired records with an active consent reach the packet. Limits: the repository copies made by `memory share` are injected by `shared_records` with no status read, and revoking the private record leaves them in place | tests/test_controller_memory.py:68-78, :103-117, :220-237, :239-254"
  scope_enforced: "controller memory, `records` on the controller start path | continuity_plane/controller_memory.py:180-189 (`records`), :59-66 (`directory`) | each record stores `owner` and `project_id` (null for private-global), and `records` keeps a row only when the owner equals the resolved member and the project is null or the caller's. The store is also partitioned on disk by a hash of OS user id and member. Limits: the member name is caller-chosen, from `--member`, CONTINUITY_MEMBER or the login name, and the code says it is not authentication; handoffs, lessons and vocabulary are partitioned by project directory with no predicate | tests/test_controller_memory.py:68-78"
  audit_log: "typed State, the SQLite store of Works, claims, decisions, constraints, evidence and ideas | continuity_plane/sqlite_state_store.py:186-214 (`state_events`, `state_events_no_update`, `state_events_no_delete`), :905-925 (`commit_event`) | every State commit inserts one event with revision before and after, the previous event's SHA-256 and its own, and the snapshot is checked against a replay of the events before the insert; triggers abort any UPDATE or DELETE on the table. Writers: `continuity init`, `decision add --apply`, `constraint add --apply` and the agent's `continuity_work_complete` and `continuity_work_transition` tools, which run the CLI. Limits: controller memory, handoffs and lessons are outside it; controller memory keeps one JSON file per record revision under history/, written by replace rather than append | tests/test_public_contracts.py:98-155"
  negative_eval: "controller memory, `records` and the controller start packet | tests/test_controller_memory.py:68-78, :103-117, :220-237, :239-254, :341-370 | exact-list assertions over populated stores: a candidate is absent from `records` while the candidate listing returns it; after adoption, project other and member bob get [] while sample and alice get one row; an approved note whose consent is revoked returns []; a consented native note is absent from the start packet's memory; a public-only start for bob returns no memory | the same file"
stack_storage: "sqlite, postgres, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A member-private record of kind preference, decision, lesson, constraint or reference, up to 8 KiB of text with a source string, scope private-project or private-global, a status and an optional expiry. Beside it: a per-project controller handoff (plan, next action, pending decisions), append-only lessons, vocabulary aliases, rules, and typed State Works, decisions, constraints and evidence"
  storage: "JSON files under ~/.local/share/continuity: private-memory/{hash of OS uid and member}/records.json with history/{id}/{revision}.json, profiles and consents; projects/{id}/project-context.json for handoff and lessons, with controller-handoffs/{revision}.json; changes.jsonl. Typed State in .continuity/state.sqlite3, or an optional PostgreSQL adapter. Shared knowledge as content-hashed JSON in the repository's .continuity/knowledge"
  retrieval: "No ranking. Controller start takes every approved, in-scope, unexpired record, newest first, optionally narrowed by a case-folded substring over the record's JSON, and appends records until a byte budget is reached. Lessons give the two most recent; vocabulary matches normalised aliases in a dispatch body"
  write: "Explicit only: memory note from the CLI, or continuity_plan when the server sets CONTINUITY_PRIVATE_MEMORY_MCP=1; consented Claude or Codex note files re-read at every controller start as candidates; handoff write by the controller holding the project lease; lesson add"
  update_delete: "A record is replaced only with its current revision and returns to candidate; adopt and revoke need the current revision and a reason; expiry hides a record; revoking a consent hides every record ingested under it. Nothing deletes a record or a history file. Lessons cannot be changed, only followed by a new id"
  scoping: "Records filtered on owner and project_id inside a per-member directory; private-global records cross projects for one member; handoffs, lessons and vocabulary are one file per project; shared knowledge is per repository and carries no member"
  integration: "Claude Code, Codex and Antigravity plugins: hooks on session start and compaction inject the handoff summary; the continuity MCP server runs the CLI in-process for typed tools plus continuity_plan; memory reaches a session when the controller runs controller start"
  background: "None for memory. Native-note refresh runs inside each controller start; worker supervision and notifications are separate processes"
  trust: "Candidate, approved and revoked as a field, filtered on the start path; adoption records a reason and the literal basis operator-declared, and no actor. Every packet states that current host and user instructions win and memory grants no authority"
  strengths: "A candidate tier that the start packet cannot read; native notes ingested only from exact consented files through no-follow descriptors; a byte budget that fails closed rather than truncating; one history file per record revision; a hash-chained State event table guarded by triggers"
  risks: "memory adopt sits in the same operation table as memory note and opens to the agent with one environment variable; shared knowledge files are injected with no status check and outlive revocation; editing a revoked native note brings it back as a candidate; the README's measured comparison cites a tool not in the tree"
---

## 1. Executive Summary

Continuity Plane is a local Python tool that gives Claude Code, Codex and
Antigravity agents a project record outliving the chat: task cards, worker
runs, a controller handoff, lessons and member-private memory. The memory
layer's notable part is a candidate tier with teeth. Every remembered
preference or lesson, including notes imported from Claude's or Codex's own
memory files, is written `candidate`. Only `approved`, in-scope, unexpired
records reach the controller start packet, and a test pins each exclusion. The
weak part is who approves. `memory adopt` records a reason and no actor, and
sits in the same operation table as `memory note`. Repository copies of a
record are injected with no status check at all.

Most of the 109,120 lines are not memory. Worker dispatch, quota routing, an
owner channel over Telegram, a web board, a code index and an optional typed
State service with claims and checkpoints make up the bulk. This report reads
the memory paths fully and the typed State store's event table, and says
where it stopped.

## 2. Mental Model

Four kinds of thing outlive a session. Only one has a belief lifecycle.

**A controller memory record** is a short text of kind `preference`,
`decision`, `lesson`, `constraint` or `reference`, owned by one member
(`continuity_plane/controller_memory.py:33-34`). It is born `candidate`
(`:129`). A person or agent runs `memory adopt` or `memory revoke` with the
current revision and a reason, which sets `approved` or `revoked` and stamps
`adoption_basis` with the literal *"operator-declared; not external-action
authorization"* (`:151-177`). A record stops being used when it is revoked,
when its `expires_at` passes, or when the consent it was imported under is
revoked (`:190-208`). Replacing its text returns it to `candidate` (`:119-130`).

**A native note** is a Markdown or text file in the member's Claude or Codex
profile that the member granted by exact path (`:355-430`). Every controller
start re-reads it and writes it as a `candidate` lesson keyed on consent and
file, skipping the write when the content hash matches the stored one
(`:468-537`, `:540-563`). An edit to the file therefore sends an approved note
back to review, and also turns a revoked one back into a candidate.

**The controller handoff** is a declaration, not a belief: plan, next action
and pending decisions, revisioned per project and written by whoever holds the
controller lease (`continuity_plane/project_context.py:559-681`). It carries no
status. The start packet flags it stale after two days and lists commits since
(`continuity_plane/controller_session.py:53`, `:102-146`).

**Lessons and vocabulary** are append-style notes. A lesson cannot be edited;
a changed lesson needs a new id (`project_context.py:521-526`). A vocabulary
alias carries `candidate` or `confirmed`, and both are sent to workers with the
label attached (`continuity_plane/vocabulary_memory.py:120`,
`continuity_plane/collaboration_workflow.py:233-242`).

```mermaid
%% caption: Controller memory waits as a candidate until adopted; the start packet reads only approved records, while repository copies and edited native notes take other doors
flowchart TD
  note["memory note<br/>CLI, or continuity_plan<br/>when the MCP flag is set"]
  nat["Consented Claude or<br/>Codex note file"]
  nat --> ingest["Re-read at every<br/>controller start;<br/>skip if hash unchanged"]
  note --> cand["candidate<br/>one history file<br/>per revision"]
  ingest --> cand
  cand --> adopt{"memory adopt or revoke<br/>revision + reason,<br/>no actor recorded"}
  adopt -->|"approved"| ok["approved"]
  adopt -->|"revoked"| rev["revoked"]
  rev -.->|"source file edited"| ingest
  ok --> filt{"records: owner, project,<br/>expiry, consent active"}
  filt --> pkt["controller start packet<br/>byte budget, fails closed"]
  ok --> share["memory share writes<br/>.continuity/knowledge<br/>id.hash.json"]
  share --> repo{"shared_records:<br/>hash name and expiry,<br/>no status read"}
  repo --> pkt
```

## 3. Architecture

A single Python package, `continuity-plane` on PyPI, with a `continuity` CLI
(`continuity_plane/cli.py`, 8,508 lines), two
stdio MCP servers (`continuity-mcp`, `continuity-search-mcp`) and host hooks.
The MCP server runs CLI operations in-process through one allowlisted table,
`OPERATIONS` (`continuity_plane/planning_api.py:13-28`, `:933-941`).

Collaboration data lives under `~/.local/share/continuity`, or
`CONTINUITY_DATA_ROOT` (`continuity_plane/collaboration_registry.py:68-75`):
per-project JSON documents and a `changes.jsonl` journal, and a
`private-memory/<sha256>` directory per OS user and member
(`controller_memory.py:59-66`). Typed State, the optional authoritative layer
for Works, claims, decisions, constraints and evidence, is SQLite at
`.continuity/state.sqlite3` in the repository
(`continuity_plane/templates/project.yaml:5-7`), with a PostgreSQL adapter.
Writes are atomic replace with fsync, under a sidecar lock file
(`collaboration_registry.py:93-134`, `:185-194`).

### Deployment and ergonomics

Nothing has to run besides the CLI. `pipx install continuity-plane` and one
`collaboration register` set a project up; the plugins add hooks and MCP. No
API key is needed to store anything, and the memory files are pretty-printed
JSON a person can read and repair. Typed State needs `continuity init` and is
not required for cards, handoffs or memory. PostgreSQL, webhook delivery and
the TUI are optional extras.

## 4. Essential Implementation Paths

- **Capture.** `memory note` → `controller_memory_cli.command` →
  `remember`, which validates id, kind and scope, rejects credential
  assignments, refuses a replacement without the current revision, writes the
  revision to `history/<id>/<rev>.json`, then replaces `records.json`
  (`controller_memory_cli.py:121-133`, `controller_memory.py:93-148`). Native
  notes: `memory grant` → `consent`, then `ingest` or the automatic
  `refresh_consents` (`controller_memory.py:355-430`, `:468-563`).
- **Adoption.** `memory adopt|revoke` → `decide`
  (`controller_memory_cli.py:155-163`, `controller_memory.py:151-177`).
- **Retrieval and injection.** `controller start` →
  `controller_session.start`: effective profile, native refresh, handoff,
  `records`, then `shared_records`, packed under a byte budget; a packet that
  does not fit returns `needs-expansion` with no memory and refuses an
  acknowledgement (`controller_session.py:164-364`).
- **Sharing.** `memory share` exports an approved private-project record to
  `.continuity/knowledge/<id>.<hash16>.json`, opened `x` so it is never
  overwritten (`controller_memory.py:219-272`).
- **Handoff.** `continuity_handoff_write` → `handoff`, behind the controller
  lease, with one history file per revision
  (`continuity_plane/agent_tools.py:107-114`, `project_context.py:577`,
  `:666-675`). The SessionStart hook injects `handoff_summary` and, for a
  controller, the `controller start` command line
  (`continuity_plane/lifecycle.py:639-664`).
- **Typed State.** CLI or MCP → `StateMCPService.call_tool` →
  `SQLiteStateStore.commit_event` (`continuity_plane/sqlite_state_store.py:804`,
  `:905-925`).
- **Tests.** `tests/test_controller_memory.py` (561 lines) covers the memory
  core; `tests/test_public_contracts.py` covers the State event commit.

## 5. Memory Data Model

A controller record holds `record_id`, `kind`, `text`, `source`, `scope`,
`project_id`, `owner`, `status`, `revision`, `updated_at` and `expires_at`,
plus `reason` and `adoption_basis` after a decision and `consent_id` and
`content_sha256` when imported (`controller_memory.py:121-133`, `:161-167`,
`:500-515`). The whole store is one JSON document capped at 2 MiB; a write
past it is refused (`:136-139`).

Scope has two values. `private-project` stores the project id;
`private-global` stores null and is visible from every project for that
member (`:127`, `:186-189`). A profile is separate: seven workflow fields,
merged global, then repository defaults, then personal, with repository
`locked_fields` winning and conflicts reported (`:299-352`).

The only time fields are `updated_at` and `expires_at`. Typed State has richer
vocabularies: decisions `proposed`, `accepted`, `rejected`, `reverted`,
`superseded`; evidence validity `candidate`, `verified`, `stale`, `rejected`
(`continuity_plane/typed_state.py:300`, `:311`). `decision add` lets the
caller pass `--record-status accepted` at creation (`cli.py:6662-6665`).

## 6. Retrieval Mechanics

There is no search engine for memory. `records` walks every record in the
member's store, applies the owner, project, status, expiry and consent
filters, and an optional case-folded substring over the record's whole JSON,
then sorts newest first (`controller_memory.py:180-216`). Controller start
appends each record's id, kind, text and revision until the next one would
pass the budget, and reports `memory_omitted` (`controller_session.py:285-303`).
Status and source are not in the packet, which is consistent: only approved
records get there.

The packet is pulled, not pushed. The SessionStart hook gives a controller the
command to run, and memory arrives only when the agent runs it
(`lifecycle.py:653-664`). A worker's dispatch reads only the repository
profile from the memory module, with `include_private=False`
(`collaboration_workflow.py:192-201`). It receives rules, the two latest
lessons, and up to six vocabulary entries whose aliases match its task text
(`collaboration_workflow.py:233-242`,
`continuity_plane/collaboration_packet.py:179`).

## 7. Write Mechanics

Every write is explicit and synchronous: a JSON replace under a file lock, no
model call. A note is retrievable as soon as it is adopted. Native notes are
re-read on every controller start, bounded at 32 files of 64 KiB each per
consent, so the cost scales with consented files rather than history
(`controller_memory.py:376`, `:454-455`). No background pass rewrites the
store.

Native intake narrows every step of the read. The grant takes exact
paths under the provider's profile directory and refuses names matching
`auth`, `credential`, `secret`, `token`, `session`, `rollout`, `history`,
`settings` or `config` (`:392-409`). The read walks each path component with
`O_NOFOLLOW` directory descriptors, requires a regular file, and refuses one
that changed during the read (`:433-465`). Revocation is re-checked under the
lock before any candidate is published (`:487-493`).

Deduplication is per record key. A note text that appears in two consented
files becomes two candidates.

## 8. Agent Integration

The agent's surface is the `continuity` MCP server, whose instructions say
*"Prefer these tools over the CLI"* (`agent_tools.py:27`). Typed tools cover
cards, dispatch, reports and handoffs; everything else goes through
`continuity_plan(action=…)`, whose description lists *"decisions, memory"*
(`planning_api.py:1141-1142`).

Memory operations on that tool are refused unless the server's environment
sets `CONTINUITY_PRIVATE_MEMORY_MCP=1`, and then only for the configured
member (`planning_api.py:1355-1374`). No shipped plugin configuration sets it
(`integrations/claude/continuity-plane/.mcp.json`). With the flag on, the same
tool carries `memory.note` and `memory.adopt`. The CLI carries both with no
flag, and the SessionStart hook hands a controller agent a `continuity` CLI
command to run (`lifecycle.py:653-664`).

## 9. Reliability, Safety, and Trust

**Trust state.** The candidate tier is real and the read path honours it, so
`trust_state` is earned on controller memory. The approval is not a review
gate. `decide` takes no actor and checks no channel, and a search of the
memory modules for `isatty` returns nothing (Recorded searches). An agent that
wrote a note can adopt it through the CLI, or through `continuity_plan` once
the flag is set. `human_review` is withheld on that test: the producing agent
can be the actor that clears the review.

**Shared knowledge outlives its source.** `shared_records` injects every
`.continuity/knowledge/*.json` whose file name matches its content hash and
whose expiry has not passed (`controller_session.py:13-50`). It reads no
status and does not check that the file is committed. `decide` never touches
the directory, so revoking the private record leaves the repository copy in
every later packet. Any writer of the working tree can add a record the same
way, which the project's own docstring places outside its boundary: *"OS
permissions/sandbox remain the security boundary for agents running as the
same operating-system user"* (`controller_memory.py:3-4`).

**One record, two copies.** A shared record is injected from both the private
store and the repository, and the test asserts two memory entries for one
record (`tests/test_controller_memory.py:325`).

**Revocation and native notes.** A revoked native note stays revoked only
while its file is byte-identical. On any edit, `ingest` writes a fresh
`candidate` over it with revision plus one (`controller_memory.py:497-515`).
That is the nearest thing here to a value-keyed refusal. The key is the
consent and file, the value check is the last content hash, and the same text
under another consent or file is a new candidate. `tombstone` is withheld.

**Audit.** The typed State event table is the system's append-only record:
hash-chained, replay-checked before insert, with `BEFORE UPDATE` and
`BEFORE DELETE` triggers that abort (`sqlite_state_store.py:186-214`,
`:870-925`). Its writers include the agent's `continuity_work_complete` and
`continuity_work_transition` tools (`continuity_plane/codex_mcp_server.py:1454-1460`).
Controller memory is not in it. Its own history is one file per record
revision, written by atomic replace, which nothing in the tree deletes and
`memory history` lists (`controller_memory_cli.py:184-195`). Consent and
profile changes keep no history.

**Declared and unwired.** `HumanGovernanceFacade`, a transport-neutral entry
for promotion approvals and correction protections, is named nowhere outside
its own module (`continuity_plane/human_governance.py:571`). The State
service registers `context.idea.capture`, `context.idea.review` and the
correction-protection tools, and no CLI verb, agent tool or test names them
(`continuity_plane/state_mcp.py:71-74`). A correction protection is keyed on
Work ids and scope refs, so it freezes work rather than refusing a value
(`continuity_plane/idea_review.py:592-635`, `:706-777`).

**Bitemporal.** Withheld. Controller memory has `updated_at` and
`expires_at`. Assertion provenance carries `valid_at` on evidence and
`valid_until` on the assertion, a freshness window rather than a fact's
validity time (`continuity_plane/assertion_provenance.py:41`, `:53`,
`:318-321`).

## 10. Tests, Evals, and Benchmarks

`tests/test_controller_memory.py` holds the memory suite, and its negatives
are populated. The first case asserts a candidate is absent from `records`
while the candidate listing returns it, then that project `other` and member
`bob` see nothing while `sample` and `alice` see one row (`:68-78`). Others
pin revocation and expiry (`:103-117`), a revoked consent hiding an approved
import (`:220-237`), a native candidate absent from the start packet
(`:239-254`), and a public-only start reading no private memory (`:341-370`).
`negative_eval` is earned on these. No case covers a revoked native note
whose file is then edited, or a revoked record that was shared.

The State event commit has one revision-guard test
(`tests/test_public_contracts.py:98-155`). No test exercises the
append-only triggers.

There is no paper. The README's "Measured: with and without" table names
`tools/run_value_eval.py` as its method; no `tools/` directory is in the
tree. `benchmarks/reference-results.json` holds aggregate percentages from a
*"single-machine observational reference"* with three samples per arm, and
`docs/benchmarks.en.md` calls them historical. I ran nothing.

## 11. For Your Own Build

### Steal

- **Write every memory as a candidate and read only approved ones on the
  path that assembles context.** Keep the unfiltered list behind an explicit
  flag a person uses.
- **Import another tool's memory files by exact consented path,** walking
  components with no-follow descriptors, and re-check consent under the lock
  before publishing.
- **Send an approved import back to review when its source changes.** Key the
  skip on a content hash.
- **Fail closed on the context budget.** Return `needs-expansion` and refuse
  an acknowledgement rather than truncating required context silently.
- **Enforce append-only in the database,** with triggers and a hash chain,
  not in the application alone.

### Avoid

- **An approve verb in the same table as the write verb.** Gating the table
  with an environment variable moves the decision to whoever configures the
  server.
- **A second door into the context packet that skips the status check.**
  Exported copies should carry the status and be checked against the source on
  read, or revocation should reach them.
- **Overwriting a revoked record on re-import.** Keep the refusal keyed on the
  content, not on the last status of one file.

### Fit

This is coordination software for one developer or a small team running
several coding agents, with memory as a careful side room. The memory store
is small, private by default and human-readable. It suits a user who will
actually run `memory adopt` and read what they adopt. It does not suit anyone
needing recall over a large corpus, since there is no search. Anyone running
untrusted agents as the same OS user should read the project's own boundary
statement first, because the approval and the shared folder both assume a
cooperative agent.

## 12. Open Questions

- Is `.continuity/knowledge` meant to be read only from committed files, and
  should `decide` remove or mark the shared copy on revoke?
- Should a revoked native note stay revoked across edits?
- Will `HumanGovernanceFacade` and the idea tools get an entry point, and
  would promotion approval then carry a verified actor?
- Where is `tools/run_value_eval.py`, and which commit produced the README's
  measured table?

## Appendix: File Index

- **Controller memory:** `continuity_plane/controller_memory.py`
  (`remember`, `decide`, `records`, `share`, `profile`, `effective`,
  `consent`, `ingest`, `refresh_consents`),
  `continuity_plane/controller_memory_cli.py`.
- **Context assembly:** `continuity_plane/controller_session.py` (`start`,
  `shared_records`, `capture`), `continuity_plane/lifecycle.py`.
- **Handoff, lessons, vocabulary:** `continuity_plane/project_context.py`
  (`handoff`, `add_lesson`, `lessons`), `continuity_plane/vocabulary_memory.py`,
  `continuity_plane/collaboration_workflow.py`.
- **Agent surface:** `continuity_plane/planning_api.py` (`OPERATIONS`,
  `handle_tool`, `execute`), `continuity_plane/agent_tools.py`,
  `continuity_plane/codex_mcp_server.py`.
- **Typed State:** `continuity_plane/sqlite_state_store.py`,
  `continuity_plane/typed_state.py`, `continuity_plane/idea_review.py`,
  `continuity_plane/human_governance.py`, `continuity_plane/state_mcp.py`
  (registry only).
- **Tests:** `tests/test_controller_memory.py`,
  `tests/test_public_contracts.py`.
- **Not read:** worker dispatch and supervision, quota and routing, the owner
  channel, web board, code index, Gitea backend, the shared work ledger, the
  PostgreSQL adapter, and the State service and event reducer beyond the
  table, commit path and the tool registry.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
empty result was paired with a control the pattern ought to hit.

- `git grep -n -E 'HumanGovernanceFacade' -- .` — `human_governance.py:571` and its `__all__` entry at `:786`; no other file.
- `git grep -n -E 'context\.idea\.(capture|review)' -- . ':!continuity_plane/state_mcp.py'` — no match; control `git grep -c -E 'context\.idea\.(capture|review)' -- continuity_plane/state_mcp.py` — 2.
- `git grep -n -E 'PRIVATE_MEMORY_MCP' -- integrations plugins .claude-plugin .agents tests` — no match; control `git grep -c PRIVATE_MEMORY_MCP -- continuity_plane` — `planning_api.py:2`.
- `git grep -n -E 'isatty' -- continuity_plane/controller_memory.py continuity_plane/controller_memory_cli.py continuity_plane/planning_api.py` — no match; control `git grep -c -E 'isatty' -- continuity_plane` — `cli.py:1`, `update_check.py:1`.
- `git grep -n -E 'knowledge' -- continuity_plane/controller_memory.py continuity_plane/controller_session.py` — the module docstring, `share`'s target at `controller_memory.py:252`, and `shared_records`; nothing in `decide`.
- `git ls-files | grep -c run_value_eval` — 0; `git ls-files | grep -c -E '^tools/'` — 0; `git grep -n -l run_value_eval` — `README.md`, `README.en.md`.
- `git grep -n -E 'controller_memory|memory\.records' -- continuity_plane` — imports in `cli.py`, `controller_memory_cli.py`, `controller_session.py`, `dispatch_health.py` (`sha`), `planning_api.py` (`member`) and `collaboration_workflow.py:192` (`effective`); outside its module, `records` is called only from `controller_memory_cli.py` and `controller_session.py`.
- `git grep -n -E 'unlink|rmtree|os\.remove' -- continuity_plane/controller_memory.py continuity_plane/controller_session.py continuity_plane/project_context.py` — no match.
- `git grep -n -i -E 'tombstone|rejected_value|denylist|deny_list' -- continuity_plane` — no match; control `git grep -c -i rejected -- continuity_plane` — matches in `card_todo.py`, `checkpoint.py` and others.
- `git grep -n 'confidence' -- continuity_plane/vocabulary_memory.py continuity_plane/collaboration_workflow.py continuity_plane/collaboration_packet.py` — validation and the label copied into dispatch; no filter.
- `git grep -n -E 'UPDATE state_events|DELETE FROM state_events' -- continuity_plane` — no match; control `git grep -c -E 'INSERT INTO state_events' -- continuity_plane` — `sqlite_state_store.py:2`.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|valid_at|effective_from|effective_at|invalid_at' -- continuity_plane` — `assertion_provenance.py` only.

## History

**2026-12-15** — [`5f83be1d7da00821a43c8899de643e3ac73447a3`](https://github.com/skyhua0224/continuity-plane/commit/5f83be1d7da00821a43c8899de643e3ac73447a3) — first report, at `5f83be1` (the Alpha51 release fix, dated 10 December 2026). Four marks, `trust_state`, `scope_enforced`, `audit_log` and `negative_eval`; `human_review` withheld because the adopting actor is unchecked ([section 9](#9-reliability-safety-and-trust)). Screened before reading: five auto-run surfaces in the Claude plugin manifests, MCP configuration and hooks, no build-time execution, and `pyproject.toml` inside the cooldown with floating dependency ranges. Read with `git grep` and `sed`; nothing installed, built or run.
