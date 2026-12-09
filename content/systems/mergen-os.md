---
title: "Mergen OS"
eyebrow: "A local-first Windows assistant whose memory passes one write gate and waits in quarantine for a person"
description: "A local-first Windows assistant whose agent memory passes one rule-based write gate, keeps contradicted claims on record unserved, and quarantines suspect imports for a person."
root: ../..
page_kind: system
source_name: "lupusmagnum1/mergen-os"
source_url: https://github.com/lupusmagnum1/mergen-os
archive_name: "lupusmagnum1--mergen-os"
revision: 26ec7e1b7e1228c57379522fff580d4c5f08472f
revision_url: https://github.com/lupusmagnum1/mergen-os/commit/26ec7e1b7e1228c57379522fff580d4c5f08472f
analyzed_at: 2026-12-10
licence: "AGPL-3.0-only per NOTICE and package.json, LICENSE the stock text with no added terms; dual-licensed with a commercial licence, contributions under a CLA; no rider"
size: "125,532 lines of JavaScript (114,281) and Python (11,251); the memory is services/core/contextual-mind (664 lines in 13 modules) and services/core/unified-memory.js (711)"
activity: "4 commits on main, 2 and 3 December 2026: one import of the whole tree tagged v3.0.0, then CI, a rename of CLAUDE.md to DEVELOPMENT.md, and docs; the history says nothing about how long the code took"
tests: "411 *.test.js files under tests/, run by node --test in CI; memory cases in d2-contextual-mind, contextual-mind-units, d8-privacy-productization, memory-maintenance and faz2-unified-memory-i18n; none run here"
capabilities: "trust_state, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "Contextual Mind store, context_memories.status | services/core/contextual-mind/context-gateway.js:19-27, sqlite-context-store.js:32-38, memory-retriever.js:47-51 | ContextGateway.write inserts a non-user write whose key contradicts a user-confirmed row as status 'stale' and keeps it; supersession, merge and retention move rows to superseded or stale and forget to deleted_tombstone; retrieve and the assembler select statuses ['active'] only, so a stale or superseded row is on record and never served. Limits: user_confirmed, the other epistemic field, ranks rather than filters, and confirm on a stale row leaves it stale | tests/d2-contextual-mind.test.js:44-54"
  scope_enforced: "Contextual Mind store, context_memories.workspace | services/core/contextual-mind/sqlite-context-store.js:32-38, index.js:15-17, app.js:241 | SqliteStore.memories puts workspace=? first in every WHERE, and every Contextual Mind read goes through it; the workspace is the namespace active at boot (personal, demo or customer-<name>), and the legacy memories table joins only the personal workspace. Limit: the key is per process, switched by restarting | tests/d8-privacy-productization.test.js:31-38"
  audit_log: "Contextual Mind store, context_events and context_corrections | services/core/contextual-mind/sqlite-context-store.js:11, :43, :57, context-gateway.js:27-36, index.js:46-66, memory-maintenance.js:30-42 | every write, supersession, confirm, forget, purge, retention stale, decay stale, merge and quarantine hold, release and reject inserts a context_events row, and confirm, correct, forget and purge also insert a context_corrections row; nothing in the tree updates or deletes either table. Limit: events carry ids and labels, not before and after content | tests/d2-contextual-mind.test.js:56-63"
  human_review: "Contextual Mind quarantine and the correction tool | services/core/contextual-mind/memory-quarantine.js:9-27, services/hud/routes-mind.js:26-27, services/core/tools.js:728-729, services/core/standing-approvals.js:34 | suspicious items from the agent-memory importer wait in context_quarantine as held until the user releases or rejects them through a local-only HUD route; no agent tool releases. context_correct is risk 'write', so the agent's call waits in the approvals queue, and EXACT_BOUND keeps it out of standing approval; approvals are decided from the HUD, Telegram, Slack, voice or the mobile app, and no tool decides one. Limit: memory_save writes active rows with no review outside a turn that read untrusted content | tests/d2-contextual-mind.test.js:32-42"
  negative_eval: "Contextual Mind retrieve and assemble | tests/d2-contextual-mind.test.js:60, tests/d8-privacy-productization.test.js:35-37, tests/contextual-mind-units.test.js:83-86 | recall must return the corrected project row and not the superseded one; personal recall must contain mavi and not the demo workspace's kirmizi, and the reverse; cloud assembly must select the confirmed item and not the sensitive, secret or low-confidence ones, each in a populated result | tests/d2-contextual-mind.test.js:60"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A context_memories row: one statement with type (working, episodic, semantic, procedural, project, connector), status, optional key, sensitivity class, source kind, confidence and a user_confirmed flag. Beside it a derived unified_memory row per meeting file, CRM account or activity, goal, schedule, chat day or memory"
  storage: "One local SQLite file via node:sqlite: context_* tables for memory, events, corrections, quarantine, trust and retrieval log; unified_memory with an FTS5 table and a 128-dimension sqlite-vec table; meeting transcripts as Markdown under vault/meetings"
  retrieval: "Contextual Mind: token overlap with Turkish prefix matching and synonym groups, plus confidence, confirmation and recency, over active rows of the workspace. Unified index: FTS5 BM25 and sqlite-vec k-NN over feature-hashed vectors, fused by reciprocal rank with a small recency term"
  write: "memory_save from the model as source 'model'; a rule extractor saving only messages with an explicit remember phrase as 'user'; local HUD routes, the agent-memory importer and a receipt anti-rule writer; all through ContextGateway.write"
  update_delete: "Same key: the new row supersedes the old, unless the old is user-confirmed and the new is not, when the new is stored stale. correct supersedes through an approval; forget sets deleted_tombstone; purge overwrites the content after two approved steps, of which only the first is ever queued"
  scoping: "workspace column on every row, filtered on every Contextual Mind read; one workspace per process; a namespace with cloud_allowed off is withheld from cloud assembly"
  integration: "Built into the Mergen agent: assembled memory and up to four unified hits at the end of the system prompt each turn; memory_save, memory_search, memory_forget, context_forget, context_correct and context_debug tools; a /hafiza chat command; a Mind page in the HUD"
  background: "A maintenance pass every 24 hours from a six-hour timer: retention to stale, Jaccard 0.85 merge to superseded, 120-day decay of unconfirmed model and tool rows, legacy dedup; the unified index resyncs at most every three minutes on search"
  trust: "Source-kind base confidence nudged by confirmations and corrections; a user-confirmed key beats a model write; external source kinds go to quarantine and suspect imports wait there for the user; secrets are refused at the gate"
  strengths: "One write gate with a stated order of checks; a contradicted model claim kept on record and unserved; a quarantine only the local HUD drains; corrections behind a per-call approval; every mutation an event; retrieval metadata logged per turn; must-not cases on supersession, workspace and cloud exclusion"
  risks: "Model writes land active with no review unless the turn read untrusted content; forget, merge and decay key on rows, so a forgotten value re-enters on the next remember; valid_from is the insert time; purge's second step has no producer; provenance tables have no writer"
