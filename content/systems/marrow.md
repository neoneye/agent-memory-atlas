---
title: "Marrow"
eyebrow: "Versioned Markdown, a task backlog and a code index behind one MCP server"
description: "A self-hosted MCP and REST server that keeps a coding agent's session state, specs, decisions and tasks as versioned Markdown per project, with semantic search."
root: ../..
page_kind: system
source_name: "desikai-lab/Marrow"
source_url: https://github.com/desikai-lab/Marrow
archive_name: "desikai-lab--Marrow"
revision: a0e78b39d37c1414625edd51f849e57c83b91bd4
revision_url: https://github.com/desikai-lab/Marrow/commit/a0e78b39d37c1414625edd51f849e57c83b91bd4
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, Copyright 2026 Desikai-Lab, agreeing with the README; no rider"
size: "12,777 lines of Python in marrow_server/src, 1,222 in marrow_worker and 48 in marrow_common, tests excluded"
activity: "131 commits from 11 May to 11 December 2026, 114 by desikai-lab, 13 by Pavelko Denis and 4 by dependabot[bot]; CHANGELOG at 1.1.5-rc1"
tests: "972 test functions in 152 test modules across the server, the worker and a root tree; CI runs the server's unit, MCP and REST suites"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "artifact chunk semantic search with directory scopes | marrow_server/src/storage/repositories/artifact_repository.py:20-31, :303-351 | ArtifactChunkRepository.semantic_search with _build_scope_filter, prefiltering LanceDB rows by path LIKE scope/% on both the vector and keyword lanes | marrow_server/tests/unit/services/test_artifact_chunk_scope_search.py:48-104 indexes chunks inside and outside a scope under one shared vector and asserts the result set equals the in-scope paths, so docs/a.md, the sibling folder F40002020-other-feature and a neighbour of a '%' scope are asserted absent from a non-empty result; test_artifact_chunk_change_path.py:51-70 asserts a renamed file's old path is absent from search beside its new one"
stack_storage: "lancedb, files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Markdown artifacts in a per-project folder: session.md with the next agent role, spec.md, ADRs, feature folders, role guidelines and a prepend-only sessions/history.md; tasks as Markdown blobs with a LanceDB row; code skeleton chunks sent by a watcher"
  storage: "One directory per project under TASKS_DIR/projects: artifacts as Markdown, a .history folder of per-file snapshots, a .recycle_bin, task blobs under .db/blobs, and one LanceDB database with task, artifact, artifact-chunk, keyword and code-skeleton tables; the worker keeps a SQLite outbox"
  retrieval: "Vector search over Markdown chunks with optional directory scopes, fused by RRF with a BM25 keyword lane when LITERAL_EXTRACTION is on; a whole-file vector plus substring grep for search_project_artifacts; filter-only task search; vector search over code skeletons. Chunk hits are hydrated from the live file"
  write: "Agent tool calls: save_project_artifacts in patch, replace, append, section and chunk modes, each preceded by a timestamped snapshot of the old file and followed by synchronous re-embedding; a change of next_agent_role in session.md prepends a handover entry to sessions/history.md"
  update_delete: "Saves overwrite in place after the snapshot; restore copies a snapshot back without re-embedding; delete moves the file to .recycle_bin and drops its whole-file vector, while its chunk rows stay until the maintenance pruner finds the file gone"
  scoping: "Physical partition: one folder and one LanceDB database per project. MCP takes the project as a tool argument under one server-wide token; REST binds a per-project key to the project named in the path"
  integration: "Streamable HTTP MCP server with 24 tools in five groups, a REST API over the same operations layer, an admin CLI and a tree-sitter worker; get_session_context assembles role guidelines, session.md, spec.md and ADR summaries at session start"
  background: "Debounced LanceDB optimize per table; a maintenance loop every 1,800 seconds that compacts versions and prunes chunk rows whose file no longer exists; the worker watches source files and delivers skeletons through a durable outbox"
  trust: "None as data. A role's requires_approval renders a HARD STOP sentence into the session context, and both files that drive it are writable by the agent"
  strengths: "Plain Markdown a person can read and repair; a snapshot before every write with a restore verb; a REST key bound to one project; directory-scope tests that assert what must not come back"
  risks: "The prepend-only history hook accepts a patch whose old_str is the whole file; snapshots are named to the second, so a second save in the same second overwrites the first one's snapshot; deleted artifacts stay in chunk search until the pruner runs; restore leaves the index on the replaced text; the README's semantic task search has no caller"
