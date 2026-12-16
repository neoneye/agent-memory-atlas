---
title: "m3 Memory"
eyebrow: "Local MCP memory that supersedes on similarity"
description: "A local-first SQLite MCP memory for coding agents whose writes auto-supersede similar memories, with bitemporal columns, a mutation history and opt-in agent isolation."
root: ../..
page_kind: system
source_name: "skynetcmd/m3-memory"
source_url: https://github.com/skynetcmd/m3-memory
archive_name: "skynetcmd--m3-memory"
revision: 21688e83beb09e29931dee4f1b5c91371087fe91
revision_url: https://github.com/skynetcmd/m3-memory/commit/21688e83beb09e29931dee4f1b5c91371087fe91
analyzed_at: 2026-12-16
licence: "Apache-2.0, with a NOTICE requesting attribution for the architecture"
size: "180,499 lines of Python outside tests; the memory package, memory_core and maintenance are about 30,700 of them"
activity: "2,532 commits on main by 4 contributors, 7 April 2026 – 6 November 2026"
tests: "6,176 pytest functions in 740 files, 141,165 lines"
capabilities: "bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  bitemporal: "valid_from and valid_to on every memory row beside created_at and updated_at, closed on supersession and read by as_of, which admits superseded rows | memory/migrations/010_tier_features.sql:9-11; bin/memory/write.py:498-538, 1063-1143; bin/memory/backends/dialect.py:432-435, 1181-1198 | memory_write_impl stores a caller-supplied or observer-extracted valid_from (default now) and valid_to; _mark_superseded closes valid_to at the replacement's valid_from while updated_at records the act; under as_of the live predicate admits an is_deleted row whose valid_to is set, and scope_predicates keeps rows valid at that instant on every candidate path | a row soft-deleted outright that carried a caller-supplied valid_to is admitted too; without as_of no predicate reads valid_to"
  scope_enforced: "user_id, scope and agent_id on each row, applied as SQL predicates built once and passed to every search candidate path | memory/migrations/009_scoping_and_history.sql:8-9; bin/memory/backends/dialect.py:326-437; bin/memory/search.py:802-813, 968, 1113, 1165, 1277 | one row-filter dict carries user, scope, type, agent, requesting_agent, conversation, variant and as_of to the keyword short-circuit, the no-vector fallback, the main SQLite branch and the PostgreSQL branch; requesting_agent adds (scope != 'agent' OR agent_id = ?) | every key is caller-supplied and empty means unfiltered; on the stdio MCP bridge agent_id and requesting_agent are what the model sends; M3_ENFORCE_AGENT_ISOLATION is off by default"
  audit_log: "memory_history, an insert-only table of create, update, delete, supersede, resolve and hidden-character-removal events with prev_value and new_value, in the primary store | memory/migrations/009_scoping_and_history.sql:18-30; bin/memory/db.py:572-610; bin/memory_core.py:881-927, 1003; bin/memory/write.py:619, 1142; bin/memory_maintenance.py:1318 | _record_history is called from memory_write, memory_update per changed text field, memory_delete, supersession from every caller, and retention soft-deletes; no path updates a history row; a failed insert is logged at warning naming the memory and event | importance, metadata and pin changes and the session-expiry soft-delete write no event; memory_update records no actor; gdpr_forget deletes a subject's history rows"
  negative_eval: "another agent's private memory and a superseded value must not be returned, each asserted beside a positive control over a populated store | tests/test_agent_isolation.py:125-145, 191-208; tests/test_scored_search_filters_each_backend.py:52-60; tests/test_as_of_sees_superseded.py:27-44 | the semantic-mode cases seed four rows with one shared vector across two agents and three scopes; the keyword-mode case runs once per backend through the short-circuit and asserts the shared row present and the private row absent; the as_of case asserts the replacement absent at the earlier instant and the superseded row absent now; CI runs pytest tests/ -m 'not integration and not slow' | the PostgreSQL parametrisation skips without a cluster in the default lane and runs in the PostgreSQL job; the deleted-outright as_of case seeds one row and has no positive control"
stack_storage: "sqlite, postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A memory_items row: type from a closed list, title, content up to 50,000 characters, metadata JSON, agent_id, user_id, scope, importance, confidence, valid_from and valid_to, is_deleted"
  storage: "SQLite by default (agent_memory.db with FTS5 and BLOB embeddings), PostgreSQL as an alternative primary with an optional pgvector copy; separate SQLite files for chat logs and indexed files"
  retrieval: "Hybrid BM25 plus cosine over BGE-M3 vectors (an in-memory int8 index or a full scan), MMR, optional reranker; an FTS exact-substring short-circuit under the same row filter; opt-in graph and session expansion on the routed search"
  write: "Explicit MCP or CLI memory_write; content-safety regex and SQL-parse gate; embedding inline when a fast embedder is up, else deferred with the contradiction check owed to the backfill; automatic supersession of similar rows when the write names a user or agent"
  update_delete: "memory_update in place with history; memory_supersede closes valid_to and soft-deletes the old row, or retires it into an existing one; every delete is soft except gdpr_forget, a planned two-step erasure; no tombstone"
  scoping: "user_id, scope (agent, user, session, org) and agent_id columns with SQL predicates on every candidate path, all caller-supplied and empty by default; requesting_agent isolation opt-in"
  integration: "stdio MCP server registering six startup tools with m3_call as the route to the rest, a Claude Code plugin whose hooks capture chat turns and inject a session-recall menu, a JSON CLI, an HTTP bridge with bearer auth, LangChain, CrewAI and PydanticAI adapters"
  background: "A cognitive loop running classification, embedding backfill with owed contradiction checks, entity extraction, Observer and Reflector model passes, session summaries, and hourly maintenance: decay, reinforcement, retention and expiry soft-deletes"
  trust: "Float confidence from provenance and a corroboration ledger, ranking only and off by default; no status withholds a memory"
  strengths: "Supersession closes validity with a compare-and-set so racing writers cannot double-close; one row filter shared by every candidate path and pinned by a structure test; point-in-time reads that see corrected values; failures logged with cause and repair command"
  risks: "A write with cosine above 0.92 and different content soft-deletes an older same-type memory of the same user across agents; the Reflector model retires observations it judges superseded; model-supplied identity on stdio; the domain loader the tool descriptions name is unreachable by default"
