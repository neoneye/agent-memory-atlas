---
title: "claude-mem-sync"
eyebrow: "Team sync for claude-mem through a shared git repository"
description: "A CLI that shares claude-mem observations across a team through a git repository: filtered export, a capped CI merge, and import."
root: ../..
page_kind: system
source_name: "lopadova/claude-mem-sync"
source_url: https://github.com/lopadova/claude-mem-sync
archive_name: "lopadova--claude-mem-sync"
revision: 99a126ffe42f0b929614008c2482a24beaee33e2
revision_url: https://github.com/lopadova/claude-mem-sync/commit/99a126ffe42f0b929614008c2482a24beaee33e2
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with package.json; no rider"
size: "8,011 lines of TypeScript in src and the hook; the memory path is export.ts (264), ci-merge.ts (370), import.ts (155), maintain.ts (166), merger.ts (136) and mem-db.ts (167); version 1.3.0"
activity: "153 commits from 18 March to 4 December 2026 under six author identities, nine of them copilot-swe-agent[bot]"
tests: "173 bun test cases in 15 files, 2,494 lines with a helper; the repository's CI runs them on pull requests and pushes to main; none run for this reading"
capabilities: ""
stack_storage: "sqlite, files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A claude-mem observation row (session id, type, title, narrative, text, facts, concepts, files, epoch) copied as JSON; the system adds no field of its own to it"
  storage: "Per-developer JSON snapshots and one merged/project/latest.json in a shared git repository; a local access.db with access, import and export logs; imports are written straight into claude-mem's SQLite"
  retrieval: "None for the agent: imported rows are recalled by claude-mem's own search. The system's dashboard runs FTS5 and LIKE queries over the whole local claude-mem database"
  write: "Scheduled export selects one project's rows by type, keyword or tag substring; a CI job concatenates, deduplicates on session id, title and epoch, and caps; scheduled import inserts rows whose key is absent locally"
  update_delete: "No delete travels. The merged file only grows until the cap evicts; a row deleted locally is inserted again by the next import whose merged file changed; maintain deletes low scorers from claude-mem directly, and at the default weights none qualifies"
  scoping: "Per project by directory in the shared repository and by WHERE project = ? on export; import writes under the configured memProject; the dashboard reads every project"
  integration: "A CLI with schedules, CI templates for GitHub, GitLab and Bitbucket, and a Claude Code plugin whose only hooks are a setup build and a PostToolUse access logger on claude-mem's search tools"
  background: "Scheduled export, import and maintain on the developer machine; a CI merge on each push of a contribution file; an optional CI distillation that opens a pull request"
  trust: "None on observations: every imported row is live in claude-mem and loses who exported it. Distilled rules carry a proposed, accepted, rejected or modified status that nothing reads"
  strengths: "Snapshot exports that let the merge count how many developers hold an observation; a composite key that survives machine-local ids; an empty filter that exports nothing; a skip when nothing changed"
  risks: "Local deletes are undone by the next import; diffusion is keyed on the machine-local id the code itself warns against; access-based eviction is display-only; the dashboard serves the whole database to any origin on every interface"
---

## 1. Executive Summary

claude-mem-sync is a CLI and Claude Code plugin that shares
[claude-mem](../claude-mem/) observations across a team through a git
repository. Each developer exports a filtered snapshot of one project's rows,
a CI job merges and caps them into one file, and each developer imports that
file back into their own claude-mem database. The notable part is the merge:
it measures how many developers hold an observation and evicts on it. The weak
part is everything after the merge. No deletion travels, so an import puts back
what a developer or the tool's own prune removed.

It owns real memory semantics rather than only moving bytes. It chooses what
leaves a machine, decides identity across machines, decides what the team keeps
when the file is full, and writes rows into another system's database. The
agent never calls it. What it changes reaches the model through claude-mem's
own retrieval.

## 2. Mental Model

A memory is a claude-mem observation, copied whole. The system extracts
nothing and adds no field to the row (`src/types/observation.ts:2-20`). Its
identity across machines is `memory_session_id|title|created_at_epoch`, never
the local `id` (`src/core/merger.ts:33-40`).

