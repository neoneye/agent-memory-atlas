---
title: "OhMyAgent"
eyebrow: "A self-hosted agent gateway whose notes wait for a person and whose memories do not"
description: "A self-hosted TypeScript agent gateway with SQLite memory, whose agent-distilled notes stay drafts until a person approves them in the WebUI."
root: ../..
page_kind: system
source_name: "tscodeplus/OhMyAgent"
source_url: https://github.com/tscodeplus/OhMyAgent
archive_name: "tscodeplus--OhMyAgent"
revision: 7fcfb6f6e9540c04bd002617131bf627a7b09ea1
revision_url: https://github.com/tscodeplus/OhMyAgent/commit/7fcfb6f6e9540c04bd002617131bf627a7b09ea1
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, as the README states; no rider. Vendored agent templates under templates/ carry their own MIT licences"
size: "188,090 lines of TypeScript in 918 files under src, 47,119 of them the vendored pi framework in src/pi-mono; the memory is src/memory (23,910 lines, 116 files) and src/notes (5,097 lines, 17 files)"
activity: "1,221 commits from 10 June to 14 December 2026 under one author name; the pin is 12 commits after the v6.0.0-beta2 tag"
tests: "440 vitest files, 120,998 lines, under tests; not run for this report"
capabilities: "trust_state, scope_enforced, audit_log, human_review, negative_eval"
capability_evidence:
  trust_state: "notes | src/notes/types.ts:36, src/tools/builtins/notes/notes-search-tool.ts:135-142, src/agent/agent-factory.ts:670-691, src/notes/capture.ts:463-465, :653-654 | notes.status is draft, active or archived; every capture writes draft, and both model read paths, notes_search and the back-reference context block, pass status active as a constant rather than an argument, so a draft is on record and never served. Memories carry active, superseded and deleted, a lifecycle, beside a confidence float | tests/notes/repository.test.ts:127-137 (an active search for 'vitest' returns nothing while the note is a draft and returns it after setStatus active)"
  scope_enforced: "notes and memories | src/notes/scope.ts:37-58, src/notes/repository.ts:432-466, src/memory/retrieval/candidate-selector.ts:47-63, src/memory/memory-access-policy.ts:47-68 | notes: readableScopeSql appends scope = 'user' OR the turn's project, channel or session key to every list and search, and the tool builds the context from the turn, not from arguments. memories: retrieveGrouped runs three pools whose SQL candidate filter is agent_id = current, agent_id IS NULL, or another agent's row with visibility shared, and matchesMemoryAccess re-checks every FTS and term hit. Limits: a project or session key on a memory is not filtered on the default recall path, only re-weighted or ignored; personal notes and memories are readable from a group chat | tests/notes/repository.test.ts:175-204; tests/memory/memory-retriever.test.ts:723-750"
  audit_log: "notes | src/memory/migration-v31.ts:108-117, src/notes/repository.ts:722, :873, :978, :1040, :1063-1074, :1158 | note_events rows are inserted on create, draft, edit, approve, archive, restore, pin, unpin and reject, each with action, actor and time, and no statement in the tree updates one. Limits: an edit row carries no before or after text; hygiene deletes rows older than notes.log_retention_days, 90 by default (src/memory/memory-hygiene.ts:214-218); a purge deletes the note's rows with it (repository.ts:1177); the memories table has no counterpart | tests/notes/repository.test.ts:293-301 (a rejected draft's verdict survives the erased row)"
  human_review: "notes | src/notes/service.ts:110-149, src/app/webui/notes-routes.ts:395-428, src/app/webui-auth.ts:120-147, src/app/composers/tool-services.ts:98-104 | an agent-distilled draft stays draft until POST /api/notes/:id/review, behind the WebUI token, approves it with actor 'user' fixed by the route; reject erases it. The agent's only notes tool is the read-only notes_search, capture produces drafts whatever its caller, and the /note chat command replies with where to review rather than a verb. Limits: the agent's approval-gated shell inherits the process environment, so an approved curl carrying WEBUI_TOKEN reaches the route; memories, written by the summarizer every ten messages, pass no review | tests/notes/routes.test.ts:208"
  negative_eval: "notes and memories | tests/notes/repository.test.ts:127-137, :175-204, tests/memory/memory-retriever.test.ts:723-750 | a draft is absent from an active search that returns it once approved, over a real SQLite database; a project context and a group-chat context each get an exact set excluding the other scope's note; a retriever asked for agent-a returns its own private memory and not agent-b's private one, which the mocked vector arm ranks first | the memory case mocks the repositories; no case covers project-scoped memories or the context builder"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Two layers. A memory: one row of text with kind preference, fact, task, device_state, summary, scene or persona, written by the summarizer or the agent's memory tools. A note: a titled, tagged unit of reusable knowledge with a summary, body, structured fields and cited messages, distilled from a conversation on request"
  storage: "One better-sqlite3 database: memories with FTS5 (unicode61 and a jieba-segmented table), memory_terms, embeddings in a table and an optional sqlite-vec index; notes with note_sources, note_relations, note_events, capture_runs and a jieba FTS5 table"
  retrieval: "Memories: vector, FTS5 and term arms per agent pool, optional LLM query expansion, reciprocal-rank fusion, temporal decay and a rerank, injected each turn within a token pool. Notes: BM25 over active notes in the turn's scope, by tool or as a two-note block when the turn is a back-reference"
  write: "Memories: a background summarizer every ten messages and memory-store, deduplicated by exact text and cosine, merged or marked disputed by a judge model. Notes: /note, WebUI capture or dropped text, redacted and distilled into drafts"
  update_delete: "Memories: superseded on a judged preference conflict, soft or hard deleted by tool or WebUI, facts and tasks hard-deleted after 90 days unchanged. Notes: a person edits, archives, restores or purges; a rejected draft is erased with its verdict kept"
  scoping: "Memories filter by agent and visibility and, in a bot chat, by the bot's scope; project and session keys are stored and only re-weighted. Notes filter by personal, project, channel or session scope derived from the turn"
  integration: "A self-hosted gateway: WebUI, Feishu, Telegram, WeChat and QQ bots, a Tauri desktop app; memory-recall, memory-store, memory_update, memory_delete, notes_search and session_search tools; automatic per-turn injection"
  background: "Per-turn summarization off the response path; DreamCycle nightly at 02:00 runs embedding backfill, cache purge, hygiene, a deterministic audit of preferences, LLM synthesis of similar pairs, and scene clustering, each with a resumable cursor"
  trust: "Notes: draft, active, archived, with drafts withheld from the model and approval only through the token-guarded review route. Memories: live at commit, a confidence float, a dispute marker nothing reads, and an after-the-fact review queue that only lists"
  strengths: "A notes layer whose draft state is a constant on both model read paths and whose rejection erases content while keeping the verdict; a scope rule shared by every notes reader; a written reason for keeping a pending state off the memories table"
  risks: "Memories have no gate, no audit and no correction record; project and session scope on memories rank rather than filter, so a group chat's summary reaches other chats; personal notes and memories reach group chats; the dispute marker has no reader; design plans cited across the code are gitignored"
