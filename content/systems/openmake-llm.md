---
title: "OpenMake LLM"
eyebrow: "Fifty sentences behind the static prompt"
description: "A self-hosted AI workspace injecting fifty remembered sentences per user into every prompt, with a remembered delete and an approval card on agent writes."
root: ../..
page_kind: system
source_name: "openmake/openmake_llm"
source_url: https://github.com/openmake/openmake_llm
archive_name: "openmake--openmake_llm"
revision: 17c06792c70cf6944ada4cea717291c47b9de1e5
revision_url: https://github.com/openmake/openmake_llm/commit/17c06792c70cf6944ada4cea717291c47b9de1e5
analyzed_at: 2026-12-16
licence: "Apache-2.0 (LICENSE, NOTICE) since 21 October 2026; NOTICE states that versions released before the change were published under MIT"
size: "192,127 lines of non-test TypeScript in apps/api; the user memory is 1,026 lines in ten files, the knowledge-Space memory 132 more"
activity: "7,123 commits on main by 10 author names, two of them bots, 3 February – 16 December 2026, at 1.186.0; history rewritten upstream after the previous pin"
tests: "about 11,700 Jest cases in 1,448 test files in apps/api (1,755 test files across the repository); 101 cases in 13 files cover the user memory"
capabilities: "scope_enforced, tombstone, audit_log, human_review"
capability_evidence:
  scope_enforced: "every read of the memory table | apps/api/src/data/repositories/user-memory-repository.ts:68-77,:83-92,:94-118, apps/api/src/services/chat-service/user-context-blocks.ts:40-105, apps/api/src/controllers/user-memories.controller.ts:60-135 | `user_id` is `NOT NULL` with a cascade to `users`, and every query the repository exposes — list active, list known, count, soft delete, delete-all, touch — carries `WHERE user_id = $1`; the prompt block is built only for an authenticated non-guest id and the REST routes take the id from the session, never from the body | apps/api/src/data/repositories/user-memory-repository.test.ts:14-26 asserts the predicate and the parameter on five queries through a fake pool; apps/api/src/controllers/__tests__/user-memories.controller.test.ts:37-41,:62-68 asserts the list and delete routes use the session id and that another user's row answers 404"
  tombstone: "deleted and expired rows consulted by the automatic writers | apps/api/src/data/repositories/user-memory-repository.ts:83-92, apps/api/src/services/chat-service/memory-extraction.ts:137-148, apps/api/src/services/chat-service/memory-backfill.ts:70-76 | a delete flips `is_active` and leaves the row; `listKnownContentsByUser` selects the newest 500 rows of a user with no `is_active` or expiry clause, and `autoFormMemories` and the backfill run `isDuplicateMemory` against that list, so a sentence the person removed is not written again by the regex extractor, the per-message model call or the backfill; the agent's `memory_save` checks active rows only (`memory-save-tool.ts:107-108`) | apps/api/src/services/chat-service/memory-extraction.test.ts:101-106 (a tombstoned sentence yields no `create`), :108-117 (tombstones do not consume the cap); user-memory-repository.test.ts:38-43 (the known-contents query has no `is_active` clause)"
  audit_log: "memory events in the platform's audit table from every writer of user_memories | apps/api/src/controllers/user-memories.controller.ts:38-49,:99,:114,:129, apps/api/src/services/chat-service/memory-extraction.ts:61-72,:164, apps/api/src/services/chat-service/memory-backfill.ts:92, apps/api/src/services/agent-task/memory-save-tool.ts:133, apps/api/src/config/audit-actions.ts:126-131 | `memory.created`, `memory.deleted`, `memory.deleted_all`, `memory.auto_created`, `memory.backfilled` and `memory.agent_task_created` are inserted into `audit_logs` through `AuditService.logAudit`, fail-open; retention nulls the IP and user agent after ninety days and keeps the row; account deletion removes the memories under the admin's `user.deleted` entry, and the knowledge-Space memory writes no entry | user-memories.controller.test.ts:53-60,:70-77; memory-extraction.audit.test.ts:37-58; memory-save-tool.test.ts:146-154"
  human_review: "the agent-task memory_save tool | apps/api/src/services/agent-task/memory-save-tool.ts:82-140, apps/api/src/config/agent-task-approval.ts:41-69, apps/api/src/services/task-sandbox/approval-gate.ts:76,:260-262, apps/api/src/routes/agent-task-approvals.routes.ts:35-40,:196-210 | the tool is loaded only while `memory_write` is in the approval floor; each call parks the full sentence in `agent_task_approvals` as pending under every approval policy, auto-approve skips floor calls and unattended runs reject them, and only the authenticated owner, the current assignee or an admin resolves it over the approvals route; no tool on the agent's surface approves | apps/api/src/services/task-sandbox/__tests__/memory-save-runtime.test.ts:44-56 (a card under each policy, nothing written before approval), :58-69 (a card under auto-approve), :71-81 (a rejection writes nothing)"
stack_storage: "postgres"
stack_retrieval: ""
stack_source: "reviewed"
matrix:
  memory_unit: "A row in `user_memories` — a sentence of up to 2,000 characters with a `source` of explicit, candidate or batch, an `is_active` flag, a numeric `confidence` derived from the source, a `sensitivity` marker, an `expires_at`, and a `scope` nothing filters on"
  storage: "One Postgres table with a partial index on the active rows per user, beside the workspace's conversation, preference and audit tables; a separate per-Space table in the knowledge add-on, written by hand"
  retrieval: "None in chat: the newest fifty active, unexpired rows go into every system prompt as a numbered list under a 2,000-token cap, after the static blocks. Agent tasks reorder up to 200 rows by keyword overlap with the goal times confidence times a 180-day half-life before the same cap"
  write: "`POST /api/users/me/memories` from the settings tab, capped at fifty and audited; a regex extractor on every chat turn and an optional one-call-per-message LLM extractor, deduplicated against every row the user has had, deleted or expired; a CLI backfill with a dry run; an agent-task `memory_save` tool behind a per-call approval card"
  update_delete: "Soft delete by id or all at once from the tab; model-detected rows expire after 90 days; no edit; deleted and expired rows are tombstones the extractors and the backfill consult, and the tab and the agent tool do not"
  scoping: "`user_id` on every query, taken from the session; the block is skipped for guests and when the stored preference is off; conversations bound to a knowledge Space are not written to global memory; a row stored with scope session or task is injected like any other"
  integration: "A Next.js workspace over an Express API, a WebSocket and REST chat, sandboxed agent tasks, add-ons, native clients and a Discord bot; the block is assembled for the chat pipeline and for agent-task system prompts behind the same stored preference, and agent tasks get one write tool"
  background: "None. Extraction runs fire-and-forget inside the request; the backfill is a manual CLI command; expiry is a read-time predicate; a shell script aggregates the table, the audit rows and the cap logs"
  trust: "`source` and a derived `confidence` record how a row arrived; confidence multiplies the agent-task ranking score and filters nothing. Agent-task writes wait on an approval card a person resolves; extractor rows land active"
  strengths: "A stored toggle the client can only tighten, a delete the automatic writers remember, every writer audited, an agent write that waits on a person, and an observability script that names the numbers that would justify search"
  risks: "The regex extractor runs on every chat turn and matches questions as well as requests; expired rows count against the cap while hidden from the tab; the agent tool and the backfill skip parts of the gate; the prompt block is tested only against a mock"
