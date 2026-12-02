---
title: "Memex (STiFLeR7)"
eyebrow: "An edit hold on hash-bound claims that nothing in a user's repository writes"
description: "An MIT MCP server, commit watcher and Claude Code/Codex hook service over a Neo4j Graphiti graph, built to deny edits whose claimed evidence changed."
root: ../..
page_kind: system
source_name: "STiFLeR7/memex"
source_url: https://github.com/STiFLeR7/memex
archive_name: "STiFLeR7--memex"
revision: d162624947d9d812ecf9a5292aee86468b5bd371
revision_url: https://github.com/STiFLeR7/memex/commit/d162624947d9d812ecf9a5292aee86468b5bd371
analyzed_at: 2026-12-02
licence: "MIT in LICENSE and npm/LICENSE"
size: "27,682 lines of Python in memex/; the memory is graph/ (4,944), mcp_server/ (5,142), runtime/ (2,892), integrations/ (2,778), memory_tool/ (1,959), watcher/ (1,379) and context/ (1,076)"
activity: "278 commits from 9 May to 28 October 2026, 19 of them by dependabot; two named contributors; tags from v0.9.0 on 26 August to v1.0.3 on 26 October 2026"
tests: "928 test functions in 24,393 lines; CI runs pytest -m \"not integration\" with seven files ignored, which leaves out every v1 hook and claim test because they need Neo4j; none run for this reading"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "code graph and context selector — repo_path or project_id on the read | memex/graph/writer.py:25-34, :464-476, memex/mcp_server/queries.py:24-40, :171-190, memex/context/selection.py:80-85, :279-344, memex/mcp_server/team.py:171-173, memex/integrations/hermes_provider.py:146-153 | the watcher MERGEs every Symbol and Module node with its canonical repo_path inline; every Cypher read applies `n.repo_path = $repo` or `n.project_id = $project` when one is supplied; `select_context` raises without a scope and drops an item whose scope differs; the team routes and the Hermes provider take the scope from the server's root or their own configuration | tests/test_context_selection.py:87-104. Limits: the MCP read tools take repo and project from the model's arguments and an omitted pair reads every repository; no in-tree writer puts a scope key on a Graphiti edge, so a scoped search drops every edge; no case writes under repository A and reads under repository B"
  audit_log: "memory-tool scratch zone — audit_log table | memex/memory_tool/scratch.py:115-180, :341, :391, :437, :446, :454, :483, :514 | one INSERT of ts, op, path and caller per create, str_replace, insert, delete and rename; no code updates or deletes its rows; `list_audit_log` reads it back | tests/test_memory_tool.py:694-715. Limits: no content and no before or after value; `caller` defaults to the constant memory_tool; it covers session scratch files only, while the graph is changed in place by the write tools, review edits, decay and archive with no record"
  negative_eval: "context selector — superseded and expired items absent from the current packet | tests/test_context_selection.py:142-157, :200-207 | a superseded item must be absent and listed as dropped while the same retriever with `allow_historical=True` returns it; an item with a past `expired_at` must be absent | the same files, run in CI by .github/workflows/ci.yml:41-57. Limits: dict fixtures from a stub retriever; no writer in the tree sets `superseded_by`; the expired case has no positive control; no case covers scope, `excluded`, a tombstoned node or an edge invalidated through the tool"
