---
title: "Cairn (dsh-memory)"
eyebrow: "A review gate on every memory verb, and a recall fence that ignores the project"
description: "Cairn, a DeepSeek Harness bundle: BM25 memories in three scopes, auto-extracted, with an opt-in human review queue; its per-step recall searches every project."
root: ../..
page_kind: system
source_name: "chenhw7/dsh-memory"
source_url: https://github.com/chenhw7/dsh-memory
archive_name: "chenhw7--dsh-memory"
revision: 98dbc41c7f524ecb8a565cbab2200ad236a4ea7b
revision_url: https://github.com/chenhw7/dsh-memory/commit/98dbc41c7f524ecb8a565cbab2200ad236a4ea7b
analyzed_at: 2026-12-08
licence: "MIT in LICENSE, agreeing with package.json; no rider. The Smiley Sans font under assets/fonts carries its own OFL notice"
size: "17,946 lines of TypeScript in 54 files under src, 5,284 of them the browser panel in src/client; the store is src/store/index.ts (1,624 lines), the tools src/tool/index.ts (1,268), extraction src/review/extract.ts (1,092); about 6,000 lines of evaluation harness under eval"
activity: "256 commits on main from 17 August to 25 November 2026: 213 under the author names chenhw7 and chenhw, 43 stats-file refreshes by github-actions[bot]; none between 10 September and 25 November; version 0.11.0"
tests: "54 Vitest spec files, about 1,020 cases by a grep count, run in CI on every push to main; one real-API judge suite skips without DEEPSEEK_API_KEY. An LLM-judged evaluation harness and its datasets are committed, with no run output under eval"
capabilities: "human_review, negative_eval"
capability_evidence:
  human_review: "confirm-mode proposal queue in front of every tool verb and every extraction write | src/review/index.ts:153, src/tool/index.ts:300, :303-326, :553-563, src/review/extract.ts:707-714, :1030-1041, src/store/index.ts:979-1061, :1129-1194, src/remote/index.ts:459-467, :620-665, cordis.patch.yml:66-69 | With confirmBeforeWrite on, memory_add, memory_replace, memory_remove, memory_forget, memory_pin, memory_unpin, identity_update, the review drain, both flushes and the curator write a MemorySuggestion row instead of an entry, and no recall path reads that table. The row is resolved only by suggestAdopt or suggestReject, @Remote methods the Memory panel calls, and the ten registered agent tools include no adopt or reject verb. Limits: off by default; on the opt-in sqlite backend adopt and reject are no-ops for entry proposals, so the queue fills and nothing drains (src/store/sqlite.ts:620-646, pinned by tests/suggestions.spec.ts:451-456); the opt-in consolidation sweep rewrites and supersedes entries directly whatever the setting (src/review/sweep.ts:270-310); the janitor and the entry cap delete without asking; any host the harness's trustedHosts setting admits reaches the adopt method once remoteWritesEnabled is true, as the shipped patch sets it | tests/tools-confirm-and-window.spec.ts:235-247, tests/suggestions.spec.ts:99-113"
  negative_eval: "superseded value kept out of BM25 search and the injection snapshot; another project's convention kept out of the project-notes section | tests/consolidate.spec.ts:376-393, tests/notes.spec.ts:363-389 | the search case asserts that the result for a query both entries match is exactly the newer fact; the snapshot and index cases assert the old fact absent beside the new one present; the notes case asserts a foreign project's convention absent beside the current project's convention and the user's habit present. All three run against populated fixtures, so none passes on an empty result. The notes case is about scope, the other two about a corrected value; none covers the per-step recall fence | tests/consolidate.spec.ts:376-393, tests/notes.spec.ts:363-389"
