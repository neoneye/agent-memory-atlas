---
title: "Counterparts"
eyebrow: "Correction and forgetting in a personal companion"
description: "Counterparts decides whether repeated words revive a memory, create a new one or point back to a correction."
root: ../..
page_kind: system
source_name: "mlapeter/counterparts"
source_url: https://github.com/mlapeter/counterparts
archive_name: "mlapeter--counterparts"
revision: f409b208fbc753140350afe94e8e910a01e96e71
revision_url: https://github.com/mlapeter/counterparts/commit/f409b208fbc753140350afe94e8e910a01e96e71
analyzed_at: 2027-01-02
licence: "Business Source License 1.1 from 0.4.0, with restrictions on commercial offerings and exceptions for internal and entirely free use. Earlier versions MIT"
size: "262,096 lines of TypeScript under src/ including 7,875 in core/store/index.ts, plus 33,600 under hosted/src/ and 33,647 lines of TypeScript and MJS under tools/"
activity: "6,641 commits on master from 25 August 2026 to 2 January 2027 under 4 author names"
tests: "10,563 literal single- or double-quoted test calls across 523 test files under test/ (282,873 lines of TypeScript including helpers), plus 1,394 across 139 hosted test files. Counts describe source declarations"
capabilities: "trust_state, audit_log, negative_eval"
capability_evidence:
  trust_state: "corrected memories leave ordinary search and retain their correction on direct lookup | src/adapters/mcp/server.ts:3047-3066, src/core/reconsolidation.ts:1007-1035, src/core/store/index.ts:3373-3374, src/core/recall/activate.ts:550-560, src/adapters/mcp/deliberate.ts:787-822 | remember can settle a pair as corrected. The store archives the losing row with that reason. Candidate assembly excludes archived rows and a handle lookup carries the standing label | the archive bit also covers decay. Only forgetting reasons qualify for revival by repetition. The model can correct ordinary memories itself"
  audit_log: "append-only removal and hold history by memory id | src/core/store/operational.ts:878-885, src/core/store/index.ts:4640-4655, src/core/store/index.ts:6649-6658, src/core/removal-hold.ts:171-188, src/adapters/cli/removal.ts:1032-1079 | a chat deletion appends held. Release and sweep claims append released or erasing. The erase records requested, dark, chased and complete stages. deniedIds reads the log to exclude hidden ids | covers removal. Undo updates the undone flag in contradiction_settles. Tests simulate damaged removal records with direct SQL"
  negative_eval: "the stored session briefing excludes a disabled folder and retains the local text | test/stored-wake-folder-off.test.ts:68-119, test/projects-travel.test.ts:259-270, test/contradictions.test.ts:511-520 | after publishing a briefing the fixture changes the other folder to off, paused or observer. It excludes two names while requiring the local line and self description. A separate neighbour query returns a live match and excludes an archived one | these tests exercise the wake and write neighbours. Ambient recall allows strong matches from other projects"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory row with title, body in the model's own words, kind (self, person, entity, skill, place, fact), an about mark (me, us, owner, world, work), three salience dimensions, band, use and return counts, fade, status, feelings and trait rows, source and origin folder"
  storage: "One SQLite file per owner (counterparts.sqlite, WAL, synchronous FULL) holding bodies, versions, edges, contradictions, beliefs, folder projects and logs. A second SQLite file caches tokens and static embeddings. JSONL capture buffers live outside both databases. A hosted variant serves one such store per account"
  retrieval: "Per-turn token, semantic, calendar and graph cues compete for 2,048 bytes within 1,200 ms. Deliberate recall can search by question or expand an id with its standing"
  write: "The model submits memories through remember or session_end. A project ledger checks repeated content and five gates screen proposals. Repeating an eligible pruned body in a live session restores the same id"
  update_delete: "Changed cuts strength, corrected archives, open keeps both. A deletion hold covers joined exact copies and dependent card facts. The sweep can claim it after 24 hours. Erasure clears deposit hashes but retains capture hashes"
  scoping: "The wake selects work by project and can rebuild a saved briefing after a folder is disabled. Other projects face a 1.25 multiplier in ambient recall. Hosted requests select a store by authenticated account"
  integration: "Claude Code hooks and 10 MCP tools, Desktop wake, remote connectors including claude.ai and ChatGPT, Codex as a reader, CLI, dashboard and headless night runs"
  background: "A worker maintains embeddings, snapshots and deletion holds. Sleep archives eligible rows after 14 lived days below 0.02. Optional model passes consolidate memories and write person cards"
  trust: "A corrected row leaves search but retains a labelled id lookup. Unsettled pairs affect labels and rank. Sessions can undo detector retellings and reverse some changes"
  strengths: "Archive reasons control revival. A correction invalidates facts derived for a person card. The removal record doubles as the read filter"
  risks: "A session can archive an ordinary memory directly. A hold can end in erasure without review. Project boundaries soften during recall and a fresh write can repeat erased words"
