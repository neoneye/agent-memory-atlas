---
title: "n2n-memory"
eyebrow: "The reference knowledge-graph memory server moved into each repository, with a deduplicator that settles corrections by length"
description: "A TypeScript MCP server that keeps a coding agent's knowledge graph in each project's .mcp/memory.json, choosing the file from a path the agent supplies."
root: ../..
page_kind: system
source_name: "n2ns/n2n-memory"
source_url: https://github.com/n2ns/n2n-memory
archive_name: "n2ns--n2n-memory"
revision: 70c0af07c1bd995eda80dddabde41395a7c0cfb3
revision_url: https://github.com/n2ns/n2n-memory/commit/70c0af07c1bd995eda80dddabde41395a7c0cfb3
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with package.json; MIT until the relicensing commit of 26 October 2026; no rider"
size: "1,788 lines of TypeScript in 11 modules under src outside src/test; the memory is memory-service.ts (517 lines), memory-manager.ts (179), similarity.ts (203) and the handlers in mcp-handlers.ts (469)"
activity: "71 commits from 19 December 2025 to 28 October 2026 under four author names, 44 of them under one; version 1.2.2"
tests: "111 Vitest cases in 5 files under src/test (1,485 lines), run in CI on Node 20 and 22; the service and manager cases stub fs-extra, proper-lockfile and MemoryManager with sinon"
capabilities: ""
stack_storage: "files"
stack_retrieval: "lexical"
stack_source: "reviewed"
matrix:
  memory_unit: "An entity with a name, a free-text entityType and a list of observation strings; a typed relation between two entity names; and one project context record holding the active task, a task status, next steps and the last commit"
  storage: "Two JSON files under the project root, .mcp/memory.json for the graph and .mcp/context.json for the context, each rewritten whole through a temporary file and a rename, sorted for stable git diffs, under an in-process mutex and a proper-lockfile lock"
  retrieval: "Tool-driven: read_graph returns the whole graph and context, paginated on request; search scores every entity by substring, word overlap, Jaccard and Levenshtein against name, type and observations, keeps scores of 0.3 or more and adds relations touching a hit; open_nodes fetches by exact name"
  write: "The agent calls add_entities, add_observations, create_relations and update_context; each write is a locked read-modify-write of the whole file, with near-duplicate observations merged on the way in, and no model call"
  update_delete: "Observations merge by similarity, the longer string winning, so a correction lands or is discarded by length; delete_entities, delete_observations and delete_relations remove from the JSON with no trace; update_context overwrites fields"
  scoping: "One store per project directory, chosen by the absolute projectPath the agent passes on every call; a directory needs a project marker, and a new one needs the agent to echo the detected root once. No key on any record and no predicate on any read"
  integration: "Stdio MCP server, run with npx: twelve n2n_ tools and one resource; replies carry a _protocol reminder to update context before a commit, and read_graph prepends an N2N-SYNC reminder to nextSteps"
  background: "None"
  trust: "Every stored observation is served as written; no field records time, author, source or status on the graph, and the context status is a task state. Git history of a committed memory.json is the only record of change"
  strengths: "A store a person can read, diff, review and commit beside the code; atomic sorted writes that refuse to treat a corrupt file as empty; a refusal to create memory in a directory without a project marker; a whole-word guard that keeps port 80 and port 8080 apart, with its regression test"
  risks: "The near-duplicate merge keeps whichever string is longer, so a correction that drops a word is discarded with a reply saying none was added; the tool descriptions carrying the session protocol are never registered with the server; a cloned repository's committed memory is served with no handshake and no provenance"
---

## 1. Executive Summary

n2n-memory is a stdio MCP server that gives a coding agent a knowledge graph of
entities, observations and relations, stored as JSON inside each repository it
works on. It shares the reference MCP memory server's data model and its nine
graph operations, and moves the file from one configured path to
`.mcp/memory.json` under the project root the agent names on every call. What
it adds is file hygiene and a near-duplicate merge: sorted atomic writes,
cross-process locks, and an observation deduplicator that keeps the longer of
two similar strings. That merge is the weakness. A correction that removes a
word, *"The cache is thread-safe"* after *"The cache is not thread-safe"*, is
judged a duplicate and discarded, and the reply reports zero added.

The isolation the project is named for is physical: one file per directory, no
scope key, and the directory is whatever absolute path the agent passes. There
is no time, author, status or history on anything stored; the design document
says so and delegates audit to Git. The tool descriptions that tell the agent to
read memory first and update it before every commit sit in a definitions file
the running server never registers. No mark is awarded.

