---
title: "Previously"
eyebrow: "A personal agent whose memory is a timeline of conversation slices and a portrait whose guesses expire in code"
description: "A self-hosted personal agent storing each conversation as time-slice Markdown in a GitHub repository, and evolving a user portrait whose guesses expire in code."
root: ../..
page_kind: system
source_name: "previously-lab/agent"
source_url: https://github.com/previously-lab/agent
archive_name: "previously-lab--agent"
revision: 4edc4f60f4586faf96851f16365d02ae054db507
revision_url: https://github.com/previously-lab/agent/commit/4edc4f60f4586faf96851f16365d02ae054db507
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, matching the README badge; package.json is private and names no licence; no rider"
size: "57,291 lines of TypeScript under src; the memory is src/lib/episodic (9,116 lines, tests excluded), src/lib/evolution (1,523) and the housekeeping step in src/app/api/chat/steps.ts (2,186)"
activity: "507 commits from 25 June to 14 September 2026 under two author names plus github-actions[bot]; the pin is a Vercel build fix"
tests: "138 Vitest and Playwright files and 29,978 lines under tests and __tests__, with 1,937 lines opening an it or test case; no CI workflow runs them"
capabilities: "trust_state, negative_eval"
capability_evidence:
  trust_state: "the direction document's hypothesis pool, a section the fitness analyzer's rubric excludes | src/lib/evolution/direction-agent.ts:113-145, :395-432, :675-700, src/app/api/chat/steps.ts:826-841 | a guess lives under # Hypotheses as a line `- [proposed {sliceId}] … — falsify if: …` whose pointer add_hypothesis stamps from the current slice, with no field for the model to set; promote_hypothesis moves it into # Portrait, remove_hypothesis deletes it, and retireExpiredHypotheses drops it in code once four newer slices exist. The turn analyzer scores against the Portrait section only, and the main prompt renders the pool under an UNVERIFIED GUESSES heading. Limits: add_portrait writes a confirmed entry with one ref and no pool stage; refs are checked for shape, not existence; the bridge housekeeping path ships the whole document; refuted and retired guesses leave no record, so a remove and re-add restarts the clock | tests/app/api/chat/steps.test.ts:1557-1573, tests/lib/evolution/direction-agent.test.ts:352-362, :445-470"
  negative_eval: "recall references, the ongoing slice excluded | src/lib/episodic/flash/recall.ts:728-734, :1102-1111 | runRecallSearch passes the model's references through excludeCurrentSlice and filterKnownSliceIds; the test feeds a report citing a past slice and the ongoing one and asserts the output equals the past reference alone. Limits: the filter covers the references list, not the answer text, and recall's own readSlice will open the ongoing slice | tests/lib/episodic/recall-agent.test.ts:273-297, tests/lib/episodic/recall.test.ts:44-56"
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Three kinds, all Markdown or JSON files. A time slice: one conversation burst of user and agent turns with model-written focus, summary, tags and tone. A user card: identity, a profile paragraph, anchor facts, Now hooks and Horizon commitments. A direction document: a six-dimension portrait plus a pool of at most ten falsifiable hypotheses"
  storage: "memory/ in the user's private GitHub repository through the Git Data API, one commit per turn's batch; or the local filesystem with a best-effort isomorphic-git commit per batch; or a read-only demo dataset"
  retrieval: "A recall sub-agent with eight read tools walks timeline, strands, slice summaries and up to eight full slice reads, then answers with quoted references; searchTimeline is weighted substring matching over the catalog. The main agent holds read tools for slices, timeline windows and the card"
  write: "Every turn is appended to its slice. Before the reply, a turn analyzer tags the turn and scores fitness deltas; a bucket net of -5, a slice boundary or an explicit request runs one evolution sub-agent that edits the card and the direction through validated per-entry mutation tools"
  update_delete: "Card and portrait entries are edited or removed by the evolution agent; hypotheses are promoted, removed or retired by a code TTL of four slices; no path deletes a slice; fitness events are cleared after each successful run"
  scoping: "One memory root per deployment and no scope key; the ongoing slice is excluded from recall references"
  integration: "A Next.js app on Vercel with durable Vercel Workflow steps, or a local kernel packaged by a separate client package; the main agent reads memory through tools and the card and portrait ride the system prompt"
  background: "None outside the turn: consolidation, backfill and evolution run inline in the housekeeping step before the reply"
  trust: "Portrait entries are confirmed and hypotheses are guesses: a code-stamped pointer, a code TTL, a rubric that reads the Portrait only, and an UNVERIFIED heading in the prompt. Slices are the only source of fact by charter; the card is a compression"
  strengths: "A guess with a clock the model cannot set; a fitness ledger that zeroes any delta without evidence; a system prompt byte-identical for a slice's life; card and portrait edits through per-entry tools that reject over-cap writes with instructions"
  risks: "Evidence pointers and recall quotes are checked for shape, not content; refuted and retired guesses leave no record; nothing records what an evolution run changed beyond the git commit; no caller identity is checked, and an origin guard that a script passes with one header guards an unused route that appends turns to any slice"