---

## 1. Executive Summary

OpenMake LLM is a **self-hosted AI workspace** whose cross-conversation memory
is one Postgres table of sentences per user, injected in full into every system
prompt after the cacheable static blocks. What is notable is the discipline
around a deliberately small store: a privacy toggle the client can only tighten,
a delete that the automatic writers read back as a tombstone, an audit row from
every writer, and an agent write that waits on a person. What is weak is
retrieval, which does not exist in chat, and the edges of the gate: a regex
extractor that runs on every turn and matches questions, expired rows that fill
the cap while hidden, and two writers that skip the toggle.

The workspace is a Next.js front end over an Express API serving local models
through vLLM and LiteLLM, with sandboxed agent tasks, an add-on system
(knowledge Spaces, skills, an MCP runtime, deep research), native clients and a
Discord bot. The README is in five languages and the code comments are in
Korean. No paper accompanies it.

`user_memories` holds a sentence per row with a `user_id`, a `source`, an
`is_active` flag and four metadata columns from migration 126. Every chat turn
injects the user's newest fifty active, unexpired rows as a numbered list under
a 2,000-token cap (`user-context-blocks.ts:40-70`), after the static guard and
artifact blocks and behind the line the prompt assembler marks as the dynamic
boundary (`external-system-prompt.ts:98-108`). Agent tasks read up to 200 rows
and reorder them by keyword overlap with the task goal, the row's confidence and
a 180-day half-life before the same cap (`agent-task/memory-rank.ts:69-81`).

Rows arrive five ways. A person types one into the settings tab. A regex
extractor matches four Korean sentence shapes — *remember this*, *don't forget*,
*my name is*, *I prefer* — on every chat turn, since commit
`372a0f96991f833307fc6d1d1745a4498f62e43e` removed its switch on 29 November
2026. An LLM extractor, off by default behind `USER_MEMORY_LLM_EXTRACT`, spends
one model call per user message and keeps at most three lines that begin *the
user…*, each expiring after 90 days. An operator runs a CLI backfill over past
sessions. And an agent task calls `memory_save`, added on 4 October 2026, which
loads only when the task goal asks to remember something and parks every call on
an approval card.

Whether the block reaches a prompt is decided by `resolveMemoryLearning`
(`memory-policy.ts:31-42`): a stored `memoryLearning: false` turns injection and
formation off for the WebSocket chat, the REST chat and agent tasks, a client
flag can only turn memory off for one turn, and a failed lookup counts as off.
Conversations bound to a knowledge Space are never written to global memory
(`message-pipeline.ts:404-408`, `memory-backfill.ts:53-58`). Deleted and
expired rows stay in the table, and the regex extractor, the LLM extractor and
the backfill compare candidates against the newest 500 rows the user has had
(`user-memory-repository.ts:83-92`), so a removed sentence is not written back.

The table's history is in its migrations and in the project's commits. A
`MemoryService` with `category`, `key`, `value` and `importance` was deleted on
19 May 2026 and migration 034 reintroduced the table a week later as *"explicit
only, no auto-extraction"*. Five commits on 6 September 2026, the first naming
this atlas's reading of `ed74251e` as its source, added the stored-toggle
resolver, the tombstone, the audit entries, the corrected `source` labels and
the answer-leak filter. A commit of 7 September, whose message links this report,
moved the GDPR export to the live columns and audited the extractors and the
backfill. One of 8 September made the preference lookup fail closed. The
rewritten history names those commits `f8aca4fc8c85c248a9c678fe72560a4c1ba5bd03`,
`8813758a6c4d22e61e82632f0b9dbde1a53f4669` and
`332f7a7732e4718804f8273dbfad6578b9cffbb0`.

**Licence.** Apache-2.0 since commit
`58507895c033441de284e90f4e702748d5cc6d56` of 21 October 2026, which replaced
the MIT text, added a NOTICE and changed the root manifest. The NOTICE says
*"Versions released before this change were published under the MIT License"*,
so every earlier commit keeps MIT terms. What Apache-2.0 adds over MIT is a
patent grant that terminates on patent litigation (§3), and duties to keep the
NOTICE and mark changed files (§4). Nothing in the tree is withheld from the
grant.

Four marks — `scope_enforced`, `tombstone`, `audit_log`, `human_review`.

## 2. Mental Model

A memory is a sentence a person wants every future conversation to start with.
It becomes one in one of five ways: the person types it, the regex sees a
request to remember, the model extractor returns a *the user…* line, the
backfill finds it in up to thirty past sessions, or the person approves a card
on which an agent task proposed it. Once a row is active and unexpired it is a
belief with no gradation for chat: the newest fifty are injected in full,
whatever the question. For an agent task the same rows are reordered by
relevance to the goal, so a sentence can fall below the token cap there and
not in chat.

It stops being one in two ways. The person deletes it, singly or all at once,
which flips `is_active`. Or it expires: rows the model extractor wrote carry an
`expires_at` 90 days out, and the listing query hides them after it. Nothing
supersedes a memory and nothing decays one in chat. A deleted or expired row
stays in the table, and the three automatic writers refuse any candidate that
matches it. The person can type the same sentence again in the tab, and an
agent can propose it again through `memory_save`, because neither of those
paths reads the removed rows.

