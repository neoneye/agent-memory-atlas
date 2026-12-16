---
title: "Gemdex"
eyebrow: "A coding-agent MCP memory: one global pool, a title-index recall, an outcome ledger beside it, and a person who deletes what a judge flags"
description: "An MCP memory for coding agents: one global pool of agent-written notes and session digests, hybrid recall by title index, and person-approved duplicate cleanup."
root: ../..
page_kind: system
source_name: "nikships/gemdex"
source_url: https://github.com/nikships/gemdex
archive_name: "nikships--gemdex"
revision: 535481e0f9f8ab8c0bfb62837ddc9d19987fcd57
revision_url: https://github.com/nikships/gemdex/commit/535481e0f9f8ab8c0bfb62837ddc9d19987fcd57
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with every package.json and pyproject.toml; no rider. The EmbeddingGemma 2 weights are downloaded at install, not bundled"
size: "33,088 non-test lines of TypeScript, TSX, Python and Swift across six packages; the memory core is packages/core/src (9,328 lines), with memory-store.ts at 1,392"
activity: "271 commits from 25 May to 8 December 2026, 76 of them by github-actions[bot]; version 1.0.54"
tests: "664 TypeScript test cases in 42 files, 263 Python tests in 11 files and two Swift test files, committed"
capabilities: ""
stack_storage: "lancedb, postgres, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A parent memory: title, full text, created and updated times and up to 18 attachments, chunked into rows for search and returned whole. A session digest is the same unit under the id chat:source:sessionId, with the cleaned transcript as a blob"
  storage: "Local: LanceDB under ~/.gemdex with one row per text chunk or embedded media file and parent metadata duplicated on every row, blobs on disk, and stats.json, ingest.json and hygiene.json beside it. Self-hosted: Postgres with pgvector, and file or S3 blobs"
  retrieval: "Dense EmbeddingGemma 2 (local) or Gemini (server) plus BM25 or Postgres full text, fused by reciprocal rank and resolved to whole parents. The MCP tool returns ten titles and ids; get_memory opens one body"
  write: "Agent tools save_memory and update_memory, synchronous with on-device embedding; session digests written by a Claude Code or OpenRouter call per transcript, from the CLI, the app or an auto-ingest timer"
  update_delete: "Update replaces every row and blob under the same id; delete removes rows and blobs. The agent holds delete_memory on stdio only. Duplicate cleanup deletes only what a person selects from a model-judged report"
  scoping: "None. One global pool per machine or per self-hosted deployment, shared across every repository and session; the backend contract names this as the public model"
  integration: "Seven stdio MCP tools, a localhost sidecar for a native macOS app, a six-tool Streamable HTTP MCP under single-account Google OAuth, a /v1 REST API and a web manager"
  background: "Optional auto-ingest of new coding-agent sessions while the app is open; hygiene scans and judging start only when a person asks"
  trust: "None on the memory. A per-client ledger counts worked, failed and stale reports by id and shows them beside titles; an opt-in flag scales rank by 0.6 to 1.4. Hygiene verdicts sit in a report and filter nothing"
  strengths: "Embed before destroying on every overwrite; a title index that keeps bodies out of context; a duplicate-cleanup flow that requires a kept memory, refuses partially read members and re-checks every member's updatedAt before deleting; model calls isolated from tools, hooks and settings"
  risks: "No scope at all; outcome stats keyed by id survive a correction; a re-uploaded session on the self-hosted path overwrites a corrected digest and restores a deleted one; delete leaves LanceDB versions on disk; no test asserts a deleted or replaced memory stays out of recall"
---

## 1. Executive Summary

Gemdex is an MCP memory for coding agents. The agent saves notes into one
global pool, and an optional pipeline digests past Claude Code, Codex, Factory
and Antigravity sessions into more notes. Recall is hybrid dense and BM25,
resolved to whole memories, and the agent sees only ten titles until it opens
one. The notable parts are a write path that embeds before it destroys anything,
and a duplicate cleanup in which a model judges and only a person deletes. The
weakness is that nothing in the pool can be wrong in a way the system records.
There is no scope, no status and no correction history. The
`worked`/`failed`/`stale` ledger only ranks, and only when a flag is set.