---

## 1. Executive Summary

OhMyAgent is a self-hosted TypeScript agent gateway for one owner, reached
through a WebUI, a desktop app and IM bots, with two kinds of memory in one
SQLite file. **Memories** are short rows a background summarizer and the
agent's tools write, recalled by hybrid search and injected every turn.
**Notes** are units of reusable knowledge distilled on request into drafts
that reach the model only after a person approves them. The notes layer is
the notable part: the draft state is a constant on both model read paths, and
a rejected draft is erased while its verdict is kept. The memory layer, which
the agent sees every turn, has none of this. Memories are live at commit,
their project and session keys rank rather than filter, and the judge's
dispute marker is never read.

The split is deliberate, and the code says why: the memories table has *"no
`pending` status column"* because *"a seventh state would have to be honoured
by every one of them or it would silently leak into prompts"*
(`src/app/webui/memory-routes.ts:696-700`). The notes layer was built as a
separate table set on 31 October 2026 for the opposite reason, so that only
its readers had to learn about drafts (`src/memory/migration-v31.ts:1-7`). On
1 November 2026 migration v32 dropped an entity graph with `valid_to` columns
and a knowledge-page layer, both retired from the code
(`src/memory/migration-v32.ts:1-15`).

**Licence.** MIT, and the tree withholds the documents its code cites as the
source of its rules. Sixty-seven references in 50 source files point into
`MyDocs/`, for example *"MyDocs/NOTES_LAYER_PLAN.md §4"*
(`src/memory/migration-v31.ts:2`), and `.gitignore` excludes that directory
(line 22). Three files cite a `THIRD_PARTY_NOTICES/` that is not committed. The
only `SECURITY.md` is the vendored agency-agents template collection's own
(`templates/agency-agents/SECURITY.md`), which describes Markdown agent
definitions and says nothing about the gateway.

