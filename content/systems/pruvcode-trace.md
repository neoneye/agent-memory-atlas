---
title: "TRACE (PruvCode)"
eyebrow: "Project-local memory for coding agents: an append-only finding log, captured turns and Git-approved rules beside a code graph"
description: "A local SQLite memory for coding agents that keeps findings, transcripts and a code graph per project, and injects Git-approved rules or task-scoped recall."
root: ../..
page_kind: system
source_name: "PruvCode/Trace"
source_url: https://github.com/PruvCode/Trace
archive_name: "PruvCode--Trace"
revision: 9df0a256e479e3dc9d185404b9b9b42c182556bc
revision_url: https://github.com/PruvCode/Trace/commit/9df0a256e479e3dc9d185404b9b9b42c182556bc
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. SECURITY.md asks for private vulnerability reports"
size: "53,979 lines of Python in the tree; the memory is memory/ (44 modules) and trace_memory/, 17,065 lines together, and the rest is benchmark, research and corpus tooling"
activity: "174 commits from 20 September to 13 December 2026, from one maintainer under two identities plus four commits authored as Codex and six by dependabot; version 0.1.1"
tests: "85 test modules under tests/ with 747 test functions, run in CI on Linux, Windows and macOS; tests that drive a live OpenCode are skipped unless TRACE_LIVE_OPENCODE=1"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "episodic findings and captured transcripts, automatic recall | memory/session_context.py:814, :581, :461, memory/episodic.py:391-396 | get_session_start_context resolves the session's bound task from task_sessions; a bound session's findings are selected with e.task_id = ? and an unbound one's with e.task_id IS NULL, so a session sees its own task's findings, or only unassigned ones, and never another task's; supersession must stay inside one task scope. Limits: the project boundary is physical, one SQLite file per project root, with no key; the MCP search_events, search_transcripts and search_context tools search every task unless the caller passes task_id, and the task key is a relevance boundary, not an access control | tests/memory/test_task_context.py"
  negative_eval: "automatic recall read path | tests/memory/test_task_context.py:43-86, :89-119 | test_bound_context_prefers_current_task_and_only_falls_back_to_unassigned seeds a superseded theory, 51 findings and a transcript of another task, and an unassigned finding, then asserts none of those phrases appears in the bound session's block while the current decision's id and the pytest outcome are present, and that an unbound session gets the general transcript and not the other task's; the second test keeps the current session, an unassigned session and 55 other-task messages out of a two-item block asserted to hold the prior decision | tests/memory/test_task_context.py"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Three kinds. An episodic event: a typed finding (investigation, attempt, decision, observation, git_change) with a JSON payload, an optional status and supersedes list, a file, symbol and task, and evidence links to a transcript row or a commit and path. A transcript message captured from a host's turns. An approved rule, one sentence in .trace/RULES.md at a Git ref"
  storage: "One SQLite file with FTS5 per project at .agent-memory/memory.db, holding events, transcripts, tasks, evidence links, content snapshots, the code graph and optional MiniLM vectors; .trace/RULES.md in the repository; rule-check state in .agent-memory/rule-checks.json"
  retrieval: "Automatic: a per-prompt hook injects approved rules the prompt names, or up to four findings and turns in 3,000 characters, chosen by exact code-entity matches, FTS5 with query variants, the bound task and recency. Explicit: MCP and CLI search over events and transcripts, code lookup over the graph, optional local MiniLM vectors on lexical misses"
  write: "Hooks append each user prompt and final assistant message; an OpenCode monitor copies sessions and tool activity from OpenCode's database; the agent records findings with record_event; a person records through the trace CLI; rules propose drafts a rule from a fix commit"
  update_delete: "Events are appended; a later event names the ids it supersedes and they leave recall while staying searchable. task link sets task_id in place. trace reset deletes the whole memory directory. No per-record delete or edit"
  scoping: "One database per project root, refused if redirected or hard-linked; a task id on events and session bindings filters automatic recall to the bound task or to unassigned material; rules scoped to a file or a definition"
  integration: "trace CLI; a stdio MCP server with sixteen tools, four in its core set; installed hooks and MCP entries for Codex, Claude Code and Antigravity; an OpenCode plugin and capture service; an Obsidian export"
  background: "The OpenCode capture service polls OpenCode's SQLite database once a second, backing off on failure; structural re-indexing runs on demand before code queries"
  trust: "Agent findings may be hypothesis or observed; the MCP tool refuses verified, which the CLI and a fail-to-pass test transition can write. Status labels and ranks; supersession filters. A finding linked to a file is flagged stale by content hash. Rules count as approved only at a Git ref TRACE cannot vouch for"
  strengths: "Findings stamped with a content and symbol digest of the file they depend on, flagged stale on drift; evidence kept as references, not copies; rules taken from a Git ref with the weak default named in its own warning; memory framed as untrusted data with an unpredictable boundary; a published negative result against a notes file"
  risks: "The verified status is a CLI flag with no terminal check; local main counts as approval for rules; transcript role and session are arguments on an MCP write tool; task link and reset mutate with no record; hypothesis findings reach recall labelled rather than withheld"