---

## 1. Executive Summary

Mergen OS is a local-first Windows "personal and B2B AI operating system":
a Node.js HUD, a desktop companion, a meeting companion, CRM and studio
tools, one agent loop, and an approval queue for side effects. Its agent
memory is Contextual Mind, a SQLite subsystem whose every write passes
one gate. The gate refuses secrets and sends external sources to a
quarantine. It also stores a model claim that contradicts a user-confirmed
one as `stale`, kept and never served. The weakness is the other direction:
forgetting, merging and decay act on rows, so a forgotten value is stored
afresh the next time the user says it, and nothing records that it was
rejected.

The README's headline, "SQLite FTS5 + `sqlite-vec` unified memory", is a
second store. `unified-memory.js` copies active memories, meeting
transcripts, CRM rows, goals and daily chat excerpts into one hybrid index,
and the agent appends up to four of its hits to every prompt. Its vector
arm is not a learned embedding: `embedText` hashes words, prefixes,
trigrams and synonym-group ids into 128 dimensions
(`services/core/unified-memory.js:66-111`).

**Licence.** The contributor agreement takes more than the AGPL gives back.
Section 2 grants the maintainer an irrevocable licence to sublicense a
contribution *"under any license terms, including the AGPL-3.0 and
commercial licenses"*, so contributed code ships in the commercial edition.
Section 4's promise in return is availability under *"an OSI-approved open
source license (currently AGPL-3.0)"*, and the parenthesis leaves the
choice of licence to the maintainer (`CLA.md:19-37`). NOTICE carries the
dual licence, and `package.json` agrees on `AGPL-3.0-only`.

