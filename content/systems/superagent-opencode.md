---
title: "SuperAgent-OpenCode"
eyebrow: "Task-focused coding memory"
description: "A coding agent follows links from the current task and can reopen archived tool output after OpenCode compacts the conversation."
root: ../..
page_kind: system
source_name: "byjameson/SuperAgent-OpenCode"
source_url: https://github.com/byjameson/SuperAgent-OpenCode
archive_name: "byjameson--SuperAgent-OpenCode"
revision: f6cb3adfda58ec4929ad8335b3952e25da9b1bc3
revision_url: https://github.com/byjameson/SuperAgent-OpenCode/commit/f6cb3adfda58ec4929ad8335b3952e25da9b1bc3
analyzed_at: 2027-01-01
licence: "MIT"
size: "10,687 lines across 45 TypeScript files in src/, including 8,303 in the core and OpenCode adapter"
activity: "21 commits by 1 author from 31 December 2026 to 1 January 2027"
tests: "100 top-level test declarations in 16 TypeScript files. I read the tests and benchmark results without running SuperAgent."
capabilities: "trust_state, scope_enforced, audit_log, negative_eval"
capability_evidence:
  trust_state: "Invalidation of a structured decision | src/core/memory.ts:366-374, :484-489, src/core/retrieval.ts:106-113, tests/memory.test.ts:108-134 | The memory tool can invalidate a decision with a reason. The row loses its pin and default search and prompt assembly admit active rows alone. | A visible id can reopen the row. A stale verification label reduces rank and leaves the record eligible."
  scope_enforced: "Structured memory search and direct id reads | src/core/tools-service.ts:135-155, src/core/memory.ts:100-120, :455-480, src/core/retrieval.ts:80-90 | The service binds the project and session to the read. SQL and isMemoryVisible require a matching project and check session and branch for session rows. | Global rows also need the project. Archive references have a different boundary and a local database owner can read the file."
  audit_log: "Structured memory revisions on the application write path | src/core/schema.ts:117-126, src/core/memory.ts:163-174, :286-291, :328-361, src/core/checkpoint.ts:133-155, tests/verification-checkpoint.test.ts:115-139 | Each insert starts version 1. Each changed record gets a new numbered snapshot with actor, reason, time and source message id. Rollback adds a version and preserves the intervening edit. | The writer uses INSERT OR REPLACE with a fresh version key. Append discipline depends on the writer. Usage counters change in place and the separate metrics log can be pruned."
  negative_eval: "Mixed-scope retrieval by id through memory_search | tests/isolation.test.ts:11-24 | The test requests 4 real ids and requires exactly the caller's project fact and session note. Returning either foreign row or dropping both controls fails. | This checks id selection. It does not measure free-text recall or erasure after correction."
stack_storage: "sqlite"
stack_retrieval: "lexical, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Agent-written decisions, constraints, tasks and facts with links, plus a prompt journal and separate message and tool archives"
  storage: "Local SQLite with FTS5, version snapshots, file hashes and checkpoints"
  retrieval: "Focused task with one-hop links, goals, guardrails and lexical hits. OpenCode compaction broadens the selection. History returns references and line ranges"
  write: "Synchronous memory tool operations. Hooks journal prompts and archive results. Active records deduplicate by normalized content within project, scope and branch"
  update_delete: "Update adds a version. Invalidate, supersede and archive leave the row addressable. Rollback restores selected fields. Optional pruning removes archive and metric rows"
  scoping: "Project predicate even for global records. Session rows also match session and branch. Archive search can span a project"
  integration: "OpenCode plugin and CLI, DeepSeek Harness plugin, Codex and Claude Code hooks and MCP servers"
  background: "Idle verification and proactive compaction in OpenCode. Optional retention on open. The main agent writes durable claims"
  trust: "Invalidation excludes a record from default recall. Source role governs pins. Stale and disputed labels reduce rank"
  strengths: "A task can bring in its file neighbours while an incidental match can bring in only explicit links. Compaction retains handles to prior work"
  risks: "A computed tool reference can outlive or precede the stored output. Ingest, indexing and line retrieval have different limits"
---

## 1. Executive Summary

SuperAgent-OpenCode gives a coding agent project notes it can revise across sessions and an archive it can consult after compaction. Its strongest idea is to follow different links depending on why a note matched. Its weakest promise is lossless recall. A tool result can acquire an archive reference before the archive accepts any text.