---

## 1. Executive Summary

Marrow is a self-hosted MCP server that gives a coding agent a per-project
workspace: a `session.md` naming the next agent role, a spec, decision records,
role guidelines and a task backlog, all as Markdown, plus a semantic index of
the source tree fed by a tree-sitter worker. Every save snapshots the previous
file first and is re-embedded before the call returns, so a person can read,
diff and restore the store by hand. The weak part is the index's lifecycle: a
deleted artifact stays in chunk search until a 30-minute pruner runs, a restore
is never re-embedded, and the one log it calls immutable accepts a full rewrite.

The design is a workflow engine as much as a memory. `get_session_context`
reads `next_agent_role` from `session.md`, loads that role's guideline and
decision summaries, and closes with either an auto-advance line or *"HARD STOP
— await explicit human GO before proceeding"*. That gate is a sentence for the
model; the files that choose it are on the agent's write surface.

**Licence.** MIT, and the tree withholds the decisions its code is written
against. The source cites 18 distinct ADR labels, among them ADR-0043 for ghost
pruning and ADR-0053 for the REST keys, and names an `architecture.md`
for several of them. No ADR file is committed outside the empty template folder
`project-template/artifacts/docs/decisions/adr/`, so a reader checking why a
mechanism is shaped as it is finds a docstring pointing at a document that is
not in the repository.

## 2. Mental Model

A memory here is a file, and its identity is its path inside one project's
`artifacts/` folder. Nothing is extracted from conversation: the agent writes
what it wants kept, guided by the guidelines the session context hands it.
There is no epistemic state. A file is current until it is overwritten, moved
or deleted, and a version is current until the next save replaces it.

**Session state is a handoff, not a belief.** `session.md` holds the current
task, the phase and `next_agent_role`; `session_service.load` refuses to build
a context without that line (`marrow_server/src/services/session_service.py:43-71`).
When a save changes the role, `SessionPipeline` prepends a dated handover entry
to `sessions/history.md` (`marrow_server/src/tools/session_pipeline.py:139-183`).
The pipeline of roles, `discovery → architecture → planning → execution`, comes
from `docs/manuals/role_profiles.yaml` in the same writable folder.

**Correction is overwrite with a backup.** `DefaultPipeline.run` copies the old
file into `.history/artifacts/<path>/<YYYYmmdd_HHMMSS>.md` and then writes the
new text (`marrow_server/src/tools/artifact_pipeline.py:82-95`,
`marrow_server/src/tools/utils/filesystem_utils.py:59-74`). `restore_backup`
copies a snapshot back, taking one more snapshot first (`:150-190`). Delete moves
the file to `.recycle_bin` with a timestamp (`:115-128`). Nothing records who
made a change or why, and nothing marks a file as doubted.

**Tasks have a lifecycle, not a truth value.** `open`, `in_progress`, `paused`,
`done` and `closed` are workflow states (`marrow_server/src/domain/enums.py:4-9`);
`complete_tasks` closes a batch and removes the closed keys from every open
task's `blocked_by` (`marrow_server/src/storage/uow.py:171-211`).