## 2. Mental Model

A memory is a short statement in `context_memories` with a type, a source
kind and a status. Source kind decides how far it is believed: a
`user_confirmed` row starts at confidence 1.0, `user` at 0.85, `tool` at
0.7, `model` at 0.5 and `external` at 0.3. Confirmations and corrections
per source kind nudge that by up to 0.15
(`services/core/contextual-mind/memory-policy.js:36`,
`memory-trust.js:6-10`).

Status is what decides whether it is served. There are four live values.
`active` is served. `superseded` means a later row with the same key, a
correction or a near-duplicate replaced it. `stale` means retention
expired, decay found it unused, or it lost a conflict at birth.
`deleted_tombstone` means the user said forget. A fifth, `quarantined`, is
declared in `memory-policy.js:3` and written by nothing; held external
content lives in its own table instead.

The conflict rule is the epistemic core. When a write carries a key whose
active row is user-confirmed, and the new write is neither confirmed nor
from the user, the new row is inserted as `stale` with the note that the
user's confirmed value outranks a model inference
(`context-gateway.js:19-23`). The claim is on record and withheld. Any
other contradiction on the same key supersedes the old row, setting
`superseded_by` and `valid_to` (`:27`). Nothing moves a row back to
`active`.

Model writes are trusted by default. `memory_save` writes as `model`,
lands `active` at 0.5, and clears the assembler's 0.25 floor
(`services/core/tools.js:80-88`, `context-assembler.js:16`). The person's
part is confirming, correcting, forgetting and releasing quarantined
imports, all from the HUD or through approvals.

```mermaid
%% caption: Every Contextual Mind write passes one gateway; a contradicted model claim is born stale, external text waits in quarantine for the HUD, corrections wait in the approval queue, and only active rows of the workspace are assembled into the prompt
flowchart TD
  subgraph writers ["Writers"]
    direction TB
    w1["memory_save tool<br/>source: model"]
    w2["observe: rule extractor<br/>explicit remember = user"]
    w3["HUD, importer,<br/>anti-rule writer"]
    w1 ~~~ w2 ~~~ w3
  end
  writers --> gw{"ContextGateway.write<br/>policy, secret scan,<br/>sensitivity class"}
  gw -->|"external kind"| q["context_quarantine<br/>held"]
  q -->|"local HUD release"| act
  gw -->|"key held by a<br/>confirmed row"| stale["stale:<br/>on record, unserved"]
  gw -->|"otherwise"| act["active"]
  act -->|"same key rewritten,<br/>merge, correct"| sup["superseded"]
  act -->|"retention, decay"| stale
  act -->|"forget"| tomb["deleted_tombstone"]
  tomb --> purge["purge step 1 approved;<br/>step 2 never queued"]
  cor["context_correct call"] --> ap["approvals: pending<br/>person decides"]
  ap -->|"approved"| act
  act --> asm["assemble: workspace,<br/>no secret, no sensitive<br/>for cloud, 1,800 chars"]
  asm --> prompt["End of system prompt"]
  act -.->|"sync every 3 min"| um["unified_memory<br/>FTS5 + vec0"]
  um -->|"up to 4 hits"| prompt
```