---

## 1. Executive Summary

TRACE is a local memory for coding agents. Each project gets one SQLite file
holding a code graph, an append-only log of findings, the prompts and replies
its hooks capture, and links from findings to the transcript rows and Git
blobs behind them. The code graph is a cache of the repository and is rebuilt
from it. What a later session reads back is the findings, the captured turns
and `.trace/RULES.md`.

The notable part is how a finding stays honest about the code. It stores a
digest of the file it names, and of the named definition, and is flagged stale
when either drifts. A rule is injected only if it is committed at a Git ref.
The weak part is who may say "verified". The MCP tool refuses the word, the
CLI accepts it as a flag, and a status mostly labels and ranks a finding
rather than holding it back.

The project measures itself against a plain notes file and publishes the
result. In its preregistered two-session comparison, memory beat no memory
(83% against 38% pooled) and did not beat an `AGENTS.md` notes file (83%
against 83%) while using about twice the input tokens
(`docs/reference.md:479-483`).

**Licence.** MIT, the unmodified text, copyright Pruthvi Gowda S, matching
`license = "MIT"` in `pyproject.toml`. No rider and no restriction on use.
`SECURITY.md` asks that vulnerabilities go through GitHub private reporting
and not public issues (`SECURITY.md:14-17`). Its *Scope Notes for Reviewers*
state the trust limits plainly, including that *"TRACE cannot verify
repository protection or the approver's identity"*.

## 2. Mental Model

**A finding is a claim with a source and a status, and it is never edited.**
`episodic.py` separates three sources: `agent` (*"Useful, but NOT ground
truth"*), `git` (derived from history) and `capture` (tool activity, never
presented as a finding) (`memory/episodic.py:3-9`). The status is one of
`hypothesis`, `observed` or `verified`, kept in the payload, and
`superseded` is derived from a later event that names this one and is never
stored (`memory/episodic.py:32-37`).

**A finding stops being current in one way: a later event supersedes it.**
The replacement must exist in the same task scope as what it replaces
(`memory/episodic.py:207-212`), and `superseded_map` builds the retired set
from every payload's `supersedes` list (`:263-279`). Recall excludes the
retired set; `search_events` still returns those rows with `superseded_by`
set. Nothing deletes a single finding.

**Status is a label, not an admission gate.** In the recall block a
`hypothesis` is labelled *"hypothesis, unverified"* and marked `uncertain`
(`memory/session_context.py:489`, `:664`), and ranked below its neighbours
(`:311`, `memory/relevance.py:153-161`). It is still delivered. `verified`
gates one route: a decision promoted by a named secondary definition must be
verified and carry evidence (`memory/session_context.py:556-559`). Two
further doubts are computed at read time: the file changed since recording,
and two active decisions giving different values for one named setting.