---

## 1. Executive Summary

Counterparts gives a personal AI companion a memory shared across sessions.
The model writes what it learned. When it repeats a note, the reason the note
left recall determines whether the original returns. The model can also
correct ordinary memories and initiate erasure without waiting for a person.

Consider a note about the location of a spare key. After disuse, repeating the
note can restore its original id and history. After a correction, the same
write can return a pointer to the replacement. After deletion, a fresh write
can create another memory with the same words. The distinction matters for
anyone who expects deletion to prevent relearning.

**Licence.** The Additional Use Grant in `LICENSE` restricts third-party
offerings that bundle or install Counterparts, paid products that require it,
and hosted or API services. Exceptions 2 and 5 cover internal use and entirely
free offerings without fees, paid tiers or advertising. The Business Source
License applies from 0.4.0 under
[the 12 November 2026 change](https://github.com/mlapeter/counterparts/commit/4ab3493e6efcbe5a18953c8ba32607c99be5b9d8).
Each version converts to Apache 2.0 after 4 years. The README says earlier
copies remain MIT. `CONTRIBUTING.md` grants the author perpetual, irrevocable
rights to sublicense contributions under commercial terms.

## 2. Mental Model

A proposal that passes intake can become a live memory immediately.
A contradiction gives the pair a disposition. `changed` cuts the older
memory's strength once, normally by a factor of 0.5. `corrected` archives
it. `open` keeps both accounts in circulation. An unsettled pair lowers the
older account's rank and adds a warning (`src/core/reconsolidation.ts`,
`src/core/physics/index.ts:756`, `src/core/recall/standing.ts`).

**Falling below reach and leaving search are separate steps.** Deliberate
recall can find a weak memory that ambient recall skips. The nightly prune
can archive it after 14 lived days below strength 0.02, subject to the other
guards in `pruneVerdict` (`src/core/physics/index.ts:2994-2995`,
`src/core/sleep/prune.ts`).

**The same sentence has several possible futures.** These cases assume an
ordinary memory, matching text in the same folder and a live session on the
original host. A write-up means a pass over an existing conversation. The ledger ignores
case and whitespace, but restoring an id requires the stored body to match
the proposal exactly (`src/core/remember/proposals.ts:948-954`,
`src/core/counterpart-deposit.ts:284`).

| State of the original | What happens when the writer repeats it |
| --- | --- |
| Live | The ledger reports `duplicate-content`. |
| Pruned or `faded-by-decay`, with no replacement | The original id returns. Its strength restarts and its original learning date survives. A background write-up leaves it archived. |
| Corrected, with the replacement live | A plain repeat reports what holds. Explicitly naming the replacement in `updates` can mint a third row. |
| Corrected, with the replacement itself forgotten or erased | The words can form a new row. The corrected row stays archived. |
| Held for deletion or erased | A fresh write can mint another id. The original remains denied. A late write-up sees the duplicate. |

The distinction comes from `repeats`, `forgottenOf` and `freedOfNewer`
(`src/core/counterpart-deposit.ts:202-252`, `:624-652`). `whyNotBroughtBack`
checks the denial list, archive reason and replacement chain before
`bringBackForgotten` resets `fade` and records `memory.brought-back`
(`src/core/bring-back.ts:46-57`, `:120-141`).

