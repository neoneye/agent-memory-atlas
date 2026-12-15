---
title: "ContextMemory"
eyebrow: "An OpenAI-compatible gateway that keeps a Markdown wiki per chat session and a revisioned wiki per app"
description: "A .NET chat gateway that keeps an LLM-maintained Markdown wiki per session and a revisioned, point-in-time-queryable wiki per app."
root: ../..
page_kind: system
source_name: "Kortexio/ContextMemory"
source_url: https://github.com/Kortexio/ContextMemory
archive_name: "Kortexio--ContextMemory"
revision: aaed851b8bf32c77a2554ddacea2d851d4de661b
revision_url: https://github.com/Kortexio/ContextMemory/commit/aaed851b8bf32c77a2554ddacea2d851d4de661b
analyzed_at: 2026-12-15
licence: "AGPL-3.0 in LICENSE, the GNU text with no rider, agreeing with the Python, npm and MCP manifests; the hosted Kortexio Cloud and a commercial licence are offered for closed-source use"
size: "44,892 lines of C# in 382 files under src plus a 210-line Node MCP server; the memory is src/ContextMemory.Core/GlobalWiki, src/ContextMemory.Core/Session and the File and Postgres stores under src/ContextMemory.Infrastructure"
activity: "127 commits from 15 July to 15 November 2026, 119 by Vitor Castro, six by a Kortexio account and two by github-actions[bot]; version 0.3.1-beta"
tests: "359 xUnit [Fact] and [Theory] methods in 72 files under tests/ContextMemory.Api.Tests, run by CI; every store test uses the File stores and no test opens a Postgres store"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "Global Wiki and chat-session stores | src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresGlobalWikiStore.cs:367-375, src/ContextMemory.Api/Endpoints/GlobalWikiEndpoint.cs:199-213, src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresSessionStore.cs:258-276, src/ContextMemory.Infrastructure/Session/FileSessionStore.cs:332-347 | QueryFtsAsync filters \"AppId\" = the route app id, which ValidateAppAccess requires to equal the X-App-Id the API key authenticated; every Postgres session read selects on AppId, UserId and SessionId, and the File session store refuses a session whose meta.json names another app or user. Limits: the user id is the caller's X-User-Id header, unauthenticated, so the app's key reads any user's session; the File Global Wiki is a directory per app, a partition rather than a predicate | none for the AppId predicate: no test opens a Postgres store, and the app-isolation test at tests/ContextMemory.Api.Tests/GlobalWikiServiceTests.cs:108-144 runs on the File store with a query the other app's document would not match"
  negative_eval: "Global Wiki revisions and chat sessions | tests/ContextMemory.Api.Tests/GlobalWikiServiceTests.cs:438-495, tests/ContextMemory.Api.Tests/IntegrationTests.cs:65-92 | Upsert_SupersedesPreviousRevision_ByDefault writes pending at 1 January and approved at 1 June 2026, then asserts a query as of 1 March contains pending and does not contain approved; SessionMemory_IsolatesSessions asserts each of two sessions holds its own message and not the other's. Limits: the current-time query asserts approved present and never pending absent, and both run on the File stores | GlobalWikiServiceTests.cs:481-482, IntegrationTests.cs:88-91"
