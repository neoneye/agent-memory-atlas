---
title: "Forge"
eyebrow: "A repository governance CLI that turns saved agent sessions into procedure units and keeps skill knowledge with a lifecycle"
description: "A TypeScript governance CLI for AI-assisted repositories that turns saved agent sessions into recallable procedure units and keeps skill knowledge entries with lifecycle status."
root: ../..
page_kind: system
source_name: "syrokomskyi/forge"
source_url: https://github.com/syrokomskyi/forge
archive_name: "syrokomskyi--forge"
revision: e75d8e20a35532426cbe2bb8184c13e9f14dd764
revision_url: https://github.com/syrokomskyi/forge/commit/e75d8e20a35532426cbe2bb8184c13e9f14dd764
analyzed_at: 2026-12-12
licence: "Apache-2.0 in LICENSE, agreeing with package.json; no rider. The repository is an export that gitignores .agents/, docs/rfcs/ and docs/adrs/, so the design records every module header cites are absent"
size: "143,067 lines of TypeScript in 480 non-test modules under src, os and bin; the memory paths are os/trajectory (1,301 lines of handlers), os/context index and assemble (644), src/knowledge (1,807) and src/onboarding/memory-*.ts (378)"
activity: "4,013 commits on main from 27 July to 11 December 2026, 3,996 by Andrii Syrokomskyi and 17 by Devin; version 11.2.1"
tests: "562 committed *.test.ts files, 21 of them on the trajectory, context and knowledge paths; a committed vitest result dated 28 November 2026 reports 5,362 tests from the upstream monorepo, which this reading did not run"
capabilities: ""
capability_evidence: {}
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Four kinds, all files. A procedure unit extracted from one saved session (situation key, command sequence, decisions, producer); a knowledge entry in a skill's layered Markdown file with id, layer, status, supersedes, expiresAt and confirmations; the curated MEMORY.md and daily logs; and saved session records with agent-written summary and decisions"
  storage: "Markdown and YAML in the repository: docs/sessions, docs/.index/trajectory/units.yaml with recalls.jsonl and outcomes.jsonl, docs/.index/context/index.yaml, .agents/memory/MEMORY.md and daily/, and learned-principles.md, fix-patterns.md and qa-log/ shards beside each skill"
  retrieval: "Lexical token overlap with path-class, recency, producer-trust and utility terms for trajectory.recall, top-k of 1 to 20 with no score floor; context.assemble ranks a multi-kind index by overlap, recency, kind weight and confirmations into a token budget. Knowledge files and MEMORY.md are read whole by the agent on skill or AGENTS.md instruction"
  write: "session.save writes deterministic session records from raw transcripts, the agent annotates them; trajectory.index re-extracts units from sessions it admits; skills tell the agent to append knowledge entries and MEMORY.md bullets; outcome.record labels a whole recall helped or hurt"
  update_delete: "Knowledge entries change status: compaction archives superseded, expired and aged L0 entries to a .archive.md companion and marks L2 entries stale after 90 days unconfirmed; memory.compact drops the oldest Environment notes bullets to a 4,096-character budget; units are rebuilt from sessions, and a unit whose verdict binding stops resolving green is dropped"
  scoping: "One repository per store: every path is relative to the workspace root, with no scope key on any record; producer buckets keyed on project name and session class weight trust and filter nothing"
  integration: "A CLI, a programmatic API, and an MCP server whose command_run reaches every manifest command not on a deny list that is empty by default; skills and a generated AGENTS.md tell agents what to read and write; no skill calls trajectory.recall or context.assemble"
  background: "None; every pass is an explicit command, and recall refuses to serve an index older than the newest session file"
  trust: "Knowledge entries carry active, stale, superseded or archived, enforced by prose in the skills; the context index ignores the field. Procedure units are admitted on a verdict string, a mission evidence file or a commits signal, and ranked by helped and hurt labels"
  strengths: "Admission at extraction with a recorded verdict binding re-checked on rebuild; append-only recall and outcome journals replayed so labels survive a rebuilt index; recall refuses a stale index; knowledge entries with typed lifecycle fields and an authorityRefs requirement for authorization-shaped knowledge"
  risks: "The default admission signal is a resolvable commit hash in the transcript and no agent-listed remaining issues; one label credits every unit in a recall; recall always returns k units; superseded and stale knowledge reach the context slate; upstream supersession never reaches a consumer's copy and a consumer's deletion of an upstream entry comes back at the next upgrade"