An observation has four places to be, and no status in any of them:

- **Local only.** In one developer's claude-mem. It leaves when it matches the
  project's export filter, a union of type, keyword and tag substring; an empty
  filter exports nothing (`src/core/filter.ts:9-19`).
- **Contributed.** In `contributions/<project>/<dev>/<timestamp>.json` on the
  shared branch, or on a pull request branch when that developer's
  `autoMerge` is false (`src/commands/export.ts:128-166`, `:220`).
- **Merged.** In `merged/<project>/latest.json`. The CI merge adds new
  contributions to what is already there and deduplicates; above the cap of
  500 it scores and keeps the top
  (`src/commands/ci-merge.ts:55-96`).
- **Imported.** Inserted into every other developer's claude-mem under their
  configured project, where it is as live as a local row
  (`src/commands/import.ts:115-134`).

How it stops being a belief is the finding. Eviction from the merged file does
not remove the row from any database it already reached, because import only
inserts. A delete in claude-mem, or by this tool's `maintain`, leaves no
record. The next import whose merged file changed finds the key absent and
inserts the row again (`src/commands/import.ts:117-129`,
`src/core/mem-db.ts:72-84`). Under union-by-identity across replicas, a removal
that is an absence does not survive the next union.

```mermaid
%% caption: claude-mem-sync carries observations through a shared repository and back into every developer's claude-mem; a local delete leaves nothing, so the next import puts the row back
flowchart TD
  cap["claude-mem session<br/>writes observations<br/>to local SQLite"]
  cap --> exp["mem-sync export<br/>WHERE project = ?<br/>type, keyword or tag"]
  exp --> mode{"autoMerge in the<br/>exporter's config"}
  mode -->|"true, the default"| contrib["contributions/project/<br/>dev/timestamp.json"]
  mode -->|"false"| pr["Pull request from<br/>mem-sync/dev/date"]
  pr -->|"merged by a person"| contrib
  contrib --> ci["CI ci-merge:<br/>existing plus new,<br/>dedup on session,<br/>title and epoch"]
  ci --> over{"More than<br/>cap 500?"}
  over -->|"yes"| ev["Score type, recency,<br/>diffusion keyed on<br/>local id; keep top"]
  over -->|"no"| merged
  ev --> merged["merged/project/<br/>latest.json"]
  merged --> imp["mem-sync import<br/>when file hash is new"]
  imp --> dup{"Key already in<br/>local observations?"}
  dup -->|"yes"| skip["Skipped"]
  dup -->|"no"| ins["INSERT into claude-mem<br/>under memProject"]
  ins --> recall["claude-mem's own<br/>search and injection"]
  recall ~~~ del
  del["Local delete:<br/>claude-mem, or<br/>mem-sync maintain"]
  del -->|"leaves no record"| dup
```

## 3. Architecture

A TypeScript CLI, `mem-sync`, run by Bun or Node 18
(`package.json:6-9`, `:56-59`). Fifteen commands, `schedule` with two
subcommands, are registered in `src/cli.ts:36-55`. Three processes matter:

- **On each developer machine**, schedules installed by `schedule install`
  run `export --all`, `import --all` and `maintain`
  (`src/core/scheduler.ts:144-158`). Each export and import makes a shallow
  clone in a temporary directory and removes it afterwards
  (`src/commands/export.ts:110`, `:173`).
- **In the shared repository**, a CI workflow from `templates/` runs
  `ci-merge` on every push touching `contributions/**/*.json`, commits
  `merged/`, `profiles/` and `.merge-state.json`, and pushes
  (`templates/github-action/merge-memories.yml:2-6`, `:33-40`, `:68-75`).
  A second workflow can run `distill` after it.
- **Optionally**, a dashboard on port 3737 reads the local claude-mem database
  and `access.db` (`src/commands/dashboard.ts:5`).

