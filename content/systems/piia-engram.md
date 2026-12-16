---
title: "Piia Engram"
eyebrow: "A personal identity layer for coding agents, where the agent proposes over MCP and only a local review decides"
description: "A local-first Python MCP server keeping one person's identity, lessons, decisions and playbooks as JSON, with review decided only off the MCP surface."
root: ../..
page_kind: system
source_name: "Patdolitse/piia-engram"
source_url: https://github.com/Patdolitse/piia-engram
archive_name: "Patdolitse--piia-engram"
revision: 3e410439f726457179a1f17135d9061e620e7bbd
revision_url: https://github.com/Patdolitse/piia-engram/commit/3e410439f726457179a1f17135d9061e620e7bbd
analyzed_at: 2026-12-15
licence: "AGPL-3.0-or-later: the unmodified GNU text in LICENSE, agreeing with pyproject.toml, NOTICE and three plugin manifests; no rider; contributions under a DCO sign-off"
size: "89,249 lines of Python in 172 modules under src/piia_engram; the memory core is core.py (3,959 lines), retrieval.py (1,595), knowledge_ops.py (2,115), recall_policy.py (508), tombstones.py (323), review_cli.py (1,408) and mcp_server.py (2,079) with four mcp_tools modules"
activity: "1,089 commits from 18 May to 4 December 2026, all but seven by Patdolitse under two addresses and seven by dependabot; version 4.32.0"
tests: "422 test files with 5,376 test functions (130,338 lines) under tests, run by CI on Python 3.10 to 3.13; conftest.py sets ENGRAM_TEST=1, which turns the audit log off for the suite"
capabilities: "tombstone, trust_state, scope_enforced, audit_log, negative_eval"
capability_evidence:
  tombstone: "owner store — insert path for lessons, decisions, playbooks and identity proposals | src/piia_engram/tombstones.py:1-18, :207-220, :256-287, src/piia_engram/core.py:2249-2306, :2308-2340 | lookup, _insert_guard, _archive_with_reject | tests/test_dedup_candidates.py:461-482. An Owner reject of a staged row appends a record holding the SHA-256 of the normalised claim and its project scope; every lesson and decision insert, batch writes included, is refused as rejected_before on a match. Only the local review, its backfill and the isolated store's Owner veto write one; untombstone is a local CLI verb. A row auto-verified and later archived gets no tombstone, only the revocable duplicate_retired check"
  trust_state: "owner store — recall policy | src/piia_engram/recall_policy.py:190-242, src/piia_engram/retrieval.py:921-931, :1105-1112, src/piia_engram/context.py:1583-1584 | _review_state, classify, trusted_only | tests/test_recall_eligibility_matrix.py:313-345. Stored tier staging or verified and status active, outdated, rejected or superseded, derived into memory_state staging, verified, rejected, deprecated; auto-injected context takes trusted rows only and search returns pending rows in a separate labelled group on request"
  scope_enforced: "owner store — read paths for lessons, decisions, playbooks and contexts | src/piia_engram/core.py:1182-1193, src/piia_engram/retrieval.py:943-962, src/piia_engram/hooks/prompt_recall.py:220-239 | _entry_visible_for_project, search_knowledge, _project_scope | tests/test_project_memory_boundary.py:23-47. The project id stored on a row is compared with the caller's project_folder on every read; no folder reads global rows only. The folder is the caller's argument"
  audit_log: "owner store — audit.log | src/piia_engram/audit.py:69-119, src/piia_engram/core.py:312-315 | AuditLogger.log | none. audit.log is a JSON-lines file opened in append mode, on by default, with write, refused, tier_change and version_snapshot entries naming the item; the review CLI and window add attributed receipts. Limits: ENGRAM_AUDIT=0 and ENGRAM_TEST=1 turn it off, and at 16 MB it is renamed to audit.log.1, replacing the previous generation (src/piia_engram/file_safety.py:33-41)"
  negative_eval: "owner store — project-scoped search, resume brief and recent context | tests/test_project_memory_boundary.py:23-47, :77-137 | search_knowledge, get_resume_brief | the other project's lesson is asserted absent from a result that also holds the global lesson, and from the global read"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A lesson (summary, detail, domain, applies_when), a decision (question, choice, reasoning), a playbook of steps, identity sections (profile, preferences, work style, trust boundaries, quality standards), project snapshots and session checkpoints"
  storage: "Plain JSON and JSON-lines under ~/.engram: identity, knowledge (lessons.json, decisions.json, relations.json, tombstones.jsonl, an overflow archive), playbooks, projects, contexts, behind a per-directory portalocker lock; an optional rebuildable SQLite FTS5 and sqlite-vec index"
  retrieval: "Weighted token overlap with CJK n-grams and aliases by default; with ENGRAM_SEARCH=hybrid, FTS5 and optional FastEmbed vectors fused by RRF; every path classifies rows through one recall policy and a project-visibility predicate"
  write: "Agent writes through MCP add_lesson, add_decision, memory_store and wrap_up_session; a keyword risk classifier sends high-risk text to staging and auto-verifies the rest unless ENGRAM_APPROVAL=strict; opt-in hooks spool transcripts and extract to staging only"
  update_delete: "A content edit keeps the prior body as an immutable snapshot and bumps the version; archive sets status outdated; an Owner reject of a staged row appends a hash-keyed tombstone; no verb deletes a lesson or decision row"
  scoping: "One store per user; rows carry a project id derived from the folder, filtered on every read, with unscoped rows global; governance trust grants per client are opt-in with ENGRAM_GOVERNANCE=1"
  integration: "A stdio or SSE MCP server with 59 tool definitions, setup that writes MCP client configs after a confirm, Claude Code, Codex and Cursor hooks for session start, per-prompt recall and stop, a CLI, a local review window and a loopback web dock"
  background: "None by default; wrap_up_session runs extraction, snapshot, daily log and a review-suggestion pass synchronously; an opt-in spool drained by a server thread or an offline processor; daily telemetry and update check on by default"
  trust: "staging, verified, rejected, deprecated as stored tier and status; auto-injected context and the resume brief take trusted rows; the per-prompt hook takes only rows carrying a local Owner review stamp bound to the current content version"
  strengths: "A decide boundary derived from the dispatcher rather than an argument; a value-keyed tombstone checked on every insert route; one recall policy shared by every reader; a review stamp that expires when the content is edited; synthetic-fixture negative tests for project isolation"
  risks: "The default admission is a substring classifier that auto-verifies everything it does not flag; verified means accepted by that policy; the local review is not isolated from an agent's shell; the audit log is opt-out, keeps two 16 MB generations and is off in tests"