Only the agent-task write waits. The regex and model extractors write active
rows that the next turn injects; the agent's sentence is held as a pending
approval until the task's owner, an assignee or an admin approves it, and is
then written as `explicit` with confidence 1.0.

```mermaid
%% caption: five writers feed one per-user table; the automatic writers check every row the user has had, deleted or expired; the agent's write waits on a person; chat injects the newest fifty and agent tasks a ranked set
flowchart TD
    POL{"resolveMemoryLearning<br/>stored false wins,<br/>failed lookup means off"}
    POL -->|"on"| ISO{"session bound<br/>to a knowledge Space?"}
    ISO -->|"no"| AUTO
    subgraph AUTO["automatic writers"]
        direction TB
        H["regex extractor<br/>every chat turn<br/>source explicit"]
        L["LLM extractor<br/>USER_MEMORY_LLM_EXTRACT off<br/>source candidate, 90-day TTL"]
        B["CLI backfill-memories<br/>dry run, source batch<br/>(reads no toggle)"]
        H ~~~ L ~~~ B
    end
    AUTO --> DD{"isDuplicateMemory<br/>newest 500 rows,<br/>deleted or expired too"}
    DD -->|"fresh, under cap"| R[("user_memories<br/>user_id · content · source<br/>is_active · expires_at")]
    DD -.->|"match: dropped"| X["no write"]
    T["settings tab<br/>cap 50, no dedup"] -->|"memory.created"| R
    M["agent memory_save<br/>dedup on active rows"] --> AC{"approval card<br/>owner, assignee<br/>or admin"}
    AC -->|"approved: explicit"| R
    AC -.->|"rejected or timed out"| X
    R -.->|"deleted and expired rows<br/>read back as tombstones"| DD
    R --> C["chat: newest 50<br/>active, unexpired,<br/>2,000 tokens"]
    R --> G["agent task: up to 200<br/>ranked by goal overlap<br/>x confidence x decay"]
```

## 3. Architecture

A monorepo: `apps/api` (Express), `apps/web` (Next.js), a CLI, Windows and
macOS desktop apps, an iOS app, a Rust coding client, a Discord bot, shared
packages, `db/` with an init schema and 220 SQL migrations, and twelve built-in
add-ons under `apps/api/addons/builtin`. The application runs under PM2;
PostgreSQL, Redis and the sandboxes run in Docker (Colima on macOS); models run
under vLLM or Ollama behind LiteLLM, with external providers routed per role.
Local and external models share one system-prompt assembler, so the memory
block reaches every provider at the same position.

The user memory is ten files in the API, one component in the web app and one
shell script:

- `db/migrations/034_user_memories.sql` and `126_user_memories_scope_metadata.sql`
  — the table, its partial index and the four metadata columns.
- `data/repositories/user-memory-repository.ts` (129 lines) — create, list
  active, list known, count active, soft delete, delete all, touch.
- `controllers/user-memories.controller.ts` (138) — the four routes under
  `/api/users/me/memories` and their audit calls.
- `services/chat-service/user-context-blocks.ts` (105) — the prompt block and
  the token cap.
- `services/chat-service/memory-policy.ts` (42) — the stored-preference rule.
- `config/memory-extraction.ts` (72) and `config/memory-metadata.ts` (50) — the
  switch, cap, regexes, line filter, dedup thresholds, extraction prompt,
  confidence table, TTLs and sensitive patterns.
- `services/chat-service/memory-extraction.ts` (172) and `memory-backfill.ts`
  (97) — the extractors, the dedup, the audit helper and the backfill.
- `services/agent-task/memory-rank.ts` (81) and `memory-save-tool.ts` (140) —
  the agent-task ordering and write tool.
- `apps/web/components/settings/memory-section.tsx` (175) — the tab, with
  badges for non-typed, sensitive and expiring rows.
- `scripts/memory-report.sh` (63) — row, source and tombstone counts, users
  with the toggle off, `memory.*` audit rows and the cap logs.

The knowledge-runtime add-on keeps a second, separate memory:
`knowledge_space_memories`, sentences a Space's writers type by hand, injected
into WebSocket conversations bound to that Space
(`addons/knowledge-runtime/chat-integration.ts:27-48`). It shares nothing with
`user_memories`. `apps/api/src/storage/memory-store.ts` is unrelated: an
in-process key-value store for rate limits and caches.

### Deployment and ergonomics

Nothing beyond the workspace's own stack. Postgres holds the table, the
REST routes need the workspace session, and the block costs two indexed
queries per turn — the preference and the rows. The regex extractor adds no
model call; turning the LLM extractor on adds one per user message on the
background request class. The store is readable with any SQL client and the
rows are the sentences themselves. The report script needs the Postgres
container and the application log on the same host.

## 4. Essential Implementation Paths

- **Policy.** `resolveMemoryLearning(userId, clientFlag)`
  (`memory-policy.ts:31-42`): guests are `false` without a query; otherwise
  `getPreferences` and `effectiveMemoryLearning` (`:22-25`) — a stored `false`
  wins, and a stored `true` or absent value yields unless the client sent an
  explicit `false`. A thrown lookup logs a warning and returns `false`
  (`:38-41`).
- **Explicit write.** `router.post('/')` (`user-memories.controller.ts:85-105`):
  `requireAuth`, a zod schema of `content` up to 2,000 characters with optional
  `ttlDays` and `scope`, `countActiveByUser` against fifty with a 400 above it,
  `repo.create(…, 'explicit', { scope, expiresAt })`, then `memory.created`
  with the scope, sensitivity and expiry (`:99`). No duplicate check.
- **Automatic write.** `message-pipeline.ts:396-408`: the policy, then
  `buildUserContextBlocks`, then — under the same result and when
  `isSessionMemoryIsolated` is false, which a thrown check makes true — a
  `void autoFormMemories(…)`. `autoFormMemories`
  (`memory-extraction.ts:124-172`) runs the regexes always and the model only
  when `llmEnabled`, and loads the active count and the known contents together
  (`:137-140`). Then, per candidate: over the cap counts a drop (`:147`), a
  duplicate is skipped (`:148`), a sensitive pattern is skipped (`:150`), and
  `repo.create` writes `explicit` for a regex hit or `candidate` with a 90-day
  expiry for a model line (`:152-155`). Saved rows produce one
  `memory.auto_created` entry without their text (`:164`).