**A rule is procedural memory whose authority is a Git ref.** Approved means
the same scope, text and checks are in `.trace/RULES.md` at the approval ref;
anything only in the working tree is *proposed* (`memory/rules.py:1-12`). The
ref is `TRACE_RULES_REF`, then `origin/HEAD`, then local `main` or `master`
(`:192-213`). On the local fallback TRACE records its own warning that *"any
local commit counts as approval"* (`:243-245`), and that warning does not stop
injection, which checks only `approval_errors` (`memory/session_context.py:750`).

**A transcript message is history.** It carries no status. It drops out of
recall only when every finding citing it has been superseded.

```mermaid
%% caption: How a TRACE finding enters, how it stops being current, and the two read-time doubts; rules take a separate path where the Git ref is the authority
flowchart TD
  agent["Agent: MCP record_event<br/>hypothesis or observed"]
  person["trace record CLI<br/>any status, verified too"]
  learn["rules propose --learn<br/>fail-to-pass transition"]
  agent --> ev
  person --> ev
  learn -->|"verified, source git"| ev
  ev["events row, appended<br/>payload, file, task_id"]
  ev --> snap["event_snapshots:<br/>file and symbol digest"]
  ev --> sup{"Named in a later<br/>event's supersedes?"}
  sup -->|"yes"| gone["Out of recall,<br/>still searchable"]
  sup -->|"no"| task{"Session bound<br/>to a task?"}
  task -->|"yes"| own["That task's findings,<br/>else unassigned fallback"]
  task -->|"no"| un["Unassigned findings<br/>and sessions only"]
  own --> doubt["Labels: hypothesis,<br/>stale by digest,<br/>conflicts_with"]
  un --> doubt
  doubt --> block["Framed block, up to<br/>4 items, 3,000 chars"]
  block ~~~ draft
  draft["RULES.md in<br/>working tree: proposed"]
  draft -->|"commit at origin/HEAD<br/>or local main"| ref["Approved rule"]
  ref -->|"prompt names its<br/>function or file"| notes["Bare sentence replaces<br/>the recall block"]
```

## 3. Architecture

TRACE is a Python package (`trace` on the command line) with a stdio MCP
server, host hooks and a background capture service. Everything durable for a
project sits under the project root: `.agent-memory/memory.db`,
`.agent-memory/rule-checks.json`, `.agent-memory/guardrails/` for rule
proposals, `.trace-service/` for service state and integration receipts, and
`.trace/RULES.md` in Git.

The database (`memory/store.py:29-174`) holds structural tables (`symbols`,
`relationships`, `code_links`, `graph_nodes`, `graph_edges`,
`structural_fragments`), the memory tables (`events`, `transcript_messages`,
`tasks`, `event_evidence`, `task_sessions`) and FTS5 indexes over both
memory tables. Snapshots (`event_snapshots`) and vectors (`semantic_vectors`)
are created on first use. `require_local_storage` refuses a database or SQLite
sidecar that is not a regular, singly linked, project-local file
(`memory/store.py:178-197`).

Retrieval is FTS5 with a natural-language query rewrite, the code graph for
exact entity matches, and optional MiniLM vectors run locally through ONNX
(the `semantic` extra in `pyproject.toml`).

### Deployment and ergonomics

Nothing has to run beyond Python 3.11 and Git. Install is a clone and
`pip install -c constraints.txt .`, then `trace init` in the project and
`trace install --all` for Codex, Claude Code, Antigravity or OpenCode. No API
key is needed to store or recall; the optional vectors need a downloaded
MiniLM folder. OpenCode capture runs a monitor process. The store is one
SQLite file a person can open with any SQLite browser, and `trace backup` takes
a consistent snapshot.

## 4. Essential Implementation Paths