stack_storage: "files, sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed entry: content, optional summary, one of seven categories, scope global, project or user, a projectName for project scope, model-assessed importance, anchors, recall and hit counters, and a status of active or superseded. Separately, two whole-document identity files, SOUL and USER, with version history"
  storage: "The host's storage-domain KV medium, memory.json under DSH_HOME/storages, by default; an opt-in SQLite file memory.db with a one-time migration. Tables for entries, a 500-row audit ring, a 200-row proposal queue, meta, identity and identity history"
  retrieval: "Dependency-free BM25 over Latin words and CJK unigrams and bigrams, ranked by score, then pinned, importance and recency. A per-step fence appends up to five hits for the step's user text; a once-per-session digest lists counts and topic words per project; the model searches with optional scope, category and projectName filters"
  write: "Agent tools write directly, or as proposals in confirm mode. A projection accumulator collects remember requests, preferences, corrections and resolved failure streaks, and at ten signals, or one explicit remember, runs an LLM extraction inside the agent's pre-step; flushes run at compaction and session disposal; a curator rewrites long entries every 20 sessions"
  update_delete: "memory_replace and memory_remove by id; memory_forget batch-deletes by BM25 topic behind confirm true and a batch ceiling; LLM consolidation merges, updates or supersedes; the janitor deletes project entries inactive for 30 days and marks global and user entries stale; an entry cap evicts the least-used; a rejected proposal is deleted with no record"
  scoping: "Three scope values and a projectName taken from the session's cwd basename. The project-notes section filters project entries to that name; the per-step recall fence, the full-mode snapshot, the digest and consolidation do not; memory_search applies scope and projectName only when the model passes them"
  integration: "A DeepSeek Harness 0.2 profile bundle of eight Cordis rows: store, ten model tools, review, notes, identity, context injection, a remote service, and a browser Memory panel with Overview, Review, Manage and Audit tabs"
  background: "Extraction drains on the agent pre-step once the threshold is met, flushes at compaction and disposal, a curator every 20 sessions, an opt-in whole-store consolidation sweep, and a janitor on every session start"
  trust: "Write-time and load-time scanning for secrets, injection and exfiltration patterns; a superseded status hidden from search and injection; an opt-in human review queue for every write; no confidence or verification state on entries"
  strengths: "One review queue that covers removals, pins and identity rewrites as well as additions, drained only from the panel; a prompt prefix kept byte-stable by moving recalled data into step-tail messages; tests that pair every negative assertion with a positive one; design decisions recorded with rejected alternatives"
  risks: "The default per-step recall fence searches every project's entries; the project-notes section renders superseded conventions; consolidation pairs entries across projects without comparing projectName; the review gate is off by default, cannot drain on SQLite, and is skipped by the opt-in sweep; the audit is a 500-row ring that omits pins"
---

## 1. Executive Summary

Cairn is a long-term memory bundle for [DeepSeek
Harness](../deepseek-harness/), published as `@chenhw7/dsh-memory`. It stores
typed facts, preferences, conventions and pitfalls in three scopes, extracts
them from the conversation with the session's own model, and recalls them by
BM25. The notable part is an opt-in review gate that covers every verb: an
addition, an edit, a removal, a batch forget, a pin and an identity rewrite
all become proposals that only the browser panel can adopt. The weak part is
the scope: the per-step recall fence, on by default, searches every project's
entries, and only the project-notes section filters by project.

Cairn here is not [Cairn](../cairn/), oritera's penetration-testing search
engine. It is also a separate codebase from the other DeepSeek Harness memory
plugins in this atlas: its history starts with its own initial commit on
17 August 2026. Its archived design notes compare it against three other DSH
memory plugins, two of which supplied the review-queue design
(`docs/archive/memory-plugins-comparison-zh.md:4`).

The code is careful about its own failure modes. Fences are neutralised at
render time, recall stamps go through atomic read-modify-write, two processes
writing one medium are detected, and almost every decision sits beside a
dated Agent Note naming the alternative it rejected. What it does not do is
draw a project boundary on its main read path or keep any record of a
rejected value.

**Licence.** MIT, with the full text in `LICENSE` and `"license": "MIT"` in
`package.json` (`package.json:81`). The tree honours the grant: tests, the
evaluation harness, datasets and rubrics are all committed. The one component
under other terms is the Smiley Sans font in `assets/fonts`, which ships its
own OFL notice.

## 2. Mental Model

A memory is a row in `entries`: content, an optional summary, one of seven
categories, a scope and, for project scope, a `projectName`
(`src/types.ts:16-129`). Nothing about a row says whether it is believed. It
is active until consolidation marks it `superseded` with a pointer to its
replacement, a transition no surface reverses (`src/types.ts:101-115`). A
superseded row stays readable through `memory_get`, `memory_list` and the
panel and is dropped from search and the injection snapshot.