## 2. Mental Model

**A memory is believed the moment it is written.** The summarizer reads each
session every ten messages (`src/agent/agent-service.ts:2522-2549`), asks an
auxiliary model for a summary and durable attributes, and writes what survives
deterministic shape, durability and worth gates
(`src/memory/memory-summarizer.ts:1-11`). The agent can write too, through
`memory-store`. Every write lands `active`. A memory stops being served in four
ways: a judged contradiction on a preference marks the older row `superseded`
(`src/memory/memory-writer.ts:431-450`); a tool or WebUI call soft-deletes it to
`deleted` or removes it; hygiene hard-deletes `fact`, `task` and `device_state`
rows unchanged for 90 days (`src/memory/memory-hygiene.ts:84-112`); or nothing,
for preferences and summaries. A contradiction on anything but a preference
keeps both rows and sets `judge_dispute: true` in the metadata
(`src/memory/memory-merge.ts:87-95`), which no reader consults.

**A note is a claim until a person says otherwise.** Capture writes every
distilled note as `draft` with `origin: 'agent'`
(`src/notes/capture.ts:463-465`). Text a person drops on the floating ball is
also a draft, with `origin: 'user'`, because *"nobody has said they are a
note"* (`:16-18`, `:653-654`). A note a person types in the WebUI is `active` on
arrival (`src/notes/service.ts:62-81`). Approval is the only way from `draft`
to `active`, editing a draft never approves it (`:10-12`), and drafts do not
expire. Rejection erases the body, sources, relations and index row and keeps
the `reject` event (`src/notes/repository.ts:1147-1181`). An active note leaves
service by archive, which keeps everything and can be restored, or by purge,
which erases everything after the person retypes the title
(`src/notes/service.ts:156-216`).

```mermaid
%% caption: Notes wait in draft until a person approves them on the token-guarded route; memories are live at commit, and a judged contradiction sets a marker nothing reads
flowchart TD
  ask["/note, WebUI capture,<br/>or dropped text"]
  ask --> distill["Redact, distill,<br/>recap gate,<br/>title dedupe"]
  distill --> draft["notes.status = draft"]
  draft --> review{"POST review route<br/>WebUI token,<br/>actor 'user'"}
  review -->|"reject"| erased["Body, sources, FTS<br/>erased; reject event kept"]
  review -->|"approve"| active["notes.status = active"]
  active --> nread["notes_search and<br/>back-reference block:<br/>active only, turn scope"]
  nread ~~~ turn
  turn["Every 10 messages,<br/>or memory-store"]
  turn --> writer["MemoryWriter:<br/>redact, exact and<br/>cosine dedupe"]
  writer --> judge{"Judge on<br/>near duplicate"}
  judge -->|"merge"| live["memories.status = active<br/>live at commit"]
  judge -->|"contradicts"| dispute["judge_dispute: true<br/>read by nothing"]
  dispute --> live
  live --> mread["Per-turn recall:<br/>agent pools filter,<br/>session key re-weights"]
```