## 3. Architecture

Everything runs in one Node.js 22.5+ process launched from `app.js`, with
SQLite through the built-in `node:sqlite` and the optional `sqlite-vec`
extension loaded at open and then locked (`services/core/db.js:16-32`).
`app.js:241` constructs one `ContextualMind` per process with the workspace
active at boot. A six-hour timer runs maintenance when 24 hours have passed
since the last pass (`app.js:384`, `memory-maintenance.js:60`).

Contextual Mind is thirteen modules: a store (`SqliteStore`, with an
in-memory twin for test mode), the gateway, policy, redaction, quarantine,
trust, a retriever, an assembler, a rule extractor, maintenance, and two
adapters for Graphiti and mem0 that are interfaces only and fail closed
(`services/core/contextual-mind/README.md:17`). Its schema adds twelve
`context_*` tables beside the older `memories` table, which it reads as
legacy candidates and never writes (`sqlite-context-store.js:3-22`, `:42`).

The unified index is a separate module the agent, the desktop companion
and the business "Ask Mergen" route each call
(`services/core/unified-memory.js:1-4`). It rebuilds from its sources on a
search at most every three minutes (`:14`, `:505-510`). Meeting transcripts
reach it as Markdown files the meeting companion writes at the end of a
session (`services/operator/meeting-companion.js:493-529`).

### Deployment and ergonomics

Nothing beyond the desktop process has to run. Storing a memory needs no
model and no key: extraction is regular expressions, and the unified
index's vectors are computed in code. A cloud or local LLM is needed only
to answer. Install is a Windows script (`install.ps1`) and `npm`. The store
is one SQLite file under `data/`, readable with any SQLite client. A
forgotten row keeps its text until purge, and a merge or supersession
keeps both rows.

## 4. Essential Implementation Paths

- **Capture.** The agent's `memory_save` calls `mind.remember` with
  `sourceKind: 'model'` (`services/core/tools.js:80-88`). On each chat turn
  `mind.observe(text, { save: true })` runs the rule extractor and saves
  only candidates from a message carrying an explicit remember phrase,
  as source `user` (`services/core/agent.js:679`,
  `contextual-mind/index.js:31-34`, `memory-extractor.js:3-15`). The local
  HUD writes a typed memory as user-confirmed
  (`services/hud/routes-mind.js:18`), and has document-ingest routes
  (`services/hud/routes-operator.js:381`, `:415`). The agent-memory importer
  reads the user's Claude Code, Codex and other assistants' memory files
  and writes clean items as `legacy` (`services/skills/agent-import.js:79-84`,
  `:120-123`).
- **Gate.** `ContextGateway.write` checks type and source kind, routes the
  external kinds to quarantine, refuses on any secret finding with a
  security finding and an event, classifies sensitivity, resolves a key
  conflict, inserts, links a source if one is passed, and writes
  `memory:write` (`contextual-mind/context-gateway.js:10-32`).
- **Retrieval.** `retrieve` scores active rows of the workspace by query
  token overlap, with prefix matching for Turkish suffixes, a synonym
  fallback at weight 0.55, and terms for confidence, confirmation and age
  (`memory-retriever.js:31-57`). `asOf` switches to rows whose
  `valid_from`..`valid_to` covers the instant (`:49-50`).
- **Assembly.** `assemble` puts every active confirmed semantic or
  procedural row first with score 9, then candidates. It skips secret rows,
  sensitive rows when the model is a cloud one, and unconfirmed rows under
  0.25, and stops at 1,800 characters. Each call is logged to
  `context_retrieval_log` (`context-assembler.js:7-33`). The agent then
  appends `Birlesik Hafiza:` with up to four unified hits in 650 characters
  (`services/core/agent.js:680-687`).
