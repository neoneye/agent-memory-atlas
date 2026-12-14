---
title: "Herduck"
eyebrow: "A terminal for many coding agents whose Work plan a person and any agent in a pane edit through one socket"
description: "A Rust terminal for many coding agents that clusters their sessions into Work and keeps an editable goal, next steps and blocker for each."
root: ../..
page_kind: system
source_name: "wenhanweime/herduck"
source_url: https://github.com/wenhanweime/herduck
archive_name: "wenhanweime--herduck"
revision: 70109eca744d944b07edfafaa19e1b8f6983b340
revision_url: https://github.com/wenhanweime/herduck/commit/70109eca744d944b07edfafaa19e1b8f6983b340
analyzed_at: 2026-12-14
licence: "AGPL-3.0-or-later in LICENSE and Cargo.toml, under Herdr's preserved dual-licence preamble, which docs/UPSTREAM.md says does not cover Herduck's changes; no rider. Vendored libghostty-vt and portable-pty are MIT"
size: "223,311 lines of Rust in 257 files under src, plus a vendored terminal library under vendor; the memory is src/projects (17,993 lines), the Work plan store in topic_cover.rs and cover.rs (528), its editor (1,952) and the work CLI (339); version 0.1.0-alpha.5"
activity: "75 commits from 17 August to 10 November 2026, all by one author under three names; the Work plan landed on 12 September 2026"
tests: "3,195 #[test] and #[tokio::test] functions in src and 156 under tests, 242 of them in src/projects, the plan editor and the work CLI; CI runs cargo test; none run for this reading"
capabilities: ""
stack_storage: "sqlite"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "A Work plan: a goal, up to three next steps and a blocker note, each at most 2,000 characters, on a Work whose identity is a hash of a model-chosen topic label. Beside it, per indexed session, a model or manual title and a model topic assignment"
  storage: "One SQLite catalog per named Herduck session, projects/catalog.sqlite3 under the session data directory: sessions, projects, assignments, semantic_assignments and topic_covers, with a revision counter in catalog_meta"
  retrieval: "Keyed: herduck work plan get and topic.cover.get read one plan by Work key; work list returns every Work with its plan; work overview get joins the plan with excerpts and explicit next steps read from up to 50 sessions' transcripts at request time"
  write: "topic.cover.update applies a partial patch inside one transaction, validated, with an optional expected_updated_at compare; the person's editor always sends it, the CLI only when given. Model classification and the daily merge write only semantic_assignments"
  update_delete: "Fields are overwritten in place with no prior value kept; an empty string or --clear-next-steps clears a field; no path deletes a plan row. A merge moves sessions to another Work and leaves the plan on the old key"
  scoping: "None on the read path: any client of the socket names any Work key. Each named Herduck session has its own catalog file, a physical partition"
  integration: "A Unix socket whose path is exported to every pane, a herduck CLI over it (work list, plan get, plan update, overview get, followup start), and a TUI editor; no MCP server"
  background: "Session discovery over five agent CLIs' histories; model title generation and topic clustering in batches of 40 when a summary source is configured; a model merge of near-duplicate topic labels at most once per 24 hours"
  trust: "None on the plan: no author, no status, no history; the overview presents every plan item as from your saved plan whoever wrote it. Manual titles and locked assignments outrank model output"
  strengths: "Authored and inferred state in separate tables, so no model pass can rewrite a plan; a stale classifier result rechecked against the current fingerprint inside the write transaction and dropped; an atomic, validated patch with a monotonic timestamp guard"
  risks: "Any agent in a pane overwrites the person's plan with no guard and no record of who wrote it; a model merge strands the plan on a Work with no sessions; the plan exists only on a Work a model named, so nothing can be saved until a summary source is enabled"
---

## 1. Executive Summary

Herduck is a Rust terminal multiplexer for running many coding agents. It
indexes their session histories, has a model cluster the sessions into
**Work**, and keeps one authored plan per Work: a goal, up to three next
steps and a blocker note. The notable part is the separation of authored and
inferred state. No model pass can rewrite a plan. The weak part is who counts
as the author. Every pane's agent holds the same writer through the CLI,
without the person's concurrency guard, and the store records no author.