---

## 1. Executive Summary

Piia Engram is a local-first MCP server in Python that keeps one person's
identity, lessons, decisions and playbooks as JSON files, shared by Claude
Code, Codex, Cursor and other clients. The notable part is where approval
lives: the server stamps each MCP call's origin itself, and every verb that
would approve, reject or promote a pending row refuses under that origin.
Rejection writes a hash-keyed tombstone that every insert checks. The weak
part is the default admission: a substring classifier decides what waits, and
everything it does not flag is written as `verified`.

The project calls itself an identity layer above other tools' memories, not
an agent memory database. Approval is the product's argument, and the code
carries it through three layers of trust. The stored tier says whether a row
may be recalled at all. The recall policy says which reader sees it. A
version-bound review stamp says whether a person actually looked
(`src/piia_engram/recall_policy.py:318-349`). No language model runs inside
the system: extraction from session summaries is sentence splitting and a
quality gate (`src/piia_engram/context.py:784-810`).

**Licence.** AGPL-3.0-or-later, the unmodified GNU text, with every manifest
agreeing. The clause that changes what a reader may do is §13: the server
ships an SSE transport (`src/piia_engram/mcp_server.py:1707-1708`), so an
operator who modifies it and serves it to users over a network must offer
them the corresponding source. The README states that no separate commercial
licence exists (`README.md:884`). Contributions are taken under a DCO
sign-off, not a CLA.

## 2. Mental Model

A memory is a claim the user or an agent proposes about how the user works:
a lesson, a decision with its reasoning, a playbook, or a change to an
identity section. It becomes a belief through admission, and stops being one
by archive, rejection, supersession or an edit that outdates its review.

**Admission.** A new lesson or decision passes `_insert_guard` first: an
Owner tombstone on the same normalised claim refuses it as
`rejected_before`, and a retired copy in the same file refuses it as
`duplicate_retired` (`src/piia_engram/core.py:2249-2306`). Then
`_apply_write_risk_gate` assigns the tier. Under `ENGRAM_APPROVAL=strict`
every new write is `staging`. Otherwise text the classifier rates `high`, a
credential value or a destructive or publishing command, is `staging`, and
everything else is `verified` (`src/piia_engram/core.py:1335-1399`). The MCP
write tools strip any tier or approval field an agent supplies
(`src/piia_engram/mcp_tools_write.py:311-314`). Identity changes over MCP
are always proposals (`src/piia_engram/core.py:927-928`), and so are
revisions that supersede an existing row and edits to an approved playbook.