- **LLM extraction.** `extractLLMMemories` (`:31-52`) wraps the message in
  `<extraction_target>` tags, asks for at most three durable facts each written
  as *the user…*, forbids answering the text, and keeps only lines matching
  `/^사용자(는|의|가)\s/u` (`config/memory-extraction.ts:26`).
- **Dedup.** `isDuplicateMemory` (`memory-extraction.ts:109-118`): normalised
  equality or containment, else a Jaccard overlap of crude-stemmed tokens at or
  above 0.75 (`config/memory-extraction.ts:34`), with the subject prefix, Korean
  particles and endings, and nineteen degree and frequency adverbs stripped.
- **Backfill.** `cli.ts` `backfill-memories <userId>` → `backfillUserMemories`
  (`memory-backfill.ts:32-97`): user messages per session for the newest thirty
  sessions, isolated sessions dropped (`:53-58`), `extractLLMMemories` per
  session at concurrency three, dedup against the known list and the batch
  (`:70-76`), `--dry-run` returning the fresh list; a real run writes `batch`
  rows up to the cap (`:84-85`) and awaits `memory.backfilled` (`:92`).
- **Agent write.** `createMemorySaveTools` (`memory-save-tool.ts:82-140`):
  absent unless `memory_write` is in `APPROVAL_FLOOR` (`:88`), and shown to
  the model only when the goal or a mid-task user instruction matches
  `MEMORY_SAVE_INTENT_PATTERNS`. `checkMemoryContent` refuses multi-line,
  instruction-shaped and secret-shaped text (`:42-51`); the guest, per-task
  cap, per-user cap and duplicate checks run before the card and again before
  the write (`:99-112`); an approved call writes `explicit` (`:130`) and
  `memory.agent_task_created` (`:133`).
- **Approval.** `requiresApproval` returns true for a `memory_write` call under
  every policy (`task-sandbox/approval-gate.ts:76`); `autoApproves` excludes
  floor calls (`:260-262`); the decision route checks that the caller is the
  owner, the assignee or an admin (`agent-task-approvals.routes.ts:35-40`) and
  calls `registry.approve` (`:196-210`).
- **Read.** `buildUserMemoryBlock` (`user-context-blocks.ts:40-70`):
  `listActiveByUser(userId, poolSize ?? 50)`, an optional `rank`,
  `capMemoriesByTokens` against 2,000 tokens with the first row kept regardless
  (`:23-33`), a numbered list under `## 🧠 User Memory (cross-conversation)`,
  and a fire-and-forget `touchAccessed`. Agent tasks call it from
  `agent-task/skill-block.ts:51-53` with a pool of 200 and
  `rankMemoriesForGoal`.
- **Delete.** `softDeleteForUser` and `deleteAllForUser`
  (`user-memory-repository.ts:102-118`), both an `UPDATE … SET is_active =
  FALSE` under `user_id`; the controller answers 404 with no audit for another
  user's row (`user-memories.controller.ts:113`).
- **Export and erasure.** `export.controller.ts:205-209` selects `content,
  source, is_active, accessed_at` with deleted rows included; a failed category
  is named in `_meta.failedCategories`. `user-manager.ts:505` deletes the rows
  inside the account-deletion transaction.
- **Schema.** `034_user_memories.sql`, `126_user_memories_scope_metadata.sql`;
  `020_drop_memory_documents.sql` and `046_drop_dead_tables.sql` for the
  predecessor.

## 5. Memory Data Model

```sql
id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
content TEXT NOT NULL,
source TEXT NOT NULL DEFAULT 'explicit' CHECK (source IN ('explicit','candidate','batch')),
is_active BOOLEAN NOT NULL DEFAULT TRUE, accessed_at TIMESTAMPTZ,
created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
-- 126
scope TEXT NOT NULL DEFAULT 'user', confidence REAL,
sensitivity TEXT NOT NULL DEFAULT 'normal', expires_at TIMESTAMPTZ
```

Scope is the user and only the user in every query. `scope` takes `user`,
`session` or `task` from the REST create, and appears in the `INSERT` and in no
`WHERE` clause; its own comment says the injection path *"reads only user"*. A
row a client stores as session-scoped is injected into every conversation like
any other. A custom agent shares the same block as every other conversation.

`source` is the provenance model, written as migration 034 defines it:
`explicit` for the tab, a regex hit and an approved agent write, `candidate`
for the model extractor, `batch` for the backfill. `confidence` is derived from
it — 1.0, 0.7 and 0.8 (`memory-metadata.ts:11-15`) — and is read only as a
multiplier in the agent-task ranking. `sensitivity` is set by six credential and
identifier patterns (`:28-35`); the tab shows it as a badge and no read path
filters on it. `expires_at` is the one metadata column a query reads: the
listing filters `expires_at IS NULL OR expires_at > NOW()`
(`user-memory-repository.ts:71`). `accessed_at` is written by `touchAccessed`
and read only by the export.

There is no version, no supersession, no validity window and no status beyond
`is_active`. One policy resolves a tension rather than avoiding it: an explicit
save whose content matches a sensitive pattern is stored and labelled, because
the person asked for it, while the automatic extractor drops the same
candidate (`memory-extraction.ts:150`).

The knowledge-Space table is `knowledge_space_memories(id, space_id, content,
created_by, created_at, updated_at, deleted_at)`, read and written only after
the service resolves the caller's read or write right on the Space
(`addons/knowledge-runtime/memories/service.ts:20-24`), with edit, a
`deleted_at` keyed on the row, and per-profile limits of 100 items, 2,000
characters and 1,500 injected tokens.

## 6. Retrieval Mechanics

There is no retrieval in chat. The block is the newest fifty active, unexpired
rows, whatever the query, truncated to 2,000 tokens by dropping the oldest when
the budget runs out; the cut is by recency and is logged
(`user-context-blocks.ts:60-62`). The same list goes into every turn at the
point the assembler reserves for per-user content, so the static prefix stays
cacheable (`external-system-prompt.ts:98-108`). The model has no tool to fetch
or search a memory.

