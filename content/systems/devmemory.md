---
title: "DevMemory"
eyebrow: "A per-project SQLite memory over MCP whose duplicate check blocks the archived value and admits the corrected one"
description: "A local MCP server and CLI that keeps typed coding-agent memories per project in SQLite with FTS5 search, supersession, an audit trail and secret redaction."
root: ../..
page_kind: system
source_name: "vasikmansuri/devmemory"
source_url: https://github.com/vasikmansuri/devmemory
archive_name: "vasikmansuri--devmemory"
revision: 52f0416fc6c5e1df2e7133dee61b34fc9c92d0fb
revision_url: https://github.com/vasikmansuri/devmemory/commit/52f0416fc6c5e1df2e7133dee61b34fc9c92d0fb
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with package.json; no rider"
size: "3,995 lines of TypeScript in 25 files under src; the memory is core/engine.ts (1,259 lines), db/migrations.ts (176), search/retriever.ts (115), core/context.ts (101) and mcp/tools.ts (542)"
activity: "16 commits from 15 October to 2 November 2026, 15 by the author under two spellings and one README commit merged from a contributor; package version 0.1.2"
tests: "106 vitest declarations, two of them it.each, in 14 files (2,600 lines with the eval corpus), run by ci.yml on three operating systems and three Node versions"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "every read of the memories table | src/search/retriever.ts:5-13, :32-54, src/core/engine.ts:400-408, :410-420, :882-896, src/mcp/tools.ts:129-138 | RetrievalFilters makes projectId a required field and filterSql opens every WHERE with m.project_id = ?; both retrievers, list, the context bundle and findSimilar build their filters through it, and get, update, forget and link load rows through row(), which adds AND project_id = ?. The MCP server resolves the project once from the directory it was started in, and no tool takes a project argument. Limits: the isolation tests query an empty second project, so they would also pass against a retriever that returned nothing | test/unit/isolation.test.ts:8-44, test/integration/mcp.test.ts:215-241"
  audit_log: "the memory_events table | src/db/migrations.ts:79-91, src/core/engine.ts:449-467, :625-640, :798-799, :815-836, :1034, :1229-1232 | event() inserts one row per mutation with project, memory id, event name, actor and a JSON detail; save writes created and superseded, update writes updated with the changed fields' previous values, forget writes archived or deleted, link writes linked and import writes imported, and memory_get returns the trail with includeHistory. Limits: a hard delete sets detail to NULL on that memory's earlier rows, a privacy redaction that keeps every row and appends a deleted receipt; the actor is the client's self-reported name; the conflicts_with links save adds and import's superseded_by stitching write no event of their own | test/unit/crud.test.ts:69-83, test/unit/duplicates.test.ts:69-81, test/unit/search.test.ts:118-140"
  negative_eval: "default search over a corrected and an archived memory | test/unit/duplicates.test.ts:69-89, test/unit/crud.test.ts:92-103, test/unit/search.test.ts:69-82 | the supersede case asserts a search for REST API returns exactly the replacing GraphQL memory and not the superseded REST one, and that a search restricted to superseded returns the old one; the archive cases assert a default search returns nothing for the archived memory and one hit when archived is requested, and again one hit after unarchiving | test/unit/duplicates.test.ts:69-89"