**Decision.** A staged row leaves `staging` only through the local review:
`engram review` in a terminal or the `piia-engram-review` window. Approve
promotes it and stamps an Owner confirmation with the reviewed version;
reject writes the tombstone and archives the row
(`src/piia_engram/staging_review.py:246-261`). Over MCP the same verbs answer
`local_review_only` and write nothing
(`src/piia_engram/review_boundary.py:21-66`).

**States that withhold.** `memory_state` is derived from the stored tier and
status into `staging`, `verified`, `rejected` or `deprecated`. The recall
policy maps rows to `trusted`, `pending`, `superseded`, `archived` or
`withheld`, and context the agent receives unasked carries `trusted` only
(`src/piia_engram/recall_policy.py:1-27`). `verified` means accepted by a
person or by the default policy, and the trust document says so.

**Death.** Nothing deletes a lesson or decision row. Archive sets `outdated`;
a content edit keeps the old body as a snapshot with `status: superseded`;
capacity moves retired rows to an overflow archive file
(`src/piia_engram/capacity.py:1-18`). Lifecycle decay is a proposal report
that never mutates (`src/piia_engram/lifecycle.py:1-24`).

```mermaid
%% caption: the risk gate decides what waits, only the local review decides a waiting row, and a reject becomes a hash-keyed refusal on the next insert
flowchart TD
  w["Agent write over MCP<br/>add_lesson, memory_store,<br/>wrap_up_session"]
  w --> g{"_insert_guard:<br/>claim hash matches<br/>a tombstone?"}
  g -->|"yes"| refused["rejected_before<br/>nothing written"]
  g -->|"no"| risk{"Risk gate:<br/>strict mode or<br/>high-risk text?"}
  risk -->|"no"| ver["tier verified<br/>auto-absorbed"]
  risk -->|"yes"| stg["tier staging<br/>pending"]
  stg --> mcpdec["MCP approve, reject,<br/>promote, confirm"]
  mcpdec -->|"origin is mcp"| lro["local_review_only<br/>nothing written"]
  stg --> local["engram review CLI<br/>or review window"]
  local -->|"approve"| rev["verified, Owner stamp<br/>bound to version"]
  local -->|"reject"| tomb["tombstones.jsonl:<br/>h1 of claim, scope"]
  tomb --> g
  ver --> trusted["Resume brief, search:<br/>trusted rows"]
  rev --> trusted
  rev --> hook["Per-prompt hook:<br/>Owner-reviewed only"]
  stg -.->|"search, on request"| pend["Separate pending<br/>group, labelled"]
```

## 3. Architecture

One Python package with two dependencies, `mcp` and `portalocker`. The MCP
server (`src/piia_engram/mcp_server.py`) registers 59 tool definitions across
four `mcp_tools_*` modules and runs over stdio or SSE. A mixin class,
`Engram` in `core.py`, carries storage, the write gate, retrieval
(`retrieval.py`), knowledge operations (`knowledge_ops.py`) and context
assembly (`context.py`, `contexts.py`). The `engram` CLI and setup wizard
live in `setup_wizard.py` and `cli_commands.py`, the review in
`review_cli.py`, `review_interactive.py` and `review_ui.py`.

Everything durable is under `~/.engram` or `ENGRAM_DIR`: `identity/`,
`knowledge/` with `lessons.json`, `decisions.json`, `relations.json`,
`tombstones.jsonl` and `overflow_archive/`, `playbooks/`, `projects/`,
`contexts/` and `audit.log`. Writes take a per-directory `portalocker` lock
and replace files atomically (`src/piia_engram/storage.py:541-560`).
`search_index.db` is a rebuildable SQLite index with FTS5 and, with the
`vector` extra, sqlite-vec and FastEmbed (`src/piia_engram/search_index.py:1-25`).

A second store, `isolated_store.py`, is a separate root for an automated
decision process run under `isolated_store_launch`, with its own
hash-chained receipts outside the root. It never opens the Owner's store.
`worker/` is a Cloudflare Worker that receives telemetry and holds no memory.

