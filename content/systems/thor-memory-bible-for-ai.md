---
title: "THOR"
eyebrow: "A Claude Code memory whose notes can refuse a tool call while their own check holds"
description: "A Claude Code memory on a hash-chained SQLite log whose notes arrive at the file or command they name and can refuse a write."
root: ../..
page_kind: system
source_name: "nworks3d/THOR-memory-bible-for-AI"
source_url: https://github.com/nworks3d/THOR-memory-bible-for-AI
archive_name: "nworks3d--THOR-memory-bible-for-AI"
revision: e177fe49ba0b1a8d2c8525ae2b8afbeb03a9ccab
revision_url: https://github.com/nworks3d/THOR-memory-bible-for-AI/commit/e177fe49ba0b1a8d2c8525ae2b8afbeb03a9ccab
analyzed_at: 2026-12-15
licence: "GPL-3.0 text in LICENSE and GPL-3.0-or-later in all eight crate manifests; no rider. The benchmark harness under thor2/eval/ is gitignored"
size: "240,259 lines of Rust in 1,015 files across eight crates; serve 130,136, model 39,394, ops 38,266, mcp 18,367, core 9,434, codeindex 2,407, library 1,723, intent 532"
activity: "957 commits from 26 July to 9 December 2026, all under one author name; workspace version 2.7.0, newest tag in the clone v2.6.13"
tests: "5,088 test attributes in 509 test files, plus a two-round benchmark committed as per-run CSVs; none run for this report"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "injection surfaces: session start and the tool-call moment; lookup is unscoped by design | thor2/serve/src/project.rs:133-138, thor2/serve/src/rank.rs:374, thor2/serve/src/session_start.rs:36, :50 | project::applies_to keeps an item only when its project is unset or equals the session's; rank::select and session_start::select filter every candidate through it before ranking or capping. The lookup MCP tool searches every project and says so in its description (thor2/mcp/src/tools_read.rs:23) | thor2/serve/src/rank/tests/projects.rs:29-35, thor2/serve/src/session_start/tests.rs:47-54"
  audit_log: "the code lane's event log | thor2/core/src/event_store/schema.rs:13-26, thor2/core/src/event_store/rows.rs:162-200, thor2/core/src/event_store/canonical.rs:13-19 | insert_event appends fact_created, fact_revised, fact_retracted, fact_resolved and fact_reprojected rows, each hashed with sha256 over the previous row's hash; the MCP write tools reach it through declare (thor2/model/src/store/declare.rs:228), revise (thor2/model/src/store/revise.rs:195) and retract (thor2/model/src/store/retract.rs:348); no non-test path updates or deletes an event row. Limit: actor, session and lineage sit outside the hash | thor2/core/src/event_store/tests/log_and_chain.rs:121"
  negative_eval: "injection read path, scope boundary | thor2/serve/src/rank/tests/projects.rs:29-35 | an_unresolvable_project_gets_the_global_tier_only offers a global and a project-owned rule and asserts the result is exactly the global id; with_no_current_project_only_global_always_items_are_served asserts the same at session start over a populated pool | thor2/serve/src/session_start/tests.rs:47-54"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed item: Rule, Orientation, Report, Lookup or Chunk, each with one sentence of text, bindings to a moment, a file, directory, command, host, route or Always, a severity, a project, tags, a required prose falsifier for the two firing kinds, and an optional machine check such as a literal that must stay absent from a file"
  storage: "One SQLite file per user: an append-only event table chained by sha256, with head_state, entity_meta and item_binding projections and a contentless FTS5 index kept in the same transaction; JSON sidecars beside it for witnesses, decay folds and session records; an optional vector sidecar in a second SQLite file"
  retrieval: "Mostly pushed by Claude Code hooks: pinned items at session start, and at each tool call the items bound to that file or command, ranked by severity and closeness and capped at four. The lookup tool does a substring search over live items in every project, with an optional fastembed vector leg fused by in-memory BM25"
  write: "The agent calls remember or revise over MCP; a write gate refuses bad shapes, a near-duplicate of a live item and a binding that can never reach a slot, then a trial decides whether the item's check refuses a bad form and passes clean ones before the event is appended"
  update_delete: "revise appends a new head on the same id with a parent hash; retract appends a tombstone head and the item stops serving; nothing deletes an event, and a fresh remember of the same text, under a new or the same id, is accepted"
  scoping: "A project key on each item, null for global; session start and the tool-call moment keep the session's project plus global; lookup searches every project; a second, separate library database holds everyday knowledge"
  integration: "Claude Code hooks on SessionStart, UserPromptSubmit, PreToolUse and Stop, plus an rmcp stdio server with remember, revise, pin, unpin, retract, resolve, mark, get, lookup, history and status tools; an optional unauthenticated HTTP transport and log shipping to a replica"
  background: "No model pass over the store. Hooks append served, marked and refused telemetry; a weekly evaluation the agent files, a machine pass at its start, backups to a git repository and optional vector rebuilds run when asked or scheduled"
  trust: "A rule may refuse a tool call only while its own machine check holds on disk; a note without one only informs. Two noise marks take a plain note off the injection surfaces. No status field marks an item as believed or doubted, and the agent writes, revises and retracts without review except for pins"
  strengths: "A check that must hold at the moment of the call before a memory may refuse anything; a hash-chained event log with typed conflicts instead of silent branches; a write gate that refuses what it cannot serve and says why; an injected-block budget measured in bytes"
  risks: "A retraction is keyed on the id and the same text is accepted again; a pinned note's text can be rewritten without the owner once the pin stands; actor sits outside the hash yet decides which open points count as THOR's own; the benchmark's scoring harness is not committed"