The plan is the memory this report reads. Everything else that survives a
restart is a session index and two derived labels, a model title and a model
topic, each with a manual override. The overview an agent reads with
`herduck work overview get` is recomputed from other tools' transcripts on
each request and kept only in process. Herduck is derived from Herdr v0.7.4
(`docs/UPSTREAM.md:3-16`). `vendor/` holds a vendored copy of libghostty-vt
and portable-pty, which this report does not read. No paper is cited in the
tree.

**Licence.** `LICENSE` opens *"Herdr is dual-licensed"* and offers a
commercial licence from `hey@herdr.dev` (`LICENSE:1-7`). That offer is not
Herduck's to make, and `docs/UPSTREAM.md:24-26` says so: it *"refers to Herdr
and its original rights holder"*. Herduck's own changes are therefore
AGPL-3.0-or-later only, as `Cargo.toml` states. A reader who takes the
licence file's first paragraph at its word would ask the wrong party.

## 2. Mental Model

A plan is something a person or an agent wrote down. Herduck holds it as
stated and believes nothing about it. A topic is a model's guess. The design
keeps the two in different tables so that a wrong guess never touches what
was written (`src/projects/cover.rs:1`, `src/projects/catalog.rs:418-420`).

**A plan has no states.** It exists or it is empty. Any client of the socket
replaces a field, clears it, or replaces the whole next-step list. Nothing
marks it checked, stale or superseded, and nothing keeps the previous text.
Clearing every field empties it, and its row stays.

**A Work's identity comes from a model.** The classifier sends each session's
title, working directory and agent name to a configured source and receives
topic labels (`src/projects/semantic.rs:370-410`). The topic key is a hash of
the normalised label, and the Work key a hash of kind and topic key
(`src/projects/domain.rs:32-37`, `:431-449`). The plan is stored under that
Work key (`src/projects/catalog/topic_cover.rs:6-14`).

**A merge moves sessions and not the plan.** Once a day the model may merge
labels it judges near-duplicate; the merge rewrites the topic key on
every session row under a merged label
(`src/projects/catalog.rs:1650-1704`). The plan stays on the old key, and the snapshot lists that Work with its plan and no sessions
(`src/projects/catalog/topic_cover.rs:39-54`). The design states this as
intent: covers are *"never copied to another Topic or merged by a model"*
(`src/projects/catalog/topic_cover.rs:39-40`).

**What overrides what.** A manual title wins over a generated one in the
session listing and the classifier's input, and title writes skip rows with
one (`src/projects/catalog.rs:53`, `:1137`, `:1524`, `:1541`, `:1562`).
A locked assignment is skipped by the classifier and rechecked inside the
write transaction (`:1719-1741`). These are record-keyed
precedence, not rejected values.

```mermaid
%% caption: model clustering names the Work, a person and any agent write its plan through one validator, and a daily model merge moves sessions away from the plan
flowchart TD
  hist["Agent CLIs' histories<br/>Claude Code, Codex,<br/>Pi, OpenCode, Grok"]
  hist --> idx["sessions table<br/>title, cwd, agent"]
  idx --> cls["Model clusters sessions<br/>title, cwd, agent only"]
  cls --> key["Work key = hash of<br/>model topic label"]
  subgraph writers ["Writers of a plan"]
    direction TB
    tui["Person in the editor<br/>always sends<br/>expected_updated_at"] ~~~ agent["Any agent in a pane<br/>herduck work plan update<br/>guard optional"]
  end
  writers --> gate["update_topic_cover<br/>validate, compare,<br/>no author kept"]
  key --> cover["topic_covers row<br/>goal, steps, blocker"]
  gate --> cover
  cover --> ov["Overview: items shown<br/>as your saved plan"]
  ov --> read["work plan get,<br/>overview get:<br/>any key, any client"]
  read ~~~ merge
  merge["Daily model merge<br/>rewrites topic keys"]
  merge -->|"sessions move,<br/>plan stays"| orphan["Old Work listed<br/>with plan, no sessions"]
```

## 3. Architecture

Herduck is one binary: a server that owns PTYs and a Unix socket, and
clients that attach to it. The projects service runs a single Catalog thread
that takes catalog commands, plan reads and writes among them, over a channel
(`src/projects/service.rs:420-445`, `:926-941`). Background workers scan
session histories, generate titles, classify topics and read transcripts
for overviews; none of them writes a plan.

