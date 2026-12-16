---
title: "Counterparts"
eyebrow: "Human-memory physics for a Claude Code companion"
description: "One SQLite memory for Claude hosts: the model writes its own memories, decay archives them, and contradictions settle on an undoable trail."
root: ../..
page_kind: system
source_name: "mlapeter/counterparts"
source_url: https://github.com/mlapeter/counterparts
archive_name: "mlapeter--counterparts"
revision: 50c06dc3b8c87dfd5bd7e9c8d2c60916f0b351a4
revision_url: https://github.com/mlapeter/counterparts/commit/50c06dc3b8c87dfd5bd7e9c8d2c60916f0b351a4
analyzed_at: 2026-12-16
licence: "Business Source License 1.1 from version 0.4.0 (no product, paid dependency or hosted service offered to others without a commercial licence); earlier versions MIT"
size: "238,625 lines of TypeScript under src/, the store's index.ts alone 6,993 of them, plus 8,443 lines of dashboard JavaScript, 31,930 lines of tooling and a 19,815-line hosted server under hosted/src/"
activity: "5,351 commits on master, 25 August 2026 – 15 December 2026, by one author under two names plus three commits authored as Claude"
tests: "9,376 bun test cases in 434 files (250,807 lines under test/), plus 783 cases in 65 files for the hosted server; a CI workflow runs both on every push to master"
capabilities: "trust_state, audit_log, negative_eval"
capability_evidence:
  trust_state: "a memory archived with reason corrected, withheld from every recall read and readable only by its own id | src/core/reconsolidation.ts:12-21, :221, :912; src/core/recall/activate.ts:549-559; src/core/dream/index.ts:2993; src/adapters/mcp/deliberate.ts:488-491 | a settle with how corrected sets archived = 1 and archived_reason = corrected on the memory it is over. recallableRow drops archived rows for ambient and deliberate recall, the dream bundle reads live rows only, and a handle expansion shows the row with its standing label | there is no candidate state: a memory is believed from the moment it is minted. The same archived flag also carries the prune, the agent can set it through remember's settle, only the owner can undo it, and an unsettled pair is a label and a ranking weight rather than a filter"
  audit_log: "removal_record, the append-only record of removals and holds | src/core/store/operational.ts:876-883; src/core/store/index.ts:4395-4412, :5957-5962; src/core/removal-hold.ts:91-98; src/adapters/cli/removal.ts:1-47 | one INSERT writer and no UPDATE or DELETE on the table anywhere in the tree. A removal appends requested, dark, chased and complete; a model's delete appends held, then released or erasing, each with actor and reason, before anything moves; deniedIds reads the table at every recall and cache rebuild | covers removal and the deletion hold only. Settles are recorded in contradiction_settles, whose undo flips an undone flag; the events table is telemetry pruned after 90 lived days"
  negative_eval: "an archived memory, an archived near-copy, and another project's work must not surface, each beside a positive control on a populated store | test/recall.test.ts:1198-1211; test/contradictions.test.ts:511-520; test/projects-travel.test.ts:259-270, :286-299 | the archive case asserts the sourdough memory is delivered, archives it and asserts the same cue reports it not-a-candidate. The write-neighbours case returns one near-copy and excludes the archived one in the same call. The wake cases keep one folder's work out of another project's Work here lane and keep a folder the host holds home out of every line of the other folder's wake, while the folder's own wake still shows it | the scope cases assert about the wake, not about ambient recall, which carries no hard project filter by default"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory row: title, body in the model's own words, kind (self, person, entity, skill, place, fact), an about mark (me, us, owner, world, work), three salience dimensions, band, use and return counts, fade, status, feelings and trait rows, source and origin folder"
  storage: "One SQLite file per owner (counterparts.sqlite, WAL, synchronous FULL) holding bodies, versions, edges, contradictions, beliefs, folder projects and logs; a rebuildable cache SQLite for tokens and static embeddings; JSONL capture buffers per project directory; daily snapshots. A hosted variant serves one such store per account"
  retrieval: "Ambient per turn on UserPromptSubmit: rarity-weighted token cues, a lagged static-embedding channel, date cues and spreading activation, gated into loud and footnote tiers inside 2,048 bytes and 1,200 ms, with another project's work facing a 1.25 bar lift. A recall tool expands a handle or answers a question through several modes"
  write: "The model writes memories itself: the Stop hook asks for them and the session_end, chapter and remember tools deposit them through a content-idempotency ledger and a five-gate battery with credential redaction. An updates naming an unrelated memory is held, not settled. A crash fallback covers sessions that ended unasked"
  update_delete: "updates plus how settles a pair as changed (one strength cut), corrected (archived) or open; beliefs take pressure; merges and the nightly interference sweep fade the older memory. A model may delete a memory it was shown as a 24-hour hold the worker then erases; the owner's console removal blanks the row, chases copies and deny-lists the id"
  scoping: "One store per owner shared by every project on a machine; one store per account on the hosted server. Work memories stay in their project's wake lanes by origin folder; ambient recall lifts another project's work by 1.25 rather than filtering it; personal memories cross everywhere; directories can be switched off or paused"
  integration: "Claude Code hooks (five events) and plugin; a stdio MCP server with ten tools on Claude Code, plus wake on Desktop and claude.ai and delete_memory on claude.ai; Codex as a reader host; a loopback HTTP door and a hosted OAuth server for remote connectors; a CLI; a local dashboard; a headless claude -p night run"
  background: "A detached worker per session boundary and a nightly cycle: decay on a lived-day clock, archival prune after 14 lived days under strength 0.02, interference fades, core promotion, embedding backfill, the 24-hour deletion sweep; an opt-in dream that merges, links, flags and settles, each change undoable"
  trust: "A corrected settle archives the losing memory out of recall; unsettled, changed and open pairs are labels in front of or after the text; protected and core memories refuse change and correction; no candidate state"
  strengths: "Every tool claim is a registry row whose mechanism pointer a test checks; the erase is reachable only from the console module and the worker's sweep by import-graph test; settles are typed, attributed, explained and undoable; a model's delete is a recorded, undoable 24-hour hold"
  risks: "Any session can archive an unprotected memory by id through remember's settle, and only the owner can undo it; a model's delete of a shown memory is erased after 24 hours with no person in the path; removal leaves the deposit's content hash in the events table and the per-project proposal ledger; ambient recall crosses projects"