```mermaid
%% caption: A repeated sentence in the same folder can restore an id, mint another or leave the correction in force.
flowchart TD
    A["Same words as a prior<br/>accepted proposal"] --> B{"Live session write?"}
    B -- "No" --> C["Late write-up<br/>Duplicate refused"]
    B -- "Yes" --> D{"Original held<br/>or erased?"}
    D -- "Yes" --> E["New id possible<br/>Old id stays denied"]
    D -- "No" --> F{"Forgotten with<br/>no replacement?"}
    F -- "Yes" --> G["Restore original id<br/>Keep history and dates"]
    F -- "No" --> H{"Replacement forgotten,<br/>erased or live and<br/>named for update?"}
    H -- "Yes" --> I["New id possible<br/>Keep the old trail"]
    H -- "No" --> J["Duplicate refused<br/>Report replacement<br/>when available"]
```

## 3. Architecture

The local installation runs short-lived Claude Code hooks, a stdio MCP
server and a detached worker over a common store. A dashboard can open it
too. The optional night run starts headless `claude -p` children for model
work (`src/adapters/claude-code/night-run.ts`).

**Storage.** `counterparts.sqlite` holds bodies, versions, edges and mutation
records. It uses WAL and `synchronous = FULL` (`src/core/store/db.ts:253-256`,
`:594`). A second SQLite file holds rebuildable token postings and static
embeddings. Project capture files live separately under `spans/`. A snapshot of
the database and a copy of the capture directory therefore contain different
evidence (`src/core/store/cache.ts`, `src/core/remember/spans.ts`).

**Hosted.** The server takes the store id from the authenticated caller and
passes it to `withTenant`. It rechecks the person and store before dispatch.
This separates accounts even though projects within one store can share
memories (`hosted/src/server.ts:280-375`, `hosted/src/tenants.ts`).

### Deployment and ergonomics

The CLI installation uses `bun add -g counterparts` followed by `counterparts`.
The package lists Bun 1.3 and Node 22.15 as runtime floors. The plugin
launcher tries local runtimes and can download a prebuilt executable on
supported platforms. `COUNTERPARTS_BINARY_DOWNLOAD=off` disables that option
(`package.json`, `src/adapters/plugin-run.sh`).

Local semantic search uses the `counterparts-model-potion` data package.
The host supplies the generative model and receives the recalled text.
The worker can check the npm registry for updates. The local dashboard probes
a loopback address (`src/adapters/update-check.ts`, `src/adapters/dashboard/web/probe.ts`).

## 4. Essential Implementation Paths

**Capture.** Claude Code hooks pass turns to the lifecycle adapter and append
text to the folder's span buffer. After enough material accumulates, the Stop
hook asks the model for a `session_end` write-up and a `chapter`. A fallback
interpreter processes uncovered spans from quiet sessions missing an end
boundary (`src/adapters/claude-code/hooks.ts`, `src/adapters/lifecycle.ts`,
`src/core/remember/fallback.ts`).

**Deposit.** `remember` also takes a direct write. The deposit builds the
`repeats` callback and calls `prepareProposal`. An accepted proposal can
reach `mint` or restore a forgotten row. `applyRevision` routes a declared
update to a belief challenge, an identity challenge, replacement or a pair
settlement according to the target (`src/core/counterpart-deposit.ts`,
`src/core/remember/proposals.ts`, `src/core/revision.ts:220-427`).

**Correction.** `settleOutcome` passes the session's decision to
`settleContradiction`. The core checks the pair and calls `supersede`.
For `corrected`, the store applies the archive instruction with the settle.
Ordinary search drops the old id. Explicit lookup can show its original words
and the correcting id (`src/adapters/mcp/server.ts:3047-3066`,
`src/core/reconsolidation.ts:594-695`, `:1007-1035`,
`src/core/store/index.ts:3373-3374`, `src/adapters/mcp/deliberate.ts:787-822`).