It runs two ways that do not share a pool. Locally, `npx gemdex-mcp` embeds
on-device with EmbeddingGemma 2 through MLX on Apple Silicon and stores in
LanceDB under `~/.gemdex`. Self-hosted, a TypeScript server keeps Postgres with
pgvector and embeds with Gemini, behind a Python HTTP MCP and a web manager. No
paper or benchmark is in the tree; `docs/MLX_MODELS.md` cites the model
publisher's figures and calls its own check *"A smoke check, not a retrieval
benchmark"* (`docs/MLX_MODELS.md:220`).

**Licence.** MIT, in `LICENSE` and in every `package.json` and
`pyproject.toml`, with no rider. The one component under other terms is the
embedding model, which `npx gemdex-mcp install` downloads rather than ships;
the tree states its licence only in `CHANGELOG.md`.

## 2. Mental Model

A memory is a titled text with optional attachments, written by the agent or by
a digest of one coding session. It is ground truth from the moment the write
returns. There are no states: a memory exists or it does not
(`packages/core/src/memory/types.ts:43-58`).

**How a thing becomes a memory.** The agent calls `save_memory` when it
*"learn[s] durable, cross-session facts"*, credentials included, under server
instructions that ask it to call `recall` first and `report_outcome` after
(`packages/mcp/src/index.ts:32-39`). The digest path turns one transcript into
one memory under `chat:<source>:<sessionId>`
(`packages/core/src/ingest/digester.ts:178-180`). Neither path asks anyone.

**How it stops being one.** Three ways, all destructive. `update_memory`
replaces the text under the same id, and the old text is gone
(`packages/core/src/memory/memory-store.ts:904-924`). `delete_memory` removes
rows and blobs (`:1136-1142`). A hygiene run clusters near-duplicates, a model
labels each member `keep`, `duplicate`, `superseded` or `contradicted`, and a
person deletes the ones they select
(`packages/core/src/hygiene/hygiene-manager.ts:49-57`).

**Two signals sit beside the pool and change no memory.** A save that lands
near an existing memory, at centroid cosine 0.93 or above, returns an advisory
naming it; the save has already happened
(`packages/core/src/memory/memory-store.ts:588-611`). And `report_outcome`
increments a per-id counter in `~/.gemdex/stats.json`, which recall prints as
a track-record line (`packages/mcp/src/handlers.ts:543-572`). A memory reported
`failed` ten times is still returned, still opened and still believed; the line
beside it is the only difference.

```mermaid
%% caption: Gemdex writes straight into one pool; outcome counts and hygiene verdicts sit beside it, and only a person's delete removes anything
flowchart TD
  agent["Coding agent<br/>save_memory<br/>update_memory"]
  digest["Session digest<br/>id chat:source:session"]
  agent --> write
  digest --> write
  write["writeMemory<br/>embed first, then<br/>replace rows by id"]
  write --> pool["One global pool<br/>no scope, no status"]
  pool --> near{"Centroid cosine<br/>0.93 or more?"}
  near -->|"advisory, save kept"| agent
  pool --> recall["recall: ten titles<br/>hybrid RRF"]
  recall --> open["get_memory<br/>full body"]
  open --> outcome["report_outcome<br/>worked, failed, stale"]
  outcome --> stats["stats.json by id<br/>kept across updates"]
  stats -->|"rank x 0.6 to 1.4,<br/>flag off by default"| recall
  stats ~~~ scan
  scan["Hygiene scan<br/>clusters, no model"]
  pool --> scan
  scan --> judge["Model judge<br/>keep, duplicate,<br/>superseded, contradicted"]
  judge --> report["hygiene.json<br/>members stay live"]
  report --> person{"Person in the app"}
  person -->|"delete selected"| gone["Rows and blobs<br/>removed"]
  person -->|"dismiss"| hidden["Cluster id hidden<br/>from later scans"]
  gone ~~~ upload
  upload["Self-hosted re-upload<br/>of the same session"]
  upload -->|"same id, upsert"| write
```