```mermaid
%% caption: Every save snapshots and re-embeds the file; delete and restore change the file and leave the chunk index behind until the pruner or the next save
flowchart TD
  agent["Agent over MCP:<br/>one token, project<br/>as an argument"]
  agent --> save["save_project_artifacts"]
  save --> hook{"sessions/history.md:<br/>is old_str a prefix?"}
  hook -->|"no"| refuse["ValidationError"]
  hook -->|"yes, even the<br/>whole file"| snap
  save -->|"any other file"| snap[".history snapshot,<br/>named to the second"]
  snap --> file["artifacts/ Markdown<br/>overwritten"]
  file --> embed["Synchronous re-embed:<br/>file vector, chunks"]
  embed --> chunks["artifact_chunks,<br/>one LanceDB per project"]
  chunks --> search["semantic_search,<br/>optional directory scopes"]
  search --> hydrate["Text read from the<br/>live file at the range"]
  agent --> del["delete_project_artifact"]
  del --> bin[".recycle_bin; only the<br/>whole-file vector dropped"]
  bin -.->|"chunk rows remain"| chunks
  prune["Ghost pruner,<br/>every 1,800 s"] -->|"file missing"| chunks
  agent --> rest["restore_project_artifact"]
  rest --> stale["Snapshot bytes copied;<br/>chunks keep replaced text"]
  file --> ctx["get_session_context:<br/>session.md, spec, ADRs"]
  ctx --> gate["requires_approval:<br/>a HARD STOP sentence"]
```

## 3. Architecture

Three packages. `marrow_server` is a FastAPI and FastMCP application serving
Streamable HTTP MCP at `/mcp`, with a REST sub-application under `/api/v1`
behind a `PrefixDispatcher` (`marrow_server/src/transport/app_factory.py:172-197`).
`marrow_worker` watches source directories, extracts classes, methods and
namespaces with tree-sitter, embeds them locally and posts them to
`/api/vectorize` through a SQLite outbox that survives restarts
(`marrow_worker/src/transport/outbox.py:1-35`). `marrow_common` holds the
skeleton schema version both sides check.

Per project, `TASKS_DIR/projects/<name>/` holds `artifacts/`, `.history/`,
`.recycle_bin/`, `.settings`, task blobs under `.db/blobs/{active,paused,done}`
and one LanceDB database with five tables (`marrow_server/src/storage/db.py:156-161`,
`:237-248`). Embeddings come from local sentence-transformer models, 384
dimensions by default. A lifespan hook starts debounced `optimize` workers for
two tables and a maintenance loop (`app_factory.py:99-124`).

### Deployment and ergonomics

The supported path is `docker compose up` with a `.env` holding `SECRET_TOKEN`;
the server refuses to start without it (`marrow_server/src/config.py:9-11`).
No model API key is needed: embedding and parsing are local, and the first start
downloads the model. Code intelligence needs the worker and a `SOURCE_ROOT` in
the project's `.settings` that matches the worker's `--repo-dir`; without them
the artifact and task tools still work. The store is Markdown and LanceDB on
disk. The Markdown is repairable by hand, and `marrow-admin reindex-chunks`
rebuilds the index from it.

## 4. Essential Implementation Paths

- **Write.** `save_project_artifacts_logic` chains `ValidationHandler`,
  `GroupingHandler`, `PersistHandler` and `VectorizationHandler`
  (`marrow_server/src/tools/artifact_pipeline.py:300-316`). `PersistHandler`
  dispatches `session.md` to `SessionPipeline` and every other path to
  `DefaultPipeline` (`marrow_server/src/tools/pipeline_dispatcher.py:30-33`).
  Modes are `ReplaceFileStrategy`, `AppendSectionStrategy`,
  `ReplaceSectionStrategy`, `ReplaceChunkStrategy`, `PatchStrategy` and
  `DeleteSectionStrategy` (`marrow_server/src/tools/utils/artifact_strategies.py:295-498`).
- **Integrity hooks.** `ArtifactIntegrityRegistry` keys hooks by basename
  (`marrow_server/src/tools/utils/artifact_integrity_hooks.py:24-39`); the one
  registered is `HistoryMdIntegrityHook` for `history.md`
  (`marrow_server/src/tools/utils/history_integrity.py:7-69`).