## 3. Architecture

One Node.js process (Node 22 or newer) runs a Fastify server with the WebUI
routes, the IM bot adapters, the agent runtime built on a vendored copy of the
pi framework (`src/pi-mono/`), and the memory, notes, cron and maintenance
services. A Tauri desktop app either runs the gateway locally or connects to a
remote one. The React WebUI is under `ui/`. The README credits
[TencentDB Agent Memory](../tencentdb-agent-memory/) as a partial inspiration
for the memory design (`README.md:167`), and DreamCycle's header names its
scheduling and phase pattern as the borrowed part
(`src/memory/dream-cycle.ts:4-6`).

Everything durable is one better-sqlite3 database. The memory tables are
`memories`, `memory_embeddings`, `embedding_cache`, `memory_terms`,
`memory_sources`, `episodes` and the two FTS5 tables; the notes tables are
`notes`, `note_sources`, `note_relations`, `note_events`, `capture_runs` and
`notes_fts_jieba` (`src/memory/schema.ts:3-363`,
`src/memory/migration-v31.ts:32-149`). Vectors go to a `vec0` index when the
sqlite-vec extension loads and are scanned in JavaScript otherwise, under a
row bound (`src/memory/memory-retriever.ts:573-662`). Twenty-nine migration
files, numbered up to v44, carry the schema forward.

The background model is a scheduler inside the process: summarization fires
after a turn is persisted, and DreamCycle runs its phases at a configured hour,
02:00 by default, recording each in `maintenance_runs`
(`src/memory/dream-cycle.ts:1-55`).

### Deployment and ergonomics

Nothing else has to run. A chat model key is required to talk to the agent;
embeddings, the summary model, the judge and query expansion are optional, and
the summarizer falls back to rule-based extraction without one. Install is
`install.sh`, `install.ps1`, a desktop installer, or `pnpm install` with
native builds of better-sqlite3 and sqlite-vec. It runs on Termux. The store
is a SQLite file, inspectable with any client and not editable by hand
without keeping the FTS and vector tables in step.

## 4. Essential Implementation Paths

- **Memory capture.** `AgentService` persists the turn and calls
  `maybeSummarize` without awaiting it (`src/agent/agent-service.ts:1145-1149`).
  `MemorySummarizer.summarizeSession` writes an episode and a `scope: 'session'`
  summary keyed on the session (`src/memory/memory-summarizer.ts:494-511`), and
  preferences through `writePreference`. `memory-store` writes `user` or
  `project` scope, `shared` visibility by default
  (`src/tools/builtins/memory-store-tool.ts:84-110`).
- **Memory write.** `MemoryWriter.write` redacts secrets
  (`src/memory/memory-writer.ts:157`), refreshes an exact duplicate in place
  (`:182-199`), and on a cosine match above 0.9 asks `mergeMemory`, which
  merges, keeps both with a dispute marker, or supersedes the old preference
  (`:200-330`, `:431-450`). `PreferenceConflictResolver` supersedes by topic
  (`:453-495`).
- **Memory retrieval.** `retrieveGrouped` runs three pools, current agent,
  shared and other agents' shared, each through vector, FTS and term arms,
  fused by RRF, decayed, reranked and budgeted
  (`src/memory/memory-retriever.ts:1142-1251`, `:349-516`). The pool filter is
  SQL (`src/memory/retrieval/candidate-selector.ts:47-63`).
- **Memory injection.** `context-transform.ts` calls `retrieveGrouped` with
  the agent id, the session key for re-weighting and, in a bot chat only, the
  bot's scope (`src/agent/context-transform.ts:1896-1907`). The classic path
  calls `retrieve` with scope `user` (`:1957-1966`).