---

## 1. Executive Summary

Forge is a TypeScript CLI that installs a governance layer into a repository
worked on by coding agents, and its memory is files in that repository. The
notable part is the procedure store: saved sessions become units admitted at
extraction against a recorded verdict binding, outcome labels live in
append-only journals replayed on every rebuild, and recall refuses a stale
index. The weak part is what that rests on. The default admission signal is a
commit hash the transcript mentions plus an empty list the agent writes, and
the knowledge lifecycle is enforced in skill prose while the code path that
serves knowledge to a task ignores it.

Beside the procedure units sit three other stores. Skills keep layered
knowledge entries with typed lifecycle fields. A curated `MEMORY.md` and daily
logs are read at session start because the generated `AGENTS.md` says so. And
the saved sessions themselves, annotated by the agent, feed a budgeted context
slate. The rest of the product — RFC and ADR workflows, validators and the
`forge.yaml` contract — governs how agents work rather than what they remember.

**Licence.** Apache-2.0, and the repository withholds the design record its
code is written against. `.gitignore` excludes `.agents/`, `docs/rfcs/` and
`docs/adrs/`. Module headers cite RFC numbers — the trajectory store
alone cites RFC-1470, -1472, -1475, -1480 and -1485
(`os/trajectory/trajectory.module.ts:8-15`) — and none of those files is in
the tree. The latest commit's message calls this tree an *"authoritative
export"*, and the committed vitest result names a path inside a `packages/forge`
monorepo (`.vitest/json/output.json:1`). The code and its tests are here; the
decisions behind them are not.

## 2. Mental Model

Four kinds of memory outlive a session. None holds a claim about the world;
each holds a procedure, a principle or a note about how to work in this
repository.

**A procedure unit is a session that worked, reduced to a situation and a
continuation.** `trajectory.index` reads every saved session under
`docs/sessions/` and its `archive/`, admits the ones it judges green, and
writes one unit per admitted session: a situation key of task kind,
touched path classes and the last three commands, and a continuation of up to
eight commands, five decisions and a hash (`os/trajectory/handlers/trajectory-index.ts:43-63`,
`:342-379`). A unit's id is `trajectory:<session id>`. Units are rebuilt from
sessions on every run; the outcome labels are not, and live in two
append-only journals that the rebuild replays (`:452-485`).

**Admission is the only gate, and it has three sources.** A session that
names a mission whose `missions/<id>/evidence/validation-report.json` holds a
green verdict binds that path. Otherwise a frontmatter `verdict` binds
`verdict:<value>`. Otherwise the session is admitted when it lists at least one
commit and no `remainingIssues` or `blockers`, and binds `signal:commits`
(`:281-331`). `GREEN_RE` accepts `green`, `pass`, `passed`, `success`,
`successful`, `verified`, `ok` and `clean` (`:79`). On every rebuild each
unit's binding is re-resolved and a unit whose binding no longer resolves
green is dropped (`:487-496`). The re-check bites only the evidence-file
binding: `signal:commits` is exempt and `verdict:<value>` re-tests the string
it carries (`:113-114`).

**What the default path admits is decided by the transcript and the agent.**
`session.save` writes a session's `commits` from every 7-to-40-character hex
token in the transcript that resolves to a commit object in the repository,
and writes `decisions: []` and no `remainingIssues` or `verdict`
(`os/session/handlers/save.ts:121-146`, `:210-222`). Those last fields are
filled by the agent following the `fo-session-save` skill. No file in this
tree writes a mission `validation-report.json`. In a consumer workspace,
then, a session that quotes any existing commit hash and whose agent lists no
remaining issue is "green".

**A unit dies by being dropped at rebuild, and never by its labels.** A
`--hurt` label lowers a unit's `utilityScore` and its producer bucket's trust;
nothing excludes a hurt unit from recall (`os/trajectory/handlers/trajectory-recall.ts:166-226`).