---

## 1. Executive Summary

THOR is a local memory for Claude Code: a Rust workspace of hooks and an MCP
server over one SQLite event log, with every commit under one author name. Its notes are typed,
bound to a file, command or moment, and pushed into the session when the agent
touches that thing. The notable part is the refusal. A rule carrying a check that
holds on disk right now blocks the matching `Edit`, `Write` or shell call, and a
check that cannot run blocks nothing. The weak part is correction: a retraction
is keyed on the item's id, so the same text comes back through a fresh
`remember`.

The rest is engineering against silent failure, stated as a contract with a test
per requirement (`thor2/CONTRACT.md`). Writes are refused rather than stored when
they cannot be served. Every delivery, mark and refusal is an event. Read paths
fail silent and write paths fail loud. The store is never edited in place; the
log is hash-chained and checked by a `verify` binary.

The machinery around it is large. `serve` alone is 130,136 lines: a weekly
evaluation the agent files, a reply guard, a capture guard with an optional judge
model, a shell lexer for Bash and PowerShell, and a code index. This report reads
the memory core and names what it did not read in section 12.

**Licence.** GPL-3.0-or-later in all eight crate manifests, with the GPL-3.0 text
in `LICENSE`, and no rider. What the tree withholds is the benchmark harness. The
README's results are scored by a script and a test rig kept under `thor2/eval/`,
which `.gitignore` excludes because it holds *"real memory text and real project
names"* (`.gitignore:32-39`). The per-run CSVs in `docs/benchmark/` can be
recomputed, and their scoring cannot be rerun.

## 2. Mental Model

A memory is an **item**, one sentence plus typed fields, serialised as canonical
JSON in an event body (`thor2/model/src/item.rs:249-312`). Five kinds each do one
job. `Rule` and `Orientation` fire at a gate; `Report` and `Chunk` are archive,
searchable and never pushed; `Lookup` answers only its own key. One function
decides which kinds fire (`Kind::can_fire`, `item.rs:36-52`), and a test greps
the workspace for a second decision.

An item is believed the moment it is written. There is no candidate state and no
status field. What varies is **what the item may do**, and three things decide it.

- **Its check, at the moment of the call.** A `Rule` or `Orientation` may carry a
  `Check`: a path that must exist, a literal that must be present or absent, a
  forbidden literal, or a trigger that requires an answer (`item.rs:137-222`).
  The guard blocks only when the check's anchored path resolves right now
  (`thor2/serve/src/absent_guard.rs:18-37`). Prose alone never blocks.
