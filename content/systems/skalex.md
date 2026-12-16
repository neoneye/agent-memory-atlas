---
title: "Skalex"
eyebrow: "An in-heap JavaScript document database with a per-session episodic memory class"
description: "A zero-dependency JavaScript document database whose agent memory is one embedded collection per session, recalled by cosine scan and compacted by an LLM summary."
root: ../..
page_kind: system
source_name: "TarekRaafat/skalex"
source_url: https://github.com/TarekRaafat/skalex
archive_name: "TarekRaafat--skalex"
revision: 430e81803b436b7a7bddfdf980d71c5bdc418a6c
revision_url: https://github.com/TarekRaafat/skalex/commit/430e81803b436b7a7bddfdf980d71c5bdc418a6c
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with package.json; no rider"
size: "9,245 lines of JavaScript in 58 files under src; the memory is src/features/memory.js (206 lines) over src/engine/collection.js (1,515) and the changelog in src/features/changelog.js (116)"
activity: "222 commits from 20 May 2023 to 7 September 2026, all by Tarek Raafat under three author names; version 4.0.0-alpha.7"
tests: "61 Vitest files under tests/unit, tests/integration and tests/conformance, 21 cross-runtime smoke files and 3 type-test files; the memory has tests/unit/memory.test.js and tests/integration/memory-compression.test.js. The README states 1,164 tests. None run for this report"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "Memory.history across two sessions, and after compression | tests/unit/memory.test.js:84-93, tests/integration/memory-compression.test.js:21-27 | session A remembers one entry, A's history is asserted to hold it and session B's history to hold nothing; after compress with keepRecent 0, history is asserted to equal exactly the summary, so the two originals are excluded from a populated read. Limits: the isolation case reads history, not recall, across a physical partition; no case asserts that a forgotten or soft-deleted memory stays out of recall, and the forget case at :68-75 passes on an empty result | tests/unit/memory.test.js:84-93"
stack_storage: "files, sqlite"
stack_retrieval: "vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A text document in a per-session collection: the text verbatim, sessionId, createdAt and updatedAt, and an inline _vector; a compression summary is the same shape with compressed true"
  storage: "Every collection in the process heap, persisted whole per collection through an adapter: deflated JSON files by default, or one row per collection in Bun SQLite, LibSQL or D1, or localStorage"
  retrieval: "recall embeds the query and scans every row of the session collection by cosine, top-k over a minimum score; context returns rows newest-first within a chars-over-four token budget; history lists oldest-first"
  write: "The host calls remember, which embeds and inserts synchronously; with maxEntries set, a remember past the cap runs an LLM compression inline before it returns"
  update_delete: "forget deletes one row by id, hard unless the host pre-created the collection with softDelete; compress inserts an embedded summary, then deletes the originals it covers; no update path in the memory class"
  scoping: "One collection per session, named _memory_ plus the session id, and one directory per namespace; sessionId is written on every row and never read; the MCP surface refuses every underscore-prefixed collection, so agents cannot reach memory through it"
  integration: "A JavaScript API, db.useMemory(sessionId), called by the host application; the stdio and HTTP MCP server exposes user collections only"
  background: "None for memory; an optional TTL sweep timer for the database"
  trust: "None: memory rows carry no status, provenance or confidence, and a summary replaces its sources with no link back to them"
  strengths: "Compression writes and embeds the summary before deleting originals, with a failure-injection test for each stage; zero dependencies across Node, Bun, Deno and browsers; atomic temp-and-rename file writes; a per-collection changelog with point-in-time restore"
  risks: "Search without a filter reads raw rows, so recall returns soft-deleted memories; changelog, soft delete and TTL apply to memory only if the host pre-creates the collection; a summary sorts as the newest memory; whole-collection rewrites on every save"
---

## 1. Executive Summary

Skalex is a zero-dependency JavaScript document database that holds every
collection in the process heap. Its agent memory, `db.useMemory(sessionId)`,
is one collection per session with embedding on write, cosine recall, a
token-budgeted context string and LLM compression. The compression order is
the notable part: the summary is embedded and inserted before any original is
deleted, and a test injects a failure at each stage. The weakness is that the
memory sits on the engine's defaults: changelog and soft delete apply only if
the host creates the collection first, and when soft delete is on, recall
still returns forgotten memories.