- **Note capture.** `/note` calls `capture` in `session` mode
  (`src/commands/command-handler.ts:821-858`); the WebUI posts to
  `/api/notes/capture`. `CapturePipeline` redacts, distills with one model
  call, drops recaps, dedupes by normalised title against active and draft
  rows, and creates drafts (`src/notes/capture.ts:400-490`,
  `src/notes/repository.ts:409-421`).
- **Note review and correction.** `NotesService.review`, `archive`, `restore`
  and `purge` (`src/notes/service.ts:110-216`) over `setStatus`, `rejectDraft`
  and `purge` in the repository (`src/notes/repository.ts:907-989`,
  `:1016-1029`, `:1147-1181`); the routes are in
  `src/app/webui/notes-routes.ts:395-480`.
- **Note retrieval.** `runNotesSearch`
  (`src/tools/builtins/notes/notes-search-tool.ts:118-173`) and
  `searchNotesContext` (`src/agent/agent-factory.ts:670-691`), the second
  injected only when the turn matches a back-reference pattern
  (`src/agent/context-transform.ts:2078-2100`).
- **Background.** `DreamCycle` and `MemoryHygiene`
  (`src/memory/dream-cycle.ts`, `src/memory/memory-hygiene.ts`), and the jobs
  under `src/memory/maintenance/jobs/`.

## 5. Memory Data Model

```text
memories(id, scope, scope_key, kind, content, metadata JSON, agent_id,
         visibility shared|private, status active|superseded|deleted,
         supersedes_id, source_channel, source_message_id, confidence REAL,
         invalidated_at, embedding_status, created_at, updated_at)
notes(id, title, normalized_title, summary, body, fields JSON, tags JSON,
      status draft|active|archived, status_reason rejected|expired|superseded|user,
      origin user|agent, scope user|project|channel|session, scope_key,
      session_id, channel, pinned, confidence, version, capture_id,
      superseded_by, view_count, reviewed_by, reviewed_at, created_at, updated_at)
note_events(id, note_id, action, actor agent|user|system, detail, created_at)
note_sources(note_id, kind message|memory|session, source_id, excerpt)
```

Memory scope is `user` with an empty key, `project` keyed on a WebUI project,
`session` keyed on a session, `scene`, `system`, or a bot's scope. There is no
user column, so everyone who talks to one install shares one store
(`src/memory/schema.ts:52-72`). A memory's history is a `timeline` array in
its metadata, capped at the last 20 entries and rewritten on each merge
(`src/memory/memory-merge.ts:267-286`). `created_at` can be set to the source
message's time on import, and `invalidated_at` records when the system retired
a row. No column holds when a fact was true.

A note's unique partial index admits one active note per normalised title per
scope (`src/memory/migration-v31.ts:67-70`). Its citations are soft
references, so deleting a session leaves its notes and marks the citation
unavailable at read time (`:77-90`).

## 6. Retrieval Mechanics

The memory retriever runs every arm per pool: sqlite-vec KNN or a bounded
cosine scan, FTS5 over jieba-segmented and plain text with a LIKE fallback,
and a weighted term index. An LLM expansion runs only when the best vector
score is below a trigger (`src/memory/memory-retriever.ts:377-416`). A planner
routes commonality and attribute questions through per-entity slots; other
questions go through RRF. Temporal decay, metadata expansion to child memories
and a rerank follow, then a character budget
(`:418-516`). Pools weigh 1.2, 1.0 and 0.8, and a session summary from another
session is multiplied by `crossSessionWeight`, 0.6 by default
(`src/app/config.ts:789`, `src/memory/memory-retriever.ts:1134-1140`).
Recalled text matching an injection pattern is dropped before it reaches the
model (`src/tools/builtins/memory-recall-tool.ts:69-72`).