Agent tasks reorder instead of search. `rankMemoriesForGoal`
(`memory-rank.ts:69-81`) scores each row as `(0.1 + relevance) × confidence ×
0.5^(age/180 days)`, where relevance is the share of the memory's tokens that
overlap the goal's after Korean suffix and English plural stripping
(`:57-63`); rows with any overlap sort first. It is on by default
(`AGENT_TASK_MEMORY_RANKING`), reads a pool of 200 rows, and is applied before
the same token cap. Because the active cap is fifty, the pool of 200 matters
only when an operator raises `USER_MEMORY_MAX_COUNT`.

The report script names the two numbers that would justify search — a
token-cap log line, or a median above twenty active rows per user
(`memory-report.sh:7-10`) — and its header records that the production table
held no rows on 6 September 2026.

## 7. Write Mechanics

The explicit path blocks on one insert. The extractors are `void`-called from
the pipeline before dispatch and never throw, so a memory formed from turn *n*
is in the table before turn *n + 1* is assembled; with the model extractor on,
the lag is its own call. The agent write blocks the task until a person decides
or the 30-minute approval timeout rejects it.

The regex extractor is the writer most likely to produce a row nobody meant.
Its first pattern accepts `기억하고 있어` (*are you remembering / do you
remember*) as well as *remember this*. I ran the pattern in Python against two
questions: *"내 생일 기억하고 있어?"* captures *"내 생일"* (*my birthday*), and
*"지난번에 말한 회사 이름 기억하고 있어?"* captures *"the company name I
mentioned last time"*. Each would be stored as `explicit`, with no expiry, and
injected into every later prompt. The project's own measurement, in the commit
message of `6eaedfa39f8229510657a23e8b5d83c939e2e2ea`, found zero regex hits
in 615 real user messages over ninety days.

The model prompt asks for *"user-specific facts that stay useful in the next
conversation"*, excludes one-off questions, time-dependent information and
answers, tells the model the tagged text is material and not a question, and
demands `NONE` when there is nothing. The line filter is the load-bearing
part: the config comment records a backfill dry run in which eight candidates in eleven
were answers to a geometry question (`config/memory-extraction.ts:20-25`).
It also means the extractor stores nothing not phrased in Korean with that
subject, whatever language the person writes in.

Dedup is normalised equality or containment, then token Jaccard at 0.75, with
measured restatements at 0.80 to 0.83 and opposing pairs at 0.33 to 0.67 in
the config comments (`:28-34`). Conflict is not represented: *I prefer Python*
and *I prefer Java* are two rows, both injected.

The gate differs by writer:

| Writer | Toggle | Space isolation | Tombstone | Sensitive text | Expiry | Audit |
| --- | --- | --- | --- | --- | --- | --- |
| Settings tab | n/a (the person) | n/a | no | stored, labelled | optional `ttlDays` | `memory.created` |
| Regex extractor | yes | yes | yes | dropped | none | `memory.auto_created` |
| LLM extractor | yes | yes | yes | dropped | 90 days | `memory.auto_created` |
| CLI backfill | no | yes | yes | stored, labelled | none | `memory.backfilled` |
| Agent `memory_save` | no | n/a | no (active rows) | refused | none | `memory.agent_task_created` |

### Operational cost

The explicit path is one insert and one audit write. The regex extractor costs
four regular expressions per user message and, on a hit, two queries. With
`USER_MEMORY_LLM_EXTRACT=true` every user message costs one more model call on
the background request class. No background pass exists. The read path costs
one preference query and one row query per turn and injects up to 2,000
tokens, unbounded by relevance in chat, behind the static prefix.

## 8. Agent Integration

The person's surface is the settings tab: a textarea with character and count
indicators, a list with a delete button per row, badges on rows the
extractors or the backfill wrote, on sensitive rows and on rows that expire,
a delete-all behind an in-app confirmation, and a limit message at fifty. A
separate tab per knowledge Space lists, edits and deletes that Space's
memories.

In chat the model's surface is the block alone: no tool, command or hook lets
it read or write a memory, and the `/remember` command the table comment
describes does not exist, as the repository header and migration 034 each
state. In an agent task the model gets `memory_save` when the goal, or an
instruction the person sends mid-task, asks to remember something; the card
shows the sentence in full, and a sentence the redaction patterns would mask
is refused before the card is shown, so what the person approves is what is
written. The toggle in the privacy settings is honoured from the stored
preference by the WebSocket chat, the REST chat and the agent-task prompt
block, and stops both injection and formation there.

Adapting the mechanism to another host is a table, a numbered list, a cap, a
stored boolean and, for an agent, one approval-gated write tool.

## 9. Reliability, Safety, and Trust

**Scope — awarded.** `user_id` on every query, from the session, with guests
excluded before the query is built; five queries asserted against a fake pool,
two routes through supertest. The knowledge-Space memory is scoped by
`space_id` after an authorization check on the Space.

**Tombstone — awarded, with its reach stated.** A deleted or expired row
stays, keyed on its content, and the regex extractor, the model extractor and
the backfill refuse a candidate that matches it by normalised text,
containment or token overlap. The reach is the newest 500 rows and a
paraphrase below 0.75 is a new sentence. The tab does no check, and
`memory_save` dedups against active rows only (`memory-save-tool.ts:107-108`),
so a deleted sentence can come back through either — in both cases with a
person's explicit act. One consequence follows from expiry: a model-detected
fact that expires after 90 days is refused by every automatic writer
afterwards, so the TTL ends a fact's injection and its re-learning at once.

**Audit — awarded.** Every writer of `user_memories` produces a `memory.*` row
in `audit_logs` with the actor and the row id or count, without the text. None
of the six actions has an alert severity (`config/audit-actions.ts:126-131`);
retention nulls the IP, user agent and actor details after ninety days and
keeps the row (`data/db-retention.ts:165-181`). The writes are fire-and-forget
and fail-open. Account deletion removes the rows inside a transaction whose
only audit entry is the admin's `user.deleted`; the Space memory writes no
entry.

**Human review — awarded, for the agent-task write.** A sentence an agent
proposes through `memory_save` waits in `agent_task_approvals` as pending
until the task's owner, its current assignee or an admin approves it over an
authenticated route. The floor holds under every approval policy, auto-approve
skips it, and an unattended run never approves it. No tool on
the agent's surface carries an approve verb. The regex and model extractors
write active rows that are injected before anyone looks, and the delete button
is the only way to disagree with one.