---

## 1. Executive Summary

Previously is a self-hosted personal agent, a Next.js app on Vercel or a local
kernel, that replaces chat threads with a timeline. Each conversation burst is
a *time slice*, a Markdown file in the user's own GitHub repository, and an
evolution sub-agent keeps two compressions of them: a user card and a portrait
of who the user is. The notable part is the portrait's hypothesis pool. A guess
carries a slice pointer the code stamps, expires in code after four newer
slices, and is kept out of the scoring rubric. The weak part is evidence: every
pointer and quote is checked for shape, never against the slice it names, and
nothing that is removed leaves a record.

The design rests on one rule written into the agent's charter: compressed
documents are a map, and past specifics enter an answer only from slice text
(`identity/agent/CHARTER.md:28`). Retrieval is agentic. A recall sub-agent reads
slices and answers in natural language with references, and the main agent is
told to verify rather than browse.

The deployment checks no caller identity. The code says so on purpose, as a
single-user private deployment (`src/lib/security/origin-guard.ts:1-22`). Its
optional access key binds only callers that send no same-origin headers, and
section 9 states what that reaches. No paper accompanies the repository. The
README links a blog post and a separate dataset repository, and no benchmark
result is committed.

## 2. Mental Model

A slice is the record and the only source of fact. It opens with the first
message, and closes after 30 minutes from its start, 30 minutes of silence, or
50 turns (`src/lib/config/defaults.ts:10-14`, `src/lib/episodic/slicer.ts:31-45`).
Its turns are appended every turn, and no path in `src` deletes one. A slice
cannot turn out false; it can only be summarised badly.

Two documents compress the slices, and both can be wrong.

**The card** (`memory/episodic/current-previously.md`) is what the user did, is
doing and plans. It holds an identity head, a profile paragraph with up to eight
anchor facts, up to five Now hooks with a `since` date, and up to five Horizon
commitments with a `by` date (`src/lib/episodic/previously-format.ts:569-662`).
It holds no state per entry. An entry is present or it has been removed.

**The direction** (`memory/evolution/direction.md`) is who the user is. Its
`# Portrait` has six fixed dimensions of confirmed traits, each line ending in
`— refs:` slice ids. Its `# Hypotheses` pool holds at most ten guesses, each a
line `- [proposed YYYY-MM-DD-HHMM] {guess} — falsify if: {condition}`
(`src/lib/evolution/direction-agent.ts:1-56`). This is the state machine:

- **Proposed.** `add_hypothesis` takes a text and a falsification condition and
  no pointer; the code writes `[proposed {current slice}]`
  (`src/lib/evolution/direction-agent.ts:178-182`, `:395-432`).
- **Confirmed.** `promote_hypothesis` deletes the pool line and writes a Portrait
  entry with at least one ref in the same op (`:301-360`). The "two distinct
  slices" rule is checked across the whole document, not per promotion
  (`:646-658`).
- **Refuted.** `remove_hypothesis` deletes the line (`:433-448`).
- **Retired.** `retireExpiredHypotheses` drops any pool line with four or more
  newer slice ids in the catalog, on every accepted proposal and on a no-change
  run (`:113-145`, `src/app/api/evolution/run-card-evolution.ts:213-240`).

The state does work on one read and labels on another. The turn analyzer scores
each turn against the Portrait section only, and a test asserts the pool stays
out (`src/app/api/chat/steps.ts:826-841`,
`tests/app/api/chat/steps.test.ts:1557-1573`). The main prompt carries both,
the pool under *"UNVERIFIED GUESSES about the user"* with an instruction never
to assert one (`src/lib/evolution/direction-agent.ts:675-700`).