Notes retrieval is BM25 over the notes FTS table, ordered by rank then pin then
recency, filtered by `status` and the scope predicate in the same statement
(`src/notes/repository.ts:432-510`). The injected block carries at most two
notes' titles and summaries (`src/agent/agent-factory.ts:639`); a turn with
no searchable remainder gets the newest notes, labelled as a shelf rather
than a match (`:649-691`).

## 7. Write Mechanics

The summarizer runs after the reply, off the response path, so a new memory
is retrievable after the next summarization fires, every ten messages by
default. A `memory-store` call is synchronous within the turn and asks for
approval under the default `balanced` policy, because the tool declares
`approvalDefault: 'mutating'` (`src/policy/policy-center.ts:218-236`). The
summarizer's writes take no such path.

Deduplication is exact text then cosine at 0.9 within the same scope, kind and
access policy. A judged merge rewrites the old row's content and recomputes
its terms and embedding (`src/memory/memory-writer.ts:270-290`). DreamCycle's
synthesize phase repeats that over KNN pairs in a resumable slice each night,
and its audit phase flags volatile preferences in metadata without removing
them (`src/memory/dream-cycle.ts:13-19`). No pass rewrites the whole store at
once; each consolidation phase advances a cursor through the backlog.

Note writes block the person who asked: one model call, then one transaction
per draft. The capture cap, body cap and window are configuration
(`src/notes/capture.ts:448-455`).

## 8. Agent Integration

The agent holds `memory-recall`, `memory-store`, `memory_update`,
`memory_delete`, `memory_list`, `memory_compact`, `memory_doctor`, the persona
tools, `session_search` and `notes_search` (`src/tools/builtins/memory/`,
`src/tools/builtins/notes/`). Memory is also injected without a call, each
turn, from the grouped recall. Notes are injected only for a back-reference.
`notes_search` tells the model that *"drafts you produced are waiting for
review and are not visible here"*
(`src/tools/builtins/notes/notes-search-tool.ts:72-77`).

The person's surfaces are the WebUI notes page (review, edit, pin, archive,
restore, purge), the memory page with a read-only review queue of volatile,
duplicate and never-referenced rows and a batch delete
(`src/app/webui/memory-routes.ts:652-816`), and `/note` in any chat.

## 9. Reliability, Safety, and Trust

**The notes gate holds on every model read path in the tree.** The status is a
constant in both callers, the scope comes from the turn, and the tool registry
exposes no notes verb besides search (`src/app/composers/tool-services.ts:98-104`).
The review route fixes the actor as `'user'` (`src/app/webui/notes-routes.ts:406-410`)
and sits behind the WebUI bearer token (`src/app/webui-auth.ts:120-147`). The
agent's shell tool spawns with the gateway's environment
(`src/tools/builtins/shell-tool.ts:188-192`), so an approved shell command
that sends `WEBUI_TOKEN` to the route would approve a draft. That is a general
shell, gated per command, and not a verb on the tool surface.

**The memory layer has no gate and no record.** A judged contradiction on a
fact keeps both rows live with a marker no reader checks, so the model receives
both. A supersession leaves `supersedes_id` on the new row and nothing that
stops the summarizer from writing the old value again: `findExactMatch` and the
cosine probe read active rows only
(`src/memory/repositories/memory-repository.ts:481-490`). Hard deletes, from
the tool, the WebUI or hygiene, leave no row behind.

**Scope on memories ranks.** A memory written with `scope: 'project'` from
project A is a candidate in project B, because `retrieveGrouped` without a
bot passes no scope (`src/agent/context-transform.ts:1896-1907`,
`src/tools/builtins/memory-recall-tool.ts:39-43`). A session summary from a
Feishu group chat is a candidate in the owner's private chat and the reverse,
at 0.6 weight. The notes layer draws the line the memories layer does not: a
group chat's notes default to that chat's scope
(`src/notes/scope.ts:82-88`). The notes rule still admits every personal note
from any context, group chats included (`:43`), and the repository test pins
that (`tests/notes/repository.test.ts:194-200`).