**Derived facts.** With `counterparts dream --cards on`, the night can write
a person card. A card points to memories by id. A fact the night derives
cites its sources in `meta.sources`. Changing or correcting a source drops
dependent facts from the card, except for operations the core classifies as
the same account, such as a retelling. A session can also put an existing
memory on a card (`src/adapters/cli/commands-self.ts`, `src/core/dream/cards.ts`,
`src/core/reconsolidation.ts:1074-1103`).

**Retrieval.** `recallForTurn` combines date and text cues with project
context and semantic hits. `activate` builds candidates, `recallableRow`
filters them and the gate assigns prominent lines or footnotes.
`recall` with a question defaults to `facts` and accepts `meaning`.
An id or handle takes a separate expansion path (`src/core/counterpart.ts:3870-3887`,
`src/core/recall/activate.ts`, `src/adapters/mcp/server.ts:3826-3855`).

**Sleep and removal.** The sleep cycle handles decay, pruning, linking and
consolidation. The local worker separately calls `sweepHeldRemovals`.
The hosted timer drives `sweepSteps` inside the selected store's queue.
Both use the console's erasure code (`src/core/sleep/cycle.ts`,
`src/adapters/claude-code/bin/runner.ts:736`, `hosted/src/app.ts:1136-1159`,
`src/adapters/cli/removal.ts:1754-1775`).

## 5. Memory Data Model

The `memories` table (`src/core/store/operational.ts`) carries the
body, title and verbatim `meta` JSON beside `type`, `kind`,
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
| `contradictions` | one row per pair with state `unsettled`, `settled` or `withdrawn` and fields `how`, `holds`, `over` |
| `contradiction_settles` | actor, kind, why, day, an `undone` flag and undo detail |
| `belief_support`, `memory_subjects`, `memory_tags` | belief evidence, subjects and tags |
| `folder_projects` | which folders the owner joined into one project |
| `dreams`, `dream_changes`, `reflections` | the night's work, each change recorded for undo |
| `events` | telemetry subject to retention, including `gate.deposit` and `memory.brought-back` |
| `removal_record`, `removal_tombstone` | removal and hold stages, and a content-free skeleton of the removed row |

The `person.card.<id>` record stores references and times. A session-authored
fact remains an ordinary memory. A night-authored card fact carries
`meta.card` and is excluded from general candidate assembly
(`src/core/person-card.ts`, `src/core/recall/activate.ts:581`).

## 6. Retrieval Mechanics

**The wake is the briefing delivered at session start.** Its “Work here”
section queries `origin_scope` for the project's folders. Joining folders
extends that set. `threadPlace` keeps another project's work out of the local
thread list (`src/core/store/reads-memories.ts:178-194`,
`src/core/self/work.ts:146-150`, `:351-387`).

A saved briefing can predate a folder setting. If the normal assembly did
not produce a briefing, `otherFolderOff` checks for an off, paused or observer
folder, or unreadable settings. In that case the host tries to assemble the
briefing again. If that fails, it can deliver a minimal self page
(`src/adapters/lifecycle.ts:1255-1267`, `src/core/counterpart.ts:975-1005`).

**Ambient recall crosses projects.** `anotherProjects` compares the stored
origin folder and work classification with the session's project. The default
gate multiplies the admission and loud thresholds for outside work by 1.25.
`RECALL_BY_PROJECT` would exclude it and defaults to `false`. The separate
`nightClosed` filter supplies an empty set for ordinary deliberate recall
(`src/core/counterpart.ts:3934-3965`, `src/core/recall/tunables.ts:942-943`,
`src/core/recall/index.ts:960-961`, `src/adapters/mcp/server.ts:3653-3661`).

**Semantic recall normally uses the current prompt.** The hook can score an
inline vector when the store has 1 to 50,000 embeddings. Above that ceiling,
a fresh ranking from the worker can supply the previous turn's hits.
`SEMANTIC_THIS_TURN` defaults to `true` (`src/core/recall/tunables.ts:757-761`,
`src/core/recall/session.ts:720-737`, `src/core/counterpart.ts:4387-4402`).

Token cues use document frequency. Calendar windows add temporal cues through
`prospective.arrivals`. Spreading activation can contribute related memories.
`recallableRow` rejects denied, archived and superseded rows and screens out
handoffs, the self page, entity cards and beliefs. Ambient recall also checks
reach and chapter age (`src/core/recall/activate.ts:550-596`).