stack_storage: "sqlite"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed note: one of seven built-in types or a configured extra, a title up to 200 characters, content up to 20,000, up to 20 tags, importance 1-5, confidence 0-1, an optional expiry and a source reference, written by the agent or a person"
  storage: "One SQLite file at ~/.devmemory/devmemory.db in WAL mode with secure_delete, mode 0600 in a 0700 directory; memories, tags, typed links, a memory_events trail and an FTS5 index kept in step by triggers"
  retrieval: "FTS5 BM25 with title, content and tag weights 3, 1 and 2, every term quoted and OR-joined, then reranked as 0.7 text, 0.15 importance, 0.1 confidence and a recency term; a LIKE fallback when FTS5 is missing; no embeddings"
  write: "Synchronous through memory_save or the remember command: redact secrets, refuse an exact duplicate by a whitespace-insensitive hash of type, title and content, flag same-title and 0.6-Jaccard neighbours, insert, and supersede a named predecessor in one transaction"
  update_delete: "update edits in place and logs previous values; supersede marks the old row superseded with a pointer; forget archives by default or hard-deletes with confirm, nulling that memory's event details and optimizing the FTS index; expiry hides without deleting"
  scoping: "One project per canonical root directory, resolved to the nearest registered ancestor; project_id on every memory and in every read predicate; the MCP server is bound to one project for its lifetime"
  integration: "A stdio MCP server with nine tools and server instructions to call memory_context at the start of a task, and a 15-command CLI with JSON output; Claude Code verified, Cursor documented"
  background: "None; expiry is a read-time predicate and nothing consolidates, decays or summarises"
  trust: "Status active, superseded or archived filters reads; confidence is an agent-set ranking term; instruction-like text is flagged at read and every bundle is wrapped as untrusted data; provenance client names are self-reported"
  strengths: "A mandatory project predicate at the type level; an in-place update that keeps previous values in an audit row; a context envelope that neutralises its own closing tags and flags injected directives; a hard delete that reaches the FTS segments and WAL"
  risks: "Re-saving a superseded value word for word stores it again as active, while the same text after an archive is refused; archiving then unarchiving a superseded memory revives it beside its replacement; the context bundle drops the conflict links search reports"
---

## 1. Executive Summary

DevMemory is a TypeScript MCP server and CLI that gives a coding agent a typed,
per-project memory in one local SQLite file, searched by FTS5 BM25. The
notable part is how much correction machinery a 4,000-line codebase carries:
supersession with a pointer, an audit row holding every in-place edit's
previous values, a project predicate the retriever interface cannot omit, and
a context envelope built to survive injected text. The weak part is that the
duplicate check consults archived rows and not superseded ones. A corrected
value re-saved word for word comes back as active, while an archived one is
refused.

Everything is deterministic: no LLM is called, nothing runs in the
background, and the agent decides what to save, what to supersede and what to
forget. The repository commits 106 test declarations, including a 36-query
retrieval evaluation with regression floors, and paired must-not-return
cases on default search. No paper is cited in the tree.

**Licence.** MIT, with the file in the tree and `package.json` agreeing. The
copyright line names "DevMemory contributors". No rider, no contributor
agreement, and `CONTRIBUTING.md` sets coding rules only.

## 2. Mental Model

A memory is a note the agent or a person chose to save: a type such as
`decision`, `debugging` or `constraint`, a title, content, tags, and two
caller-set numbers, importance and confidence
(`src/core/types.ts:4-23`, `:81-91`). Nothing is extracted from a
conversation, and nothing is summarised. The note is believed from the moment
it is written: every save lands `active` (`src/core/engine.ts:600-604`), and
an import keeps the status the file carries (`:1219`).

Three statuses exist, and all are lifecycle values, not epistemic ones
(`src/db/migrations.ts:37`). `active` is served. `superseded` means a newer
note named this one in `supersedes`, which sets the status and a
`superseded_by` pointer and adds a `supersedes` link
(`src/core/engine.ts:578-590`, `:632-640`). `archived` is the default
`forget`, and `memory_update` with `status: "active"` reverses it
(`src/core/engine.ts:815-823`, `src/core/types.ts:104`). Every read defaults
to `active` only (`src/core/engine.ts:311`, `:882-896`).

Two softer exits sit beside the statuses. An `expires_at` set by the caller
hides a note from search, list and context once passed, and never deletes it
(`src/search/retriever.ts:49-52`). A hard delete removes the row, its tags,
links and FTS entry (`src/core/engine.ts:824-838`).

Contradiction is detected, not resolved. A new note with the same normalised
title as an active one of the same type gets a `conflicts_with` link both
ways, and a Jaccard overlap of 0.6 or more is reported in `possibleConflicts`
without a link (`src/core/engine.ts:511-542`, `:641-644`). The save response
tells the agent to *"supersede if outdated"* (`src/mcp/tools.ts:230-232`), and
nothing supersedes on its own.

The diagram is the lifecycle as the code permits it, including the two
transitions that return a corrected value to `active`.