## 2. Mental Model

A memory is an observation string attached to a named entity. The agent writes
it, nothing extracts it, and from the moment it lands it is served as true to
every later read of that directory. There is no candidate state, no confidence,
no validity time and no record of who wrote it (`src/types.ts:3-18`); the design
document states that `memory.json` holds no *"version numbers, metadata, author
info, or timestamps"* and that auditing is *"achieved via Git history"*
(`docs/DESIGN.md:33`).

An observation stops being served in three ways. The agent deletes it by exact
string (`src/core/memory-service.ts:402-416`), deletes its entity, which takes
the entity's relations with it (`:390-400`), or writes a similar observation
that is longer, which replaces it in place (`src/utils/similarity.ts:93-113`).
The third is the only in-place correction the system has, and it is decided
by string length rather than by order or by the agent.

The context record is a second kind of state: a task with a status of
`IN_PROGRESS`, `COMPLETED`, `BLOCKED` or `PLANNING`, next steps and a last
commit (`src/types.ts:20-27`). It is overwritten field by field and stamped
`updatedAt` on each write (`src/core/memory-manager.ts:57-66`). It is working
state, not belief, and nothing reads its status to withhold anything.

```mermaid
%% caption: the agent names the directory, a new directory needs only the agent's own echo, and a similar observation replaces or is discarded by length with no record
flowchart TD
  call["Tool call with a<br/>projectPath the<br/>agent chose"]
  call --> root{"Project marker<br/>in that directory?"}
  root -->|"none"| refuse["Refused,<br/>nothing created"]
  root -->|"marker, no .mcp"| hs{"confirmNewProjectRoot<br/>equals detectedRoot?"}
  root -->|".mcp present,<br/>cloned or not"| graph
  hs -->|"absent"| wait["AWAITING_CONFIRMATION,<br/>nothing written"]
  hs -->|"echoed by<br/>the same agent"| graph
  graph[("root/.mcp/memory.json<br/>no time, no status,<br/>no author")]
  graph --> obs{"New observation<br/>like a stored one?<br/>whole-word containment<br/>or Jaccard 0.7"}
  obs -->|"no"| kept["Appended"]
  obs -->|"yes, longer"| over["Replaces the<br/>stored text"]
  obs -->|"yes, shorter"| lost["Discarded;<br/>reply says 0 added"]
  kept --> write["Locked rewrite of<br/>the whole file,<br/>sorted, atomic rename"]
  over --> write
  lost --> write
  write --> read["read_graph, search,<br/>open_nodes: served<br/>as written"]
  read ~~~ del
  del["delete_*: filtered<br/>out of the JSON;<br/>Git is the only history"]
```

## 3. Architecture

One Node.js process per MCP client, started with `npx -y n2n-memory`, speaking
stdio through the SDK's `McpServer` (`src/index.ts:20-31`, `:33-50`). It keeps
a singleton `MemoryService` with per-project snapshot caches keyed by the
resolved root, refreshed when the file's `mtimeMs` changes, and evicts the
least recently used project after twenty (`src/core/memory-service.ts:27-87`,
`:105-123`). `MemoryManager` does the file I/O: schema-validated reads that
throw on a corrupt file rather than returning an empty graph, and writes that
sort entities, observations and relations before an atomic rename
(`src/core/memory-manager.ts:14-26`, `:125-157`).

Writes serialise twice: an `async-mutex` per project inside the process, and a
`proper-lockfile` lock on the file, or on the `.mcp` directory before the file
exists, across processes (`src/core/memory-service.ts:289-325`). The lock is
taken with five retries and the failure surfaces to the agent as an execution
error.

### Deployment and ergonomics

Nothing has to run except the server process; no model, key or database is
involved. Start-up spawns `npm -v` once to warn about an old npm
(`src/utils/env.ts:16`). The store is two pretty-printed JSON files a person can
read, diff and repair with an editor, and the README recommends committing
`memory.json` to share it with a team and ignoring `context.json`
(`README.md:75`). The repository's own `.gitignore` ignores `.mcp/` whole (`.gitignore:10`).

## 4. Essential Implementation Paths