- **Its trial verdict.** On every write a trial runs synthetic calls through the
  hook's own pipeline and records `RuleProven`, `RuleWired` or `Note` in the event
  body (`thor2/model/src/store/trial.rs:31-42`, `thor2/serve/src/teeth/at_write.rs:7-11`).
  A `Note` informs and does not refuse. It is still served as true.
- **Reader verdicts.** The agent's `mark` tool records `useful` or `noise`. Two
  noise marks at one place since the last useful mark take a plain note off the
  injection surfaces there; a rule whose check can refuse is never retired this
  way (`thor2/serve/src/decay.rs:3-22`, `:48`).

An item stops being live when its head is a retraction, or when it has more than
one current head (`DIVERGED`) until `resolve` picks one
(`thor2/model/src/store/duplicates.rs:104-112`). A retraction is a decision about
an id. *"Bringing the fact back later is a fresh remember, never a revise of the
tombstone"* (`thor2/mcp/src/tools_standing.rs:78`).

The `falsifier` field is the system's answer to staleness. It names what would
prove the item wrong, is required for the two firing kinds, and is never evaluated
by anything mechanical; it travels with the item so the reader judges it
(`item.rs:263-283`).

```mermaid
%% caption: An item is appended through a gate and a trial; at a tool call it refuses only while its check holds; a retraction is keyed on the id, so the same text can be stored again
flowchart TD
  w["Agent: remember or revise<br/>over MCP, actor mcp"]
  w --> g{"Write gate:<br/>shape, near-duplicate<br/>of a LIVE item, room"}
  g -->|"refused"| r0["Nothing written,<br/>refusal says why"]
  g --> t["Trial: rule track<br/>or note track"]
  t --> e["event row appended,<br/>sha256 over prev hash"]
  e --> h["One live head per id<br/>head_state projection"]
  h --> s["Session start:<br/>pinned items, this<br/>project or global"]
  h --> m["Tool call: items bound<br/>to its file or command,<br/>this project or global"]
  m --> c{"Rule's check<br/>holds on disk now?"}
  c -->|"yes"| x["Call refused,<br/>gate_refused logged"]
  c -->|"no check, stale,<br/>cannot run"| n["Shown, never blocks"]
  n ~~~ p
  p["pin: owner's typed<br/>message, witnessed<br/>by the prompt hook"]
  p --> s
  p ~~~ rt
  rt["retract: tombstone<br/>head on the id"]
  rt --> h
  rt ~~~ back
  back["Same text again:<br/>remember accepts it,<br/>no value is kept"]
```

## 3. Architecture

Eight crates in a strict dependency order (`thor2/ARCHITECTURE.md:13-22`).
`core` holds the event log, hash chain, backup and copy mode. `model` holds
items, the write gate, check runner and shell lexer. `serve` runs at every hook.
`mcp` is the tool server, `ops` the installer, doctor and sync. `codeindex`
indexes the project's source from git, and `library` is a second lane for
everyday knowledge in its own SQLite file, depending on nothing in the code lane
(`thor2/library/src/lib.rs:1-9`).

The memory is one SQLite file. Its `event` table is the only truth. `head_state`,
`entity_meta` and `item_binding` are projections written in the same transaction
as each append, and readers fall back to a full fold when a projection is behind
(`thor2/core/src/event_store/schema.rs:5-10`, `:43-52`). Sidecar JSON files
beside it hold witnesses, decay folds and per-session state, written through one
locked helper (`ARCHITECTURE.md:41`).

### Deployment and ergonomics

Nothing has to run but Claude Code: the hooks start the `serve` binary per event
and the MCP server speaks stdio. No key, account or network is needed to store
anything. The install is a script that downloads a release and checks its
checksum (`install.sh`, `install.ps1`), and the README tells the user to hand the
repository to Claude Code and say "install THOR". The vector leg needs the
`semantic` build, which bundles fastembed and ONNX; release builds for two of
three targets enable it (`.github/workflows/release.yml:79-91`). Without it,
search falls back to substring matching.

