---
title: "ARTEX"
eyebrow: "Rule-built lessons that retire when the verdict behind them is reversed"
description: "A self-hosted Go penetration-testing platform on PostgreSQL whose agents share an asset graph, inherit earlier tasks' findings, and can receive rule-built lessons."
root: ../..
page_kind: system
source_name: "BaaRai/ARTEX"
source_url: https://github.com/BaaRai/ARTEX
archive_name: "BaaRai--ARTEX"
revision: 1418228fc374b9df6bcb2fa1dded695571bf7ceb
revision_url: https://github.com/BaaRai/ARTEX/commit/1418228fc374b9df6bcb2fa1dded695571bf7ceb
analyzed_at: 2026-12-14
licence: "AGPL-3.0, with use restrictions the README adds as terms from the maintainers; the web UI template is MIT, and the knowledge pack is under MITRE and OWASP terms"
size: "323,654 lines of Go in 1,269 files, 170,898 of them tests; db/ is 58,215 lines, server/ 107,848, agent/ 50,532. The lessons subsystem is 691 lines and Dreamer 1,158 outside tests"
activity: "2,934 commits from 26 July to 14 December 2026. The original author's 381 end on 7 October 2026 and the fork's maintainer's 1,651 begin the next day; the head is the v0.7.2 tag"
tests: "3,369 Go test functions in 817 test files, run in CI against PostgreSQL 16 with the race detector; thirty-one cover lessons, one more covers scope approval on the lesson read, and twenty-eight cover Dreamer. I ran none"
capabilities: "trust_state, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "lessons, a finding's triage status at goal proof, and a fact's server-computed provenance at goal proof — every list returns a triaged finding and an unverified fact with their labels | db/lessons.go:405-419, :452, :318-328, db/notification.go:567-620, agent/tools.go:1663-1750, :2085-2130 | `retireLessonsIfEmptyQ` sets a lesson's stored status to `retired` when a changed disposition has withdrawn its last live evidence row, the selection query excludes `retired`, and a later confirmation returns the row to `candidate`; `adopted` has no writer. `prove_goal` refuses a finding whose status is `false_positive`, `duplicate` or `ignored`, and writing one of those statuses reopens a goal the finding had proved unless another valid proof remains. A fact the server cannot tie to a recorded tool result or operator message of its own intent is stored `unverified`, and `prove_goal` refuses it and any fact with missing provenance | db/lessons_test.go:504, agent/fact_provenance_test.go:254, db/goal_reopen_test.go:8, agent/fact_capture_scope_test.go:278"
  scope_enforced: "asset graph, the agent's list_assets inside a task, and the company key on lessons — only operator-approved scope rows count; the Auto and chat agents query unscoped, and both duplicate checks on `report_finding` read any task's findings on a shared asset | db/asset_dsl.go:602-656, db/task_assets_context.go:66-89, db/exploration_sources.go:18-47, db/lessons.go:78-96, :451-454 | `QueryDSLInScope` and `GetByIDsInScope` join assets to the scope rows of the task and its direct source tasks that carry `approved_by_operator`, and add `id IN (SELECT id FROM target)`; every exploration-graph read an agent is handed carries one `exploration_id`, and other tasks are reachable only through one hop of live `task_relations`. A lesson is selected when its company is among the task's approved `company` rows, or when it and the task both have none. A row written through `add_task_scope` is stored unapproved and widens neither read. With no task id the asset query is global | db/assets_test.go:1161, db/asset_dsl_or_scope_test.go:29, db/exploration_sources_test.go:92, db/lessons_test.go:96, db/task_scope_read_approval_test.go:16"
  audit_log: "coverage ledger only — assets have no mutation record, a lesson's evidence rows keep each withdrawal with no record of when a row was added, and Dreamer's batches record one writer's insertions | db/coverage_ledger.go:155-197, db/schema.sql:1648-1660 | `RecordCoverage` upserts one current row per task, surface and risk area and inserts every write into `coverage_ledger_history` in the same transaction; no statement updates or deletes history rows. No product code reads the table, and it is deleted with its task | db/coverage_ledger_test.go:100"
  negative_eval: "scope boundaries on the asset, exploration and lesson read paths, and a retracted lesson | db/exploration_sources.go:80-87, db/asset_dsl.go:627, db/lessons.go:450-454, db/task_assets_context.go:80 | committed cases assert that an indirect source task's fact is invisible, that a running source intent does not appear in inherited lists, traces, search or detail, that an out-of-scope asset is absent from a scoped query and from one whose `OR` branch names it, that another company's lesson and a company-less lesson are absent from a task's selection, that an agent-written scope row exposes neither an asset nor a company's lesson until the operator approves it, and that a lesson retired by a reversed disposition is not selected, each beside rows that must be returned | db/exploration_sources_test.go:8 and :92, db/assets_test.go:1161, db/asset_dsl_or_scope_test.go:29, db/lessons_test.go:96 and :504, db/task_scope_read_approval_test.go:16"
stack_storage: "postgres, files"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "Several: an asset row keyed on its value; an exploration node (goal, intent, fact, finding, hint, digest) with a state and a server-stamped origin; a coverage row per surface and risk area; a lesson, a kind, cue and action built by string rules from one finding, with a status and evidence rows; and a Dreamer batch of model-proposed candidates"
  storage: "PostgreSQL: one global assets table, per-task exploration nodes and edges with anchors to assets, a coverage ledger with a history table, three lesson tables, Dreamer batch and state tables; content-addressed files for captured request and response evidence"
  retrieval: "No search engine. Each planner round is rebuilt from windowed newest-first reads of the task's graph with cursors and digests for the rest; lessons are one SQL query filtered by company, category and status, capped at eight rows with no cursor"
  write: "Agent tools write assets, facts, findings and coverage; a person sets a finding's disposition over an authenticated route; lessons are extracted by rule when a disposition changes, a retest completes or the task ends, with no model call. An opt-in per-task Dreamer pass writes model-proposed facts and open intents into the graph. A fingerprint match, or a confident decision-model match when a profile is set, drops a `report_finding` call unless the caller passes `force_register`"
  update_delete: "Asset upserts overwrite scalars and union arrays with no history; facts are append-only; cold regions are folded into digests that keep their members; a changed disposition marks a lesson's evidence row withdrawn in the same transaction, retires the lesson at zero live rows, and reopens a goal the finding had proved; a lesson has no edit or delete path"
  scoping: "A task reads assets inside its operator-approved scope rows and graph nodes of itself plus at most eight direct source tasks; a lesson is served to tasks of its approved company and category, and a company-less lesson to every task with no approved company. Rows an agent adds are stored unapproved. One permission level for every signed-in user, no tenants"
  integration: "A Go server with an embedded web UI; planner, worker, retester and platform agents on an external agent SDK; lessons framed in the nonce envelope and appended to the planner and worker system prompts when an environment flag is set"
  background: "A compaction pass folds settled graph regions into model-written digests; lesson extraction runs inside a disposition change and a completed retest, and after a terminal task status; Dreamer, off by default per task, reads recent activity once a minute at most and publishes candidates with their write-back"
  trust: "A finding's disposition is set by a person, gates which lesson is built, is copied onto the node the agents read, and is refused as goal proof when false positive, duplicate or ignored, reopening a goal it had proved; a lesson is `candidate` or `retired` and the selection excludes retired rows; a fact carries a provenance the server computes from its intent's recorded tool results and operator messages, and an unverified fact, Dreamer's included, proves nothing"
  strengths: "Explicit one-hop task inheritance that is read-only by construction and tested negatively, operator approval as the key on both scoped reads, a nonce-framed envelope for stored text re-entering prompts, digests that hide and never delete, evidence bound to recorded work, and lessons and goals that lose their support in the transaction that reverses the verdict behind them"
  risks: "Lessons of tasks with no approved company form one pool shared by every such task; Dreamer writes model-proposed facts and open intents into the graph with no per-candidate approval; a finding dropped by either duplicate check leaves a log line and no row; no lesson can be edited or deleted"
---

## 1. Executive Summary

ARTEX is a self-hosted penetration-testing platform in Go on PostgreSQL. A
planner splits a goal into intents, workers run tools, and results are written
into two graphs: a global asset graph and a per-task exploration graph. This
report covers only what the system remembers across turns and tasks.