- **Native capture and recall.** `dispatch` handles `UserPromptSubmit` and
  `Stop` for Codex and Claude Code and `PreInvocation` for Antigravity,
  ignores subagent payloads and workspaces outside the project, and records the
  prompt as `user` or the final reply as `assistant`
  (`trace_memory/native.py:167-213`). `dialogue.capture` writes a session
  marker and the redacted turn with a content-derived `source_id`, so a replay
  is a no-op (`memory/dialogue.py:18-46`). On a prompt, `dialogue.recall` asks
  for four items in 3,000 characters with `notes_first=True`
  (`memory/dialogue.py:49-56`).
- **Agent writes.** MCP `record_event` refuses any source but `agent` and any
  `verified` status, in the argument or the payload
  (`memory/mcp_server.py:234-305`). `episodic.record_event` validates, redacts,
  inserts, indexes and links evidence under `BEGIN IMMEDIATE`, and snapshots
  the linked file (`memory/episodic.py:158-198`, `memory/freshness.py:41-62`).
  MCP `record_transcript_message` takes `session_id`, `role` and `content` as
  arguments (`memory/mcp_server.py:429-451`).
- **Person writes.** `trace record` accepts `--status verified`, `--supersedes`
  and evidence flags (`trace_memory/cli.py:216-237`, `:946-994`). `trace task
  link` assigns an unassigned event to a task by `UPDATE events SET task_id`
  (`memory/task_library.py:60-73`).
- **Verified by test transition.** `guardrails.learn` records a `verified`
  `regression_check` only when each kept check failed on the parent, passed on
  the fix and on every later revision checked, the fix is an ancestor of HEAD,
  and the files still match it (`memory/guardrails.py:225-258`).
- **Context assembly.** `get_session_start_context` resolves the bound task,
  computes the retired set, and branches on task, exact code matches, or a
  ranked fallback with a recency tail (`memory/session_context.py:760-917`).
- **Rules.** `rules.load` reads approved rules from the ref and proposed ones
  from the working tree (`memory/rules.py:226-262`); `_approved_rules` returns
  only rules the prompt names (`memory/session_context.py:742-752`).
- **Delete.** `trace reset --yes` stops capture, pauses hooks, writes a
  disable marker and removes the memory directory
  (`trace_memory/cli.py:1318-1327`, `trace_memory/project.py:841-876`).

## 5. Memory Data Model

`events` has `type`, `timestamp`, `source`, `repo`, `commit_sha`, `file`,
`symbol`, a JSON `payload`, a unique `source_id` for idempotent capture
(`memory/store.py:101-112`, `:393-401`) and a `task_id` added by migration
(`:217-218`). `event_evidence` holds either a transcript row or a commit and
path, enforced by a `CHECK`, with a random `ev_` reference
(`memory/store.py:154-164`, `:220-229`). Evidence is a pointer: no transcript
text or Git content is copied into the event.

There is one time column per row. `timestamp` defaults to the write clock and
is a caller argument on both write tools (`memory/episodic.py:146`,
`memory/mcp_server.py:240`). No column records when a finding became true.

Scope is two-level. The project is a physical partition: a separate file per
root. Inside it, `tasks` gives an investigation a 32-hex id and optional
subsystem (`memory/task_library.py:27-36`), events carry `task_id`, and
`task_sessions` binds a captured session to a task
(`memory/task_library.py:76-101`).

## 6. Retrieval Mechanics

When an approved rule names a function or file in the prompt, its bare
sentence replaces the recall block (`memory/session_context.py:791-803`). The
project chose sentences over records after a probe where a small model acted
on the rule 9 times in 10 as a sentence and 3 times in 10 as a JSON record
(`memory/rules.py:326-328`).

Otherwise, a bound session gets its task's findings, two matching messages
from the task's prior sessions and its failed pytest identifiers, and falls
back to unassigned material when the task has none. An unbound session tries
exact code-entity matches first, then ranked findings, then the five most
recent unassigned findings and a tail of messages. Every path drops the
retired set and captured tool activity.