**A knowledge entry is a principle with a lifecycle.** Each skill declares
knowledge files: `qa-log/` shards of raw question-and-answer pairs (L0),
`fix-patterns.md` (L1) and `learned-principles.md` (L2). An entry is a
`### K-NNNN` heading with a fenced `knowledge-entry` YAML block validated
against a schema: `id`, `layer`, `created`, `status` of `active`, `stale`,
`superseded` or `archived`, and optional `supersedes`, `expiresAt`,
`confirmations`, `lastConfirmedAt`, `promotedFrom`, `class` and
`authorityRefs` (`src/knowledge/schema.ts:20-41`). L2 entries must carry
`confirmations` and `lastConfirmedAt` (`:61-76`). The skills tell the agent
to apply only `active` entries and to apply an entry with three or more
confirmations without asking (`skills/shared/grilling/SKILL.md:51`,
`skills/fo/fo-memory-sync/SKILL.md:84`, `:92`).

**An entry leaves the live file through compaction.** An operator command
moves expired entries, superseded entries and L0 entries older than 90 days to
a `<file>.archive.md` companion, keeps `superseded` as the status of the moved
entry, and marks L2 entries `stale` in place when `lastConfirmedAt` is older
than 90 days (`src/knowledge/compact.ts:105-187`, `:235-240`, `:317-326`).
The shipped `grilling` skill shows the cycle run: its live
`learned-principles.md` holds no entry and its archive holds 16 superseded
ones, promoted into the shared skill's file.

**`MEMORY.md` is a note file with a size cap.** The scaffold creates it with
three sections, *Current focus*, *Decisions in flight* and *Environment notes*,
and a git-ignored `daily/` directory (`src/onboarding/memory-scaffold.ts:33-47`).
No code writes either; the generated `AGENTS.md` tells the agent to read
`MEMORY.md` and the current and previous day's daily logs at session start
(`src/onboarding/agents-generate.ts:472-477`).

```mermaid
%% caption: Forge's procedure memory admits a session on a verdict string, an evidence file or a commits signal, and a single label moves every unit a recall returned; knowledge status is honoured by skill prose and ignored by the context index
flowchart TD
  raw["Raw session transcript<br/>docs/sessions/.raw"]
  raw --> save["session.save<br/>commits = hex tokens<br/>that resolve in git"]
  save --> annot["Agent annotates:<br/>summary, decisions,<br/>remainingIssues, verdict?"]
  annot --> adm{"trajectory.index<br/>admission"}
  adm -->|"evidence file green<br/>(no writer in tree)"| unit
  adm -->|"verdict string<br/>matches GREEN_RE"| unit
  adm -->|"commits listed,<br/>no remainingIssues"| unit
  adm -->|"none of these"| rej["Rejected:<br/>no unit"]
  unit["units.yaml<br/>id trajectory:session"]
  unit --> stale{"Watermark older than<br/>newest session file?"}
  stale -->|"yes"| refuse["TRAJ-02:<br/>recall refused"]
  stale -->|"no"| rank["Score: tokens, path,<br/>bucket trust, utility,<br/>recency; top k, no floor"]
  rank --> rj["recalls.jsonl<br/>appended"]
  rj --> lab["outcome.record<br/>helped or hurt"]
  lab --> all["Every unit in that<br/>recall labelled"]
  all --> oj["outcomes.jsonl<br/>replayed on rebuild"]
  oj --> rank
  rank ~~~ ke
  ke["Knowledge entry<br/>status: active, stale,<br/>superseded, archived"]
  ke --> skill["Skill prose:<br/>apply active only"]
  ke --> ctx["context.index.build<br/>status not read"]
  ctx --> slate["context.assemble<br/>budgeted slate"]
```

## 3. Architecture

Forge is an npm package, `@warpgogol/forge`, for Node 24 and pnpm. `src/` is
the portable core — config, registry, validators, onboarding and the knowledge
library — and `os/` holds command modules, each registering commands with
declared reads and writes (`os/trajectory/trajectory.module.ts:23-131`).
`bin/` is the `forge` CLI. `skills/` ships 41 `SKILL.md` files that
`forge init` and `forge upgrade` copy into a consumer's `.agents/skills/`.

Every store is a file under the workspace root. Sessions are Markdown with
YAML frontmatter in `docs/sessions/`. The trajectory store is
`docs/.index/trajectory/units.yaml`, rewritten whole, and two append-only
journals beside it. The context store is `docs/.index/context/index.yaml`,
which its module contract calls a pure projection to drop and rebuild
(`os/context/handlers/index-build.ts:3-13`). Knowledge files sit beside each
skill's `SKILL.md`. There is no database, embedding or model call on any of
these paths; a committed test asserts the assemble path imports no model or
embedding provider (`os/context/handlers/no-model-deps.test.ts:24-41`).