```mermaid
%% caption: every write lands active; archive and supersede leave it, and two paths bring a superseded value back
flowchart TD
  save["memory_save<br/>type, title, content"]
  save --> red["Redact secrets<br/>normalise text"]
  red --> dup{"Same hash among<br/>active or archived?"}
  dup -->|"yes"| dupe["Return existing row<br/>status duplicate"]
  dup -->|"no"| act["active<br/>served by search,<br/>list, context"]
  act -->|"save with supersedes"| sup["superseded<br/>pointer to newer row"]
  act -->|"forget, archive"| arc["archived<br/>hidden, kept"]
  arc -->|"update status active"| act
  sup -->|"forget, archive<br/>no status guard"| arc
  sup -.->|"same text saved again:<br/>hash check skips it"| act
  act ~~~ del
  del["forget delete<br/>confirm true"]
  del --> gone["Row, tags, links,<br/>FTS entry removed"]
  gone --> ev["Event details nulled,<br/>deleted event appended"]
```

## 3. Architecture

One Node process per MCP client, started by the client as
`devmemory mcp` over stdio, and the same engine behind the CLI
(`src/mcp/server.ts:14-50`, `src/cli/program.ts:460-470`). `DevMemory` owns
the database handle and `ProjectMemory` is a handle confined to one project,
through which every operation runs (`src/core/engine.ts:237-305`,
`:313-323`).

Storage is one SQLite file through `better-sqlite3`, opened in WAL mode with
foreign keys, `secure_delete=ON` and `trusted_schema=OFF`, and chmodded to
0600 inside a 0700 directory (`src/db/connection.ts:74-89`). Two migrations
create the schema and the FTS5 table; before migrating a non-empty database
the code writes a `VACUUM INTO` backup beside it
(`src/db/migrations.ts:14-125`, `src/db/connection.ts:92-104`).

Retrieval is a pluggable `Retriever` with two implementations: FTS5 BM25,
and a LIKE scan when the SQLite build lacks FTS5
(`src/search/retriever.ts:25-29`, `:56-115`). An embedding provider registry
exists and nothing registers a provider; configuring one only adds a warning
(`src/search/embeddings.ts:15-42`, `src/core/engine.ts:267-269`).

### Deployment and ergonomics

- **What has to run:** nothing but the MCP client's child process and a
  SQLite file. No network listener, and the source imports no network module.
- **Offline:** fully. No API key is needed for anything.
- **Install:** `npm install -g @vasikmansuri/devmemory`, then
  `devmemory init` in the repository and the client's MCP config. Node
  22.12 or later and a `better-sqlite3` prebuild are required; CI skips
  Windows on Node 22 for lack of one (`.github/workflows/ci.yml:12-18`).
- **Repair by hand:** the store is a normal SQLite file. `devmemory doctor
  --repair` checks integrity and rebuilds the FTS index
  (`src/diagnostics.ts:18-116`). JSON export and import round-trip a
  project, with path-traversal and symlink refusal
  (`src/io/transfer.ts`, `src/security/paths.ts`).

## 4. Essential Implementation Paths

- **Capture.** `memory_save` → `ProjectMemory.save`
  (`src/mcp/tools.ts:161-237`, `src/core/engine.ts:546-654`). Zod validation,
  `sanitize` redacts secrets or refuses under the `reject` policy
  (`:479-509`), then one IMMEDIATE transaction runs the duplicate lookup
  (`:563-576`), the predecessor check (`:578-590`), `findSimilar`
  (`:592-597`), the insert, tags, a `created` event, the supersession and the
  conflict links (`:599-644`).
- **Extraction and consolidation.** None. The agent writes the note it means.
- **Retrieval.** `memory_search` → `ProjectMemory.search`: query terms with
  stopwords removed, up to 32 (`src/search/query.ts:15-20`), a quoted OR
  MATCH with prefix matching for terms of three characters or more
  (`:26-34`), candidates at five times the limit or 50, then reranking and
  `attachConflicts` (`src/core/engine.ts:898-957`).
- **Context assembly.** `memory_context` → `ProjectMemory.context`: search
  hits as `match`, then up to ten `essential` notes, then `recent` if there
  was no query, packed by `packContext` into a token budget
  (`src/core/engine.ts:959-1025`, `src/core/context.ts:56-101`).