The store is not repairable by hand in the usual sense. It is an append-only log
whose `verify` binary rebuilds projections from it and reports, never rewriting a
failing step silently (`thor2/core/src/bin/verify.rs:1-20`). The write guard
refuses agent tool calls that would write the database or the record files
(`thor2/serve/src/write_guard/tests/forms_and_replay.rs:26`, `:93`).

`mcp --http` is an optional transport with no authentication of its own, which
`SECURITY.md` states and says to put behind an authenticating proxy.

## 4. Essential Implementation Paths

- **Capture.** The agent calls `remember` (`thor2/mcp/src/tools_declare.rs:6`).
  It refuses a secret, a forged teeth tag, an open-point tag and a dispute with no
  reason, settles pin rules (`:35`), runs the trial, and reaches
  `model::store::declare`. The gate refuses a near-duplicate of a live item at
  Jaccard 0.8 (`thor2/model/src/store/declare.rs:174`, `duplicates.rs:42`) and a
  binding that can never reach a slot (`thor2/CONTRACT.md` R1), then calls
  `append_created_unless_live` (`declare.rs:228`).
- **Append.** `insert_event` takes the next seq and the last hash, frames the
  fact-content quad and hashes it (`thor2/core/src/event_store/rows.rs:162-200`,
  `canonical.rs:13-19`, `:58-71`). `append_mutate_checked` turns a stale parent
  into a typed `MutateConflict` and refuses a revise that cites a retraction head
  (`append.rs:120-135`, `:181-200`).
- **Retrieval at the moment.** The PreToolUse hook (`thor2/serve/src/bin/serve/hook_pre_tool.rs:4`)
  takes candidates from the binding projection, and `rank::select` filters by
  kind, project and binding, then sorts by route, severity and closeness
  (`thor2/serve/src/rank.rs:364-400`). Four items are shown at most
  (`item.rs:384`).
- **Session start.** `session_start::select` keeps `Always` items of the
  session's project or global, with no ranking and no cap
  (`thor2/serve/src/session_start.rs:22-39`); the block is bounded in bytes
  (`item.rs:398-424`).
- **Search.** `lookup` (`thor2/mcp/src/tools_read.rs:24`) runs `literal_leg`, a
  phrase-then-all-words substring match over live items with expired Reports held
  back and counted (`thor2/serve/src/lookup/literal.rs:166-196`,
  `lookup/search.rs:31-43`), then `finish` narrows by an optional scope and kind
  (`lookup/filters.rs:60-74`).
- **Correction.** `revise` (`tools_declare.rs:110`), `retract`
  (`tools_standing.rs:79`, `thor2/model/src/store/retract.rs:340-352`),
  `resolve` for a diverged id, and `archive`, which turns a firing item into a
  `Report` while keeping its words (`retract.rs:1-40`).
- **Enforcement.** `absent_guard`, the location guard and the command guard
  read the same live pools and refuse; a refusal is a `GateRefused` event
  (`thor2/core/src/event_store/event.rs:87-93`).
- **Tests.** One file per behaviour beside each module; see section 10.

## 5. Memory Data Model

```text
event(seq PK, event_uuid UNIQUE, session_id, lineage_id, actor, kind,
      entity_id, parent_rev, body, body_ch, prev_hash, this_hash)
kind: fact_created | fact_revised | fact_superseded | fact_retracted
      | fact_reasserted | fact_echoed | fact_resolved | fact_reprojected
      | item_served | item_marked_useful | item_marked_noise
      | gate_refused | gate_stood_aside
head_state(entity_id, rev_hash, head_seq)     -- >1 row = DIVERGED
entity_meta(entity_id, project)               -- NULL = global
item_binding(entity_id, kind, value, target_kind)
event_fts USING fts5(body_ch, content='')
```