An MCP server, `forge agent-tools serve`, exposes three meta tools and a
configurable front set. `command_run` validates arguments against a command's
manifest schema and runs it (`os/agent-tools/server.ts:100-122`, `:354-384`).
The only refusal is `forge.yaml`'s `agentTools.deny`, which is empty when
unset (`os/agent-tools/manifest.ts:89-93`).

### Deployment and ergonomics

Nothing runs besides the CLI. No key is needed to store or recall anything,
and nothing on the memory paths calls a model. Install is
`pnpm dlx @warpgogol/forge@latest create`, which scaffolds a whole project
around the memory rather than adding memory to one. Every store is
human-readable YAML, JSONL or Markdown and repairable by hand; the trajectory
and context indexes are meant to be deleted and rebuilt. The cost is
adoption of the whole governance layer: the memory paths assume Forge's
session format, skill layout and `forge.yaml`.

## 4. Essential Implementation Paths

- **Session capture.** `runSessionSave` converts raw ATIF transcripts into
  `docs/sessions/<timestamp>-<hash>.md`, routing the write to the owning
  checkout (`os/session/handlers/save.ts:228-240`). Metadata is extracted by
  regex: RFC ids, file paths, command names, and commit hashes verified
  against git (`:121-146`, `:361-363`). Semantic fields are left for the
  `fo-session-save` skill (`skills/fo/fo-session-save/SKILL.md:55-73`).
- **Procedure extraction.** `runTrajectoryIndex` lists live and archived
  sessions, applies `--session` and `--since`, admits by the three sources,
  builds units, merges a vendored shard with `--import`, replays journals,
  re-resolves bindings, and writes `units.yaml` with a `sourceWatermark` of the
  newest session filename (`os/trajectory/handlers/trajectory-index.ts:233-504`).
- **Procedure recall.** `runTrajectoryRecall` refuses with TRAJ-01 when the
  index is missing and TRAJ-02 when it is malformed, empty, unwatermarked or
  older than the newest session file (`os/trajectory/handlers/trajectory-recall.ts:93-164`).
  It scores every well-formed unit, sorts, slices to `k`, and appends a recall
  record with a derived id (`:183-245`).
- **Outcome feedback.** `runOutcomeRecord` finds the recall in the journal,
  increments `helped` or `hurt` on every unit that recall returned, appends to
  `outcomes.jsonl`, and rewrites `units.yaml` so trust is current without a
  rebuild (`os/trajectory/handlers/outcome-record.ts:168-198`).
- **Context assembly.** `runIndexBuild` catalogues session fields, knowledge
  entries, frictions, remediation rows, RFC and ADR headers, skill manifests,
  handoffs, queue decisions and trajectory units (`os/context/handlers/index-build.ts:83-339`).
  `runContextAssemble` scores and fills a token budget, charging a source's
  header once (`os/context/handlers/context-assemble.ts:133-245`).
- **Knowledge lifecycle.** `planCompaction` and `executeCompaction`
  (`src/knowledge/compact.ts:105-367`), run by `forge.skill.knowledge.compact`
  over the skill sources under the forge root
  (`os/core/handlers/knowledge-compact.ts:39-108`). `planKnowledgeSync` and
  `syncKnowledgeFile` merge package knowledge into a consumer's copies on
  `init` and `upgrade` (`src/knowledge/sync.ts:342-472`,
  `src/onboarding/upgrade.ts:355-370`).
- **Hot memory.** `scaffoldMemoryLayer` and `runMemoryCompact`
  (`src/onboarding/memory-scaffold.ts:88-135`, `src/onboarding/memory-compact.ts:62-189`).
  `knowledge.rebuild` rewrites marker-delimited regions of `MEMORY.md` or any
  declared target from authoritative rows, and refuses to blank-fill a region
  whose source produced none (`os/knowledge/handlers/knowledge-rebuild.ts:88-190`, `:118-126`).

## 5. Memory Data Model

`ProcedureUnit` carries `situation`, `continuation`, a `producer` of
`workshopId`, `sessionId`, `completedAt`, `verdictRef`, `sessionClass` and
`origin`, plus `source`, `tokens`, `text`, `usedBy` counters and
`utilityScore` (`os/trajectory/handlers/trajectory-index.ts:43-63`).
`workshopId` is `forge.yaml`'s `project.name`, falling back to the workspace
directory name (`:140-150`). `origin` is `local`, or `vendored` for a unit
merged from another workspace's shard (`:436-443`).