stack_storage: "files, postgres"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "Two kinds. A session wiki: Markdown pages an LLM rewrites from each exchange, with fact lines tagged active or superseded by prompt, beside the last six messages. A Global Wiki document: Markdown with a title, a summary or LLM digest, a source id and metadata, stored as revisions under one document id per app"
  storage: "File by default: a directory per session and per app under the data path, one Markdown file per page or revision and JSON metadata; Postgres optionally: one JSONB row per app, user and session, and a global_wiki_documents table keyed on app, document and revision with a generated tsvector"
  retrieval: "Lexical only. Session pages are ranked by query-token overlap, recency and importance into a 4,000-character budget; Global Wiki digests are searched by Postgres FTS or an in-process token index with alias expansion, top 3 into every prompt; wiki_search, wiki_grep and memory_search hydrate on demand, optionally as of a past instant"
  write: "Messages appended synchronously and trimmed to six; a queued background job asks the wiki model for up to three page rewrites; Global Wiki written only by an app-keyed REST upsert or batch, by the MCP memory_save tool through that REST route, or by the parse_pdf tool when the model passes persistToWiki"
  update_delete: "A Global Wiki upsert with new content marks the old revision superseded and closes its ValidTo at the new ValidFrom; overwrite true and metadata-only changes rewrite the row in place; delete marks the active revision superseded with ValidTo now and nothing hard-deletes a revision. Session pages are replaced whole and may be deleted by the compaction model; an admin route deletes a user's sessions"
  scoping: "App id authenticated by its API key and checked against the route on every Global Wiki and session-recall request; user and session ids are caller-supplied headers. The Global Wiki is shared by every user and session of an app"
  integration: "OpenAI-compatible /v1/chat/completions and Ollama /api/chat, so memory needs no client change; a stdio MCP server with memory_save, memory_search, memory_get, wiki_search and session_recall; REST for ingest, query, revisions and an audit listing; npm and PyPI header helpers"
  background: "One in-process channel reader runs the session-wiki maintainer and, on the File store, an LLM compaction pass; Global Wiki digests are rebuilt only when a client calls the rebuild route"
  trust: "None as a state. Revisions are active or superseded, which is lifecycle; session fact lines carry the same two tags as text the model writes; no writer identity is stored on a Global Wiki row"
  strengths: "Supersession that keeps every prior revision with a validity window and an as-of read on HTTP, MCP and the agent's tools; storage-only ingest with idempotence by content hash; a Postgres FTS search whose SQL carries the app predicate and the window; memory a person can open as Markdown files"
  risks: "One time axis: supersede and delete write the system's action time into ValidTo and record time is overwritten, though the docs call the revisions bi-temporal; the File store's as-of search prefilters on an index of current revisions; the parse_pdf model argument overrides an operator's persistToWiki false into the app-wide wiki; the maintainer cadence counts a history trimmed to six messages; Postgres stores are untested"
---

## 1. Executive Summary

ContextMemory is a .NET 9 gateway that sits in front of any OpenAI-compatible
model. It keeps two memories: a Markdown wiki per chat session that a model
rewrites after each exchange, and a Global Wiki per app whose documents are kept
as revisions with a validity window and can be queried as of a past instant.
The revision store is the notable part: every prior value survives a correction
and the as-of read is on every surface. The weakness is that this is one time
axis, not two. Supersession and deletion write the system's action time into
`ValidTo`, and the as-of search on the default File store misses anything the
current index no longer holds.

Cross-session memory is the Global Wiki alone. The chat path appends messages
and maintains the session wiki, and reads the Global Wiki on every turn, but it
writes the Global Wiki only through the document tools. The rest of the tree is
an agent harness for weak models: tool-call recovery for many model families,
guardrails, a finish gate, an MCP client and a sandbox. Its benchmark measures
that harness, not memory.

**Licence.** The licence is the standard AGPL-3.0, and the project's terms
for anyone who cannot meet it sit outside the tree. `docs/license-and-support.md`
directs a closed-source embedder to Kortexio Cloud or a commercial licence, and
the Cloud's keys (`cmk_live_…`), whose tenant binding the README describes,
have no validator in `src`. The blueprint upstream note says the coding-specific
phases live in a separate CodeMemory repository. The mechanism read here is
complete in the tree; what a Cloud tenant runs is not.

## 2. Mental Model

**A session wiki page is the wiki model's latest rewrite.** After a turn the
gateway appends the user and assistant messages, keeping the last six
(`src/ContextMemory.Core/Engine/ChatPostProcessor.cs:43-57`), and queues a job.
The job asks the wiki model for JSON naming up to three pages to replace whole
(`src/ContextMemory.Core/Localization/LlmPrompts.cs:53-92`). The schema asks it
to keep durable facts as lines tagged `[active]` or `[superseded]` with
`valid_from` and `valid_to`, and never to delete one
(`src/ContextMemory.Core/Session/SessionDefaults.cs:16-21`). That is a request
to the model. Injection drops any line starting `- [superseded]`
(`src/ContextMemory.Core/Session/SessionWikiCompiler.cs:166-184`). A page dies
when the model rewrites it, when the compaction model lists it in
`delete_pages`, or when an operator deletes the session.