The store is SQLite through `rusqlite` with the bundled library
(`Cargo.toml`). Each named Herduck session gets its own data directory, and
the catalog lives at `projects/catalog.sqlite3` inside it
(`src/session.rs:163-173`, `src/app/mod.rs:771`). The schema is at version 7;
the plan table arrived in the v6-to-v7 migration
(`src/projects/catalog.rs:19`, `src/projects/catalog/topic_cover.rs:17-25`).

Model work goes to configured sources: the OpenCode, Pi, Codex or Hermes
CLIs, or an OpenAI-compatible HTTP endpoint, tried in order
(`src/projects/semantic.rs:675-716`). The default summary mode is `Pending`,
which generates no titles and no topics until a person chooses a source
(`src/config/model.rs:356-364`, `:484`).

### Deployment and ergonomics

Install is `npx --yes herduck@alpha` or a build that needs Rust and Zig. No
service, database server or API key is needed to index sessions. A plan needs
a Work, and the only production code that creates a Work row is the
classifier's batch writer (`src/projects/catalog.rs:1749-1754`), so on a
default install no plan can be saved. A local model CLI as the source keeps
Herduck itself off the network, though that CLI may call its own remote model
(`SECURITY.md:25`). The catalog is SQLite; a plan is readable with any
SQLite client, its next steps a JSON array in a text column.

## 4. Essential Implementation Paths

**Plan write.** `herduck work plan update KEY --goal … --next-step …` parses
flags into a `TopicCoverPatch` and sends `topic.cover.update` over the socket
(`src/cli/work.rs:104-110`, `:116-159`). The app dispatches it to the
service (`src/app/api.rs:1195-1206`), which runs
`ProjectCatalog::update_topic_cover` on the Catalog thread. That function
validates the patch, opens an immediate transaction, requires a semantic
Work, compares `expected_updated_at` if one was sent, applies the patch,
advances `updated_at` monotonically and upserts the row
(`src/projects/catalog/topic_cover.rs:56-88`). The TUI editor builds the same
request with the guard always set (`src/app/input/topic_cover.rs:55`, `:95`,
`:282-291`).

**Plan read.** `topic.cover.get` returns one plan by key
(`src/projects/catalog/topic_cover.rs:27-30`). `project.snapshot` attaches
each Work's plan, including Works that hold only a plan
(`src/projects/catalog.rs:1999-2021`).

**Overview.** `project_overview` builds suggestions from live agent state,
explicit next steps found in recent transcripts, and then the plan's blocker
and steps (`src/projects/overview.rs:306-365`). Transcript excerpts come from
an in-process reader with a 15-second cache (`src/projects/activity.rs:14-16`,
`:68`).

**Classification and merge.** `run_classification_worker` loops while the
server runs; each pass sends pending sessions in batches, and an idle pass
triggers merge maintenance (`src/projects/semantic.rs:1214-1246`).
`apply_semantic_batch` writes one batch atomically and skips any session that
is locked, not interactive, or whose fingerprint changed while the model ran
(`src/projects/catalog.rs:1711-1781`). `begin_topic_merge` reserves a 24-hour
window (`:1605-1646`); `apply_topic_merges` validates and rewrites labels in
one transaction (`:1650-1704`).

**Manual overrides.** `project.session.rename` sets `custom_title` and
refreshes the semantic fingerprint so a rename does not move the session
(`src/projects/catalog.rs:1414-1440`). `project.session.assign` and `unlock`
set and clear `locked` (`:1092-1123`, `:1783-1801`).

## 5. Memory Data Model

`topic_covers` has five columns besides the key: `goal`, `next_steps` as
JSON text, `blocked_note`, a reserved `blocked_session_ref`, and `updated_at`
in Unix milliseconds (`src/projects/catalog/topic_cover.rs:6-14`). The key
references `projects(canonical_key)`. No column says who wrote a row, when it
was first written, or what it said before.

`TopicCover` mirrors it; `blocked_session_ref` is documented as always
absent, and no patch field sets it (`src/projects/cover.rs:8-40`). The patch
accepts at most three steps and 2,000 characters a field, rejects control
characters other than newline and tab, and refuses an empty patch
(`:42-73`). `apply` trims text and drops blank steps (`:76-90`).

The session side: `sessions` carries the native title, `generated_title`,
`custom_title` and nine title-provenance columns
(`src/projects/catalog.rs:24-43`, `:312-351`). `semantic_assignments` carries
topic key, label, fingerprint, model and time, and the schema comment calls
it *"a discardable inference"* (`:418-429`). `assignments` carries a directory
project, `source`, `evidence` and `locked` (`:353-360`).