## 3. Architecture

Six packages. `core` holds `MemoryStore`, the embedding providers, ingestion,
hygiene and a shared HTTP router. `mcp` is the stdio server, CLI and desktop
sidecar. `server` is the self-hosted `/v1` API over Postgres. `mcp-http` and
`web` are Python services in front of it. `app` is a SwiftUI macOS manager.
The `MemoryBackend` interface is the seam, and its comment fixes the model:
*"one global pool, parent-document chunking with full-parent recall results"*
(`packages/core/src/memory/backend.ts:16-21`).

**Local.** The stdio server and the sidecar build the same backend over
`~/.gemdex/lance`, so a memory the agent saves appears in the app
(`packages/mcp/src/memory.ts:15-32`). Each text chunk and each embedded image,
audio or video file is a LanceDB row. The parent's title, full text and
attachment list are copied into every row's `metadata` column
(`packages/core/src/memory/memory-store.ts:67-87`). Attachment bytes are files
under `~/.gemdex/blobs`. Writers take an in-process queue plus a `mkdir`
lock directory that is never stolen
(`packages/core/src/vectordb/lancedb-vectordb.ts:83-93`).

**Self-hosted.** `gemdex_memory_documents`, `gemdex_memory_attachments`,
`gemdex_memory_chunks` and `gemdex_attachment_blobs`, with no owner, tenant or
project column on any of them
(`packages/server/src/postgres-migrations.ts:19-26`, `:115-162`). The HTTP MCP
admits exactly one verified Google account
(`packages/mcp-http/src/gemdex_mcp_http/auth.py:76-98`).

### Deployment and ergonomics

Local needs an Apple Silicon Mac, Node 24 or newer, and what the README puts
at a 1.45 GB download of managed Python, MLX and pinned model weights. After that, saving and recall
run offline with no key. Ingestion and hygiene call a model: the user's Claude
Code login by default, or an OpenRouter key. Self-hosting is one install script
that starts Postgres, the server, HTTP MCP and the web manager under Docker
Compose and needs a Gemini key. The local store is LanceDB and JSON files, not
hand-editable; `exportJsonl` and `exportAll` produce portable JSONL
(`packages/core/src/memory/memory-store.ts:1234-1257`).

## 4. Essential Implementation Paths

- **Save.** `MemoryToolHandlers.handleSaveMemory` resolves any attachment
  paths and calls `store.save` (`packages/mcp/src/handlers.ts:230-251`).
  `saveUnlocked` mints a UUID, calls `writeMemory`, then runs
  `findSimilarParents` on the vectors the write already computed
  (`packages/core/src/memory/memory-store.ts:592-611`).
- **The shared write.** `writeMemory` serves save, update and import. It
  refuses an empty memory before any destructive step (`:474-478`), embeds
  every chunk and media file first (`:482-501`), and only then deletes the
  prior rows and blobs and inserts the new ones (`:516-546`). On failure it
  restores the previous rows from a snapshot taken when legacy indexes exist
  (`:504-514`, `:559-572`).
- **Recall.** `MemoryStore.recall` refuses while any legacy index holds rows,
  over-fetches four chunks per wanted memory, runs dense plus BM25 through
  `hybridSearch` with RRF at k=100, and resolves rows to parents
  (`:711-756`, `:783-797`, `:867-891`). The MCP handler shows ten titles and ids
  and, when the stats ledger has an entry, a track-record line
  (`packages/mcp/src/handlers.ts:259-305`).
- **Open.** `handleGetMemory` is the only MCP path that returns a body, and the
  only one that increments `recallCount` (`:311-344`).
- **Outcome.** `handleReportOutcome` checks the id exists and calls
  `MemoryStatsStore.recordOutcome`, which rewrites `stats.json` atomically
  (`:543-572`; `packages/core/src/stats/memory-stats-store.ts:83-94`,
  `:138-143`).
- **Update.** `update_memory` takes full `content` or literal `edits` applied
  client-side to the current text, then `store.update`; the handler's comment
  says the read-modify-write is last-write-wins
  (`packages/mcp/src/handlers.ts:374-419`).