Rows arrive in two ways. The agent writes through its tools, and a background
pipeline extracts from the conversation. A projection accumulator collects
remember requests, stated preferences, corrections and failure streaks that a
success resolved. An LLM then turns them into `scope: content` lines under a
prompt of admission rules (`src/review/accumulator.ts:1-16`,
`src/review/extract.ts:40-63`). The rules exclude anything the repository
already records and procedures not verified by a tool run in the session. They
are prompt text, enforced by nothing but the model.

With `confirmBeforeWrite` on, neither route writes a row. Each lands in a
separate `suggestions` table as a proposal carrying an action (`add`,
`update`, `remove`, `pin` or `unpin`) and, for an edit, its target id
(`src/types.ts:266-342`). A proposal is not a memory: nothing injects or
searches it. A person adopts it, optionally edited, or rejects it in the
panel's Review tab. Adoption writes through the store with source `ui`;
rejection deletes the row and keeps nothing (`src/store/index.ts:1129-1194`).
A repeated proposal increments `hits` instead of queueing twice.

A row dies four ways. A person or the agent removes it. Consolidation
supersedes it. The janitor deletes a project entry not recalled, edited or hit
for 30 days, and marks a global or user entry `staleSince`, which hides it
from injection until a recall clears the stamp
(`src/store/index.ts:1431-1505`). And the entry cap, 500 by default, evicts
the least-recalled unpinned rows (`src/store/index.ts:1226-1246`). None of
the four leaves a value the next extraction is checked against.

```mermaid
%% caption: Every write passes one switch; with it on, nothing reaches entries until the panel adopts it. The read paths then disagree about the project boundary
flowchart TD
  subgraph W["Writers"]
    direction TB
    tool["Agent tools<br/>add, replace, remove,<br/>forget, pin, identity"] ~~~ ext["Extraction<br/>review drain, flushes,<br/>curator"]
  end
  W --> gate{"confirmBeforeWrite<br/>default false"}
  gate -->|"true"| queue["suggestions table<br/>read by no recall path"]
  queue --> panel["Panel Review tab<br/>suggestAdopt, suggestReject<br/>no agent tool"]
  panel -->|"reject"| gone["row deleted,<br/>nothing kept"]
  panel -->|"adopt, source ui<br/>no-op on sqlite"| entries
  gate -->|"false"| cons["Consolidation<br/>merge, update, supersede<br/>projectName not compared"]
  cons --> entries["entries<br/>active or superseded"]
  sweep["Opt-in sweep<br/>ignores the switch"] --> entries
  entries --> fence["Per-step fence<br/>BM25 over every project"]
  fence ~~~ notes
  entries --> notes["project-notes section<br/>cwd basename filter,<br/>no status filter"]
  notes ~~~ search
  entries --> search["memory_search<br/>scope and projectName<br/>only if the model asks"]
```

## 3. Architecture

Cairn is one npm package mounted as eight rows of a DeepSeek Harness profile
patch (`cordis.patch.yml:23-69`). `memory` opens the storage domain and
registers `ctx.memory`. `memory-tools` registers the ten model tools.
`memory-review` runs extraction, consolidation, the curator, the sweep and the
janitor. `memory-notes` renders conventions and pitfalls. `memory-identity`
seeds and reads SOUL and USER. `memory-autorecall` registers the prompt
sections and the step-tail messages. `memory-remote` exposes the store to the
browser panel, and `memory-root` exists so the host's client scanner finds the
panel.

The default store is the host's `dsh-storage-domain` KV medium, one
`memory.json` under `$DSH_HOME/storages`, with six tables
(`src/store/index.ts:186-200`). `storage: sqlite` moves everything into a
plugin-owned `memory.db` through `node:sqlite` in WAL mode, migrating once
(`src/store/sqlite.ts:1-23`). Both backends load the whole store into memory at
open and serve reads from it; the stated target scale is tens to hundreds of
entries. A cross-process owner stamp detects a second process writing the same
medium, without locking against it (`src/store/cross-process.ts:1-21`).