- **Indexing.** `VectorizationHandler` re-reads each saved file, strips
  changelogs and comments, upserts a whole-file vector and re-chunks it, then
  extracts keywords when `LITERAL_EXTRACTION` is on
  (`artifact_pipeline.py:248-297`, `marrow_server/src/storage/repositories/artifact_repository.py:140-174`).
- **Retrieval.** `search_artifact_sections_logic` validates scopes as directories
  under `artifacts/`, calls `ArtifactChunkRepository.semantic_search` and
  hydrates each hit from the live file
  (`marrow_server/src/services/artifact_query_service.py:115-152`, `:48-72`).
  `search_project_artifacts_logic` runs a whole-file vector search and a
  substring grep (`marrow_server/src/tools/artifacts.py:152-221`).
- **Context assembly.** `get_session_context_logic` and `ContextBundleBuilder`
  (`marrow_server/src/tools/session_context.py:68-148`).
- **Delete, move, restore.** `delete_project_artifact_logic`,
  `move_project_artifact_logic` (`marrow_server/src/tools/artifacts.py:98-148`)
  and `restore_backup` (`filesystem_utils.py:150-190`).
- **Tasks.** `UnitOfWork` writes the blob, then the LanceDB row, and restores
  the blob from a snapshot on failure (`marrow_server/src/storage/uow.py:68-149`).
- **Background.** `maintenance_loop` and `GhostPruner.prune`
  (`app_factory.py:26-96`, `marrow_server/src/storage/ghost_pruner.py:57-73`).
- **Auth.** `TokenAuthMiddleware` for MCP (`marrow_server/src/transport/middleware.py:151-227`);
  `authenticate_project_key` and `ApiKeyService.verify` for REST
  (`marrow_server/src/transport/rest/auth.py:18-30`,
  `marrow_server/src/services/api_key_service.py:128-134`).

## 5. Memory Data Model

```text
TASKS_DIR/projects/<project>/
  artifacts/session.md, spec.md, docs/..., sessions/history.md
  .history/artifacts/<path>/<YYYYmmdd_HHMMSS>.<ext>     one copy per save
  .history/tasks/<blob path>/<timestamp>.md
  .recycle_bin/<name>_<timestamp>.<ext>
  .db/blobs/{active,paused,done/<year>}/<KEY>.md
  .db/index.lancedb:
    task_index            id, key, title, type, status, priority, file_path, updated, project, vector
    artifact_index        path, updated, vector
    artifact_chunks       path, section, start_line, end_line, updated, vector
    artifact_chunk_keywords  path, start_line, end_line, keywords, extracted_at
    code_skeleton_index   path, project, chunk_type, chunk_name, skeleton_text, lines, updated, is_test, vector
```

The schemas are in `marrow_server/src/storage/entities.py:8-205`. Every time
field is a write time. `task_index` and `code_skeleton_index` carry a `project`
column inside a database that already belongs to one project; the artifact
tables carry none. A snapshot is a whole copy with no operation, writer or
reason beside it. `HISTORY_TIMESTAMP_FORMAT` is `%Y%m%d_%H%M%S`
(`marrow_server/src/common/path_resolver.py:120`), and `FileAccessor.copy` is
`shutil.copy2` (`marrow_server/src/common/file_accessor.py:54-56`). A second
save to the same file within one second overwrites the snapshot the first save
took, and the text from before the first save is lost.

`VALID_TRANSITIONS` names statuses the enum does not have, `analysis` and
`blocked`, and lacks `in_progress` and `done` (`uow.py:26-32`). Its only reader
is `move_task_status_atomically` (`:151-169`), which nothing calls;
`update_task` instead requires a resolution of five characters on any status
change (`marrow_server/src/domain/validators/status_change.py:13-26`).

## 6. Retrieval Mechanics