The audience is a JavaScript developer who owns the agent loop and wants a
local store that runs on Node, Bun, Deno, a browser or an edge worker. The
README is explicit about fit: the dataset must fit in RAM, in one process
(`README.md:19`). The agent model is application-driven. The memory class has
no tool surface, and the MCP server refuses every collection whose name starts
with `_`, which includes every `_memory_` collection
(`src/connectors/mcp/tools.js:55-61`, `:244`).

At the pin the package is `4.0.0-alpha.7`, and the README notes that a plain
`npm install skalex` still installs v3 (`README.md:120`). Summary embedding
moved ahead of deletion in a commit dated 7 September 2026, the same day as
the pin. No paper is cited in the tree.

## 2. Mental Model

A memory is a string the host chose to keep. `remember(text)` stores it
verbatim with an embedding (`src/features/memory.js:64-74`). Nothing extracts
facts, resolves entities or rates confidence. The store is a log of
utterances, and the system treats each row as ground truth for retrieval.

There is one state, present, and two exits. `forget(id)` deletes one row
(`src/features/memory.js:104-106`). `compress()` replaces the oldest rows with
one LLM summary marked `compressed: true` (`src/features/memory.js:153-181`).
The summary carries no list of the rows it covers. A summary is itself an
ordinary row, so a later compression summarises the summary again.

Deletion has a second shape that the memory class does not choose. If the
host called `createCollection("_memory_<id>", { softDelete: true })` before
`useMemory`, `forget` sets `_deletedAt` instead of removing the row
(`src/engine/collection.js:1084-1089`). The unit test does exactly this to
exercise the soft-delete path (`tests/unit/memory.test.js:222-235`). From that
point a forgotten memory is gone from `history`, `context` and `tokenCount`,
which read through `find`, and still present in `recall`, which does not.

```mermaid
%% caption: Skalex memory is one heap collection per session; history and context honour soft delete through find, while recall searches every raw row, so a soft-deleted memory comes back
flowchart TD
  app["Host calls<br/>useMemory(sessionId)"]
  app --> col["_memory_{id}<br/>collection, in heap"]
  col --> rem["remember(text):<br/>embed, insertOne"]
  rem --> cap{"maxEntries set<br/>and exceeded?"}
  cap -->|"yes"| comp["compress: summarize,<br/>insert summary,<br/>then deleteMany"]
  cap -->|"no"| row["Row: text, sessionId,<br/>createdAt, _vector"]
  comp --> row
  row --> save["autoSave, saveData<br/>or disconnect"]
  save --> file["Whole collection<br/>rewritten to one file"]
  file ~~~ forget
  forget["forget(id)"] --> soft{"Collection pre-created<br/>with softDelete?"}
  soft -->|"no"| gone["Row removed"]
  soft -->|"yes"| mark["_deletedAt set,<br/>row kept"]
  mark --> rec["recall: search with<br/>no filter, raw rows"]
  mark --> ctx["history, context:<br/>find skips the row"]
  rec --> back["Forgotten memory<br/>returned by cosine"]
```

## 3. Architecture

Skalex is a library. `src/index.js` is the facade; `src/engine/` holds the
collection, query planner, transaction manager, persistence manager, TTL
sweeper and vector search; `src/features/` holds the memory class, the
changelog, `ask`, events, plugins and session statistics; `src/connectors/`
holds storage, embedding and LLM adapters and the MCP server.

All data lives in arrays in the heap. `connect()` loads every collection, runs
migrations and sweeps expired TTL rows (`src/index.js:376-377`). A save
serialises a whole collection and hands it to the adapter
(`src/engine/persistence.js:409`). The default `FsAdapter` writes
`<dir>/<name>.gz` as deflated JSON to a temp file and renames it into place
(`src/connectors/storage/fs.js:54-65`). The SQLite adapters store one row per
collection, `name TEXT PRIMARY KEY, data TEXT`
(`src/connectors/storage/bun-sqlite.js:45-49`). `EncryptedAdapter` wraps any
of them with AES-256-GCM (`src/index.js:264`).