### Deployment and ergonomics

Nothing runs beside the harness: no vector service, no embedding model and no
second API key. Extraction, consolidation and curation call the session's own
provider and model unless two settings name another. Installation is
`dsh plugin add --profile web @chenhw7/dsh-memory` against a 0.2.x harness,
whose version range the package declares (`package.json:171-174`). The store
is a JSON file a person can read, and the README's uninstall path is to delete
it. Configuration lives on the bundle's settings page, five sections that
apply without a restart. Management lives in the Memory panel.

## 4. Essential Implementation Paths

**Tool write.** `memory_add` validates scope and content, scans the content,
then either calls `store.observeSuggestion` in confirm mode or `store.add`
(`src/tool/index.ts:529-566`). `memory_replace`, `memory_remove`,
`memory_forget`, `memory_pin`, `memory_unpin` and `identity_update` follow the
same branch, the lifecycle verbs through `queueLifecycleProposal`
(`src/tool/index.ts:303-326`). The store re-scans on every write and appends
an audit row (`src/store/index.ts:701-732`).

**Extraction.** `applyAccumulator` folds session events into candidates. On
`agent/pre-step`, `maybeRunReview` drains once the unprocessed count reaches
`reviewCandidateThreshold` (default 10) or one explicit remember request
arrives, and the step awaits it (`src/review/index.ts:141`, `:382-393`).
`runReviewExtraction` sends the whole store as a snapshot plus the
candidates, with pitfall streaks on their own prompt
(`src/review/extract.ts:884-925`). `storeMemories` strips tags and
model-written date prefixes, scans, and either queues everything in confirm
mode or runs two-tier consolidation (`src/review/extract.ts:697-760`).

**Consolidation.** `selectConsolidationCandidates` pairs each new line with
stored entries by IDF-weighted overlap above 0.2 or a shared rare anchor, at
most 20 pairs per call (`src/review/consolidate.ts:128-178`). One LLM call
returns `merge`, `update`, `conflict` or `new` per pair, and
`applyConsolidation` updates, supersedes or adds; a failed call fails closed
to plain adds (`src/review/consolidate.ts:373-470`).

**Recall.** `store.search` filters by status, and by scope, category and
projectName when given, then ranks by BM25 with corpus statistics over every
entry (`src/store/index.ts:797-876`). The step-tail injection runs it with
only a query and a limit (`src/context/index.ts:500-512`). `memory_search`
passes what the model supplied and, on a zero-hit query, falls back to the
newest entries under the same filters (`src/tool/index.ts:406-447`).

**Injection.** At `session/created` the context plugin freezes the notes
snapshot, the identity snapshot and the memory content and index, and
re-freezes only after compaction (`src/context/index.ts:360-428`). The default
`digest` mode puts guidance only in the system prompt and appends a one-time
inventory and the per-step fence as one user-role message after the step's
messages (`src/context/index.ts:473-545`).

**Review queue.** `observeSuggestion` matches a new proposal to an existing row
by target and action, or by content similarity in the same scope, and bumps
`hits` (`src/store/index.ts:979-1061`). `MemoryRemoteService.suggestAdopt` and
`suggestReject` refuse unless `remoteWritesEnabled` is true
(`src/remote/index.ts:620-665`); the shipped patch sets it true
(`cordis.patch.yml:66-69`). The panel calls them from
`src/client/memory-section-store.ts:593`, `:613`.

**Background.** The janitor runs on every `session/created`
(`src/review/index.ts:432-441`); the curator every 20 session creations,
selecting the five longest entries over 400 characters
(`src/review/index.ts:447-469`); the sweep, when enabled, at startup and every
20 sessions behind a one-hour cooldown (`src/review/index.ts:472-500`).

## 5. Memory Data Model

`MemoryEntry` carries `id`, `scope`, `category`, `content`, `summary`,
`projectName`, `createdAt`, `updatedAt`, `pinned`, `lastRecalledAt`,
`staleSince`, `accessCount`, `importance`, `anchors`, `status`,
`supersededBy`, `hitCount` and `lastHitAt` (`src/types.ts:44-129`). Two
timestamps record when the row was written and edited; nothing records when a
fact held. `staleSince` and `status` are independent: stale is a decay stamp a
recall clears, superseded is terminal.