Refuted and retired guesses are deleted lines. Retirement is reported to the
console and the turn's stream and written nowhere
(`src/app/api/evolution/run-card-evolution.ts:222-230`, `:259-264`).
A guess can therefore be proposed again with a fresh clock, which the module
calls *"a legal re-proposal, not a loophole"* (`direction-agent.ts:105-112`).

```mermaid
%% caption: Previously's portrait: a guess enters the pool with a pointer the code stamps, leaves by promotion, refutation or a code TTL, and only the Portrait reaches the scoring rubric
flowchart TD
  turn["User turn,<br/>before the reply"]
  turn --> slice["Slice core.md<br/>appended, never deleted"]
  slice --> analyzer["Turn analyzer:<br/>fitness deltas"]
  analyzer --> fitness["fitness.json<br/>blank evidence = 0"]
  fitness --> gate{"Bucket net at -5,<br/>boundary, or<br/>explicit request"}
  gate -->|"none"| idle["No evolution"]
  gate -->|"fired"| agent["Evolution sub-agent<br/>reads slices"]
  agent --> ops["Direction ops,<br/>validated one by one"]
  ops --> pool["Hypotheses pool<br/>proposed id<br/>stamped by code"]
  ops --> portrait["Portrait section<br/>refs checked<br/>for shape only"]
  pool -->|"promote"| portrait
  pool -->|"remove, or<br/>4 newer slices"| gone["Line deleted,<br/>no record"]
  portrait -->|"rubric:<br/>Portrait only"| analyzer
  portrait --> prompt["Main system prompt"]
  pool -->|"under UNVERIFIED<br/>GUESSES heading"| prompt
  agent --> card["User card<br/>Past, Now, Horizon"]
  card --> prompt
```

## 3. Architecture

The app is Next.js 16.3 with the Vercel AI SDK 7 and Vercel Workflow
(`package.json`). Each chat turn is a durable workflow run whose steps are
`housekeeping` and `finalizeTurn`, and every tool call is its own retried step
(`src/app/api/agent/tools.ts:1-13`, `src/app/api/chat/steps.ts:499`, `:2099`).
All memory sub-agents, recall, analyzer, evolution, consolidation and backfill,
run on the turn's main model through one runner
(`src/lib/agents/sub-agent-runner.ts`).

Storage is files under `memory/`. `STORAGE=github` writes through the Git Data
API, one commit per batch (`src/lib/tools/batch-write.ts:1-11`).
`STORAGE=local` writes the filesystem and records a commit with isomorphic-git
when the memory root is a repository, swallowing any failure
(`src/lib/episodic/local-git.ts:1-18`). `STORAGE=demo` is read-only. There is no
database, embedding or vector index.

### Deployment and ergonomics

The cloud path needs a Vercel project, a GitHub token with write access to a
private repository, and a model key (`README.md`, `.env.example`). Client mode
runs the same kernel locally against the filesystem and can drive a local
Claude, Codex or Kimi CLI as the model; that package lives in a separate
repository not read here. The store is Markdown with YAML frontmatter and JSON
indexes, readable and repairable by hand, with git history beside it.
Concurrency is an in-process per-slice mutex; across serverless instances only
the slice's `core.md` is merged on a ref conflict, at most twice
(`src/lib/episodic/slice-mutex.ts:1-15`, `src/app/api/chat/steps.ts:2044-2088`).

## 4. Essential Implementation Paths

- **Capture.** `housekeeping` decides continue, close or create, appends the
  user turn deduplicated by `turnId`, and writes the slice snapshot, monthly
  index and global timeline in one batch commit
  (`src/app/api/chat/steps.ts:608-642`, `:1098-1119`, `:1885-1898`).
  `finalizeTurn` appends the agent turn and writes the reasoning trace to
  `agent.md` (`:2099`, `:2151-2156`).
- **Analysis.** `analyzeTurn` returns message tags, a semantic hint, an intent,
  close marking, an explicit `memory_update`, and fitness deltas, with a 30 s
  budget (`src/lib/episodic/flash/turn-analyzer.ts:1-29`, `:497`). Its
  `memory_worthy` flag gates tag weaving only; the turn is appended either way
  (`src/app/api/chat/steps.ts:1073-1092`).