It carries `trust_state`, `scope_enforced`, `audit_log` and `negative_eval`.
`audit_log` sits on the coverage ledger alone.

**Licence and provenance.** `LICENSE` is the unmodified AGPL-3.0 text. The
README then adds permitted and prohibited uses, calls them additional terms
from the maintainers, and says use of the project means agreement
(`README.md:1236-1285`); code review and academic research are listed as
permitted. `web/` is MIT, a third party's UI template, and `knowledge/NOTICE`
puts the generated knowledge pack under MITRE's and OWASP's own terms, one of
them CC-BY-SA-4.0. The README describes the repository as the maintained
community continuation of a project whose original repository is not
public (`README.md:1225`), and its history holds the original author's
commits to 7 October 2026. The Go module path and the agent SDK dependency
carry the original owner's name, and the SDK was not opened for this reading.

**Cross-task memory has three forms, and the oldest is the soundest.**

- **Inheritance.** A task may name up to eight source tasks. Its agents then
  read the sources' facts, findings and finished intents, tagged as inherited,
  through one hop of live relations (`db/exploration_sources.go:18-47`). Graph
  writes cannot cross: every node mutation carries the receiving task's
  `exploration_id`.
- **The asset graph.** One table for the installation. An agent inside a task
  sees only assets matched by the operator-approved scope rows of that task and
  its sources (`db/task_assets_context.go:66-89`).
- **Lessons.** A rule turns each triaged finding into one line of text for
  later tasks (`db/lessons.go:160-311`). No model writes it. Injection is off
  unless `ARTEX_RSI_LESSONS=inject`.

**A lesson follows the verdict behind it, in the verdict's transaction.** Each
lesson holds evidence rows naming the finding or retest it came from. A
disposition change runs the extraction before it commits. The extraction
marks that finding's rows withdrawn on lessons of the opposite kind and sets a
lesson with no live row to `retired`, which the selection excludes
(`db/notification.go:504-521`, `db/lessons.go:339-359`, `:405-419`, `:452`).
Withdrawn rows stay, one per withdrawal, so a retired lesson names what it
rested on and when each support was lost.

**A false-positive verdict stops goal proof and undoes it.** The disposition
is copied into the finding node's payload in the same transaction, every
finding list an agent reads carries it, and `prove_goal` refuses a finding
marked `false_positive`, `duplicate` or `ignored` (`agent/tools.go:1745-1750`).
Writing one of those statuses also sets a goal the finding had proved back to
`open`, unless another valid proof remains (`db/notification.go:586-620`).

**A fact needs recorded work behind it.** The server looks for a fact's
evidence in the recorded tool results of its own intent, or, for a fact
declared `operator_input`, in a recorded operator message, and stores the
result as `provenance`. A fact it cannot tie is `unverified` and proves no
goal (`agent/tools.go:2085-2130`, `:1663-1744`).

**The scope rows the reads follow are the operator's.** Every `task_scope`
row carries `approved_by_operator`. The planner's `add_task_scope` stores
rows with the flag false, and both the asset query and the lesson scope
lookup join only rows where it is true (`db/task_assets_context.go:80`,
`db/lessons.go:78-96`). A committed test writes a row through the agent's
path and asserts that neither an asset nor a company's lesson comes back
until the operator approves the same entry.

**A model pass can add to the graph without review.** Dreamer, off by default
per task, reads recent activity and facts, asks a model for candidates with
literal citations, stores the batch for display and writes each candidate into
the graph in the same transaction: a fact labelled `unverified`, or an open
intent. No person approves a candidate first.

**A finding can be declined before it is stored.** `report_finding` first
looks for a finding with the same deterministic fingerprint, on by default,
and then, when the operator names a decision-model profile, asks that model.
A match returns the matched ids and writes nothing. The caller can repeat the
call with `force_register`.

## 2. Mental Model

A lesson is a triaged finding restated by rule, kept while its evidence
stands.

```mermaid
%% caption: a fingerprint match, or an optional decision-model check, can drop a reported finding before it is stored; a finding's disposition is copied onto the node agents read, refused as goal proof when false positive, and gates which lesson a string rule builds; a changed disposition, in one transaction, reopens a goal the finding had proved, marks the lesson's evidence withdrawn and retires the lesson at zero live rows; the lesson key reads only operator-approved company rows; Dreamer writes unverified facts and open intents with no approval step; the selection serves unretired lessons inside a nonce frame
flowchart TD
    T["target response<br/>(untrusted)"] --> W["worker: report_finding<br/>(vulnclass, summary)"]
    W --> DUP{"fingerprint match, then<br/>decision model when<br/>a profile is set"}
    DUP -->|"no match, error, low<br/>confidence, or force_register"| F[("findings row<br/>status = pending")]
    DUP -->|"match"| DROP["not stored: matched ids<br/>returned, log line only"]
    OP["operator: PATCH or bulk<br/>status route"] --> F
    RT["completed retest<br/>(a person opens it)"] --> F
    F -->|"same transaction"| N["finding node payload:<br/>status label"]
    N --> PG{"prove_goal"}
    PG -->|"false_positive,<br/>duplicate, ignored"| REF["refused:<br/>goal stays open"]
    PG -->|"other status, with<br/>verified bound traffic"| MET["goal met"]
    MET -->|"finding later given one of<br/>those three, same transaction"| RO2["goal back to open unless<br/>another valid proof remains"]
    DR["Dreamer, opt-in per task:<br/>model reads activity"] -->|"no approval step"| DF["fact marked unverified,<br/>or open intent"]
    DF -.->|"refused as proof"| PG
    F -->|"same transaction"| X{"extraction: status change,<br/>completed retest; also task end"}
    X --> MC{"approved company rows<br/>in the task's scope"}
    PL["planner: add_task_scope<br/>stored unapproved"] -.->|"not read"| MC
    MC -->|"two or more"| RO["withdraw only,<br/>write nothing"]
    MC -->|"one or none"| EX["string rules, no model;<br/>company id, or NULL"]
    EX --> L[("rsi_lessons<br/>candidate or retired")]
    EX -->|"verdict changed: set<br/>withdrawn_at on evidence"| RET["retire a lesson with<br/>no live evidence"]
    RO --> RET
    RET --> L
    L --> SEL["next task: not retired;<br/>its companies, or NULL<br/>when it has none; LIMIT 8"]
    SEL --> R["render, stop at 1,800<br/>characters, nonce-framed"]
    R -->|"inject mode"| SYS["planner and worker<br/>SYSTEM prompt"]
    style DROP fill:#7f1d1d,color:#fff
    style DF fill:#7f1d1d,color:#fff
```

## 3. Architecture

A Go server, a PostgreSQL schema of 59 tables in one idempotent file with 36
numbered migrations beside it that add 18 more, an agent package (planner,
worker, main agent, retester, compactor, Dreamer) on an external SDK, and a
Next.js UI. A `users` table with server-side session rows backs sign-in
(`db/migrations/0029_users.sql:14`). A route is either public (sign-in,
health, readiness) or needs a session, and every session has the same reach
(`server/perm/perm.go:12-17`). No memory table carries a user or tenant key.

| Memory surface | Scope | Written by |
| --- | --- | --- |
| Asset graph | Installation | Agent tools, scan ingest, HTTP |
| Exploration graph | Task, plus direct sources on read | Planner and worker tools, Dreamer |
| Coverage ledger, history and frontier | Task | Worker's `record_coverage`, the operator's waiver |
| Cold digests | Task | Background model pass |
| Dreamer batches | Task | Background model pass, opt-in per task |
| Lessons | Company and category, or the company-less pool | Rule-based extraction |
| Task scope rows | Task | Task creation, the operator, the planner, asset inserts |
| Task credentials | Task | Agent or operator |
| Skills directory | Installation | The platform agent only |

Each planner round is rebuilt from a graph overview, the coverage line and the
planner's own todo list. The todo list lives in a Go map on the planner struct
(`agent/planner.go:58-63`, `:131-140`).

A task runs in goal mode or coverage mode. Coverage mode materialises a
frontier of surface, risk area and actor cells and keeps the task open until
every cell is settled; a cell's state is overwritten in place, and an
operator's waiver stamps the signed-in name on the row
(`db/coverage_frontier.go:788`).

### Deployment and ergonomics