### Deployment and ergonomics

`pip install piia-engram && engram setup` detects clients, lists the config
files it will change and writes them after one keystroke. Nothing has to run
besides the MCP server the client starts; storing needs no key and no model.
The store is human-readable JSON and Markdown. Optional extras add the
browser dock, field encryption, vectors and a web reader. A daily usage ping,
daily usage counts and a PyPI update check are on by default, per
`SECURITY.md`; `engram telemetry off` or `DO_NOT_TRACK=1` turns them off.

## 4. Essential Implementation Paths

- **Capture.** `add_lesson` (`src/piia_engram/core.py:2390-2560`) normalises
  scope, stamps provenance from the call's origin, strips system fields,
  runs `_ensure_fields` (risk classification at `:1242-1313`), the risk gate,
  then `_insert_guard` and a three-tier dedup inside the knowledge lock.
  `add_decision` mirrors it at `:3022-3100`. Batch writes call `add_lesson`
  per item (`src/piia_engram/retrieval.py:1350-1381`).
- **Session extraction.** `extract_session_insights` splits a summary into
  sentences and applies a quality gate; `force_staging=True` is the mode the
  opt-in hooks use (`src/piia_engram/context.py:784-810`). Writeback hooks are
  off unless an environment variable enables them and refuse unless staging
  is forced (`src/piia_engram/hooks/writeback_policy.py:15-27`).
- **Retrieval.** `search_knowledge` filters by project visibility and status,
  partitions rows by recall policy and ranks each group separately
  (`src/piia_engram/retrieval.py:830-962`). `get_relevant_lessons` keeps
  `TRUSTED` rows (`:1105-1112`).
- **Context assembly.** The cold-start context and resume brief pass rows
  through `trusted_only` (`src/piia_engram/context.py:1583-1584`,
  `:1680-1685`). The per-prompt hook requires `is_owner_reviewed` as well
  (`src/piia_engram/hooks/prompt_recall.py:278-302`).
- **Correction.** `update_lesson` records an immutable snapshot and a
  `supersedes` edge on content change (`src/piia_engram/core.py:2844-3011`).
  `_archive_with_reject` writes the tombstone first under the knowledge lock,
  for an Owner reject of a staged row (`:2308-2340`).
- **Review.** `batch_review_staging` maps approve to `promote_knowledge` and
  reject to `archive_knowledge` with `_owner_reject`
  (`src/piia_engram/staging_review.py:246-261`). The CLI and the window call
  it with an attribution record of operator, TTY flag, parent process and host
  (`src/piia_engram/review_cli.py:83-95`).
- **Tests.** Project isolation, the local-only review, tombstone refusal and
  the recall eligibility matrix, cited in section 10.

## 5. Memory Data Model

```text
knowledge/lessons.json   [{id, summary, detail, domain, applies_when, project_id, project,
                           tier, status, memory_state, approval_status, approval_required,
                           risk_level, risk_flags, provenance{origin, client_name, source_tool,
                           confirmation_source, owner_reviewed_version, ...}, version,
                           snapshot_of, superseded_by, pinned, access_count, timestamp, ...}]
knowledge/decisions.json same shape with question, choice, reasoning, alternatives
knowledge/tombstones.jsonl {id, kind, scope, h1, h2, hv, rejected_at, via, prior_rejection_id}
knowledge/relations.json supersedes, led_to, implemented_by edges
identity/*.json          profile, preferences, work_style, trust_boundaries, quality_standards
identity/proposals.json  pending identity changes from MCP
```

Scope is `project_id`, a hash of the project folder, with a sanitised
`project` label; a row with neither is global. Provenance records how a row
was written (`mcp`, `cli`, `import`, `local`) and the client's self-reported
name and version, which `update_knowledge` refuses to change. Time is
`timestamp`, `created_at`, `last_updated` and `last_reviewed` in the Owner
store, all record time. The isolated store adds `evidence_as_of` per card and
an event clock in its receipts.

## 6. Retrieval Mechanics

The default search is a weighted token-overlap scorer with CJK n-grams and
alias expansion. `ENGRAM_SEARCH=hybrid` adds FTS5 and, when installed, a
vector arm, fused by reciprocal rank with k=60
(`src/piia_engram/retrieval.py:283-285`, `src/piia_engram/search_index.py:11-21`).
Each group is ranked on its own, so pending and superseded rows never
interleave with trusted ones (`src/piia_engram/retrieval.py:921-931`).