---

## 1. Executive Summary

m3 Memory is a local-first memory server for coding agents: a SQLite store,
PostgreSQL optional, behind a stdio MCP bridge over a catalog of more than a
hundred tools. Around it sit a JSON CLI, a Claude Code plugin that captures chat
turns and offers a recall menu at session start, and a background loop that
classifies, embeds, extracts, summarises and decays. One store is meant to be
shared by Claude Code, Cursor, Gemini CLI and other agents on one machine.

What is notable is that correction is built into the write. A new memory whose
vector sits above 0.92 cosine to an older one of the same type, with different
content, closes the older row's `valid_to`, soft-deletes it, links it with a
`supersedes` edge and records a history event, all behind a compare-and-set.
Explicit `memory_supersede` does the same for a named row, and a point-in-time
read returns the row as it stood before.

What is weak is the trigger. Supersession by similarity decides truth from
proximity, across every agent of a user when the write names only `user_id`. A
second producer, the Reflector model pass, retires observations it judges
superseded. Identity on the stdio transport is whatever the model sends.

The reading covered the core `memory_items` store: `bin/memory/`,
`bin/memory_core.py`, `bin/memory_maintenance.py`, the catalog under
`bin/catalog/`, the session-recall hook, and the migrations. The chat-log store,
the file-ingestion store (`bin/files_memory/`), the wiki compiler (`bin/wiki/`),
tasks, handoffs and the PostgreSQL sync were read only where they touch that
store.

Four marks: `bitemporal`, `scope_enforced`, `audit_log`, `negative_eval`.
Section 9 names the three withheld and the limits on the four awarded.

**Licence.** Apache-2.0, with the licence file in the tree and the manifests
agreeing. The one overreach is in `NOTICE`, which says the notice and the
copyright line *must be preserved* by anyone using the project *"in whole or in
part, including its source code, design, or architecture"*, citing section 4.
Section 4 attaches to redistributing the Work or a Derivative Work, not to
reusing a design; the next paragraph of `NOTICE` itself turns architectural
attribution into a request.

## 2. Mental Model

A memory is a row. It becomes a belief the moment `memory_write` commits: there
is no candidate state, and the model-free write path stores the caller's text
verbatim after hidden-character removal and a regex and SQL-parse safety gate
(`bin/memory/write.py:321-338`; `bin/memory/util.py:52-136`). Everything after
that is ranking, except four exits.

**Supersession by similarity.** On a singleton write with a vector,
`_check_contradictions` scores the 200 nearest live rows of the same type,
scoped to the same `user_id` when one is given and to the same `agent_id` when
one is given (`bin/memory/write.py:1990-2006`). Any row above
`CONTRADICTION_THRESHOLD` (0.92, `bin/m3_core/config/keys_search.py:163-168`)
whose content differs fires under the default `loose` title gate
(`write.py:2089-2090`). A write naming neither `user_id` nor `agent_id` may only
relate or corroborate (`:2059-2060`, `:2099`). The older row gets
`is_deleted = 1` and `valid_to` closed, and nothing about it is kept as
rejected.

**Supersession by name or by model.** `memory_supersede` retires a named row,
into a new memory or an existing one, refusing an owner mismatch it can see
(`write.py:1338-1351`). The Reflector model pass maps each supersedes pair it
emits back to two observation rows by text and closes the older through the same
`_mark_superseded` (`bin/run_reflector.py:303-330`). Session summaries and
belief consolidation use the same write.

**Deletion.** Soft (`is_deleted = 1`), by the agent, a curation plan, a
per-agent retention policy, or the 24-hour expiry every `scope='session'` memory
is born with (`write.py:464-468`). A `hard=True` request is honoured as soft
(`bin/memory_core.py:990-1013`).

**Erasure.** `gdpr_forget` is the one hard delete: a plan with a 15-minute token,
then a confirm carrying a compliance record, removing a subject's rows,
embeddings, edges, history, read log and archive copies
(`bin/memory_maintenance.py:2036-2066`).

Confidence is a float derived from provenance and a corroboration ledger
(`bin/memory/confidence.py`, `bin/memory/trust.py`). It feeds ranking when
`M3_CONFIDENCE_RANKING=1` and filters nothing (`bin/memory/config.py:251-254`).