- **Correction and deletion.** `confirm`, `correct`, `forget`, `purgeStep1`
  and `purgeStep2` are in `contextual-mind/index.js:42-57`. The agent holds
  `memory_forget`, `context_forget` and `context_correct`
  (`services/core/tools.js:126-152`, `:726-729`); the purge tools are
  `internalOnly`, which keeps them off the model's tool list
  (`:732-733`, `services/core/agent.js:236`).
- **Background.** `Maint.run`: retention, merge, decay, legacy dedup, then a
  `memory:maintenance` event (`memory-maintenance.js:63-72`).
- **Tests.** `tests/d2-contextual-mind.test.js`,
  `tests/contextual-mind-units.test.js`,
  `tests/d8-privacy-productization.test.js`,
  `tests/memory-maintenance.test.js`,
  `tests/faz2-unified-memory-i18n.test.js`.

## 5. Memory Data Model

```text
context_memories   id, workspace, type, status, key, content, sensitivity,
                   source_kind, source_ref, confidence, user_confirmed,
                   supersedes, superseded_by, valid_from, valid_to, tags,
                   created, updated, last_used, use_count
context_events     memory_id, workspace, event, detail, ts
context_corrections memory_id, kind, detail, status, ts
context_quarantine workspace, source_kind, source_ref, content, verdict,
                   signals, status (held|released|rejected), released_memory_id
context_trust      source_kind, confirmations, corrections
context_retrieval_log  query_hash, selected, excluded, truncation_reason, ...
unified_memory     source_type, source_key, title, content, tags,
                   company_id, sensitivity, content_hash, source_ts
```

Sensitivity is one of `internal`, `public`, `sensitive` or `secret`.
`classify` marks `sensitive` on health, personal finance, identity,
contact, address and family-trouble patterns in Turkish and English
(`memory-policy.js:12-24`). Retention defaults by type: working 1 day,
episodic 180, project 365, connector 90, semantic and procedural never
(`:7`).

Four tables are declared and have no producer. `context_sources` and
`context_provenance` are written only when a caller passes `source` to the
gateway, and no caller does (`context-gateway.js:28`).
`context_entities` and `context_relations` appear only in the schema
(`sqlite-context-store.js:21-22`). `memory-trust.js`'s `wins` has no
caller. `valid_from` defaults to the insert time and no writer sets it, so
the `asOf` view answers what the store held then, not when a fact was
true.

## 6. Retrieval Mechanics

Contextual Mind retrieval is lexical and deterministic: no embedding and no
model call. Query terms are folded (Turkish letters to ASCII), and a term
matches a stored token on equality or a shared prefix of at least three
letters, so *adim* finds *adi* and *projeler* finds *proje*. Seven concept
groups (invoice, meeting, contract, revenue, bug, task, report) expand a
query that otherwise misses (`memory-retriever.js:8-45`). A row's score
adds confidence × 0.3, 0.3 for user-confirmed and up to 0.1 for recency.

The ordering of the injected block is fixed by confirmation, not
relevance. Every user-confirmed semantic or procedural row is placed first
on every turn whatever the query (`context-assembler.js:9-10`). That makes
confirmed preferences standing instructions, and it spends the 1,800
character budget on them before any query match.

The unified index is hybrid. FTS5 with `unicode61 remove_diacritics 2`
weighs title 2.0, content 1.0, tags 1.2 and type 0.5 under BM25, sqlite-vec
returns k nearest, and the two are fused with RRF at k = 60, the lexical
arm weighted 1.25 (`unified-memory.js:541-633`). With neither available it
falls back to cosine over the 200 newest rows. The vector is a 128-bin
signed feature hash, so its "semantic" reach is character trigrams and the
synonym groups.

The memory block sits at the end of the system prompt, after identity,
rules and capabilities, under a comment that the stable part goes first
for the prompt cache (`services/core/agent.js:96`, `:110`).

## 7. Write Mechanics