**Deletion reaches the derived stores.** `memoryRepository.delete` removes
terms, embeddings and the jieba row; a soft delete removes the jieba row and
leaves the embedding, which the candidate filter's `status = 'active'` keeps
out of recall (`src/memory/repositories/memory-repository.ts:327-370`,
`src/memory/retrieval/candidate-selector.ts:21-23`). Secrets are redacted
before a memory is stored and before a capture window reaches the distiller.

## 10. Tests, Evals, and Benchmarks

The tree commits 440 vitest files. For the notes layer they include a real
in-memory database: the draft-to-active re-index, the scope read rule, the
rejection that keeps its verdict, the review route, purge and capture
(`tests/notes/`). For the memory layer, `tests/memory/memory-retriever.test.ts`
runs the real retriever over mocked repositories and asserts the access filter
on the vector arm (`:695-750`). `tests/agent/notes-injection.test.ts:351-355`
asserts that `searchNotesContext` passes `status: 'active'`, against a stub.

Missing cases: nothing asserts that a project-scoped memory stays out of
another project, that a disputed fact is withheld, or that a superseded value
is not re-learned. `scripts/eval-public-memory.ts` runs a LoCoMo slice and
writes its report to `data/` and `docs/v11/`, both outside the tree, so no
result is committed to this repository. No paper accompanies the project. I
ran none of it; nothing was installed, built or run.

## 11. For Your Own Build

### Steal

- **Make the review state a constant at the read site, not an argument.** Pass
  `status: 'active'` inside the tool and the injector, and tell the model in
  the tool description that its drafts are invisible.
- **Erase a rejected draft's content and keep the verdict.** A rejection that
  archives leaves a row one restore away from publication.
- **Let authorship decide review, not who pressed the button.** A person's
  dropped text is still a draft until the person calls it a note.
- **Put a new trust state on a new table when the old one has many readers.**
  The memories comment names the cost: every reader must honour the state.

### Avoid

- **A dispute marker with no reader.** Either filter on it or do not write it;
  a model handed both sides of a contradiction is the outcome the judge was
  called to prevent.
- **A scope key that only re-weights.** A group chat's summary at 0.6 still
  wins a turn where nothing else matches.
- **Citing design documents the repository excludes.** Dozens of rules point at
  sections a reader cannot open.

### Fit

This suits one person running a personal agent across a phone, a desktop and
chat apps, who wants a curated knowledge shelf with a review step and accepts
an automatic memory beside it. The engineering is careful and heavily
commented, and the design rationale is in the code. Anyone who needs the
automatic memory to be correctable, scoped per project or per chat, or shared
by more than one person should take the notes layer's shape and not the
memories layer's.

## 12. Open Questions

- Is project scope on memories meant to filter in a project chat, as
  `memory-store`'s description implies, or only to label?
- Will `judge_dispute` gain a reader, or is it a label for the WebUI?
- Should the notes read rule exclude personal notes from group-chat turns, as
  the capture default does for the reverse direction?
- Will the `MyDocs/` plans and `THIRD_PARTY_NOTICES/` be committed?
- Harness improvement proposals reach the person as an approval card
  (`src/agent/agent-service.ts:2835-2880`), and `skill_proposals` keeps skill
  changes with a `pending` status (`src/memory/schema.ts:282-293`). Do they
  form a second review queue for procedural memory? This reading did not
  trace them.

## Appendix: File Index

- **Storage and schema:** `src/memory/schema.ts`, `src/memory/db.ts`,
  `src/memory/migration-v31.ts`, `src/memory/migration-v32.ts`,
  `src/memory/migration-v37.ts`, `src/memory/repositories/memory-repository.ts`.
- **Write path:** `src/memory/memory-writer.ts`, `src/memory/memory-merge.ts`,
  `src/memory/memory-summarizer.ts`, `src/memory/write/`,
  `src/notes/capture.ts`, `src/notes/distill.ts`, `src/notes/redact.ts`.