What reaches the model unasked is bounded and filtered twice. The resume
brief and cold-start context cap each section and report what a budget
dropped by id and section, without content. The per-prompt hook shows only
Owner-reviewed rows, so a store where the person has reviewed nothing injects
nothing per prompt. Governance, when enabled, withholds rows above a
caller's sensitivity ceiling from search and every auto-injection surface,
which a test asserts against an owner read that returns the row
(`tests/test_recall_eligibility_matrix.py:491-501`).

The project folder is the caller's argument. An MCP client that passes
another folder reads that project's rows; this is one person's store, so the
predicate separates contexts rather than people.

## 7. Write Mechanics

Writes are synchronous on the MCP call under one process-wide write lock and
the directory lock, and a row is readable by the next call. Nothing rewrites
the whole store in the background. `wrap_up_session` runs extraction, a
project snapshot, the daily log and `evaluate_tiers` in one call
(`src/piia_engram/mcp_tools_admin.py:1087-1094`); `evaluate_tiers` only marks
staged rows read three or more times with `promotion_suggested` for the
review and never changes a tier (`src/piia_engram/retrieval.py:101-152`).

Dedup is three-tier: an identical normalised claim in the same scope is
refused with the path to revise it, a near match is stored and held as a
duplicate candidate for the Owner, and a supplement is linked as related.
The MCP write tools also ask the model to show the user the content and call
again with `user_confirmed=true` (`src/piia_engram/mcp_tools_write.py:19-32`).
That is a flag the caller sets, and the review boundary does not rest on it.

The classifier is substring matching over a fixed marker list
(`src/piia_engram/core.py:1242-1313`). Its docstring records the tuning:
treating any keyword as high sent nearly every benign note to staging, so
prose mentions of secrets, permissions or `git push` became medium and
auto-verify.

## 8. Agent Integration

Setup registers the MCP server with each detected client, and optional hooks
for Claude Code, Codex and Cursor inject the resume brief at session start,
run per-prompt recall and spool stop events. The agent saves explicitly with
`add_lesson`, `add_decision` or `memory_store` and closes a session with
`wrap_up_session`. A tier-one tool set keeps the default surface small
(`src/piia_engram/tool_surface.py:6-30`). The agent may list and preview the
staging queue through `review_staging`, and is told the decision is the
Owner's.

## 9. Reliability, Safety, and Trust

**The decide boundary is derived, not declared.** `_locked_engram_call` wraps
every store call from an MCP tool in `origin_scope(ORIGIN_MCP, …)`, a
context variable the tool's arguments cannot reach
(`src/piia_engram/mcp_server.py:71-86`,
`src/piia_engram/write_provenance.py:50`, `:91-102`). Promotion, playbook
approval and rejection, archive and tier or status edits of a pending row,
confirmation stamps and review application all check it
(`src/piia_engram/reports_review.py:573-574`,
`src/piia_engram/knowledge_ops.py:776-778`, `src/piia_engram/core.py:2321-2322`).
The review window refuses to start under that origin
(`src/piia_engram/review_ui.py:318`). The agent's surface may list and
preview the queue, and a decide tool added later would still be refused in
the core.

**`human_review` is withheld at the other end of the queue.** The boundary
decides who may resolve a staged row, and in the default mode a keyword
classifier decides which rows are staged. Everything it does not rate high
is auto-verified at write (`src/piia_engram/core.py:1393-1399`), and the
text it rates is chosen by the agent that wrote it. An automated rule
resolves most admissions, so the person's door guards only what the writer's
wording sends to it.

**The local review is not isolated from the agent's process.** The CLI
records whether stdin is a terminal and does not refuse when it is not
(`src/piia_engram/review_cli.py:83-95`); the window's docstring says it does
not authenticate an agent's claim to be human
(`src/piia_engram/review_ui.py:1-6`). An agent with a shell can run
`engram review`. That is a general shell, not a declared approve tool, and
the attribution record keeps the parent process for the person to read.

**What waits is narrow by default.** Outside strict mode only high-rated text,
forced-staging writeback, revisions and identity changes wait. A lesson the
classifier misses is `verified` on write and reaches the resume brief. The
version-bound Owner stamp is the counterweight: the per-prompt hook shows
only rows a person reviewed at their current version
(`src/piia_engram/recall_policy.py:291-316`).