The `semantic_search` tool is the main read. It embeds the query with
`paraphrase-multilingual-MiniLM-L12-v2`, prefilters `artifact_chunks` by
`path LIKE '<scope>/%'` for each requested scope, and returns `limit` hits
(`artifact_repository.py:303-351`). With `LITERAL_EXTRACTION=on` a BM25 lane over
`artifact_chunk_keywords` runs with the same scope filter, and the two lists are
fused by reciprocal rank with `k=60` (`:34-68`). The scope builder escapes
backslash, quote, `%` and `_` before building the `LIKE` (`:20-31`). Each hit's
text is then read from the file on disk at the stored line range, so a stale
row returns current text under an old range, or a warning when the file is gone.

`search_project_artifacts` is a cascade: ten whole-file vector hits with a
300-character snippet, then a case-insensitive substring grep over `artifacts/`
and the project root that skips dotfiles and anything under `.db` or `.history`
(`marrow_server/src/tools/artifacts.py:152-221`). `search_tasks` is a filter on
status, priority and type, returned in table order with no ranking
(`marrow_server/src/services/task_query_service.py:14-40`). The README lists it
as *"Semantic search over tasks"*; the vector path,
`semantic_search_tasks_logic` (`artifact_query_service.py:16-44`), has no
caller.

Session context is injected whole, not retrieved: role header, core and phase
guidelines, `session.md`, `spec.md`, the foundational ADR summaries a role lists,
playbooks and the next-step line (`session_context.py:98-114`). `session.md`
and `spec.md` are read in `full` mode
(`marrow_server/src/services/session_service.py:50-51`), which returns the
whole file and raises above 1 MB rather than truncating
(`marrow_server/src/tools/utils/artifact_strategies.py:168-185`). The bundle as
a whole has no budget.

## 7. Write Mechanics

Writes are explicit tool calls. The agent blocks on the whole chain: snapshot,
write, re-read, whole-file embedding, chunking with one embedding per chunk,
optional keyword extraction, and a `VECT_DEBOUNCE_SECONDS` sleep per path,
0.5 seconds by default (`artifact_pipeline.py:248-297`,
`marrow_server/src/config.py:48`). A saved artifact is searchable when the call
returns. The LanceDB ANN index is rebuilt 20 seconds after writes go quiet
(`marrow_server/src/storage/db.py:112-153`, `app_factory.py:112-113`).

**Delete leaves the chunks.** `delete_project_artifact_logic` recycles the file
and calls `ArtifactRepository.delete`, which removes the `artifact_index` row
only (`marrow_server/src/tools/artifacts.py:137-148`,
`artifact_repository.py:103-105`). The `artifact_chunks` and keyword rows stay
until `maintenance_loop` runs `GhostPruner`, which sleeps 1,800 seconds before
its first pass (`app_factory.py:39-44`, `ghost_pruner.py:61-73`). Until then the
deleted path is returned by `semantic_search` with its section name and a
"no longer exists" warning in place of content. Move rewrites chunk paths
directly and is covered (`artifact_repository.py:191-234`).

**Restore leaves the index on the replaced text.** `restore_backup` writes the
snapshot's bytes straight to disk (`filesystem_utils.py:182-188`) and never
reaches `VectorizationHandler`. Chunks, vectors and line ranges stay those of
the version that was replaced until the next save of that file or a manual
`reindex-chunks`. Hydration then reads the restored file at the old ranges.

**The prepend-only log accepts a rewrite.** `HistoryMdIntegrityHook` says it
guarantees *"past entries can never be silently edited, truncated, or
overwritten"* (`history_integrity.py:7-22`). Its check is that `old_str` is a
prefix of the file (`:58-65`). A patch whose `old_str` is the entire file is a
prefix, and `PatchStrategy` replaces it with any non-empty content
(`artifact_strategies.py:433-452`). The system's own writer uses that shape:
`_decide_and_append_history` passes the whole file as `old_str`, in a variable
named `existing_first_line` (`session_pipeline.py:157-173`). The snapshot taken
before the save keeps the prior text, and `delete_project_artifact` reaches the
file with no hook at all.