## 6. Retrieval Mechanics

There is no search, ranking or embedding on any agent-facing path. An agent
reads a plan by Work key, lists every Work with `herduck work list`, or asks
for one Work's overview (`src/cli/work.rs:63-111`). The overview reads at most
50 sessions (`src/projects/overview.rs:13`). The plan's blocker becomes a
suggestion labelled *"Blocker from your saved plan"* and each step *"Next step
from your saved plan"* (`:307-361`). These rank after session-specific agent
actions.

Plan items carry no prompt, so `followup start` refuses them and nothing
sends a plan step to an agent automatically
(`src/app/project_followup.rs:125-134`). The plan reaches an agent only when
that agent reads it.

When generation is on, the blocker and the steps, though not the goal, are
sent to the configured source for translation if they are not in the
interface language (`src/projects/localization.rs:120-134`). The
translations stay in a 32-entry in-process cache (`:18`, `:102`).

## 7. Write Mechanics

A plan write is synchronous and small: one transaction on the Catalog
thread, visible to the next read, and broadcast as `project.snapshot.updated`
(`docs/topic-covers.md:78-79`). Nothing extracts a plan from a
conversation, and no model call sits on the write path.

**Concurrency.** The guard is a compare on `updated_at`; a mismatch returns
`topic_cover_conflict` and leaves the row untouched
(`src/projects/catalog/topic_cover.rs:68-73`). `updated_at` advances to at
least the old value plus one, so a clock moving back cannot produce a
matching stale value (`:75`). The editor always sends the guard; the CLI
sends it only when `--expected-updated-at` is given (`src/cli/work.rs:149-152`).
The committed test shows the result. An unguarded agent write lands while a
person's draft is open, the person's save then fails as changed, and Esc
discards the draft with the agent's goal kept
(`src/app/input/topic_cover.rs:700-740`).

**Model writes.** Titles and topics are background work in batches of 40,
with a 600-second idle backoff by default (`src/config/model.rs:488`,
`:492`). A failed title keeps the previous model title and records the error
(`src/projects/catalog.rs:1517-1545`). A changed title makes the topic
fingerprint stale, and the session keeps its old topic until a fresh
classification replaces it. The merge pass sends every label once a day; the
prompt grows with the label count.

**Deletes.** No code deletes a plan row; recorded search below. Scans delete
session rows whose source was excluded, except locked ones
(`src/projects/catalog.rs:1825-1838`). A cleared plan's row keeps its Work
in the list, because `topics_with_only_a_cover` selects every plan row whose
Work has no interactive session, empty or not
(`src/projects/catalog/topic_cover.rs:41-48`).

## 8. Agent Integration

Every pane is launched with `HERDUCK_SOCKET_PATH` and the legacy
`HERDR_SOCKET_PATH` set to the server's socket
(`src/integration/env.rs:20-27`, `src/pane.rs:143-150`). Any agent in a
pane can therefore run every `herduck work` command, including `plan update`
and `followup start`, which queues a prompt into the session a suggestion
names. The README's *For Agents*
section documents exactly this (`README.md:221-240`), and the design spec
states the intent: the person edits in the UI, an agent edits by command
(`docs/SPEC-2026-09-11-topic-cover.md:53-60`).

Nothing injects the plan into an agent's context. An agent sees it only by
calling the CLI. The bundled Herdr plugin prints Work status the same way
(`herdr-plugin/show-work.sh:31`). There is no MCP server.

## 9. Reliability, Safety, and Trust

**No author on a plan.** The socket request carries an id such as `cli:work`
or the editor's `tui.topic.cover.update`, and neither reaches the row
(`src/cli/work.rs:43-46`, `src/app/input/topic_cover.rs:291`). The overview
then presents an agent's text as *"your saved plan"*. A person cannot tell
which line they wrote. The README's *"automatic updates never overwrite what
you wrote"* (`README.md:164-165`) holds for model classification and merge.
It does not hold for an agent in a pane, which is the other writer the README
invites.

**`human_review` withheld.** Nothing waits for a person. The editor is
authoring after the fact, and the agent holds the same verb on the same
validator. The guard protects a person's draft from being saved over newer
text; it does not protect the saved text from an agent.