**A Global Wiki document is a chain of revisions.** One `documentId` per app
has at most one `active` revision. New content marks the active row
`superseded`, sets its `ValidTo` to the new row's `ValidFrom`, and inserts the
new row `active` with a pointer back
(`src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresGlobalWikiStore.cs:183-214`).
`ValidFrom` is the writer's `validFrom` or now. Delete marks the active row
`superseded` with `ValidTo` now (`:231-254`). Search and grep select by window, not by
status: a row is returned at instant *t* when `ValidFrom <= t < ValidTo`
(`:256-281`, `:367-375`). `GetAsync` and the list select `active` instead
(`:21-61`), so a revision written with a future `validFrom` is what `get`
returns while search still returns its predecessor.

The two states are lifecycle, not belief. Nothing marks a document unverified,
disputed or doubted, and the writer is recorded only as a caller-supplied
`sourceId` (`src/ContextMemory.Infrastructure/Persistence/Postgres/ContextMemoryDbContext.cs:241-259`).
Three writes leave no revision: identical content with a changed title or
summary, any upsert with `overwrite: true`, and the LLM digest that replaces
`Summary` (`PostgresGlobalWikiStore.cs:104-181`,
`src/ContextMemory.Core/GlobalWiki/GlobalWikiService.cs:127-141`).

```mermaid
%% caption: Global Wiki writes either supersede with a validity window or rewrite in place; reads select by window; session pages are rewritten by a background model
flowchart TD
  subgraph writers ["Global Wiki writers, app-keyed"]
    direction TB
    rest["REST PUT or batch,<br/>validFrom from caller"]
    mcp["MCP memory_save,<br/>id from title or hash"]
    pdf["parse_pdf tool,<br/>persistToWiki from model"]
    rest ~~~ mcp ~~~ pdf
  end
  writers --> up{"UpsertAsync:<br/>content hash same?"}
  up -->|"same, title or<br/>summary differs"| inplace["Row rewritten<br/>in place"]
  up -->|"overwrite: true"| inplace
  up -->|"new content"| sup["Old row superseded,<br/>ValidTo = new ValidFrom"]
  sup --> act["New row active,<br/>ValidFrom = request or now"]
  digest["Digest rebuild:<br/>LLM text into Summary"] --> inplace
  del["DELETE route:<br/>superseded, ValidTo = now"]
  act --> read["Read at t, default now:<br/>AppId, ValidFrom at or<br/>before t, ValidTo after t"]
  del --> read
  read --> inject["Top 3 digests in<br/>every system prompt"]
  read --> tools["wiki_search, wiki_grep,<br/>memory_search, asOf optional"]
  tools ~~~ turn
  turn["Chat turn in<br/>one session"] --> hist["Messages trimmed<br/>to the last six"]
  hist --> job["Queued job: wiki model<br/>when assistant count<br/>mod N is zero"]
  job --> pages["Up to three pages<br/>replaced whole"]
  pages --> drop["Injection drops lines<br/>tagged superseded"]
```

## 3. Architecture

One ASP.NET Core process, `src/ContextMemory.Api`, serves `/v1/chat/completions`,
Ollama's `/api/chat` and `/api/generate`, the Global Wiki REST routes, a
session-recall route and master-key admin routes. `src/ContextMemory.Core` holds
the context engine, the agent loop and both wikis; `src/ContextMemory.Infrastructure`
holds the stores, LLM adapters and tool executors. A Blazor admin console, a
Node MCP server (`mcp-server/server.mjs`), a sandbox runtime and an MCP runtime
are separate processes.

Persistence is chosen by `ContextMemory:PersistenceProvider`, default `File`
(`src/ContextMemory.Core/Configuration/ContextMemoryOptions.cs:60`). File
registers a directory store for sessions, artifacts, pending confirmations and
the Global Wiki; Postgres swaps all four for EF Core stores
(`src/ContextMemory.Infrastructure/Extensions/InfrastructureServiceCollectionExtensions.cs:25-28`,
`:59-62`). The Postgres Global Wiki table is keyed on app, document and revision
with a generated `tsvector` and a GIN index
(`src/ContextMemory.Infrastructure/Migrations/20260803120000_AddGlobalWikiTemporalAndFts.cs:64-98`).
There is no embedding or vector store anywhere.

### Deployment and ergonomics

A chat turn needs a model endpoint; storing to the Global Wiki over REST does
not call a model. The README's path is a Docker compose file with llama.cpp, or
one `docker run` against an existing endpoint, and the File store needs nothing
else. The File store is human-readable Markdown and JSON and can be repaired by
hand. Postgres is the documented choice for several instances, but every
session lock is an in-process `SemaphoreSlim`, so instances do not exclude each
other (`src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresSessionStore.cs:330-331`).