- **Root resolution, every call.** Each handler parses its arguments with Zod,
  then calls `resolveRootWithHandshake` (`src/handlers/mcp-handlers.ts:46-85`).
  `findProjectRoot` checks only the given directory for one of eleven strong
  markers, `.mcp`, `.git`, `.gitignore` and `.vscode` among them, and refuses a
  directory with none (`src/utils/path-utils.ts:7-19`, `:43-77`). A directory
  holding `.mcp` is accepted at once (`mcp-handlers.ts:62-64`); otherwise the
  call fails with `AWAITING_CONFIRMATION` until `confirmNewProjectRoot` equals
  the detected root (`:67-84`).
- **Capture.** `n2n_add_entities` merges observations into an existing entity
  of the same name and keeps its stored `entityType`, or appends a new entity
  after deduplicating its own list (`src/core/memory-service.ts:327-344`).
  `n2n_add_observations` merges into named entities and silently skips a name
  that does not exist (`:346-363`). `n2n_create_relations` refuses the whole
  batch if either end is missing and skips exact duplicates (`:365-388`).
- **Retrieval.** `n2n_read_graph` returns graph and context together, with
  optional `limit`, `offset` and a `summaryMode` that blanks observations
  (`:222-260`). `n2n_search` scores and sorts entities (`:432-516`).
  `n2n_open_nodes` returns named entities and the relations between them
  (`src/core/memory-manager.ts:68-83`). `n2n_get_graph_summary` lists names and
  types (`src/core/memory-service.ts:262-285`).
- **Context.** `n2n_update_context` spreads the given fields over the stored
  record under its own mutex and lock (`:158-192`). On read,
  `injectProtocolReminder` prepends an `[N2N-SYNC]` step to `nextSteps` in the
  returned copy only (`:200-220`).
- **Delete.** Three tools filter the arrays and rewrite the file
  (`:390-430`). `n2n_export_markdown` renders the graph to a file under the
  root (`src/core/memory-manager.ts:85-123`).
- **Registration.** `registerAll` registers twelve tools with
  `server.tool(name, shape, callback)` and one resource
  (`src/handlers/mcp-handlers.ts:365-469`).

## 5. Memory Data Model

Three Zod schemas define everything stored (`src/types.ts:3-27`). An entity is
`{name, entityType, observations[]}`; the name is the identity, and the type is
free text. A relation is `{from, to, relationType}` and is identified by all
three. The context record carries `activeTask`, `status`, `reason`,
`nextSteps`, `lastCommit` and `updatedAt`. The graph has no other field: no
id, no timestamp, no source, no session and no owner.