Ranking is tuple-ordered: stale last, hypothesis after the rest, then exact
match, text match, verified with evidence, decision type, recorded failure and
id (`memory/relevance.py:153-161`). `decision_conflicts` parses
`name = value unit` settings within one task, file and symbol and returns the
other event ids when values differ; its docstring says *"Never infer a
replacement"* (`memory/relevance.py:29-47`).

The block is framed as untrusted data: a notice, records as one JSON line
each, and a closing boundary the stored text cannot predict, with invisible
characters escaped (`tests/memory/test_memory_trust_boundary.py:41-89`).

## 7. Write Mechanics

Writes are synchronous SQLite inserts with no model call. A hook write retries
three times on a busy database and then reports, so the prompt is not blocked
for long (`memory/dialogue.py:25-46`). A captured turn is searchable as soon as
the transaction commits. OpenCode capture polls once a second
(`memory/opencode_service.py:107`). No pass rewrites the store; structural
re-indexing rebuilds only the code tables (`memory/store.py:404-413`).

Every text field is redacted on the way in, including payload keys named like
secrets (`memory/episodic.py:139-151`, `memory/transcript.py:72-80`).
Synthetic memory text is never re-captured (`memory/dialogue.py:19`).

Conflict handling is detection without resolution. The agent or person must
record a new event with `supersedes`. Deduplication exists only for captured
rows, through `source_id`.

Mutation outside appends is limited to `task link`, the transcript `source_id`
migration and `trace reset`. `link_event` rewrites `task_id` in place and
leaves no record of the move (`memory/task_library.py:60-73`).

## 8. Agent Integration

The MCP server registers sixteen tools, `get_evidence` only with
`--evidence`. OpenCode is started with the four in `CORE_TOOLS`
(`record_event`, `search_events`, `search_transcripts`,
`get_transcript_session`), because *"agents called only these four often
enough to justify that cost"* (`memory/mcp_server.py:88-91`,
`memory/opencode_transparent.py:639`). Native hosts get all sixteen
(`trace_memory/native.py:254-255`). Only `record_event` and
`record_transcript_message` write. No rule verb is on the MCP surface;
`get_rules` reads.

Recall is automatic on each prompt for the native hosts and at session start
for OpenCode. Saving findings is up to the agent. The CLI is the person's
surface and the same binary the agent can run in a shell.

## 9. Reliability, Safety, and Trust

**Freshness is the strongest mechanism.** `freshness.capture` stores the
SHA-256 of the linked file and of the named definition's lines, decorators
included (`memory/freshness.py:9-62`). `check` returns `current` when either
digest still matches, `moved` when the old bytes now sit at another path,
`deleted`, or `stale` (`:65-95`). Git evidence is compared blob to blob against
HEAD and the working file (`memory/evidence.py:60-80`). A finding about code that changed says so.

**Who may say verified.** The MCP guard is real, and its comment gives the
reason: *"verified" outranks other history in recall*
(`memory/mcp_server.py:261-266`). The CLI accepts the same status as a flag
and checks no terminal (`trace_memory/cli.py:225-226`, `:965-970`), and the
reference says *"The CLI relies on local access controls"*
(`docs/reference.md:32-33`). A coding agent with a shell holds that flag.

**Transcript provenance is an argument.** Native hooks label a turn
`source: native_hook`. A row written through `record_transcript_message` takes
its role and session from the caller, so an agent can file a `user` turn under
any session name.

**Rules are as strong as the branch.** In CI, `trace rules check --ref
<sha> --strict` pins a reviewed commit. Prompt-time injection uses the default
resolution, where a local `main` commit approves.

**Deletion is all or nothing.** `trace reset` removes the project's memory
directory; there is no per-record forget. A secret that slipped past redaction
stays until reset. `SECURITY.md` says redaction is best effort.