State lives in four places: claude-mem's SQLite, which this tool reads and
writes; `~/.claude-mem-sync/access.db`, its own
(`src/core/access-db.ts:9-40`); the shared repository's JSON files; and
`.merge-state.json`, a rewritten map of processed contribution files and their
hashes (`src/commands/ci-merge.ts:116-139`).

### Deployment and ergonomics

Nothing has to run continuously. An operator needs claude-mem installed, a
private git repository, the host's CLI (`gh`, `glab` or `bb`) if pull
requests are wanted, and a CI runner with Bun. Storage needs no API key; only
distillation calls a model, behind two opt-in flags
(`src/types/config.ts:57-67`). The shared store is pretty-printed JSON in git,
readable and repairable by hand, and git history records every export and
merge commit.

The CI templates install the tool from the upstream repository's `main` with
`git clone --depth 1` and `bun-version: latest`
(`templates/github-action/merge-memories.yml:22-31`). A team's merge job
therefore runs whatever the upstream branch holds on the day it runs.

## 4. Essential Implementation Paths

- **Capture.** Not this system's. claude-mem writes observations. The plugin's
  PostToolUse hook, matched on `mcp__plugin_claude-mem_mcp-search__.*`
  (`hooks/hooks.json`), pulls numeric ids out of each search response by JSON
  walk and three regular expressions, `"id": N`, `id=N` and `#N`, and appends
  one `access_log` row per id (`hooks/post-tool-use.ts:55-83`, `:251-258`).
- **Export.** `loadFiltered` runs `queryObservations` with
  `WHERE project = ?` and applies `matchesFilter`
  (`src/commands/export.ts:68-86`, `src/core/mem-db.ts:30-38`).
  `selectForExport` returns the full set in `snapshot` mode unless it equals
  the newest contribution file, or only unseen keys in `delta` mode
  (`src/core/export-delta.ts:62-70`). `stageProject` writes and commits one
  file per project; projects sharing a remote share one clone and one push
  (`src/commands/export.ts:41-51`, `:178-232`).
- **Merge.** `ci-merge` finds contribution files not in `.merge-state.json` by
  path or hash, concatenates the existing merged set with them, and runs
  `deduplicateObservations`, which keeps the first occurrence of a key
  (`src/commands/ci-merge.ts:207-244`, `:55-56`, `src/core/merger.ts:46-59`).
  Above the cap it calls `applyEvictionCap` in passive mode with weights 0.4,
  0.3 and 0.3 (`src/commands/ci-merge.ts:65-96`).
- **Eviction.** `applyEvictionCap` gives any row containing `#keep` an infinite
  score, sorts the rest, and keeps the top up to the cap
  (`src/core/merger.ts:69-136`). The third term is diffusion, the share of
  developers whose new contribution files held the key, plus one if the old
  merged file did (`src/commands/ci-merge.ts:293-331`).
- **Import.** `importProject` clones, hashes `merged/<project>/latest.json`,
  skips a hash already in `import_log`, refuses a newer format version, and in
  one transaction inserts each observation whose key `checkDuplicate` does not
  find, stubbing its parent `sdk_sessions` row; then it rebuilds three FTS5
  tables and runs `PRAGMA integrity_check`
  (`src/commands/import.ts:71-147`, `src/core/mem-db.ts:86-136`).
- **Forget.** `maintain` copies the database to `<db>.backup`, scores rows
  older than 90 days in enrolled projects and in every other project, deletes
  those under 0.3, rebuilds FTS, and runs `ANALYZE` and `VACUUM`
  (`src/commands/maintain.ts:41-133`). In the merged file, only the cap
  removes anything.
- **Distillation.** `distill` sends the merged set to GitHub Models or the
  Anthropic API, validates the reply with zod, and writes `rules.md`,
  `knowledge-base.md`, a report and a `feedback.json` seeded `proposed`
  (`src/commands/distill.ts:58-124`, `src/core/distiller.ts:293-329`).
- **Tests.** Fifteen files; the merge and import paths are covered through
  their library functions (section 10).

## 5. Memory Data Model