Writes are synchronous on the turn, and cheap: a regular-expression pass
and one SQLite insert, with no model call. A memory is retrievable by
Contextual Mind on the next turn, and by the unified index after its next
sync, at most three minutes later.

Deduplication happens twice. On write, the same key with the same text
returns the existing row. Nightly, `mergeDuplicates` supersedes the weaker
of any two active rows of one type and sensitivity whose token Jaccard is
at least 0.85, keeping the confirmed, then the more confident, then the
more used (`memory-maintenance.js:21-35`). `decay` stales unconfirmed
`model` and `tool` rows untouched for 120 days and used fewer than three
times (`:37-44`). Both scan up to 2,000 active rows of the workspace, so
the pass grows with the store and needs no model.

Forgetting is a status change with an event and a correction row
(`contextual-mind/index.js:46-51`). Purge is meant to be two approvals.
The HUD's purge route queues `context_purge_step1`
(`services/hud/routes-mind.js:22-25`), whose run records `purge-1`. Nothing
in the tree queues `context_purge_step2`, so the content overwrite in
`purgeStep2` runs only in the test that calls it directly
(`tests/d2-contextual-mind.test.js:84`).

Re-assertion is not guarded. The key check reads active rows only
(`context-gateway.js:20`), so a forgotten or superseded value written again
is a fresh active row. The rule extractor's `profile:name` and
`pref:language` keys make that concrete: forget the name, say it again
with "hatırla", and it is back.

## 8. Agent Integration

Memory is built into one agent rather than offered as a service. Each turn
the agent observes the message, assembles context and appends unified
hits before calling the model (`services/core/agent.js:678-687`). The
system prompt tells it to use `memory_save` for lasting preferences
(`:103`). `/hafiza` gives a summary, a maintenance run or a forget without
a model call (`:257-263`, `:505`).

`memory_forget` refuses unless the user's message for that turn talks
about forgetting or memory. The tool's comment cites a live trial in
which "delete note 8" forgot memory #8 instead (`services/core/tools.js:131-136`).
The MCP server exposes `mergen_ask`, `mergen_recall`, `mergen_note`,
`mergen_todo` and `mergen_status`, and no memory verb
(`services/mcp-server.js:19-25`).

## 9. Reliability, Safety, and Trust

**The quarantine is drained by a person, and the agent holds no verb for
it.** Held content cannot authorise tools, change policy or become a
semantic memory. On release it becomes one `episodic` row at confidence
0.3, and content the injection firewall scored `quarantine` can only be
rejected (`memory-quarantine.js:1-27`). Release and reject are HUD routes
marked `local`, refused to a paired phone (`services/hud/routes-mind.js:26-27`,
`services/hud/router.js:15`). Two producers fill it: the importer's
`suspicious` items, which are releasable, and the guard's injection
findings, which are not (`services/skills/agent-import.js:82`, `:122`;
`contextual-mind/index.js:25`). This is the
[Engram Provable](../engram-provable/) shape, a separate endpoint rather
than a parameter on the write, and it earns `human_review`.

**A correction waits for a person too.** `context_correct` is risk
`write`, so the agent's call becomes a pending approval
(`services/core/agent.js:803-807`). It is in `EXACT_BOUND`, which refuses
it a standing grant (`services/core/standing-approvals.js:34`, `:112`).
Approvals are decided from the HUD, Telegram, Slack, voice and the mobile
app; the tool list has `approval_explain` and `approval_history` and
nothing that decides. The approved correction is written as
user-confirmed, which is how a model's proposal acquires user authority,
after the person said yes.

**What a person does not see is the model's own writes.** `memory_save`
and `context_forget` are `internal` risk and run without approval. The
guard escalates both to the approval queue only in a turn that has read
untrusted external content (`services/core/guard.js:28`, `:99`). Otherwise
a model claim enters at 0.5, the assembler serves it, and it decays only
if unused for 120 days.