**The tombstone is keyed on the claim.** `h1` is the SHA-256 of the
NFKC-folded, case-folded claim with labels, markdown and punctuation removed;
a decision hashes question and choice as separate fields so a split cannot
collide (`src/piia_engram/tombstones.py:67-143`). `h2`, a token-set hash,
only flags near re-proposals in the review export (`:228-240`). The record
holds hashes, not text. Two limits: only a reject of a staged row writes one
(`src/piia_engram/core.py:2335-2339`), and the key is exact after
normalisation, so a paraphrase is a new proposal.

**The audit log is real and short-lived.** `audit.log` takes every write,
refusal, tier change and version snapshot by item id, and the review adds
attributed receipts. It is renamed to `audit.log.1` at 16 MB, replacing the
older generation (`src/piia_engram/audit.py:20-25`,
`src/piia_engram/file_safety.py:33-41`). Content history lives in the
snapshots instead, which the agent reads through `get_knowledge_history`.

**The isolated store is the stricter design.** One automated caller admits
cards through an admission verdict; every operation appends a receipt with
the previous receipt's hash, fsynced (`src/piia_engram/isolated_store.py:852-872`).
Recall replays receipts to the decision's admission time and cuts evidence at
the decision's `as_of`, so a replayed decision cannot see a card that arrived
or held later (`:1709-1720`, `:1795-1800`). An Owner veto retires and
tombstones a card at every time (`:1531-1550`). The two clocks are real, and
`bitemporal` is still withheld: the callers of `admit` and `recall` in the
tree are tests and the launcher for an external program, so no shipped read
path in this repository uses them. The Owner's store has one clock.

## 10. Tests, Evals, and Benchmarks

The suite is large and aimed at the boundaries. `test_project_memory_boundary.py`
writes a project-scoped and a global lesson, then asserts the first is absent
from another project's search and from the global read while the second is
present in both (`tests/test_project_memory_boundary.py:23-47`). The same file
pins the resume brief and recent context (`:77-137`).
`test_mcp_review_local_only.py` runs approve, reject and archive through the
real MCP tool and asserts a refusal and an unchanged store digest
(`tests/test_mcp_review_local_only.py:87-100`), then that the local review
still approves (`:195`). A rejected decision re-proposed with different case
and punctuation returns `rejected_before`
(`tests/test_dedup_candidates.py:461-472`). The eligibility matrix checks
each auto-injection surface shows exactly the trusted rows
(`tests/test_recall_eligibility_matrix.py:313-345`).

`docs/benchmarks/recall-eval-v1.md` describes eight synthetic recall cases,
including forbidden ids for a superseded item and another project, with a
baseline dated 5 June 2026; its fixture is `tests/fixtures/recall_eval_v1.json`.
No paper is cited. I ran none of the suite and installed, built and ran
nothing. `tests/conftest.py:24` sets `ENGRAM_TEST=1`, which disables the
audit log, so no committed test exercises the audit trail of a write.

## 11. For Your Own Build

### Steal

- **Derive the caller's authority at the dispatcher, in a context variable.**
  Every decide verb in the core checks it, so a new tool cannot forget the
  rule and no argument can claim otherwise.
- **Bind a review stamp to the content version.** A reviewed row edited
  afterwards loses its reviewed standing without anyone revoking it.
- **Hash the normalised claim, field by field, into the tombstone,** check it
  inside the insert lock on every route, and keep a separate fuzzy hash that
  only flags.
- **One recall policy module every reader imports,** with named states for
  pending, superseded and withheld rows, and budget omissions reported by id.

### Avoid

- **Letting a keyword classifier decide what a person never sees.** A miss is
  silent and lands as verified; say what the default admits, as this
  project's trust document does, or stage by default.
- **An audit log that rotates over itself and is off under test.** Either
  keep generations or say how far back "why does it believe this" reaches.

### Fit

This suits one developer moving between several coding agents who wants a
small, inspectable store and is willing to run `engram review` now and then.
Run it with `ENGRAM_APPROVAL=strict` if the agents' writes should all wait.
It is not a multi-user service: governance grants are opt-in, scope is a
folder argument, and the review trusts the local OS account. Anyone needing
extraction by a model, graph recall or shared team memory should look
elsewhere.

## 12. Open Questions

- Would the local review refuse a non-terminal caller, as the attribution
  record already detects one?