**No trust state.** `confidence` is a number that multiplies a ranking score,
and `source` is provenance read by a badge.

**No bitemporal axis.** `expires_at` is a retention deadline on the record,
not a time the fact held.

**No negative evaluation.** The closest cases sit beside a retrieval path, not
on one. `user-context-blocks.test.ts:29-40` asserts that one user's block omits
another's rows, but the exclusion is the mocked repository's;
`:52-63` asserts that a row past the token cap is omitted, which is a budget
cut. `export.controller.db.test.ts` runs against a real Postgres in CI and
asserts that a second user's export holds none of the first user's memory, a
scope boundary on a serialized projection. The rest are write-side: a
tombstoned sentence is not created, an isolated session's text never reaches
the extractor, a forged client `true` does not beat a stored `false`.

**Expired rows fill the cap invisibly.** `countActiveByUser` counts
`is_active = TRUE` without the expiry clause (`user-memory-repository.ts:94-100`),
while the tab lists through `listActiveByUser`, which hides expired rows. With
the model extractor on, a user's expired candidates count toward fifty and
cannot be deleted one at a time from the tab; the tab's create answers 400 at
a count the person cannot see. Delete-all clears them.

**Two writers skip the toggle.** The backfill reads no preference and writes
sensitive candidates with a label (`memory-backfill.ts:70-92`), and
`memory_save` reads no preference either. The first is an operator command;
the second asks the person on every call. Both write into the memory of a
user who switched long-term memory off.

**Data loss is in the history.** Migration 020 records the drop of the
predecessor's rows as a deliberate choice; the table has no backup path of its
own beyond the database's, and the export returns its rows, deleted ones
included.

## 10. Tests, Evals, and Benchmarks

CI runs Jest over the API, with `*.db.test.ts` files skipped in the unit gate
and run in a separate gate against a migrated Postgres. Thirteen files concern
the user memory. By my count of lines opening `it(` or `it.each(` they hold
101 cases:

- `memory-extraction.test.ts` (19) — regex extraction and a negative for an
  ordinary question; dedup pairs including opposing ones that must not match;
  the orchestrator through a mocked repository: regex hits stored as
  `explicit`, a tombstoned sentence not re-created, tombstones not counted
  against the cap, guests not written for; answer lines dropped by the model
  extractor. No case covers a question in the *do you remember* shape.
- `memory-extraction.audit.test.ts` (4), `user-memories.controller.test.ts`
  (7), `memory-policy.test.ts` (6), `user-memory-repository.test.ts` (4),
  `memory-metadata.test.ts` (5) — the audit actions, the routes, the toggle
  rule including the fail-closed lookup, the SQL text through a fake pool, the
  confidence and TTL rules.
- `user-context-blocks.test.ts` (10) — the block against a mocked repository:
  the user id passed through, the token cap, `touchAccessed` on injected rows
  only, the toggle and guest paths, the ranking hook and its fallback.
- `memory-backfill.test.ts` (2) and `memory-backfill-isolation.test.ts` (2) —
  the dry run, and isolated sessions withheld from the extractor, fail-closed.
- `memory-rank.test.ts` (10) and `memory-rank-evaluator.test.ts` (5) — the
  ranking rules, and a check that reversing the ranking lowers recall on the
  golden set.
- `memory-save-tool.test.ts` (22) and `memory-save-runtime.test.ts` (5) — the
  exposure rule, the content checks, the caps, the duplicate check, the audit
  without text, and through the task runtime a card under each policy and
  under auto-approve with nothing written before approval.

Nothing runs the prompt block, the repository or the dedup against a
database; the one real-database case that reads `user_memories` is the
export's. The expiry clause, the cap's handling of expired rows and the
knowledge-Space memory have no test that names them.

`eval:memory-rank` is the one evaluation: a golden set of 84 memories across
twelve topics and 20 task goals, each goal labelled by a person with the
memories it needs, scored as recall under the token cap at three budgets for
newest-first against the ranking (`evaluation/memory-rank-evaluator.ts`). It
measures what reaches the prompt, not what is kept out. No result file is
committed; the message of
`cceb2d609b9726314d86a66c871c821f4929f78a` reports recall rising from 69.7% to
98.8% at 2,000 tokens, from 59.1% to 68.0% at 1,000 and from 25.0% to 55.7%
at 500. The README's numbers concern model routing and say nothing about
memory. I ran no test and no evaluation.

## 11. For Your Own Build

### Steal

- **Gate the agent's memory write on a person, and keep the verb off its
  tools.** One write tool, exposed only when the person asked to remember, a
  card showing the exact sentence, and an approval route that checks who is
  calling.
- **Store the privacy toggle and let the client only tighten it**, with a
  failed lookup meaning off.
- **Let the duplicate check see what was deleted.** One query without the
  `is_active` filter, and a removed sentence stays removed through every
  automatic writer.
- **Fence the extractor's input and filter its output by shape**, and ship the
  dry run that showed why.
- **Write down the numbers that would justify search before building it.**

### Avoid

- **A count and a list that disagree on what is alive.** An expiry predicate
  on the list and not on the cap makes the cap fill with rows the person
  cannot see or remove.
- **An always-on regex that captures questions.** *Do you remember X* and
  *remember X* differ by one verb ending; a pattern that accepts both writes
  the person's question as their fact.
- **One gate per writer.** Toggle, tombstone, sensitivity and isolation are
  checked by different subsets of five writers; put them in one function every
  writer calls.
- **A scope column with a vocabulary and no predicate.** A row stored as
  session-scoped is injected everywhere.

### Fit

For a team that runs this workspace, the memory is a sane minimum: sentences a
person controls, injected in full behind a cacheable prefix, extraction an
operator has to choose, a stored toggle, a remembered delete, an audit row per
write and an agent write a person approves. It costs nothing to run.

It is not a memory to adopt on its own. It is about 1,000 lines inside a
192,000-line API, it does not search, and its tests are mocks on every path
that matters to recall. A team wanting memory that ranks for chat, reconciles
contradictions or holds more than fifty facts will build those parts.

## 12. Open Questions

- **Can an agent task reach the approval route?** The route accepts the
  user's session or an API key with the bridge scope. Whether a local-executor
  task can read the bridge's key from the person's machine was not traced.