Vector search is a linear cosine scan over rows that carry `_vector`
(`src/engine/vector-search.js:13-30`). There is no index for vectors. The
embedding and LLM adapters call OpenAI, Anthropic or Ollama over `fetch`.

### Deployment and ergonomics

Nothing has to run besides the host process. Storing a memory needs an
embedding adapter, because `remember` always embeds; Ollama makes that local.
Compression needs an LLM adapter. Install is `npm install skalex@alpha`. The
default store is deflated JSON, readable with any zlib tool; `format: "json"`
writes plain JSON that can be repaired by hand. The project documents that
`FsAdapter` gives no fsync guarantee (`docs/documentation.md:275`), and no
fsync call appears under `src`.

## 4. Essential Implementation Paths

- **Capture.** `Memory.remember` calls `insertOne({ text, sessionId }, { embed: "text" })`
  (`src/features/memory.js:64-68`). `buildDoc` stamps `_id`, `createdAt` and
  `updatedAt` and awaits the embedding into `_vector`
  (`src/engine/document-builder.js:20-46`). The write pipeline marks the
  collection dirty, saves if `save` or `autoSave` is set, and appends a
  changelog entry only if the collection has `changelog` on
  (`src/engine/pipeline.js:98-109`).
- **Consolidation.** `compress` sums the chars-over-four estimate, returns
  under the threshold, sorts oldest-first through `find`, keeps the newest
  `keepRecent`, calls `summarize` on the joined text, inserts the embedded
  summary, then `deleteMany` on the ids it read
  (`src/features/memory.js:153-181`). `remember` calls it with threshold 0
  when `memory.maxEntries` is exceeded (`:69-72`).
- **Retrieval.** `recall` is `this._col.search(query, { limit, minScore, clone })`
  with no filter (`src/features/memory.js:82-84`). `search` takes
  `this._ds.data` as candidates when no filter is given
  (`src/engine/collection.js:1044`).
- **Context assembly.** `context` reads all rows through `find`, sorts
  newest-first, adds rows until the token budget would be exceeded, and
  returns them oldest-first joined by newlines
  (`src/features/memory.js:125-138`). The host places the string where it
  likes.
- **Forget.** `forget` is `deleteOne({ _id: id })`
  (`src/features/memory.js:104-106`); the collection decides hard or soft
  (`src/engine/collection.js:1079-1095`).
- **Audit and restore.** `ChangeLog.log` inserts `{ op, collection, docId, doc, prev, timestamp, session }`
  into `_changelog` (`src/features/changelog.js:33-44`); `restore` replays
  entries up to a timestamp and rehydrates the collection
  (`src/features/changelog.js:74-113`).
- **MCP.** `db.mcp(opts)` builds the server (`src/index.js:945-947`), which
  checks a per-collection scope before each tool call
  (`src/connectors/mcp/index.js:165-170`).
- **Tests.** `tests/unit/memory.test.js` and
  `tests/integration/memory-compression.test.js`.

## 5. Memory Data Model

A memory row is `{ _id, text, sessionId, createdAt, updatedAt, _vector }`,
plus `compressed: true` on a summary (`src/features/memory.js:65-67`,
`:174-178`). Engine options add `_deletedAt` (soft delete), `_version`
(versioning) and `_expiresAt` (TTL), each only when the collection was created
with that option (`src/engine/registry.js:77-88`).

The scope is the collection name. `useMemory` maps a validated session id to
`_memory_<id>` (`src/features/memory.js:15`, `:55`). `sessionId` is written on
every row (`:66`, `:176`) and no read in the class filters on it. That makes
the boundary a physical partition, and `db.namespace(id)` adds a second one, a
subdirectory per id for the file adapter only (`src/index.js:579-596`).

There is one time axis. `createdAt` is set at insert, so a summary is dated
when the compression ran, not when its sources were written
(`src/engine/document-builder.js:24`). History therefore places the summary
after the recent entries it predates, and `context` puts it last in the
string.

## 6. Retrieval Mechanics