- **Fitness.** `appendFitnessEvents` stores a delta with blank evidence as 0
  (`src/lib/evolution/store.ts:266-277`). `computeEvolutionTriggers` fires a
  bucket at a net of -5 (`src/lib/evolution/triggers.ts:52`, `:76-88`).
  A successful fitness-triggered run clears every event and signal
  (`store.ts:300-307`, `steps.ts:1375`).
- **Evolution.** `runCardEvolution` runs the evolution sub-agent, 50 steps and
  240 s (`src/lib/episodic/flash/previously-agent.ts:865-868`). It gates the
  direction proposal, applies the TTL, and writes the direction, the card
  (live and per-slice snapshot, only when substance moved) and any playbook for a
  triggered bucket (`src/app/api/evolution/run-card-evolution.ts:213-329`).
- **Retrieval.** `recall` is a tool on the main agent that runs
  `runRecallSearch` with eight tools, up to eight full slice reads and 240 s
  (`src/app/api/agent/tools.ts:338-372`,
  `src/lib/episodic/flash/recall.ts:571`, `:766`, `:850-932`).
- **Context assembly.** `assembleSystemPrompt` stacks the charter, the
  direction block, the card with relative-date annotations, overdue Horizon
  items, a slice-head snapshot, a timeline brief and a strand menu
  (`src/app/api/chat/turn-workflow.ts:676-712`, `:815-880`).
- **Correction.** Card tools `removeNow`, `removePastAnchor`, `resolveHorizon`
  and the direction ops are the only edit paths
  (`src/lib/episodic/flash/previously-agent.ts:565-776`). An explicit request
  on a turn with no other gate runs the card only, with the direction as
  orientation (`src/app/api/chat/steps.ts:1803-1857`).
- **Tests.** Vitest unit and route tests under `tests/` and
  `src/lib/episodic/__tests__/`, and a Playwright layout spec; section 10.

## 5. Memory Data Model

A slice is `memory/episodic/slices/YYYY/MM/DD/HHMM/timeline/core.md`, with
`agent.md` beside it and a card snapshot `previously.md` one level up
(`src/lib/episodic/manager.ts:206-244`). `SliceFrontmatter` carries `slice_id`,
`status` (`active` or `closed`), `start`, `end`, `timezone`, `summary`,
`open_loops`, `decisions`, `tags`, `emotional_tone`, `closed_by` and
`continues_from` (`src/lib/episodic/types.ts:1-2`, `:49-88`). `status` is
lifecycle, not belief.

`strands.json` maps a tag to the slice paths carrying it
(`types.ts:145-156`). `strands/{name}.md` holds a description written only by
the consolidator, after at least five new slices and a seven-day cooldown, and
the file name is refused if it contains a path separator
(`src/lib/episodic/flash/strand-consolidator.ts:204-209`,
`src/lib/episodic/strand-files.ts:58-70`).

Time fields: slices carry start and end; Now items carry `since`, the date
recorded; Horizon items carry `by`, a due date
(`src/lib/episodic/previously-format.ts:623-636`). No field says when a fact
became true apart from when it was written. Scope is the deployment: one memory
root, no user, agent or project key.

The v3 belief format still parsed on read had `confidence`, `superseded_by` and
`refuted_by` per belief (`previously-format.ts:79-96`). The v5 card writer emits
none of them.

## 6. Retrieval Mechanics

Retrieval is a model reading files. The main agent is told to ask `recall` for
topic questions and to use `readTimelineWindow` and `readSlice` itself for
time-anchored ones (`src/app/api/agent/tools.ts:338-357`). Recall's strategy is
strands, then `searchTimeline`, then time windows, then summaries, then full
reads (`src/lib/episodic/flash/recall.ts:829-831`).

`searchCatalog` is the one lexical arm: case-insensitive substring counts over
catalog fields, weighted tags 5, focus 4, summary 3, loops and decisions 2,
strands 1, ties broken newest first (`src/lib/search/slice-search.ts:24-31`,
`:184-194`). There is no embedding; cross-language matching rests on the
analyzer reusing existing tags and on strand descriptions.

Recall's output is checked in two ways after the model returns: references to
the ongoing slice are dropped, and references to ids not in the catalog are
dropped (`recall.ts:728-752`, `:1102-1111`). The quote in a reference is not
compared with the slice text; it reaches the UI as written
(`src/components/chat/tool-renderers/recall.tsx:111`). The charter asks the main
agent to verify before answering, which is a request to the model.