(`thor2/core/src/event_store/schema.rs:13-94`, `event.rs:53-102`.) The body
of a fact event is the item's canonical JSON, with trial and attestation records
spliced in as trailing keys. The hash covers kind, entity id, parent and the
canonicalised body; seq is bound by the chain, and actor, session and lineage are
outside it by a stated stance (`canonical.rs:43-54`).

That stance says provenance is *"never decision input"*. The code reads `actor`
to decide two things: an open point counts as THOR's own only when its head's
actor is `eval-machine` (`thor2/model/src/store/open_points.rs:241`), and a
dispute's reason is taken only from events whose actor is not reserved
(`thor2/model/src/store/disputes.rs:59`). A rewritten actor passes `verify`.

Scope is one key, `project`, normalised in one place and null for global. There is
no validity time; `expires` exists only on a `Report` and holds it back from
search after the date. A retraction body is `{"retracted": id, "reason": ...}`;
the text stays in the earlier events, in every backup and in every replica.

## 6. Retrieval Mechanics

Retrieval is mostly pushed. Session start injects every pinned item that applies.
At a tool call, the hook reads the call's paths and shell segments, matches
bindings by target kind, and lets a script's contents route a rule to the call
that runs it, ranking such an inferred hit after every direct one
(`rank.rs:395-397`). A `Requires` trigger absent from the call removes the item,
and read-only calls skip some bindings. The cap is four, with ties broken by id;
the contract records that this makes visibility deterministic and permanent for
the same four (`CONTRACT.md` R2).

`lookup` is the pulled path and is cross-project on purpose: its description reads
*"every project, archive kinds (Report, Chunk) included - never scoped to only the
current project"* (`tools_read.rs:23`). The lexical arm is a substring match over
live items, not the FTS5 index. `event_fts` is maintained and integrity-checked on
every append, and no read path queries it with `MATCH`; the ranking module notes
it was rejected as a lexical source (`lookup/ranking.rs:25-30`). With the
`semantic` build, a fastembed vector sidecar keyed by item id adds at most ten
meaning-only hits above cosine 0.50, fused by BM25 over the literal pool
(`ranking.rs:3-16`, `thor2/serve/src/vectors.rs:1-17`).

Reply size is capped near 20,000 characters, long Reports are cut with a pointer
to `get`, and expired and evaluation Reports are left out with a count. The
failure the design accepts is under-recall at the moment: an item bound to the
wrong file never fires, which the benchmark README shows on its own data (the
*"uitgloeien"* item).

## 7. Write Mechanics

Writes are synchronous MCP calls and readable at the next hook. No model writes
an item: the agent writes the sentence, and a Stop-hook **capture guard**
holds the turn once when a judge, any external command configured beside the
store, reads the owner's prompt as a
durable decision and no `fact_created` or `fact_revised` has landed since. The
rulebook beside it warns and never blocks (`thor2/serve/src/capture.rs:1-40`).

The gate does the work an extractor would not. It refuses an item that cannot be
honoured: an anchor that matches nothing, a binding whose pool is full of heavier
items, a check whose literals the text does not name, a dropped field on revise,
an unexplained weakening (`CONTRACT.md` R1, `thor2/model/src/gate/weakening.rs`).
Near-duplicates of live items are refused at Jaccard 0.8. Weakening a checked rule
needs a `because`, kept in history.

Disputes turn a biting rule into a note. A dispute needs a `because` of at least
20 characters, because, per the module's own count, seven of eleven disputes one
pass saved were wrong (`disputes.rs:3-19`). The agent that a rule refused can
file one.

Nothing rewrites the store in a background pass. The weekly evaluation is a
session the agent runs, with a machine pass at its start that retests rules and
writes open points; its cost scales with the rules evaluated, not the log. Every
hook appends telemetry, so the log grows with use; an index on `(kind, seq)`
exists because about 98 percent of rows are firings (`schema.rs:29-34`).

## 8. Agent Integration