[Why SuperAgent](https://github.com/byjameson/SuperAgent-OpenCode/blob/f6cb3adfda58ec4929ad8335b3952e25da9b1bc3/docs/WHY_SUPERAGENT.md) makes 3 claims worth separating. The core can select notes and reconstruct context locally without an embedding service or a second model. The host can send those notes to its configured provider. Recovering a detail depends on what survived capture and what the tool can return.

## 2. Mental Model

A record of a command's output and a decision about what to do next have different authors. The adapter saves the output. The main agent decides whether to write a decision and which source to cite. The decision defaults to active and the next session in the project can use it (`src/core/tools-service.ts:68-105`, `src/core/memory.ts:230-247`).

**A changed file and a reversed decision have different effects.** If verification finds a changed file, it can mark a linked note `stale`. The model can see the warning and the note together. If the agent invalidates the decision, the store clears its pin and default search and prompt assembly exclude it (`src/core/verification.ts:123-137`, `src/core/memory.ts:366-374, 484-489`, `src/core/retrieval.ts:106-113, 430-438`).

The `trust_state` mark rests on that invalidation. The field called `trust` names the source's authority. The separate `verification` field can change rank. Neither a source label nor a high score can put an invalidated decision back into the default result.

```mermaid
%% caption: How a project decision can survive a stale file, leave default recall and return under a new id
flowchart TD
    A["Agent saves a decision"] --> B["Active project note"]
    B --> C["File changes"]
    C --> D["Verifier marks it stale"]
    D --> E["Eligible for recall<br/>with a warning"]
    B --> F["Agent reverses<br/>the decision"]
    F --> G["Invalidated and unpinned"]
    G --> H["Excluded by default<br/>readable by id"]
    H --> I["Agent saves the<br/>same words again"]
    I --> J["New active id if no<br/>active duplicate exists"]
```

## 3. Architecture

The package targets Node.js 24 or later. `opencode plugin add superagent-opencode` loads the packaged adapter through `./server` after restart. The core uses Node built-ins and opens `~/.superagent/engine/memory.db` by default. An existing legacy directory or a configured data directory can change that path (`package.json`, `src/core/config.ts:347-357`, `src/core/engine.ts:114-128`).

SQLite provides FTS5, transactions and local inspection. The synchronous wrapper requests WAL for a disk database and sets a 5-second busy timeout. Writers start with `BEGIN IMMEDIATE`. Store and search work offline. The CLI backs up the database with `VACUUM INTO` and offers an encrypted export (`src/core/db.ts:31-44, 84-108`, `src/core/engine.ts:156-160`, `src/cli.ts:334-356`).

## 4. Essential Implementation Paths

| Start | Follow the operation |
| --- | --- |
| OpenCode accepts a prompt | `src/adapters/opencode/index.ts:559-577` journals the message and creates a checkpoint for a new admission. `src/core/journal.ts:106-129` looks up the message id first. |
| Agent saves or corrects a note | `src/core/tools-service.ts` normalizes the batch. `MemoryEngine.applyMemoryOps` binds the caller and checks the operation. `MemoryStore.applyOne` dispatches it (`src/core/engine.ts:273-490`, `src/core/memory.ts:609-655`). |
| OpenCode prepares a request | `src/adapters/opencode/index.ts:600-705` archives the input and calls `compileContext`. `src/core/engine.ts:496-565` builds the memory block and hands the request to `src/core/context.ts`. |
| OpenCode compacts | `buildCompactionSummary` assembles the replacement and the hook sets `ev.result` (`src/adapters/opencode/index.ts:118-201, 845-889`). |
| Agent reopens a source | `MemoryToolService.history` resolves the memory, tool or message reference through `ArchiveStore` (`src/core/tools-service.ts:178-222`, `src/core/archive.ts:174-188, 397-435`). |
| Session goes idle or reverts | The adapter calls `verify` or `rollbackForRevert`. The latter calls `CheckpointManager.rollback` (`src/adapters/opencode/index.ts:924-943, 1139-1162, 1265`). |

## 5. Memory Data Model

`memories` holds the current text, category, content hash, importance, confidence, pin, status, provenance and links. `memory_file_refs` ties paths to hashes at write time. `memory_versions` keeps a snapshot per memory id and version. The timestamps date edits. They give no separate interval for when the decision applied in the project (`src/core/schema.ts`, `src/core/memory.ts:163-187`).

**Even `global` has a project boundary.** OpenCode uses the host project id or a hash of the normalized directory. `buildFilter` applies the project predicate before admitting project and global rows or the caller's session rows. `isMemoryVisible` makes the corresponding decision for ids, including the branch check for session records (`src/adapters/opencode/index.ts:84-91`, `src/core/memory.ts:100-120, 455-480`).

`history` has a wider reach within that project. Search defaults to the session when supplied, and `session_scope: "project"` widens it. Retrieval by tool reference checks the project directly. A session-scoped note and the log it cites therefore have different audiences (`src/core/tools-service.ts:178-222`).

## 6. Retrieval Mechanics

**A matching filename buys more context for the current task than for a search hit.** The focused selector starts with up to 500 active records ordered by pin, importance and update time. It takes pins first. Its default budget is 40 records and 1,500 estimated tokens. Pins in that pool can exceed both limits and trigger an overflow warning (`src/core/memory.ts:570-582`, `src/core/config.ts:235-245`, `src/core/retrieval.ts:106-151`).

1. The core accepts an explicit task id. The OpenCode context hook passes the latest user text, file hints and error text. Without a task id the selector prefers the latest `In Progress` record in the pool, then a pending task with token overlap. With no usable query tokens it can take a pending task by importance.
2. Follow explicit `relatedIds` in either direction, then the same `taskId`, then up to 4 neighbours sharing files per seed. Goals and trusted guardrails compete for the remaining space.
3. Add automatic hits. Only explicit links expand from these hits. Without a task seed, up to 5 high-importance notes outside the task groups can fill gaps (`src/adapters/opencode/index.ts:694-704`, `src/core/retrieval.ts:175-306`).

That distinction keeps a match on a common file from importing another task's backlog. It also makes an abandoned `In Progress` marker expensive. A new request can match another task and still lose the first places in the block.

For keyword lookup, `autoRetrieve` takes up to 16 meaningful terms and checks overlap again after search. `MemoryStore.search` joins prefix terms with OR and takes up to 80 FTS5 candidates, with a `LIKE` fallback. BM25 magnitude, importance, recency, pins, verification and authority contribute to the score (`src/core/retrieval.ts:402-422`, `src/core/memory.ts:87-97, 510-568, 676-700`).

The automatic limit of 8 includes pins and focused records that the caller has selected. If 8 of those appear in the initial 60-row pass, they can consume the allowance before a new keyword hit gets in (`src/core/retrieval.ts:153-174, 363-419`).

## 7. Write Mechanics

A successful insert is searchable when the tool returns. The caller waits for SQLite, including the FTS update, file references and first version. `memory` accepts up to 50 operations. The engine loops over them and passes single operations to `applyBatch`, so a failed item can follow a committed one (`src/core/tools-service.ts:68-105`, `src/core/engine.ts:294-490`, `src/core/memory.ts:257-293, 594-618`).

The tool chooses project scope when omitted. Calling `MemoryStore.insert` directly with a session id defaults to session scope. Deduplication compares lowercased, whitespace-normalized text against active records in the same project, scope and branch. A repeated sentence under a different task can return the existing record without adding the new task link. After invalidation the hash is free for reuse. There is no rejected-value tombstone on this path (`src/core/ids.ts:11-18`, `src/core/memory.ts:199-228`).

**Rollback adds to the audit.** Each changed row increments its version and saves the resulting snapshot with time, actor, reason and source message id. Rollback uses that same update path. `writeVersion` uses `INSERT OR REPLACE`, so the fresh key supplied by the writer is what keeps history append-only. The schema permits replacement on key reuse (`src/core/memory.ts:163-174, 328-361`, `src/core/checkpoint.ts:107-155`).

A checkpoint is selective. `scopeRecords` asks for 5,000 project/global and 5,000 session rows. `MemoryStore.list` clamps each call to 500. Rollback compares the snapshot to live rows, including shared project notes, without checking which session made the edit. The restore patch omits `trust` and `taskId`. A fork copies session records with fresh ids and empty `relatedIds` (`src/core/checkpoint.ts:58-72, 107-174, 214-244`, `src/core/memory.ts:570-582`).

The ongoing work is verification. OpenCode throttles idle checks to a default interval of 20 seconds. The verifier can update stale records and open issues. I found no scheduled rewrite of the whole memory store in the core or adapters (`src/core/config.ts:297-302`, `src/adapters/opencode/index.ts:924-943`, `src/core/verification.ts:121-201`).

## 8. Agent Integration

OpenCode binds `memory`, `memory_search` and `history` to the project. Its context hook appends the changing block as a final user-role message. The default `audit` mode preserves the host system prompt (`src/adapters/opencode/index.ts:752-756, 1022-1055`, `src/core/prompt-optimizer.ts:167-202`).

While the request fits, the compiler defers new compression of old tool results. The engine saves up to 400 compressed ids per session. Keeping those results short when the budget grows avoids changing the cached prefix a second time (`src/core/context.ts:148-224`, `src/core/engine.ts:586-596`).

**Compaction changes the selection rule.** `buildCompactionSummary` switches from `focused` to `all` under the memory budget. It adds up to 5 user requests, 5 tool summaries with references, 4 archived messages and 8 open issues. A fact left out during normal work can enter the conversation here. Even an empty note store can yield a useful tool reference (`src/adapters/opencode/index.ts:118-201`).

The hook replaces the native summary by default. `compaction.replaceNative: false` lets the host summarize, and reconstruction errors allow native fallback by default. `compaction.proactive` separately controls asking the host to compact as archived history grows (`src/core/config.ts:289-296`, `src/adapters/opencode/index.ts:460-483, 845-889`).

The other adapters have narrower roles. Codex records compaction events and Claude Code supplies instructions to the summarizer. Both can inject notes on session start and expose tools over stdio MCP. DeepSeek Harness registers a system context block and can shorten large tool results after execution (`src/adapters/codex/index.ts:178-207`, `src/adapters/claude/index.ts:273-302`, their sibling `mcp-server.ts` files and `src/adapters/deepseek-harness/index.ts:210-282`).

## 9. Reliability, Safety, and Trust

### What an archive reference guarantees

**The adapter computes the reference before it knows the write succeeded.** `analyzeMessages` derives it from session and call ids. `archiveMessages` returns that analysis when archiving is disabled and catches storage errors. `compressionFor` accepts the id as enough to make a smaller note. The check for dropping an entire protocol group separately requires archive coverage (`src/adapters/opencode/messages.ts:241-258, 334-348`, `src/adapters/opencode/index.ts:327-332, 398-404`, `src/core/context.ts:98-123, 165-180`).

Even on a successful write, 3 limits govern whether a detail comes back.

| Stage | OpenCode defaults and consequence |
| --- | --- |
| Save | `maxToolOutputBytes` defaults to 2,000,000. `truncateText` uses JavaScript string length and slicing, so the unit is UTF-16 code units. A truncation notice replaces the tail before SQLite sees it (`src/core/config.ts:303-312`, `src/adapters/opencode/index.ts:78-82, 353-364, 1107-1116`). |
| Find | FTS indexes the first 500,000 code units. A `LIKE` scan can find later text if the combined FTS search returned zero hits (`src/core/archive.ts:114-121, 213-217, 353-393`). |
| Read | `history retrieve` accepts line ranges for tool results and caps the selected text at 6,000 characters by default. A single long line cannot be paged by character offset. The serialized tool reply has its own 8,000-character cap (`src/core/archive.ts:174-188`, `src/core/tools-service.ts:57-66, 186-210`, `src/core/config.ts:314-321`). |

A secret redactor is optional and off by default. The engine passes it to the archive and memory store, while `MessageJournal` receives the database directly. Treat the journal and backups as sensitive even with redaction enabled (`src/core/engine.ts:117-127`, `src/core/journal.ts:106-157`).

### What verification verifies

A model can cite a user message to obtain user attribution. Rewriting trusted content through the model update path downgrades and unpins it. The initial check establishes the source role and project compatibility. Whether the note accurately states the user's decision remains a judgement for the agent (`src/core/engine.ts:205-250, 369-400`).

Two distinct hashes in a trusted, pinned instruction category can trigger a conflict even when the rules are compatible. The same agent can resolve issues with `repair`. Its update and supersede actions require a resolvable evidence id. Invalidation and archival can close issues without one. There is no independent human review step here (`src/core/verification.ts:157-177, 217-307`, `src/core/tools-service.ts:230-240`).

**Pruning metrics can change which repairs succeed.** The default limit is 3 repairs per memory id. `countRepairs` counts retained `memory_repair` events. Pruning those events reduces the count while leaving the version history in place. Archive and metric caps default to unlimited and can run on open when configured (`src/core/verification.ts:204-229, 299-307`, `src/core/maintenance.ts:106-149`, `src/core/engine.ts:128-150`).

## 10. Tests, Evals, and Benchmarks

I read the tests and recomputed the following comparisons from the committed JSON. I did not run the plugin, its tests or the provider benchmarks. I found no project paper in the tree.

**A negative test with a control.** The caller requests 4 ids. The assertion requires exactly its project fact and its session note, excluding a different project and a different session. Returning nothing fails. A separate test keeps the auth task and its decision in the prompt, excludes a billing fact, then requires that fact in the compaction summary (`tests/isolation.test.ts:11-24`, `tests/task-focus.test.ts:373-414`).

**Task selection.** I summed the 8 rows in [the offline comparison](https://github.com/byjameson/SuperAgent-OpenCode/blob/f6cb3adfda58ec4929ad8335b3952e25da9b1bc3/benchmark/results-task-focus.json). The estimated memory block fell from 7,624 tokens across those turns to 2,065 with focus enabled, a 72.9% reduction. The harness marks the correct task `In Progress` before each turn and supplies its title and file. That measures the size of the selected block given a correct task marker. Finding the right task in a neglected backlog is a separate question (`benchmark/task-focus-ab.ts:258-310`).

**Cross-session memory.** In `benchmark/results-real-api-cross-session-recall-{1..5}.json` the plugin recovered all 3 generated facts in a fresh session in 5/5 runs. The baseline answered `UNKNOWN` each time. The task explicitly asks for a project memory write, clears OpenCode's store between turns and checks the answer for the expected strings. It measures prompted persistence. It leaves the decision to save an unsolicited fact untested (`benchmark/real-api-ab.mjs:403-430, 959-971`).

**Native compaction.** The [comparison](https://github.com/byjameson/SuperAgent-OpenCode/blob/f6cb3adfda58ec4929ad8335b3952e25da9b1bc3/docs/BENCHMARK_NATIVE_COMPACTION.md) repeats one line-100 code in a deleted file with a simulated 12,000-token context. I counted the second-turn recovery check in the 4 reported runs on `deepseek-v4.1-flash-1214`.

| Result file suffix under `benchmark/results-real-api-` | Native recovered | Plugin recovered | Plugin `compaction_replaced` events |
| --- | --- | --- | --- |
| `compaction-recall.json` | Yes | Yes | 2 |
| `compaction-recall-2.json` | No | Yes | 2 |
| `compaction-vs-native-1.json` | No | Yes | 1 |
| `compaction-vs-native-2.json` | Yes | Yes | 2 |

The plugin recovered the code 4/4 times. Native OpenCode recovered it 2/4 times and exited on turn 2 in the other runs. Each plugin run records 1 auxiliary request. The proxy classifies requests by the presence of tools. The assertion allows up to 1 auxiliary request on the assumption that it generated the title. It cannot identify the purpose of that call (`benchmark/proxy-provider.mjs:143-161`, `benchmark/real-api-ab.mjs:469-500, 776-804`).

In the last pair, prompt tokens fell from 36,650 to 32,180 (12.2%), uncached prompt tokens fell 85.0% and peak main request characters fell 47.1%. Completion tokens rose 14.8%. The plugin made 6 main calls against 5.

**The experiment changes the system prompt too.** Both January runs record `plugin` mode, which replaces the host prompt. The package defaults to `audit`. The December pair omits that setting from the results. The measurements cannot isolate the savings from compaction alone (`benchmark/real-api-ab.mjs:609-633, 673`, `src/core/config.ts:262-269`).

**Request rejection.** The [separate recovery run](https://github.com/byjameson/SuperAgent-OpenCode/blob/f6cb3adfda58ec4929ad8335b3952e25da9b1bc3/benchmark/results-real-api-archive-recall-2026-12-31.json) records an HTTP 400 on a 43,310-character baseline request against a local 42,000-character ceiling. The plugin passed 4/4 checks including the deleted log's code. Both arms show `rejectedRequests: 0` because that counter counts budget refusals. The size rejection appears in `errors` and `failedRequests` (`benchmark/proxy-provider.mjs:174-207`, `benchmark/real-api-ab.mjs:823-824`).

I would put a unique marker beyond each archive limit, include a competing FTS hit and require retrieval of the marker through the tool. A second case should make the archive write fail and check that the outgoing request keeps the original result.

## 11. For Your Own Build

### Steal

Give the current task a wider set of links than an incidental keyword hit. Test both against a shared file with an unrelated task attached. Keep a positive control for the decision that must travel with the task.

### Avoid

Do not issue a recovery promise from a computed id. Have the archive return a receipt with the retained length and a way to page by offset. Decide whether to compress only after inspecting that receipt.

### Fit

This fits a developer who wants project continuity on one machine and can maintain hooks as the host evolves. A team relying on complete logs for incident reconstruction needs a separate retention policy and a tested export path. Sharing the database also calls for a decision about who may roll back a project edit.

## 12. Open Questions

- How much of the measured prompt saving survives with both arms preserving the same host prompt?
- In a project with concurrent sessions, should reverting a prompt restore a shared decision that a teammate changed after the checkpoint?
- How often does the agent follow a reference successfully when one output line exceeds the retrieval cap?

## Appendix: File Index

| Concern | Files |
| --- | --- |
| Storage and mutation | `src/core/db.ts`, `schema.ts`, `memory.ts`, `ids.ts`, `checkpoint.ts` |
| Search and assembly | `src/core/retrieval.ts`, `archive.ts`, `context.ts`, `token.ts`, `prompt-optimizer.ts` |
| Capture and upkeep | `src/core/engine.ts`, `journal.ts`, `verification.ts`, `maintenance.ts` |
| Integration | `src/core/tools-service.ts`, `src/adapters/opencode/index.ts`, `messages.ts`, `dist/adapters/opencode/index.js` |
| Tests and measurements | `tests/isolation.test.ts`, `memory.test.ts`, `task-focus.test.ts`, `verification-checkpoint.test.ts`, `benchmark/real-api-ab.mjs`, `benchmark/proxy-provider.mjs` |

### Recorded Searches

From the repository root at the pinned revision I used these searches across tracked files.

```sh
git grep -niE 'tombstone|rejected_value|reject(ed)?[_ -]?hash|valid_from|valid_to|validFrom|validTo|bitemporal|approve|human.review|adjudicat|denylist|reject(ed)?[_ -]?value|valid_until|effective_at' -- .
git grep -lE 'memory_versions|memory_write|memory_update|invalidated|disputed' -- .
git grep -nE 'memory_versions|UPDATE metric_events|DELETE FROM metric_events' -- .
git grep -inE 'fetch\(|node:(https?|net)|XMLHttpRequest|embeddings?|setInterval\(|telemetry|chat.completions' -- .
git grep -nE 'setTimeout\(|setInterval\(|cron|[cC]onsolidat|summariz|summaris|schedule' -- .
git grep -nE 'archiveMessages: false|archiveId|coverageOk|hasArchivedMessage' -- .
git grep -inE 'maxToolOutputBytes|historyRetrieveMaxChars|line_start|char_offset|byte_offset' -- .
git grep -inE 'arxiv|bibtex|@article|@misc|citation|doi[.:/]|leaderboard' -- .
```

## History

**2027-01-01** — [`f6cb3adfda58ec4929ad8335b3952e25da9b1bc3`](https://github.com/byjameson/SuperAgent-OpenCode/commit/f6cb3adfda58ec4929ad8335b3952e25da9b1bc3) — first reading. [Invalidation](#2-mental-model), [scoped reads](#5-memory-data-model), [mutation history](#7-write-mechanics) and [negative retrieval tests](#10-tests-evals-and-benchmarks) earned marks. I screened the checkout before reading it. The screen found 0 auto-run surfaces, 0 build-time execution points and 1 manifest with floating development ranges. Both npm files were inside the 7-day cooldown. I installed and ran nothing from the checkout.