- **What happens at the cap with the model extractor on?** The fifty-first
  fact is dropped and counted, and expired candidates keep counting; the report
  script's header names eviction as the policy the count is meant to gate.
- **Does the Korean-only line filter cost a non-Korean user anything?** A
  model that answers in the user's language returns lines the filter drops.
- **How far does 500 reach?** With a fifty-row active cap, a user needs 450
  deletions or expiries before the oldest tombstone falls out of the window.

## Appendix: File Index

| Path | Lines | What it holds |
| --- | --- | --- |
| `apps/api/src/services/chat-service/memory-extraction.ts` | 172 | Regex and LLM extractors, line filter, two-stage dedup, audit helper, orchestrator |
| `apps/api/src/services/agent-task/memory-save-tool.ts` | 140 | The agent-task write tool, its checks and its audit |
| `apps/api/src/controllers/user-memories.controller.ts` | 138 | List, create with cap, soft delete, delete all, audit calls |
| `apps/api/src/data/repositories/user-memory-repository.ts` | 129 | The seven queries, including the known-contents tombstone read |
| `apps/api/src/services/chat-service/user-context-blocks.ts` | 105 | The prompt block and its token cap |
| `apps/api/src/services/chat-service/memory-backfill.ts` | 97 | CLI backfill with dry run and Space isolation |
| `apps/api/src/services/agent-task/memory-rank.ts` | 81 | Goal relevance × confidence × decay ordering |
| `apps/api/src/config/memory-extraction.ts` | 72 | Switch, cap, regexes, line filter, dedup thresholds, prompt |
| `apps/api/src/config/memory-metadata.ts` | 50 | Confidence by source, TTLs, sensitive patterns |
| `apps/api/src/services/chat-service/memory-policy.ts` | 42 | The stored-preference rule and resolver |
| `apps/api/src/config/agent-task-skill-memory.ts:74-86,:161-182` | — | Ranking and `memory_save` settings |
| `apps/api/src/config/agent-task-approval.ts:41-69` | — | The approval floor |
| `apps/api/src/services/task-sandbox/approval-gate.ts:76,:260-262` | — | Floor calls always asked, never auto-approved |
| `apps/api/src/routes/agent-task-approvals.routes.ts:35-40,:196-210` | — | Who may decide, and the decision route |
| `apps/api/src/services/chat-service/message-pipeline.ts:396-408` | — | Policy, block and extractor call, behind Space isolation |
| `apps/api/src/services/chat-service/turn-integrations.ts:289-317` | — | `isSessionMemoryIsolated`, fail-closed |
| `apps/api/src/services/chat-service/external-system-prompt.ts:98-108` | — | Where the block lands in the system prompt |
| `apps/api/src/services/agent-task/skill-block.ts:51-53` | — | The agent-task call behind the same policy, ranked |
| `apps/api/src/controllers/export.controller.ts:205-209` | — | The data export of the table |
| `apps/api/src/data/user-manager.ts:489-505` | — | Hard delete on account erasure |
| `apps/api/src/config/audit-actions.ts:126-131` | — | The six `memory.*` actions, none alerting |
| `apps/api/src/addons/knowledge-runtime/memories/` | 132 | The per-Space memory repository and service |
| `db/migrations/034_user_memories.sql`, `126_user_memories_scope_metadata.sql` | — | The table, its metadata columns and history in comments |
| `apps/web/components/settings/memory-section.tsx` | 175 | The settings tab and its badges |
| `scripts/memory-report.sh` | 63 | The observability aggregate and its thresholds |
| tests: `memory-extraction.test.ts`, `memory-save-tool.test.ts`, `memory-save-runtime.test.ts`, `user-context-blocks.test.ts`, `memory-rank.test.ts` and eight more | — | 101 cases, listed in section 10 |

Searches behind the absence claims above, run from the repository root:

```sh
git grep -l -E 'buildUserMemoryBlock|listActiveByUser' -- '*.db.test.ts'   # none: no real-database test of the prompt block or the listing
git grep -l 'user_memories' -- '*.db.test.ts'                               # positive control: export.controller.db.test.ts, user-manager-delete-last-admin.db.test.ts
git grep -n -E 'WHERE.*scope|scope = [$]' -- apps/api/src/data/repositories/user-memory-repository.ts   # none: scope is written and never filtered
git grep -n 'sensitivity' -- apps/api/src/services/chat-service/user-context-blocks.ts apps/api/src/services/agent-task/memory-rank.ts apps/api/src/services/chat-service/external-system-prompt.ts   # none: no read path filters on it
git grep -c 'sensitivity' -- apps/api/src/data/repositories/user-memory-repository.ts   # positive control: 4
git grep -n -E 'listKnownContentsByUser|listActiveByUser' -- apps/api/src/services/agent-task/memory-save-tool.ts   # listActiveByUser only: the tool's dedup skips tombstones
git grep -n -E 'memoryLearning|resolveMemoryLearning' -- apps/api/src/services/chat-service/memory-backfill.ts apps/api/src/cli.ts apps/api/src/services/agent-task/memory-save-tool.ts apps/api/src/services/task-sandbox/runtime.ts   # none: backfill and memory_save read no toggle
git grep -n -E 'memoryLearning|resolveMemoryLearning' -- apps/api/src/services/agent-task/skill-block.ts   # positive control: lines 15 and 51
git grep -n 'isSensitiveMemory' -- apps/api/src/services/chat-service/memory-backfill.ts apps/api/src/services/chat-service/memory-extraction.ts   # memory-extraction.ts only: the backfill keeps sensitive candidates
git grep -n -i 'audit' -- apps/api/src/addons/knowledge-runtime/memories apps/api/src/addons/knowledge-runtime/routes.ts   # none: Space memory writes no audit entry
git grep -c -i 'audit' -- apps/api/src/controllers/user-memories.controller.ts   # positive control: 8
git grep -n -i -E "(name|NAME) *[:=] *'[a-z_]*approv" -- apps/api/src ':!*.test.ts'   # none: no agent tool named for approval
git grep -n -E "(name|NAME) *[:=] *'(ask_human|memory_save)'" -- apps/api/src ':!*.test.ts'   # positive control: two tool names
rg -n "'memory\." apps/api/src/config/audit-actions.ts                         # six memory actions, each with severity null
git ls-files | grep -i 'memory-rank'                                          # code, golden set and tests only: no result file
rg -n 'accessed_at' apps/api/src                                                # written by touchAccessed, read only by the export
rg -n 'memory-candidate|/remember' apps/api/src apps/web db/migrations/034_user_memories.sql   # comments saying it is unimplemented
rg -n 'memoryBlock' apps/api/src --glob '!*.test.ts'                            # one consumer in the prompt: external-system-prompt.ts, after the dynamic boundary
rg -n -i 'arxiv|bibtex|citation|doi' README.md docs                             # no paper: two hits, both about web-search citations
```