**Derivation.** The shapes, the nine graph operations and several bodies match
the reference server in `modelcontextprotocol/servers` at
[`b84637314f61cd4a244d3e5641207770c8239298`](https://github.com/modelcontextprotocol/servers/commit/b84637314f61cd4a244d3e5641207770c8239298),
the last commit to `src/memory/index.ts` before this repository's first. The
entity-delete cascade, the observation and relation deletes, and `openNodes`
are the same filters (reference `src/memory/index.ts:142-168`, `:201-221`). The
repository does not name the reference. What it changes is the storage path,
the root handshake, the context file, the locks and atomic writes, pagination,
a scored search, the similarity merge, an existence check on relation ends,
and the export. The reference ignores a re-created entity name and throws on
an observation for a missing entity (`:107-113`, `:127-140`); n2n-memory merges
the first and skips the second. None of these changes adds a scope key, a
status, a time or a record, so none bears on a mark.

**Scope** is the directory. Two projects never share a file, which is a real
boundary, and it is a partition rather than a key: nothing on a record names
its project and no read filters by one. The directory is the agent's argument
(`src/tools/schemas.ts:3-6`), so a read of another project's memory is a call
with another path, accepted without a handshake once that directory has `.mcp`.

## 6. Retrieval Mechanics

Retrieval is lexical and runs over the whole graph in memory. `search` takes
the best of three per-field scores for each entity: the name at full weight,
the type at 0.8 and each observation at 0.9, keeping entities at or above
`minScore`, 0.3 by default (`src/core/memory-service.ts:443-479`).
`fuzzyMatchScore` returns 0.8 to 1.0 for a substring, from 0.6 up when every
query word overlaps a target word, Jaccard times 0.6 above 0.3, and Levenshtein
times 0.5 for queries of twenty characters or fewer
(`src/utils/similarity.ts:162-203`). The scorer is a heuristic, and the
substring tier treats any query contained in a longer word as a strong hit.

Relations come back if either end is a returned entity, or if the relation's
own names or type match (`src/core/memory-service.ts:495-509`). The reference
server returns only relations with both ends matched, so a search here can
return edges to entities it did not return. `getCompleteState` and `search`
both default `limit` to the full count, so an unpaginated `read_graph` returns
every observation in the file. Nothing is injected automatically; the agent
must call a tool.

## 7. Write Mechanics

Every write is synchronous and model-free: lock, read the whole file, apply,
write the whole file, release (`src/core/memory-service.ts:289-325`). A memory
is retrievable as soon as the call returns, and nothing in the background
rereads or rewrites the store. Cost grows with file size, since each write
rewrites the graph and each search scans it.

The similarity merge runs on every `add_entities` and `add_observations`.
`deduplicateObservations` walks the stored list followed by the new strings;
for each, it looks for an earlier kept string that `isSimilarObservation`
matches, by equal normalised text, whole-word containment either way, or word
Jaccard of 0.7 or more, and keeps whichever is longer
(`src/utils/similarity.ts:74-83`, `:93-113`). Whole-word containment was added
on 28 October 2026 so *port 80* and *port 8080* stay apart, with a regression
test (`src/utils/similarity.ts:44-52`, `src/test/similarity.test.ts:71-75`, `:145-151`).

The merge is a correction policy without a record. Against *"The cache is not
thread-safe"*, the correction *"The cache is thread-safe"* scores Jaccard 0.8,
is shorter, and is discarded; `add_observations` then returns *"Added 0
observation fragments"*. In the other direction the longer correction silently
overwrites the stored text. *"Pinned to version 2.4"* after *"Pinned to
version 2.4.1"* is whole-word contained, because the boundary check treats `.`
as a separator, and is discarded the same way. *"Auth no longer uses JWT
tokens"* after *"Auth uses JWT tokens"* scores 0.67 and both are kept, so the
contradiction is served side by side. The agent is told none of this.

## 8. Agent Integration

The surface is twelve tools, all prefixed `n2n_`, and a resource
(`src/handlers/mcp-handlers.ts:365-469`). Every tool takes `projectPath` and an
optional `confirmNewProjectRoot`. Replies to writes and reads carry a
`_protocol` object reminding the agent to call `n2n_update_context` before
`git commit` and to read the graph at session start (`:20-36`).

**The protocol descriptions do not reach the client.** `TOOL_DEFINITIONS`
holds the descriptions tagged `[MANDATORY PROTOCOL]`, `[START HERE]` and
`[SYNC RULE]` (`src/tools/definitions.ts:12-73`). Its one reader is
`Handlers.listTools` (`src/handlers/mcp-handlers.ts:357-359`), which only
`src/test/server.test.ts:13-30` calls. `registerAll` passes each tool a name, a
parameter shape and a callback and no description string (`:366-466`). The
initial commit, [`a94c5f0baf7298285d777843ad65b3fc9716d3c5`](https://github.com/n2ns/n2n-memory/commit/a94c5f0baf7298285d777843ad65b3fc9716d3c5),
served its definitions through a `ListToolsRequestSchema` handler; the move to
`McpServer` in [`5485381b55c7c12abf73cf952d0905f3b6c40065`](https://github.com/n2ns/n2n-memory/commit/5485381b55c7c12abf73cf952d0905f3b6c40065),
dated 26 December 2025, left the definitions behind. An agent therefore learns
to read memory first only from the reply to a call it has already made.

The resource is registered at the fixed URI `mcp://memory/graph`
(`src/handlers/mcp-handlers.ts:468`), and `readResource` refuses any URI
without a `path` query parameter (`:259-262`), which a test asserts
(`src/test/server.test.ts:151-158`). The template that would supply one is
returned only by `Handlers.listResources` (`:340-355`), which nothing outside
the tests calls.

## 9. Reliability, Safety, and Trust

**File integrity is the strongest part.** A memory file that exists and fails
to parse or validate raises an error instead of reading as empty, so a corrupt
file is never overwritten by an empty graph
(`src/core/memory-manager.ts:14-26`). Writes go through a temporary file and a
rename, and the temporary file is removed on failure (`:143-157`).

**Provenance is absent by design, and the design invites shared input.** The
README recommends committing `memory.json` for teammates (`README.md:75`). A
cloned repository whose history includes one is accepted on the first call,
because `.mcp` is itself a root marker and skips the handshake
(`src/utils/path-utils.ts:9`, `src/handlers/mcp-handlers.ts:62-64`). Its
observations then reach the agent indistinguishable from the agent's own, with
nothing recording who wrote which.

**The handshake guards against a slip, not a decision.** The confirmation value
is the root the server just returned, echoed by the same caller
(`src/handlers/mcp-handlers.ts:67-69`). It stops memory being created in a
subdirectory by accident. It does not involve a person.

**Deletion is by exact text after a merge that rewrites text.** An agent that
deletes the observation it wrote misses when the merge has since replaced it
with a longer one (`src/core/memory-service.ts:402-416`). Deletes leave nothing
behind, so a fact deleted can be re-added unchanged.

**Export overwrites in-project files.** `n2n_export_markdown` refuses absolute
paths and paths escaping the root, then writes with `fs.writeFile`, so an
`outputPath` naming an existing file in the project replaces it
(`src/core/memory-manager.ts:121`, `:164-178`).

**Marks considered.** `scope_enforced` is withheld: the boundary is a file per
directory chosen by an argument, with no key and no predicate. `audit_log` is
withheld: there is no event record, and Git history of a committed file is a
different mechanism. `human_review` is withheld: the only confirmation is the
agent's own echo, and the README's advice that deletes *"should be governed by
review workflows"* is prose (`README.md:115`). `trust_state` is withheld: the
context `status` is a task state and nothing filters on it. No tombstone or
validity time exists.

## 10. Tests, Evals, and Benchmarks

The suite is 111 Vitest cases in five files, run by CI on Node 20 and 22
(`.github/workflows/ci.yml`). The similarity cases call the real functions
(`src/test/similarity.test.ts`). The root-discovery cases use a real temporary
directory (`src/test/path-utils.test.ts:7-17`). The `MemoryService` and
`MemoryManager` cases stub `fs-extra`, `proper-lockfile` and the manager's
read and write with sinon, and assert on the argument passed to the stubbed
writer (`src/test/memory-service.test.ts:188-251`).

What is covered: sorting, atomic writes, refusal of a corrupt file, relation
end checks, deduplication including the port regression, search ordering and
pagination, the handshake reply and export path containment. What is not: two
processes writing at once against the real lock, a read after a delete, a read
from one project after writing another, and a merge that changes a
statement's meaning.

`negative_eval` is withheld. The nearest cases are
`should exclude relations where only one node matches`
(`src/test/memory-manager.test.ts:272-291`), which asserts an `openNodes`
result leaves out a dangling relation, and
`should delete entities and their relations`
(`src/test/memory-service.test.ts:229-250`), which asserts the graph handed to
a stubbed writer lacks the deleted names. The first is ordinary precision on a
populated result; the second asserts a write argument, not a read. No benchmark
or paper is committed or cited.

## 11. For Your Own Build

### Steal

- **Refuse to read a corrupt store as empty.** Throw on an existing file that
  fails to parse or validate, so the next write cannot replace it with nothing.
- **Sort before you serialise** a store people will diff and review, and write
  through a temporary file and a rename.
- **Refuse to create a store in a directory without a project marker,** and
  ask once before creating one in a directory with a marker.
- **Pin a near-duplicate rule with the counterexample that broke it,** as the
  port 80 and port 8080 case does.

### Avoid

- **A merge rule that picks a winner by length.** Similarity cannot tell a
  restatement from a correction; negation, version numbers and qualifiers all
  sit inside the threshold. Store both and let a reader or a person resolve,
  or record what was merged.
- **Reporting a discarded write as a successful call.** Return what was
  dropped and why.
- **Keeping the tool descriptions in a file the server does not register.** A
  test of the description list proves the list exists, not that a client sees
  it.
- **Treating a store found in a cloned checkout as already confirmed.** A
  committed memory file is input from whoever committed it.

### Fit

This suits one developer who wants a reviewable, committable graph of facts
about each repository and is willing to read the diffs, because Git is the only
history and review. It is a small, well-kept file store, not a memory system
that knows anything about its contents' truth. A team sharing `memory.json`
through Git gets merge conflicts instead of provenance. Anyone who needs
corrections to stick, a record of change, or isolation that does not depend on
the path the agent types should not adopt it.

## 12. Open Questions

- Was dropping the tool descriptions in the `McpServer` migration intended, and
  should `registerAll` pass them, or `registerTool` with a description?
- Does the SDK route a resource read for `mcp://memory/graph?path=...` to the
  fixed-URI registration, or is the resource unreachable from a real client?
- Should the similarity merge report what it merged, or keep both strings when
  they differ by a negation or a version component?
- Is a committed `memory.json` from a cloned repository meant to load without
  the handshake?

## Appendix: File Index

- **Storage and schema:** `src/types.ts`, `src/core/memory-manager.ts`
  (`readGraph`, `writeGraph`, `atomicWriteJson`, `normalizeGraphForStorage`).
- **Write path:** `src/core/memory-service.ts` (`executeWrite`, `addEntities`,
  `addObservations`, `createRelations`, `updateContext`, the three deletes),
  `src/utils/similarity.ts` (`deduplicateObservations`,
  `isSimilarObservation`, `containsWholeWords`).
- **Retrieval:** `src/core/memory-service.ts` (`search`, `getCompleteState`,
  `getGraphSummary`), `src/core/memory-manager.ts` (`openNodes`),
  `src/utils/similarity.ts` (`fuzzyMatchScore`).
- **Root and scope:** `src/utils/path-utils.ts`,
  `src/handlers/mcp-handlers.ts` (`resolveRootWithHandshake`).
- **MCP surface:** `src/handlers/mcp-handlers.ts` (`registerAll`, `Handlers`),
  `src/tools/schemas.ts`, `src/tools/definitions.ts`, `src/index.ts`.
- **Tests:** `src/test/*.test.ts`, `vitest.config.ts`,
  `.github/workflows/ci.yml`.
- **Docs:** `docs/DESIGN.md`, `docs/TOOLS_REFERENCE.md`, `CHANGELOG.md`,
  `ROADMAP.md`, `SECURITY.md`.

### Recorded searches

Run from the tree root at the pinned revision. Each pattern was first checked
against a term it ought to match.

- `git grep -n -i -E 'audit|journal|append' -- src` — one hit, the
  `n2n_add_observations` description; no event record. Control
  `git grep -c -i -E 'atomic' -- src` matches three files.
- `git grep -n -E 'createdAt|timestamp|validFrom|valid_from|validAt|expires' -- src`
  — only `src/types.ts:26`, the context's `updatedAt` description. Control
  `git grep -n -E 'updatedAt' -- src` matches `memory-manager.ts:61`.
- `git grep -n -i -E 'tombstone|blocklist|suppress|rejected' -- .` — documentation
  about rejected roots and orphan relations only.
- `git grep -n -i -E 'verified|confidence|trust|pending|approve' -- src` — one
  hit, *Trusted Publishing* in `src/utils/env.ts:25`. Control
  `git grep -c -E 'BLOCKED' -- src` matches.
- `git grep -n -i -E 'userId|tenant|agentId|namespace' -- src` — no match.
  Control `git grep -c 'projectPath' -- src/core/memory-service.ts` — 69.
- `git grep -n -i -E 'embedding|vector' -- .` — `ROADMAP.md`, `docs/DESIGN.md`,
  `docs/README_zh.md` and `llms.txt` only; no code.
- `git grep -n -E 'listTools|TOOL_DEFINITIONS|listResources|readResource|callTool'`
  — `src/handlers/mcp-handlers.ts` and `src/test/server.test.ts` only.
- `git grep -n -E 'server[.]tool[(]|registerTool|server[.]resource[(]'` — twelve
  `server.tool` calls and one `server.resource` in `mcp-handlers.ts`.
- `git grep -n -i -E 'modelcontextprotocol/servers|server-memory|reference server|official memory'`
  — no match. Control `git grep -c -i 'modelcontextprotocol'` matches
  `README.md` and `src/index.ts`.
- `git grep -n -E 'delete(Entities|Observations|Relations)[(]' -- src/test` —
  three cases, each asserting on the stubbed writer's argument; none reads
  after the delete.
- `git grep -n -E 'service[.]search[(]|getCompleteState[(]|openNodes[(]' -- src/test`
  — every read uses one `mockProjectPath`; no case reads a second project.

## History

**2026-12-15** — [`70c0af07c1bd995eda80dddabde41395a7c0cfb3`](https://github.com/n2ns/n2n-memory/commit/70c0af07c1bd995eda80dddabde41395a7c0cfb3) — first report, at 70c0af0 (a lockfile refresh after the whole-word deduplication fix, dated 28 October 2026). No mark. Screened before reading: build-time execution in `package.json` and one unpinned surface, neither run; `SECURITY.md` asks for private reporting. Read with `git grep` and `sed`; nothing from the repository installed, built or run. The deduplication outcomes in [section 7](#7-write-mechanics) were checked by running a hand transcription of `similarity.ts` in Node, not the repository's file. The reference server was read at `b84637314f61cd4a244d3e5641207770c8239298`.