```mermaid
%% caption: how a memory_items row becomes a belief, the producers that retire it, and which reads return a retired row
flowchart TD
    W["memory_write<br/>(MCP, CLI, observer)"] --> G{"hidden-char strip,<br/>safety regex and<br/>SQL-parse gate"}
    G -- "match" --> REJ["refused,<br/>nothing stored"]
    G -- "clean" --> ROW["row inserted:<br/>valid_from = given or now,<br/>valid_to = NULL,<br/>history: create"]
    ROW --> E{"fast embedder<br/>available?"}
    E -- "no" --> DEF["vector deferred;<br/>check owed to<br/>embed backfill"]
    DEF --> C
    E -- "yes" --> C{"same type, live,<br/>cosine above 0.92,<br/>content differs"}
    C -- "no user_id<br/>and no agent_id" --> REL["relate or<br/>corroborate only"]
    C -- "agent_id given" --> SAME["that agent's rows"]
    C -- "only user_id" --> USER["that user's rows,<br/>any agent"]
    SAME --> SUP["old row: is_deleted = 1,<br/>valid_to closed,<br/>supersedes edge,<br/>history: supersede"]
    USER --> SUP
    MS["memory_supersede"] --> SUP
    RF["Reflector model pass"] --> SUP
    SUP --> Q1{"default search"}
    Q1 --> MISS["superseded row<br/>not returned"]
    SUP --> Q2{"search with as_of"}
    Q2 --> HIT["returned while<br/>as_of is inside<br/>its validity"]
    ROW --> DEL["soft delete,<br/>retention, expiry"]
    ROW --> GD["gdpr_forget:<br/>plan, token, confirm;<br/>row and history erased"]
```

## 3. Architecture

The server is Python. `bin/memory_bridge.py` builds one FastMCP function per
`ToolSpec` in `bin/catalog/` and, in the default lazy mode, registers the six
startup tools `bin/tools_config.py:77-84` names: `memory_write`,
`memory_search`, `memory_supersede`, `memory_get`, `chatlog_search` and the
`m3_call` dispatcher, which invokes other catalog tools by name
(`bin/catalog/dispatch.py:328-367`). The same specs back the `m3` CLI and an
HTTP bridge.

The store is SQLite in WAL mode at `agent_memory.db` under the engine root
(`bin/memory/config.py:108`), or PostgreSQL through a backend seam
(`bin/memory/backends/`) whose `dialect()` supplies every placeholder, JSON
default, live predicate and scope predicate. Chat turns live in
`agent_chatlog.db` and indexed files in `files_database.db`, each with its own
migrations. Lexical search is FTS5 with BM25 on SQLite and tsvector on
PostgreSQL. Vectors are BLOBs in `memory_embeddings`. On SQLite a resident int8
index in the separately installed `m3_core_rs` picks the nearest rows inside the
SQL-filtered id set, falling back to a full scan
(`bin/memory/vector_index.py:1-19`). PostgreSQL keeps an optional pgvector copy
(`memory/migrations/postgres/pg_066_pgvector_column.up.sql`).

Embedding is BGE-M3, served by a shared local HTTP embed server, an in-process
GGUF path through `m3_core_rs`, or an OpenAI-compatible endpoint such as LM
Studio or Ollama. Model passes — classification, entity extraction, the Observer
and Reflector, session summaries, belief consolidation — call a local LLM
through `bin/llm_failover.py`.

`bin/m3_cognitive_loop.py` is a daemon, installed as a launchd, systemd or Task
Scheduler service, that runs every 300 seconds by default and chooses passes by
pending work, including a maintenance pass at most once an hour
(`bin/m3_cognitive_loop.py:2399`, `:2535-2537`, `:1921-1935`).

A second log sits outside the store. `bin/audit_trail.py` appends SHA-256
hash-chained entries to `audit_trail.log.jsonl` on `memory_delete`,
`memory_supersede` and erasure, under a cross-process file lock, and refuses to
chain from genesis when the last line does not parse (`bin/audit_trail.py:22-60`).

### Deployment and ergonomics

`pipx install m3-memory` and `m3 setup` wire the MCP server into detected agents
and provision the embedder. Nothing else must run: without a fast embedder,
writes defer their vectors and search degrades to FTS. No API key is required.
The store is a SQLite file readable with any client, and the dashboard on
127.0.0.1:8088 browses, edits, soft-deletes and restores rows; it requires a
token only when one is configured or the bind is not loopback
(`bin/dashboard_server.py:653-662`). A full install carries the loop daemon, an
embed server, a watchdog and a notification waiter as services, which is a real
operating surface for a single-user memory.

## 4. Essential Implementation Paths

**Write.** `memory_write_impl` (`bin/memory/write.py:341-688`): an empty
`variant` normalised to `None` at entry (`:390-395`), hidden characters stripped
and the safety gate run on content, title and metadata (`:438-443`), scope
coerced into `{user, session, agent, org}`, session expiry, one INSERT with
`valid_from` defaulting to now and `valid_to` stored NULL (`:498-538`), then
`content_hash` and derived `confidence` in one UPDATE (`:546-557`). Embedding
runs inline only when `fast_embedder_available()` (`:577-584`). History `create`
is recorded at `:619`. Fact enrichment and entity extraction are dispatched
non-blocking.