- **Delete.** `handleDeleteMemory` deletes and then clears stats
  (`:582-603`). The sidecar's REST delete does not clear them
  (`packages/core/src/http/http-api.ts:422-429`).
- **Ingest.** `IngestManager` selects only files the ledger has never seen
  and skips files touched in the last ten minutes. It digests each with a
  structured call and writes it through `importRecords` before recording the
  file in `~/.gemdex/ingest.json` (`packages/core/src/ingest/ingest-manager.ts:365-371`,
  `:562-615`; `packages/core/src/ingest/session-scanner.ts:8`, `:90-112`).
- **Hygiene.** `scan` clusters from stored vectors with no model call;
  `start` judges clusters four at a time and writes `hygiene.json` after each;
  `apply` deletes; `dismiss` hides a cluster id
  (`packages/core/src/hygiene/hygiene-manager.ts:105-128`, `:152-261`,
  `:268-303`). The sidecar routes are `POST /hygiene/scan|start|apply|dismiss`
  (`packages/mcp/src/serve.ts:776-855`).
- **Tests.** `packages/core/src/memory/memory-store.test.ts` (1,793 lines),
  `packages/core/src/hygiene/hygiene-manager.test.ts`,
  `packages/mcp/src/handlers.test.ts`, `packages/server/src/postgres.test.ts`
  and the Python suites under `packages/mcp-http/tests` and
  `packages/web/tests`.

## 5. Memory Data Model

The public record is `id`, `title`, `content`, `attachments`, `createdAt`,
`updatedAt` (`packages/core/src/memory/types.ts:48-58`). The comment says the
metadata is *"never used for ranking"* (`:43-47`). There is no source, author,
agent, session, confidence, status or validity field.

**Scope.** None. Neither the LanceDB rows nor the Postgres tables carry a key
that could separate users, projects or agents, and no read takes one (recorded
searches). The README states it as the product: one pool per machine, shared
across repositories.

**Time.** Agent saves stamp both times with the clock. Digests take
`createdAt` and `updatedAt` from the session's first and last message
(`packages/core/src/ingest/ingest-manager.ts:579-586`). So a digest's
`updatedAt` is when the work happened, not when it was recorded, and nothing
stores the second.

**Identity.** Saves mint UUIDs. Digests are deterministic,
`chat:<source>:<sessionId>`, and the import path upserts by id
(`packages/core/src/memory/memory-store.ts:1269-1305`). Ingested ids are what
make a re-digest replace rather than duplicate.

**Side files.** `stats.json` holds per-id counters and the last outcome with an
optional 500-character note (`packages/core/src/stats/memory-stats-store.ts:12-28`).
`ingest.json` maps a transcript path to its memory id, model and prompt hash
(`packages/core/src/ingest/ingest-ledger.ts:6-11`). `hygiene.json` holds the
latest report, the dismissed cluster ids and `deletedIds`
(`packages/core/src/hygiene/types.ts:75-85`).

## 6. Retrieval Mechanics

Text recall embeds the query with the model's query prompt and runs LanceDB's
dense search and full-text search in parallel, each fetching at least 40
candidates, fused by reciprocal rank
(`packages/core/src/vectordb/lancedb-vectordb.ts:292-345`). A full-text failure
degrades to dense only with a warning. Media queries add one dense branch per
file, fused again by RRF (`packages/core/src/memory/memory-store.ts:749-780`).
The best-scoring row picks each parent's score and the parent is returned whole.

The Postgres path does the same in SQL: pgvector cosine distance below 1, and
`ts_rank_cd` over `to_tsvector('english', content)`, fused and resolved to
documents (`packages/server/src/postgres.ts:325-391`, `:760-814`).

The MCP surface is the budget. `recall` returns titles and ids only, a fixed
ten, with no limit argument (`packages/mcp/src/handlers.ts:112`, `:259-305`).
The model decides what to open. Nothing is injected automatically: there is no
hook, and the server's instructions ask the agent to recall before work.