- **Update, delete, conflict.** `update` (`src/core/engine.ts:717-802`),
  `forget` (`:804-839`), `link` (`:1027-1040`). Conflicts are links, and
  nothing reads them except `attachConflicts` on search results.
- **Schema.** `src/db/migrations.ts:19-122`.
- **Background.** None.
- **Integration.** Nine MCP tools (`src/mcp/tools.ts:161-539`) and the CLI
  (`src/cli/program.ts`).
- **Tests.** `test/unit` (ten files), `test/integration` (CLI, MCP over the
  built binary, multi-process concurrency) and `test/eval/retrieval.test.ts`.

## 5. Memory Data Model

```text
projects(id, name, root_path UNIQUE, created_at, updated_at)
memories(seq PK, id UNIQUE, project_id FK cascade, type, title, content,
         importance 1-5, confidence 0-1, status CHECK active|superseded|archived,
         source cli|mcp|import|api, client, source_ref,
         created_at, updated_at, last_accessed_at, access_count,
         expires_at, content_hash, superseded_by, redactions)
tags(project_id, name)   memory_tags(memory_seq, tag_id)
memory_links(project_id, from_id, to_id, relation)   -- 5 relations
memory_events(project_id, memory_id, event, actor, detail JSON, created_at)
memories_fts(title, content, tags)   -- rowid = memories.seq
```

`project_id` is on every row of `memories`, `tags`, `memory_links` and
`memory_events`, and is the first index column on `memories`
(`src/db/migrations.ts:50-53`). A project is its canonical root path, with
symlinks resolved, and a working directory resolves to its nearest registered
ancestor (`src/core/projects.ts:24-34`, `:80-92`). Nothing is written into
the repository, so a cloned repository cannot claim another project's
identity (`src/core/projects.ts:36-40`).

Time is three write clocks and one caller-set expiry: `created_at`,
`updated_at` (overwritten), `last_accessed_at`, and `expires_at`. There is no
time at which a note became true, and supersession records when the old row
was retired only by overwriting its `updated_at` (`src/core/engine.ts:633-637`).

Provenance is the channel (`source`), the client's self-reported name and
version, and an optional free-text `source_ref` such as a commit or PR
(`src/core/types.ts:148-157`, `src/mcp/tools.ts:144-151`).

`content_hash` is SHA-256 over type, title and content, with NFC
normalisation and whitespace runs collapsed and case kept
(`src/util/text.ts:19-27`).

## 6. Retrieval Mechanics

Lexical only, and the tool descriptions say so: *"not semantic"*
(`src/mcp/tools.ts:244`). FTS5 uses the porter tokenizer with diacritics
removed and column weights of 3 for title, 1 for content and 2 for tags
(`src/db/migrations.ts:102-105`, `src/search/retriever.ts:65-74`). Every term
is double-quoted before MATCH, so a query cannot inject FTS5 operators
(`src/search/query.ts:22-34`).

BM25 is normalised to the best hit in the candidate set, then combined as
`0.7·text + 0.15·importance + 0.1·confidence + recency`, with recency
`0.05·exp(-age/90 days)` by default (`src/core/engine.ts:915-922`). Each
result carries the breakdown and the matched terms, and
`conflictsWith` lists its `conflicts_with` neighbours
(`src/core/engine.ts:923-957`).

The context bundle is where a session starts, because the server
instructions tell the agent to call it first (`src/mcp/tools.ts:120-125`).
It applies the same status and project predicates as search, since it calls
`search` and `list` (`src/core/engine.ts:974-994`). It does not carry the
conflict links: `ContextItem` has no field for them and `header` writes id,
type, importance, confidence, status, reason, provenance and tags
(`src/core/context.ts:5-10`, `:27-45`). Two contradicting notes reach the
model at session start as two unrelated memories, while a search for the
same words would have marked them.

The essentials pass lists the top ten notes by importance and then keeps
those at importance 5, or 4 when the type is `constraint` or `convention`
(`src/core/engine.ts:978-989`). The cap applies before the type filter, so
ten importance-4 decisions with later `updated_at` values can push an importance-4
constraint out.

Token counting is a character heuristic, a quarter token per character
below U+2E80 and one above (`src/util/text.ts:29-36`). The default budget is
2,000 and the cap 16,000 (`src/core/types.ts:50-51`). The bundle opens with
`retrieved_at` set to the current time, so its prefix differs on every call.