## 7. Write Mechanics

The proposal ledger compares normalized text hashes with accepted proposals
in the same folder. The comparison runs when redaction left the draft text
unchanged. The callback decides which matching proposals count as duplicates.
Credential screening comes first in the five checks, followed by precision,
aliases, emotion and a content floor (`src/core/remember/proposals.ts:721-729`,
`src/core/encode/battery.ts:79-119`).

**An unrelated update can leave the new memory intact.** The guard can strip
`updates` and return the proposed pair for an explicit decision. It checks
similarity and shared words, with special handling for closes and date
changes. A writer deliberately repeating old words over their named replacement
can skip the similarity check (`src/core/counterpart-deposit.ts:292-303`,
`:1041-1118`, `test/update-guard-sameness.test.ts`).

**The engine can settle a near-copy.** `retellFor` uses `detectRetelling` and
requests `changed` with actor `detector`. The original remains live at reduced
strength. The session can undo this decision through `remember` while the
direct retelling settlement stands (`src/core/counterpart-deposit.ts:743-768`,
`src/core/reconsolidation.ts:1914-1925`).

### Operational cost

- The MCP write waits for the deposit and lexical indexing. The worker can
  backfill embeddings later. The session supplies the prose.
- Sleep runs arithmetic over stored memories. Optional night children consume
  model calls for tasks including reflection and card writing.
- The recall gate budgets 2,048 bytes and 1,200 ms. Claude Code separately
  limits hook output to 10,000 characters. Recall enters the conversation
  each turn (`src/core/recall/tunables.ts:962`, `:976`, `src/adapters/config.ts:239`).

## 8. Agent Integration

Claude Code exposes `remember`, `recall`, `status`, `session_end`, `chapter`,
`scope`, `self_page`, `dream`, `reflect` and `meet`. `note` aliases `remember`.
Desktop adds `wake`. The claude.ai registry includes `wake` and `delete_memory`.
The hosted server also recognizes ChatGPT callers (`src/adapters/mcp/tools.ts:1750-1761`,
`:2467-2500`, `hosted/src/server.ts:250`).

The model can specify salience, identify the subject and speaker, resolve
pairs and request deletion. Reader hosts such as Codex face an additional
identity guard when settling a pair (`src/core/reconsolidation.ts:559-582`).
The tool registry ties privileges to implementation paths. The test checks
that each named file exists, so changing a function inside it can leave the
check green (`test/mcp.test.ts:702-725`).

## 9. Reliability, Safety, and Trust

**Erasing the correction keeps the old claim out of search.** Suppose a
session corrects the key location from the drawer to the hook. Erasing the
hook note leaves the drawer note archived. For a direct correction,
`chaseRemoved` retains the pair and the last settlement's undo details,
drops the reason text and removes other trail rows. An id lookup can explain
that the correction was erased (`src/core/store/owner-op-seam.ts:367-404`,
`:635-636`, `src/core/recall/standing.ts:239-243`).

That protects the old row. A subsequent live write of the drawer sentence can
receive a fresh id. Applications that require a rejected location to stay
rejected need a separate rule at intake.

**A session can settle ordinary memories by id.** The explicit `settle`
handler takes a pair id or `holds` and `over`. The core checks the records,
including protection and identity status. A session can reverse some direct
`changed` decisions by swapping the two ids. The core refuses a reversal of
the owner's ruling. The separate `undo: true` request requires a standing
detector retelling. For an ordinary correction the owner has
`counterparts settle --undo` (`src/core/reconsolidation.ts:572-655`, `:730-738`,
`src/adapters/mcp/server.ts:3120-3150`).

**A chat deletion hides several records at once.** `removeOutcome` checks
whether the conversation saw or received the id. `holdForRemoval` also holds
unchanged exact copies joined by sleep and card facts citing those sources.
A similarity match alone does not establish an exact copy. `now` can cut
mentions immediately while the memory stays on hold
(`src/adapters/mcp/server.ts:2806-2827`, `:2881-2927`,
`src/core/store/joined-copies.ts:101-138`, `src/core/removal-hold.ts:171-188`).