**Contradiction.** Gated on `check_contradictions` (default true) and a type
outside `CONTRADICTION_TYPE_EXCLUSIONS` (default `conversation`)
(`write.py:656`). With a vector, `_check_contradictions` (`:1939-2191`) fires
`_mark_superseded` with `require_active=True` (`:2122-2133`). Without one, a
deferred or failed embedding flags the row (`:657-666`), and the embed backfill
runs the owed check once the vector exists (`bin/embed_backfill.py:652-670`;
`write.py:1020`). With `M3_CORROBORATION=1`, an identical re-write at cosine 0.95
or above records a corroboration instead (`:2083-2085`).

**Supersede.** `_mark_superseded` (`write.py:1063-1143`) runs one UPDATE setting
`is_deleted = 1` and `valid_to` to the close time when it is open, optionally
guarded by `AND is_deleted = 0`, then inserts the edge and a `supersede` history
row on the same connection. `memory_supersede_impl` (`:1146-1335`) writes the
replacement first, then closes the old row, and on a lost race soft-deletes its
own replacement; with `replacement_id` it creates nothing
(`_supersede_into_existing`, `:1354-1406`).

**Search.** `memory_search_impl` (`bin/memory/search.py:2818`) formats
`memory_search_scored_impl` (`:729-1780`). That function builds one row filter
(`:802-813`), tries an FTS short-circuit for queries over three characters in
hybrid or keyword mode (`:908-1056`), and returns early when at least `k` rows
contain the exact phrase, merging fewer into the ranked result. Otherwise it
embeds the query, falls back to FTS-only if no vector comes back
(`:1100-1114`), and builds the main WHERE from the live predicate and the same
filter (`:1156-1168`).

**Context injection.** The plugin's SessionStart hook runs
`bin/hooks/session_start.py`, which on a fresh start injects a recall menu as
`additionalContext` (`:92`, `:122`). The menu lists up to three of this agent's
recent session summaries and the latest of up to three other agents, scoped to
the capture user, framed as data, with ids the agent loads through `memory_get`
on the user's choice (`bin/session_recall.py:1144-1160`, `:1287-1311`). Nothing
else is injected; the agent calls `memory_search`.

**Update and delete.** `memory_update_impl` (`bin/memory_core.py:833-938`)
records history per changed content, title, type, `refresh_on`,
`refresh_reason` and `conversation_id`, drops stale vectors and re-embeds.
`memory_delete_impl` (`:990-1013`) records a `delete` event and soft-deletes.

**Maintenance.** `memory_maintenance_impl` (`bin/memory_maintenance.py:1339`)
decays importance, reinforces accessed rows, re-aggregates confidence, enforces
retention with archive and history (`:1266-1336`), soft-deletes expired rows
(`:1419-1436`), prunes orphan embeddings and read-log rows past 90 days, and
counts low-importance candidates without deleting them (`:1475-1500`).

**Chat capture.** Stop and PreCompact hooks run `m3 hook claude-capture`, which
ingests the transcript into the chat-log DB; SessionEnd starts a session
summary. `chatlog_promote` copies turns into `memory_items` as `conversation`
rows (`bin/chatlog_core.py:1071-1077`).

## 5. Memory Data Model

| Field | Notes |
| --- | --- |
| `id`, `type`, `title`, `content`, `metadata_json` | type from `VALID_MEMORY_TYPES` (`bin/catalog/spec.py:22`) |
| `agent_id`, `model_id`, `change_agent`, `source`, `origin_device` | provenance, caller-supplied |
| `user_id`, `scope` | migration 009; scope in `user`, `session`, `agent`, `org` |
| `valid_from`, `valid_to` | migration 010; validity time, zoned UTC since migration 061 |
| `created_at`, `updated_at` | record time |
| `is_deleted`, `expires_at`, `pinned` | lifecycle |
| `importance`, `importance_raw`, `confidence`, `corroboration_count`, `contradiction_count`, `helpful_count`, `unhelpful_count`, `access_count`, `last_accessed_at` | ranking signals, migrations 035, 037 and 049 |
| `content_hash`, `conversation_id`, `refresh_on`, `refresh_reason`, `variant` | integrity, grouping, review reminders, benchmark tagging |

Beside the row sit `memory_embeddings`, one or more vectors per row keyed by
`vector_kind`, and `memory_relationships`, typed edges unique per endpoint pair
and type since migration 039. `memory_history` holds mutation events.
`memory_corroborations` is an insert-only ledger of corroboration and
contradiction deltas (`memory/migrations/036_trust_and_corroboration.up.sql`).
`memory_archive` copies each row a retention pass removed, keyed on the original
id (`042_memory_archive.up.sql`). `memory_access_log` records who read which
memory and when, on by default and kept 90 days
(`053_memory_access_log.up.sql`). `agents.trust_score` weights sources.

**The validity interval has one writer that closes it.** `valid_to` is set by a
caller at write time or by `_mark_superseded`. The Observer pass writes
`valid_from` from the date a turn refers to (`bin/run_observer.py:387-401`), so
for observations the two clocks differ in practice, not only in schema.

**Scope is advisory until someone passes it.** The column defaults are `''` and
`'agent'`; `memory_write` defaults `scope` to `agent`, but reads apply no scope
unless the caller names one, and `M3_ENFORCE_AGENT_ISOLATION` is off by default
(`bin/m3_core/config/keys_runtime.py:180-184`).