The repository's own evaluation reports Recall@5 of 0.944 and MRR of 0.922
over 36 queries, and names its two misses: paraphrases with no shared word
(`docs/retrieval-evaluation.md`).

## 7. Write Mechanics

Writes are synchronous, inside one IMMEDIATE transaction, and the FTS row is
written by trigger in the same transaction
(`src/core/engine.ts:329-336`, `src/db/migrations.ts:107-115`). A saved note
is searchable on return. Nothing re-reads or rewrites the store afterwards;
`context` bumps access counters on the notes it included
(`src/core/engine.ts:997-1005`).

Secrets are redacted before anything is stored, in title, content, source
reference, tags and, on import, the client field, by 17 patterns
(`src/security/secrets.ts`, `src/core/engine.ts:479-509`, `:1190-1195`).
`DEVMEMORY_SECRET_POLICY=reject` refuses the write instead
(`src/config.ts:40`). MCP output is redacted a second time
(`src/mcp/tools.ts:76-96`).

**Duplicates.** An exact duplicate is refused with `status: "duplicate"` and
the existing note returned. The lookup reads rows whose status is `active`
or `archived` (`src/core/engine.ts:563-576`); `update` applies the same pair
when an edit would collide (`:765-777`). Import checks every status
(`:1202-1209`). The consequence for correction is in section 9.

**In-place edits.** `update` rejects a superseded row, diffs every field,
and records the changed fields' old values in an `updated` event
(`src/core/engine.ts:727-734`, `:745-761`, `:798-799`). The tool description
steers knowledge that changed to `supersedes` instead
(`src/mcp/tools.ts:333-336`).

**Delete.** A hard delete clears `superseded_by` on predecessors (which stay
`superseded`), deletes the row, sets `detail` to NULL on every event of that
memory, appends a `deleted` event, prunes orphan tags, then runs FTS
`optimize` and a WAL checkpoint (`src/core/engine.ts:824-851`). The
migration backups written by `VACUUM INTO` are outside that path and keep
whatever they captured (`src/db/connection.ts:96-102`).

## 8. Agent Integration

Nine MCP tools: `memory_save`, `memory_search`, `memory_get`,
`memory_update`, `memory_forget`, `memory_list`, `memory_context`,
`memory_link` and `memory_stats` (`src/mcp/tools.ts:161-539`). The agent
holds every verb, including hard delete, which needs `confirm: true` in the
same call (`:387-393`). The CLI mirrors them for a person
(`src/cli/program.ts:163-470`).

Injection is the agent's job: nothing hooks the session start, and the
server's instructions ask the model to call `memory_context` at the start
of a task (`src/mcp/tools.ts:120-125`). The project is fixed when the server
starts, from `--project`, `DEVMEMORY_PROJECT` or the working directory
(`src/cli/program.ts:108`), and `--init` registers it on first use
(`src/mcp/tools.ts:129-138`).

Adapting it to another agent means speaking MCP over stdio, or importing
`DevMemory` from the package (`src/index.ts`).

## 9. Reliability, Safety, and Trust

**A corrected value can be stored again as current, and an archived one
cannot.** The duplicate lookup reads `active` and `archived` rows and skips
`superseded` ones (`src/core/engine.ts:565`). After a note is superseded, the
same type, title and content saved again is inserted as a new `active` row.
`findSimilar` reads active rows only, so the conflict check matches the
replacement only if its title is the same or its overlap reaches 0.6
(`src/core/engine.ts:511-542`). An archived note, by contrast, blocks its own
exact text. The block that exists sits on the state a person uses to tidy,
and the state used to correct has none.

**Archiving a superseded note and then unarchiving it revives it.**
`forget` in archive mode has no status guard and sets `archived` over
`superseded` (`src/core/engine.ts:815-821`). `update` rejects only a row
whose status is `superseded` and accepts `status: "active"`
(`:729-734`, `src/core/types.ts:104`). Two calls return the corrected note
to default search beside its replacement, with `superseded_by` still set
and read by no predicate.