## 4. Essential Implementation Paths

- **Capture, session.** `ContextEngine` calls `ChatRequestEnricher.EnrichAsync`,
  which initialises the session (the File store writes `meta.json` with app and
  user here) and loads it (`src/ContextMemory.Core/Engine/ChatRequestEnricher.cs:59-62`).
  After the answer, `ChatPostProcessor` appends two messages, trimmed to
  `MaxHistoryMessages` (default 6, `src/ContextMemory.Core/Models/AppRuntimeConfig.cs:39`),
  and enqueues a `WikiUpdateJob` (`ChatPostProcessor.cs:43-57`).
- **Consolidation, session.** `WikiUpdateBackgroundService` drains a bounded
  channel of 512 with one reader (`src/ContextMemory.Api/Hosting/WikiUpdateBackgroundService.cs:24-32`,
  `src/ContextMemory.Core/Session/WikiUpdateQueue.cs:8-14`). `WikiUpdateProcessor`
  runs the maintainer when `ShouldRunWikiLlm` says so, applies the update, and
  compacts when `ShouldCompact` says so (`src/ContextMemory.Core/Session/WikiUpdateProcessor.cs:59-99`).
- **Capture, Global Wiki.** `GlobalWikiEndpoint` maps PUT, batch, DELETE, GET,
  list, revisions, audit, query and digest rebuild under `/apps/{appId}/wiki`
  (`src/ContextMemory.Api/Endpoints/GlobalWikiEndpoint.cs:12-20`).
  `GlobalWikiService.UpsertAsync` passes straight to the store
  (`src/ContextMemory.Core/GlobalWiki/GlobalWikiService.cs:31-39`). The MCP
  `memory_save` calls the PUT route with `sourceId: "mcp:memory"` and a
  document id `memory:<slug of title>` or `memory:<first 12 hex of SHA-256>`
  (`mcp-server/server.mjs:75-118`). `DocumentToolsExecutor` is the one chat-path
  writer (`src/ContextMemory.Infrastructure/Agentic/DocumentToolsExecutor.cs:148-176`).
- **Retrieval.** Every turn `TryLoadGlobalDigestsAsync` runs a digest-only query
  on the user's message (`ChatRequestEnricher.cs:149-180`); `SystemPromptBuilder`
  assembles persona, rules, rolling summary, the compiled session wiki and the
  digests into one system message (`src/ContextMemory.Core/Engine/SystemPromptBuilder.cs:42-110`).
  The agent's `wiki_search` and `wiki_grep` call `QueryAsync` and `GrepAsync`
  with an optional `asOf` (`src/ContextMemory.Infrastructure/Agentic/GlobalWikiToolExecutor.cs:61-107`).
- **Update, delete.** `PostgresGlobalWikiStore.UpsertAsync` and `DeleteAsync`
  (`:78-254`); `FileGlobalWikiStore.UpsertAsync` and `DeleteAsync`
  (`src/ContextMemory.Infrastructure/Wiki/FileGlobalWikiStore.cs:68-280`);
  `AdminSessionsEndpoint` deletes sessions by age or by user under the master key
  (`src/ContextMemory.Api/Endpoints/AdminSessionsEndpoint.cs:10-44`).
- **Tests.** `tests/ContextMemory.Api.Tests/GlobalWikiServiceTests.cs`,
  `SessionWikiCompilerTests.cs`, `SessionWikiSettingsTests.cs`,
  `IntegrationTests.cs`.

## 5. Memory Data Model

`GlobalWikiDocument` carries app, document, revision and slug ids, title,
content, summary, source id, a string metadata map, a content hash, `ValidFrom`,
`ValidTo`, `Status` (`active` or `superseded`), `SupersedesRevisionId`,
`CreatedAt` and `UpdatedAt` (`src/ContextMemory.Core/Models/GlobalWikiModels.cs:5-38`).
`CreatedAt` is the document's first insert, copied onto every later revision
(`PostgresGlobalWikiStore.cs:212`). `UpdatedAt` is rewritten whenever a row
changes, including when it is superseded (`:190-191`). Two reserved documents,
`wiki:catalog` and `wiki:glossary`, hold a generated catalog and the alias pairs
that drive query expansion (`src/ContextMemory.Core/GlobalWiki/GlobalWikiCatalog.cs:5-19`).