**Withheld marks that came close.**

- `trust_state` — withheld. Three discrete statuses exist and a fourth is
  derived. `hypothesis` is labelled, demoted and delivered, and `verified`
  gates one promotion route; no status keeps a finding out of recall.
  Supersession filters, but it is a pointer on another row.
- `human_review` — withheld twice. A proposed rule waits until it is at the
  approval ref, and the agent's ordinary `git commit` on `main` moves it
  there when no `origin/HEAD` exists. `verified` is a CLI flag with no
  interactive check, not a queue.
- `audit_log` — withheld. The event log is append-only for findings, and
  `task link` and `trace reset` mutate with no receipt.
- `bitemporal` — withheld: one `timestamp`, the write clock by default.
- `tombstone` — withheld. `removed_locally` lists approved rules deleted from
  the working tree; it keys nothing a later write consults.

## 10. Tests, Evals, and Benchmarks

The suite has 747 test functions in 85 files under `tests/`, run in CI on
three operating systems, followed by a wheel check against pinned OpenCode,
Codex and Claude Code clients (`.github/workflows/ci.yml`). Tests that drive a
live OpenCode skip unless `TRACE_LIVE_OPENCODE=1` (`tests/conftest.py:9-33`).

The recall tests are negative and populated. `test_task_context.py:43-86`
asserts that a superseded theory, another task's findings and transcript, and
an unassigned finding stay out of a bound session's block while the current
decision's id is in it. `test_memory_trust_boundary.py` asserts that forged
block terminators and `SYSTEM:` lines stay inside records, that 25 secret
shapes are redacted, and that every direct write path redacts (`:174`).

The research tree holds preregistered comparisons, several with committed run
files, and the reference summarises them (`docs/reference.md:461-509`). The
Phase 5 six-task comparison scored 0/6 without memory, 4/6 with a supplied
handoff, 3/6 with audited TRACE and 2/6 with enhanced TRACE, on one local
model. A LongMemEval-S retrieval runner is committed with its protocol
(`research/audit/README.md:120-139`); no result file is.

The *"internal engineering rating"* of 8.9/10 is the project's own score
(`docs/reference.md:461`). No paper is cited in the tree.

Tests I would want: one that writes a `user` transcript row through MCP and
checks how recall labels it; one that approves a rule by a local commit with
`origin/HEAD` absent and asserts what the prompt hook injects; one that runs
`task link` and asserts a record of the move.

## 11. For Your Own Build

### Steal

- **Hash what a claim depends on when it is written.** Store the file digest
  and the definition's digest beside the finding, and label it stale on drift
  rather than trusting its age.
- **Keep evidence as pointers.** A transcript row id or a commit and path,
  validated at write and expanded on demand with paging, costs nothing in the
  prompt and cannot drift from its source.
- **Let a status be minted by a transition the system observed.** A
  fail-to-pass test run across parent and fix is a better `verified` than any
  flag.
- **Write the weak default into the warning.** `rules.load` names its local
  branch fallback as approval by any commit.
- **Publish the comparison you lost.** The notes-file arm is the baseline
  every coding memory should run.

### Avoid

- **A trust word that one surface refuses and another accepts as a flag.**
  Gate it on the channel, or derive it.
- **Role and session as arguments on a write tool.** Captured provenance is
  only as good as the narrowest writer.
- **Detection that ends in a label.** `conflicts_with` asks the agent to
  supersede, and nothing stops both values reaching the prompt.

### Fit

This suits one developer or a small team working in one repository with a
coding agent, who wants the agent to find earlier decisions and to see when
the code under them has moved. It is local, needs no service and no key, and
is honest about what it has measured. It is not a fit where a finding must be
correctable by a person the agent cannot impersonate, or where memory must be
deleted record by record. The rules tier is worth adopting only with a pinned
reviewed ref in CI.

## 12. Open Questions