## 6. Retrieval Mechanics

The main path blends vector similarity and BM25 at `vector_weight` 0.7, adds
importance, recency, title-overlap, role and procedure terms and, when enabled,
a confidence term (`bin/memory/search.py:1476-1609`), then applies MMR. An
optional sentence-transformers cross-encoder reranks. `memory_search_routed`
adds temporal routing, session and graph expansion, entity-graph expansion and a
0.5 demotion of rows that are the target of a `supersedes` edge, all opt-in
(`:2434-2463`).

**Every candidate path reads one row filter.** The keyword short-circuit, the
no-vector fallback, the SQLite main branch and the PostgreSQL branch each pass
the same dict to `Dialect.scope_predicates` (`search.py:968`, `:1113`, `:1165`,
`:1277`), which renders user, scope, type, agent, `requesting_agent`,
conversation, variant and `as_of` predicates
(`bin/memory/backends/dialect.py:326-437`). Expansion steps apply
`row_visibility`, the same boundary without the type and conversation narrowing
(`dialect.py:1200-1228`). `tests/test_scratchpad_filter.py:44` asserts every
`scope_predicates` call in the module passes the shared filter.

**`as_of` sees what supersession closed.** Without `as_of` the live predicate is
`is_deleted = 0`; with it, a deleted row whose `valid_to` is set also qualifies,
and the window keeps rows with `valid_from` at or before the instant and
`valid_to` after it or open (`dialect.py:1181-1198`, `:432-435`). A row deleted
outright keeps `valid_to` open and stays hidden. A row soft-deleted outright
that was written with an explicit `valid_to` is admitted while `as_of` falls
inside its window. This was read, not reproduced.

**A closed interval does not filter a default search.** Without `as_of`, no
predicate reads `valid_to`, so a live row whose validity ended is ranked like
any other.

Retrieval is tool-mediated. The result is capped at `k` (1-100) and returned as
text or JSON records; the session-start menu carries summary titles and ids,
not memory content.

## 7. Write Mechanics

Writes are explicit tool or CLI calls, plus machine producers: the Observer
(model-extracted `observation` rows from the chat log), the Reflector, session
summaries, belief consolidation (dry-run unless `autonomy.consolidation_auto`
is set, `bin/consolidate_beliefs.py:76-90`), fact enrichment and procedure
distillation. Every row-creating producer goes through `memory_write_impl` or
the bulk variant, and so through the same contradiction check.

**The contradiction check is the correction mechanism, and it is lossy by
design.** Two memories of the same type that embed within 0.92 cosine and
differ in text are treated as a correction of the older by the newer. Two
different true facts phrased alike — two services' ports, two projects'
conventions under one user — are within that radius. The result reports
`(superseded N conflicting memories: …)`; the older row leaves every default
read, and `memory_history` holds its text. The bulk path defaults the check off
(`write.py:1420-1446`).

**Owner scoping of the check depends on identity arriving.** With an `agent_id`
the scan is that agent's rows. With only a `user_id` it spans every agent of
that user, which is how the Observer writes: `user_id` from the chat log and no
`agent_id` (`bin/run_observer.py:392-401`). With neither, nothing is superseded
(`write.py:2059-2060`). The stdio bridge does not inject `agent_id`
(section 8).

**The Reflector decides by model output.** It emits pairs of observation texts,
resolved to rows by exact text or a long prefix
(`bin/run_reflector.py:240-260`), and each resolved pair closes the older row
with `actor_id="reflector"`. It runs in the loop's enrich pass unless
`--no-reflect` is given (`bin/m3_cognitive_loop.py:1014`, `:2451`).

Deletion is soft. The agent-reachable `memory_feedback(misleading)` lowers
importance and records a contradiction; it deletes nothing
(`bin/memory_maintenance.py:949`). Decay multiplies importance by 0.995 per
pass for unpinned rows older than seven days (`:342`, `:1371-1398`); until 19
September 2026 a sweep soft-deleted every memory below 0.05 importance, and the
pass reports candidates instead, which `memory_restore` can bring back
(`:1475-1500`; `tests/test_no_autonomous_deletion.py:1-20`).

### Operational cost

- **Write:** synchronous SQL; no model call on the default path. Embedding runs
  inline on a fast tier and is otherwise deferred to the backfill pass, when the
  row is FTS-searchable at once and vector-searchable a loop cycle later
  (300 seconds by default). A deferred row's contradiction check runs with the
  backfill, so a near-duplicate can sit live beside its predecessor until then.
- **Background:** the loop's model passes are paced by a resource governor.
  Maintenance rewrites `importance` across eligible rows at most hourly, in SQL.
- **Read:** one search per tool call, bounded by `k`. The session-start menu is
  a few lines at the start of the session, injected once, so it sits in the
  prefix rather than invalidating it.

## 8. Agent Integration

`m3 setup` wires the stdio server into Claude Code, Cursor, Cline, Gemini CLI,
Antigravity, Aider, OpenCode, OpenClaw and Hermes. The Claude Code plugin
(`.claude-plugin/plugin.json`) registers the server and four hooks: the
recall menu on SessionStart, chat-log capture on Stop and PreCompact, and a
session summary on SessionEnd (`hooks/claude.json`). Slash commands under
`commands/` and two curator subagents under `claude/agents/` complete it.