**The audit is complete for this store.** Every path that changes a
`context_memories` row writes a `context_events` row, and nothing updates
or deletes that table. The general `audit` table carries the legacy
`memories` changes, with one exception: the profile writer deletes and
re-inserts its line with no audit (`services/operator/profile.js:28`).

**Near misses.** The tombstone is keyed on the row, and the gateway's
conflict check never reads it, so `tombstone` is withheld. `valid_from` is
the insert time, so `bitemporal` is withheld. The receipt's anti-rules and
the approval queue's rejection rules record a rejected *action*, a tool
the user keeps refusing, not a rejected memory value
(`services/operator/receipt.js:152-169`, `services/core/agent.js:423-426`).

## 10. Tests, Evals, and Benchmarks

The suite runs under `node --test` over `tests/**/*.test.js` in CI, with a
helper that blocks network calls and points data at a temp directory
(`package.json:11`, `tests/helpers/env.js:7-18`). I ran none of it.

The memory cases assert the rules the code states. `d2-contextual-mind`
covers schema, secret refusal, quarantine and the release refusal for an
injection, the stale-on-conflict rule, `asOf`, cloud exclusion in assembly,
forget and the two purge steps, retention and the agent's `memory_save`.
Three must-not cases are non-vacuous. Recall must return the corrected
project row and not the superseded one (`:60`). Each workspace's recall
must contain its own colour and not the other's
(`tests/d8-privacy-productization.test.js:35-37`). Cloud assembly must
select the confirmed item and exclude the sensitive, secret and
low-confidence ones (`tests/contextual-mind-units.test.js:83-86`).

The forget case is weaker: it asserts the forgotten id is absent from a
recall that nothing else could match (`d2-contextual-mind.test.js:82`).
No test writes a value, forgets it and writes it again. No test covers
`context_correct` through the approval queue. The unified-index test seeds
its own in-memory database and checks ranking and the secret skip
(`tests/faz2-unified-memory-i18n.test.js:11-66`). No paper is cited, and no
benchmark result is committed.

## 11. For Your Own Build

### Steal

- **Store the loser of a conflict instead of dropping it.** Insert a
  contradicting model claim as `stale` beside the user's confirmed value.
  The disagreement is then queryable and nothing serves the wrong one.
- **Derive authority from the write path, not from an argument.** The
  agent's save tool hardcodes its source kind, and only the HUD and an
  approved correction write user-confirmed.
- **Make external text a separate table a person drains.** Released text
  becomes low-confidence episodic memory; injection-scored text can only
  be rejected.
- **Put corrections behind a per-call approval that cannot be made
  standing.** A name list like `EXACT_BOUND` makes it one line.
- **Log what each turn's context excluded and why.** `secret`,
  `sensitive-cloud`, `low-confidence` and `budget` per id make a missing
  memory explainable.

### Avoid

- **A forget keyed on the row in a store that re-extracts by phrase.**
  Check the incoming value against tombstoned rows of the same key, or the
  user's "forget" lasts until they repeat themselves.
- **A two-step deletion whose second step nothing queues.** Test the path
  from the user's click, not the function.
- **Columns named for provenance and validity that no writer fills.** A
  reader trusts `valid_from` and `context_provenance` as much as the
  columns that work.

### Fit

This suits one person on one Windows machine who wants an assistant that
remembers preferences and business context without a model in the memory
loop, and who will look at a HUD page now and then. The memory is a small,
legible part of a very large product, and most of the 125,000 lines are
not memory. Teams needing several users on one store, a correction that
survives re-extraction, or memory as a component apart from this agent
should copy the gateway's rules and leave the product.

## 12. Open Questions

- Is `context_purge_step2` meant to be queued when step 1 is approved, or
  from a second HUD control that is not in the tree?
- Should the gateway consult `deleted_tombstone` rows of the same key
  before writing?
- What will fill `context_entities`, `context_relations` and
  `context_provenance`?
- Is the 128-bin hashed vector intended as the final semantic arm, or a
  placeholder for a learned embedding?