The installer writes four Claude Code hooks and registers the MCP server
(`ARCHITECTURE.md:435-440`). The tool surface is `remember`, `revise`, `pin`,
`unpin`, `retract`, `resolve`, `mark`, `get`, `lookup`, `history` and `status`, plus
code-index and library tools (`thor2/mcp/src/tools_*.rs`). Every writing tool
first refuses a call carrying a real secret.

The agent holds every verb that changes memory. Two writes it cannot complete
alone: loosening a rule tagged `owner-approval`, and a new pin. `settle_pin_exceptions` refuses unless `because` quotes one
whole message the owner typed in his last two, about that note, and the PreToolUse
hook has left a witness record for that quote in the same session within ten
minutes (`thor2/mcp/src/pins.rs:59-70`, `thor2/serve/src/unpin_gate.rs:643-660`).
The quote is read from THOR's own record of attended prompts, written by the
UserPromptSubmit hook, not from the transcript an assistant can append to
(`thor2/serve/src/bin/serve/hook_session.rs:234-238`).

The surface is Claude Code specific. Hook payload shapes, transcript reading,
`CLAUDE_CONFIG_DIR` and the session kinds are all Claude Code's
(`thor2/model/src/claude_dirs.rs`). The MCP server alone, published as an OCI
image, gives another client the tools without the injection or the guard.

## 9. Reliability, Safety, and Trust

**The refusal is honest about what it knows.** A rule blocks only through a
runnable check whose anchor resolves now, any error allows, and decay never
reaches the guard's pools, so an agent cannot mark a rule into silence before the
write it blocks (`absent_guard.rs:38-61`). The cost is under-enforcement by
design: most notes cannot refuse, and the README says so.

**A retraction does not stop re-assertion.** The tombstone is a head on an id.
The near-duplicate check compares against live items only (`duplicates.rs:104-112`),
so the retracted text is accepted under a new id, and a `remember` on the retracted
id itself makes it live again. Two committed tests assert both outcomes as intended
(`thor2/mcp/tests/a_dispute_needs_a_reason.rs:182-222`, `:224-240`). Nothing keyed
on the value records that it was rejected.

**The pin gate guards the binding, not the text.** A new pin needs the owner's
witnessed words. Once a pin stands, `settle_pin_exceptions` returns at its first
branch for a revise (`pins.rs:51-53`), and the revise path asks the owner only when
an `owner-approval` rule is loosened, and applies the unpin gate only when the
pin is removed (`tools_declare.rs:168-196`). The retract tool's description tells the agent to
rewrite a pinned note's text with `revise`. The witness file is also guarded by a
name match that the module calls *"Not airtight"* (`unpin_gate.rs:662-669`), and
it lists every take-down for the owner instead.

**The log is tamper-evident for content, not for authorship.** Section 5 has the
detail. `verify` checks the chain, a differential re-fold and both projections.

**Privacy.** Nothing deletes an event, and backups export the log to a git
repository (`thor2/core/src/backup/export.rs`). A personal fact written by
mistake can be retracted and stays in the log, in backups and on replicas.
Secrets are refused on the way in and redacted from telemetry. A record of recent
commands and replies is kept beside the memory unless switched off.

**Marks withheld.** `tombstone`: the rejection is keyed on the id, as above.
`human_review`: the writes the agent cannot finish alone, a new pin and a
loosened `owner-approval` rule, are refusals until the owner's witnessed words
arrive, not a state a memory waits in. The pin's approval covers the binding, and
the same agent may then rewrite the text. `trust_state`: the trial's
`RuleProven`, `RuleWired` and `Note` say whether an item may refuse, and a `Note`
is still served as true, so no recorded state withholds an item from being
believed. The live check result is computed per call and stored nowhere.

**Stale comment.** `trial.rs:23-24` says *"Nothing writes a record yet: every
caller of the write functions passes None"*. `TrialRecord::seal` is called from
`thor2/serve/src/teeth/work_steps.rs:117`, and the write tools store the record.

## 10. Tests, Evals, and Benchmarks