**Trust ranking.** With `GEMDEX_TRUST_RANKING=true` the handler fetches twenty,
multiplies each score by
`clamp((1 + 0.08 ln(1+worked)) / (1 + 0.20 ln(1+failed+stale)), 0.6, 1.4)`
and cuts to ten (`:169-174`, `:274-285`, `:352-357`). The flag is off by
default, and nothing excludes a memory on its record.

**Failure modes.** Every repository's memories compete in one ranking. An
update leaves the track record keyed to the id, so a corrected memory keeps
its `⚠` line and, with the flag on, its penalty. Recall refuses outright while
a legacy embedding index still holds rows, which the code prefers to silently
omitting them (`packages/core/src/memory/memory-store.ts:851-860`).

## 7. Write Mechanics

**Agent writes** are hot-path and synchronous: chunk at 1,500 characters with
200 overlap, embed through the local MLX worker in batches of 16, insert, then
look for similar parents (`packages/core/src/memory/chunker.ts:17-18`;
`packages/core/src/memory/memory-store.ts:351-359`, `:588-611`). The new memory
is searchable when the call returns. Whether LanceDB's full-text arm covers
rows added after its index was built is not settled in this tree: the index is
created once per collection and nothing re-optimizes it
(`packages/core/src/vectordb/lancedb-vectordb.ts:140-166`).

**Near-duplicate advisory.** `findSimilarParents` reuses the save's vectors,
takes 20 approximate neighbours of their centroid, rescores up to eight by exact
centroid cosine and returns at most three at or above 0.93
(`packages/core/src/memory/memory-store.ts:641-695`;
`packages/core/src/utils/centroid.ts:19`). The handler tells the agent to
consolidate with `update_memory` *"or confirm with the user which should win"*
(`packages/mcp/src/handlers.ts:209-219`). Both memories are already stored.

**Digest writes** are batch. A structured call asks for a title, narrative,
reproduction steps, tools, `credentials_and_config` and gotchas
(`packages/core/src/ingest/digester.ts:30-63`). The Claude Code runner passes
no tools, no setting sources, hooks disabled, an empty MCP config and no
session persistence (`packages/core/src/inference/claude-code.ts:254-264`).
Concurrency is four with three attempts per session.