## Appendix: File Index

- **Storage and schema:** `services/core/contextual-mind/sqlite-context-store.js`,
  `services/core/unified-memory.js`, `services/core/db.js`.
- **Write path:** `services/core/contextual-mind/context-gateway.js`,
  `memory-policy.js`, `memory-redaction.js`, `memory-extractor.js`,
  `memory-quarantine.js`, `services/skills/agent-import.js`,
  `services/core/tools.js` (`memory_save`, `memory_forget`, `context_*`).
- **Retrieval and context:** `memory-retriever.js`, `context-assembler.js`,
  `services/core/agent.js` (`systemPrompt`, `handle`).
- **Background:** `memory-maintenance.js`, `app.js:384`.
- **Review surfaces:** `services/hud/routes-mind.js`,
  `services/core/standing-approvals.js`, `services/core/agent.js` (`decide`).
- **Namespaces:** `services/privacy/workspaces.js`.
- **Tests:** `tests/d2-contextual-mind.test.js`,
  `tests/contextual-mind-units.test.js`,
  `tests/d8-privacy-productization.test.js`,
  `tests/memory-maintenance.test.js`, `tests/faz2-unified-memory-i18n.test.js`.

### Recorded searches

Run from the checkout root at the pinned revision.

- `git grep -n -i -E "(delete from|update|drop table)[[:space:]]+(audit|context_events)"` — no match; control `git grep -c -i -E "insert into (audit|context_events)" -- services` matches `sqlite-context-store.js` and `db.js`.
- `git grep -n "context_purge_step2" -- ':!tests' ':!docs'` — `standing-approvals.js:34`, `tools.js:733`, `approval-explainer.js:17`; no `requestApproval` of it. `git grep -n "purgeStep2"` — `index.js:53`, `tools.js:733` and the d2 test.
- `git grep -n -E "valid_from|validFrom" -- services/core skills services/hud services/operator services/skills` — the schema default (`sqlite-context-store.js:7`), `COLS` (`:24`), the in-memory store (`:65`) and the `asOf` read (`memory-retriever.js:50`); no writer passes it.
- `git grep -n "'quarantined'" -- ':!tests' ':!docs'` — `memory-policy.js:3` and a file-retention job in `retention.js:46`; nothing writes it to `context_memories`.
- `git grep -n -E "\.wins\(|INSERT INTO context_(entities|relations)" -- services` — no match; control `git grep -c -E "wins" -- services/core/contextual-mind/memory-trust.js` — 2.
- `git grep -n -E "source: ?\{" -- services skills` — no hit on a `remember` call; the gateway's `source` branch has no caller.
- `git grep -n -E "quarantine/[^ ]*release|\.release\(" -- services skills apps/hud` — the memory release is only `routes-mind.js:26`.
- `git grep -n -E "name: '[a-z_]*(approv|decide|confirm)[a-z_]*'" -- services` — `skill_run_approved`, `approval_explain`, `approval_history`, `skill_approve` (`internalOnly`); none decides an approval.
- `git grep -n -i -E "arxiv|bibtex|@article|doi\.org" -- README.md README.tr.md PROJECT.md DEVELOPMENT.md docs` — no match.

## History

**2026-12-10** — [`26ec7e1b7e1228c57379522fff580d4c5f08472f`](https://github.com/lupusmagnum1/mergen-os/commit/26ec7e1b7e1228c57379522fff580d4c5f08472f) — first report, at 26ec7e1 (a docs commit adding a demo GIF, dated 3 December 2026), three commits after the v3.0.0 import that brought in the whole tree on 2 December 2026. Five marks: `trust_state`, `scope_enforced`, `audit_log`, `human_review`, `negative_eval`; `tombstone` and `bitemporal` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run or build-time execution surface, floating ranges in `package.json` (lockfile present) and two requirements files, an inert post-commit hook payload. Read with `git grep` and `sed`; nothing installed, built or run.