The tree carries 5,088 `#[test]` and `#[tokio::test]` attributes in 509 test files.
Integration tests drive the compiled binaries through real hook payloads in
temporary homes. Structural tests grep the workspace: one `can_fire` decision, one
decay threshold, a map in `ARCHITECTURE.md` that must match the files
(`thor2/ops/tests/structure_gate.rs`). I ran none of them.

Two negative cases on the injection path hold a populated pool and assert an
exact result. `an_unresolvable_project_gets_the_global_tier_only` offers a global
and a project-owned rule and asserts the ids are exactly `["g"]`
(`thor2/serve/src/rank/tests/projects.rs:29-35`), and
`with_no_current_project_only_global_always_items_are_served` does the same at
session start (`thor2/serve/src/session_start/tests.rs:47-54`). Several single-item
cases beside them (`another_projects_rule_never_reaches_this_projects_moment`)
would pass on an empty pool, and their positive twins in the same file are what
make them meaningful.

`docs/benchmark/README.md` reports two rounds on one project with Sonnet, 10 runs
per arm. I recomputed from the committed CSVs with `awk`: `c01`, the unreinforced
nylon kept off the page, succeeds in nine of ten runs with THOR and one of ten without; `c01c`
succeeds in seven of its eight runs;
the recall rerun's judge-correct mean is 17.80 against 11.60. Each matches the
README. The README states its own limits: one author's project, no significance
test, an answer key changed after a pilot, and a rerun chosen after the first
result. The rig and scoring script are not in the tree (section 1).

No paper is cited; a search for `arxiv`, `bibtex`, `@article` and `doi.org`
returns only changelog prose about citations in answers.

## 11. For Your Own Build

### Steal

- **Let a memory refuse only while it can prove itself.** Attach a machine check
  to a rule, run it at the moment of the action, and treat a check that cannot run
  as no rule. Prose informs and never blocks.
- **Refuse a declaration you cannot honour.** An anchor that matches nothing or a
  slot it can never win is a write error, not a stored row.
- **Make delivery an event.** If served, marked and refused are rows in the same
  log, "declared but never delivered" is a query.
- **Turn a stale parent into a typed conflict carrying the current heads**,
  instead of a silent branch.
- **Keep retirement out of enforcement.** Noise marks may hide a note from the
  prompt; they must never disarm the rule that refuses the agent marking it.

### Avoid

- **A tombstone on the id.** If "forget that" matters, key the rejection on the
  normalised value and check new writes against it, not only against live items.
- **Approving a binding and leaving the text open.** An approval should cover
  the content it admits, or a later revise should reopen it.
- **Provenance outside the hash that decisions read.** Either hash it or stop
  deciding on it.
- **Publishing a benchmark whose scorer is not committed.**

### Fit

This suits one developer on Claude Code who has lost work to a rule the agent
skipped, and who will write rules with checks bound to real files. It asks a lot:
a mental model of five kinds, bindings, checks, disputes and a weekly evaluation,
and a workspace whose size makes it something to install rather than fork. It is
not a recall system for facts about a person, not multi-user, and not a place to
put anything that must later be erased.

## 12. Open Questions

- Should a retraction record the normalised text so a later `remember` of it is
  refused or at least named?
- Is it intended that a pinned note's text can be rewritten without the owner,
  given that the pin gate's own refusal says the start block is his?
- Should `actor` join the canonical hash, now that open points and disputes read it?
- Will the benchmark harness be published with the memory text removed?
- Not read for this report: `ops` (install, uninstall, doctor, backup push and the
  replica transport), `codeindex`, `library` beyond its module docs, the reply
  guard (`respond`), the judge transport, the weekly evaluation and filing
  validator, `route_probe`, `sweep` and the teeth trial's internals beyond their
  module docs. Claims about those rest on documentation.

## Appendix: File Index

- **Storage and schema:** `thor2/core/src/event_store/` (`schema.rs`, `event.rs`,
  `rows.rs`, `canonical.rs`, `append.rs`, `ingest.rs`), `thor2/core/src/auditor.rs`,
  `thor2/core/src/bin/verify.rs`, `thor2/serve/src/vectors.rs`.