The journals are JSONL. A recall record holds `id`, `task`, `unitsReturned`
and `at`; an outcome record holds `recallId`, `helped`, `hurt`, `note` and
`at` (`os/trajectory/handlers/journal-io.ts:31-44`). Writes are `appendFile`
only, and a crash-truncated last line is dropped on read without losing the
file (`:73-107`). A one-time migration appends older YAML journals into JSONL,
deduplicated (`:177-243`).

Knowledge entries are the richest record: a stable id, a layer, a four-value
status, a `supersedes` list, an expiry date, a confirmation count, promotion
links in both directions, and, for `class: authz-relevant`, required
`authorityRefs` (`src/knowledge/schema.ts:26-41`). `knowledge.authz.probe`
fails an authorization-relevant entry with no authority reference as KAUTHZ-01
(`os/knowledge/knowledge.module.ts:64-87`). Consumer-authored entries take
`L-K-NNNN` ids so they cannot collide with the package's `K-NNNN`.

There is no scope key on any record. A store is the repository it sits in.
Time is `created`, `lastConfirmedAt` and `expiresAt` on knowledge entries and
`completedAt` on units; none records when something became true.

## 6. Retrieval Mechanics

**Trajectory recall is lexical, weighted and always full.** A task token of
three or more characters scores 2 per hit against the task kind, recent
actions and text; a `--paths` term scores 3 per matching path class; producer
trust adds up to 2, `utilityScore` adds half its value, and a unit under six
months old adds up to 1 (`os/trajectory/handlers/trajectory-recall.ts:183-224`).
Trust is `helped / (helped + hurt)` per `{workshopId, sessionClass}` bucket,
0.5 when unlabelled (`:166-181`). Every unit receives the trust term, so a
unit with no lexical or path overlap still scores, and the slice to `k`
returns up to `k` units whatever they match (`:225-226`). Ties sort by id.

**Recall refuses rather than serving a stale index.** If a session file newer
than the index's watermark exists, recall returns TRAJ-02 and no units
(`:157-164`). The context path only warns in the same situation
(`os/context/handlers/context-assemble.ts:196-214`).

**Context assembly is a budgeted slate over many kinds.** Score is lexical
hits with prefix tolerance times a kind weight, recency over a year, path
hits, and small bonuses for knowledge confirmations and friction recurrences
(`os/context/handlers/context-assemble.ts:72-131`). Knowledge entries weigh
most at 1.2. The default budget is 4,000 tokens, estimated at four
characters per token (`:140`, `os/context/handlers/index-build.ts:64-66`).
Every slate unit carries its source anchor and the reasons it ranked.

**Neither ranked path is reached by an agent instruction.** No skill and no
generated `AGENTS.md` line names `trajectory.recall` or `context.assemble`;
the only guidance is a human-facing guide (`docs/guides/verification-and-evidence.md:13-24`).
An agent reaches them by running the CLI or through `command_run`. What an
agent reads by instruction is whole files: `MEMORY.md`, two daily logs, and
each skill's knowledge files at that skill's start.

## 7. Write Mechanics

Writes are explicit commands or agent edits. `session.save` is
deterministic; the agent fills the semantic fields. Knowledge entries and
`MEMORY.md` bullets are written by the agent under skill instructions, some of
which ask the operator first (`skills/fo/fo-memory-sync/SKILL.md:151`) and
none of which is enforced by code. `trajectory.index` rewrites `units.yaml`
whole on each run; the journals are the durable part.

**One label credits every unit in a recall.** `outcome.record` takes a recall
id and `--helped` or `--hurt` and applies it to each unit the recall
returned (`os/trajectory/handlers/outcome-record.ts:170-180`). With the
default `k` of 5, a task that used one procedure and ignored four labels all
five. The `recalled` counter is incremented once per recall however many
labels it receives (`:168-170`).

**Correction of knowledge is status, archival and a size cap.** Compaction is
operator-invoked and mechanical; semantic merging is the `fo-knowledge-distill`
skill's job (`src/knowledge/compact.ts:3-9`). `memory.compact` removes whole
bullets from the top of *Environment notes* until `MEMORY.md` fits its
4,096-character default budget, never touches the two protected sections, and
leaves git as the only record of what went (`src/onboarding/memory-compact.ts:1-11`,
`:62-96`, `src/onboarding/memory-scaffold.ts:26`).