The sweep becomes eligible after 24 hours. An undo can win until the sweep
claims the hold. Release and claim each recheck the state inside the write.
The owner can finish removal sooner with `--confirm`
(`src/core/removal-hold.ts:222-249`, `:267-294`, `test/hold-local.test.ts`).

**What remains after erasure depends on the store.** `clearDepositHashes`
nulls both `events.ref` and `payload.contentHash` on matching `gate.deposit`
rows while retaining counts. The console identifies residual hashes in
`proposals.jsonl`, `coverage.jsonl` and `consumed.jsonl` when present.
It can also report journal passages that quote the memory. A completed
removal record therefore says little about whether the same words survive
elsewhere (`src/core/store/operational.ts:2523-2555`,
`src/core/store/owner-op-seam.ts:325-327`, `src/adapters/cli/removal.ts:485-515`, `:940-955`).

### Capability decisions

- **`trust_state`** rests on the `corrected` archive reason, its exclusion
  from search and its distinct handling on a repeat.
- **`audit_log`** rests on `removal_record`. It appends hold, release, claim
  and removal stages. `deniedIds` reads those rows. The settlement trail
  itself changes during undo and erasure (`src/core/store/index.ts:3413`,
  `:4640-4655`, `:6649-6658`).
- **`negative_eval`** rests on the populated wake and neighbour tests in
  [section 10](#10-tests-evals-and-benchmarks).
- **`tombstone` withheld.** Removal denies ids. The proposal ledger records
  accepted content per folder. A fresh write can repeat erased words.
- **`bitemporal` withheld.** The dates in [section 5](#5-memory-data-model)
  describe events and record history. `changed` records a decision and a
  strength cut. I found no independent validity interval for the claim.
- **`scope_enforced` withheld.** Account selection and project-specific
  wake queries serve distinct purposes. Ordinary recall can return another
  project's work under the defaults in [section 6](#6-retrieval-mechanics).
- **`human_review` withheld.** The writing session can settle the pair.
  A worker can finish its deletion request without a reviewer.

## 10. Tests, Evals, and Benchmarks

I read the Counterparts tests and ran none of them. The CI workflow splits
the suite into 4 parts per platform and time zone, with separate Node smoke
and hosted runs (`.github/workflows/tests.yml`).

**Exclusion with controls.** A saved briefing drops the names Wendell and
Mark when another folder is disabled while retaining the local line and part
of the self page. A separate query returns a live neighbour and excludes an
archived one (`test/stored-wake-folder-off.test.ts:95-119`,
`test/contradictions.test.ts:511-520`). The project test exercises a hard
filter explicitly switched on. It separately checks that the default is off
(`test/recall-by-project.test.ts:86-108`, `:150-160`).

**Retellings.** A session undoes an automatic near-copy settlement and
recovers the prior strength. The same call on a writer settlement must return
`not-engine-settled` (`test/retell.test.ts:412-454`).

**Correction and repetition.** A test corrects a workplace and checks both
search exclusion and labelled lookup by id. A second fixture checks the
original id and learning date on revival. It exercises a live, held and
erased replacement with both `changed` and `corrected`
(`test/contradictions.test.ts:154-177`,
`test/said-again-after-forgotten.test.ts:107-132`, `:399-461`).

The erased-replacement test requires the old title in the wake before the
update and excludes it afterwards. On the question paths it checks labels
wherever the title appears. It requires the title to appear for `changed`
and checks the exact id lookup for both cases
(`test/earlier-after-fade.test.ts:281-314`).

**Propagation.** A person-card fixture replaces a bakery job with a print
shop job. It checks the empty card fact list after correction and the
replacement after the next night. The deletion case checks that releasing
the source restores the fact (`test/person-cards-night.test.ts:717-744`).

**Erasure.** The worker test runs a minute on either side of the deadline.
The remote tool case preserves a separate deposit with identical words.
Another case holds, restores and erases joined copies together
(`test/erase-clears-hash.test.ts:146-198`,
`test/erase-joined-copies.test.ts:176-211`). The CLI suite checks imports of
the erase module in local and hosted source (`test/cli.test.ts:4692-4757`).

**Replay.** `tools/recall-bench/` replays prompts against a copy of a store.
The project describes a separate external evaluation harness in `docs/TESTING.md`.

**External evaluation.** I counted 1,466 true and 74 false `judgment_1`
values in `locomo/harness/counterparts_locomo_judged.json` in the
[23 December 2026 run archive](https://github.com/mlapeter/counterparts-omnimemeval/releases/tag/omnimemeval-locomo-2026-12-23).
That gives 95.19%, matching the
[OmniMemEval LoCoMo row](https://github.com/MemTensor/OmniMemEval/blob/011b752228e64662115266ed393f1978e81f819d/docs/user_memory/benchmark_results/locomo.md).
The board labels it contributor-run. Opus 5.6 wrote the memories and answered
the questions. The [run notes](https://counterparts.ai/evals/omnimemeval-locomo/)
identify a build just before 0.4.12 and development on the same questions.
This measures an earlier configuration on familiar questions. I did not
rerun it. I found no project paper in the pinned tree.

## 11. For Your Own Build

### Steal

- **Keep the reason for archival.** Exercise the same sentence after disuse,
  correction and erasure. Assert both the returned id and the fate of the
  original row.
- **Keep a correction in force when its source is erased.** Retain enough
  information to explain the old row's standing and allow a deliberate undo.
- **Make derived facts traceable.** Index the facts that cite each source so
  a hold can hide them together. On release check for other held sources.

### Avoid

- Treating a repeated tool call as proof that the owner meant to reassert
  a value. The live-session test describes the writer's context.
- Equating a completed cleanup with the disappearance of a sentence.
  Check capture files, independent copies, journals and restored snapshots.

### Fit

This fits one person who wants continuity across projects, accepts gradual
forgetting and can maintain a local worker and optional model runs. Teams
that need strict project separation or a reviewer before corrections take
effect should choose a different access model.

## 12. Open Questions

- How often does a fresh write after deletion reflect a deliberate restatement
  by the owner versus a model repeating old context?
- How often does a user reverse a mistaken hold before the sweep claims it?
- Above the inline vector ceiling, how often does a topic change make the
  previous turn's ranking misleading?

## Appendix: File Index

- **Capture and deposit** — `src/adapters/claude-code/hooks.ts`,
  `src/adapters/lifecycle.ts`, `src/core/remember/proposals.ts`,
  `src/core/remember/spans.ts`, `src/core/remember/fallback.ts`,
  `src/core/encode/battery.ts`, `src/core/counterpart-deposit.ts`, `src/core/mint.ts`.
- **State and revival** — `src/core/bring-back.ts`, `src/core/revision.ts`,
  `src/core/reconsolidation.ts`, `src/core/physics/index.ts`,
  `src/core/sleep/prune.ts`, `src/core/sleep/cycle.ts`, `src/core/dream/cards.ts`.
- **Retrieval** — `src/core/recall/activate.ts`, `src/core/recall/gate.ts`,
  `src/core/recall/session.ts`, `src/core/recall/standing.ts`,
  `src/core/recall/tunables.ts`, `src/core/self/work.ts`, `src/core/counterpart.ts`.
- **Storage and erasure** — `src/core/store/operational.ts`, `src/core/store/index.ts`,
  `src/core/store/owner-op-seam.ts`, `src/core/store/joined-copies.ts`,
  `src/core/removal-hold.ts`, `src/adapters/cli/removal.ts`.
- **Interfaces** — `src/adapters/mcp/tools.ts`, `src/adapters/mcp/server.ts`,
  `src/adapters/mcp/deliberate.ts`, `src/adapters/claude-code/bin/runner.ts`,
  `hosted/src/server.ts`, `hosted/src/app.ts`.
- **Tests** — `test/said-again-after-forgotten.test.ts`, `test/retell.test.ts`,
  `test/earlier-after-fade.test.ts`, `test/erase-clears-hash.test.ts`,
  `test/erase-joined-copies.test.ts`, `test/person-cards-night.test.ts`,
  `test/stored-wake-folder-off.test.ts`, `test/recall-by-project.test.ts`.

### Recorded searches

- `git grep -n -E '(INSERT INTO|UPDATE|DELETE FROM|DROP TABLE)[[:space:]]+removal_record'` finds the store insert and test-only edits in `test/erase-steps.test.ts`.
- `git grep -n -E 'RECALL_BY_PROJECT|CROSS_PROJECT_BAR_LIFT|nightClosed'` identifies the defaults, the gate, the night filter and the tests that change the settings.
- `git grep -n -E 'removal_tombstone|deletedPrior|freedOfNewer|DUPLICATE_CONTENT|rejected_value|rejected_hash'` identifies the id-level record and the exceptions to duplicate refusal.
- `git grep -niE 'valid_from|valid_to([^k]|$)|valid_until|validFrom|invalid_at|bitemporal|occurred_on'` finds occurrence dates. I found no corresponding validity range in the memory or settlement schema.
- `git grep -niE 'pending.review|human.review|awaiting.approval|settleOutcome|holdForRemoval|sweepSteps'` traces the session decision and automatic sweep. I found no mandatory human resolution on these paths.
- `git grep -liE 'arxiv|bibtex|@article|@misc|doi[.]org|^#+ Citation'` finds a scripted exchange in `tools/harness/developer-week.ts`. `git ls-files | grep -i citation` finds no citation file.

## History

**2027-01-02** — [`f409b208fbc753140350afe94e8e910a01e96e71`](https://github.com/mlapeter/counterparts/commit/f409b208fbc753140350afe94e8e910a01e96e71) — 1,290 commits on. All 3 marks stand. [Repeated writes](#2-mental-model) distinguish disuse, correction and deletion. [Erasure](#9-reliability-safety-and-trust) clears deposit hashes, includes joined copies and preserves direct corrections. Sessions can undo detector retellings. The saved wake rechecks folder settings. The December reading missed inline semantic recall, some reversals, the Node launch path, the direct proposal preparation call, reminder status and licence exceptions. I recounted the published LoCoMo judgments. I screened before reading and found 11 auto-run surfaces, 2 build scripts, 1 fresh manifest and 1 floating dependency surface. I treated `CLAUDE.md` as data and installed, built and ran nothing from Counterparts.

**2026-12-16** — [`50c06dc3b8c87dfd5bd7e9c8d2c60916f0b351a4`](https://github.com/mlapeter/counterparts/commit/50c06dc3b8c87dfd5bd7e9c8d2c60916f0b351a4) — 3,970 commits on, a commit dated 15 December 2026. No mark moved; `scope_enforced` was weighed on the wake's project lanes and withheld, since recall crosses projects ([section 9](#9-reliability-safety-and-trust)). The licence moved from MIT to the Business Source License 1.1 on 12 November 2026, from version 0.4.0. Claims that went stale: `origin_scope` has readers; the confidentiality gate was retired and its column dropped on 21 October 2026, taking that negative case with it; a model can delete a shown memory as a 24-hour hold; the prune waits 14 lived days under the floor; CI exists since 9 October 2026; the prune header's archived-reach sentence was corrected upstream. Screened first: eleven RUNS (plugin manifests, hook registrations, `server.json`), two EXEC (`postinstall`, `prepublishOnly`), three FRESH, one FLOAT, `CLAUDE.md` read as data. Nothing installed, built or run.

**2026-10-01** — [`928b9d30f38b04d72626f90572871ca3fce7b141`](https://github.com/mlapeter/counterparts/commit/928b9d30f38b04d72626f90572871ca3fce7b141) — first reading, at the head of `master`, a commit dated 30 September 2026. Three marks: `trust_state`, `audit_log`, `negative_eval`. Screened before reading: no RUNS and no EXEC findings, one FRESH (`package.json`, inflated because every file in a depth-1 clone dates to the tip), one FLOAT (three caret ranges; the screen did not recognise the committed `bun.lock`), and `CLAUDE.md` recorded as AGENT text and read as data. Read with `grep` and `sed`; nothing installed, built or run.