`ValidationHandler` protects `memory/decisions.md` to append-only
(`artifact_pipeline.py:194-198`). The template keeps decisions under
`docs/decisions/` and creates no `memory/` folder, and `uow.py`'s
`_check_domain_protection` has no caller (`uow.py:35-37`, `:58`).

## 8. Agent Integration

The MCP surface is 24 tools in five groups, each switchable by a
`TOOL_GROUP_*_ENABLED` flag (`marrow_server/src/transport/tool_registry.py`).
The agent holds every verb: save, move, delete and restore artifacts, add,
update and complete tasks, create projects, and run build manifests. The
guidelines ask it to call `get_session_context` first and to write `session.md`
with the next role and a handover note at the end of a session
(`marrow_server/project-template/artifacts/docs/manuals/guidelines/core.md`).
There is no hook into a host's lifecycle: context arrives when the model calls
for it.

The REST API mirrors the operations layer for scripts and CI, excluding
`list_projects`, `init_project` and `run_project_build`, and a unit test
compares each MCP tool's parameters with the matching REST operation (`marrow_server/tests/unit/transport/test_rest_mcp_parity.py`).
Adapting it to another agent means any MCP client with a bearer header; the
handoff protocol lives in the template's Markdown, which a project can rewrite.

## 9. Reliability, Safety, and Trust

**The boundary is the folder.** Each project has its own directory and LanceDB
database, chosen by name through `_project_root`, which takes the basename and
checks containment under `PROJECTS_ROOT`
(`marrow_server/src/common/path_resolver.py:145-152`). On MCP one server-wide
`SECRET_TOKEN` reaches every project, and the project is a tool argument
(`marrow_server/src/transport/middleware.py:151-227`). On REST the project in
the path must match a key in that project's `.settings`, compared as SHA-256
digests against every entry with no early exit, and a key for another project
returns the same 401 (`api_key_service.py:80-89`, `:128-134`,
`marrow_server/tests/integration/rest/test_rest_auth.py:23-36`). Keys live
outside `artifacts/`, so the agent's tools cannot write them.

**`scope_enforced` is withheld.** The boundary is a physical partition: one
database per project with no predicate needed. `task_index` and
`code_skeleton_index` do store `project` and some reads filter on it
(`marrow_server/src/storage/repositories/task_repository.py:114-119`,
`marrow_server/src/storage/repositories/skeleton_repository.py:189-201`), but the
filter repeats the partition, and on MCP its value is the caller's argument. The
artifact tables, where the agent's memory lives, have no project column. The
`scopes` on `semantic_search` are directory filters the caller chooses, not an
identity.

**`human_review` is withheld.** `requires_approval` selects between two
template sentences, *"HARD STOP — await explicit human GO before proceeding"*
and *"Auto-advance — no approval gate"* (`session_context.py:13-42`). Nothing in
code waits on a person. The role advances when the agent writes a new
`next_agent_role` into `session.md`, and `role_profiles.yaml`, which sets
`requires_approval`, is an artifact the same `save_project_artifacts` call can
patch. The init guideline tells the agent to do exactly that when a person
agrees a new role
(`marrow_server/project-template/artifacts/docs/manuals/guidelines/init.md:19-22`).

**`audit_log` is withheld.** `.history` is a version store: whole copies keyed
by second, with no operation, writer or reason, none for delete or move, and an
overwrite inside one second. `sessions/history.md` records role handoffs, not
store mutations, and its hook accepts a rewrite (section 7).

**No tombstone, trust state or validity time.** The recycle bin holds deleted
files by name and timestamp, keyed on a record; nothing stores a rejected value.
Task status and the ADR index carry no epistemic state: `adr_service.load` reads
every ADR the index lists under *Foundational ADRs* with no status check
(`marrow_server/src/services/adr_service.py:14-38`).

**Concurrency.** Skeleton writes and batch task moves take per-table
`asyncio.Lock`s in one process (`marrow_server/src/storage/db.py:23-92`).
Artifact saves take none: two saves of one file in flight both read the old
text and the later write wins.

## 10. Tests, Evals, and Benchmarks