---

## 1. Executive Summary

Counterparts is a local-first memory layer for Claude hosts that models itself
on human memory. On Claude Code it runs through hooks and an MCP server; Claude
Desktop, claude.ai through a remote connector, and Codex as a reader host
reach the same store. The model writes its own memories, recall surfaces them
ambiently each turn, and a nightly cycle decays, archives and consolidates them
on a lived-day clock. It is aimed at a personal companion rather than at work
memory, and says so in its README.

What is notable is how much of the correction story is mechanized. Two memories
that disagree are settled as `changed`, `corrected` or `open`, each settle lands
on a trail with actor and reason, and any settle can be undone. A `corrected`
memory is archived out of every recall read and answers to its own id. The
erase itself lives in one console module that an import-graph test fences from
anything a model can reach.

What is weak is the boundary around those mechanisms. The settle has, in its own
words, *"No gate on who"*: any session can archive any unprotected, non-core
memory by naming two ids, and only the owner can undo it. A model can put a
memory it was shown on a 24-hour deletion hold that a clock, not a person,
finishes. Removal leaves a hash of the deposited text in two other places.
Project scoping holds on the wake and not on ambient recall.

**Licence.** The Additional Use Grant in `LICENSE` permits production use only
where it does not include a *"Commercial Offering"*: any product or service
offered to third parties that includes the work, any paid product that needs it
to run, and its functionality offered *"as a hosted, managed or application
programming interface (API) service"*. Those need a commercial licence from the
author. The licence covers version 0.4.0 onward and replaced MIT in
[`4ab3493e6efcbe5a18953c8ba32607c99be5b9d8`](https://github.com/mlapeter/counterparts/commit/4ab3493e6efcbe5a18953c8ba32607c99be5b9d8)
on 12 November 2026. The README, not `LICENSE`, states that copies of earlier
versions stay MIT. Each version converts to Apache 2.0 four years after
publication. `CONTRIBUTING.md` asks contributors for a perpetual, irrevocable,
sublicensable grant to the author *"under any terms, including commercial
licenses"*, while their own use of the result stays under the BSL.

Three marks: `trust_state`, `audit_log` and `negative_eval`.
Section 9 names the four withheld and why. No paper or citation block is in
the tree. The README calls it the third version of a project whose earlier
generations were the author's claude-engram, engram and bansai. The
[windvane](../windvane/) report, which covers 20alexl/claude-engram under its
later name, and the [engram](../engram/) report cover other authors' projects
of those names.

## 2. Mental Model

A memory is a row whose body is the model's own words about something that
happened. It becomes a belief when a proposal clears the intake: the ledger
refuses content already accepted in that project, the gate battery redacts
credentials and refuses stubs, and `mint` writes the row. There is no candidate
state. Every minted memory is live and recallable at once.

It stops being fully believed in six ways.

- **Changed.** A new memory that `updates` it with `how: changed`, a settle, a
  dream merge or the nightly interference sweep multiplies its `fade` by
  `CHANGED_FADE` (0.5) once. It stays recallable, labelled *"Earlier (now …)"*
  (`src/core/reconsolidation.ts:12-38`, `src/core/physics/index.ts:756`).
- **Corrected.** A `corrected` settle archives it with reason `corrected`. It
  leaves recall, stays readable by id, and is never deleted.
- **Below reach.** A computed state: a memory whose strength fell under the
  physics `REACH` leaves ambient recall and the wake's work lines, and
  deliberate recall finds it and a use revives it.
- **Pruned.** The nightly prune archives a memory that has spent
  `D_FLOOR_DAYS` (14) lived days under strength `PHI_PRUNE` (0.02)
  (`src/core/physics/index.ts:679-702`, `src/core/sleep/prune.ts:1-27`).
- **Held for deletion.** A model that was shown a memory in the conversation can
  delete it through `remember`'s `remove` field or, on claude.ai,
  `delete_memory`. The memory is hidden at once, an undo inside 24 hours
  restores it, and the worker's sweep then erases it
  (`src/core/removal-hold.ts:1-24`).
- **Removed.** The owner's console removal, or that sweep, blanks the words and
  deny-lists the id.

An `open` settle moves nothing and shows both memories together. An unsettled
pair, flagged by a dream or noticed at write time, labels the older one
*"Unsettled — may be out of date"* and weighs it down in the gate's ranking; the
label module states the rule, *"A LABEL, never a filter"*
(`src/core/recall/standing.ts:10`).

An `updates` the model declares is read before it settles. When the two
memories look unrelated by embedding cosine or shared words, the new memory
lands and the old one is neither settled nor linked; the model is shown the old
words and asked to settle explicitly if it meant to
(`src/core/reconsolidation.ts:64-77`, `:278-279`).

Beliefs about people and things, and core identity memories, follow a slower
path. A challenge adds pressure, and supersession happens only past a bar, with
lineage kept (`src/core/revision.ts:22-60`). A protected memory refuses change
and correction on every path.

```mermaid
%% caption: how a Counterparts memory is minted, how it stops being believed, and which of those states recall filters
flowchart TD
    P["proposal: session_end,<br/>remember, chapter<br/>or crash sweep"] --> L{"same content already<br/>accepted in this project?"}
    L -- "yes" --> DUP["refused DUPLICATE_CONTENT"]
    L -- "no" --> G{"gate battery:<br/>secrets, precision,<br/>aliases, emotion, floor"}
    G -- "refused" --> REJ["nothing stored;<br/>spans stay for the sweep"]
    G -- "ok" --> LIVE["live memory<br/>archived = 0"]
    LIVE -- "changed settle, merge,<br/>interference" --> FADE["live, fade cut once,<br/>label: Earlier"]
    LIVE -- "corrected settle" --> CORR["archived,<br/>reason corrected"]
    LIVE -- "14 lived days<br/>under 0.02" --> PRUNED["archived,<br/>reason pruned"]
    CORR -- "owner undo" --> LIVE
    LIVE -- "model delete of<br/>a shown memory" --> HELD["held: denied at once"]
    HELD -- "undo inside 24 h" --> LIVE
    HELD -- "24 h sweep" --> REM["body and hash blanked,<br/>id on the deny list"]
    LIVE -- "owner remove,<br/>typed confirm" --> REM
    FADE --> R{"ambient or<br/>deliberate recall"}
    LIVE --> R
    CORR -. "excluded;<br/>readable by id" .-> R
    PRUNED -. "excluded" .-> R
    HELD -. "excluded" .-> R
    REM -. "excluded at load<br/>and rebuild" .-> R
```

## 3. Architecture

Counterparts is a Bun package with a host-agnostic core under `src/core/` and
adapters under `src/adapters/`. On Claude Code, four kinds of process open the
store: a short-lived hook process per event, a long-running stdio MCP server, a
detached worker spawned at session boundaries, and the dashboard's local web
server. A headless `claude -p` night run drives the dream and reflection
through the same MCP server (`src/adapters/claude-code/night-run.ts`). Codex,
Claude Desktop and a loopback HTTP door for claude.ai are further adapters over
the same `McpServer` (`src/adapters/codex/`, `src/adapters/remote/http.ts`).

The store is two SQLite files, called boxes 2 and 3 in the code. Box 2,
`counterparts.sqlite`, is canonical: memory bodies, versions, edges, feelings,
beliefs, contradictions, folder projects and every log, in WAL with
`synchronous = FULL` and a five-second busy timeout
(`src/core/store/db.ts:189`, `:587`). Box 3 is a rebuildable cache of token
postings and static embeddings (`src/core/store/cache.ts`). Raw capture lives
outside both, as JSONL under `spans/` in one directory per hashed project path
(`src/core/remember/spans.ts:18`). A daily snapshot rotates beside the store.

Embeddings come from a static table, potion-base-8M, whose weights ship as the
data-only package `counterparts-model-potion`, the one runtime dependency. The
outbound requests under `src/` are a daily update check to the npm registry,
off by any of four switches (`src/adapters/update-check.ts:1-35`, `:74`), and
the dashboard's loopback probe. Model work is done by the host session or by a
`claude -p` child.

`hosted/` is a separate private package for app.counterparts.ai: one process
serving many people's stores behind accounts and OAuth, the store chosen from
the bearer token and nothing else, one `McpServer` per store, Litestream
replication to Cloudflare R2, and outbound calls listed in one file
(`hosted/CONTRACT.md`, `hosted/src/egress.ts`). Nothing in `src/` imports it.

### Deployment and ergonomics

The install is `bun add -g counterparts` then `counterparts`, which writes the
hook and MCP entries into Claude Code's configuration; a Claude Code plugin
manifest is also committed. Bun 1.3 or newer is required, with a Node smoke
test in CI. No API key is needed and everything runs offline except the host
model and the update check. The store is SQLite and readable with any client,
and `counterparts export` refuses to run without either `--passphrase` or an
explicit `--plaintext` (`src/adapters/cli/export.ts:1-24`). A dashboard shows
memories, the self page, dreams and mechanism health. `counterparts doctor`
checks the installation.

## 4. Essential Implementation Paths

**Capture.** The hooks append each turn's conversational text to the project's
span buffer and count substance for pacing (`src/adapters/claude-code/hooks.ts`).
`Lifecycle` in `src/adapters/lifecycle.ts` holds the host-neutral half: the
wake, recall per turn, the boundary and the ask's pacing.

**Write.** When enough substance has accrued, the Stop hook returns an ask to
the model, which answers with `session_end` (memories) and `chapter` (a journal
entry). `remember` is the deliberate write, and the alias `note` answers as it
(`src/adapters/mcp/tools.ts`, `TOOL_ALIASES`). Each deposit goes through
`submitProposal` (`src/core/remember/proposals.ts:624`), whose ledger refusal is
`DUPLICATE_CONTENT` (`:697`), then the injected gate battery, the update guard
(`src/core/counterpart-deposit.ts:668`), `updates` resolution and a ledger
append. `mint.ts` and `Store.put` write and index the row.

**Fallback.** A session that holds uncovered spans, recorded no end boundary and
went quiet is swept by an injected interpreter in chunks with per-chunk failure
isolation (`src/core/remember/fallback.ts:1-25`).

**Retrieval.** `activate` (`src/core/recall/activate.ts`) builds cues from the
prompt, reads rarity from true document frequency, probes the token index, adds
date cues, a lagged semantic ranking and spreading activation, and assembles
only rows `recallableRow` admits (`:549-591`). The gate then tiers survivors
into loud and footnote under `BUDGET_BYTES: 2048` and `BUDGET_MS: 1200`
(`src/core/recall/tunables.ts:971`, `:985`).

**Deliberate recall.** The `recall` tool's handle path resolves an exact id or
title (`src/adapters/mcp/deliberate.ts`). Questions go through separate modes
for facts, meaning and time (`src/adapters/mcp/facts.ts`,
`src/adapters/mcp/meaning.ts`, `src/core/recall/time-ask.ts`).

**Settle.** `settle` (`src/core/reconsolidation.ts:498`) validates both ids with
`memoryRefusal` (`:476-488`), applies the guards, and goes through `supersede`,
the one door every "A over B" path takes, which cuts fade or archives and writes
the pair, a `contradiction_settles` row and an event. `undo` (`:1195`) reverses
exactly what the trail's detail recorded.

**Sleep.** The nightly cycle runs decay, the archival prune
(`src/core/sleep/prune.ts`), interference, consolidation, core promotion and log
retention with no model call.

**Removal.** `src/adapters/cli/removal.ts` implements the erase: record
`requested`, scan for copies, record `dark`, chase the span buffer and then the
row through `chaseRemoved` (`src/core/store/owner-op-seam.ts`), record `chased`
and `complete`. `sweepHeldRemovals` (`:1303`), called from the worker
(`src/adapters/claude-code/bin/runner.ts:730`), finishes holds older than 24
hours through the same steps.

## 5. Memory Data Model

The `memories` table (`src/core/store/operational.ts:335-396`) carries the
body, title and verbatim `meta` JSON beside the physics: `type`, `kind`,
`band`, salience dimensions, `uses`, `returns`, `fade`, `protected`,
`promoted_identity`, `archived`, `archived_reason` and `superseded_by`. It adds
`about` (me, us, owner, world, work), `status`, `said_by` and, for beliefs,
`birth_route` and `confidence`. Provenance is `source`, `origin_session`,
`origin_scope` (the directory) and `origin_ref`, plus `model`. Time is
`learned_on`, `created_at` and `updated_at` for the record, and `happened_on`,
`occurred_on` and `event_date` for the calendar date the memory is about.

| Table | Role |
| --- | --- |
| `versions` | prior words and dates of a revised row |
| `edges`, `cue_edges` | co-activation and cue links for spreading activation |
| `contradictions` | one row per disagreeing pair: `unsettled`, `settled` or `withdrawn`, with `how`, `holds`, `over` |
| `contradiction_settles` | the trail: actor, kind, why, day, an `undone` flag and undo detail |
| `belief_support`, `memory_subjects`, `memory_tags` | beliefs and what supports them; subjects; tags |
| `folder_projects` | which folders the owner joined into one project |
| `dreams`, `dream_changes`, `reflections` | the night's work, each change recorded for undo |
| `events` | a durable telemetry log, pruned after 90 lived days unless latched |
| `removal_record`, `removal_tombstone` | removal and hold stages, and a content-free skeleton of the removed row |

On a machine there is one store per owner. `origin_scope` is a scope key with
readers: the wake's "Work here" lane selects `WHERE origin_scope = ?`
(`src/core/store/reads-memories.ts:175-191`), and `threadPlace` returns `out`
for a work memory written in a directory outside the session's project, so it
stays out of that wake's lines (`src/core/self/work.ts:117-123`, `:142-147`).
Personal memories, marked me, us or owner or unmarked by kind, cross every
project by design. A per-directory on, off or paused setting in `scopes.json`
is read by the hooks before anything opens (`src/adapters/scopes.ts`), and a
folder the host keeps home is fenced from the wake and the night
(`src/core/dream/slices.ts:732-739`). The hosted server partitions physically:
one store per account.

## 6. Retrieval Mechanics

Recall is automatic. Every `UserPromptSubmit` runs `activate` inside a 1,200 ms
budget and injects at most 2,048 bytes. Cues are tokens weighted by
informativeness over true document frequency. Lexical evidence is
length-normalized in the index and capped per document at a multiple of its
strongest cue.

The semantic channel is lagged on the hot path: the worker ranks the previous
turn against the static embeddings, and the hook reads that ranking. Date cues
come from `prospective`: a memory whose `event_date` window has arrived is cued
by the calendar, not by the prompt (`src/core/counterpart.ts:3581-3601`).
Spreading activation modulates candidates and can add pointer candidates, but
cannot by itself put one in the loud tier.

Assembly admits only live rows. `recallableRow` refuses a denied id, an archived
row, a superseded row, the self page, a per-directory handoff, an entity card
and a belief, and on the ambient path a row below reach or an aged chapter
(`src/core/recall/activate.ts:549-591`). The handoff exclusion carries its
reason: it *"has no project scope of its own that a search could honour"*.

Another project's work faces its admit and loud bars multiplied by
`CROSS_PROJECT_BAR_LIFT` (1.25) in ambient recall; the hard filter
`RECALL_BY_PROJECT` that would skip it is `false` by default
(`src/core/recall/tunables.ts:951-952`, `src/core/counterpart.ts:3656-3680`).
The tunable's own comment says deliberate recall is never filtered. An unsettled
pair's older memory competes at a reduced weight after it clears its bar.

Standing labels are prepended or appended after selection. The render trims
footnotes before gists and ends the block with a sentinel.

## 7. Write Mechanics

The primary writer is the model, asked at the Stop boundary to hand back what
the session taught. `remember` is the in-the-moment write, and its description
asks for many small memories: *"Err toward too many."* Author-claimed salience
is a floor, never a ceiling, and novelty is measured, never claimed.

The gate battery runs all five gates on every proposal and records each
verdict, secrets first (`src/core/encode/battery.ts:1-12`). A proposal refused
by a gate claims no coverage, so its spans stay available to the sweep.

Deduplication at intake is by normalized content hash within one project's
ledger. The dream merges near-copies later. An `updates` from the model settles
when the update guard finds the pair related; one from the crash sweep only
links, because *"a retelling of a transcript does not settle what the
experiencer did not"* (`src/core/revision.ts:45-48`).

Prompt-injected content is not specially filtered. The battery checks shape and
secrets, not truth. A write from a reader host such as Codex cannot settle over
or stand over the counterpart's identity memories
(`src/core/reconsolidation.ts:463-474`).

### Operational cost

- **Write:** synchronous in the MCP call, with no model call inside the write
  path; the model's own turn is the extraction. Lexical indexing happens in the
  same call; a vector follows from the worker's backfill.
- **Background:** the sleep cycle walks the live store on each run with
  arithmetic only. The dream, when the owner opts in, is one `claude -p` run a
  night over what was lived since the last dream.
- **Read:** up to 2,048 bytes of recall per turn, and each hook output field
  held to `HOST_OUTPUT_CHARS` (10,000) (`src/adapters/config.ts:226`). Each
  prompt's injection opens with a `Now:` line in local time
  (`src/adapters/claude-code/hooks.ts:758`), so it differs every turn; it is
  per-turn context, not a system-prompt prefix.

## 8. Agent Integration

Ten MCP tools on Claude Code: `remember`, `recall`, `status`, `session_end`,
`chapter`, `scope`, `self_page`, `dream`, `reflect` and `meet`
(`src/adapters/mcp/tools.ts:1702-1713`). Desktop and claude.ai add `wake`;
claude.ai adds `delete_memory` with `destructiveHint: true`. Each tool spec
carries claim rows, each naming the file that mechanizes it, and a test fails if
a named file is missing (`test/mcp.test.ts:680-704`), which catches a renamed
module but not a renamed function. Most rows are engine rows kept out of the
description the model reads.

The model has broad agency. It writes memories, sets salience floors, marks
feelings and traits, re-marks what a shown memory is about, keeps or retires a
core memory, settles contradictions with any two ids, deletes a shown memory on
a 24-hour hold, changes a directory's memory setting, and in the night run
merges and links what its bundle showed it. It cannot protect a memory, undo a
settle or erase at once; those are console commands.

The wake at `SessionStart` injects the self page the reflection last wrote, a
handoff pointer for the directory, the project's work lines, open threads,
reminders and a hints lane. Compaction is treated as a session-ending path for
capture. `HostLifecycle` isolates the host seam, so a second host needs a new
adapter, not a new core.

## 9. Reliability, Safety, and Trust

**The erase is the strongest part.** It runs only in the console's removal
module, and a test walks the import graph so that nothing a model can reach
imports it; the worker's hold sweep is the one other importer
(`src/adapters/cli/removal.ts:1-10`; `test/cli.test.ts:4692`). The console's
`--confirm` asks the person to type the id back and changes nothing where no
person can be asked. Stages are recorded before anything moves, and the deny
list keeps a restored snapshot from resurrecting the id.

**A model can start a deletion that no person finishes.** `removeOutcome`
refuses an id not shown in this conversation and refuses during a night run,
then appends `held` (`src/adapters/mcp/server.ts:2375-2450`). After 24 hours the
worker's sweep erases it with the console's own code. The undo window is the
only check, and it assumes the person reads the result.

**Removal leaves a hash of the words in two places.** The removal record, the
tombstone and the prune record omit the content hash on purpose, because *"a
hash of low-entropy content is brute-forceable"*. The `gate.deposit` event
stores the secrets gate's content hash as its `ref`
(`src/core/counterpart-deposit.ts:131`), and the chase rewrites only
`events.rolled` payloads in `events` (`src/core/store/owner-op-seam.ts:229-243`).
The per-project `proposals.jsonl` ledger keeps the same kind of hash, and no
file under `src/adapters/cli/` names it. This was read, not reproduced.

**Any session can archive a memory.** `remember` with `settle: {holds, over,
how: "corrected"}` reaches `settle` with actor `session` for any two existing
ids (`src/adapters/mcp/server.ts:2587-2606`). `memoryRefusal` stops only
protected and core memories (`src/core/reconsolidation.ts:476-488`), and the
guards turn a settle of an ordinary memory over a reading or world memory into
`open`. A prompt-injected instruction naming an id would take that memory out of recall
until the owner runs `counterparts settle --undo`.

**Concurrency** is handled by WAL, a busy timeout and `BEGIN IMMEDIATE`; the
hold, its undo and the sweep's claim each re-check inside one write transaction.

Capability marks:

- `trust_state` — awarded on archival with reason `corrected`, which every
  recall read filters; the limits are in the record.
- `audit_log` — awarded on `removal_record`; the settle trail flips an `undone`
  flag and is not append-only.
- `negative_eval` — awarded; evidence in section 10.
- `tombstone` — withheld. `removal_tombstone` and the deny list are keyed on
  the memory id and hold no content by design. The ledger's hash is keyed on
  accepted content, per project, and is not a rejection record.
- `bitemporal` — withheld. `event_date`, `occurred_on` and `happened_on` are
  the date a memory is about. Nothing records when a belief held, and a
  `changed` settle stores no boundary.
- `scope_enforced` — withheld. Three read paths reach memories and one carries
  a project filter. The session-start wake selects its "Work here" lane by
  `origin_scope` and leaves another project's work out of its other lanes.
  Per-turn ambient recall multiplies the bars for another project's work by
  1.25, and its hard filter `RECALL_BY_PROJECT` is `false` by default.
  Deliberate recall is never filtered. A memory written in one project
  therefore reaches a query in another.
- `human_review` — withheld. Nothing waits for a person: the settle, the core
  retire and the delete are on the model's `remember` tool, and the deletion
  hold is finished by a clock.

## 10. Tests, Evals, and Benchmarks

I ran nothing; everything here is from reading the tests at the pin. A bun
preload redirects `homedir()` to a temp directory for the whole run
(`test/preload.ts`). `.github/workflows/tests.yml` runs the typecheck, the
suite under two time zones on Linux and on macOS, a Node smoke test and the
hosted server's tests on every pull request and push to master, with actions
pinned by commit.

**The negative cases.** `"archived and superseded memories never surface"`
(`test/recall.test.ts:1198-1211`) seeds filler, asserts the memory is
delivered, archives it and asserts the same cue reports it `not-a-candidate`.
Only the archive half of its title is exercised. The write-neighbours case
(`test/contradictions.test.ts:511-520`) returns one near-copy and excludes an
archived one in the same call. Two wake cases
(`test/projects-travel.test.ts:259-270`, `:286-299`) keep one project's work
out of another's "Work here" lane and keep a folder the host holds home out of
every line of another folder's wake, beside positive controls.

**The settle suite.** `test/contradictions.test.ts` covers the three kinds,
settles with their trail, undo, refusals, the update guard and the owner
console.

**Not committed.** `tools/recall-bench/` replays prompts against a copy of the
owner's store; no input or result file is in the tree. BEAM and LongMemEval
are named in docs and code comments as runs the author made; no result file for
either is committed. No paper or citation block is in the tree.

## 11. For Your Own Build

### Steal

- **Keep a claim registry where every tool promise names the file that
  enforces it, and fail the build when a named file is gone.** A stated
  privilege then cannot outlive its mechanism silently.
- **Type the disposition of a contradiction.** `changed`, `corrected` and
  `open` do different things to the loser, and a trail with actor, why and undo
  detail makes each reversible exactly.
- **Check a declared update against the memory it names before acting on it.**
  A cosine or word-overlap floor on the pair caught a weaker writer pointing at
  the wrong memory.
- **Put the destructive path behind the import graph.** A test that fails when
  anything model-reachable imports the erase module is a stronger boundary
  than a flag.
- **Make a model's delete a hold.** Hide at once, record the stage, allow an
  undo, erase later from code the model cannot import.

### Avoid

- **An undoable correction the model can make and only a person can undo.**
  If the agent can archive, either let it undo its own settles or queue the
  settle for review.
- **Forbidding content hashes in one table and writing them in two others.**
  A privacy rule on the removal record has to cover every log the deposit wrote.

### Fit

This suits one person who wants a companion with a persistent self across
Claude hosts and is comfortable with Bun, a nightly background run and a store
that forgets on purpose. The maintenance model is one author moving fast behind
extensive in-code contracts, adversarial review notes and CI. A team, a
workspace whose projects must not meet in recall, anyone who needs a specific
fact on demand months later, or anyone building a product on it should walk
away: the design treats fading and cross-project association as features, and
the licence reserves products and hosted services to the author.

## 12. Open Questions

- How often does a `corrected` settle come from the model rather than the
  owner in a lived store, and how often is one undone?
- How often is a model's deletion hold undone, and how often does a person read
  the result before the sweep?
- Does the lagged semantic channel surface the previous topic in a turn that
  changed subject, and how often?
- Is the `gate.deposit` hash in `events` meant to survive a removal, or was it
  missed when the removal rule was written?

## Appendix: File Index

- **Storage and schema:** `src/core/store/operational.ts`, `src/core/store/index.ts`,
  `src/core/store/reads-memories.ts`, `src/core/store/db.ts`, `src/core/store/cache.ts`,
  `src/core/store/paths.ts`.
- **Write path:** `src/core/remember/proposals.ts`, `src/core/remember/spans.ts`,
  `src/core/remember/fallback.ts`, `src/core/encode/battery.ts`, `src/core/mint.ts`,
  `src/core/revision.ts`, `src/core/counterpart-deposit.ts`.
- **Retrieval:** `src/core/recall/activate.ts`, `src/core/recall/index.ts`,
  `src/core/recall/gate.ts`, `src/core/recall/standing.ts`,
  `src/core/recall/tunables.ts`, `src/adapters/mcp/deliberate.ts`.
- **Scope:** `src/core/self/work.ts`, `src/core/dream/slices.ts`,
  `src/adapters/scopes.ts`, `src/core/counterpart.ts`.
- **Correction and forgetting:** `src/core/reconsolidation.ts`,
  `src/core/sleep/prune.ts`, `src/core/physics/index.ts`,
  `src/core/removal-hold.ts`, `src/core/store/owner-op-seam.ts`,
  `src/adapters/cli/removal.ts`.
- **Background:** `src/core/sleep/`, `src/core/dream/index.ts`,
  `src/adapters/claude-code/night-run.ts`, `src/adapters/claude-code/bin/runner.ts`.
- **Integration:** `src/adapters/claude-code/hooks.ts`, `src/adapters/lifecycle.ts`,
  `src/adapters/mcp/tools.ts`, `src/adapters/mcp/server.ts`, `src/adapters/hosts.ts`,
  `src/adapters/remote/http.ts`, `hosted/CONTRACT.md`.
- **Tests:** `test/recall.test.ts`, `test/contradictions.test.ts`,
  `test/projects-travel.test.ts`, `test/mcp.test.ts`, `test/cli.test.ts`,
  `test/preload.ts`, `.github/workflows/tests.yml`.

Not read at this pin: the fact, meaning and time question modes, the belief
(`schemas/`) path beyond its revision table, the dream's internals, the
dashboard, the sidebar plugin under `hooks/sidebar/`, the Codex adapter, and the
hosted server beyond its contract, tenancy and egress files.

### Recorded searches

Checked against the checkout at the pinned revision.

- `git grep -n -E 'RECALL_BY_PROJECT: (true|false)' -- src` — one hit, `src/core/recall/tunables.ts:951`, `false`.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|validFrom|invalid_at' -- src` — no hits; positive control `git grep -n -E 'event_date' -- src/core/store/operational.ts` hits the DDL.
- `git grep -n -E '(DELETE FROM|UPDATE|DROP TABLE)[[:space:]]+removal_record'` — no hits; positive control `git grep -n -E 'INSERT INTO removal_record'` hits `src/core/store/index.ts:4404` only.
- `git grep -n 'proposals.jsonl' -- src/adapters/cli` — no hits; positive control `git grep -n 'proposals.jsonl' -- src/core/remember/spans.ts` hits the writer.
- `git grep -n -E 'FROM events|UPDATE events|DELETE FROM events' -- src/core/store/owner-op-seam.ts` — two SELECTs and one UPDATE of `events.rolled` payloads; no DELETE.
- `git grep -n -E 'undoContradiction|settle --undo' -- 'src/adapters/mcp/*.ts'` — no hits; positive control the same pattern on `src/core/counterpart.ts` hits `undoContradiction`.
- `git grep -l -i -E 'arxiv|bibtex|@article|@misc|doi\.org'` — one hit, a scripted conversation line in `tools/harness/developer-week.ts`; `ls CITATION.cff` finds no file.
- `git grep -n -E 'fetch\(' -- 'src/*.ts'` — the update check, the runner passing `fetch` to it, and the dashboard's loopback probe.
- `git ls-files | grep -iE '\.(jsonl|csv|tsv)$'` — no hits; `git ls-files tools/recall-bench` lists code and a README only.
- `git grep -l -i -E 'longmemeval|locomo|BEAM'` — docs, the CHANGELOG, NOTES files and code comments; no data file.

## History

**2026-12-16** — [`50c06dc3b8c87dfd5bd7e9c8d2c60916f0b351a4`](https://github.com/mlapeter/counterparts/commit/50c06dc3b8c87dfd5bd7e9c8d2c60916f0b351a4) — 3,970 commits on, a commit dated 15 December 2026. No mark moved; `scope_enforced` was weighed on the wake's project lanes and withheld, since recall crosses projects ([section 9](#9-reliability-safety-and-trust)). The licence moved from MIT to the Business Source License 1.1 on 12 November 2026, from version 0.4.0. Claims that went stale: `origin_scope` has readers; the confidentiality gate was retired and its column dropped on 21 October 2026, taking that negative case with it; a model can delete a shown memory as a 24-hour hold; the prune waits 14 lived days under the floor; CI exists since 9 October 2026; the prune header's archived-reach sentence was corrected upstream. Screened first: eleven RUNS (plugin manifests, hook registrations, `server.json`), two EXEC (`postinstall`, `prepublishOnly`), three FRESH, one FLOAT, `CLAUDE.md` read as data. Nothing installed, built or run.

**2026-10-01** — [`928b9d30f38b04d72626f90572871ca3fce7b141`](https://github.com/mlapeter/counterparts/commit/928b9d30f38b04d72626f90572871ca3fce7b141) — first reading, at the head of `master`, a commit dated 30 September 2026. Three marks: `trust_state`, `audit_log`, `negative_eval`. Screened before reading: no RUNS and no EXEC findings, one FRESH (`package.json`, inflated because every file in a depth-1 clone dates to the tip), one FLOAT (three caret ranges; the screen did not recognise the committed `bun.lock`), and `CLAUDE.md` recorded as AGENT text and read as data. Read with `grep` and `sed`; nothing installed, built or run.