**Correction and deletion.** An update overwrites in place, with no prior
version kept. A delete removes LanceDB rows and blobs; nothing in the tree
calls LanceDB's optimize or cleanup, so the deleted rows stay in earlier table
versions on disk, the [layer below
delete](../../overview/#the-layer-below-delete-what-the-storage-engine-does-with-the-vector)
the atlas describes for LanceDB.

**Operational cost.** Saves cost one local embedding pass and no model call.
Digests cost one model call per new session, estimated before a run at Haiku
list price. Hygiene judging costs one call per cluster and runs only on a
person's request. No pass rewrites the store, except a migration between
embedding models, which re-embeds every memory once.

## 8. Agent Integration

Seven stdio tools: `save_memory`, `recall`, `get_memory`, `update_memory`,
`report_outcome`, `read_attachment`, `delete_memory`
(`packages/mcp/src/tool-names.ts`). The HTTP MCP exposes six, and its test
asserts there is no delete, with the docstring *"deletion is a human action in
the app"* (`packages/mcp-http/tests/test_server.py:30-34`). The stdio tool
description tells the agent to delete when a memory is wrong *"or the user
asks to forget it"*, confirming *"when deletion intent is unclear"*
(`packages/mcp/src/index.ts:79-82`). The two surfaces therefore disagree on
whether the agent may delete.

The agent has full authority over content: create, overwrite, delete on stdio,
and report outcomes about anything it opened. Attachments may be given as a
local path, which the server reads off disk
(`packages/mcp/src/attachment-path.ts:93-104`). Adapting it to another MCP
client is a config line.

## 9. Reliability, Safety, and Trust

**Provenance.** None on an agent save: no agent, session, repository or source
is recorded. A digest's provenance is its id and a footer naming the transcript
file. Agent text and digest text are equally authoritative on recall.

**Poisoning.** Nothing screens a write. A prompt-injected instruction to save a
false fact is stored and recalled in every repository from then on, since there
is no scope to contain it.

**Secrets.** The save tool and the server instructions ask the agent to keep
*"user-shared paths or credentials"* (`packages/mcp/src/index.ts:36`, `:44`),
the digest schema asks where keys and tokens live (`digester.ts:59-63`), and
every digest stores the cleaned transcript as a blob. The README says memory is
plaintext and that Gemdex *"provides no secret redaction"*; the tree has no
redaction code (recorded searches). The attachment path reader accepts a
caller-supplied `mimeType`, so any file the user can read can be stored and
read back through `read_attachment` (`attachment-path.ts:93-104`). The stdio
server runs as the user, so this widens nothing the agent's own shell lacks; it
does mean a secret file can enter the global pool.

**Correction that does not hold on one path.** Locally, a deleted digest stays
deleted: the ledger is keyed on the transcript path and only never-seen files
are digested (`packages/core/src/ingest/ingest-manager.ts:365-371`). Self-hosted
uploads have no ledger. `ingestOne` digests and imports under the deterministic
id without reading what is there, and its header calls that an upsert by design
(`packages/core/src/ingest/uploaded-session.ts:16-19`, `:160-176`). Uploading
the same session again restores a digest a person deleted and overwrites one
they corrected.

**Concurrency.** Memory writes are serialized across processes by the lock
directory. `stats.json` is read-modify-write with no lock, shared by the stdio
server and, on one host, the Python HTTP MCP
(`packages/mcp-http/src/gemdex_mcp_http/stats.py:1-8`), so concurrent reports
can lose an increment. `update_memory` with `edits` is last-write-wins by its
own comment.

**Stats drift.** Only the MCP delete clears stats. A delete from the app, the
REST route or hygiene leaves the counters keyed to a dead id.

**Hygiene, the strongest part.** The judge prompt requires at least one `keep`
per cluster and quoted evidence for every other verdict
(`packages/core/src/hygiene/judge.ts:17-31`). `getReport` marks a finding
unsafe to bulk-apply when the judge saw a truncated member or when its
`supersededBy` is not a kept member (`hygiene-manager.ts:75-90`). `apply` with
the report's `scannedAt` refuses unless the cluster has a keeper, every member's
`updatedAt` is unchanged, and the target has no attachments (`:268-285`). The
app sends `scannedAt` and asks for confirmation
(`packages/app/Sources/GemdexMemory/HygieneModel.swift:395-405`,
`Views/HygieneView.swift:359-370`). The check is
the caller's option: `apply` without `scannedAt` deletes whatever ids it is
given (`packages/mcp/src/serve.ts:833-843`).

**Marks.** None, and four came close.

- **`human_review` — withheld.** The memory never waits. Hygiene findings are
  proposals to delete, reviewed by a person on a token-guarded localhost
  sidecar the agent's tools do not reach (`serve.ts:885-913`). But the member
  stays live and recallable throughout. Nothing is admitted or withheld pending
  the review, and on stdio the agent can delete the same memory directly with
  `delete_memory`.
- **`trust_state` — withheld.** `worked`, `failed`, `stale` are counters, not a
  state (`memory-stats-store.ts:12-22`). They are read for display and, behind
  an off-by-default flag, for a rank multiplier floored at 0.6. Hygiene's four
  verdicts are discrete, but they live in a report and no read path consults
  them (recorded searches).
- **`audit_log` — withheld.** `hygiene.json` appends deleted ids, but only
  those deleted through `apply`, with no time or actor, inside a file whose
  report is rewritten on each run (`packages/core/src/hygiene/hygiene-report.ts:58-69`,
  `:92-100`). Saves, updates and other deletes leave no record.
- **`tombstone` — withheld.** The dismissed-cluster list is keyed on the hash of
  the member ids (`packages/core/src/hygiene/candidate-finder.ts:14-18`), and
  the ingest ledger on a transcript path. Each stops one repeat of one
  operation. Neither is keyed on a value, and the upload path shows what that
  costs.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific. `memory-store.test.ts` covers parent
resolution, chunking, the embed-before-delete rollback, the cross-process lock
(*"never steals a stale lock"*), legacy migration and the similarity advisory.
`hygiene-manager.test.ts` pins the bulk-delete refusals: a blocked finding, a
stale `scannedAt`, and a cluster with no keeper
(`packages/core/src/hygiene/hygiene-manager.test.ts:217-225`).

**`negative_eval` — withheld.** Delete tests assert that `get` returns null and
that `list` is empty on a store that held only the deleted memory
(`packages/core/src/memory/memory-store.test.ts:348-353`;
`packages/server/src/postgres.test.ts:191-193`). The `/v1` test asserts a 404
by id after delete (`packages/server/src/server.test.ts:389-398`). No case runs
`recall` after a delete or an update and asserts that the removed or replaced
text is absent from a populated result (recorded searches). An empty-list
assertion over an emptied store passes for a `list` that returns nothing.

There is no retrieval-quality evaluation and no benchmark result in the tree.

## 11. For Your Own Build

### Steal

- **Embed before you delete.** Compute every vector for the replacement first,
  then clear the old rows, so a failed provider call leaves the memory intact.
- **Return titles, not bodies, from search.** Make opening a memory a second,
  deliberate call, and count that call, not the search hit, as use.
- **Require a survivor before deleting duplicates.** A cluster whose judge
  named no `keep`, or whose survivor was not read in full, is not eligible for
  bulk deletion.
- **Re-check freshness at apply time.** Compare each member's `updatedAt` with
  the judged snapshot and refuse when anything moved.
- **Isolate background model calls.** Run the digest and the judge with no
  tools, no hooks, no MCP servers and no session persistence.

### Avoid

- **Outcome counters keyed to an id that outlives its content.** Reset or
  version the record when the text changes, or a fixed memory carries its old
  failures.
- **Upsert by deterministic id from a path a person can repeat.** Check for a
  prior deletion or a human edit before overwriting.
- **A verdict nothing reads.** If a judge can say `contradicted`, let recall
  exclude it while a person decides.
- **Asking the agent to save credentials into a store with no redaction and
  no scope.**

### Fit

This suits one developer on an Apple Silicon Mac who wants notes to follow them
across repositories. They need to tolerate a single shared pool and review
duplicates by hand from time to time. The local install is complete:
offline embeddings, a native manager and careful write paths. Anyone with
clients or employers whose material must not meet in one prompt should not use
it, because there is no scope to add later short of a schema change. Anyone who
needs to know why the agent believes something will find nothing to ask.

## 12. Open Questions

- Does LanceDB 0.21's full-text search cover rows inserted after
  `createIndex`, given that nothing re-optimizes the index?
- Is the stdio `delete_memory` meant to coexist with the HTTP surface's
  position that deletion is a human action?
- Should `update_memory` reset or archive the outcome counters?
- Will the self-hosted upload path gain a ledger or a deletion check?
- Is `apply` without `scannedAt` kept for a client other than the app?

## Appendix: File Index

- **Storage and schema:** `packages/core/src/memory/memory-store.ts`,
  `packages/core/src/memory/types.ts`, `packages/core/src/memory/backend.ts`,
  `packages/core/src/memory/blob-store.ts`,
  `packages/core/src/vectordb/lancedb-vectordb.ts`,
  `packages/server/src/postgres.ts`, `packages/server/src/postgres-migrations.ts`.
- **Write path:** `packages/mcp/src/handlers.ts`,
  `packages/mcp/src/attachment-path.ts`, `packages/core/src/memory/chunker.ts`,
  `packages/core/src/memory/content-edits.ts`.
- **Retrieval:** `MemoryStore.recall`, `LanceDBVectorDatabase.hybridSearch`,
  `PostgresMemoryBackend.recall`.
- **Outcome ledger:** `packages/core/src/stats/memory-stats-store.ts`,
  `packages/mcp-http/src/gemdex_mcp_http/stats.py`.
- **Ingestion:** `packages/core/src/ingest/ingest-manager.ts`, `digester.ts`,
  `ingest-ledger.ts`, `session-scanner.ts`, `uploaded-session.ts`,
  `packages/mcp/src/auto-ingest.ts`.
- **Hygiene:** `packages/core/src/hygiene/` (`hygiene-manager.ts`, `judge.ts`,
  `candidate-finder.ts`, `hygiene-report.ts`), `packages/mcp/src/serve.ts`.
- **MCP and APIs:** `packages/mcp/src/index.ts`,
  `packages/core/src/http/http-api.ts`, `packages/mcp-http/src/gemdex_mcp_http/`.
- **Tests:** the files named in sections 4 and 10.
- **Not read:** the Swift app beyond its hygiene apply call, the web frontend,
  `website/`, `deploy/`, `scripts/install.sh`, the OpenRouter and MLX install
  code, and the transcript parser's per-source details.

### Recorded searches

Checked against the checkout at the pinned revision with `git grep` from the
tree root. Each pattern was first run against a term it ought to match.

- `git grep -n -i -E 'user_id|userid|tenant|namespace|project_id|projectid|agent_id|agentid|workspace_id' -- packages/core/src packages/server/src packages/mcp/src packages/mcp-http/src ':!*test*'` — no match; control `git grep -c -i -E 'relativePath' -- packages/core/src/memory/memory-store.ts` — 31.
- `git grep -n -i -E 'audit|event_log|eventlog|mutation_log|history_table|memory_events' -- packages ':!*test*' ':!*.lock'` — the judge prompt's "auditing" and one README line; no event table or log.
- `git grep -n -E 'workedCount|failedCount|staleCount|verdict' -- packages/core/src/memory packages/core/src/vectordb packages/server/src` — no match; control `git grep -n -E 'staleCount' -- packages/mcp/src/handlers.ts` matches the display and multiplier lines.
- `git grep -n -i -E 'redact|secret|scrub' -- packages/core/src packages/mcp/src ':!*.test.ts'` — S3 credential fields in `blob-store.ts` and a settings comment; no redaction.
- `git grep -n -E 'optimize\(|compact|cleanupOlderThan' -- packages/core/src packages/mcp/src` — comments about compact tool lines only; no LanceDB optimize or cleanup call.
- `git grep -n -E 'removeStats|remove_stats' -- ':!*test*'` — `handlers.ts:594` and the definition; no other caller.
- `git grep -n -i -E "(it|test)\(['\"][^'\"]*(delet|remov|forget)[^'\"]*recall|(it|test)\(['\"][^'\"]*recall[^'\"]*(delet|remov|forget|exclud)" -- '*.test.ts' 'packages/*/tests/*.py'` — `server.test.ts:325` only, whose recall runs before its delete; control `git grep -c -i -E "(it|test)\(['\"][^'\"]*recall" -- packages/core/src/memory/memory-store.test.ts` — 12.
- `git grep -n -i -E 'arxiv|bibtex|@article|citation|doi\.org|longmemeval|locomo|benchmark' -- ':!*.lock' ':!pnpm-lock.yaml' ':!website/package-lock.json'` — three lines in `docs/MLX_MODELS.md`, about the model publisher's figures and a smoke check.

## History

**2026-12-15** — [`535481e0f9f8ab8c0bfb62837ddc9d19987fcd57`](https://github.com/nikships/gemdex/commit/535481e0f9f8ab8c0bfb62837ddc9d19987fcd57) — first report, at `535481e` (a CI commit bootstrapping pnpm on build machines, version 1.0.54, dated 8 December 2026). No mark; `human_review`, `trust_state`, `audit_log`, `tombstone` and `negative_eval` are each withheld with the reason in [section 9](#9-reliability-safety-and-trust) and [section 10](#10-tests-evals-and-benchmarks). Screened before reading: `server.json` flagged as a run surface, build-time execution in two `package.json` files and two pytest `conftest.py` files, floating ranges in six manifests, and an `AGENTS.md`. Read only, with `git grep` and `sed`; nothing installed, built or run.