The suites are substantial: 972 test functions, and CI runs the server's unit
tests, the MCP integration tests and the REST integration tests
(`.github/workflows/ci.yml:39-60`). I ran none of them.

**The scope tests earn `negative_eval`.** `test_artifact_chunk_scope_search.py`
indexes chunks inside and outside a scope in a real LanceDB table, every one
under the same patched vector so ranking cannot select, and asserts set
equality with the in-scope paths
(`marrow_server/tests/unit/services/test_artifact_chunk_scope_search.py:48-104`).
The sibling folder `F40002020-other-feature` and a neighbour of a `%` scope are
asserted absent from a non-empty result. The rename test asserts the old path
absent beside the new one (`test_artifact_chunk_change_path.py:51-70`). Both
assert about a directory filter and a path, not about a corrected value.

**What is not pinned.** No test searches after `delete_project_artifact` before
pruning, or after `restore_project_artifact`. The history hook's tests cover a
replace, a non-prefix patch and a true prepend; none tries a patch whose
`old_str` is the whole file (`marrow_server/tests/unit/tools/test_history_integrity.py:36-96`).
`test_embedding_drift.py` checks embedding stability against committed baseline
vectors. No retrieval-quality benchmark is committed and no paper is cited.

## 11. For Your Own Build

### Steal

- **Snapshot before the write, inside the same call.** A whole-file copy taken
  only when the update has validated is a cheap undo for an agent that edits
  Markdown.
- **Hydrate hits from the live file.** Returning the current text at the stored
  range means a stale index row cannot serve deleted words.
- **Bind the credential to the partition.** A per-project key compared as a
  digest against every entry, with one uniform 401, is a small amount of code.
- **Test a filter with a fixture it must exclude.** Same vector for every row,
  a sibling prefix, a wildcard character, and set equality.

### Avoid

- **A prefix check as an append-only guard.** Check that the new content ends
  with the old file, or append through a verb that takes only the entry.
- **Second-resolution version names with an overwriting copy.** Add a counter
  or refuse to overwrite.
- **Index maintenance on a different clock from the file.** Delete and restore
  should touch the index in the same call that changes the file.
- **An approval gate written as a sentence in the context the model reads,**
  configured in a file the model can edit.

### Fit

Marrow suits one developer, or a small team behind one token, who wants
coding agents on different models to hand work to each other through files a
person can open. The operator stands up Docker and a worker per source tree,
and pays no model bill. It does not suit anyone who needs a person's approval
to hold, a record of who changed a decision, or deletion that takes effect in
search at once. Treat its role pipeline as a convention the agent follows.

## 12. Open Questions

- Are ADR-0043, ADR-0053 and the other decision records the code cites kept in
  a private repository, and do they say why delete leaves chunk rows to the
  pruner?
- Is `semantic_search_tasks_logic` meant to back `search_tasks`, as the README
  says?
- Is the HARD STOP meant to be enforced anywhere outside the prompt, for example
  by a client?
- Should `restore_project_artifact` run the vectorization step?

## Appendix: File Index

- **Storage and schema:** `marrow_server/src/storage/entities.py`,
  `storage/db.py`, `storage/uow.py`, `storage/blobs.py`,
  `storage/repositories/{artifact,task,skeleton}_repository.py`,
  `common/path_resolver.py`, `common/file_accessor.py`.
- **Write path:** `tools/artifact_pipeline.py`, `tools/session_pipeline.py`,
  `tools/pipeline_dispatcher.py`, `tools/utils/artifact_strategies.py`,
  `tools/utils/artifact_integrity_hooks.py`, `tools/utils/history_integrity.py`,
  `tools/utils/filesystem_utils.py`.
- **Retrieval and context:** `services/artifact_query_service.py`,
  `services/task_query_service.py`, `tools/artifacts.py`,
  `tools/session_context.py`, `services/session_service.py`,
  `services/adr_service.py`, `services/role_profile_service.py`.