The system prompt is frozen per slice. Every input is anchored to the slice
start so the assembled string is byte-identical turn over turn, and a direction
landed mid-slice is the stated exception
(`src/app/api/chat/turn-workflow.ts:679-690`, `:820-828`). The direction is
capped at 12,000 characters and the card at 8,192
(`src/lib/evolution/direction-agent.ts:100`,
`src/lib/episodic/previously-format.ts:621`).

## 7. Write Mechanics

Writes are hot-path and blocking. Housekeeping runs before the reply: the
analyzer call on every turn, and on a fired gate the evolution sub-agent, inline
so *"the reply reads the freshly-evolved card"*
(`src/app/api/chat/steps.ts:1184`). A turn whose fitness crosses -5 therefore
waits for an agent run of up to 240 s. A slice turn is retrievable after the
housekeeping commit; the card and direction change on the same turn.

No pass rewrites the store. Consolidation and dry-slice backfill run at a slice
close and are capped per pass; evolution reads what it chooses through its
`readSlice`, `readAgentTimeline` and `readPreviously` tools
(`src/lib/episodic/flash/previously-agent.ts:777-823`).

Card writes go through per-entry tools that reject an over-cap write with
instructions, and a loop brake force-applies a truncated write on the third
identical rejection (`src/lib/episodic/card-session.ts:1-31`). Two comments
describe mechanisms the code does not have. `CARD_NOW_EXPIRY_DAYS` is documented
as a mechanical drop, while the agent is only shown the overdue items and decides
(`src/lib/episodic/previously-format.ts:605-606`,
`src/lib/episodic/flash/previously-agent.ts:375-378`). Housekeeping says
accepted mutations are archived (`src/app/api/chat/steps.ts:1152-1153`), while
`runCardEvolution` states there is no archive and writes none.

The main agent holds no write tool: `chatTools` are reads, time, recall, web
search, fetch, image view and thinkDeep (`src/app/api/agent/tools.ts:319-518`).
Agent-generated text still reaches memory, because agent turns are slice text
and the evolution agent reads slices as evidence.

## 8. Agent Integration

Memory is injected and tool-mediated at once. The direction, card, overdue
commitments and recent timeline ride the system prompt; specifics come back
through `recall` or `readSlice`. A checkpoint close carries the previous slice's
last ten turns as a frozen prefix (`src/app/api/chat/steps.ts:485`, `:1928-1948`). In client
mode with a bridge brain, the whole housekeeping phase is one CLI call returning
a JSON report that the kernel validates and applies through the same card and
direction code (`src/lib/bridge-phases.ts:1-34`).

Adapting it means adopting the app. The memory code is not a package, and it
assumes the workflow runtime, the GitHub or local backends and the turn shape.

## 9. Reliability, Safety, and Trust

**Evidence is checked for shape.** A Portrait ref must look like a slice id
(`src/lib/evolution/direction-agent.ts:262-277`), and the steady-state bar is
two distinct ids anywhere in the document (`:646-658`). Neither is looked up in
the catalog. A fitness delta needs non-blank evidence, not evidence found in the
slice. A recall quote is not compared with its slice.
[PCS](../pcs/) refuses a draft citing a turn the host did not supply; here an
invented id of the right format passes.

**Nothing removed leaves a record.** A refuted guess, a retired guess, a removed
card line and a spent fitness generation are all deletions. Slices are never
deleted, so a corrected fact stays in the evidence the evolution agent reads,
and the next run can write it back. Git history holds each prior state but
records no reason.

**Writes from outside.** No route or server action checks a caller identity, by
design (`src/lib/security/origin-guard.ts:1-22`). `guardRequest` protects five
POST routes and admits any request whose `Origin` matches `Host` or whose
`Sec-Fetch-Site` is `same-origin`, before it looks at `ACCESS_SECRET`
(`:29-62`); the committed test passes a bare `Sec-Fetch-Site` header with the
secret set (`tests/lib/security/origin-guard.test.ts:37-41`). A script sets
either header. `.env.example` describes the key as binding non-browser callers
of `/api/episodic/flush` (`.env.example:67-71`). That route appends caller-supplied
`user` or `agent` turns to any slice id, and nothing in `src` calls it
(`src/app/api/episodic/flush/route.ts:28-46`, `:157-179`). Turns written there
become evidence for the portrait. Reads are open to anyone who loads the
deployment.