**Upgrade merges by id and never removes.** `planFileSync` appends every
package entry whose id the consumer's file lacks, keeps the consumer's
version of a shared id, and reports it as a conflict
(`src/knowledge/sync.ts:362-372`). Its contract says deletions are never
propagated (`:7`). Two consequences follow. An entry the package later
marks superseded stays as the consumer last received it. And an upstream entry
a consumer deletes from its copy is appended again at the next
`forge upgrade`; marking it superseded instead keeps the id and survives.

### Operational cost

No write blocks on a model. A new session is recallable only after
`trajectory.index` runs, and recall refuses until then, so the lag is
whatever the operator's habit is. Every index run re-reads every session and
both journals, so its cost grows with the session archive rather than with the
day's work. The context index takes the last 200 live sessions
(`os/context/handlers/index-build.ts:95`). Nothing is injected per turn by
code; the context slate is bounded by its budget, and what the agent reads by
instruction is bounded by the 4,096-character `MEMORY.md` cap and the
knowledge budgets `forge doctor` reports.

## 8. Agent Integration

The integration is instructions plus a CLI. `forge init` and `forge upgrade`
copy the skills, and `forge.agents.generate` writes an `AGENTS.md` whose memory
section tells the agent what to read at session start;
the section is advisory by its own wording
(`src/onboarding/agents-generate.ts:472-477`). Skills tell the agent when to
read and append knowledge files. Agents with shell access run `forge`
commands; MCP clients get `command_search`, `command_describe` and
`command_run`, which together reach every command, including
`trajectory.outcome.record`, `knowledge.conflicts.resolve` and
`memory.compact`, unless a deny list names them.

Adapting the trajectory store to another agent means producing Forge's
session frontmatter: `commits`, `commands`, `files`, `types`, `date`, and a
`verdict` or an evidence file if the admission is to mean more than a commit
signal.

## 9. Reliability, Safety, and Trust

**Provenance is recorded on procedure units and not checked on the default
path.** `verdictRef` names what admitted a unit, and the rebuild drop is a real
mechanism for evidence files (`os/trajectory/handlers/verdict-binding.test.ts:275-294`).
Nothing in this tree writes those files, so a consumer's units bind
`verdict:<value>`, which an agent writes, or `signal:commits`, which a
transcript quoting any existing commit satisfies.

**Vendored units are confined and shape-checked.** A shard must declare
`forge/trajectory-shard@1`; malformed units are skipped and counted, numeric
fields must be finite, and a binding path outside the workspace root is
unresolvable (`os/trajectory/handlers/trajectory-index.ts:98-101`, `:188-220`,
`:390-450`). On export a path binding is rewritten to the verdict string it
resolved, so the consumer trusts the origin's word, weighted by the origin's
bucket (`:153-181`). The comment at `:382-385` says vendored units are merged
at trust *review*; no field or filter carries that.

**The knowledge lifecycle has no reader in code that excludes.** The status
field is read to count budgets, to skip stale and archived entries in
duplicate detection, and to choose what compaction archives
(`src/knowledge/budgets.ts:97`, `src/knowledge/promote.ts:41-45`,
`src/knowledge/compact.ts:135`). `context.index.build` parses each entry's
fence and keeps `layer`, `confirmations` and `created`, not `status`
(`os/context/handlers/index-build.ts:121-156`). A stale principle therefore
competes in the context slate at the highest kind weight, boosted by the
confirmations it earned before going stale.

**Compaction and the copies agents read are in different places.**
`forge.skill.knowledge.compact` finds Forge's own skills under the forge
root — `packages/forge`, `node_modules/@warpgogol/forge`, or the source tree
(`os/core/handlers/knowledge-compact.ts:47-72`,
`src/config/forge-config.ts:873-894`). A consumer's agents read the copies in
`.agents/skills/`, which compaction does not visit for those skills.

**The memory files are under the agent's write access.** `AGENTS.md`,
`MEMORY.md`, knowledge files and session frontmatter are files the agent edits
as part of its work. The trust-boundary controls in the README — a frozen
policy surface and CODEOWNERS on `forge.yaml`, `.forge/`, `hooks/` and
workflows — do not name them.