- Is the default admission meant to stay auto-verify for medium risk once the
  per-prompt hook already excludes unreviewed rows?
- Which program calls `IsolatedStore.admit` and `recall` outside the tests,
  and is the isolated store meant for users or for the project's own
  evaluations?

## Appendix: File Index

- **Storage and schema:** `src/piia_engram/storage.py`, `core.py`
  (`_ensure_fields`, `_derive_memory_state`), `capacity.py`,
  `governance_store.py`.
- **Write path:** `core.py` (`add_lesson`, `add_decision`,
  `_apply_write_risk_gate`, `_assess_memory_risk`, `_insert_guard`),
  `mcp_tools_write.py`, `context.py` (`extract_session_insights`),
  `hooks/writeback_policy.py`, `hooks/_processor.py`.
- **Review and correction:** `review_boundary.py`, `staging_review.py`,
  `review_cli.py`, `review_ui.py`, `reports_review.py` (`promote_knowledge`),
  `tombstones.py`, `identity_review.py`, `knowledge_ops.py`.
- **Retrieval and context:** `recall_policy.py`, `retrieval.py`,
  `search_index.py`, `context.py`, `contexts.py`, `hooks/prompt_recall.py`.
- **MCP:** `mcp_server.py`, `mcp_tools_knowledge.py`, `mcp_tools_admin.py`,
  `mcp_tools_read.py`, `write_provenance.py`, `tool_surface.py`.
- **Audit:** `audit.py`, `file_safety.py`.
- **Isolated store:** `isolated_store.py`, `isolated_store_launch.py`.
- **Tests:** `tests/test_project_memory_boundary.py`,
  `tests/test_mcp_review_local_only.py`, `tests/test_dedup_candidates.py`,
  `tests/test_recall_eligibility_matrix.py`,
  `tests/test_isolated_lifecycle_time.py`.
- **Not read:** the setup wizard, doctor, telemetry and usage modules, the
  dock UI beyond its security module, import and export beyond tombstone
  handling, playbook execution, the watcher adapters and `worker/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i -E 'import (openai|anthropic)|from (openai|anthropic)|chat\.completions|litellm' -- src` — no match; control `git grep -n -E 'from fastembed import' -- src` matches `search_index.py:187`.
- `git grep -n -E 'def (delete|purge|forget|hard_delete|erase)[a-z_]*\(' -- src` — `delete_playbook`, `purge_search_index`, `purge_spool`, `delete_install_id`, `delete_external_config_file`; no lesson or decision delete.
- `git grep -n -i -E 'valid_from|valid_until|valid_to' -- src` — no match; control `git grep -c -E 'evidence_as_of' -- src` counts 9 in `isolated_store.py`.
- `git grep -n -E 'isatty' -- src/piia_engram/review_cli.py` — `:83-91` only, in `attribution_record`; nothing refuses on it.
- `git grep -n -E 'IsolatedStore\.open\(|IsolatedStore\(' -- src scripts` outside `isolated_store.py` — no match; the module's own `__main__` serves the launcher's init, reconcile and veto commands.
- `git grep -n -E 'evaluate_tiers' -- src` — the definition at `retrieval.py:110` and the `wrap_up_session` call at `mcp_tools_admin.py:1092`.
- `git grep -n -E '_owner_reject=' -- src` — `knowledge_ops.py:1345`, `:1348` and `staging_review.py:256`, `:259`; with `review_cli.py:1313` and `isolated_store.py:1547` these are the tombstone writers.

## History

**2026-12-15** — [`3e410439f726457179a1f17135d9061e620e7bbd`](https://github.com/Patdolitse/piia-engram/commit/3e410439f726457179a1f17135d9061e620e7bbd) — first report, at the v4.32.0 documentation commit dated 4 December 2026. The repository was `Patdolitse/engram` before a rename recorded in `CHANGELOG.md:2143`. Five marks, with `bitemporal` withheld because only tests and an external launcher reach the isolated store, and `human_review` withheld because the default admission is a keyword classifier ([section 9](#9-reliability-safety-and-trust)). Screened before reading: three auto-run surfaces (`.claude-plugin/`, `.mcp.json`, `smithery.yaml`), one build-time execution (`tests/conftest.py`), two unpinned fixture manifests, nothing inside the cooldown, and `requirements.lock` present. Read with `git grep` and `sed`; nothing installed, built or run.