- **Background:** `transport/app_factory.py`, `storage/ghost_pruner.py`,
  `services/maintenance_service.py`; `marrow_worker/src/transport/outbox.py`.
- **MCP and REST:** `transport/modules/*/tools.py`, `transport/modules/*/routes.py`,
  `transport/middleware.py`, `transport/rest/auth.py`,
  `services/api_key_service.py`, `transport/vectorize_router.py`.
- **Template:** `marrow_server/project-template/artifacts/` (guidelines,
  `role_profiles.yaml`, `session.md`).
- **Tests:** `tests/unit/services/test_artifact_chunk_scope_search.py`,
  `test_artifact_chunk_change_path.py`, `tests/unit/tools/test_history_integrity.py`,
  `tests/integration/rest/test_rest_auth.py`, `test_rest_isolation.py`.

Paths under `marrow_server/src` are abbreviated from the second line of each
item.

### Recorded searches

Run from the repository root at the pinned revision with `git grep`. Each
pattern was checked to be able to match.

- `git grep -n "semantic_search_tasks_logic"` — the definition at `marrow_server/src/services/artifact_query_service.py:16` and a docstring in `domain/responses.py:64`; no caller.
- `git grep -n "move_task_status_atomically"` — the definition at `marrow_server/src/storage/uow.py:151` only; no caller.
- `git grep -n "_check_domain_protection" -- marrow_server/src` — the definition at `uow.py:58` only.
- `git grep -n "delete_chunks_by_path" -- marrow_server/src` — the repository method and `GhostPruner`; no call from the delete tool.
- `git grep -n -E "upsert_chunks\(|VectorizationHandler\(" -- marrow_server/src` — the save pipeline, the move fallback and `reindex_chunks.py`; nothing on the restore path.
- `git grep -n -i -E "audit|event_log|mutation_log"` — `pip-audit` in `ci.yml` and one test comment; no mutation record. Control: the same pattern matches the CI step.
- `git grep -n -i -E "tombstone"` — no match; control `git grep -c -i -E "reject" -- marrow_server/src` matches seven files.
- `git grep -n -i -E "valid_from|valid_to|valid_until|valid_at|invalid_at"` — only `invalid_token` in the auth middleware and two tests; no validity field.
- `git grep -n -i -E "verified|unverified|confidence|trust_level" -- marrow_server/src marrow_worker` — `delete_unverified=True` in two LanceDB cleanup calls; no trust field.
- `git grep -n "requires_approval" -- marrow_server/src` — the role record migration, the profile loader and the two template choices in `session_context.py:32`, `:35`; no check that waits.
- `git grep -n "memory/" -- marrow_server/project-template` — no match; control `git grep -c "decisions/" -- marrow_server/project-template` matches three files.
- `git ls-files | grep -i -E 'adr|decision|0043|0053'` — the template's empty `decisions/adr/.keep`, its `0000-index.md` and `adr_template.md`, `adr_service.py` and its test; no decision record.
- `git grep -o -h -E 'ADR-?[0-9]{2,4}' -- marrow_server/src | sort -u` — 18 labels, ADR-01 through ADR-0057.
- `git grep -n -i -E 'arxiv|bibtex|citation\.cff|@article'` — test fixture strings in two keyword tests; no paper.

## History

**2026-12-15** — [`a0e78b39d37c1414625edd51f849e57c83b91bd4`](https://github.com/desikai-lab/Marrow/commit/a0e78b39d37c1414625edd51f849e57c83b91bd4) — first report, at a0e78b3 (a Dependabot bump of fastapi in `marrow_server`, dated 11 December 2026). One mark, `negative_eval`, on the chunk scope tests ([section 10](#10-tests-evals-and-benchmarks)); `scope_enforced`, `human_review` and `audit_log` withheld in [section 9](#9-reliability-safety-and-trust). Screened before reading: `smithery.yaml` is an auto-run surface, the `conftest.py` files execute at test time, two dependency files are inside the cooldown and six surfaces are unpinned; none was run. Read with `git grep` and `sed`; nothing installed, built or run.