`recall` is pure vector: embed the query, cosine against every row with a
`_vector`, keep scores at or above `minScore`, sort, slice `limit`
(`src/engine/vector-search.js:13-30`). Default `limit` is 10 and `minScore`
0, so any non-negative cosine is a hit. There is no recency, keyword or
rerank stage.

The failure is on the visibility check. `find` skips rows for which
`_isVisible` is false (`src/engine/collection.js:973`, `:1281-1283`). `search`
applies that check only when a filter is given, through `_findAllRaw`, and
otherwise scores `this._ds.data` directly (`:1044`). `recall` never passes a
filter. On a soft-delete memory collection, a forgotten row and every original
a compression soft-deleted stay in recall. The same path serves the MCP
`skalex_search` tool when the agent omits `filter`
(`src/connectors/mcp/tools.js:278-284`), so a user collection's soft-deleted
documents reach an agent there too. `similar` has the same shape (`:1066`).

TTL expiry is not checked at read time either. The sweep runs at connect and
on an optional timer (`src/engine/ttl.js:58-81`, `:121-126`); between sweeps
an expired row is returned by every read.

`context` is budgeted at `memory.contextTokens` or 4000 estimated tokens, by
newest first (`src/features/memory.js:125-138`). `history({ limit })` sorts
oldest-first and then limits, so it returns the oldest entries
(`:91-97`); the shipped example prints that call under the heading "Last 3
entries" (`examples/ai-chat-memory/index.js:110-111`).

## 7. Write Mechanics

Writes are hot-path and host-initiated. `remember` blocks on the embedding
call. With `maxEntries` set, the `remember` that crosses it also blocks on a
summarisation call and a second embedding (`src/features/memory.js:69-72`).
There is no deduplication, extraction or conflict check: two contradictory
sentences are two rows.

A new row is retrievable from the heap as soon as `remember` resolves. It is
durable only after a save: `autoSave: true`, an explicit `saveData`, or
`disconnect`, which saves everything (`src/index.js:395-399`). The test
"default compression does not force persistence" pins that a compression
without `autoSave` leaves storage untouched
(`tests/integration/memory-compression.test.js:97-101`). Each save rewrites
the whole collection, vectors included, so under `autoSave` every `remember`
costs a write proportional to the session's size.

Compression is the careful part. The summary is inserted, embedded and saved
under the normal policy before `deleteMany` runs
(`src/features/memory.js:173-180`). The documentation states the residue:
replacement is not atomic, a failed cleanup leaves both versions, and the user
should inspect history before retrying (`docs/documentation.md:1549`). The
retry it asks for cannot be automated from the data, because the summary
records nothing about its sources.

### Operational cost

One embedding call per `remember`. One summarisation and one embedding per
compression, which `maxEntries` can make one per `remember` once the session
sits at the cap. No background pass. `context` reads and sorts the whole
session on every call, and `tokenCount` does the same. Injection is bounded by
the token budget and is placed by the host, so prompt-cache placement is the
host's choice.

## 8. Agent Integration

The memory is a JavaScript API: `useMemory`, `remember`, `recall`, `history`,
`forget`, `context`, `tokenCount`, `compress` (`src/index.js:870-872`). The
model holds no memory verb. The host decides when to remember and where to
inject `context()`, as `examples/ai-chat-memory/index.js` shows.

The MCP server is a database surface, not a memory one. It exposes find,
insert, update, delete, search, ask, schema and collections over stdio or
HTTP, read-only by default, with a scope map per collection
(`src/connectors/mcp/tools.js:120-229`, `src/connectors/mcp/index.js:57`).
`$fn` predicates in agent filters are stripped unless named in an allowlist
(`src/connectors/mcp/tools.js:91-118`). Underscore-prefixed collections are
refused by name, so `_memory_*` and `_changelog` stay out of the agent's
reach (`:55-61`). An agent that wants memory over MCP writes an ordinary
collection, with none of the memory class's behaviour.

## 9. Reliability, Safety, and Trust

**Provenance and trust.** None on memory rows. A summary is an LLM paraphrase
stored as a peer of the rows it replaced, and a prompt-injected sentence is
stored and recalled like any other.