Docker Compose with PostgreSQL, or a single binary with the UI embedded. The
lessons flag appears in `RSI.md` and `docs/rsi-lessons.md` and in no README,
example environment file or UI. Dreamer has a per-task switch in the task's
settings, off by default, over an authenticated route (`server/server.go:904-906`).

## 4. Essential Implementation Paths

| Path | Location |
| --- | --- |
| Lesson text normalisation | `db/lessons.go:42-57` |
| Lesson scope lookup | `db/lessons.go:78-132` |
| Extraction rules | `db/lessons.go:160-311` |
| Dedupe key and upsert | `db/lessons.go:59-64`, `:313-331` |
| Evidence insert, withdrawal and retirement | `db/lessons.go:240-247`, `:339-419` |
| Selection query | `db/lessons.go:426-479` |
| Extraction inside a verdict's transaction | `db/lessons.go:500-538`, `db/notification.go:504-557` |
| Rendering | `db/lessons.go:545-576` |
| Wiring into the agents | `server/lessons.go:41-66`, `agent/data_envelope.go:60-68` |
| Lesson tables | `db/schema.sql:1586-1630`, `db/migrations/0012_lesson_withdrawn.sql`, `0013_lesson_evidence_history.sql` |
| Scoped asset read | `db/asset_dsl.go:602-656`, `db/task_assets_context.go:66-89` |
| Scope rows, approval and the planner's tool | `db/task_scope.go:84-142`, `:188-311`, `agent/tools_insert.go:512-530` |
| Task inheritance | `db/exploration_sources.go:18-47`, `:80-87` |
| Fact write, labels and provenance | `agent/tools.go:2085-2240`, `db/exploration.go:2124-2136` |
| Duplicate checks on `report_finding` | `agent/tools.go:1896-1935`, `agent/finding_fingerprint.go:226-318`, `agent/triage.go:324-378`, `db/finding_dedup_pool.go:26-72`, `server/triage.go:24-42` |
| Fact-only block | `db/exploration.go:1259-1293`, `agent/planner.go:422-475` |
| Goal proof refusals | `agent/tools.go:1626-1793` |
| Statuses that invalidate a goal, and the reopen | `db/notification.go:559-620` |
| Graph overview windows | `agent/tools.go:580-790` |
| Data envelope | `agent/data_envelope.go:37-57` |
| Coverage ledger and history | `db/coverage_ledger.go:155-197` |
| Cold digests | `agent/compaction.go:102-165`, `db/digest.go:133-272` |
| Dreamer pass and write-back | `agent/dreamer.go:75-250`, `server/dreamer_background.go:257-291`, `db/dreamer_background.go:163-289` |
| Finding disposition routes | `server/server.go:1001-1002` |
| Disposition write and node mirror | `db/notification.go:636-687` |

## 5. Memory Data Model

**Asset.** One row per domain, IP, subdomain, app, service or endpoint, unique
on its value with no task or company in the key (`db/schema.sql:84-92`). It
carries `task_ids`, a company with a `company_source` of `explicit` or
`scope`, and three record times: `created_at`, `last_seen`, `updated_at`.

**Exploration node.** `kind` is one of `begin`, `goal`, `intent`, `fact`,
`finding`, `hint`, `digest`, with a JSON payload, a `state` and an `origin`
stamped by the server from the calling agent; Dreamer's nodes carry
`dreamer`. Edges are `spawns`, `derived_from`, `yields`, `proves`, `covers`.
An anchor row links a node to an asset.

**Fact.** A summary, a detail, an evidence string, a `confidence` of
`observed` or `inferred`, a `source` from a fixed list that includes
`target_response`, `tool_output`, `operator_input` and `inference`, and an
optional `observation_scope` naming the host, path, method and actor a
negative result covers (`agent/tools.go:2013-2030`). The agent declares
those. The server adds a `provenance` (`:2085-2130`):

- `recorded_activity` when every evidence line of a `tool_output` fact is in
  one recorded tool result of the fact's intent and none was echoed from a
  tool's input, or when a `target_response` fact's evidence is in that
  intent's activity;
- `operator_input` when the evidence is in a recorded operator message of
  that intent, a row only the chat route writes
  (`db/exploration.go:2124-2136`, `server/engine.go:1901`);
- `unverified` otherwise. The source is lowered to `inference` and an
  `observed` confidence to `inferred` (`agent/tools.go:2179-2186`).

Until
[`d477c118fdbe97ab9a19d479a4c6e05b65c5c7ef`](https://github.com/BaaRai/ARTEX/commit/d477c118fdbe97ab9a19d479a4c6e05b65c5c7ef)
on 28 November 2026 a fact could also be labelled `captured_traffic`, matched
against a capture store shared by every task, and `operator_input` was taken
on the agent's word. Migration 0017 relabels the captured facts `unverified`
and retires digests that repeated the old label.

**Finding.** A node plus a `findings` row whose `status` starts at `pending`
(`db/schema.sql:1243`) and is the person's disposition: `confirmed`,
`false_positive`, `duplicate`, `ignored`, `risk_accepted` and others. Two
more columns sit beside it: `report_state` for the report stage, and
`verification_status`, set from the quotes an agent supplies with its report
or by a completed retest. Neither feeds a lesson or goal proof. Evidence binds
a finding to content-addressed snapshots of captured requests and responses.

**Scope row.** A `task_scope` row is a company, root domain, subdomain,
address, range, registration number or keyword (`db/schema.sql:792`), with a
`source` of `auto`, `agent` or `manual` and an `approved_by_operator` flag
(`db/migrations/0023_task_scope_operator_approval.sql:4`). Only the operator's
route, a retarget and task creation set the flag; `AddAgentScope` and
`AddAutoScope` always leave it false (`db/task_scope.go:188-215`). A task
spawned by an agent inherits approval for a company only when that company's
whole inventory is operator-approved and the calling task holds an approved
link to it (`db/tasks.go:206-213`, `:466-485`). An agent's addition that
widens a declared scope is stored with `expanded` set, which keeps it out of
the sandbox's egress list (`db/task_scope.go:298-305`,
`db/task_scope_egress.go:112`).

**Lesson.** `kind` (`positive`, `negative`, `caution`), `cue`, `action`,
optional category and company, a `status`, and a `dedupe_key` that is a hash of
kind, scope, cue and action. Support is not stored; it is the count of
evidence rows with no `withdrawn_at`, taken at read time. A partial unique
index allows one live row per lesson and source and any number of withdrawn
ones (`db/schema.sql:1607-1618`). The status column accepts `candidate`,
`adopted` and `retired`. Product code writes `retired` and returns a row to
`candidate`; `adopted` appears only in the CHECK constraint and in tests that
set it with SQL (`db/schema.sql:1596-1597`).

The company comes from the task's approved `task_scope` rows of kind
`company`. A task with exactly one gets that id on its lessons, and a task
with none gets NULL (`db/lessons.go:127-132`). A task declared by domain
alone has no company.

**Dreamer batch.** One row per task and input window, holding the model's
candidates with the cited sources and, for each candidate, the id of the node
it became (`db/migrations/0032_dreamer_candidates.sql`, `0034_dreamer_background.sql`).
The first result for an input hash is never rewritten.

No field records when something about a target was true, as distinct from when
it was written. `bitemporal` is withheld.

## 6. Retrieval Mechanics

### The planner's view of its own task

`graphOverviewDataFor` is injected into every planner round as windows over
the graph, each newest first: thirty open intents, twelve recent finished ones,
ten findings, twenty facts not folded into a digest, fifteen digests
(`agent/tools.go:620`, `:747`, `:690`, `:713`, `:755`). Each finding in the
window carries its triage status, and `findings_total` counts the findings not
marked `false_positive`, `duplicate` or `ignored` (`:668-671`, `:699-701`).
The rest stay reachable. `list_facts` pages by cursor, `list_findings` lists
up to 500, and a folded region opens with `expand_digest`. Dreamer's facts and
intents are ordinary nodes and appear in these windows like any other.

After the overview comes a block naming up to ten finished intents that
yielded facts and no finding, newest first, each with its fact count and 140
characters of its summary inside the nonce frame
(`db/exploration.go:1259-1293`, `agent/planner.go:436-475`). It asks the
planner to register each as a finding or say why it is not one.

### Other tasks

`…WithSources` readers append the direct source tasks' nodes, tagged with the
source task id. An inherited intent is visible only once it is terminal, so a
running source task's in-flight work never enters another task's frontier
(`db/exploration_sources.go:80-87`). The overview's share for related tasks is
capped at 48,000 runes, 8,000 per source (`agent/tools.go:836-840`).