- **Item model and gate:** `thor2/model/src/item.rs`, `thor2/model/src/gate/`,
  `thor2/model/src/store/` (`declare.rs`, `duplicates.rs`, `revise.rs`,
  `retract.rs`, `disputes.rs`, `trial.rs`, `open_points.rs`, `validation.rs`).
- **Injection and ranking:** `thor2/serve/src/rank.rs`, `session_start.rs`,
  `project.rs`, `decay.rs`, `thor2/serve/src/bin/serve/hook_*.rs`.
- **Enforcement:** `thor2/serve/src/absent_guard.rs`, `unpin_gate.rs`,
  `capture.rs`, `teeth/at_write.rs`, `teeth/work_steps.rs`.
- **MCP:** `thor2/mcp/src/tools_declare.rs`, `tools_standing.rs`, `tools_read.rs`,
  `tools_mark.rs`, `pins.rs`, `stamp.rs`.
- **Tests and benchmark:** `thor2/serve/src/rank/tests/projects.rs`,
  `thor2/serve/src/session_start/tests.rs`,
  `thor2/core/src/event_store/tests/log_and_chain.rs`,
  `thor2/mcp/tests/a_dispute_needs_a_reason.rs`, `docs/benchmark/`.
- **Design documents:** `thor2/CONTRACT.md`, `thor2/ARCHITECTURE.md`,
  `SECURITY.md`.

### Recorded searches

Run from the clone root at the pinned revision. Each pattern was first run against
a term it ought to match.

- `git grep -n -i -E 'valid_from|valid_until|valid_at|bitemporal|bi-temporal'` — no match; control `git grep -c -i -E 'expires' -- thor2/model/src/item.rs` — 4.
- `grep -n -E 'pub (status|state|trust|verified|confidence)' thor2/model/src/item.rs` — no match; control `grep -c 'pub falsifier' thor2/model/src/item.rs` — 1.
- `git grep -n -i -E 'DELETE FROM event([^_]|$)|UPDATE event ' -- '*.rs'` — five hits, all in test code (`ops/src/health/tests/`, `ops/tests/doctor_eval.rs`, the `#[cfg(test)]` module of `serve/src/status.rs`) and two quoted commands in `write_guard/tests/forms_and_replay.rs`; no production path.
- `git grep -n -E 'MATCH[[:space:]]' -- '*.rs'` — 4: a comment in `core/src/event_store/fts.rs:59`, one test in `fts_integrity.rs:144`, the word MISMATCH in `cmd_status.rs:59`, and a comment in `lookup/ranking.rs:18`; no read path queries `event_fts`.
- `git grep -n 'TrialRecord::seal\|::seal(' -- '*.rs'` — `serve/src/teeth/work_steps.rs:117` and the comment in `model/src/store/trial.rs:17`.
- `grep -n -i 'pin' thor2/mcp/src/tools_declare.rs` — 13 lines; the revise path consults the owner only through `owner_rule_go` and the unpin `judge`.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org|CITATION'` — changelog and judge-transport prose only; no paper.
- `git grep -il -E 'nworks3d|THOR-memory|memory-bible|thor-mcp'` in the atlas — no match; `git grep -n -i -E 'renamed|formerly|previously known' -- README.md CHANGELOG.md` in the clone — two unrelated uses.

## History

**2026-12-15** — [`e177fe49ba0b1a8d2c8525ae2b8afbeb03a9ccab`](https://github.com/nworks3d/THOR-memory-bible-for-AI/commit/e177fe49ba0b1a8d2c8525ae2b8afbeb03a9ccab) — first report, at e177fe4 (an unreleased commit after the 2.7.0 changelog section, *"A filed evaluation report quiets the weekly ask until it has been checked"*, dated 9 December 2026). Three marks: `scope_enforced`, `audit_log`, `negative_eval`; `tombstone` and `human_review` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: one auto-run surface (`server.json`), two build scripts that execute at build time, `Cargo.toml` and `Cargo.lock` inside the cooldown, no unpinned surface. Read with `git grep` and `sed`; nothing installed, built or run.