A session is `index.md`, `log.md`, `schema.md`, `pages/*.md`, the trimmed
messages and an artifact map for tool output and the rolling summary; on
Postgres all of it is one JSONB document
(`PostgresSessionStore.cs:334-347`). `WorkingMemory`, with objective, plan,
blockers and items ranked by `MemoryImportance`, is declared, persisted by the
Postgres store and read by the page ranker (`src/ContextMemory.Core/Session/WorkingMemory.cs:19-26`,
`src/ContextMemory.Core/Session/SessionWikiCompiler.cs:99`). No code constructs
one, so it is always null.

Scope is the app id for the Global Wiki, and app, user and session for a
session. The Global Wiki is shared by every user of an app.

**`bitemporal` is withheld, and it is the nearest miss.** The window is valid
time and it can be backdated, but the system's own actions are written into
it: supersession sets the old row's `ValidTo`, delete sets it to now, and
neither keeps a separate time for when the store changed its mind. Record time
is not kept per revision either, since `UpdatedAt` is overwritten at
supersession and `CreatedAt` is the document's. So "what did the store hold
on 1 March" has no query, and a backdated correction ends its predecessor
before the predecessor was recorded. `docs/compare.md:24` calls these
*"bi-temporal markdown revisions"*.

**The other marks.** `trust_state`: `active` and `superseded` record
replacement, not doubt. `audit_log`: the `/wiki/audit` route lists revision
rows by `UpdatedAt`, rows that overwrite, metadata changes and digests rewrite
in place (`PostgresGlobalWikiStore.cs:437-455`). `tombstone`: nothing is keyed
on a rejected value, and saving the same text again under a hash id makes it
active again. `human_review`: the confirmation flow in `docs/hitl.md` gates
destructive tool calls, not memory writes.

## 6. Retrieval Mechanics

Retrieval is lexical and deliberately without embeddings. On Postgres,
`SearchAsync` expands the query through the alias lexicon, runs a strict
`to_tsquery` and falls back to an OR query, both filtered by app, window and
source and ranked by `ts_rank`, then re-scores in process
(`PostgresGlobalWikiStore.cs:283-375`). Digest-only queries search a separate
digest vector, so a term only in a body does not pull a document into the
prompt. A database error returns an empty list (`:336-339`).

On the File store, `SearchAsync` takes the revisions valid at *t* and keeps only
those whose id appears in a token index (`FileGlobalWikiStore.cs:298-342`).
`RebuildIndexAsync` builds that index from the revisions valid now, after every
write (`:451-465`). So a past query cannot find a revision by a word only it
held, and cannot find a document deleted since at all. `wiki_grep` reads the
window directly and does find them (`GlobalWikiService.cs:357-448`).

Session pages are ranked by query-token overlap with the page and index,
recency and inferred importance, packed into 4,000 characters by default, and
the last page truncated (`SessionWikiCompiler.cs:20-147`). Digests are capped at
three matches and 2,500 characters
(`ContextMemoryOptions.cs:34-37`). Everything is in the system message, after
the persona, and changes with each query, so a provider's prefix cache holds
only the persona and rules.

## 7. Write Mechanics

Global Wiki ingest is storage only: no model is called, and identical content
is a no-op reported as `unchanged`. Digests are generated by
`RebuildDigestsAsync` when a client calls the rebuild route, one LLM call per
document lacking a `Keywords:` summary, or every document with `force`
(`GlobalWikiService.cs:76-166`). The digest overwrites `Summary` in place,
including the first 200 characters `memory_save` stored there.

A correction through MCP supersedes only if the model reuses the title or the
document id. With no title the id is a content hash, so a corrected fact is a
second `active` document beside the first (`mcp-server/server.mjs:75-79`). With
a title, two unrelated facts under one title replace each other.

The session maintainer runs on the turns where the count of assistant messages
in the stored history is a multiple of `WikiUpdateEveryNTurns`, default 3
(`src/ContextMemory.Core/Session/SessionWikiSettings.cs:97-108`,
`AppRuntimeConfig.cs:24`). The history it counts is trimmed to six messages, so
the count stops at three. With the defaults the maintainer runs on every turn
from the third, and any N above three never fires.

### Operational cost

- **Blocking.** The message append is synchronous; the wiki model runs after the
  response. The enqueue waits when 512 jobs are pending, and one reader serves
  every app.
- **Lag.** A session fact reaches the wiki after one wiki-model call, on the next
  qualifying turn; the raw messages are in the next turn's prompt at once. A
  Global Wiki write is searchable at once, its digest only after a rebuild.