stack_storage: "graph, sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Legacy: a Graphiti episode with extracted Entity nodes and edges, typed by memex as Decision, Problem, Module, Symbol, Dependency, Cluster or AgentSession; v1: an immutable ClaimRevision with authority, lifecycle, validity bounds and support sets of hash-bound EvidenceRefs"
  storage: "Neo4j through graphiti-core for the graph and the v1 claims; SQLite for live tasks, delivery traces, guard leases, the hook capability and the memory-tool scratch zone"
  retrieval: "Graphiti hybrid search reranked by confidence, 90-day recency and access count; Cypher reads per tool with optional repo or project filters; a context selector that drops expired, superseded and out-of-scope items; v1 packets that deliver every applicable claim with its verification status"
  write: "Agents call record_decision and record_problem, synchronous Graphiti add_episode with model extraction; the watcher turns each commit into a Decision with Gemini Flash and indexes symbols with tree-sitter; v1 claims only from the evaluation fixtures"
  update_delete: "Supersede and corroborate verbs behind an intent-confirmation dedup; resolve_problem closes a Problem; invalidate_edge stamps valid_until; memex review validates, sets excluded or rewrites the name; nightly decay sets stale and archive labels cold nodes Tombstoned; v1 revisions are immutable and revoked by a new revision"
  scoping: "repo_path and project_id on nodes, applied by every Cypher read when the caller passes one; the context selector requires one; v1 claims and tasks keyed by repository and worktree; scratch files by a session id in the path"
  integration: "Stdio and HTTP MCP server with 14 tools, a separate guard MCP server, Claude Code and Codex hooks through a local hook service, a Hermes memory provider, a VS Code extension, a CLI and an npm wrapper"
  background: "Watcher daemon with a 0.8 s debounce per commit; nightly decay and archive in the daemon; an idle-exiting hook service"
  trust: "Legacy validated, corroborated and excluded flags that tune decay or are read by no agent path; v1 authority and verification status delivered as labels, with a hash mismatch on a delivered claim denying the edit until the agent takes the correction"
  strengths: "Deterministic evidence verification per worktree view; delivery confirmed from the client's own transcript; a correction returned as a PreToolUse deny; fail-open on outage, stated and traced; fenced leases for guarded writes; pre-registered evaluation with its failures reported"
  risks: "The v1 claim layer has no producer outside the evaluation, so a user's packets are empty and nothing is held; legacy post-hoc property SETs match Entity on an episode uuid; review rejection and tombstones are read by no agent path; invalidate_edge writes a field the main reads ignore; a scoped search drops every edge"
---

## 1. Executive Summary

Memex is a Python package, `memex-mcp` on PyPI and `stifler-memex-mcp` on npm,
that gives Claude Code and Codex a memory of a repository. It has three parts:

- an MCP server with 14 tools over a Neo4j graph built with graphiti-core;
- a watcher daemon that indexes symbols with tree-sitter and turns each commit
  into a Decision with Gemini Flash;
- a v1 "Live Context" hook service, which delivers claims about the code at
  session start and denies an edit when the evidence behind a delivered claim has
  changed.

Notable: the v1 layer is carefully built. A claim is an immutable revision bound
to file hashes and symbols. Verification is deterministic per worktree view.
Delivery counts only when the client's own transcript shows the context arrived.
A stale claim becomes a `PreToolUse` deny that carries the correction.

Weak: on a user's repository the v1 layer has nothing to hold. Only the
evaluation fixtures write claims, and the design note that would connect the
agent's write tools to them is dated 19 October 2026 and not implemented at the
pin (`docs/v1/30_W25_CLAIM_PRODUCTION.md`). What agents and the watcher do write
goes to the older Graphiti graph, where a person's rejection, a tombstone and an
edge invalidation are each recorded on a field that the agent's reads do not
consult.

**Licence.** `LICENSE` and `npm/LICENSE` are both MIT, and `pyproject.toml`
declares MIT.