**A merge strands the plan.** Merges run without approval and record
nothing that links a replaced label to the one that absorbed it, so a wrong
merge is visible only as a Work with a plan and no sessions. Because the Work key is a hash of the
label, the plan rejoins sessions only if a later classification coins the
same label.

**Scope.** No principal is checked on the socket. Any client reads or writes
any Work key. The partition is per named Herduck session, one catalog file
each. `scope_enforced` is withheld: `project_id` and `topic_key` filter
session listings, but the caller names the key, and a Work spans directories
by design.

**Other marks.** `tombstone` is withheld: a lock and a custom title are
keyed on the session, and `DISALLOWED_TOPIC_LABELS` is a fixed list of
catch-all labels, not a record of a value someone rejected
(`src/projects/semantic.rs:42-51`). `trust_state` is withheld: `title_status`
is job state and `session_sources.state` is file presence. Nothing records
a mutation as an event, and nothing tracks when a plan was true.

**Validation.** Control characters are refused, so a plan cannot carry
terminal escapes into the TUI (`src/projects/cover.rs:63-68`). A topic label
from a model is JSON-quoted before it is offered back to the next
classification prompt (`src/projects/semantic.rs:388-392`).

**A small defect.** The Chinese interface maps the conflict error by code
`conflict`, while the service emits `topic_cover_conflict`, so a Chinese user
sees the generic save failure instead of the message that another writer
changed the plan (`src/app/input/topic_cover.rs:309`, `src/projects/service.rs:40`).

## 10. Tests, Evals, and Benchmarks

The plan store has three catalog tests. Migration from v6 keeps sessions and
survives reopen. A patch that would exceed three steps leaves row and
revision unchanged, and a stale `expected_updated_at` is refused. A merge
leaves the plan on its old Work and none on the surviving one
(`src/projects/catalog/topic_cover.rs:172-320`). The editor tests cover the
shared writer, conflict reporting, cancel, paste and the headless client
(`src/app/input/topic_cover.rs:658-863`). The CLI tests cover flag parsing
(`src/cli/work.rs:179-339`).

**`negative_eval` withheld.** The nearest case is
`topic_cover_remains_accessible_after_automatic_topic_merge`. It stores
*"Human goal"* on one Work, merges that Work into another, and asserts the
other Work's plan is empty while the first still holds it
(`src/projects/catalog/topic_cover.rs:285-320`). The fixture is populated and
the case cannot pass on an empty store. It asserts what a merge writes, read
back by key, not that a read path withholds material. The transcript tests
that keep a cancelled or stale next step out of the overview
(`src/projects/activity.rs:566-648`) assert about an in-process projection of
other tools' files.

No test asserts which writer a plan came from. No benchmark is committed.

## 11. For Your Own Build

### Steal

- **Keep authored and inferred state in separate tables.** Let a model
  rebuild its table freely and give it no write path into the other.
- **Recheck a background result inside the write transaction.** Compare the
  fingerprint of what the model saw with what the row holds now, and drop a
  stale answer instead of applying it.
- **Apply a model batch whole or not at all,** so a malformed reply leaves
  sessions unclassified rather than scattered.
- **Make the concurrency token monotonic** even when the clock moves back.

### Avoid

- **A person's guard that an agent may omit.** If both write the same
  record, require the token on every surface, or keep the agent's
  writes in a separate field the person promotes.
- **Labelling a record by who probably wrote it.** Store the writer, or
  stop calling it "your" plan.
- **Keying authored data on a model-derived identity.** A rename or merge
  by the model then orphans what a person wrote.

### Fit

This suits one developer running several agents on one machine who wants a
short, hand-kept statement of where a piece of work stands. It is a
coordination note, not a memory of facts. It cannot record a correction, does
not keep history, and assumes every process in a pane is trusted with the
person's plan. Anyone who needs to know whether a person or an agent set a
goal, or who runs agents that should not edit it, should treat the plan as
shared scratch.

## 12. Open Questions

- Is `blocked_session_ref` meant to be set by the editor, an agent, or
  neither? It is reserved and always null.
- Should `herduck work plan update` require `--expected-updated-at` when the
  caller is a pane, or should an agent's edit go to a proposal the person
  accepts?
- Should a merge carry the plan, offer it, or record the replaced label so a
  person can follow it?