**Prompt injection is handled at the read boundary.** Every bundle opens
with a preamble declaring the memories untrusted reference data
(`src/security/injection.ts:25-28`). A stored `</memory>` or
`</devmemory-context>` is rewritten with lookalike angle brackets so it
cannot close the envelope (`:31-35`, `src/core/context.ts:47-50`). Nine
patterns flag instruction-like text with a warning attribute on the item
(`src/security/injection.ts:9-23`). Nothing blocks such a note at write
time, by design, and `test/unit/context.test.ts:68-81` asserts the escape.

**Scope holds for the read paths and is set by whoever starts the
process.** Every read goes through `filterSql` or `row()`, and a foreign id
returns the same `NOT_FOUND` as an unknown one (`src/core/engine.ts:400-408`).
The boundary is a directory, and a nested directory with no registration of
its own reads its ancestor's project (`src/core/projects.ts:80-92`).

**Concurrency.** WAL, a busy timeout, and IMMEDIATE transactions for every
write. `test/integration/concurrency.test.ts:37-58` runs six processes saving
30 notes each plus one shared note and asserts 181 rows and one copy.

**Uncertainty.** A note's confidence is set by the caller, defaults to 0.8
and contributes at most 0.1 to the score (`src/core/engine.ts:919`). No
state says "recorded, not believed".

**Marks withheld.**

- **`trust_state`: withheld.** The three statuses filter every read, and they
  are lifecycle values: live, replaced, put away. Every save lands
  `active`, and confidence ranks.
- **`tombstone`: withheld.** The archived-row duplicate check is keyed on a
  hash of the value and consulted before admission, which is the shape. It is
  archival, which the rubric excludes by name; it skips the superseded rows
  that hold corrected values; the key is exact, so a changed character
  passes, as `test/unit/duplicates.test.ts:26-32` asserts; and `update` may
  edit an archived row's content, which moves its hash.
- **`bitemporal`: withheld.** `created_at` and `updated_at` are write clocks
  and `expires_at` is a caller-set end of serving. No field holds when a
  fact became or stopped being true.
- **`human_review`: withheld.** Nothing waits. The agent holds every verb,
  and `confirm: true` on delete is a flag the caller sets.

## 10. Tests, Evals, and Benchmarks

The suite covers CRUD, duplicates and conflicts, supersession, search
ranking and filters, FTS sync after update and delete, secrets, isolation,
expiry, transfer, migrations, corruption, concurrency, the CLI and the MCP
server over the built binary. I ran none of it.

**Must-not-return cases, populated.** `test/unit/duplicates.test.ts:69-89`
asserts a search for `REST API` returns exactly the replacing note, then that
a search restricted to `superseded` returns the old one, so the exclusion is
checked against a result set that is not empty.
`test/unit/crud.test.ts:92-103` and `test/unit/search.test.ts:69-82` pair an
empty default search after archiving with one hit when `archived` is
requested. `test/unit/edge-cases.test.ts:95-116` does the same for expiry,
before and after the clock moves.

**Scope cases, unpopulated.** `test/unit/isolation.test.ts:8-44` and
`test/integration/mcp.test.ts:215-241` assert that project B's search, list,
context and export are empty. B holds nothing at that point, and A is checked
by `get` and not by search, so these lines would pass against a retriever
that returned nothing. The unit test does assert that `get`, `update`,
`forget`, `supersede` and `link` refuse A's id from B.

**Retrieval evaluation.** `test/eval/retrieval.test.ts` saves a 46-note
corpus and scores 36 labelled queries, failing below direct Recall@5 0.9,
overall Recall@5 0.75 or MRR 0.7 (`:63-89`). The doc states that one author
wrote corpus and queries.

**Missing.** No test re-saves a superseded note's text, and none archives a
superseded note and reactivates it. No test covers the context bundle with
two conflicting notes.

## 11. For Your Own Build

### Steal

- Put the scope key in the retriever's filter type as a required field, so a
  new backend cannot be written without receiving it.
- Record the previous values of every field an in-place edit changes, in the
  same transaction, and point the agent at supersession for changes of fact.
- Wrap injected memory in an envelope, escape the envelope's own closing tags
  inside stored text, and flag instruction-like content rather than refusing
  it.
- After a hard delete, optimise the FTS segments and checkpoint the WAL, and
  null the deleted note's event payloads while keeping the rows.

### Avoid