- **Retrieval:** `src/memory/memory-retriever.ts`,
  `src/memory/retrieval/candidate-selector.ts`,
  `src/memory/memory-access-policy.ts`, `src/memory/fts.ts`,
  `src/notes/repository.ts`, `src/notes/scope.ts`.
- **Context assembly:** `src/agent/context-transform.ts`,
  `src/agent/agent-factory.ts`.
- **Review and correction:** `src/notes/service.ts`,
  `src/app/webui/notes-routes.ts`, `src/app/webui/memory-routes.ts`,
  `src/app/webui-auth.ts`.
- **Background:** `src/memory/dream-cycle.ts`, `src/memory/memory-hygiene.ts`,
  `src/memory/maintenance/`.
- **Agent tools:** `src/tools/builtins/memory/`,
  `src/tools/builtins/memory-recall-tool.ts`,
  `src/tools/builtins/memory-store-tool.ts`,
  `src/tools/builtins/notes/`, `src/app/composers/tool-services.ts`,
  `src/policy/policy-center.ts`.
- **Tests:** `tests/notes/`, `tests/memory/memory-retriever.test.ts`,
  `tests/agent/notes-injection.test.ts`, `tests/tools/notes-search.test.ts`.

Not read: `src/pi-mono/`, `src/computer-use/`, `src/bots/` beyond the memory
scope option, the judge kernel in `src/judge/`, the persona distiller and
scene clustering beyond their entry points, the MCP client, `ui/` beyond the
notes calls, and `desktop/`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -E "create[A-Za-z]*Notes[A-Za-z]*ToolDefinition\(" -- src` —
  `tool-services.ts:104` registers `createNotesSearchToolDefinition` and
  nothing else; the agent has no notes write verb.
- `git grep -n -E "\.review\(" -- src` — `notes-routes.ts:406` and a comment;
  control `git grep -n -E "\.restore\(" -- src` matches `notes-routes.ts:460`.
- `git grep -n -E "UPDATE note_events" -- src` — no match; control
  `git grep -c "INSERT INTO note_events" -- src` matches in
  `repository.ts` and `migration-v37.ts`.
- `git grep -n "FROM note_events" -- src` — `repository.ts:563` (the tally),
  `repository.ts:1177` and `memory-hygiene.ts:217` (deletes); capture never
  reads a rejection.
- `git grep -n -i "dispute" -- src ui/src` — writers in `memory-merge.ts`,
  `memory-writer.ts` and `dream-cycle.ts`; no reader.
- `git grep -n -E "valid_from|valid_to|validFrom|validTo" -- src` — one
  comment in `migration-v32.ts` about the dropped graph; control
  `git grep -c "invalidated_at" -- src` matches.
- `git grep -n -E "scope: 'project'|scope = 'project'" -- src` (outside
  `src/notes`) — `memory-routes.ts:457`, the WebUI list filter; no agent read
  path filters memories by project.
- `git ls-files MyDocs docs/v11 data` — no match; `.gitignore:22` lists
  `MyDocs/` and `:3` lists `/data/`.

## History

**2026-12-15** — [`7fcfb6f6e9540c04bd002617131bf627a7b09ea1`](https://github.com/tscodeplus/OhMyAgent/commit/7fcfb6f6e9540c04bd002617131bf627a7b09ea1) — first report, at 7fcfb6f (a commit removing temporary scratch files, 12 commits after the v6.0.0-beta2 tag, dated 14 December 2026). Five marks: `trust_state`, `scope_enforced`, `audit_log`, `human_review` and `negative_eval`, all on the notes layer and two also on the memories layer ([section 9](#9-reliability-safety-and-trust)). Screened before reading from a full clone: no auto-run surface, one build-time `build.rs` in the Tauri app, eight manifests inside the cooldown and two unpinned surfaces in `package.json` and `ui/package.json`. Read with `git grep` and `sed`; nothing installed, built or run.