**The default surface gates destruction and leaves correction open.** `m3_call`
refuses a tool marked `default_allowed=False` unless `mcp.allow_destructive` is
set, which it is not by default (`bin/catalog/dispatch.py:356-362`). That covers
`memory_delete`, `memory_delete_bulk`, `curate_memory_apply`, `memory_restore`
and `gdpr_forget`. `memory_supersede` is a startup tool, and `memory_update` and
`memory_dedup`, which supersedes duplicates when `dry_run` is false, are
default-allowed. With `tools.lazy = false` the bridge registers every tool
directly, and the `default_allowed` flag is not consulted on that path
(`bin/catalog/spec.py:161-164`).

**The domain loader is unreachable by default.** The slim tool descriptions
tell the agent to load a domain with `tools_load_domain`
(`bin/catalog/tools_slim.py:67-89`), and a comment calls it reachable through
`m3_call` (`bin/memory_bridge.py:281-284`). It is in neither the startup set nor
what `m3_call` dispatches (`dispatch.py:301`, `:342-348`), so the advice ends in
a `not_dispatchable` error.

**Identity is what the model sends.** The bridge wrapper runs validation and the
impl without `inject_agent_id`, and its comment says so
(`bin/memory_bridge.py:226-242`). The `agent_id` parameter on `memory_write`
is described as *"Injected by the orchestrator"*
(`bin/catalog/tools_memory.py:96`). `agent_id` and `requesting_agent` are
whatever the model supplies, and the read log records the claimed id or
`mcp-unauthenticated`.

The `curate-memory` subagent's tool list names `curate_memory_apply` and
`gdpr_forget` (`claude/agents/curate-memory.md:4`); those MCP names exist only
when lazy loading is off.

Adapting it to another agent is cheap: every tool is a JSON-in, JSON-out CLI
call, and the LangChain, CrewAI and PydanticAI adapters wrap the same catalog.

## 9. Reliability, Safety, and Trust

**Concurrency is handled where it was found to fail.** Supersession is a
compare-and-set on `is_deleted = 0`, so concurrent writers on PostgreSQL produce
one edge and one history row rather than N (`write.py:1112-1121`), and the
unique index from migration 039 backs it. History rows share the caller's
connection inside a savepoint, so SQLite writers do not contend and a failed
audit insert does not abort a PostgreSQL transaction (`bin/memory/db.py:597-610`).

**Tenancy is a caller convention.** User, scope and agent predicates are real
and centralised in one builder (`bin/memory/backends/dialect.py:326-437`), whose
docstring records the drift between hand-copied predicates it replaced
(`:347-358`). Every key is optional and supplied by the caller, and on stdio the
caller is the model. `memory_supersede` refuses a named owner that differs from
the row's, and its docstring says this is not authentication
(`write.py:1338-1343`).

**Injection defence is a pattern list.** `<script`, `javascript:`,
`__import__`, `exec(`, `eval(` and an ignore-previous-instructions phrase are
refused, as is text that parses as SQL containing drop, delete or alter
(`bin/memory/util.py:52-136`); hidden and control characters are stripped and
the removal recorded in history. A code memory mentioning `eval(` is refused; a
false fact phrased plainly is not.

**Uncertainty is representable as a number only.** Confidence and the
corroboration ledger say how sure; the search module and the dialect read no
review or trust status that would say whether a memory may be acted on.

**Privacy.** `gdpr_export` and `gdpr_forget` reach rows, embeddings, edges,
history, the read log, the archive, bypass rows, entity mentions and wiki
syntheses derived from erased rows. The hash-chained JSONL audit file keeps the
compliance record and is outside that erasure.

Capability marks:

- `bitemporal` — awarded. `as_of` returns superseded rows inside their window,
  tested on both backends; it also admits a row deleted outright that was
  written with a past `valid_to`.
- `scope_enforced` — awarded on the SQL predicates. Keys are optional and
  model-supplied on stdio.
- `audit_log` — awarded on `memory_history`. Importance, metadata and pin
  changes, and the session-expiry soft-delete, write no event
  (`bin/memory_core.py:910-913`; `bin/memory_maintenance.py:1419-1436`).
- `negative_eval` — awarded on three committed cases; section 10.
- `tombstone` — withheld. `memory_archive` is keyed on the memory id, the write
  path does not read it, and a superseded text can be written again as a new row.
- `trust_state` — withheld. `confidence` is a float used for ranking. The
  nearest state is a wiki synthesis's `metadata_json.authority`, which gates
  only how `bin/wiki/render.py` renders a page (`:396-433`), is writable through
  `memory_update(metadata=…)`, and filters no search.
- `human_review` — withheld. `chatlog_promote` and `files_promote` are
  default-allowed agent tools; the agent holds `memory_supersede`,
  `memory_update` and `memory_dedup`; the dashboard's resolve
  (`bin/dashboard_server.py:3037-3073`) edits after the fact; and the
  `gdpr_forget` confirm is a token the caller passes back.

## 10. Tests, Evals, and Benchmarks

Nothing was installed, built or run; everything below is from reading the tests
at the pin.