- **Whole-store passes.** The File Global Wiki rewrites the app's token indexes
  on every write. Session compaction runs on the File store above eight pages
  and 512 KiB; it never runs on Postgres, because it measures a directory at
  the path `postgres://sessions/<id>` (`SessionWikiSettings.cs:76-85`,
  `src/ContextMemory.Core/Session/SessionWikiHelpers.cs:51-79`, `PostgresSessionStore.cs:318`).
- **Per turn.** One digest query, up to 4,000 characters of session wiki,
  2,500 of digests, six messages and the rolling summary.

## 8. Agent Integration

A client needs no memory code: it sends the new message with `X-App-Id`,
`X-User-Id`, `X-Session-Id` and the app key, and the gateway builds the prompt.
The model's memory affordances are reads: `wiki_search`, `wiki_grep`,
`session_log_search` and `artifact_read`. Its one write into the Global Wiki is
`parse_pdf` or `read_document` with `persistToWiki`, offered only when the app
enables document tools (`src/ContextMemory.Core/Agentic/Tools/AgenticDocumentTools.cs:14-33`).

The MCP server gives Cursor or Claude Desktop the other direction: the client
model saves and searches facts in the app's Global Wiki, so its memory spans
chats (`mcp-server/server.mjs:86-157`). `session_recall` takes a user id and
session id as arguments and reads that session's compiled wiki
(`:185-207`). Adapting the gateway to another agent means pointing its base
URL here; adapting the memory alone means the REST routes.

## 9. Reliability, Safety, and Trust

**The model can widen a user's document into the app's memory against the
operator's setting.** `parse_pdf` reads `persistToWiki` from the model's
arguments and uses it in preference to the app's `PersistToWiki`, which
defaults to false (`DocumentToolsExecutor.cs:60-67`, `:148`,
`src/ContextMemory.Core/Agentic/Models/AgenticModels.cs:183-196`). The extract
then lands in the Global Wiki, which every user's digests and `wiki_search`
read. A PDF in one user's session, or an instruction inside it, becomes
context for all of them. Its document id is `pdf-` plus the artifact id, with
no user or session in it, so an extract from another session under the same
artifact id supersedes it.

**Scope stops at the app.** The app id is authenticated by its key and checked
against the route (`src/ContextMemory.Api/Middleware/AuthMiddleware.cs:116-122`,
`GlobalWikiEndpoint.cs:199-213`, `src/ContextMemory.Api/Endpoints/SessionRecallEndpoint.cs:25-31`).
The user id is whatever `X-User-Id` says (`AuthMiddleware.cs:88-98`), so any
holder of the app key reads any user's session. That is the design for a
server-side key; an app that hands its key to a client gives every user every
other user's sessions.

**Session storage.** `FileSessionArtifactStore` discards the app and user and
reads `sessions/<sessionId>/pages/_artifacts`
(`src/ContextMemory.Infrastructure/Session/FileSessionArtifactStore.cs:30-31`,
`:56-57`, `:90-91`). Every artifact read in the tree runs after `EnrichAsync`,
whose `meta.json` check throws for another owner
(`src/ContextMemory.Infrastructure/Session/FileSessionStore.cs:332-347`), so the
isolation rests on that call order. On Postgres the session store and the
artifact store rewrite the same JSONB row under two separate lock maps, so a
background wiki update and an artifact write can each drop the other's change
(`src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresSessionArtifactStore.cs:20`,
`:39-65`, `PostgresSessionStore.cs:22`). If the artifact store fails to parse
the row it substitutes an empty record and writes it back, replacing the
session's pages and messages (`PostgresSessionArtifactStore.cs:122-136`).

**Global Wiki integrity.** No unique index covers the active revision and the
Postgres upsert takes no lock, so two concurrent writes to one document can
leave two `active` rows (`AddGlobalWikiTemporalAndFts.cs:69-72`,
`PostgresGlobalWikiStore.cs:87-93`). The batch route skips the reserved
`wiki:glossary` and `wiki:catalog`; the single PUT does not, so a client can
rewrite the alias table every query expands through (`GlobalWikiService.cs:31-39`, `:51`).

**Deletion.** A Global Wiki delete is soft and keeps every revision; no code
removes one. Deleting a user removes their sessions and pending confirmations,
not anything they caused to be written into the Global Wiki, which records no
user (`PostgresSessionStore.cs:208-241`). Nothing filters prompt-injected
content on any write path; the guardrails act on answers and tool calls.