- A duplicate check that reads some retired states and not others. Decide
  which states mean "do not store this again", and let the correction state
  be one of them.
- A status transition with no guard on its source state. Archive should
  refuse a superseded row, or unarchive should restore the prior status.
- Surfacing a contradiction on the search path and not on the context path
  the session starts from.

### Fit

For one developer who wants an agent to keep project decisions and
debugging lessons across sessions, with no service and no model call, this is
a small, well-tested store whose failure modes are visible in a few hundred
lines. It assumes a careful agent: nothing extracts or consolidates, so the
memory is as good as the agent's own `memory_save` and `supersedes` habits.
Teams that need shared memory, review before a note is served, or recall by
meaning should not adopt it; embeddings are a registry with nothing in it.

## 12. Open Questions

- Do agents in practice pass `supersedes`, or do they save a second
  same-title note and leave the `conflicts_with` link as the only record?
- How often does a client re-save a superseded note's exact text, for example
  from a stale context window?
- Is the archive-over-superseded transition intended, given that
  `orphanedPredecessors` shows care for the reverse case?

## Appendix: File Index

- **Storage and schema:** `src/db/migrations.ts`, `src/db/connection.ts`,
  `src/core/types.ts`, `src/util/text.ts` (`contentHash`).
- **Write path:** `src/core/engine.ts` (`save`, `sanitize`, `findSimilar`,
  `update`, `forget`, `event`, `importAll`), `src/security/secrets.ts`.
- **Retrieval:** `src/search/retriever.ts` (`filterSql`, `Fts5Retriever`,
  `LikeRetriever`), `src/search/query.ts`, `src/search/embeddings.ts`.
- **Context assembly:** `src/core/engine.ts` (`context`),
  `src/core/context.ts` (`packContext`), `src/security/injection.ts`.
- **Projects:** `src/core/projects.ts`.
- **MCP and CLI:** `src/mcp/tools.ts`, `src/mcp/server.ts`,
  `src/cli/program.ts`, `src/diagnostics.ts`, `src/io/transfer.ts`.
- **Tests:** `test/unit/*.test.ts`, `test/integration/*.test.ts`,
  `test/eval/retrieval.test.ts`, `test/eval/corpus.ts`.

### Recorded searches

Run from the root of the checkout at the pinned revision.

- `git grep -n -E 'memory_events'` — the schema, `event()` at `src/core/engine.ts:457`, the history read at `:693`, the delete's `UPDATE ... SET detail = NULL` at `:830`, and two tests; no `DELETE FROM memory_events`.
- `git grep -n -i -E 'valid_from|validfrom|valid_at|valid_to|valid_until'` — no match; control `git grep -c -E 'expires_at' -- src` — 12 across three files.
- `git grep -n -E 'conflictsWith' -- src` — the search result type, `search`, `attachConflicts`, the MCP output schema and the CLI printer; nothing in `context.ts`.
- `git grep -n -i -E 'pending|approv|review' -- src` — import's local `pending` array, migrations, and the save message *"Review ... similar existing memories"*; no state or queue.
- `git grep -n -i -E 'tombstone|rejected' -- src` — one memory-type description; no record.
- `git grep -n -E "from 'node:(http|https|net|dgram|child_process)'" -- src` — no match; control `git grep -n -E "from 'node:" -- src` lists fs, path, os and crypto.
- `git grep -n -E "\.remove\(" -- src test` — no match; `ProjectRegistry.remove` at `src/core/projects.ts:95` has no caller.
- `git grep -n -E 'registerEmbeddingProvider\(' -- src` — the definition only.

## History

**2026-12-10** — [`52f0416fc6c5e1df2e7133dee61b34fc9c92d0fb`](https://github.com/vasikmansuri/devmemory/commit/52f0416fc6c5e1df2e7133dee61b34fc9c92d0fb) — first report, at 52f0416 (a funding-link commit on top of the 0.1.1 release, dated 2 November 2026). Three marks: `scope_enforced`, `audit_log` and `negative_eval`; the tombstone near-miss and the two paths back to `active` are in [section 9](#9-reliability-safety-and-trust). Screened before reading: no auto-run surface, no build-time execution, no unpinned dependency surface. Read only; nothing installed, built or run.