**Forgetting.** On a default collection `forget` removes the row from the heap
and, at the next save, from the file. On a soft-delete collection it leaves a
row that recall returns (section 6). No test covers recall after forget: the
`forget` case reads `history`, and its fixture holds only the row it deletes,
so it passes on an empty result (`tests/unit/memory.test.js:68-75`).

**Audit.** The changelog is real and opt-in. With `changelog: true`, every
insert, update and delete appends the document and its previous state with an
optional session (`src/engine/pipeline.js:104-109`,
`src/features/changelog.js:33-44`). Three things keep it from covering
memory. `useMemory` creates the collection with `changelog: false`
(`src/engine/registry.js:80`). `remember` passes no `session`, so entries
would carry none. And `restore` rehydrates with `replay: true`, which skips the
log by design (`src/engine/pipeline.js:104`), as does the TTL sweep
(`src/engine/ttl.js:58-81`). After either, replaying the log no longer yields
the collection. `_changelog` is an ordinary collection the host can edit.

**Concurrency.** Single process by design (`README.md:19`). Within it, a
`remember` that lands while `summarize` is pending survives the cleanup,
because `deleteMany` takes the ids read before the call
(`tests/integration/memory-compression.test.js:108-120`).

**Durability.** Temp file plus rename per collection, no fsync, no
cross-collection atomicity outside transactions (`docs/documentation.md:275`).

## 10. Tests, Evals, and Benchmarks

I ran nothing. The tree holds 61 Vitest files under `tests/unit`,
`tests/integration` and `tests/conformance`, 21 smoke files across runtimes,
and a CI workflow running `npm run verify` (`.github/workflows/verify.yml`).

The memory tests are narrow and mostly sound. `memory.test.js` covers store,
recall, history order and limit, forget, session isolation, the token
estimate, the budget, compression and session-id validation.
`memory-compression.test.js` is the strongest file: it fails summarisation,
embedding, the insert hook, persistence, cleanup, the after-insert hook and
the cleanup save in turn, and asserts originals or an embedded summary survive
each (`tests/integration/memory-compression.test.js:29-144`).

The `negative_eval` mark rests on two cases. Session B's history is asserted
empty while session A's holds the entry it wrote
(`tests/unit/memory.test.js:84-93`). After compression with `keepRecent: 0`,
history is asserted to equal exactly the summary
(`tests/integration/memory-compression.test.js:21-27`). Neither reads recall,
and the case that would catch section 6's defect is missing: soft-delete a
memory, recall a query that matches it, assert it absent beside a control.

`tests/reconciliation/memory-benchmark.mjs` times compression between two
builds with deterministic adapters. Nothing measures retrieval quality.

## 11. For Your Own Build

### Steal

- **Write the replacement before retiring the sources,** embed it in the same
  step, and inject a failure at every stage in a test. A crash then costs a
  duplicate, never a loss.
- **Capture the ids to delete before the slow call,** not after it, so rows
  written while the model runs survive the cleanup.
- **Refuse system collections on the agent surface by prefix,** and check the
  same canonical name you execute, as the padded-name regression test does
  (`tests/integration/mcp-scope-regression.test.js:7-22`).

### Avoid

- **A visibility rule applied by some read paths.** Put the deleted-row check
  in the candidate source, not in each caller, or a fast path will skip it.
- **A summary with no source list.** Record the ids it replaced, or a retry
  after partial cleanup summarises facts twice.
- **Dating a summary at compression time** when readers order by date. Carry
  the newest source's time, or the summary reads as the latest memory.
- **An audit log that some mutations skip.** If restore and expiry do not
  append, replaying the log no longer explains the state.

### Fit

Skalex suits a JavaScript application that already wants an embedded,
dependency-free document store and needs a session transcript with semantic
lookup on the side, in one process, at a size that fits in RAM. The memory
class is a few hundred lines on top of the engine and it is easy to read. It
is not a memory system that decides anything: no extraction, no correction,
no trust. Anyone who needs forgetting that holds across every read, or an
agent that manages its own memory over MCP, should build those on the
collections directly or start from a memory library such as
[LMC-5](../lmc-5/), which applies one live-row predicate on every recall arm.

## 12. Open Questions