The project key is the basename of the session's cwd. Two checkouts that share
a directory name share project memory, and a session opened in a
subdirectory is a different project. The basename is computed twice with
different separators. The context and notes plugins split on `/` and `\`
(`src/context/index.ts:353-358`, `src/notes/index.ts:103-106`); extraction
splits on `/` alone (`src/review/extract.ts:1058-1062`). On a Windows cwd the
extractor stores the full path as `projectName`, which the notes filter, keyed
on the basename, never matches. The model can also override the inference
with a `[project: name]` tag, which wins (`src/review/extract.ts:640-645`).

`AuditEntry` records `op` (`add`, `update`, `remove`, `readRaw`), the entry
id, scope, category, source, session id, a monotonic `seq` and a 100-character
preview of the content after the change (`src/types.ts:231-257`). It holds no
before-image. Identity documents have their own `identity_history` table, one
full snapshot per version, trimmed to the newest 20 per document.

## 6. Retrieval Mechanics

Retrieval is lexical only. `tokenizeForSearch` yields Latin word tokens and CJK
unigrams and bigrams; `Bm25Index` scores against document frequencies taken
over every entry, so a small filtered pool cannot inflate a common term
(`src/store/index.ts:808-831`). Ties break on pinned, then importance, then
`updatedAt`. Summaries are indexed with content.

The per-step fence is the default recall path and the one the model sees
without asking. It joins the step's user text, skips anything under 12
characters, runs `memory.search({ query, limit: 5, recordRecall: false })`,
drops stale and superseded hits and caps the block at 1,200 characters
(`src/context/index.ts:500-523`). The search carries no scope and no project,
so a project entry recorded in one repository is recalled in another whenever
the user's words overlap. The fence stamps `lastRecalledAt` on what it shows,
which also keeps a foreign project's entry from decaying.

The other surfaces disagree with the fence and with each other:

- **The project-notes section** renders conventions and pitfalls. Project
  entries must match the cwd basename (`src/notes/scope.ts:41-52`), and stale
  entries are skipped, but nothing checks `status`
  (`src/notes/index.ts:124-150`). A superseded convention renders with its
  `[superseded → id]` suffix in the system prompt, while the snapshot, index,
  digest and fence all drop it.
- **The `full` and `index` snapshots** list each scope with `memory.list(scope)`
  and no project, so every project's entries compete for one budget
  (`src/context/index.ts:202-230`, `:263-280`).
- **The digest** groups counts and topic words per project for every project
  in the store (`src/context/policy.ts:418-440`).
- **`memory_search` and `memory_list`** filter by scope and project only when
  the model passes them, and the zero-hit fallback reads `store.list`, which
  returns superseded and stale rows.

The default token cost is small and stable. In `digest` mode the system prompt
carries guidance only, the inventory is capped at 800 characters and sent
once, and the fence rides a user-role message after the step, so the provider's
cached prefix is not invalidated. The golden-set test asserts floors of 0.85
success@5 and 0.75 MRR over 35 entries and 35 queries
(`tests/recall-golden.spec.ts:86-91`); the README's 100% and 0.902 are the
measured values above those floors.

## 7. Write Mechanics

The review drain runs inside `agent/pre-step` and is awaited, so the step that
crosses the threshold waits for one or two extraction calls and at most one
consolidation call (`src/review/index.ts:382-393`). Below the threshold
nothing runs. A preference or correction therefore waits for nine more signals
or the next compaction; an explicit remember request drains at once. The
default budget is 20 LLM calls per session, shared by drains, flushes and the
curator.

Entries written mid-session are invisible to the frozen system-prompt sections
until compaction or the next session, and visible to the fence on the next
step. The curator rewrites at most five long entries every 20 sessions. The
opt-in sweep re-reads the 20 most-used entries per pass, so neither scales
with the whole store.

Two places cross the project line on the write side.
`selectConsolidationCandidates` compares scope but never `projectName`, and the
consolidation prompt does not show it (`src/review/consolidate.ts:128-178`). A
new project line from one repository can therefore be merged into, or
supersede, the same-scope entry of another. The confirm-mode duplicate finder
is likewise scope-only, so a proposal can arrive as an edit against another
project's entry (`src/review/dedup.ts:59-84`).

Every write path scans for secrets, injection and exfiltration patterns before
storing, and every prompt-facing render redacts what fails a scan at load time
(`src/scanner.ts:124-171`). That is the defence against an injected false
memory; there is no provenance beyond the audit `source`.

## 8. Agent Integration

The model holds ten tools: `memory_search`, `memory_add`, `memory_replace`,
`memory_remove`, `memory_forget`, `memory_list`, `memory_get`, `memory_pin`,
`memory_unpin` and, when the identity layer is enabled, `identity_update`
(`src/tool/index.ts:341-1188`). The injected guidance tells it to write in
the same turn when the user asks it to remember something. `memory_forget`
requires `confirm: true` and refuses a batch above half the search ceiling,
which guards against a slip and not against a decision.

None of the ten reads or resolves the proposal queue. Adoption is reachable only
through `memory-remote`, which the browser panel calls over the host's `/api`
channel. Its transport fence admits loopback and the hosts named in the
harness's `trustedHosts`, and every write method then checks one composition
flag (`src/remote/index.ts:1-28`, `:459-467`). A shell tool, where the host
grants one, reaches loopback like any admitted host. That is the general case
of an agent with a shell, not a verb on the memory surface.

The identity layer, off by default, injects SOUL and USER as two prompt
sections and lets the agent replace either whole through `identity_update`.
The panel's Identity view shows history and offers a revert; it has no editor.

## 9. Reliability, Safety, and Trust

**`human_review` — earned, opt-in.** With `confirmBeforeWrite` on, every
tool verb and every extraction route writes a proposal rather than an entry
(`src/tool/index.ts:300`, `src/review/extract.ts:707-714`, `:1030-1041`). No
recall path reads the queue. The resolver is two `@Remote` methods the panel
calls, absent from the agent's tools, and a proposal changes state only when
one of them runs. The queue is also one a person drains: the Review tab lists
rows by hits, shows what adoption does, and allows an edit before adopting.
Four limits go with the mark:

- `confirmBeforeWrite` defaults to `false` (`src/review/index.ts:153`).
- On the SQLite backend, adopt and reject are no-ops for entry proposals and
  only identity proposals drain; a test pins the gap
  (`src/store/sqlite.ts:620-646`, `tests/suggestions.spec.ts:451-456`). With
  both options on, extraction fills a queue nothing empties, and nothing is
  remembered.
- The sweep, when `sweepEnabled` is on, calls `memory.update` and
  `memory.supersedeEntry` with LLM-written content and reads no confirm
  setting (`src/review/sweep.ts:270-310`).
- The janitor and the entry cap delete without a proposal.

**`scope_enforced` — withheld.** A stored key is applied as a filter on one
read path, the project-notes section. The default recall path, the per-step
fence, passes no scope and no project, and on the model's own search both are
optional arguments. The mark needs the predicate on the read path that
carries recall, and here that path cannot express it.
[dsh-ai-memory](../dsh-ai-memory/), another DeepSeek Harness plugin, binds the
project when the session opens and keeps it out of every tool schema, which is
the shape this fence lacks.

**`negative_eval` — earned.** `tests/consolidate.spec.ts:376-393` seeds an
old and a new fact for the same project, supersedes the old one, and asserts
that search returns exactly the new fact and that both injection renders omit
the old one while containing the new. `tests/notes.spec.ts:363-389` asserts a
foreign project's convention is absent from the notes snapshot beside the
current project's convention and the user's habit. No case covers the fence or
the notes section's treatment of superseded rows, which is where the two
defects above sit.

**`audit_log` — withheld.** An `audit` table records add, update, remove and
raw reads with source and session, and the panel's Audit tab filters it. It is
a ring: past 500 rows `trimAudit` deletes the oldest on every append
(`src/store/index.ts:1592-1603`, `src/store/limits.ts:14`). Appends are
best-effort and swallowed on failure, pin and unpin write no row
(`src/store/index.ts:1248-1262`), and a rejected proposal leaves no trace. It
answers what happened lately, not why a memory reads as it does.

**`trust_state` — withheld.** `status` holds `active` or `superseded`, set
only by consolidation and the sweep. It records replacement, not doubt, and an
entry has no candidate or unverified value. The proposal queue is a separate
table, not a state of a memory.

**`tombstone` and `bitemporal` — withheld.** Rejecting a proposal or removing
an entry deletes the row; the next extraction can propose the same value
again, and the extraction prompt sees only current entries. No field records
when a fact held.

The comparison inside the DeepSeek Harness plugins is with
[dsh-mneme](../dsh-mneme/), whose conflict-freezing queue parks a pair while
both memories keep reaching recall, so nothing waits behind it. Cairn's queue
is the other shape: a proposal is invisible until a person adopts it.

Other properties. `memoryRemote` reads are open to any admitted host, and the
README says so. The cross-process guard detects and reports a second writer
but cannot stop the medium's last-writer-wins republish. Hit counting is off by
default and never deletes.

## 10. Tests, Evals, and Benchmarks

I ran nothing. The suite is 54 Vitest spec files; a grep for `it(` and
`test(` calls finds about 1,020 cases. CI runs `npm ci`, the build and
`npm test` on every push to `main` in this repository
(`.github/workflows/ci.yml`). `judge-real-api.spec.ts` skips without a
DeepSeek key.

The negative assertions are written in the shape the atlas looks for: each
excludes something from a populated result and asserts a sibling present, so
an empty result fails. Confirm mode is covered at the tool boundary
(`tests/tools-confirm-and-window.spec.ts:234-395`), including that writes stay
direct with the setting off, and adoption is covered in the store
(`tests/suggestions.spec.ts:99-170`). No test exercises the per-step fence
with two projects.

`eval/` is a harness that boots a real DeepSeek Harness profile against mock
or real models, plants facts across 42 scripted scenarios in four datasets,
and scores storage and recall with an LLM judge under versioned rubrics. Nine
`negative` questions ask the model to say it does not know; the mechanical
scorer returns `null` for them and the judge grades the answer
(`eval/mechanical.ts:246-258`). They test hallucination, not retrieval, and no
run output is committed under `eval/`. Results appear only in archived Chinese
evaluation write-ups under `docs/archive`. No paper is cited.

## 11. For Your Own Build

### Steal

- **Put the lifecycle verbs in the review queue, not only additions.** A
  removal, a batch forget and a pin are proposals with an action, deduplicated
  by target and action so an edit and a removal of one entry stay distinct.
- **Keep the approve verb off the model's surface entirely,** and have adoption
  write through the same contract with a distinct source, so the audit shows a
  person's decision.
- **Move recalled data out of the system prompt.** A frozen guidance prefix plus
  a step-tail message keeps the provider's cache warm.
- **Pair every must-not assertion with a must-contain on the same fixture.**
- **Build IDF over the whole corpus, not the filtered pool,** so a three-row
  candidate set cannot promote a function word.

### Avoid

- **A recall path that skips the scope predicate the other paths apply.** Bind
  the project once at session start and pass it into every read.
- **Pairing entries for consolidation on scope alone.** If the key has two
  parts, both belong in the candidate selector and in the prompt.
- **Computing a scope key twice.** One function, imported by the writer and
  every reader.
- **A status filter written into each surface separately.** The notes renderer
  is the one that forgot it; a shared visibility predicate would not.
- **A safety switch with a background pass that does not read it.**

### Fit

Cairn suits one developer on DeepSeek Harness who works mostly in one
repository and wants memory that learns from conversation without another
service. Turn on confirm mode, stay on the default backend and leave the sweep
off, and it is a reviewed store with an unusually complete gate. Someone
working across several repositories should expect one project's conventions to
appear in another's recall fence, and should not rely on the project scope for
anything confidential. Anyone needing a defensible record should look
elsewhere: the audit is a recent-activity ring, and a rejected fact can come
back.

## 12. Open Questions

- Is the per-step fence meant to search across projects? The notes section's
  filter suggests not, and the design notes do not say.
- Will the SQLite backend gain entry adoption, or should confirm mode refuse to
  start on it?
- Should the sweep read `confirmBeforeWrite` and queue its verdicts?
- Should `inferProjectName` share the context plugin's separator handling?

## Appendix: File Index

- **Storage and schema:** `src/types.ts`, `src/store/index.ts`
  (`DomainMemoryStore`, `memoryDomainSpec`), `src/store/sqlite.ts`
  (`SqliteMemoryStore`), `src/store/limits.ts`, `src/store/cross-process.ts`,
  `src/store/bm25.ts`.
- **Write path:** `src/tool/index.ts`, `src/review/accumulator.ts`,
  `src/review/extract.ts`, `src/review/consolidate.ts`, `src/review/dedup.ts`,
  `src/review/sweep.ts`, `src/review/index.ts`, `src/scanner.ts`.
- **Retrieval and injection:** `src/context/index.ts`, `src/context/policy.ts`,
  `src/notes/scope.ts`, `src/notes/index.ts`, `src/notes/render.ts`.
- **Review and management:** `src/remote/index.ts`,
  `src/client/memory-section-store.ts`, `cordis.patch.yml`.
- **Identity:** `src/identity/index.ts`, `src/identity/seeds.ts`.
- **Tests and evals:** `tests/consolidate.spec.ts`, `tests/notes.spec.ts`,
  `tests/suggestions.spec.ts`, `tests/tools-confirm-and-window.spec.ts`,
  `tests/recall-golden.spec.ts`, `eval/`.

### Recorded searches

Run from the root of the checkout at the pinned revision. Each pattern was
first checked against a term it should match.

- `git grep -n -E 'confirmBeforeWrite|observeSuggestion|confirmMode' -- src ':!src/client'` — the tool branches, the extraction and curator branches and the review settings; `src/review/sweep.ts` does not appear.
- `git grep -n -E '(memory|store)\??\.(add|update|remove|supersedeEntry|updateIdentity|pin|unpin)\(' -- src ':!src/store' ':!src/client'` — every writer outside the store. Apart from the remote service and the identity seed, each is reached only on the false arm of a confirm-mode check, except the sweep's `update` and `supersedeEntry` at `src/review/sweep.ts:290`, `:297`.
- `git grep -n -E "name: '" -- src/tool/index.ts` — ten tools; no adopt, approve, reject or suggestion verb.
- `git grep -n -E 'suggestAdopt|suggestReject' -- src` — the remote service, the client and its generated type declaration only.
- `git grep -n -E 'status' -- src/notes` — no match; control `git grep -n -E 'staleSince' -- src/notes` matches.
- `git grep -n 'projectName' -- src/review/consolidate.ts` — lines 327, 524 and 533, all on the add path; none in candidate selection or the prompt.
- `git grep -n -E 'memory\.search\(' -- src/context/index.ts` — one call, at line 506, with `query`, `limit` and `recordRecall` only.
- `git grep -n -i -E 'tombstone|blocklist|denylist|validFrom|valid_from|validTo|asOf' -- src` — no match; control `git grep -c -i 'superseded' -- src` matches.
- `git grep -n -E 'appendAudit' -- src/store/index.ts` — calls in add, update, remove, archive, unarchive, supersede, janitor, eviction and raw read; none in `pin` or `unpin`.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org' -- . ':!package-lock.json'` — no match.
- `git ls-files eval | grep -v -E '\.ts$|\.md$|workspace-templates'` — datasets and profile templates only; no result files.

## History

**2026-12-08** — [`98dbc41c7f524ecb8a565cbab2200ad236a4ea7b`](https://github.com/chenhw7/dsh-memory/commit/98dbc41c7f524ecb8a565cbab2200ad236a4ea7b) — first report, at the 0.11.0 release commit dated 25 November 2026. Two marks: `human_review` on the opt-in confirm queue, with its default and its limits stated, and `negative_eval`; `scope_enforced` withheld because the default recall fence carries no project ([section 9](#9-reliability-safety-and-trust)). Screened before reading from a full clone: npm `prepare` (an echo) and `prepublishOnly` (build and test) as lifecycle scripts, a `link:` dependency in `eval/harness/profile-template/package.json`, and floating ranges with a lockfile. Nothing was inside the cooldown, and an `AGENTS.md` addressed to agents was read as data. Read with `git grep` and `sed`; nothing installed, built or run.