- Will a plan be possible without a model source, on a directory Project?
  `herduck project plan` is refused at this commit (`src/cli/work.rs:25-30`).

## Appendix: File Index

- **Plan store:** `src/projects/catalog/topic_cover.rs`
  (`update_topic_cover`, `topics_with_only_a_cover`, `require_topic`),
  `src/projects/cover.rs` (`TopicCover`, `TopicCoverPatch`).
- **Catalog and derived labels:** `src/projects/catalog.rs` (schema,
  `apply_semantic_batch`, `apply_topic_merges`, `rename_session`,
  `assign_session`, `snapshot`), `src/projects/domain.rs`
  (`semantic_topic_key`, `ProjectClassification::new`).
- **Model work:** `src/projects/semantic.rs` (`build_prompt`,
  `build_merge_prompt`, `run_classification_worker`), `src/projects/title.rs`,
  `src/projects/localization.rs`.
- **Overview:** `src/projects/overview.rs`, `src/projects/activity.rs`,
  `src/app/project_followup.rs`.
- **Surfaces:** `src/cli/work.rs`, `src/app/api.rs`, `src/api/schema.rs`,
  `src/app/input/topic_cover.rs`, `src/ui/topic_cover.rs`,
  `src/integration/env.rs`.
- **Docs read as claims:** `README.md`, `docs/topic-covers.md`,
  `docs/SPEC-2026-09-11-topic-cover.md`, `docs/UPSTREAM.md`, `SECURITY.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'DELETE FROM topic_covers' -- .` — no match; control `git grep -c 'DELETE FROM sessions' -- src` — 4 in `src/projects/catalog.rs`. The only removal is a test's `DROP TABLE topic_covers`.
- `git grep -n -w -i -E 'actor|author|written_by|updated_by' -- src/projects/catalog/topic_cover.rs src/projects/cover.rs` — no match; control `git grep -c -w -E 'updated_at' -- src/projects/catalog/topic_cover.rs` — 10.
- `git grep -n -i -E 'CREATE TABLE' -- src/projects` — `catalog_meta`, `projects`, `sessions`, `assignments`, `session_aliases`, `session_sources`, `scan_roots`, `runtime_mappings`, `semantic_assignments`, `topic_covers`, and three OpenCode fixture tables in `adapters.rs` tests; no event or audit table.
- `git grep -n -w -i -E 'valid_from|valid_to|valid_at|invalid_at' -- src` — no match; control `git grep -c -w -E 'first_activity_at' -- src/projects/catalog.rs` — 12.
- `git grep -n -i -E 'approve|pending_review|needs_review' -- src/projects src/api src/cli` — no match; control `git grep -c -i -E 'approval' -- src/detect` matches the agent manifests.
- `git grep -n -i -E 'tombstone|suppress|blocklist|denylist' -- src/projects` — no match (control `git grep -c -i -E 'locked' -- src/projects/catalog.rs` — 55); the nearest is the fixed `DISALLOWED_TOPIC_LABELS` list in `src/projects/semantic.rs:42-51`.
- `git grep -n 'ProjectKind::Semantic' -- src/projects/catalog.rs` — the only row-creating use is `apply_semantic_batch` at `:1750`; the others read or label.
- `git grep -n -E 'apply_topic_merges|request_apply_topic_merges' -- src` — one production caller, `run_topic_merge_maintenance` (`src/projects/semantic.rs:622`), plus tests.
- `git grep -n -E 'DELETE FROM projects' -- src` — no match, so a merged Work's row survives; control as for `DELETE FROM sessions` above.
- `git grep -n -E 'SOCKET_PATH_ENV_VAR' -- src/integration/env.rs` — set for every pane in `apply_pane_base_env`.

## History

**2026-12-14** — [`70109eca744d944b07edfafaa19e1b8f6983b340`](https://github.com/wenhanweime/herduck/commit/70109eca744d944b07edfafaa19e1b8f6983b340) — first report, at a README commit dated 10 November 2026, after the 0.1.0-alpha.5 release. No mark; the near-misses for `human_review`, `negative_eval` and `scope_enforced` are in [section 9](#9-reliability-safety-and-trust) and [section 10](#10-tests-evals-and-benchmarks). Screened before reading: `build.rs` and `vendor/libghostty-vt/Makefile` build the vendored terminal library, nothing executed. Read with `git grep` and `sed`; nothing installed, built or run.