- Should the CLI's `verified` require an interactive terminal, as the MCP
  guard's comment implies it is meant for a person?
- Should prompt-time rule injection refuse the local-branch fallback, as
  `--strict` does in CI?
- Will `task link` and `trace reset` leave a record?
- Will the LongMemEval-S results be committed beside the runner?

## Appendix: File Index

- **Storage/schema:** `memory/store.py`, `memory/freshness.py`,
  `memory/task_library.py`.
- **Write path:** `memory/episodic.py`, `memory/transcript.py`,
  `memory/dialogue.py`, `trace_memory/native.py`,
  `memory/opencode_transparent.py`, `memory/opencode_service.py`,
  `memory/captured_outcomes.py`, `memory/guardrails.py`, `memory/redact.py`.
- **Retrieval and context:** `memory/session_context.py`,
  `memory/relevance.py`, `memory/synthetic.py`, `memory/evidence.py`,
  `memory/rules.py`.
- **MCP/CLI:** `memory/mcp_server.py`, `trace_memory/cli.py`,
  `trace_memory/project.py`, `trace_memory/integrations.py`.
- **Tests:** `tests/memory/test_task_context.py`,
  `tests/memory/test_memory_trust_boundary.py`,
  `tests/memory/test_memory_lifecycle.py`, `tests/conftest.py`.
- **Docs and research:** `docs/reference.md`, `SECURITY.md`,
  `research/phase5/COMPARISON.md`, `research/audit/README.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'UPDATE events|DELETE FROM events' -- '*.py'` — `memory/store.py:419` (`clear_events`), `memory/task_library.py:65` (`link_event`) and two test fixtures; control `git grep -c -E 'INSERT INTO events' -- '*.py'` matches `memory/episodic.py`.
- `git grep -n 'clear_events'` — the definition and two tests; no product caller.
- `git grep -n -i -E 'valid_from|valid_until|valid_to|valid_at|validfrom' -- '*.py'` — no match; control `git grep -c -E 'timestamp' -- memory/episodic.py` returns 6.
- `git grep -n -i -E 'audit_log|mutation_log|event_log|CREATE TABLE IF NOT EXISTS [a-z_]*(audit|history)' -- memory trace_memory` — no match; control `git grep -c -E 'CREATE TABLE IF NOT EXISTS events' -- memory` matches `memory/store.py`.
- `git grep -n -w isatty -- memory trace_memory` — `trace_memory/cli.py:742` only, the impact output format.
- `git grep -n -i -E 'tombstone|rejected_value|blocklist|denylist' -- memory trace_memory` — no match; control `git grep -c -i 'redact' -- memory/episodic.py` returns 6.
- `git grep -n -i -E 'def (forget|delete|remove|purge)' -- memory trace_memory` — no match; control `git grep -c -E 'def (record|search)_' -- memory` matches.
- `git ls-files | grep -i -E 'longmem|bench'` — `research/audit/longmemeval.py` and the `benchmark/` package; no LongMemEval result file.
- `git ls-files 'tests/*.py' | xargs grep -c -E '^[[:space:]]*(async )?def test_'` — summed, 747 across 85 files.
- `git grep -n -i -E 'arxiv|bibtex|@article|CITATION|doi\.org'` — no match; no paper.

## History

**2026-12-15** — [`9df0a256e479e3dc9d185404b9b9b42c182556bc`](https://github.com/PruvCode/Trace/commit/9df0a256e479e3dc9d185404b9b9b42c182556bc) — first report, at the merge of a dependabot `openai` bump dated 13 December 2026, the tip of 174 commits from 20 September 2026. Two marks, `scope_enforced` on the task key in automatic recall and `negative_eval` on the task-context suite. Screened before reading, nothing executed: `tests/conftest.py` read as data, one dependency file inside the cooldown and one unpinned surface. Read with `git grep` and `sed`; nothing installed, built or run.