### Assets

`list_assets` inside a task goes through `scopeTargetCTE`: the task and its
direct sources, joined to their approved scope rows by company, root domain,
subdomain, IP range or registration number, and the query adds
`id IN (SELECT id FROM target)` (`db/asset_dsl.go:627`,
`db/task_assets_context.go:80`). Membership is by scope row, not by which task
produced the asset. With no task id, the platform and chat agents get the
unscoped query (`db/asset_dsl.go:603-605`).

The operator's asset list takes a company id, and `QueryDSLForCompany` appends
`company_id = $n` outside the compiled expression (`db/asset_dsl.go:516-575`).
No agent tool calls it.

The query language compiles a disjunction inside one pair of parentheses, so
the scope clause appended with `AND` binds the whole expression
(`db/asset_dsl.go:297`, `:318`). Until
[`84a623bf2deae56a5660108a234fe437dca8e9ef`](https://github.com/BaaRai/ARTEX/commit/84a623bf2deae56a5660108a234fe437dca8e9ef)
on 20 November 2026 it did not: `a OR b` compiled to
`(a) OR (b) AND id IN (…)`, and the first branch returned assets from the
whole installation. v0.6.0 is on the unparenthesised side of that commit.

No read filters on `last_seen`; it orders results only.

### Lessons

One query (`db/lessons.go:437-460`). It keeps rows that are not `retired`,
whose category is NULL or the task's, and whose company is one of the task's
approved companies. A row with no company is kept only for a task that has no
approved company either (`:451-454`). It orders company matches first, then
category matches, then positive before negative before caution, then live
support, with `LIMIT 8` for injection and 50 for the HTTP preview. Both scope
terms are written `col IS NOT NULL AND col = …`, so a NULL never sorts ahead
of a match.

So a store of five lessons of one company, three of a second and four with
none serves five to a task of the first company, four to a company-less task,
and eight to a task approved for both companies.

Rendering stops at the first entry that would pass 1,800 characters
(`db/lessons.go:566-568`). A cue may run to 160 characters and an action to
320, so three full-length lessons fill the block and a long early entry hides
shorter later ones. The function returns the ids it rendered, and those are
what the usage log records (`server/lessons.go:55-65`). The block is fixed
when the task's agents are built.

## 7. Write Mechanics

### Facts, findings, coverage

Workers call `record_fact`, `report_finding` and `record_coverage`. A fact is
created `confirmed` with its origin stamped by the server and its provenance
computed before the node is written (`agent/tools.go:2151-2240`); no tool or
route edits or deletes one, and migration 0017 is the one statement that
rewrites fact payloads. A fact's asset anchors must name existing assets. A
coverage write that exceeds a field limit is refused instead of truncated
(`db/coverage_ledger.go:140-149`), and in coverage mode the same transaction
moves the matching frontier cell.

### The duplicate checks on `report_finding`

Two checks run before a finding is stored, and `force_register` skips both
(`agent/tools.go:1896-1935`).

- **Fingerprint, on by default.** A hash of the normalised vulnerability
  class, the asset ids and the affected path or parameter. It is compared
  with the task's findings, its direct sources' and up to 100 findings of
  **any other task** sharing an asset id. A finding whose status is
  `false_positive`, `duplicate` or `ignored` is skipped
  (`agent/finding_fingerprint.go:214-318`). When any of the three parts
  cannot be extracted there is no fingerprint and the check passes.
- **Decision model, off by default.** A setting names a model profile
  (`server/triage.go:24-42`). With one, the same two pools, cut to ten by
  vulnerability class, a shared endpoint token and recency, go to the model
  with each finding's class, severity, name and 400 characters of summary
  (`agent/triage.go:324-378`, `:402-483`). It answers with one id or `none`,
  and an id it was not offered counts as `none`. A match at or above 0.5,
  unless the operator changes it, ends the call.

A match returns the matched finding's two ids, and the candidate's summary,
evidence and traffic references are written nowhere. A log line is the only
trace. No client, an empty pool, a transport error and a low confidence all
fall through to the normal write.

Three properties of the path:

- **The writer overrides the verdict.** The suppressed agent and the agent
  passing `force_register` are the same agent, and the tool description
  advertises the flag.
- **The model's pool ignores triage status.** The fingerprint check reads a
  finding's status; no query or filter on the model's path does, so a
  finding marked `false_positive` is offered to the model as a duplicate
  target like any other.
- **The advice names a tool the caller lacks by default.** The answer tells
  the agent to extend the matched finding with `update_finding_report`, which
  is bound to the reporter and Auto agents. That tool refuses a finding of a
  task other than the caller's (`server/orchestration.go:536-551`), so for a
  match from the cross-task pool the advice cannot be followed.

### Dreamer

A server worker checks once a minute for a running task whose Dreamer switch
is on. One pass reads up to twenty unprocessed activity records and four
recent facts of that task, with stored credentials removed, excluding
thinking and usage records and Dreamer's own output
(`db/dreamer_background.go:123`, `server/dreamer_background.go:293-401`).
The sources go to the model inside the nonce frame with no tools
(`agent/dreamer.go:102-155`). It may return six proposals, each citing one to
four sources by a literal quote that must appear in the cited text; a cited
source from another task fails the whole pass (`agent/dreamer.go:157-250`).

Publication locks the task and its switch row, checks that the task is
running and the model profile unchanged, stores the batch and writes each
proposal into the graph (`db/dreamer_background.go:163-289`):

- `candidate_fact`, which must cite an activity, becomes a fact with source
  `inference`, confidence `inferred` and provenance `unverified`;
- `relation` becomes a fact carrying `supports`, `contradicts`, `duplicates`
  or `supersedes` and two fact ids, and nothing in the product reads those
  fields;
- `advice` becomes an open intent linked to the task's origin fact.

Nothing updates an existing node, so Dreamer cannot retire or revive one. Its
facts are refused as goal proof like any unverified fact. Its intents are
ordinary open intents with no evidence requirement beyond the citation. A
pass costs one model call with a two-minute deadline, at most 48 a day per
task, and disabling the switch leaves what it wrote in place.

### Assets

Each upsert overwrites a scalar column with the newest non-null value and
unions arrays (`db/assets.go:740-757`). When two tasks disagree about a status
code or a page title, the later one replaces the earlier and nothing keeps the
old value.

### Scope rows

Task creation writes the company rows the operator chose, approved. After
that the rows have four writers: the operator's route and a retarget, which
write approved rows, and the automatic row for each host a worker inserts and
`add_task_scope`, which write unapproved ones. The planner and the operator's
chat agent hold the tool (`agent/tools.go:2984`, `agent/tools_insert.go:801`),
and it accepts every kind, including `company` by name or id
(`agent/tools_insert.go:512-530`). An unapproved row counts toward coverage
and grants no read and no network egress.

### Lessons

`ExtractLessonsForTask` reads each finding of the task with its newest
completed retest and applies four rules (`db/lessons.go:254-308`):

- `confirmed`, `resolved` or `fixed` gives a **positive** lesson, and a second
  one when that retest reproduced it.
- A retest verdict of `fixed` or `inconclusive` on such a finding gives a
  **caution**.
- `false_positive`, `duplicate`, `ignored` or `risk_accepted` gives a
  **negative** lesson that begins `Do not re-report without new mechanics` and
  ends with the status.
- `pending` and `in_progress` give nothing and withdraw nothing.

The first and third rules also withdraw. A positive disposition marks the
finding's evidence withdrawn on negative lessons. A negative one marks it
withdrawn on positive lessons, on cautions, on every retest of the finding,
and on any negative lesson whose action differs from the one being written
(`:273`, `:291-305`). A lesson left with no live evidence is set to `retired`,
and an upsert that meets a retired row with no live evidence sets it back to
`candidate` (`:405-419`, `:318-328`).

Restoring support inserts a row. The insert conflicts only with a live row
for the same lesson and source, so a finding confirmed again gets a new live
row beside its withdrawn one (`:240-247`).

A task with more than one approved company writes no lesson, because the row
has one company column, and withdraws as usual (`:165-168`).

The extraction has five callers. The single and the bulk disposition change
and a completed retest run it inside their own transaction, so the verdict,
the goal reopen and the lesson change commit together, and an extraction
error rolls the verdict back (`db/notification.go:513`, `:551`,
`db/finding_retests.go:286`). A terminal task status and
`POST /api/tasks/{id}/lessons/extract` run it on its own
(`server/manager.go:1915`, `server/lessons.go:104`).

A finding's status has three writers in product code, all through
`SetFindingStatusTx`: the operator's authenticated `PATCH`, a bulk route for
several findings, and a completed retest whose verdict is `fixed`
(`db/notification.go:636-687`, `db/finding_retests.go:281`). The retest
verdict comes from the retester agent, in a session only a person can open. No
planner, worker or Dreamer path takes a finding status.

Deduplication needs identical text. Positive and negative actions embed the
finding's free-text summary, so two tasks merge into one lesson only when
their summaries match; cautions hold only the cue and verdict and merge
widely. Text is cut by runes, 160 for the cue and 320 for the action, and a
negative action cuts the summary so the status suffix survives
(`db/lessons.go:42-57`, `:287-290`).

### Operational cost

Lessons cost one query per task start and no model call. Extraction runs
inside every disposition change whatever the lessons flag says. Digests cost one
model call per folded block, with bodies reused when a block's member set and
content version are unchanged. Dreamer, where switched on, costs at most one
model call per task every five minutes, recorded in its own usage columns.

## 8. Agent Integration

The lessons block is appended to the system prompt of the planner and the
worker and to no other agent. `frameLessonsBlock` wraps it in the nonce-framed
envelope with a fresh nonce per assembly and the marker stem rewritten inside
the content (`agent/data_envelope.go:60-68`, `agent/planner.go:672`,
`agent/worker.go:729`). Every other derived field goes in the user message
inside the same frame: recent facts, findings, digests, related-task data,
intent summaries, the assets an intent targets, and hints and credentials
written by an agent (`agent/data_envelope.go:81-86`, `:116`). The file's own
comment prices it: the frame marks data and cannot stop a model from
following it (`:15-16`). The lessons block is the one framed field placed in
the system prompt.

**`human_review` is withheld.** A person's disposition is what admits most
lessons, and the agent that wrote the finding holds no tool that sets it.
Three things keep the mark off. A model's retest verdict also admits lessons:
`fixed` sets the finding's status and yields a positive lesson with a caution
beside it. What is reviewed is the finding: a lesson's own status is written
by the extraction rule and by nobody else, and candidates are injected as they
stand. And Dreamer's candidates are displayed to a person after they are
in the graph; the per-task switch is the only gate.

## 9. Reliability, Safety, and Trust

### A triage verdict gates goal proof and undoes it

`SetFindingStatusTx` writes the status to the `findings` row and to the
finding node's payload in one transaction (`db/notification.go:657-670`).
Every finding read an agent has carries it: `list_findings`, the related-task
overview, `node_detail`, and the list injected into each planner round
(`agent/tools.go:1171-1214`, `:699-701`). An inheriting task reads the same
node and sees the same label.

`prove_goal` refuses a finding whose status is `false_positive`, `duplicate`
or `ignored`, and the round overview's `findings_total` leaves those three out
(`agent/tools.go:1745-1750`, `:1200-1213`). A finding must also hold captured
traffic whose host matches its asset, checked on the server (`:1752-1761`).
Evidence must be a node of the task's own graph, so an inherited fact or
finding proves nothing, and a goal the operator waived cannot be marked met
(`:1645-1661`).

Writing one of the three statuses reopens what the finding had closed. In the
same transaction, each goal the finding's node `proves` goes from `met` to
`open`, unless another proof of that goal would pass the gate: a finding
whose status is not one of the three, or an observed fact that is neither
`target_response` nor `unverified` (`db/notification.go:586-620`). The
`proves` edge is kept. `prove_goal` and the reopen read one list of
invalidating statuses (`:567-579`), and
`TestFindingStatusReopensProvedGoals` covers the single, bulk and retest
paths (`db/goal_reopen_test.go:8`).

These refusals are in the agent core and apply with lessons off.

Three limits:

- **`risk_accepted` proves a goal, by decision.** The list's comment says it
  marks a real finding whose risk is accepted, and a test pins that it proves
  a goal and never reopens one (`db/notification.go:564-566`,
  `agent/fact_provenance_test.go:286`). The lesson rule files the same status
  as negative, `Do not re-report without new mechanics`.
- **The reopen changes the goal node only.** The statement touches no task
  row. Whether a task that had finished on that goal runs again was not
  traced.
- **The node state does not move.** A false-positive finding's node stays
  `confirmed`; `dismissed` exists in the schema and has no writer outside one
  test.

### Scope rows: the operator's flag is the read key

`scopeTargetCTE` joins `task_scope` on `approved_by_operator=true`
(`db/task_assets_context.go:80`), and the lesson scope lookup filters the same
column (`db/lessons.go:78-96`). `add_task_scope` reaches `AddAgentScope`,
which never sets it (`db/task_scope.go:210-215`). So a row the planner adds,
of any kind, changes the coverage denominator and neither read. The fix is
[`323a4ebfad574c354c17109765ded598ebac354a`](https://github.com/BaaRai/ARTEX/commit/323a4ebfad574c354c17109765ded598ebac354a)
on 30 November 2026, released in v0.7.1, and
`TestAgentScopeDoesNotGrantReadsUntilOperatorApproved` covers the asset query,
the read by id, the lesson selection and the task's company list, each first
unapproved and then approved (`db/task_scope_read_approval_test.go:16`).

The same flag governs sandbox egress, and a company approval freezes the
domains and ranges it covered into `task_scope_egress` at approval time
(`db/migrations/0024_task_scope_egress.sql`). Rows present when the
column arrived were backfilled: `manual` rows approved, `agent` and `auto`
rows not.

### Lessons of company-less tasks form one pool

A lesson's company is NULL when its source task had no approved company row,
and a NULL row is selected for every task that has none, inside the category
(`db/lessons.go:127-132`, `:452`). Tasks declared by domain alone are exactly
those tasks, and so is a task an agent spawned for a company the operator has
not fully approved. Two unrelated engagements declared that way read each
other's lessons. A positive lesson's text is the finding summary, which names
the source target's endpoints. `docs/rsi-lessons.md:84` states the rule, the
maintainer treats the pool as a product decision, and injection is off by
default.

Two more routes lead into the pool:

- **Rows written before 17 November 2026.** Until that day's change the scope
  lookup read `tasks.company_id`, which task creation does not fill, so every
  lesson was stored with no company. No migration rescopes them, and the
  dedupe key includes the company, so a new extraction writes a scoped twin
  beside the old row.
- **A deleted company or category.** Both foreign keys are
  `ON DELETE SET NULL` (`db/schema.sql:1594-1595`), so deleting a company moves
  its lessons into the company-less pool.

### Dreamer writes without a reviewer

A Dreamer fact is labelled `unverified` and its source `inference`, so the
gates that read provenance hold: it proves no goal and it does not count as
the remaining proof when a finding's verdict reopens a goal. Nothing else
reads the label. The fact sits in the planner's fact window, and an advice
intent sits in the open-intent window, framed as data like other summaries.
`docs/dreamer-background.md:15` says so: candidates are added without
per-candidate approval and can affect later steps.

Three narrower points:

- **A `supersedes` or `contradicts` relation changes nothing.** It is stored
  as fact text with two ids, and no product code reads `relation`,
  `from_fact_id` or `to_fact_id`.
- **A restated claim outlives its source's verdict.** A Dreamer fact quoting
  a finding's activity is linked to the activity by text only, so a later
  false-positive verdict on the finding does not reach it.
- **Cross-task input is refused.** Every source must belong to the task, and
  one that does not fails the pass, so Dreamer cannot carry one task's
  activity into another's graph.

### What a withdrawal keeps

The withdrawal is an `UPDATE` that sets `withdrawn_at` on the live evidence
row (`db/lessons.go:341-351`, `:365-375`). A retired lesson keeps its cue,
action, status and the rows naming each finding and retest it rested on.

A restored support is a new row, so each withdrawal keeps its own timestamp:
a finding confirmed, reversed, confirmed, reversed and confirmed again leaves
three evidence rows, one live, and a second run of the last step adds none.

The rows are not a mutation log. An evidence row has no creation time, so it
says when a support was withdrawn and not when it was given, and the lesson's
own status changes are an overwritten column with `updated_at`. Dreamer's
batches record one writer's insertions and nothing else. `audit_log` rests on
the coverage ledger alone.

Four edges:

- **A change inside the negative group replaces the lesson.**
  `false_positive` followed by `duplicate` leaves the first lesson `retired`
  with its row withdrawn and the second `candidate`.
- **A retired lesson returns when another finding matches it.** A second
  finding with the same cue and summary sets a retired lesson back to
  `candidate`, the withdrawn row beside the live one.
- **A reopened finding withdraws nothing.** Moving a confirmed finding back to
  `pending` leaves its positive lesson selectable, by design and under test
  (`db/lessons_test.go:881`).
- **A deleted source cannot be withdrawn.** No statement edits or deletes a
  lesson row. Deleting the source task or finding leaves the lesson with an
  evidence row naming an id that is gone, and extraction, which walks the
  task's existing findings, cannot reach it.

Because the extraction shares the verdict's transaction, a failure in it
refuses the verdict: the status change, the goal reopen and the lesson change
roll back together (`db/lessons_test.go:1586`). That holds with the lessons
flag off.

The usage table `rsi_lesson_usage` records the rendered ids and has no reader
outside one test.

### Why three marks are withheld

`human_review` and `bitemporal` are covered above.

**`tombstone`.** Three near-misses. The negative lesson is a line of prompt
text that the write path never consults: a re-reported finding lands as a new
`pending` row. The fingerprint check does consult stored findings on the write
path and deliberately skips dismissed ones, so a re-report of a false
positive is stored. The model check can match a dismissed finding, but it is
a judgement, off by default, and lifted by the caller's own `force_register`.
The retired lesson is keyed on a hash of its text, and the upsert does consult
it, but a retired row with no live evidence is exactly the row it revives. The
branch that keeps a retired row retired applies when live evidence remains, a
state only hand-written SQL produces (`db/lessons.go:318-328`,
`db/lessons_test.go:790`).

**`trust_state` rests on three fields.** The lesson status filters the
selection. The finding's triage status filters goal proof and the overview
count, reopens a goal it had closed, and is a label everywhere else. A fact's
`provenance` is computed by the server at write time and never changes;
`unverified` is refused as goal proof and filters no read. A fact's
`confidence` and `source` are the agent's declaration, corrected downward by
the provenance check.

## 10. Tests, Evals, and Benchmarks

3,369 `func Test` in 817 test files. CI starts PostgreSQL 16 and runs the
whole suite under the race detector, a second plain run, `gofmt`, `go vet`,
an advisory job on the newest Go release, and `govulncheck`
(`.github/workflows/ci.yml`). I ran none of it.

**The boundary tests are the strong part.**
`TestExplorationDirectSourceReadView` asserts that a source of a source is
invisible, that a live source intent is absent from the frontier, the
inherited list and finding lineage, and that an inherited fact cannot be
mutated through the receiving store (`db/exploration_sources_test.go:92`).
`TestInheritedActivityReadsRequireTerminalIntent` asserts five read paths do
not return a reopened intent (`:8`). `TestQueryDSLInScopeMembership` tags
in-scope assets with a foreign producer task, to show membership is by scope,
and asserts out-of-scope ids are absent (`db/assets_test.go:1161`).
`TestQueryDSLInScopeOrDoesNotEscape` runs a query whose first branch matches
an asset on each side of the boundary and fails if the outside one returns
(`db/asset_dsl_or_scope_test.go:29`).
`TestQueryDSLForCompanyOrDoesNotEscape` does the same for the operator's
company filter, with a disjunction naming two companies (`:90`).
`TestAgentScopeDoesNotGrantReadsUntilOperatorApproved` writes a subdomain row
and a company row through `AddAgentScope`, asserts the asset and the
company's lesson are absent, then approves the same entries and asserts both
return (`db/task_scope_read_approval_test.go:16`).

**Lessons have thirty-one tests**: twenty-six in `db/lessons_test.go`, three
in `server/lessons_test.go`, one on the frame and one on the migration.

- **Scope and order.** `TestTaskLessonsUsesTaskScopeAndRanksCompanyFirst`
  inserts the generic row last, so that id order alone would rank it first,
  and asserts that a company's task sees its own lesson only, that a
  company-less task sees no company lesson, and that neither company sees the
  other's (`db/lessons_test.go:96`).
- **Withdrawal.** `TestExtractLessonsRetractsReversedDisposition` walks
  confirmed, false positive, confirmed, and fails if the retired positive is
  selected (`:504`). `TestDispositionChangeExtractsLessons` changes the status
  through the product call and checks the lesson without calling the
  extraction (`:925`). `TestReconfirmingFindingPreservesWithdrawalHistory`
  counts the rows after a second confirmation, and
  `TestLessonExtractionFailureRollsBackStatusAndRetest` injects an extraction
  error and expects the old status (`:1491`, `:1586`). Others cover a lesson
  shared by two findings, every retest of a reversed finding, a change inside
  the negative group, a task that gained a second company, and an unfinished
  retest.
- **Text and frame.** A multi-byte cut, full-length CJK lessons against the
  character cap, the rendered-id return, and a lesson that tries to close its
  own frame (`:50`, `:79`, `:62`, `agent/data_envelope_test.go:209`).

**Goal proof.** `TestProveGoalRefusesFalsePositiveFinding` proves a goal with
a false-positive finding, expects the refusal and an open goal, then proves it
with a confirmed one (`agent/fact_provenance_test.go:254`).
`TestFindingStatusReopensProvedGoals` meets a goal, writes each invalidating
status and expects it open, and expects it met when a second finding or an
observed tool-output fact remains (`db/goal_reopen_test.go:8`).
`TestProveGoalOperatorInputSummaryMustMatchEvidencePG` records an
`operator_input` fact whose summary is not in the quoted operator message and
expects the goal to stay open, then one whose summary is, and expects it met
(`agent/fact_capture_scope_test.go:278`). `TestProveGoalRefusesLinkedTaskFactPG`
refuses an inherited fact (`:152`). `TestGraphOverviewFindingListCarriesStatus`
checks the label and the count (`agent/tools_overview_test.go:56`).

**The duplicate checks have twenty-three tests**, twenty-one for the model
check in four files and two for the fingerprint. The fingerprint test
suppresses a repeat with no client configured, then marks the first finding
`false_positive` and expects the repeat stored
(`agent/finding_fingerprint_test.go:75`).
`TestReportFindingForceRegisterOverridesSuppression` stores a finding, expects
the same report suppressed with one row left, then expects `force_register`
to store a second (`agent/triage_override_test.go:37`). The client in that
test answers "duplicate" to everything.

**Dreamer has twenty-eight tests** in seven files, on a fake provider: the
default-off switch, leases, the daily budget, citation checks, cross-task
sources, credential removal, and one node per candidate with no duplicate on
a repeated window. They establish nothing about model quality or about any
effect on planning.

`TestFactOnlyIntents` requires an intent with a finding beside its facts to be
absent from the fact-only list (`db/fact_only_intents_test.go:9`).

No lesson test deletes a company, and none reads a task's status after its
goal reopens. No test calls the cross-task pool query, and no test of the
model check sets a finding's status.

`RSI.md` cites six arXiv papers as the source of the design's ideas, and the
identifiers resolve to the titles it names. The lesson admission rule is taken
from [Harness²](../harness2/), which `db/lessons.go:15-20` and the schema
comment name: no lesson without a cue, an action and evidence. ARTEX has no
paper of its own. `scripts/benchmark/` holds a runner and one ground-truth
file, and `scripts/xbow_bench.py` drives an external validation set; results
go to ignored or caller-named files and none is committed. Nothing in the tree
measures whether lessons or Dreamer help.

## 11. For Your Own Build

### Steal

**Make cross-task inheritance explicit, one hop and live.** A named relation,
a cap, a query on every read so a deleted source disappears, and only finished
work visible. Read-only falls out of scoping every graph write to the receiver.

**Key every scoped read on who approved the row.** Let agents write scope for
coverage, and have the read join only rows the operator's route wrote. Test it
by writing the same entry both ways.

**Frame stored text when it re-enters a prompt.** A per-message random nonce
on both markers, and the marker stem neutralised inside the content.

**Key a lesson's support on its sources, and withdraw without deleting.** One
evidence row per finding or retest lets a reversed verdict withdraw exactly
its own support, a lesson shared by two findings survives the loss of one, and
a retired lesson can say what it rested on.

**Run the correction in the verdict's transaction.** The status, the lesson
withdrawal and the goal reopen commit together or not at all; the end-of-task
pass is the fallback.

**Undo what a claim closed when the claim falls.** Keep the proof edge, check
for another valid proof, and reopen the goal in the same statement.

**Give a restored support a new row.** A partial unique index over live rows
keeps extraction idempotent and every withdrawal dated.

**Tie a fact to recorded work on the server.** Look for the evidence in the
intent's tool results, or in a recorded operator message for a fact the agent
attributes to the operator, before trusting the labels the agent chose.

**Make a consolidation pass cite its sources literally.** Dreamer refuses a
proposal whose quote is not in the cited record, and a pass that cites
another task's record.

**Rank a nullable scope match with `IS NOT NULL AND =`.** A bare
`(col = $1) DESC` sorts NULL first in PostgreSQL. Test the order with the
unscoped row inserted last.

**Parenthesise a compiled filter before appending the scope clause.** Test it
with a disjunction whose first branch matches a row on each side.

**Log what was rendered, not what was selected.** Have the renderer return the
ids that fitted.

**Let summaries hide and never delete.** A digest covers its members while
they stay cold, a revived member reappears, and a re-compression starts from
the source nodes.

### Avoid

**Do not let NULL be a scope.** A missing company, a deleted company and a row
written before scoping existed all land in one pool that every company-less
task reads.

**Do not write a model's proposal into the working set before a person sees
it.** A display of candidates after the write is a record, not a review.

**Do not store a relation nothing reads.** A `supersedes` that retires nothing
reads as a correction to a person and to the planner.

**Do not drop a suppressed write without a row.** A duplicate verdict that
leaves only a log line gives a person nothing to overturn.

**Do not let one status mean two things.** `risk_accepted` proves a goal and
writes a lesson that says not to report it.

### Fit

The inheritance model and the scoped asset read suit any multi-task agent
platform with one operator who approves scope. The lessons subsystem is rule
built, evidence linked, company scoped, framed and off by default. It is safe
to turn on where every task has exactly one approved company, and not across
tasks declared by domain alone. Dreamer suits an operator who reads the
candidate tab; where every planner input must be reviewed, leave it off.

## 12. Open Questions

- **Who retires or adopts a lesson by hand?** `RSI.md:53-55` calls status
  changes owner actions, the tests set both states with SQL, and no route does.
- **How will a multi-company task attribute a finding?**
  `docs/rsi-lessons.md:73-77` calls per-finding company attribution a later
  change.
- **Does a finished task run again when its goal reopens?** The reopen writes
  the goal node and nothing else.
- **Should the model check skip dismissed findings, as the fingerprint check
  does?** The code does not say whether the difference is intended.
- **Are Dreamer's relations meant to act?** A `supersedes` or `contradicts`
  is stored and read by nothing.
- **Is the outcome card's company meant to come from `task_scope` too?**
  `db/task_outcome.go:60` reads `tasks.company_id`, the column task creation
  does not fill.
- **Does restoring an archived task renumber its findings?** If it does, a
  second extraction adds evidence for the same underlying finding. Not traced.
- **What does the agent SDK persist?** Session compaction and transcripts live
  in a dependency this reading did not open.

## Appendix: File Index

| File | Role |
| --- | --- |
| `db/lessons.go`, `server/lessons.go` | Lesson extraction, withdrawal, selection, rendering, wiring |
| `db/lessons_test.go`, `server/lessons_test.go` | Twenty-nine of the thirty-one lesson tests |
| `docs/rsi-lessons.md`, `RSI.md` | The project's description of the loop |
| `db/schema.sql`, `db/migrations/` | 59 tables and 36 migrations |
| `db/asset_dsl.go`, `db/task_assets_context.go`, `db/assets.go` | Asset reads and upserts |
| `db/task_scope.go`, `db/tasks.go`, `agent/tools_insert.go` | Scope rows, approval, and the tools that write them |
| `db/task_scope_read_approval_test.go` | The scope-approval test on both reads |
| `db/exploration.go`, `db/exploration_sources.go` | The per-task graph and inheritance |
| `db/coverage_ledger.go`, `db/coverage_frontier.go` | Coverage ledger, its history and the frontier |
| `db/digest.go`, `agent/compaction.go`, `agent/coldgraph.go` | Cold digests |
| `agent/tools.go`, `db/finding_traffic.go` | Graph overview, facts, findings, goal proof |
| `agent/finding_fingerprint.go`, `agent/triage.go`, `db/finding_dedup_pool.go`, `server/triage.go` | The duplicate checks on `report_finding`, their cross-task pool and settings |
| `agent/finding_fingerprint_test.go`, `agent/triage_test.go`, `agent/triage_override_test.go`, `agent/triage_review_test.go`, `server/triage_review_test.go` | The duplicate-check tests |
| `agent/dreamer.go`, `server/dreamer_background.go`, `db/dreamer_background.go`, `docs/dreamer-background.md` | Dreamer |
| `agent/data_envelope.go`, `agent/data_envelope_test.go` | The nonce-framed envelope and the lessons frame |
| `agent/planner.go`, `agent/worker.go` | Where the lessons block joins the system prompt |
| `db/findings.go`, `db/notification.go`, `db/finding_retests.go` | Finding status writers and the node mirror |
| `db/exploration_sources_test.go`, `db/assets_test.go`, `db/asset_dsl_or_scope_test.go` | The boundary tests |
| `agent/fact_provenance_test.go`, `agent/fact_capture_scope_test.go`, `agent/tools_overview_test.go`, `db/goal_reopen_test.go` | Goal-proof refusals, fact provenance, the overview label and the reopen |

### Recorded searches

Run with `/usr/bin/git` in a full clone at the pinned commit.

- `git grep -c -E '^func Test' -- '*.go'`, summed — 3,369.
- `git grep -n -E 'UPDATE rsi_|DELETE FROM rsi_' -- . ':!*_test.go'` — `db/lessons.go:341`, `:365` and `:410`: two evidence withdrawals and the retirement update; no statement edits or deletes a lesson row.
- `git grep -n -E 'rsi_lesson' -- '*.go' ':!*_test.go' ':!db/lessons.go'` — nothing; no task, finding, company or category path touches a lesson.
- `git grep -n -E "'retired'|'adopted'" -- . ':!*_test.go'` — `db/lessons.go:321`, `:411`, `:413`, `:450` and the CHECK at `db/schema.sql:1597`; `adopted` only in the CHECK.
- `git grep -n -E 'FROM rsi_lesson_usage|JOIN rsi_lesson_usage' -- .` — `db/lessons_test.go:470` only.
- `git grep -n -E 'ExtractLessonsForTask(Tx)?\(|syncLessonsFor(Finding|Findings)Tx\(' -- '*.go' ':!*_test.go'` — the five callers in section 7.
- `git grep -n -E 'approved_by_operator' -- '*.go' ':!*_test.go'` — the reads at `db/task_assets_context.go:80`, `db/lessons.go:81`, `db/task_context.go:309` and the egress builders; the writers set it true only in `AddOperatorScope`, the retarget, the operator's test-asset path and task creation.
- `git grep -n -E 'INTO task_scope' -- '*.go' ':!*_test.go'` — `db/retarget.go:206`, `db/task_scope.go:107` and `:115`, `db/tasks.go:404`, and the archive restore.
- `git grep -n -E 'addTaskScope\(\)' -- '*.go' ':!*_test.go'` — the goal-registration step, `PlannerTools` and `MainAgentTools`, and the definition.
- `git grep -n -E 'FindingFalsePositive|FindingPending|FindingRiskAccepted' -- 'agent/*.go' db/notification.go ':!*_test.go'` — `db/notification.go:564` and `:568` only: the comment excluding `risk_accepted` and the list.
- `git grep -n -E 'SetNodeState\(' -- '*.go'` — two product calls: `met` at `agent/tools.go:1764` and `stopped` in the retarget; `dismissed` is passed only at `db/exploration_sources_test.go:212`.
- `git grep -n -E "SET state *= *'open'" -- '*.go' ':!*_test.go'` — five statements: four on intents, and the goal reopen at `db/notification.go:589`.
- `git grep -n -E "worker='user' AND kind='user'|Worker: \"user\", Kind: \"user\"" -- '*.go' ':!*_test.go'` — the two readers in `db/exploration.go` and one writer, the chat route at `server/engine.go:1901`.
- `git grep -n -E 'DELETE FROM companies|DeleteCompany\(' -- db/lessons_test.go server/lessons_test.go db/task_scope_read_approval_test.go` — nothing.
- `git grep -n -E 'FROM tasks|GetTask\(|TaskStatus' -- db/goal_reopen_test.go` — nothing.
- `git grep -n -E '(UPDATE|DELETE FROM) coverage_ledger_history' -- .` — nothing.
- `git grep -n -E 'FROM coverage_ledger_history|JOIN coverage_ledger_history' -- . ':!*_test.go'` — nothing.
- `git grep -n -i -l lessons -- web extension scripts` — nothing.
- `git grep -n -E 'last_seen' -- 'agent/*.go' 'server/*.go' ':!*_test.go'` — `last_seen_at` of a session row only; no asset read.
- `git grep -n -E 'user_id|tenant_id' -- db/schema.sql` — nothing; the `users` table is in migration 0029 and no memory table references it.
- `git grep -n -i -E 'status|false_positive|disposition' -- agent/triage.go` — `agent/triage.go:183` and `:184` only, the HTTP status of the model's reply.
- `git grep -n -E 'duplicate_not_registered' -- '*.go' ':!*_test.go'` — `agent/tools.go:1915` and `:1928`; neither suppression branch writes a row.
- `git grep -n -E 'FindingsSharingAssets' -- '*_test.go'` — nothing.
- `git grep -n -E 'false_positive|FindingFalsePositive|SetFindingStatus|status=' -- agent/triage_test.go agent/triage_override_test.go agent/triage_review_test.go server/triage_review_test.go` — nothing.
- `git grep -n -E 'triageDuplicate\(|FindingsSharingAssets\(' -- '*.go' ':!*_test.go'` — `agent/tools.go:1923`, and the pool called from `agent/triage.go:342` and `agent/finding_fingerprint.go:240`.
- `git grep -n -E '(Query|Count)DSLForCompany\(' -- '*.go' ':!*_test.go'` — the definitions, the two unfiltered wrappers and `server/assets.go:384` and `:386`.
- `git grep -n -E "from_fact_id|'relation'|\"relation\"" -- '*.go' ':!*_test.go' ':!agent/dreamer.go' ':!server/dreamer*.go' ':!db/dreamer*.go'` — nothing; no reader of Dreamer's relation fields.
- `git grep -n -E 'UPDATE exploration_nodes' -- db/dreamer_background.go server/dreamer_background.go agent/dreamer.go` — nothing; Dreamer only inserts nodes.
- `git ls-files | grep -i -E 'bench|xbow'` — the two runners, their tests, `docs/XBOW_BENCHMARK.md`, a compose file and Go micro-benchmarks; no result file.

## History

**2026-12-14** — [`1418228fc374b9df6bcb2fa1dded695571bf7ceb`](https://github.com/BaaRai/ARTEX/commit/1418228fc374b9df6bcb2fa1dded695571bf7ceb) — 1,484 commits, 25 November to 14 December 2026, ending at the v0.7.2 tag. The four marks stand. Three criticisms are closed: `323a4ebf` makes both scoped reads join only operator-approved scope rows, `d477c118` ties an `operator_input` fact to a recorded operator message and retires `captured_traffic`, and `dccb0661` refuses `update_finding_report` on another task's finding. New: Dreamer, an opt-in per-task model pass that writes unverified facts and open intents with no per-candidate approval, and a default-on fingerprint duplicate check that skips dismissed findings. [Section 9](#9-reliability-safety-and-trust) holds what remains. Screen: no auto-run surface, ten dependency files inside the cooldown, build-time execution in `web/package.json`, two floating surfaces, a `web/.husky/pre-commit` hook. Nothing was built or run.

**2026-11-25** — [`3cb06383fd99ffe7686abe1d375de11da7cfad54`](https://github.com/BaaRai/ARTEX/commit/3cb06383fd99ffe7686abe1d375de11da7cfad54) — 166 commits, 21 to 24 November 2026. The lessons, scope, provenance and goal-reopen code is unchanged, every recorded search returns what it did, and the four marks stand. One addition touches the write path: an optional decision-model duplicate check on `report_finding`, whose pool includes findings of unrelated tasks on a shared asset and ignores triage status, and whose suppression leaves no row. [Section 7](#7-write-mechanics) has it. Also new: a planner block of finished intents with facts and no finding, a company filter on the operator's asset list, and wildcard scope lines. Earlier readings said writes cannot cross tasks; that holds for graph nodes, while `update_finding_report` writes a finding's report by node id with no task check, at this pin and the last. Screen: five manifests inside the cooldown, no auto-run hook. Nothing was built or run.

**2026-11-21** — [`c65034c50f946e80f89489d32dd92981f883cb1d`](https://github.com/BaaRai/ARTEX/commit/c65034c50f946e80f89489d32dd92981f883cb1d) — 25 commits on 21 November 2026, after the maintainer's [reply on issue 269](https://github.com/BaaRai/ARTEX/issues/269#issuecomment-7064693921). Three findings of the reading earlier that day are closed, each with a test: a false-positive, duplicate or ignored verdict reopens a goal the finding had proved, a restored support is a new evidence row so each withdrawal keeps its timestamp, and the extraction runs inside the verdict's transaction. `risk_accepted` proving a goal is the project's stated decision and is pinned by a test. Facts gained a server-computed provenance, and `trust_state` extends to it. One gap in that addition: a fact declared `operator_input` skips the check and can prove a goal. [Section 9](#9-reliability-safety-and-trust) holds what remains. Nothing was built or run; the evidence history was re-derived on a scratch PostgreSQL.

**2026-11-21** — [`22ae88afabf66e47e73644a0528d8b427c4c80b8`](https://github.com/BaaRai/ARTEX/commit/22ae88afabf66e47e73644a0528d8b427c4c80b8) — 226 commits, 17 to 21 November 2026, ending at the v0.7.0 release. [Pull request 391](https://github.com/BaaRai/ARTEX/pull/391), answering [issue 269](https://github.com/BaaRai/ARTEX/issues/269), closed five findings of the 19 November reading: goal proof on a false-positive finding, company-less lessons reaching every task, retraction waiting for a manual call, deleted evidence rows, and the byte cap. `trust_state` extends to the finding status at goal proof. Both earlier readings missed two things present at their pins: a top-level `OR` in an asset query escaped the task scope, fixed upstream on 20 November, and the planner holds `add_task_scope`, which writes the rows both scoped reads follow. [Section 9](#9-reliability-safety-and-trust) holds what remains. Nothing was built or run; the lesson SQL was re-derived on a scratch PostgreSQL.

**2026-11-19** — [`65045efae642159eeef3be5536c262f096f4c08d`](https://github.com/BaaRai/ARTEX/commit/65045efae642159eeef3be5536c262f096f4c08d) — 136 commits, 16 to 18 November 2026. Four pull requests, opened from the list the maintainer confirmed on [issue 269](https://github.com/BaaRai/ARTEX/issues/269), closed the inverted ranking, the unfilled company scope, the byte cut, the over-reporting usage log, the unframed lessons block and the missing retraction, with fifteen new lesson tests. `trust_state` is awarded on the lesson status; `scope_enforced` and `negative_eval` extend to lessons. [Section 9](#9-reliability-safety-and-trust) holds what the fixes leave: the false-positive label misses the planner overview and goal proof, company-less lessons reach every task, and retraction waits for a manual call and deletes its evidence. Screen findings match the first reading. Nothing was built or run; selection and retraction were re-derived with lifted SQL on a scratch PostgreSQL.

**2026-11-16** — [`9f99b7172aab33512d319f082080cb2892253e91`](https://github.com/BaaRai/ARTEX/commit/9f99b7172aab33512d319f082080cb2892253e91) — first reading, of the memory surfaces only. Screened first: four manifests inside the seven-day cooldown, one build-time script, two unpinned surfaces. Nothing from the tree was built or run; the lesson ordering, scope widening and text truncation were re-derived with lifted SQL on a scratch PostgreSQL and in a separate script.