## 10. Tests, Evals, and Benchmarks

The suite is 359 xUnit [Fact] and [Theory] methods in 72 files, run by
`.github/workflows/dotnet-tests.yml`. The memory tests cover idempotent upsert,
digest rebuild and glossary refresh, digest-only packing, supersession with an
as-of query, overwrite, the superseded-line filter, page ranking, index repair,
JSON parsing, the wiki cadence and session isolation. The test factory pins the
File provider (`tests/ContextMemory.Api.Tests/ContextMemoryWebApplicationFactory.cs:27`),
and no test opens a Postgres store, so the FTS SQL, the AppId predicate there
and the JSONB session store are untested.

Two negative assertions are populated. `Upsert_SupersedesPreviousRevision_ByDefault`
queries as of 1 March 2026 and asserts `pending` present and `approved` absent
(`GlobalWikiServiceTests.cs:475-482`). Its current-time query asserts `approved`
present and never `pending` absent (`:484-489`). Its query words occur in both
revisions, so it does not reach the File index gap in [section 6](#6-retrieval-mechanics).
`SessionMemory_IsolatesSessions` asserts each session's own message present and
the other's absent (`IntegrationTests.cs:65-92`). The app-isolation test
queries words the other app's document lacks, so it would pass without
isolation (`GlobalWikiServiceTests.cs:108-144`). The cadence test builds
histories of up to twelve messages, which the trimmed store never holds
(`tests/ContextMemory.Api.Tests/SessionWikiSettingsTests.cs:60-83`).

The benchmark in `benchmarks/` is an adversarial A/B of the weak-model harness
on five tasks over fixture wiki pages, harness off against on with one model.
The README reports a mean of 13.5 off and 100 on for run
`qwen35b-suite-2026-11-15T20-47-56-653Z`; the result JSON it names is
gitignored and not committed (`.gitignore:74-75`). No task varies what memory
holds or asserts what it must not return. No paper is cited.

## 11. For Your Own Build

### Steal

- **Supersede by closing a window, and select reads by window.** Keep the old
  row, end it where the new one starts, and let an as-of read fall out of one
  predicate on every surface.
- **Make ingest storage-only and idempotent by content hash.** Summarisation is
  a separate, explicit pass a caller can re-run with `force`.
- **Search digests and bodies through separate indexes,** so the per-turn
  injection never matches on text it will not show.
- **Put the scope predicate inside the SQL that ranks,** next to the window,
  rather than filtering after retrieval.

### Avoid

- **Writing the system's action time into the validity column.** A delete or a
  correction is a fact about the store; keep its time apart from when the
  value held, and never overwrite the insert time.
- **Letting a model argument override an operator's off switch** for a write
  into a store other users read.
- **A cadence counted over a capped history,** or any trigger computed from
  data a retention rule has already trimmed.
- **An as-of search prefiltered by an index of the present.**
- **Two stores that rewrite one serialized row under different locks.**

### Fit

This suits a team that wants a drop-in OpenAI endpoint with per-session memory
it can read as files, and an app-wide document store it controls through REST.
The Global Wiki is a good shape for ingested documents where the source system
owns correctness and a past state must be answerable. It is not a store of
user beliefs: nothing distinguishes a doubted fact, writers are not recorded,
and per-user memory beyond one session has no home. Anyone who needs the
second time axis, or several Postgres instances, should plan to add both.

## 12. Open Questions

- Is the Global Wiki meant to hold per-user facts from `memory_save`, and if so,
  where would a user dimension go?
- Should the as-of search on the File store build its index from every
  revision, or fall back to a scan when `asOf` is set?
- Does Kortexio Cloud run this tree, the Postgres stores, or another service,
  and how does a `cmk_live_` key bind a tenant?
- Is `WorkingMemory` meant to be written by a tool or by the loop?

## Appendix: File Index

- **Storage and schema:** `src/ContextMemory.Core/Models/GlobalWikiModels.cs`,
  `src/ContextMemory.Infrastructure/Persistence/Postgres/ContextMemoryDbContext.cs`,
  `src/ContextMemory.Infrastructure/Migrations/20260803120000_AddGlobalWikiTemporalAndFts.cs`,
  `src/ContextMemory.Core/Session/SessionModels.cs`, `WorkingMemory.cs`.
- **Global Wiki:** `src/ContextMemory.Core/GlobalWiki/GlobalWikiService.cs`,
  `GlobalWikiScoring.cs`, `GlobalWikiAliasLexicon.cs`, `GlobalWikiDigestGenerator.cs`;
  `src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresGlobalWikiStore.cs`,
  `src/ContextMemory.Infrastructure/Wiki/FileGlobalWikiStore.cs`.
- **Session memory:** `src/ContextMemory.Core/Session/` (maintainer, compactor,
  compiler, settings, queue, processor),
  `src/ContextMemory.Infrastructure/Session/`, `PostgresSessionStore.cs`,
  `PostgresSessionArtifactStore.cs`.
- **Context assembly:** `src/ContextMemory.Core/Engine/ChatRequestEnricher.cs`,
  `SystemPromptBuilder.cs`, `ChatPostProcessor.cs`, `ContextEngine.cs`.
- **API and MCP:** `src/ContextMemory.Api/Endpoints/GlobalWikiEndpoint.cs`,
  `SessionRecallEndpoint.cs`, `AdminSessionsEndpoint.cs`,
  `src/ContextMemory.Api/Middleware/AuthMiddleware.cs`, `mcp-server/server.mjs`,
  `src/ContextMemory.Infrastructure/Agentic/GlobalWikiToolExecutor.cs`,
  `DocumentToolsExecutor.cs`.
- **Tests and benchmark:** `tests/ContextMemory.Api.Tests/GlobalWikiServiceTests.cs`,
  `IntegrationTests.cs`, `SessionWikiSettingsTests.cs`, `SessionWikiCompilerTests.cs`;
  `benchmarks/README.md`, `benchmarks/tasks/`.

### Recorded searches

Run from the tree root at the pinned revision. Each pattern was first run
against a term it ought to match.

- `git grep -n -E 'cmk_' -- src` — no match; control `git grep -c -E 'cm_live' -- src` matches `appsettings.json` and `ApiKeyGenerator.cs`.
- `git grep -n -E 'new WorkingMemory|\.WorkingMemory|RecordTool\(|WorkingMemoryItem' -- src` — the budget weight, the ranker's read and the Postgres snapshot copy; no constructor call.
- `git grep -n -E 'GlobalWikiDocuments\.Remove|ExecuteDelete|DELETE FROM global_wiki' -- src` — no match; control `git grep -n -E 'SessionRecords\.Remove' -- src` matches `PostgresSessionStore.cs:193`, `:228`.
- `git grep -n -i -E 'tombstone|blocklist|denylist|rejected_value' -- src` — only the admin UI's MCP tool denylist.
- `git grep -n -i -E 'unique|IsUnique' -- src/ContextMemory.Infrastructure` filtered to `wiki` — no match; control `git grep -c -i -E 'CreateIndex' -- src/ContextMemory.Infrastructure` matches two migrations.
- `git grep -l -E 'PostgresGlobalWikiStore|PostgresSessionStore|PostgresSessionArtifactStore' -- tests` — no match; control `git grep -l -E 'FileGlobalWikiStore' -- tests` matches `GlobalWikiServiceTests.cs`.
- `git ls-files benchmarks/results` — only `.gitkeep`; control `git ls-files benchmarks | grep -c -i -E 'bench'` — 18.
- `git grep -n -i -E 'arxiv|bibtex|citation'` — no match; control `git grep -c -i -E 'agpl'` matches `LICENSE`.
- `git ls-files | grep -c -i -E 'security\.md'` — 0; control `git ls-files | grep -c -i -E 'readme\.md'` — 10.
- `git grep -n -i -E 'audit' -- src` — the audit route, its service and store listings over revision rows, comments, and `AgentTrace`; no mutation-event table.

## History

**2026-12-15** — [`aaed851b8bf32c77a2554ddacea2d851d4de661b`](https://github.com/Kortexio/ContextMemory/commit/aaed851b8bf32c77a2554ddacea2d851d4de661b) — first report, at the 0.3.1-beta launch-hardening commit dated 15 November 2026. Two marks, `scope_enforced` and `negative_eval`; `bitemporal` is withheld for the reason in [section 5](#5-memory-data-model). Screened before reading: two unpinned dependency surfaces, nothing executed, no SECURITY.md. Read only, with `git grep` and `sed`; nothing installed, built or run.