**What holds.** The hypothesis clock is code's: the op schema has no pointer
field, and retirement runs even when the agent proposes nothing. The fitness
trigger is arithmetic over stored deltas, not a model's judgement. The flush
route validates the slice id before building a path, and strand file names
refuse separators. Demo mode skips every evolution write.

**Marks withheld.** `tombstone`: no record of a rejected value exists; refuted
guesses are deleted and can be re-proposed with a new clock. `audit_log`:
`fitness.json` is cleared each generation, `agent.md` takes reasoning traces and
signal lines rather than mutations (`src/lib/episodic/rework-signal.ts:151-170`),
and the per-slice card snapshot is a state copy; git commits are the only
mutation trail. `human_review`: the user sees the evolution diff in the turn's
stream after it is written, and an explicit request is an instruction the
evolution agent interprets. `scope_enforced`: one root per deployment and no
key. `bitemporal`: `by` is a due date and `since` is record time.

## 10. Tests, Evals, and Benchmarks

The suite is broad and unit-shaped: 138 files, mostly Vitest with the runner and
storage mocked. No workflow in `.github/workflows` runs it; the two workflows
bump a version and release the kernel. I ran nothing, so this section rests on
reading.

Memory-specific coverage includes the direction validator, op applier, TTL and
prompt block (`tests/lib/evolution/direction-agent.test.ts`), the fitness store
and triggers, the card session and format, and the recall pipeline. Three cases
carry the marks. The rubric test asserts the pool stays out of the analyzer's
input (`tests/app/api/chat/steps.test.ts:1557-1573`). The TTL test asserts a
guess at four newer slices is gone while guesses at three and zero remain
(`tests/lib/evolution/direction-agent.test.ts:352-362`). The recall test asserts
the output keeps a past reference and drops the ongoing slice's
(`tests/lib/episodic/recall-agent.test.ts:273-297`).

Missing: a test that a fabricated ref fails the evidence bar, which it does not;
a test that a refuted guess cannot return; a test on the answer text of recall
rather than its references; any retrieval-quality evaluation. The README's
playground runs against a dataset in another repository, and no result from it
is committed here.

## 11. For Your Own Build

### Steal

- **Give a guess a clock the model cannot set.** Stamp the proposal pointer from
  the current session in code, leave no argument for it in the tool schema,
  and expire it in code on every write, including a no-change one.
- **Keep guesses out of the scorer, not only out of the assertion.** A rubric
  that reads confirmed traits alone stops an unverified guess from shaping what
  counts as failure.
- **Zero an evidence-less score at the store.** A delta without evidence is
  stored as 0, whoever the caller is.
- **Freeze the system prompt per session window.** Anchor every relative date
  and annotation to the window's start, and let memory change the prefix only at
  the boundary.
- **Edit compressed memory through per-entry tools with rejections that teach.**
  Over-cap writes come back with arithmetic, and repeated identical rejections
  escalate instead of looping.

### Avoid

- **An evidence pointer validated by regex.** Resolve it against the catalog,
  and check a quote against the text it claims.
- **Deleting what was refuted.** Keep the refuted guess keyed on its text, or
  the next run proposes it again on the same slices.
- **A comment describing a mechanism the code removed.** Two here, one claiming
  an archive and one a mechanical expiry, mislead the next reader of the
  write path.
- **An access key that a header can bypass.** Bind non-browser callers to the
  key whatever their `Origin` or `Sec-Fetch-Site` claims, and unmount routes
  nothing calls.

### Fit

This suits one person who will run a private deployment, accepts a model call on
every turn and an occasional multi-minute pause before a reply, and wants memory
they can read in a repository. The portrait loop is the part with no close
equivalent and the part to study. Anyone needing several users, deletion that
holds, or retrieval that scales past an agent reading files should not adopt
it; the code assumes one owner and a URL nobody else knows.

## 12. Open Questions

- Is `/api/episodic/flush` meant to stay mounted with no caller, and should
  `ACCESS_SECRET` bind requests that carry same-origin headers?
- Would the evidence bar resolve refs against `timeline/index.json`, as recall
  already does for its references?