The memory row is claude-mem's. The export file wraps rows with
`exportedBy`, timestamps, the package version and the filters used
(`src/types/observation.ts:28-42`). The merged file has the same shape with
`exportedBy: "ci-merge"` and empty filters (`src/commands/ci-merge.ts:99-109`).

**Provenance stops at the merged file.** The developer who exported a row is
recorded only in the contribution file. The merged rows carry no exporter.
`insertObservation` writes the claude-mem columns and the target project, and
`ensureSession` stubs a session named `imported-<memory_session_id>`
(`src/core/mem-db.ts:86-116`). `import_log.source_dev` gets the merged file's
`exportedBy`, which is always `ci-merge` (`src/commands/import.ts:150`). In a
developer's claude-mem, a teammate's observation is a row like their own.

**Scope** is the project name, applied three ways: the export query filters
on claude-mem's `project` column, the shared repository partitions by
directory, and import writes every row under the importer's configured
`memProject` (`src/core/config.ts:32`). The mapping from the team's project
name to each developer's local project name is per machine.

**Time** is `created_at_epoch`, which claude-mem stores in milliseconds and
older rows in seconds; `epoch.ts` normalizes by magnitude at 1e12
(`src/core/epoch.ts:20-30`). There is no validity time and no correction
chain. An observation whose title changes in claude-mem gets a new key, and
the merged file keeps both versions.

`access.db` holds `access_log`, `import_log` and `export_log`
(`src/core/access-db.ts:9-40`). Only `access_log` is ever pruned, by age
(`:142-148`). `import_log` and `export_log` are insert-only and record a
project, a file hash or path, a time and a count, not which rows changed.

## 6. Retrieval Mechanics

The system does not retrieve for the agent. Imported rows reach the model
through claude-mem's own search and context injection, which this tool
supports only by rebuilding claude-mem's FTS5 tables after an insert
(`src/core/mem-db.ts:118-136`). It touches no vector index.

Its own read paths are the export query and the dashboard. The dashboard's
`/api/observations` filters by project only when the caller passes one, and
`/api/search` runs `observations_fts MATCH` over the whole database
(`src/core/dashboard-server.ts:151-187`, `:376-406`).

## 7. Write Mechanics

**Selection.** The filter is a union: a row leaves if its type is listed, or
any keyword is a case-insensitive substring of title, narrative or text, or any
tag is a case-sensitive substring of the same (`src/core/filter.ts:15-42`).
A tag is text the row happens to contain, since claude-mem rows carry no tags.
Nothing redacts; the README tells the operator to review filters because rows
can hold secrets (`README.md:1072`).

**Deduplication.** The key `memory_session_id|title|created_at_epoch` is the
single definition across export, merge and import
(`src/core/merger.ts:33-40`, `src/core/mem-db.ts:72-84`). Two developers
holding the same row collapse to one; one developer's edited row does not.

**Eviction is keyed on the wrong identifier.** `computeDiffusion` stores each
row's developer count under `obs.id`, and `applyEvictionCap` reads it back by
`obs.id` (`src/commands/ci-merge.ts:327`, `src/core/merger.ts:103`). That
`id` is claude-mem's local auto-increment, which the dedup key's own comment
says *"differs across machines"*. Two different rows from two developers
with the same local id share one entry, the later overwriting the earlier, so
one row can be kept or evicted on another's diffusion. The integration test
supplies a hand-built `devCounts` map with distinct ids and never calls
`computeDiffusion` (`tests/integration/ci-merge.test.ts:82-118`).

**Hook-mode eviction is display-only.** The README calls access-based scoring
*"recommended"* (`README.md:979`). The CI merge passes `mode: "passive"`
because CI has no `access.db` (`src/commands/ci-merge.ts:62-82`), and
`maintain` scores in passive mode with no diffusion
(`src/commands/maintain.ts:68-73`). The only `mode: "hook"` calls compute the
scores the dashboard and analytics show (`src/core/dashboard-server.ts:228-236`,
`src/core/analytics.ts:328-335`). The access log is produced on every claude-mem
search and decides nothing. `maintain` reads `evictionStrategy` only to pick
the same constant in both branches (`src/commands/maintain.ts:145-147`).