Three marks: `scope_enforced`, `audit_log` and `negative_eval`.
[Section 9](#9-reliability-safety-and-trust) gives the reason for each of the
four withheld, `trust_state` and `human_review` among them.

## 2. Mental Model

There are two kinds of memory, and they do not meet.

**A legacy fact** is a Graphiti episode. An agent's `record_decision`, or the
watcher after a commit, writes a sentence; Graphiti's model extracts entities and
edges from it; memex then tries to stamp typed properties on the result. It is
believed from the moment it is written. Its standing changes only its decay rate
and its rank:

- **unvalidated**: decays to the 0.3 staleness threshold in 30 days from a base of
  0.6 (`memex/graph/confidence.py:37-43`);
- **validated**: a person said `y` in `memex review`, and it takes about 139 days;
- **corroborated**: a later commit touched the same file with similar text;
- **excluded**: a person said `n` in `memex review`. No agent read checks it.

A fact stops being current when a supersede verb expires its outgoing edges, when
`resolve_problem` closes a Problem, or when decay and archive label it. A
contradiction is caught at write time only by a similarity check that offers the
agent the choice to corroborate, supersede or force.

**A v1 claim** is a `ClaimRevision`: an assertion with an `authority` of
`observed`, `inferred` or `human_approved`, a `lifecycle` of `active` or
`revoked`, optional `valid_from` and `valid_until`, and one or more support sets
of `EvidenceRef`s (`memex/context/live.py:9-203`). An evidence ref names a file
and its content hash, or a symbol that must exist. Revisions are immutable; a new
one supersedes or revokes. Status is computed per repository view, never stored
as belief (`memex/runtime/verification.py:5-137`):

- `supported` when every hash in some support set matches;
- `needs_revalidation` when a source hash changed;
- `unsupported` when revoked;
- `unknown` with no support;
- `conflicted` when two unsuperseded revisions of one claim apply.

The session sees every applicable claim with its status as a label. The hold is
on the edit, not the claim: before a write, the files' current hashes are compared
with the hashes behind the claims that session was shown. A difference, or a
correction not yet delivered, denies the tool call with the correction as the
reason. The same agent releases the hold by retrying after reading it.

```mermaid
%% caption: the edit hold acts on claims only the evaluation writes; agent and watcher writes go to the legacy graph, which the hold never reads
flowchart TD
  AG["agent record_decision<br/>or watcher commit"] --> LG["legacy Graphiti graph<br/>Decision, Problem"]
  LG --> RD["MCP read tools<br/>ranked by decay"]
  EV["evaluation fixtures<br/>allow_approval=True"] --> CS["ClaimStore<br/>revisions + evidence"]
  NOP["no product writer<br/>W25 is a design note"] -.-> CS
  CS --> VF{"hash of each<br/>evidence file now"}
  VF -->|"matches"| SUP["supported"]
  VF -->|"changed"| NR["needs_revalidation"]
  SUP --> PK["SessionStart packet<br/>every claim, labelled"]
  NR --> PK
  PK --> TR["delivery confirmed<br/>from the transcript"]
  TR --> PT{"PreToolUse: file hash<br/>vs delivered hash"}
  PT -->|"same"| GO["proceed"]
  PT -->|"differs or<br/>correction pending"| DENY["deny with<br/>correction text"]
  DENY -->|"agent reads it<br/>and retries"| PT
```

## 3. Architecture

Neo4j is required for everything but the scratch zone. Graphiti writes episodes,
entities and edges there; memex adds typed properties with Cypher and keeps the v1
claims as `MemexClaim`, `MemexEvidence` and `MemexVerification` nodes
(`memex/runtime/supports.py:8-100`). SQLite holds the run-time state of the hook
path: live tasks, delivery attempts and traces (`memex/runtime/tasks.py:36-215`),
guard leases and generations (`memex/runtime/guard.py:145-180`), and the memory
tool's scratch files and audit table.

Processes:

- **MCP server**, stdio or HTTP, `memex/mcp_server/server.py`. With no principal
  every call runs as `("local", "admin")` (`:446-452`). HTTP mode adds bearer
  tokens and roles.
- **Watcher daemon**, `memex/watcher/daemon.py`, which also runs the nightly decay
  and archive jobs (`:95`).
- **Hook service**, `memex/hookd.py`, a long-lived process bound to 127.0.0.1
  whose port and token sit in an address file; it exits when idle. The hook
  command in the client's settings talks to it.
- **Guard MCP server**, `memex/integrations/guard_mcp.py`, only in guarded mode.

### Deployment and ergonomics

Installation is `pip`, `uvx` or the npm wrapper; `server.json` registers the MCP
server with a `uvx` launch. The user needs a Neo4j instance, a model key for
Graphiti's extraction and embeddings, and a Gemini key for the watcher.
`install_hooks` merges memex's hooks into Claude Code's settings and keeps the
user's own (`memex/integrations/claude_code.py:259-334`); Codex gets the matching
entries (`memex/integrations/codex.py:256-257`). The v1 path has modes `off`,
`shadow` and `live`, and `memex v1 rollback` returns to the earlier state. In
shadow mode the check runs and is traced, and no call is denied
(`memex/integrations/host_adapter.py:1358-1367`).

## 4. Essential Implementation Paths

- **Agent write.** `record_decision`, `record_problem`, `resolve_problem` and
  `invalidate_edge` (`memex/mcp_server/tools_write.py:325-817`).
- **Watcher write.** `handle_commit` → `synthesize_commit` → `write_decision` →
  `corroborate_decisions` (`memex/watcher/handlers.py:88-180`, `:281-326`,
  `memex/synthesizer/commit.py:20-111`, `memex/graph/writer.py:252-354`).
- **Legacy reads.** One Cypher function per tool in
  `memex/mcp_server/queries.py`, and `composite_search` with the reranker
  (`:349-437`, `memex/mcp_server/reranker.py`).
- **Context selection.** `select_context` and `_item`
  (`memex/context/selection.py:215-344`), behind `get_engineering_context` and the
  Hermes provider.
- **Claim store.** `ClaimStore._put`, `load`, `save_verification`
  (`memex/runtime/supports.py:8-100`).
- **Projection and check.** `LiveContextEngine._project` and `check_action`
  (`memex/runtime/actions.py:38-80`, `:112-215`).
- **Delta.** `TaskStore.offer_in` and `ack_delivery`
  (`memex/runtime/tasks.py:143-209`).
- **Hooks.** `on_session_start`, `on_pre_tool_use`, `delivered_hashes`,
  `render_packet`, `render_correction`
  (`memex/integrations/host_adapter.py:908-1271`).
- **Review.** `memex review` (`memex/cli_review.py:40-137`).
- **Decay and archive.** `memex/graph/decay.py:43`, `:117-129`, `:192-214`,
  `memex/graph/archive.py:87-100`, `:239-255`.
- **Legacy import.** `memex v1 migrate` (`memex/runtime/migration.py`).

## 5. Memory Data Model

**Decision** carries `validated`, `excluded`, `supersedes`, `corroborated`,
`base_confidence`, `harness`, `source` and `source_commit`
(`memex/graph/schema.py:73-119`). Write policy is per type: Decision and Problem
are `open`, Module and Symbol are `locked`, AgentSession is `self`
(`:309-320`).

**Where the Decision properties land is unverified.** Both writers call
`add_episode` and then run `MATCH (n:Entity) WHERE n.uuid = $uuid ... SET ...` with
the uuid of the returned episode (`memex/graph/writer.py:317-334`,
`memex/mcp_server/tools_write.py:442`, `:486-490`). In graphiti-core an episode is
an `Episodic` node, and the extracted entities carry their own uuids. The
repository's own end-to-end test looks for a written decision as an `Episodic`
node (`tests/test_phase2_e2e.py:114-122`), and the unit tests mock the driver. If
the match finds nothing, a recorded decision has no `validated`,
`base_confidence`, `repo_path` or `harness`, the readers fall back to their
defaults, and a repository-scoped read of decisions returns none. Symbol and
Module nodes do not depend on this: the watcher MERGEs them with every field
inline, and a comment records that this fixed the same failure for symbols
(`memex/graph/writer.py:25-34`).

**Problem** has `status` and `valid_until`, both set by `resolve_problem`
(`memex/mcp_server/tools_write.py:647-748`).

**Edges** are Graphiti's, with `valid_at`, `invalid_at` and `expired_at`. memex
adds `valid_until` and `invalidation_reason` through `invalidate_edge`, and
`invalidated_by='agent_supersede'` with `expired_at` when a decision is
superseded (`:258-322`, `:750-817`). No memex writer puts a scope key on an edge.

**ClaimRevision and EvidenceRef** are described in
[section 2](#2-mental-model). An approval evidence needs an approver
(`memex/context/live.py:56-68`). `ClaimStore._put` refuses approval evidence and
`human_approved` authority unless the caller passes `allow_approval=True`, refuses
to rewrite a stored identity, refuses a proposal that supersedes approved
authority, and requires an approval in every support set of an approved claim
(`memex/runtime/supports.py:26-65`).

**Legacy import.** `memex v1 migrate` copies Decisions and Problems into
`MemexLegacyClaim` nodes with `status: "legacy_unverified"` and
`current_context_eligible: False`, keeping `human_approved` for validated ones
(`memex/runtime/migration.py:235-249`). Nothing reads
`current_context_eligible`; the nodes stay out of packets because the projection
never queries that label, and `memex v1 legacy` lists them.

**Time.** Legacy nodes have `created_at` and, for Problems and edges, a
`valid_until` that is always the moment of closing. Claims have `observed_at`
apart from `valid_from` and `valid_until`, and `applicable()` checks the bounds
(`memex/runtime/verification.py:5-9`).

## 6. Retrieval Mechanics

**Search.** `composite_search` calls Graphiti's `search()`, which returns edges
from hybrid BM25, cosine and graph search, then filters by scope and reranks with
`confidence × exp(-age/90 days) × (1 + w·log(1 + access_count))`, the confidence
floored at 0.5 (`memex/mcp_server/queries.py:349-437`,
`memex/mcp_server/reranker.py:42-43`). The reranker hard-filters `expired_at`
only (`:147-152`). Validated and unvalidated facts are ranked, not separated.

**A scoped search drops every edge.** The scope filter reads `repo_path` or
`project_id` from the result or its `attributes` (`queries.py:8-15`, `:412-415`).
memex defines no custom edge types and passes no `group_id`, and no writer puts
those keys on an edge. The only test that supplies them builds the edge by hand
(`tests/test_context_selection.py:87-104`). A search with a scope therefore
returns nothing from Graphiti, and one without returns every repository's edges.

**Tool reads** are Cypher. Each applies the repo or project the model passed, or
none (`queries.py:24-312`). `get_recent_decisions_raw` has a
`corroborated_only` switch that the MCP handler never passes (`:72`), and flags
same-module decisions with overlapping validity windows as conflicts
(`memex/mcp_server/conflict.py:68-77`). `get_open_problems_raw` filters
`status = 'open'`. No read filters `excluded` or the `Tombstoned` label.

**The context selector** is stricter (`memex/context/selection.py:215-344`). It
requires a scope and drops an item that is out of scope, expired, past
`valid_until`, superseded (unless history is asked for), or without provenance.
It is behind `get_engineering_context` and the Hermes provider; the other tools
do not use it.

**v1 packets.** `_project` loads every claim for the repository and delivers each
applicable, unsuperseded one with its status (`memex/runtime/actions.py:38-80`).
Status is a label in the rendered packet, not a filter. The comment there reads
"Never project legacy facts implicitly". With no claims the packet says that no
explicitly supported claims apply (`memex/integrations/host_adapter.py:963-990`).
Over budget, `offer_in` sets `resync_required` and sends an empty frame
(`memex/runtime/tasks.py:143-185`).

## 7. Write Mechanics

**Agent writes block on the model.** `record_decision` runs Graphiti
`add_episode`, which makes the extraction and embedding calls, then the property
SET, then a second episode to link a module (`memex/mcp_server/tools_write.py:325-520`).
The decision is searchable when the call returns. Before writing, intent
confirmation compares the text with existing decisions; at a similarity of 0.85
(`memex/config.py:147`) it returns the candidates and asks the agent to
corroborate, supersede or pass `force=True`.

**Corroboration crosses repositories.** The watcher's `corroborate_decisions`
matches earlier decisions on file name and an embedding similarity of 0.6, with no
repository condition, and sets `corroborated` on what it finds
(`memex/watcher/handlers.py:88-180`), so a commit in one repository can mark a
decision recorded for another as corroborated.

**Watcher writes** follow each commit after a 0.8 s debounce
(`memex/config.py:197`): a trivial-prefix skip, a Gemini Flash extraction, then
`write_decision` with `validated=False` and `source="watcher"`
(`memex/synthesizer/commit.py:20-111`). That writer's SET sets no `repo_path` or
`project_id` (`memex/graph/writer.py:325-334`).

**Invalidation writes a field the main reads skip.** `invalidate_edge` sets
`r.valid_until` and a reason (`memex/mcp_server/tools_write.py:800`). The reranker
and the Cypher reads filter on `expired_at`; `valid_until` on an edge is read by
`memex/mcp_server/graph_query.py:80` and the context selector. An edge an agent
invalidated stays in `search_context`.

**v1 writes** go through `ClaimStore._put` only. `allow_approval=True` appears in
`memex/evaluation/fixtures.py` and tests; no tool, hook or CLI verb creates a claim.

### Operational cost

Every agent write is one or more model calls inside the tool call. Every commit is
a Gemini call. The nightly decay job rewrites `stale` on every Entity node
(`memex/graph/decay.py:43`), and the archive job labels cold nodes. The hook check
measured 275 ms at p95 in the project's own S05 run, against a target of 200 ms.

## 8. Agent Integration

The MCP tools are `get_project_context`, `get_symbol_context`,
`get_recent_decisions`, `get_open_problems`, `search_context`,
`get_engineering_context`, `get_stale_context`, `record_decision`,
`record_problem`, `resolve_problem`, `invalidate_edge`, `explain_change`,
`predict_impact` and `get_context_briefing`. Every read tool takes `repo` and
`project` from the model (`memex/mcp_server/server.py:438`).

The hooks are `SessionStart`, `PreToolUse` on `Edit|Write|MultiEdit|NotebookEdit|Bash`
and the guard write, `PostToolUse` and `SessionEnd`
(`memex/integrations/claude_code.py:259-269`). At session start the packet goes
into `additionalContext`. Delivery is marked confirmed only when the transcript at
the path the client reports holds the `hook_additional_context` attachment, or the
developer message for Codex (`:126-149`). A capability file in the git common
directory authenticates the hook to the service.

`PreToolUse` takes the target paths, looks up the hashes behind the claims
delivered to that session (`host_adapter.py:908-926`), and calls `check_action`.
`replan` or `resync_required` returns `permissionDecision: "deny"` with the
rendered correction (`:1231-1238`). `unavailable` proceeds with a system message
that freshness could not be verified (`:1419-1422`). After two retries of one
action the outcome is `resync_required` with reason `reconsideration_limit`
(`memex/runtime/actions.py:188-191`).

**Guarded mode** is a separate, opt-in path: `guard_read` returns content and
hash, and `guard_write` applies a set of writes, deletes and renames under a
lease with a fencing generation, rechecking each expected hash inside one SQLite
`BEGIN IMMEDIATE` transaction (`memex/runtime/guard.py:1-30`, `:257-385`). It
protects files from concurrent writers and does not involve claims.

The memory tool serves the graph read-only under `/memories/` and a read-write
scratch zone under `/memories/scratch/<session-id>/`, over HTTP with a bearer
token or from the CLI (`memex/memory_tool/server.py`, `http.py:157`). The session
id is a path segment the caller writes.

## 9. Reliability, Safety, and Trust

### The hold, tested strictly

The question is who releases a held edit, through which surface, and whether any
read filters on the state.

- **Who releases it.** The agent that was denied, by retrying after the correction
  was delivered; `ack_delivery` records it (`memex/runtime/tasks.py:187-209`).
  A person can turn the mode off. No reviewer stands between the deny and the
  release.
- **What is held.** An edit, not a memory. A `needs_revalidation` claim is still
  delivered, labelled.
- **Which reads filter.** None on status. `check_action` turns an item that is not
  `supported` into an `unavailable` outcome, which proceeds
  (`memex/runtime/actions.py:208-209`).
- **On a user's repository.** No claims, so no delivered hashes, so no mismatch.
  The hold that does fire is guarded mode's file-hash compare-and-swap.

### Marks withheld

- **`trust_state`.** The legacy `validated` flag changes a decay rate, and the one
  read that could filter on it, `corroborated_only`, is never switched on.
  `excluded` is read only by the review queue, clustering and stats
  (`memex/cli_review.py:48`, `memex/graph/cluster.py:784`,
  `memex/graph/stats.py:309`). The v1 status withholds nothing from the packet, and
  v1 claims have no producer outside the evaluation. `legacy_unverified` is kept
  apart by label, and its `current_context_eligible` field has no reader.
- **`human_review`.** `memex review` sees decisions that agents are already being
  served, and its "n" verdict sets a flag no agent read consults. Its queue has no
  repository filter despite its `repo_root` parameter (`memex/cli_review.py:40-78`).
  v1 `human_approved` needs `allow_approval=True`, which only the evaluation and
  tests pass. The edit hold is released by the agent.
- **`bitemporal`.** v1 `valid_from` and `valid_until` are separate from
  `observed_at`, and no producer writes a claim. On the legacy side every validity
  writer stamps the present; Graphiti's own `valid_at` is used as a recency anchor
  (`memex/mcp_server/reranker.py:120-127`).
- **`tombstone`.** The `Tombstoned` label is cold archival keyed on a node, kept
  alongside `Entity`, and read only by restore (`memex/graph/archive.py:239-255`).
  `excluded` is keyed on a record. Intent confirmation is deduplication.

### Defects

- The v1 layer has no claim producer on a user's repository, as its own design note
  says.
- The legacy property SETs may land on no node ([section 5](#5-memory-data-model)).
- A rejection in `memex review`, a `Tombstoned` label and an `invalidate_edge` each
  leave the fact in the agent's reads.
- Watcher decisions carry no scope key, and a scoped search drops every edge.
- The watcher's corroboration crosses repositories.
- `SECURITY.md` lists 0.3.x as the supported version; the package is 1.0.3.

### Failure stance

Every outage on the hook path proceeds and says so: the service missing, Neo4j
down, a capture timing out. On failure the log line names the exception type and
keeps source text out (`memex/runtime/actions.py:128-147`), and the trace counts
these as advisory outcomes.

## 10. Tests, Evals, and Benchmarks

There are 928 test functions. CI runs `pytest -m "not integration"` and ignores
seven files, among them the corroboration, MCP query, HTTP and three end-to-end
suites (`.github/workflows/ci.yml:41-57`). Every `test_live_*` file and the phase 3
and 4 suites are marked integration, because they need Neo4j, so none of the v1
hook path runs in CI. Unit tests of the write tools mock the driver and do not
check which node a SET matched.

The negative cases are in `tests/test_context_selection.py`: the superseded case
has a historical control, the expired case does not, and both run in CI. The
cross-repository cases in `tests/test_tools_write.py:116-150` and
`tests/test_write_governance.py:135` concern deduplication on the write path.

**S05** is a pre-registered evaluation (`docs/v1/27`, `docs/v1/28`). Without memex
the agent failed 44/56 stale-context cases; with it, arms B to E failed none.
It missed three of its gates: efficacy, precision at 56/64 (0.875), and latency
at 275 ms p95 against 200 ms. All eight wrong corrections came from comment-only
changes to a file a hash-bound claim named. The claims came from the evaluation
fixtures, and the analysis output under `output/phase6/` is not committed.
`BENCHMARK.md` reports eight of eight paired runs for the v0.9 goal, with the
baseline also completing every case.

There is no paper of the project's own. The design notes cite Graphiti
([arXiv:2501.13956](https://arxiv.org/abs/2501.13956)) among others.

Missing before relying on it: a claim written from an agent's tool call and held at
the next edit; a `record_decision` against a real Neo4j that reads back
`validated` and `repo_path`; a rejected decision absent from `get_recent_decisions`;
a write in one repository and a read from another.

## 11. For Your Own Build

### Steal

- **Bind a claim to the bytes it rests on.** Hash evidence per file and symbol,
  compute status per worktree view, and never store the verdict as belief.
- **Confirm delivery from the client's record.** A hook that emitted context has
  not delivered it; the transcript says whether it arrived.
- **Turn a stale fact into a refused action with the correction attached.** The
  agent gets the reason in the place it is acting.
- **Write the evaluation's pass criteria down before the run,** and report the
  gates that failed.
- **Fence leases with a generation checked at commit**, not at acquire.

### Avoid

- **A trust layer with no writer.** Every mechanism in Steal operates on claims
  that only the fixtures create.
- **Properties stamped after the fact on a node found by the wrong id.** Write
  scope and status in the statement that creates the node, as the Symbol fix did.
- **Verdicts on fields the read path does not consult.** `excluded`,
  `Tombstoned` and `valid_until` each record a decision that the agent never sees.
- **Scope as an optional tool argument.** The model omits it and reads everything,
  or passes it and finds no edges.

### Fit

Memex suits a team using Claude Code or Codex on one repository that already runs
Neo4j and wants commit history summarised into the graph. The symbol index and
impact tools are usable as code intelligence; the decision memory is not
dependable until the property writes are checked against a real graph.

Anyone who chose it for the edit hold should wait. At this pin the hold has no
claims to act on outside the evaluation, and the work that would supply them is a
design note. Guarded mode is the part that protects a user's files today, and it is
a lease protocol, not memory.

## 12. Open Questions

- Does the post-hoc SET on the episode uuid ever match a node on graphiti-core 0.29?
- Will W25 write `inferred` claims from `record_decision`, and what will raise
  them to `human_approved`?
- Is a scoped `search_context` meant to return Graphiti edges, and from which key?
- Should `memex review`'s "n" remove a decision from agent reads?

## Appendix: File Index

- Claim layer: `memex/context/live.py`, `memex/runtime/supports.py`,
  `verification.py`, `actions.py`, `tasks.py`, `migration.py`
- Hooks: `memex/integrations/host_adapter.py`, `claude_code.py`, `codex.py`,
  `guard_mcp.py`, `memex/hookd.py`
- Guarded writes: `memex/runtime/guard.py`
- Legacy graph: `memex/graph/schema.py`, `writer.py`, `confidence.py`, `decay.py`,
  `archive.py`
- MCP: `memex/mcp_server/server.py`, `tools_read.py`, `tools_write.py`,
  `queries.py`, `reranker.py`, `conflict.py`, `graph_query.py`,
  `context_tools.py`, `team.py`
- Selection: `memex/context/selection.py`, `memex/integrations/hermes_provider.py`
- Watcher: `memex/watcher/daemon.py`, `handlers.py`, `memex/synthesizer/commit.py`
- Review: `memex/cli_review.py`
- Memory tool: `memex/memory_tool/scratch.py`, `server.py`, `http.py`
- Design and evaluation: `docs/v1/27`, `28`, `30_W25_CLAIM_PRODUCTION.md`,
  `BENCHMARK.md`, `SECURITY.md`
- Tests: `tests/test_context_selection.py`, `test_memory_tool.py`,
  `test_tools_write.py`, `test_write_governance.py`, `test_phase2_e2e.py`,
  `.github/workflows/ci.yml`

### Recorded searches

Run from the repository root at the pinned commit with `git grep`.

- **No claim writer outside the evaluation.** `git grep -n 'allow_approval=True' -- .`
  returns `memex/evaluation/fixtures.py` and three test files;
  `git grep -n put_claim -- memex` returns the store, `evaluation/fixtures.py` and
  `evaluation/core_demo.py`, and no tool, hook or CLI verb.
- **`excluded` has three readers.** `git grep -n -w excluded -- memex` returns the
  schema, the review writer, the v1 migration that copies it, and the readers
  `cli_review.py:48`, `graph/cluster.py:784` and `graph/stats.py:309`.
- **`corroborated_only` is never switched on.** `git grep -n corroborated_only -- memex`
  returns the query and the `tools_read.py` function; `server.py` does not pass it.
- **`Tombstoned` is read only by restore.** `git grep -n Tombstoned -- memex`
  returns `graph/archive.py` and a log line in `graph/decay.py`.
- **`current_context_eligible` has no reader.**
  `git grep -n -E 'current_context_eligible|MemexLegacyClaim' -- memex` returns
  `runtime/migration.py` alone.
- **`valid_until` in the MCP layer.** `git grep -n valid_until -- memex/mcp_server`
  returns the writes in `tools_write.py`, a returned column in `queries.py`,
  conflict windows in `conflict.py` and the edge filter at `graph_query.py:80`.
- **No scope key on an edge.**
  `git grep -n -E 'r\.repo_path|r\.project_id|e\.repo_path' -- memex` returns
  nothing; `git grep -n -E 'n\.repo_path' -- memex` matches three files.
- **No custom types or groups.** `git grep -n -E 'edge_types|entity_types|group_id' -- memex`
  returns nothing; `git grep -n -E 'add_episode\(' -- memex` returns 11 lines.
- **Episodes are not matched by label.** `git grep -n Episodic -- memex` returns
  nothing; on `tests` it matches the end-to-end and migration tests.
- **Only the scratch zone audits.** `git grep -n audit_log -- memex` returns
  `memory_tool/scratch.py` alone; the other uses of the word are comments naming
  review findings and a soft-delete timestamp.
- **`superseded_by` has no writer.** `git grep -n superseded_by -- memex` returns
  readers in `context/` only.
- **No citation file.** `CITATION.cff` is absent;
  `git grep -n -i -E 'arxiv|doi\.org|bibtex' -- docs README.md` returns citations
  of other work in two files under `docs/v1`.
- **No submodules.** `.gitmodules` is absent.

## History

**2026-12-02** — [`d162624947d9d812ecf9a5292aee86468b5bd371`](https://github.com/STiFLeR7/memex/commit/d162624947d9d812ecf9a5292aee86468b5bd371). First reading, read at the user's request from the 2026-12-02 triage shortlist, from a full clone at the head of `master`, read only. Screened before reading: one auto-run surface, `server.json`, an MCP manifest whose start command launches a package fetched at run time with `uvx`; one build-time surface, `tests/conftest.py`; nothing inside the cooldown; three unpinned surfaces, `pyproject.toml` with no lockfile and floating ranges in `memex-site/package.json` and `memex-vscode/package.json` beside their lockfiles; `GEMINI.md` read as data. The claim layer, hooks, legacy graph writers and readers, review, decay, archive, memory tool and their tests were read; the VS Code extension, the site and most of the evaluation harness were not. Nothing was installed, built or run, and none of the 928 test functions was run. Three marks: `scope_enforced`, `audit_log`, `negative_eval`.