**The negative cases.** `test_requesting_agent_excludes_other_agents_private_rows`
(`tests/test_agent_isolation.py:125-145`) seeds four rows with one shared
vector, so ranking cannot hide a leak, and asserts `planner-private` is absent
while the requester's own private row and both shared rows are present; a
symmetric case follows (`:191`). It searches in `semantic` mode (`:105-106`).
`test_agent_isolation_boundary_holds`
(`tests/test_scored_search_filters_each_backend.py:52-60`) covers the keyword
path, which the short-circuit serves, once per backend: the shared row present,
the other agent's private row absent. Conversation and variant filters get the
same pair (`:34-49`).

**Point in time.** `tests/test_as_of_sees_superseded.py:27-44` supersedes a
memory and asserts that at the earlier instant the old row is present and the
replacement absent, and that the default read shows the reverse. The
deleted-outright case (`:47-58`) seeds one row and asserts it absent, which an
empty result would also pass.

**Supersession.** `tests/test_memory_supersede.py` asserts the explicit verb:
old row retained with `is_deleted = 1` and `valid_to` set, the edge, the history
event, inheritance, rollback of the orphan on a lost race, and owner refusals
(`:153-403`). `tests/test_write_variant_empty_contradiction.py` asserts that an
automatic supersession fires for a write with `variant` `None` or `""`, and
`tests/test_deferred_contradiction_check.py` that a deferred write gets its check
at backfill. These run in CI's default lane
(`.github/workflows/ci.yml:302`); the `each_backend` PostgreSQL cases skip there
without a cluster and run in the PostgreSQL job (`:495`).

**Structure tests.** Several suites assert source text rather than behaviour,
for example `tests/test_tenancy_sql_uses_the_seam.py:66-67`, which greps
`search.py` for hardcoded placeholders.

**Benchmark.** `benchmarks/longmemeval/LME-S_Benchmarking_Report.md` claims
99.2% session hit rate at k=10, 100% at k=20, and 92.0% QA (460/500) with an
Opus 4.6 answerer and the upstream GPT-4o judge, at engine commit `af650678`.
The harness is not in the tree: `benchmarks/` holds that report and a LoCoMo
placeholder, and `.gitignore:123-131` excludes the result JSONs. The figures
cannot be recomputed from the repository. No paper or citation file is
present.

## 11. For Your Own Build

### Steal

- **Close the old interval and write the edge in one compare-and-set.** A
  guarded UPDATE whose row count decides whether the edge and history are
  written makes supersession exactly-once under concurrent writers.
- **Build the row filter once and pass the same object to every candidate
  path**, then pin that with a test that reads the call sites, so a fast path
  cannot grow its own predicate list.
- **Let `as_of` admit rows closed by supersession and only those.** A deleted
  row whose `valid_to` is set was true for a while; one deleted outright was
  not.
- **Require an owner before an automatic retirement.** A write that names no
  user and no agent may relate, never supersede.
- **Keep the undecayed value beside the decayed one.** `importance_raw` makes
  a forensic read possible after decay has overwritten the live column.

### Avoid

- **Treating vector proximity as contradiction.** Near-duplicates and
  corrections share a neighbourhood with distinct true facts; a soft-delete on
  similarity needs a review step or a narrower trigger.
- **Letting a transport's schema default reach a filter.** An MCP default of
  `""` for `variant` filtered `variant = ''` against rows stored NULL, which
  matched nothing and switched the contradiction scan off for every MCP write
  until 9 October 2026.
- **Advertising identity injection the transport does not perform.**
- **Tool descriptions that route the agent to a tool the dispatcher refuses.**

### Fit

This suits one developer who wants several coding agents on one machine to
share a searchable store without a cloud account, and who will run its daemon
and embed server. It does not suit a team that needs tenant boundaries: every
key is supplied by the caller, and on the default transport the caller is the
model. The feature surface — a wiki compiler, file ingestion, tasks, handoffs,
PostgreSQL sync, session recall, a dashboard — is large for four contributors
and a first commit in April 2026; the tests are many and specific, and the
edges keep moving.

## 12. Open Questions

- How often does automatic supersession fire on distinct true facts in a real
  store, and does anyone read the `superseded N` suffix?
- How often does the Reflector retire an observation that was true, and does
  any read surface its `actor_id="reflector"` history rows?
- Is the PostgreSQL sync's `sync_conflicts` queue drained, and by whom? The sync
  was not traced.
- Does the in-process GGUF path or the resident vector index in `m3_core_rs`
  change any memory semantics, or only speed? That package was not read.
- Why does the earliest commit reachable from `main` date to 7 April 2026 when
  the repository was created on 26 February 2026?

## Appendix: File Index

- **Schema:** `memory/migrations/001_initial_schema.sql`, `009_scoping_and_history.sql`,
  `010_tier_features.sql`, `035_confidence.up.sql`,
  `036_trust_and_corroboration.up.sql`, `042_memory_archive.up.sql`,
  `049_memory_dynamics.up.sql`, `053_memory_access_log.up.sql`,
  `061_timestamps_utc_zoned.up.sql`.
- **Write:** `bin/memory/write.py`, `bin/memory/util.py`, `bin/memory/db.py`,
  `bin/embed_backfill.py`.
- **Read:** `bin/memory/search.py`, `bin/memory/backends/dialect.py`,
  `bin/memory/backends/sqlite_backend.py`, `bin/memory/vector_index.py`,
  `bin/memory/config.py`.