**The prune threshold sits below the score floor.** With diffusion absent,
`calculateScore` substitutes 0.5 (`src/core/scoring.ts:43-45`). At the default
weights, 0.3, 0.2 and 0.5 (`src/core/config.ts:38`,
`src/types/config.ts:16-20`), the lowest type weight 0.3
(`src/core/constants.ts:40-47`) and any age, a row scores at least
0.09 + 0.25 = 0.34. The threshold is 0.3 (`src/core/constants.ts:32`). So at
the defaults `maintain` deletes nothing. At the README's passive weights a row
would need to be about 3,300 years old.

**Operational cost.** Nothing blocks the agent: the hook opens `access.db`,
inserts and exits 0 on any error (`hooks/post-tool-use.ts:261-271`). The lag
before a teammate's observation is retrievable is one export schedule, the CI
merge, and one import schedule. The default export is weekly, `friday:16:00`
(`src/core/constants.ts:34`), and hourly is available. Each export in snapshot
mode re-serializes the developer's whole filtered set, and each merge reads
the whole merged file. Distillation sends the whole merged set in one call,
refused above a 100,000-token estimate (`src/core/distiller.ts:201-208`).

## 8. Agent Integration

The agent holds no tool from this system. The plugin manifest registers two
hooks: `Setup`, which builds `dist/` with `bun install` or `npm install` and
links the CLI (`hooks/hooks.json`, `scripts/setup.js:70-85`), and the
PostToolUse access logger. Everything else is the CLI, run by a person or a
schedule.

Distilled rules are meant for `CLAUDE.md`, and no code puts them there.
`rules.md` ends *"Rules are suggestions requiring human review before
adoption into CLAUDE.md"* (`src/core/distiller.ts:396`), and the distillation
workflow opens a pull request asking for review
(`templates/github-action/distill-knowledge.yml:71-90`). Adoption is a person
copying text.

## 9. Reliability, Safety, and Trust

**Deletion does not hold.** A row removed from a developer's claude-mem,
whether by claude-mem or by `maintain`, is inserted again by the next import
whose merged file changed, because `checkDuplicate` reads only the
`observations` table (`src/core/mem-db.ts:72-84`). The tree reads no deletion
record of claude-mem's and writes none of its own. The cap bounds the shared
file and no developer's database.

**The review gate belongs to the producer.** `autoMerge: false` sends an
export through a pull request, and import reads only the configured branch, so
an unmerged contribution reaches no teammate. But `autoMerge` is each
exporter's own setting, `true` by default (`src/types/config.ts:39`), so the
producing side decides whether review happens. A team that wants it has to
enforce it with branch protection on the host. The merge workflow runs on
pushes to any branch (`templates/github-action/merge-memories.yml:2-6`), which
keeps review intact only because import reads one branch.

**Distilled rules carry figures the model could not know.** The prompt asks
for `devDiversity`, *"number of unique developers who contributed evidence"*,
and ties confidence above 0.9 to evidence *"across 2+ developers"*
(`src/core/prompts/distillation-system.ts:26`, `:47`). The observations sent
have no developer field (`:82-89`), and the merged rows carry none. The zod
schema checks only that the numbers are integers in range
(`src/types/distillation.ts:5-14`), and `rules.md` prints them as evidence
(`src/core/distiller.ts:379-381`).

**Rule review has a status and nowhere durable to keep it.** The dashboard's
`POST /api/distilled/feedback` sets `accepted`, `rejected` or `modified` with
an optional `reviewedBy` string (`src/core/dashboard-distilled.ts:106-178`).
When the project has a remote, the file is written into a cached clone under
the system temp directory that nothing commits
(`src/core/dashboard-profiles.ts:96-103`), and a failed `git pull` deletes that
clone (`src/core/git.ts:96-106`). No code reads the status to admit or exclude
a rule.