**No mark, and four came close.** `trust_state` is withheld because the
withholding states exist as a field and are honoured only by skill prose:
the one code path that serves knowledge to a task, the context index, does not
read the field. `negative_eval` is withheld because the must-not cases assert
on `units.yaml`, the store, rather than on a recall result
([section 10](#10-tests-evals-and-benchmarks)). `audit_log` is withheld because
`recalls.jsonl` and `outcomes.jsonl` record retrievals and feedback, not
mutations; `units.yaml`, knowledge files and `MEMORY.md` are rewritten in place,
and git history is the only record of what changed.

`human_review` is withheld
because the operator questions in `fo-memory-sync` and the grilling skill are
instructions to the model, and every writing command is reachable through
`command_run`. `scope_enforced` does not apply: each repository is its own
store, and the producer buckets weight trust without filtering. `expiresAt` is
a record expiry, not a validity interval, so `bitemporal` does not apply
either. Sync by id union is the opposite of a `tombstone`.

## 10. Tests, Evals, and Benchmarks

The trajectory path has seven test files covering admission, binding,
confinement, journal truncation and migration, trust buckets and staleness
(`os/trajectory/handlers/*.test.ts`). They are specific: one flips a green
evidence file to red and asserts the next rebuild rejects the session
(`os/trajectory/handlers/verdict-binding.test.ts:275-294`); another asserts a
vendored unit with an unresolvable binding is absent from `units.yaml` beside
an admitted local unit (`:176-203`). The context path has five, including a
recall-at-budget evaluator, `context.slate.eval`, whose dev set directory
`docs/context-devset/` is not in this tree. The knowledge library has tests
for schema, compaction, promotion, serialisation and sync
(`src/knowledge/*.test.ts`, `src/knowledge/__tests__/`).

The negative assertions are about the index file, not about a recall result:
the red session's test checks counts, and the drop tests check
`units.yaml` with `not.toContain` (`os/trajectory/handlers/trajectory-index.test.ts:85-90`,
`verdict-binding.test.ts:202`). No case asserts that a recall leaves out a
hurt or unrelated unit, or that the context slate leaves out a superseded
entry. That is why `negative_eval` is withheld.

No benchmark of retrieval quality is committed and no paper is cited. The
README's fleet table is the project's own line-count instrument, and the
README says so.

## 11. For Your Own Build

### Steal

- **Bind each admitted memory to the evidence that admitted it, and re-resolve
  it on rebuild.** A path, a recorded value or a named signal, written on the
  record, makes "why is this here" answerable and lets evidence turning red
  retire the memory.
- **Keep labels in append-only journals and the index as a projection.** A
  rebuilt index replays the journals, so feedback outlives every schema change.
- **Refuse to serve an index older than its sources.** A watermark of the newest
  source and a hard error costs one comparison.
- **Require an authority reference on authorization-shaped knowledge.** A
  class marker plus a blocking check stops a remembered permission from
  standing on recollection alone.

### Avoid

- **An admission gate whose evidence the producer writes.** If the agent fills
  `remainingIssues` and `verdict`, admission measures the agent's account of
  itself.
- **Labelling a result set instead of the item used.** Credit every recalled
  unit and the units that were ignored learn as fast as the one that helped.
- **A lifecycle enforced in prose beside a code path that serves the same
  records.** Put the status filter in the indexer the slate reads.
- **Sync by id union without a removal record.** A deletion downstream comes
  back, and a supersession upstream never arrives.

### Fit

Forge is a governance framework with memory inside it, and the memory only
makes sense if the whole framework is adopted: its session format feeds the
trajectory store, its skills write the knowledge files, and its `AGENTS.md`
tells the agent what to read. A team already running Forge gets procedure recall
and a principle lifecycle at no infrastructure cost. A team that wants memory
for an existing agent should read the trajectory module for its admission and
journal design and build the rest itself.

## 12. Open Questions

- What writes `missions/<id>/evidence/validation-report.json` upstream, and
  does a consumer workspace ever have one?
- Is the trust *review* the shard-merge comment names meant to become a field
  that recall filters on?
- Should `outcome.record` take the unit ids that were used rather than the
  recall?
- Should `context.index.build` drop non-active knowledge entries, and should
  compaction visit `.agents/skills/` copies?
- Is `forge.skill.knowledge.compact` meant to run against
  `node_modules/@warpgogol/forge` in a consumer workspace?

## Appendix: File Index

- **Trajectory store:** `os/trajectory/trajectory.module.ts`,
  `os/trajectory/handlers/trajectory-index.ts` (`runTrajectoryIndex`,
  `ProcedureUnit`, `verdictRefResolvesGreen`, `isShardUnit`),
  `trajectory-recall.ts` (`runTrajectoryRecall`), `outcome-record.ts`
  (`runOutcomeRecord`), `journal-io.ts` (`appendJsonl`, `readJsonl`,
  `nextRecallSeq`).
- **Sessions:** `os/session/handlers/save.ts` (`runSessionSave`,
  `buildSessionMarkdown`, `extractCommitHashes`),
  `os/session/frontmatter-io.ts`.
- **Context:** `os/context/handlers/index-build.ts` (`runIndexBuild`),
  `context-assemble.ts` (`scoreUnit`, `runContextAssemble`),
  `context-slate-eval.ts`.
- **Knowledge:** `src/knowledge/schema.ts`, `parse.ts`, `serialize.ts`,
  `compact.ts`, `sync.ts`, `promote.ts`, `budgets.ts`;
  `os/core/handlers/knowledge-compact.ts`; `os/knowledge/knowledge.module.ts`
  and its three handlers.
- **Hot memory:** `src/onboarding/memory-scaffold.ts`,
  `src/onboarding/memory-compact.ts`, `src/onboarding/agents-generate.ts`.
- **Agent surface:** `os/agent-tools/server.ts`, `manifest.ts`, `serve.ts`;
  skills `fo-session-save`, `fo-memory-sync`, `fo-knowledge-distill`,
  `shared/grilling`, `shared/knowledge`.
- **Tests:** `os/trajectory/handlers/*.test.ts`,
  `os/context/handlers/*.test.ts`, `src/knowledge/*.test.ts`,
  `src/knowledge/__tests__/`.

### Recorded searches

Run with `git grep` and `grep` from the tree root at the pinned revision.
Each pattern was first run against a term it ought to match.

- `git grep -l 'validation-report' -- ':!.vitest'` — four files, all under
  `os/trajectory/`: the reader, its module declaration and two tests. No
  writer.
- `git grep -n -E 'trajectory\.recall|context\.assemble' -- skills src/onboarding`
  — no match; control `git grep -c -E 'trajectory\.recall' -- docs` matches
  three files.
- `grep -n 'status' os/context/handlers/index-build.ts` — lines 58, 130
  (a comment), 203, 224, 228 and 345; only the RFC and ADR header reads
  `fm.status`, and no line reads a knowledge entry's status.
- `git grep -n -E 'meta\.status' -- src os ':!*.test.ts' ':!**/__tests__/**'`
  — `budgets.ts:97`, `:200`, `compact.ts:135`, `:146`, `:162`,
  `promote.ts:42`; no retrieval path.
- `grep -n -E '\.filter\(|hurt' os/trajectory/handlers/trajectory-recall.ts`
  — token filters, the `isShardUnit` shape filter and the trust bucket sums;
  no filter on `hurt`, `utilityScore` or score.
- `grep -n -E 'remainingIssues|verdict:' os/session/handlers/save.ts` — no
  match; control `grep -c 'commits' os/session/handlers/save.ts` returns 8.
- `git grep -n -E 'unlink|rmSync|rm\(|trashPath' -- os/trajectory os/context src/knowledge ':!*.test.ts' ':!**/__tests__/**'`
  — no match; control `git grep -c -E 'trashPath' -- os/session/handlers/save.ts`
  returns 3.
- `git grep -n -E 'create_memory|memory/daily' -- src os bin` — the
  generated `AGENTS.md` text and the scaffold; no code writes a daily log.
- `git ls-files | grep -i -E 'RFC-1472'` — no match; the RFC the
  trajectory store cites is not in the tree.

## History

**2026-12-12** — [`e75d8e20a35532426cbe2bb8184c13e9f14dd764`](https://github.com/syrokomskyi/forge/commit/e75d8e20a35532426cbe2bb8184c13e9f14dd764) — first report, at e75d8e2 (the tip of `main`, a merge reconciling the export history, dated 11 December 2026). GitHub's default branch `develop` stands at 8f82fb3, 1 December 2026, a smaller tree that `main` is 2,145 commits ahead of, and the README says changes merge to `main`, so `main` was pinned. No mark. Screened before reading: one `AGENTS.md`, read as data; one build-time execution; two dependency files inside the cooldown window; one unpinned surface. `SECURITY.md` asks for private disclosure. Read with `git grep` and `sed`; nothing installed, built or run.