- Should `search` apply `_isVisible` and an expiry check when no filter is
  given, as `find` does?
- Is `history({ limit })` meant to return the oldest entries, or should it
  sort newest-first before the limit, as the example's heading assumes?
- Will the "first-class memory primitives" and "session scope helper" in the
  4.1 plan (`design/v4-release-plan.md:299-303`) replace the per-session
  collection with a filtered key?
- `docs/documentation.md:1545` documents `context()` as synchronous; the
  method is async (`src/features/memory.js:125`). Which is intended?

## Appendix: File Index

- **Memory:** `src/features/memory.js` (`Memory`), `src/index.js`
  (`useMemory`, `namespace`, `disconnect`).
- **Storage and schema:** `src/engine/registry.js` (`createStore`),
  `src/engine/persistence.js`, `src/connectors/storage/fs.js`,
  `src/connectors/storage/bun-sqlite.js`, `src/engine/document-builder.js`.
- **Retrieval:** `src/engine/collection.js` (`search`, `find`, `_isVisible`),
  `src/engine/vector-search.js`, `src/engine/query-planner.js`.
- **Audit, expiry:** `src/features/changelog.js`, `src/engine/pipeline.js`,
  `src/engine/ttl.js`.
- **MCP:** `src/connectors/mcp/tools.js`, `src/connectors/mcp/index.js`.
- **LLM:** `src/connectors/llm/prompts.js` (`SYSTEM_SUMMARIZE`),
  `src/engine/ai.js`.
- **Tests:** `tests/unit/memory.test.js`,
  `tests/integration/memory-compression.test.js`,
  `tests/integration/mcp-scope-regression.test.js`.
- **Not read in full:** the transaction manager, migrations, indexes, the
  browser, D1 and LibSQL adapters, the HTTP transport, and the non-memory
  integration suites.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root.

- `git grep -n -E '_ds\.data' -- src/engine/collection.js` — `search` at `:1044` and `similar` at `:1066` read raw rows; `_findRaw` and `_findAllRaw` at `:1286`, `:1290` pass `_isVisible`.
- `git grep -n 'sessionId' -- src/features/memory.js` — validation, the collection name at `:55`, and the two writes at `:66`, `:176`; no read filters on it.
- `git grep -n -i 'changelog' -- src/features/memory.js` — no match; control `git grep -c -i 'changelog' -- src/features/changelog.js` — 7.
- `git grep -n '_expiresAt' -- src` — `document-builder.js:29`, `ttl.js:4`, `:66`, `index.d.ts:362`; no read path checks expiry. `git grep -n -i 'expire' -- src/engine/query.js src/engine/query-planner.js src/engine/collection.js src/engine/vector-search.js` — no match; control `git grep -c -i 'expire' -- src/engine/ttl.js` matches.
- `git grep -n -i 'fsync' -- src` — no match; control `git grep -c -i 'fsync' -- docs/documentation.md` — 1.
- `git grep -n -i -E 'tombstone|supersed|verified|confidence|valid_?from|valid_?until|approve|pending_review' -- src` — two error strings about reopening verified storage; no memory status, validity or review field.
- `git grep -n -E 'softDelete|recall\(' -- tests/unit/memory.test.js tests/integration/memory-compression.test.js` — soft delete only at `memory.test.js:228`, checked through `tokenCount`; every `recall(` assertion is positive.
- `git grep -il skalex` in the atlas, and `grep -n -i -E 'renamed|formerly|previously known' README.md CHANGELOG.md` in the clone — no match.

## History

**2026-12-15** — [`430e81803b436b7a7bddfdf980d71c5bdc418a6c`](https://github.com/TarekRaafat/skalex/commit/430e81803b436b7a7bddfdf980d71c5bdc418a6c) — first report, at a roadmap documentation commit on the `4.0.0-alpha.7` line, dated 7 September 2026. One mark, `negative_eval`, on history isolation and compression; `audit_log` withheld because the changelog is off for memory collections and skipped by restore and expiry ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, one build-time execution entry in `package.json`, nothing inside the cooldown, five unpinned manifests. Read with `git grep` and `sed`; nothing installed, built or run.