**The dashboard serves the whole database to any origin.** `server.listen`
passes no host, so Node binds every interface
(`src/core/dashboard-server.ts:608`). Every JSON response sends
`Access-Control-Allow-Origin: *`, preflight allows `POST`, and no route checks
a token (`:58-67`, `:509-517`). While it runs, any host that can reach the
port, and any page in the developer's browser that the browser lets through,
can read every project's observations, enrolled or not. The feedback handler
also joins the posted `project` into a write path with no check for `..`
(`src/core/dashboard-distilled.ts:142-143`, `:175-176`).

**Concurrency** is git's. An export that loses a push race fails and is logged,
and the next snapshot export carries the same rows
(`src/core/git.ts:136-139`, `src/commands/export.ts:55-60`). The CI workflow
serializes merges with a concurrency group and rebases before pushing
(`templates/github-action/merge-memories.yml:8-10`, `:74-75`).

**The README overstates maintain.** It says an integrity failure *"restores
from backup"* (`README.md:1053`). `maintain` prints the result
(`src/commands/maintain.ts:136`, `:157-162`), and nothing in `src` restores.
Each run overwrites the single `.backup` copy (`:41-42`).

## 10. Tests, Evals, and Benchmarks

173 `bun test` cases in 15 files, run by `.github/workflows/ci.yml` on pull
requests and pushes to `main`. I ran none of them. Coverage is good on the
pure functions: scoring, epoch normalization across seconds and milliseconds,
the filter, the dedup key, the delta selection, and import against a schema
helper modelled on claude-mem's, including the foreign-key stub and FTS
rebuild (`tests/integration/import.test.ts:189-350`).

The command bodies are not exercised. The CI merge integration tests rebuild
the pipeline from `deduplicateObservations` and `applyEvictionCap` with
hand-built inputs (`tests/integration/ci-merge.test.ts:1-8`), so
`computeDiffusion`, `discoverNewFiles` and the retention cleanup run in no
test. `maintain` has no test, which is how a threshold under the score floor
went unseen. No test imports into a database from which a row was deleted.

Negative cases exist and none is a retrieval assertion. The export test seeds
one `other-project` row beside three and asserts a count of three
(`tests/integration/export.test.ts:35-44`); the distillation test asserts an
excluded type's title is absent from the prompt
(`tests/distiller.test.ts:45-55`). No paper or benchmark is cited in the
README or docs.

## 11. For Your Own Build

### Steal

- **Measure spread before evicting.** Re-exporting full snapshots lets the
  merge count how many people hold an item, which is a better retention signal
  for team memory than recency alone. The README says plainly that `delta`
  mode weakens it.
- **Key cross-machine identity on content and origin, never a local row id.**
  Then use that key everywhere, eviction included.
- **Make the empty filter export nothing.** An unconfigured share should share
  nothing, and a test should pin it.

### Avoid

- **Sync by union with no removal record.** Any replica that still holds an
  item puts it back. A delete that must travel needs a durable record that
  the import consults.
- **A score threshold chosen apart from the score's range.** Compute the
  floor at the defaults and test that the prune can fire.
- **Model-written evidence counts.** If a figure such as source count or
  developer diversity can be computed, compute it, and refuse it when the
  input lacks the field.
- **A review flag owned by the producer.** Put the gate where the consumer
  reads.

### Fit

It suits a small team already on claude-mem that wants discoveries to spread
and can live with memory that only accumulates. It does not suit anyone who
needs a correction or a deletion to stick, or who keeps unrelated or
sensitive projects in the same claude-mem database and runs the dashboard. A
team that adopts it should turn on pull-request mode with branch protection,
pin the CI install to a commit, and run the dashboard only from a firewalled
machine.

## 12. Open Questions

- Is `computeDiffusion` meant to key on the dedup key, as `devExportMap`
  already does?
- Should import consult claude-mem's own deletion records, or should the
  system write its own removal list into the shared repository?
- Is access-based eviction planned for `maintain`, where `access.db` exists?
- Should rule feedback be committed to the shared repository, and should
  distillation skip rules marked `rejected`?