- Should a refuted hypothesis be recorded so it cannot return with a new clock?
- On a cross-instance ref conflict in the housekeeping commit, which writes win
  for `fitness.json`, the card and the direction? Only `finalizeTurn` merges.
- Does the README's *"Trivial turns stay out of memory"* mean tags only, as the
  code does?

## Appendix: File Index

- **Storage and schema:** `src/lib/episodic/types.ts`, `manager.ts`,
  `io-helpers.ts`, `local-git.ts`, `previously-format.ts`, `strand-files.ts`,
  `timeline/store.ts`, `src/lib/evolution/store.ts`, `paths.ts`,
  `src/lib/tools/batch-write.ts`.
- **Write path:** `src/app/api/chat/steps.ts` (`housekeeping`, `finalizeTurn`),
  `src/lib/episodic/flash/turn-analyzer.ts`, `previously-agent.ts`,
  `card-session.ts`, `src/app/api/evolution/run-card-evolution.ts`,
  `src/lib/evolution/direction-agent.ts`, `triggers.ts`,
  `src/lib/episodic/rework-signal.ts`, `strand-consolidator.ts`.
- **Retrieval and context:** `src/lib/episodic/flash/recall.ts`,
  `src/lib/search/slice-search.ts`, `src/app/api/agent/tools.ts`,
  `src/app/api/chat/turn-workflow.ts`, `identity/agent/CHARTER.md`.
- **Routes and guard:** `src/lib/security/origin-guard.ts`,
  `src/app/api/episodic/flush/route.ts`, `src/app/api/chat/route.ts`.
- **Tests:** `tests/lib/evolution/`, `tests/lib/episodic/`,
  `tests/app/api/chat/steps.test.ts`, `tests/lib/security/origin-guard.test.ts`.
- **Not read:** the UI under `src/components` (the 3D timeline included),
  `src/lib/models`, most of `src/lib/bridge-phases.ts` and
  `src/app/api/agent/tool-executors.ts`, web search, vision, and `scripts/`.

### Recorded searches

Run from the tree root at the pin. Each pattern was first run against a term it
ought to match.

- `git grep -n -i -E 'deleteFile|unlink|rmSync|deleteSlice|removeSlice' -- src` — no match; control `git grep -c -E 'writeFileLocal' -- src` matches three files.
- `git grep -n -E '\.quote' -- src` — one hit, the renderer at `src/components/chat/tool-renderers/recall.tsx:111`; no comparison with slice text.
- `git grep -n -E 'readTimelineIndex|validIds|loadValidSliceIds' -- src/lib/evolution` — no match; control `git grep -c -E 'readTimelineIndex' -- src/app/api/evolution` matches.
- `git grep -n -E 'episodic/flush' -- src ':!src/app/api/episodic/flush'` — no match; control `git grep -c -E 'api/episodic/signal' -- src ':!src/app/api/episodic/signal'` matches `src/components/chat/chat-page.tsx`.
- `git grep -n -i -E 'getServerSession|next-auth|cookies\(\)' -- src` — no match; `git grep -n 'guardRequest(' -- src` lists five routes and the definition.
- `git grep -n -E 'headers\(\)' -- src` — no match; control `git grep -l '"use server"' -- src` lists five modules and one module note, none reading a request header.
- `git grep -n -i -E 'mutation[s]?[-_]?archive|archive\.(json|jsonl|md)' -- src` — two doc comments (`run-card-evolution.ts:135`, `previously-agent.ts:117`); no writer.
- `git grep -n -E 'retired' -- src/app/api/evolution src/app/api/chat/steps.ts` — counts and `console.log` lines only; no file write of a retired line.
- `git grep -n -i -E 'embedding|cosine' -- src` — a 3D-scene comment and a model-catalog filter; no embedding store.
- `git grep -n -i -E 'arxiv|bibtex|locomo|longmemeval' -- .` — no match.

## History

**2026-12-15** — [`4edc4f60f4586faf96851f16365d02ae054db507`](https://github.com/previously-lab/agent/commit/4edc4f60f4586faf96851f16365d02ae054db507) — first report, at `4edc4f6` (a Vercel build fix, dated 14 September 2026). Two marks, `trust_state` and `negative_eval`, with the limits in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, no build-time execution, nothing inside the cooldown, and `package.json` flagged as an unpinned surface beside `pnpm-lock.yaml`. Read with `git grep` and `sed`; nothing installed, built or run.