- **Update, delete, lifecycle:** `bin/memory_core.py`, `bin/memory_maintenance.py`,
  `bin/audit_trail.py`.
- **Background:** `bin/m3_cognitive_loop.py`, `bin/run_observer.py`,
  `bin/run_reflector.py`, `bin/consolidate_beliefs.py`, `bin/session_recall.py`.
- **Trust:** `bin/memory/confidence.py`, `bin/memory/trust.py`, `bin/wiki/authority.py`.
- **Integration:** `bin/memory_bridge.py`, `bin/tools_config.py`, `bin/catalog/`,
  `hooks/claude.json`, `bin/hooks/session_start.py`, `.claude-plugin/plugin.json`,
  `claude/agents/curate-memory.md`, `bin/dashboard_server.py`.
- **Tests:** `tests/test_agent_isolation.py`,
  `tests/test_scored_search_filters_each_backend.py`,
  `tests/test_as_of_sees_superseded.py`, `tests/test_memory_supersede.py`,
  `tests/test_write_variant_empty_contradiction.py`,
  `tests/test_deferred_contradiction_check.py`,
  `tests/test_no_autonomous_deletion.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the repository root.

- `git grep -n 'inject_agent_id' -- bin/memory_bridge.py` — the comment at `:226` only; the wrapper applies none.
- `git grep -n 'default_allowed' -- bin m3_memory` — readers in `catalog/dispatch.py:36` and `:356`, `mcp_proxy.py:350` and `:465` and the manifest generators; none in `memory_bridge.py` or `tool_loader.py`.
- `git grep -n 'tools_load_domain' -- bin/catalog/dispatch.py bin/tools_config.py` — `dispatch.py:301`, the exclusion set, and a comment in `tools_config.py`; not in `DEFAULT_STARTUP_TOOLS`.
- `git grep -n '_record_history' -- bin/memory_maintenance.py` — the retention write at `:1318` and its import; no call beside the expiry soft-delete.
- `git grep -n -E '_set_pinned|SET pinned' -- bin/memory_core.py` — the pin UPDATE at `:972` and its callers; no history call.
- `git grep -n -E "relationship_type = 'supersedes'" -- bin` — read only in `memory_search_routed_impl` (`search.py:2448`).
- `git grep -n -E 'renders_as_body|is_restricted' -- bin ':!bin/wiki/*'` — no match; the authority gate is read only inside `bin/wiki/`, where `render.py:400` reads it.
- `git grep -n -i -E 'tombstone|blocklist|denylist' -- 'bin/*.py'` — archive, chat-log prune, task sync, file-entity coalescence and FTS comments; no value-keyed refusal on a memory write.
- `git grep -n 'memory_archive' -- bin/memory/write.py bin/memory_core.py` — no match; the archive is written at `memory_maintenance.py:93` and read by restore and the GDPR paths.
- `git grep -n -i -E 'trust_state|review_status|quarantin' -- bin/memory/search.py bin/memory/backends/dialect.py` — no match; the same pattern matches chat-log and file-ingestion modules under `bin/`.
- `git grep -l -i -E 'arxiv|bibtex|@article|@misc|doi\.org'` — `docs/COMPARISON.md`, the comparison tables, a changelog and a design note citing other systems; no `CITATION.cff`.
- `git ls-files | grep -i -E 'longmem|lme'` — only `benchmarks/longmemeval/LME-S_Benchmarking_Report.md`; no harness or result file.

## History

**2026-12-16** — [`21688e83beb09e29931dee4f1b5c91371087fe91`](https://github.com/skynetcmd/m3-memory/commit/21688e83beb09e29931dee4f1b5c91371087fe91) — 848 commits on, the head of `main` dated 6 November 2026. Marks unchanged at four. Three published criticisms were fixed upstream and are removed: the short-circuit and fallback take the shared row filter (10 October 2026), `as_of` admits superseded rows (14 October), and auto-supersession needs a user or agent. One claim was wrong at the earlier pin: MCP writes passed `variant=""`, so their contradiction scan matched nothing until 9 October. New: Reflector retirement, soft-only deletion, a recall menu, a read log and a gated default tool surface (sections 2, 7, 8). Screened before reading: 8 auto-run surfaces (`hooks/claude.json` replaces `hooks/hooks.json`), 3 build-time execution points, none inside the cooldown, 4 unpinned surfaces; agent-instruction files read as data.

**2026-09-26** — [`651ae92a2940d4e59b68dba459c433c584853fcc`](https://github.com/skynetcmd/m3-memory/commit/651ae92a2940d4e59b68dba459c433c584853fcc) — first reading, at the head of `main`, a commit dated 22 September 2026. Four marks: `bitemporal`, `scope_enforced`, `audit_log`, `negative_eval`. Screened before reading: 7 auto-run surfaces (`.claude-plugin/`, `.claude/settings.json` holding only a permission allowlist, a Git LFS rule in `.gitattributes` matching no file, `.githooks/`, `hooks/` and `hooks/hooks.json`, `server.json`), 3 build-time execution points, 7 dependency files inside the cooldown — every file in a depth-1 clone dates to the tip — and 6 unpinned surfaces; `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` recorded as data. Read with `grep` and `sed`; nothing installed, built or run.