## Appendix: File Index

- **Schema and storage:** `src/types/observation.ts`, `src/core/mem-db.ts`,
  `src/core/access-db.ts`, `src/types/merge-state.ts`, `src/types/config.ts`.
- **Export:** `src/commands/export.ts`, `src/core/filter.ts`,
  `src/core/export-delta.ts`, `src/core/git.ts`.
- **Merge and eviction:** `src/commands/ci-merge.ts`, `src/core/merger.ts`,
  `src/core/scoring.ts`, `src/core/constants.ts`,
  `templates/github-action/merge-memories.yml`.
- **Import and forget:** `src/commands/import.ts`, `src/commands/maintain.ts`,
  `src/core/epoch.ts`.
- **Hook and plugin:** `hooks/hooks.json`, `hooks/post-tool-use.ts`,
  `scripts/setup.js`, `.claude-plugin/plugin.json`.
- **Distillation and dashboard:** `src/core/distiller.ts`,
  `src/core/prompts/distillation-system.ts`, `src/types/distillation.ts`,
  `src/core/dashboard-server.ts`, `src/core/dashboard-distilled.ts`,
  `src/core/dashboard-profiles.ts`.
- **Tests:** `tests/merger.test.ts`, `tests/scoring.test.ts`,
  `tests/filter.test.ts`, `tests/export-delta.test.ts`,
  `tests/integration/*.test.ts`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i -E 'tombstone|deleted_at|forget' -- . ':!bun.lock'` — no match; control `git grep -c -i 'observations_fts' -- src` matches in two files.
- `git grep -n -E 'DELETE FROM|UPDATE ' -- src hooks scripts` — `src/commands/maintain.ts:120` and `src/core/access-db.ts:145` only; nothing updates or deletes `import_log` or `export_log`.
- `git grep -n -E 'getAccessCount|getMaxAccessCount' -- src hooks scripts tests` — the two definitions in `src/core/access-db.ts`; no caller.
- `git grep -n -E 'mode: "hook"' -- src` — `src/core/analytics.ts:334` and `src/core/dashboard-server.ts:235`, both display scoring; the two type declarations.
- `git grep -n -E 'feedback\.json|loadFeedback|status ===? "(accepted|rejected)"' -- src hooks scripts templates` — writers in `distiller.ts` and `dashboard-distilled.ts` and one display read at `dashboard-distilled.ts:92`; no comparison on a status.
- `git grep -n -i -E 'restore|backup' -- src` — the copy at `src/commands/maintain.ts:40-43` and the help text; no restore.
- `git grep -n -i -E 'chroma|embedding' -- src hooks scripts` — no match; control `git grep -c -i 'sqlite' -- src/core/compat.ts` matches.
- `git grep -n -E 'rules\.md|CLAUDE\.md' -- src hooks scripts templates` — the writer, the dashboard reader, the disclaimer and two prompt lines; nothing writes a `CLAUDE.md`.
- `git grep -n -E 'listen\(' -- src` — `src/core/dashboard-server.ts:608`, with a port and no host.
- `git grep -n -E 'computeDiffusion|maintain' -- tests` — no match.
- `git ls-files | grep -i -E 'security'` — `docs-site/docs/best-practices/security-privacy.md` only; no `SECURITY.md`.

## History

**2026-12-10** — [`99a126ffe42f0b929614008c2482a24beaee33e2`](https://github.com/lopadova/claude-mem-sync/commit/99a126ffe42f0b929614008c2482a24beaee33e2) — first report, at 99a126f (the merge of the v1.3.0 README pull request, dated 4 December 2026). No mark; the near-misses are in [section 7](#7-write-mechanics) and [section 9](#9-reliability-safety-and-trust). Screened before reading: three auto-run surfaces, a Claude Code plugin manifest and `hooks/hooks.json` with a Setup build and a PostToolUse logger, and a root `CLAUDE.md`, read as data. Read with `git grep` and `sed`; nothing installed, built or run.