## History

**2026-12-16** — [`17c06792c70cf6944ada4cea717291c47b9de1e5`](https://github.com/openmake/openmake_llm/commit/17c06792c70cf6944ada4cea717291c47b9de1e5) — upstream rewrote its history to strip environment-specific strings, so the previous pin is no ancestor; its counterpart `d77eb1c12c49d2a66e443418ac5068ce510467d6` differs in 32 files, no memory path among them, and 4,893 commits lead here. One mark added, `human_review`, for the agent-task `memory_save` tool of 4 October 2026 ([section 9](#9-reliability-safety-and-trust)). The regex extractor lost its switch on 29 November 2026 and runs on every turn; it captures questions ([section 7](#7-write-mechanics)). Licence MIT to Apache-2.0 on 21 October 2026. Stale before this reading: the export defect, the unaudited extractors and the fail-open lookup were all fixed by 8 September, and the published line numbers predated migration 126. Missed until here: expired rows count against the cap. Screened: no auto-run surface, no build-time execution, eight unpinned surfaces, fourteen files inside the cooldown; nothing installed or run.


**2026-09-16** — [`1a4089d78b9877adbc19b0a8d7813e22d5fd4328`](https://github.com/openmake/openmake_llm/commit/1a4089d78b9877adbc19b0a8d7813e22d5fd4328) — re-read at a commit dated 16 September 2026, 120 commits past the previous pin. All three marks re-tested and held. The tombstone is now pinned by two committed tests rather than one: the repository test asserts that `listKnownContentsByUser` carries no `is_active` filter, and the extraction test drives a previously deleted sentence through the auto-extraction path and asserts it is not written back. The memory row gained `scope`, `confidence`, `sensitivity` and `expires_at`, with the expiry enforced on the listing query and the audit line widened to carry all three; `scope` is written and no read filters on it, which its own comment is candid about. Screened before reading, from a full clone: no auto-run surface, one build-time execution point, eight unpinned dependency surfaces and nine dependency files inside the seven-day cooldown. Nothing was installed, built or run.

**2026-09-07** — [`9ffeca8c4c2bbad08864257ebb40b9998270ec52`](https://github.com/openmake/openmake_llm/commit/9ffeca8c4c2bbad08864257ebb40b9998270ec52) — re-pinned sixteen commits on, releases 1.46.0 to 1.49.0. Commit `0e62e475` of 7 September 2026, whose message and code comments name this atlas's 6 September reading as the source, moves the GDPR export to the live `user_memories` columns with tombstoned rows included and a `_meta.failedCategories` list, audits automatic extraction and the backfill as `memory.auto_created` and `memory.backfilled`, and adds tests for the prompt block, the export and the audit; `9ffeca8c` fixes two more old column lists the same export had for skills and custom agents. The `audit_log` evidence widens to the extractors; `negative_eval` stays withheld because the prompt-block isolation case runs against a mocked repository, so the exclusion it asserts is the mock's. The tombstone, the scope predicate and the policy did not move; three marks stand. Screened before reading: nine manifests inside the seven-day cooldown, nothing installed or run.

**2026-09-06** — [`bca0967b948147464284b1bb7d857e25f731295a`](https://github.com/openmake/openmake_llm/commit/bca0967b948147464284b1bb7d857e25f731295a) — re-read at the head of `main`, eight commits past `ed74251e`, all dated 6 September 2026 in the maintainer's timezone: five substantive commits and three release commits, `1.45.0` to `1.45.2`. Screened first: the same shape as the previous reading — no auto-run surface, one build-time execution path, eight unpinned surfaces, eight files inside the seven-day cooldown — so nothing was installed and no test was run. The first commit, `2536b077`, names *"Agent Memory Atlas external review (2026-09-06, against ed74251e)"* as its source and addresses every finding the previous entry lists: the toggle is resolved from the stored preference by a new `memory-policy.ts`, deleted rows are read back as tombstones by the extractors and the backfill, `source` is written as the schema defines it, and the tab's creates and deletes are audited; the commits after it add a boundary tag and a line filter to the LLM extractor, token-overlap dedup with measured thresholds, a source badge in the tab, a cap-drop log, a report script and 36 tests. Two marks added, `tombstone` and `audit_log`, each with its reach stated in section 9. Three things the previous reading had wrong or missed, all present at the earlier pin: it said the block was *prepended* to the system prompt where a prefix cache would be invalidated, and the assembler had placed it after the static blocks at a boundary reserved for exactly that purpose — a claim about position was made from the block builder rather than from the file that assembles the prompt; it described the toggle defect as the WebSocket handler trusting the client, and the REST chat path never read the flag at all while agent tasks built the block for every non-guest — the upstream commit found both, and following `buildUserMemoryBlock` to each of its callers would have found them first; and it did not read the data export, whose query names the columns of the table dropped in May 2026 and returns nothing — following the table name past the memory's own files would have found it. The verdict is unchanged in kind and narrower in its risks.

**2026-09-06** — [`ed74251e8d463eaf9d461bbde8023585c7ad29b3`](https://github.com/openmake/openmake_llm/commit/ed74251e8d463eaf9d461bbde8023585c7ad29b3) — first reading, at the head of `main`. Screened first: no auto-run surface, one build-time execution path, eight unpinned surfaces (three package manifests without lockfiles and a vendored MCP server among them), and eight files inside the seven-day cooldown, so nothing was installed and no test was run. One mark, `scope_enforced`; `tombstone`, `trust_state`, `audit_log`, `human_review`, `negative_eval` and `bitemporal` each looked for and each absent. The findings recorded were the inverted `source` labels, the client-read toggle, and an untested read path.
