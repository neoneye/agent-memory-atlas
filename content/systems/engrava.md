---
title: "Engrava"
eyebrow: "A valid-time filter inside every recall arm, applied only when the caller passes it"
description: "An in-process Python memory library over one SQLite file: thoughts and typed edges, FTS5 and vector hybrid recall, deterministic consolidation, valid-time predicates."
root: ../..
page_kind: system
source_name: "sovantica/engrava"
source_url: https://github.com/sovantica/engrava
archive_name: "sovantica--engrava"
revision: 02358e76275eece9dbfeb31f57c975592d9c65d3
revision_url: https://github.com/sovantica/engrava/commit/02358e76275eece9dbfeb31f57c975592d9c65d3
analyzed_at: 2026-12-18
licence: "MIT in LICENSE and pyproject.toml; the LongMemEval dataset is downloaded at run time and not bundled"
size: "71,082 lines of Python in 118 files under src/, 17,236 of them in infrastructure/sqlite/engrava_core.py and 3,144 in core/retrieval.py; 264,914 lines of tests in 515 files; 21,278 lines of docs"
activity: "624 commits from 1 June to 4 December 2026, the first an initial public release: 598 by one author under three name spellings, 17 by Dependabot and 9 by a semantic-release bot; ten tags from v0.2.0 to v0.8.0, which is the pin"
tests: "8,845 test functions in 452 files; ci.yml runs pytest with a 90% coverage floor on Python 3.11 to 3.14, a second run at the declared dependency floors and an upgrade suite from the last release; none run for this reading"
capabilities: "bitemporal, audit_log, negative_eval"
capability_evidence:
  bitemporal: "thought and edge rows — caller-stated valid time beside the store's record clock | src/engrava/infrastructure/sqlite/schema_core.sql:77-81, :137-138, src/engrava/domain/models/thought.py:252-286, src/engrava/infrastructure/sqlite/core/lifecycle.py:651-695, src/engrava/infrastructure/sqlite/engrava_core.py:10675-10699, src/engrava/domain/models/filters.py:778-808, src/engrava/infrastructure/sqlite/core/retrieval.py:451-456, src/engrava/mindql/executor.py:1186-1246, src/engrava/extensions/dreaming.py:1920-1936 | `created_at` and `updated_at` are stamped by the store when the caller omits them, while `valid_from` and `valid_until` default to NULL and are set by the caller's record, `update_thought`, `invalidate_thought` and `invalidate_edge`, `supersede_thought`, a MindQL CREATE, UPDATE or INVALIDATE, and Dreaming's union of member intervals; MindQL's four predicates compile to SQL on both tables, and `recall`, `search_hybrid`, `list_thoughts` and `count_thoughts` apply an optional `ValidTime` in SQL ahead of each limit; a call that passes no `valid_time` does not filter on the interval | tests/test_mindql.py:911-990, tests/test_invalidate.py:93-109, tests/search_contract/test_valid_time_prerank.py:122-219"
  audit_log: "store — the journal_entry hash chain | src/engrava/infrastructure/sqlite/schema_core.sql:336-345, src/engrava/infrastructure/sqlite/journal_writer.py:424-580, src/engrava/infrastructure/sqlite/engrava_core.py:7342-7351, :10327, :11359-11363, :13643, :16008, src/engrava/infrastructure/sqlite/core/lifecycle.py:500, :556, :640, :1202, :1319, src/engrava/cli/main.py:4337-4358 | with `journal_enabled` set, every thought and edge insert, update and delete appends a row with the mutation type, target id, before and after JSON, a gapless sequence number and a SHA-256 over every column but the hash itself, inside the savepoint that makes the change; the dedup bump, TTL expiry, the hygiene archive and GC, restore, the retirement of a REFLECTION a delete fed, action status changes and the CLI `gc` also append; nothing in src updates a row, and the one delete is `restore --clear`; off by default and per handle | tests/test_journal_verification.py:178-264, tests/test_create_delete_journal_append_atomicity.py"
  negative_eval: "hybrid retrieval — archived, expired, out-of-filter and out-of-interval rows that must not be returned | tests/search_contract/test_archived_retrieval_exclusion.py:215-356, tests/test_scoped_retrieval.py:150-222, tests/search_contract/test_valid_time_prerank.py:122-219, tests/test_mindql.py:911-990 | `test_archived_source_does_not_leak_via_expansion` requires the seed REFLECTION in the default result and its archived source absent, then present under `include_archived`, and a companion test monkeypatches the expansion gate and requires the leak; the scoped-retrieval tests require exactly the in-filter row from two rows matching the same text or vector; the valid-time tests make the excluded rows the strongest matches, require the unfiltered control to return only those, and require exactly the eligible ids under the predicate on the keyword arm, the vector arm, the fused search, the query-less window and `recall`; the MindQL temporal tests require exact id sets that leave out a future row and a bounded row | the same files"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A thought: essence, content, type (task, observation, belief, reflection, draft, note), priority, lifecycle status, source and source type, confidence, confirmation and access counts, metadata JSON with an optional scope string, optional provenance JSON, expiry, pin, and a valid-time interval; typed weighted edges with their own interval; actions with status and verification status"
  storage: "One SQLite file in WAL mode: thought, edge, embedding, action and journal_entry tables, an external-content FTS5 index kept by triggers, and an optional sqlite-vec vec0 table; EngravaManager keeps one file per service name"
  retrieval: "search_hybrid and its recall shorthand fuse min-max BM25 from FTS5, cosine from a NumPy scan or sqlite-vec, cycle or wall-clock recency, priority and an off-by-default 1-hop graph signal, then expand top REFLECTIONs to their CONSOLIDATED_FROM sources; archived, expired and retired-reflection rows are left out on every arm, and ended edges feed neither the graph signal nor expansion; metadata, type, status, priority and visibility filters and an optional valid-time predicate apply inside each arm ahead of its limit; a call with no valid-time predicate ranks a closed thought like an open one"
  write: "The caller writes: remember stores a string as an ACTIVE OBSERVATION at P2, create_thought takes a full record, bulk_store and upsert_by_hash batch or update, supersede_thought closes one thought and opens its successor at one instant; MindQL CREATE, UPDATE, DELETE and INVALIDATE dispatch to the same public methods; optional content-hash dedup inside one scope bumps a confirmation count; auto-embedding runs after the insert when a provider is configured; no model call in the core write path"
  update_delete: "update_thought and update_edge overwrite in place under a row revision and an optional caller-held revision token; invalidate closes the valid-time interval; supersede adds a SUPERSEDES edge; archive and restore flip lifecycle status; delete_thought removes the row with its edges, embeddings and actions and archives the REFLECTIONs it fed; gc deletes archived rows; no record keyed on a deleted value"
  scoping: "One SQLite file per service through EngravaManager, which the docs name as the tenant boundary; a scope string in metadata is grammar-checked on write and partitions dedup, derived records and Dreaming; a read selects a scope only by passing a metadata filter, and a search without one ranks across every scope; the visibility filters are documented as query refinements, not access control; provenance session and actor ids are stored and indexed and gate nothing"
  integration: "Async Python library with a protocol API, open_store and open_read_only context managers, a read-only store wrapper, a click CLI (remember, recall, link, query, info, verify, snapshot, restore, gc, migrate, export) and MindQL with reads and ten mutations; the MCP server is a separate package and repository"
  background: "None scheduled by the library; the caller runs consolidate, which works one scope partition at a time, promotes by score, builds REFLECTIONs from embedding clusters and archives orphaned ones, and run_hygiene, which archives cold rows and optionally deletes them after cycle and wall-clock windows; TTL cleanup every N writes when configured"
  trust: "No epistemic status: lifecycle CREATED, ACTIVE, DONE, ARCHIVED gates retrieval for archiving only; confidence, confirmation count and source type are stored and do not filter; CONTESTED_BY is a caller-created edge that ranking treats like any other eligible edge; SUPERSEDES records lineage and is left out of the graph signal"
  strengths: "Valid time separate from record time, with NULL as an open bound, four MindQL predicates and three on recall and listing, compiled into every candidate arm ahead of its limit; fixtures that make the excluded rows the strongest matches; every write, its read-back and its journal entry in one savepoint; a journal hash over every column; docs that state what each mechanism does not guarantee"
  risks: "the valid-time filter on recall is opt-in with no current-instant default, so a call without it ranks an invalidated or superseded thought as before, and the CLI recall cannot pass it; the journal is off by default and per handle, so a handle without the flag mutates unrecorded; dedup matches an archived or closed row and leaves it as it is; scope is a metadata convention a reader may omit"
---

## 1. Executive Summary

Engrava calls itself *"The memory database for AI agents"* (`README.md:3`): an
MIT, async, in-process Python library that keeps agent memory as typed
**thoughts** and weighted **edges** in one SQLite file. A hybrid of FTS5, vector
cosine, recency, priority and graph signals searches it, a deterministic
Dreaming pass consolidates it, and an opt-in Memory Hygiene pass prunes it.

What is notable is the second clock. `valid_from` and `valid_until` sit beside
the store's `created_at`, NULL means an open bound, and `invalidate_thought`
closes the interval without deleting the row. MindQL queries the interval with
four predicates. `recall` and `search_hybrid` take a `ValidTime` predicate that
is compiled into the SQL of every candidate arm ahead of that arm's limit, so a
filtered search fills its top results from rows that pass.

What is weak is that the filter is opt-in and has no default. A call that
passes no `valid_time` ranks an invalidated or superseded thought exactly like
an open one, `ValidTime` has no current-instant form, and the CLI's `recall`
has no option for it. An agent loop stops citing a retired fact only if the
host passes `ValidTime.at(<the current instant>)` on every read.

Nothing is extracted. The application decides what to store and when: `remember`
writes a string as an ACTIVE `OBSERVATION`, `create_thought` writes a full
record, and the store's only judgement on the way in is an optional
content-hash dedup that bumps a confirmation count. No model is called in the
core write path. An embedding provider is called after the insert when one is
configured.

Consolidation and forgetting are also the caller's to run. `consolidate`
promotes high-scoring thoughts to priority `P1` and builds REFLECTION thoughts
from embedding clusters with keyphrase text and a centroid vector.
`run_hygiene` archives cold rows reversibly and, if `auto_gc_enabled`, deletes
them after a cycle window and a 30-day wall-clock window. The project's own
benchmark page reports Dreaming lowering recall@5 on its frozen synthetic set
from 0.800 to 0.700 and says it is not an accuracy-lift claim
(`docs/benchmarks.md:126`, `:145-146`).

An optional SHA-256 hash chain journals thought and edge mutations with full
before and after images, in the same savepoint as each change. It is off by
default and enabled per connection handle, not per database.

**Licence.** MIT in `LICENSE`, agreeing with `license = "MIT"` and
`license-files` in `pyproject.toml:10-11`; `CONTRIBUTING.md:224-227` asks for
contributions under the same licence and nothing more. The code calls itself
the free tier: the schema header reads *"free-tier boundary"*
(`src/engrava/infrastructure/sqlite/schema_core.sql:1`), and the filter module
sends shared-corpus access control to *"the commercial RBAC tier"*
(`src/engrava/domain/models/filters.py:13`), which is not in this tree and has
no licence here. The LongMemEval runner downloads its dataset at run time and
bundles no upstream content.

Three marks are earned: `bitemporal` on thoughts and edges, `audit_log` on the
journal and `negative_eval` on hybrid retrieval. Section 9 gives the reason
for each of the four withheld.

## 2. Mental Model

A memory is a **thought row the caller wrote**, believed from the moment it is
stored. There is no candidate state and no verification step. The store keeps
three clocks and says so in a table (`docs/bitemporal.md:17-21`):

- **Record time**, `created_at` and `updated_at`, stamped by the store when the
  caller omits them (`src/engrava/infrastructure/sqlite/engrava_core.py:7319-7325`).
  The caller may set both on insert.
- **Valid time**, `valid_from` and `valid_until`, NULL by default, set only by
  the caller or derived by Dreaming (`src/engrava/domain/models/thought.py:252-286`).
- **The cycle**, `created_cycle` and `updated_cycle`, an integer the caller
  advances per agent turn, which drives recency and Dreaming.

A thought stops being served in one of four ways, and they are different
mechanisms on different read paths:

- **Archived.** `lifecycle_status = ARCHIVED`, set by a hygiene pass, a TTL
  sweep in `archive` mode or the caller. Every hybrid arm leaves it out unless
  `include_archived` is passed, and `restore_thought` brings it back.
- **Expired.** `expires_at` in the past. Every hybrid arm leaves it out; the
  cleanup sweep archives or deletes it.
- **Invalidated or superseded.** `valid_until` set. MindQL's `valid_now` leaves
  it out. Hybrid recall leaves it out only when the call carries a `ValidTime`
  that excludes the interval.
- **Deleted.** The row is gone, with its edges, embeddings and actions.

Lifecycle has a state machine, `CREATED -> ACTIVE -> DONE -> ARCHIVED` and
`ARCHIVED -> ACTIVE` (`src/engrava/domain/enums.py:107-126`). It answers "is
this in the working set", not "is this true". Nothing marks a thought as
doubted or rejected. A contradiction is a `CONTESTED_BY` edge the caller
creates, which the graph signal treats like any other eligible edge
(`docs/evidence-and-conflicts.md:93-98`).

```mermaid
%% caption: three writers fill one thought row, valid time comes from the caller or from Dreaming's union of member intervals, invalidate and supersede close the interval in place, MindQL reads it through four predicates, and hybrid recall compiles a ValidTime into every candidate arm only when the call passes one, so the default call ranks a closed thought as before
flowchart TD
    subgraph W["Writers in the caller's process"]
        direction TB
        R["remember(text)<br/>ACTIVE OBSERVATION,<br/>no valid time"]
        C["create_thought(record),<br/>MindQL CREATE<br/>caller may set valid_from,<br/>valid_until"]
        D["Dreaming REFLECTION<br/>union of the members'<br/>intervals"]
        R ~~~ C ~~~ D
    end
    W --> T[("thought row<br/>created_at, updated_at,<br/>valid_from, valid_until,<br/>lifecycle_status,<br/>expires_at")]
    W -.->|"journal_enabled only"| J[("journal_entry<br/>SHA-256 chain,<br/>before and after JSON")]
    I["invalidate_thought(id, t)<br/>supersede_thought(old, new)<br/>MindQL INVALIDATE<br/>set valid_until in place"] --> T
    H["run_hygiene, TTL sweep<br/>ACTIVE to ARCHIVED"] --> T
    T --> Q["MindQL FIND ... WHERE<br/>valid_now, valid_at,<br/>valid_within,<br/>valid_between"]
    Q --> V["Answers by world time:<br/>what held at an instant"]
    T --> S["recall, search_hybrid<br/>one compiled WHERE fragment<br/>for every arm"]
    S --> F["Always left out:<br/>ARCHIVED, expired,<br/>retired REFLECTIONs,<br/>ended edges"]
    F --> G{"valid_time<br/>passed?"}
    G -- "ValidTime.at,<br/>within, between" --> P["Predicate in each arm's SQL<br/>ahead of its limit:<br/>FTS5, NumPy cosine,<br/>query-less window,<br/>graph neighbours, expansion"]
    G -- "None: the default,<br/>and the CLI recall" --> X["valid_until unread:<br/>a closed or superseded<br/>thought ranks as before"]
```

## 3. Architecture

A library, not a service. `SqliteEngravaCore` wraps an `aiosqlite` connection
the caller opens, or opens and owns one through `from_config` and a YAML file
(`src/engrava/infrastructure/sqlite/engrava_core.py:2907`) or through
`open_store` and `open_read_only` on a path
(`src/engrava/infrastructure/opener.py:72`, `:214`). The schema is created and
migrated in place on first connection, at `user_version = 22`
(`src/engrava/infrastructure/sqlite/schema_core.sql:525`). An upgrade suite in
CI installs the last released wheel, populates a database and upgrades it.

One file holds everything: `thought`, `edge`, `embedding`, `action`,
`journal_entry`, `_metadata`, an external-content FTS5 table synchronised by
three triggers (`src/engrava/infrastructure/sqlite/schema_core.sql:206-232`), and with `engrava[vec]` a
sqlite-vec `vec0` table. Without the extra, the vector arm is a NumPy scan over
every stored embedding that passes the SQL filter
(`src/engrava/infrastructure/sqlite/core/retrieval.py:875-1018`).
`EngravaManager` keeps one file per service name under a data directory
(`src/engrava/infrastructure/service_manager.py:90`, `:253`).

The store class is a facade over collaborators. Retrieval lives in
`core/retrieval.py`, lifecycle, hygiene and invalidation in `core/lifecycle.py`,
and schema migration in `core/migrator.py`, all under
`src/engrava/infrastructure/sqlite/`. The public methods on
`SqliteEngravaCore` validate arguments and delegate.

Embedding providers are pluggable: sentence-transformers locally, any
OpenAI-compatible endpoint, Ollama, the Hugging Face Inference API, or a
callback. None is configured by default, and `auto_embed` defaults to false
(`src/engrava/infrastructure/sqlite/engrava_core.py:1873`), so the two-line quick start runs on FTS5, recency
and priority alone.

Writes serialise on an in-process lock and SQLite's single writer. Most
mutations run as one savepoint holding the write, a read-back of the stored row
and the journal entry, so a failed journal append unwinds the write
(`src/engrava/infrastructure/sqlite/engrava_core.py:7342-7351` for the insert). Rows carry a `revision` column
that every guarded update checks and increments in one statement
(`src/engrava/infrastructure/sqlite/schema_core.sql:119-125`), and a caller may hold a revision token and make an
update, invalidate or delete conditional on it.

### Deployment and ergonomics

`pip install engrava` needs nothing running and no API key. It stores, searches
by keyword, builds the graph and runs MindQL. `engrava[embeddings-local]` pulls
`torch` and a model on first use, which the README warns can mean gigabytes of
CUDA libraries on Linux. The store is a SQLite file, readable with any SQLite
client, and `engrava snapshot` and `engrava export` write JSONL and JSON. The
CLI installs as `engrava`. The MCP server, `engrava-mcp`, is a separate
package in a separate repository (`README.md:128-140`) and was not read.

## 4. Essential Implementation Paths

- **Schema.** `thought`
  `src/engrava/infrastructure/sqlite/schema_core.sql:54-126`, `edge`
  `:128-152`, `embedding` `:161`, `action` `:172`, FTS5 and triggers
  `:206-232`, `journal_entry` `:336-345`, valid-time indexes `:407-415`.
- **Models.** `valid_from` and `valid_until`
  `src/engrava/domain/models/thought.py:252-253`, interval validator
  `:275-286`; `src/engrava/domain/models/edge.py`;
  `src/engrava/domain/models/_temporal.py` (canonical UTC form and ordering);
  `ValidTime` `src/engrava/domain/models/filters.py:644-808`;
  `src/engrava/domain/scope.py`; lifecycle
  `src/engrava/domain/enums.py:107-126`, edge types `:157-173`, visibility
  `:271-289`.
- **Write.** `SqliteEngravaCore`: `create_thought`
  `src/engrava/infrastructure/sqlite/engrava_core.py:7074`, the dedup probe
  `:6104-6168` and its hit branch `:7060-7065`, `_finish_create_thought` with
  auto-embedding and `on_store` `:7467`, `get_or_create` `:7536`,
  `upsert_by_hash` `:7719`, `bulk_store` `:8079`, `remember` `:9488-9558`.
- **Update and delete.** `update_thought`
  `src/engrava/infrastructure/sqlite/engrava_core.py:10107`, `restore_thought`
  `:10361`, `invalidate_thought` `:10449`, `supersede_thought` `:10517` with its
  three writes at `:10675-10699`, `delete_thought` `:11141`, `create_edge`
  `:11386`, `update_edge` `:11489`, `invalidate_edge` `:11900`, `delete_edge`
  `:12235`, `cleanup_expired` `:9725`. The invalidate bodies are in
  `src/engrava/infrastructure/sqlite/core/lifecycle.py:651-695`.
- **Retrieval, facade.** `recall`
  `src/engrava/infrastructure/sqlite/engrava_core.py:9560`, `list_thoughts`
  `:10777`, `count_thoughts` `:10973`, `search_similar` `:14207`, `search_fts`
  `:14333`, `execute_mindql` `:14430`, `search_hybrid` `:14687`,
  `search_reflections_only` `:15034`, access buffering `:15194`.
- **Retrieval, bodies.** `_fts_search_sql`
  `src/engrava/infrastructure/sqlite/core/retrieval.py:199-279`,
  `_compile_scoped_search_predicate` `:377-469`, `_search_similar_numpy`
  `:875-1018`, `search_fts` `:1024`, `_fetch_candidate_adjacency` `:1451`,
  `_load_graph_signal` `:1600`, `_expand_via_consolidated_from` `:1759`,
  `_fallback_hybrid_results` `:1989`, `search_hybrid` `:2435`.
- **MindQL.** `src/engrava/mindql/parser.py`, the temporal clause at
  `src/engrava/mindql/executor.py:1186-1246`, and
  `src/engrava/mindql/mutation.py`; the store dispatches an `INVALIDATE` at
  `src/engrava/infrastructure/sqlite/engrava_core.py:14637-14650`.
- **Background, caller-run.** `run_hygiene`
  `src/engrava/infrastructure/sqlite/core/lifecycle.py:697`,
  `_hygiene_archive` `:1050`, `_hygiene_gc` `:1213`; `consolidate`
  `src/engrava/infrastructure/sqlite/engrava_core.py:15666`;
  `run_consolidation` `src/engrava/extensions/dreaming.py:286`,
  `_discover_partitions` `:479`, `_sweep_orphan_reflections` `:652`,
  `_create_reflections` `:1453`, the reflection interval `:1920-1936`;
  `src/engrava/extensions/dreaming_reflection_extent.py:49`.
- **Journal.** `compute_hash`
  `src/engrava/infrastructure/sqlite/journal_writer.py:370`,
  `compute_entry_hash` `:424`, `append` `:497`, `verify_integrity` `:601`,
  `get_entries` `:774`; `verify_journal` at
  `src/engrava/infrastructure/sqlite/engrava_core.py:2258`.
- **CLI.** `query` `src/engrava/cli/main.py:1234`, `gc` `:4674`, the gc journal
  entries `:4337-4358`, the restore clear `:3659`; `remember`
  `src/engrava/cli/memory_commands.py:986`, `recall` `:1093`, `link` `:1227`.
- **Tests.** `tests/search_contract/` (ranking goldens, archived exclusion,
  valid-time pre-rank, conjunction and expansion), `tests/test_scoped_retrieval.py`,
  `tests/test_valid_time_listing.py`, `tests/test_mindql.py`,
  `tests/test_invalidate.py`, `tests/test_supersession_graph.py`,
  `tests/test_graph_boost_edge_rules.py`, `tests/test_journal_verification.py`.

## 5. Memory Data Model

The `thought` row carries content and its classification (`thought_type`,
`essence`, `content`, `priority`, `lifecycle_status`). It records where it
came from: `source`, a `source_type` of `EXPERIENCE`, `SEEDED_LLM`, `DISTILLED_LLM` or
`DREAMING`, `confidence`, and an opt-in `provenance` JSON of session, actor,
retrieval query and context ids. It also carries its use (`access_count`,
`last_accessed_at`, `confirmation_count`), its lifetime (`expires_at`,
`pinned`, `archived_at_cycle`, `archived_at`), the valid-time pair, a
`revision` counter and a free `metadata_json` (`src/engrava/infrastructure/sqlite/schema_core.sql:54-126`).

`content_hash` is the SHA-256 of `content`, indexed for dedup. An edge carries
a type, a weight, a `decay_multiplier`, its own valid-time pair and metadata,
and is unique on `(from, to, type)`. `SUPERSEDES` is one of the edge types and
records that one thought replaced another (`src/engrava/domain/enums.py:157-173`). Actions
are a side table of things the agent did, with `status` and
`verification_status`. An action's terminal outcome feeds
`thought.action_outcome_score`, which the hygiene pass reads as a keep signal.

**Two different things are called visibility.** The `visibility` column holds
`private`, `selective` or `public` for an inner and outer speech boundary.
`list_thoughts` filters on it, and `recall` and `search_hybrid` filter on it
through `thought_visibility` and `exclude_thought_visibility`
(`src/engrava/infrastructure/sqlite/core/retrieval.py:445-450`). The `VisibilityQueryFilter` the same two calls
accept as `visibility` reads `$.visibility` and `$.owner` out of
`metadata_json` instead (`src/engrava/domain/models/filters.py:440-455`).

**Scope is a string at `metadata["scope"]`.** It must match
`^[a-z0-9][a-z0-9_.:-]{0,63}$`, and an absent key or JSON `null` is the default
scope. The module calls the convention *"a soft tag"*: the store checks the
grammar on write, keeps dedup and derived records inside one scope, and lets a
caller select a scope with an ordinary metadata filter
(`src/engrava/domain/scope.py:1-8`). The provenance model says `actor_id`
is not a tenant boundary (`src/engrava/domain/models/provenance.py:72-74`).

Valid time is stored in one canonical UTC ISO-8601 form so that TEXT
comparison orders instants. An inverted interval is refused on construction,
on update, on invalidate, and on read
(`src/engrava/domain/models/_temporal.py:14-48`, `:164-205`). The migration
that added the columns seeded `valid_from = created_at` for rows that existed
at that schema version
(`src/engrava/infrastructure/sqlite/core/migrator.py:1349`); rows written
after it start open.

## 6. Retrieval Mechanics

`search_hybrid` runs the FTS5 arm and the vector arm independently, each with
its own top 50, min-max normalises BM25, and adds recency, priority and an
optional graph signal (`src/engrava/infrastructure/sqlite/engrava_core.py:14687-14716`). Default weights are FTS
0.30, vector 0.55, recency 0.10, priority 0.05 and graph 0.00
(`src/engrava/config.py:1295-1299`). Weights of signals that cannot run for a
query, such as the vector arm with no provider, are redistributed. `recall` is
the same call with fewer parameters (`src/engrava/infrastructure/sqlite/core/retrieval.py:618-695`).

A bare query is matched with OR semantics, so a question matches any document
sharing a content word (`src/engrava/infrastructure/sqlite/engrava_core.py:14344-14345`). Recency uses either
the cycle or a wall-clock reference, never both. After fusion,
`graph_expansion_enabled`, on by default (`src/engrava/config.py:1309`), pulls the
`CONSOLIDATED_FROM` sources of top-ranked REFLECTIONs into the result with a
propagated score. The graph signal, when weighted, reads eligible edges in
both directions and boosts only thoughts that are in the pool
(`src/engrava/infrastructure/sqlite/core/retrieval.py:1600-1656`).

Every arm applies the same exclusions: not expired, not ARCHIVED unless
asked, and no REFLECTION outside ACTIVE. The FTS arm and the NumPy vector scan
apply them in SQL ahead of their limit (`src/engrava/infrastructure/sqlite/core/retrieval.py:262-279`,
`:915-940`). The sqlite-vec arm over-fetches by a factor of four, capped at
500, and keeps only rows that resolve to a live thought (`:747-769`). Any
filter sends the vector arm to the NumPy scan, because the sqlite-vec branch
is taken only when no filter clause exists (`:747`).

### The valid-time predicate

`search_hybrid` compiles its optional filters once into a single SQL fragment
and hands the same fragment to every stage that can add a row. `valid_time`,
`thought_type`, `lifecycle_status`, `priority` and the two visibility-column
arguments become column terms, AND-ed with the metadata predicate
(`src/engrava/infrastructure/sqlite/core/retrieval.py:377-469`, `:2567-2590`). `ValidTime.compile` emits the
three shapes MindQL uses, with NULL as an open bound for `at` and `within` and
real bounds required for `between`
(`src/engrava/domain/models/filters.py:778-808`).

The fragment is inside the statement or loop that selects candidates in each
of five places:

- **Keyword arm.** The filter sits in the `WHERE` of the FTS statement ahead of
  `ORDER BY` and `LIMIT`, and the retry after a syntax error reuses it
  (`src/engrava/infrastructure/sqlite/core/retrieval.py:262-279`, `:1073-1078`, `:1148-1157`).
- **Vector arm.** The filter is in the `SELECT` that loads vectors, so cosine
  and the top-k cut see only rows that pass (`:915-940`, `:1018`).
- **Query-less window.** An empty query lists by recency with the filter in
  the `WHERE` ahead of the `LIMIT` (`:2040-2043`, `:2067-2069`).
- **Graph neighbours.** A neighbour must pass the filter inside the adjacency
  query, so an excluded row takes no neighbour slot (`:1451-1598`).
- **Expansion.** Sources reached through `CONSOLIDATED_FROM` are filtered
  ahead of the per-reflection cap (`:1873-1881`, `:1975-1984`).

The stages after fusion (the reflection boost, collapse and the top-k cap)
reorder and trim the fused set and add nothing to it. I found no stage that
re-admits a row the fragment excluded.

`list_thoughts` and `count_thoughts` take the same predicate in their `WHERE`
ahead of `LIMIT` and `OFFSET` (`src/engrava/infrastructure/sqlite/engrava_core.py:10944-10947`, `:10963-10966`,
`:11066-11069`).

### What a default call returns

`valid_time` defaults to `None`, and `None` adds no term. A thought whose
`valid_until` lies in the past is ranked by `recall` and `search_hybrid`
exactly as an open one, and `list_thoughts` returns it. `ValidTime` has
`at`, `within` and `between` and no counterpart of `valid_now`; the docs tell
the caller to pass `ValidTime.at(<the current instant>)`
(`docs/bitemporal.md:162`, `:169-170`). Nothing in `src`, the examples or the
scripts constructs a `ValidTime` or passes one (recorded search).

Several read surfaces cannot express the predicate at all:

- The public `search_fts` and `search_similar` take no `valid_time`
  (`src/engrava/infrastructure/sqlite/engrava_core.py:14207-14218`, `:14333-14341`).
- `search_reflections_only` takes neither a filter nor a predicate
  (`src/engrava/infrastructure/sqlite/engrava_core.py:15034-15041`).
- `get_thought` and `get_thoughts` read by id (`src/engrava/infrastructure/sqlite/engrava_core.py:9848`, `:9873`).
- The CLI's `recall` calls `store.recall(query, top_k=top_k,
  filters=metadata_filter)` and has no valid-time option
  (`src/engrava/cli/memory_commands.py:1176`).

Edges are treated differently. The graph signal and the expansion leave out an
edge whose `valid_until` is at or before the search instant on every call,
with no argument, reading the host clock once per search
(`src/engrava/infrastructure/sqlite/core/retrieval.py:1558`, `:1566`, `:1856`, `:2879`). They read an edge's
`valid_until` and not its `valid_from`. `SUPERSEDES` edges are left out of the
graph signal as well.

Reads write. `get_thought` and every hybrid search buffer an access for each
returned id, flushed to `access_count` and `last_accessed_at` on close or by
`flush_access_buffer` (`src/engrava/infrastructure/sqlite/engrava_core.py:9870`, `:15290`,
`src/engrava/infrastructure/sqlite/core/retrieval.py:2937`). The hygiene pass and Dreaming read those counts as
the frequency signal, and `consolidate` suppresses tracking for its own reads.

No context assembly ships. The library returns `(thought_id, score)` pairs and
the caller fetches, formats and budgets the text (`examples/agent_loop.py:112`).

## 7. Write Mechanics

The caller writes; nothing listens to a conversation. `remember(text)` builds
an `OBSERVATION` with `essence = text[:200]`, priority `P2`, status ACTIVE and
source `agent`, and calls `create_thought` (`src/engrava/infrastructure/sqlite/engrava_core.py:9488-9558`). It
accepts type, priority, status, source, metadata and a dedup flag, not valid
time. To set valid time the caller builds a `ThoughtRecord`, or runs a MindQL
`CREATE`, which accepts any field of the record model
(`src/engrava/mindql/mutation.py:409-414`).

With `deduplicate=True` a write whose content hash matches an existing row in
the same scope bumps that row's `confirmation_count` and returns it. The probe
is `SELECT ... FROM thought WHERE content_hash = ? AND <scope>`, with no
lifecycle or valid-time predicate (`src/engrava/infrastructure/sqlite/engrava_core.py:6160`), and the hit branch
updates that one column (`:6437-6440`, `:7060-7065`). Remembering a fact that
hygiene archived returns the archived row, left ARCHIVED and out of default
recall. Remembering a fact that was invalidated returns the closed row.
`upsert_by_hash` instead overwrites the matched row's mutable fields,
lifecycle included (`:7719`).

Updates overwrite in place. `update_thought` changes any mutable field under
the revision guard and refuses the engine-owned counters
(`src/engrava/infrastructure/sqlite/engrava_core.py:886-888`). `invalidate_thought` is
`update_thought(valid_until=...)` after an ordering check
(`src/engrava/infrastructure/sqlite/core/lifecycle.py:651-671`). The previous value survives only in the
journal if one is enabled.

`supersede_thought(old_id, new_record, at=...)` makes three writes in one
transaction: it sets the predecessor's `valid_until` to the instant, stores the
successor with `valid_from` at the same instant, and creates a `SUPERSEDES`
edge from successor to predecessor (`src/engrava/infrastructure/sqlite/engrava_core.py:10675-10699`). An omitted
`at` is the current instant. The predecessor stays ACTIVE and stays in default
search results; a committed test asserts all three ids are returned with
unchanged scores after a supersession (`tests/test_supersession_graph.py:107-117`).

`delete_thought` removes the row, purges its vector, and deletes its edges,
embeddings and actions. In the same unit it archives every ACTIVE REFLECTION
the thought fed, unless that REFLECTION is pinned or of a protected priority;
the REFLECTION's content, excerpts and vector stay
(`src/engrava/infrastructure/sqlite/engrava_core.py:13552-13572`).

MindQL has ten mutations: `CREATE`, `UPDATE`, `DELETE` and `INVALIDATE` for
thoughts and edges, and `CREATE` and `UPDATE` for actions
(`src/engrava/mindql/mutation.py:63-65`). Each dispatches to the public store
method, so `engrava query "INVALIDATE THOUGHT '<id>' AT '<iso-8601>'"` closes
an interval from a shell (`src/engrava/cli/main.py:1234-1239`,
`src/engrava/infrastructure/sqlite/engrava_core.py:14637-14650`). `supersede_thought` has no MindQL or CLI form
(`docs/api-reference.md:201`).

The **Dreaming** pass works one scope partition at a time
(`src/engrava/extensions/dreaming.py:349-396`, `:479-518`). Within a partition
it scores ACTIVE thoughts with a library of signals and promotes those above a
threshold to `P1`, under a cap on the `P1` fraction. It can link each promoted
thought to similar ones, clusters embeddings into REFLECTIONs whose content is
built from keyphrases and whose vector is the centroid, and archives any
REFLECTION whose sources have all left ACTIVE (`:652-667`). A REFLECTION's
interval is the union of its members': open on a side if any member is open
there (`:1920-1936`, `src/engrava/extensions/dreaming_reflection_extent.py:49`).

The **Hygiene** pass is off by default (`src/engrava/config.py:956`). It scores eligible
thoughts with the same signals under hygiene weights, multiplies by the
`decay_function` hook, and archives up to `max_evictions_per_run` below an
eviction threshold of 0.20. It never archives a pinned thought or one at a
protected priority, `P1` by default (`src/engrava/infrastructure/sqlite/core/lifecycle.py:207`, `src/engrava/config.py:958`). With
`auto_gc_enabled` it deletes hygiene-archived rows once 10 cycles and
2,592,000 seconds have passed (`src/engrava/config.py:956-968`,
`src/engrava/infrastructure/sqlite/core/lifecycle.py:697-712`).

### Operational cost

- **The write blocks on the caller's await, briefly.** An insert is one
  SQLite transaction. With `auto_embed` the embedding call runs after the
  insert and before `create_thought` returns (`src/engrava/infrastructure/sqlite/engrava_core.py:7508-7517`),
  so a remote provider's latency lands on every write. The row is
  keyword-searchable as soon as the insert commits.
- **No lag otherwise.** There is no queue and no extraction.
- **A filtered vector search is exhaustive.** Any filter, `valid_time`
  included, bypasses the sqlite-vec index and scans every stored embedding
  that passes the SQL filter (`src/engrava/infrastructure/sqlite/core/retrieval.py:747`, `:875-1018`).
- **Dreaming and hygiene read the pool, not the corpus.** Dreaming lists up to
  `candidates_limit` ACTIVE thoughts per partition (`src/engrava/config.py:633`). Both run
  only when the caller calls them, or every `schedule_every_n_cycles` cycles
  (default 100, `src/engrava/config.py:627`) through the helper. No model is called by
  the default signals.
- **The read is bounded by `top_k`.** Nothing is injected anywhere: the caller
  chooses what to put in a prompt and where.

## 8. Agent Integration

The library exposes a protocol API split into read and write halves
(`src/engrava/domain/protocols/engrava_read.py`,
`src/engrava/domain/protocols/engrava_core.py`), a
`ReadOnlyEngrava` wrapper that refuses every write and every MindQL mutation
(`src/engrava/infrastructure/read_only_store.py:340`, `:295`). It also has hooks
for `on_store`, `on_retrieve` and `decay_function`, and an extension manifest
for MindQL commands and extension migrations. The agent has no memory agency of
its own in this tree. The application decides every write and every read, and
`examples/agent_loop.py` shows the intended loop: create an observation,
`search_hybrid` with the current cycle, generate, store the output, consolidate
periodically. The example passes no `valid_time`.

The CLI's `remember`, `recall` and `link` reach the same store from a shell.
None of their options sets or reads valid time. The `query` command is the
shell's route to it: a MindQL `FIND ... WHERE valid_now` reads the interval and
a MindQL `INVALIDATE` closes it. A model can reach memory only through a host
the application builds, or through `engrava-mcp`, which is outside this tree.

## 9. Reliability, Safety, and Trust

### Valid time reaches recall when the caller passes it

The filter is correct where it runs. It is one compiled fragment used by every
candidate-producing stage ahead of that stage's limit. The fixtures put the
excluded rows at the top of the unfiltered ranking, so a post-limit filter would
fail the test ([section 6](#6-retrieval-mechanics),
[section 10](#10-tests-evals-and-benchmarks)). Five things limit what that buys
an agent built on this library.

- **It is opt-in, with no default and no current-instant form.** A host that
  omits `valid_time` on one read path serves retired facts on that path.
  `docs/search.md:360-361` says a superseded thought *"stays searchable"* and
  points the reader at `valid_now` in MindQL.
- **Thoughts and edges disagree by default.** A search with no arguments
  drops an ended edge and keeps an ended thought. After
  `invalidate_thought`, the thought ranks on its own text and lends its score
  to neighbours through any open edge.
- **Consolidation does not read it.** Dreaming lists a partition's ACTIVE
  thoughts with no valid-time predicate
  (`src/engrava/extensions/dreaming.py:381-385`), so a closed thought can be
  promoted and clustered. The REFLECTION built from it is closed only if every
  member is, and it ranks under a default search.
- **Few shipped surfaces fill it.** `remember` and the CLI's `remember` take
  no interval. The producers are an application building `ThoughtRecord`s,
  `invalidate`, `supersede_thought`, MindQL mutations and Dreaming propagating
  intervals it was given.
- **Record time is not guaranteed.** `created_at` is caller-settable on insert
  and fixed afterwards, and *"an explicit `updated_at` is not checked against
  the previous value"* (`docs/bitemporal.md:23-27`). There is no as-of read on
  record time. "What did the store hold on 1 March" is answerable only by
  replaying the journal, if it was on.

### The journal records what its handle saw

`journal_enabled` is a constructor argument and a YAML key, not a property of
the database (`src/engrava/infrastructure/sqlite/engrava_core.py:1876`, `:2027-2029`). A second process, a script
or a CLI command opened without the flag mutates the same file and writes no
entry. The chain verifies regardless, because a missing entry is not a gap in a
sequence that was never assigned. The CLI's `gc` journals its deletes only when
`--config` names a journal-enabled YAML (`src/engrava/cli/main.py:4602-4609`,
`:4642-4647`).

The hash of an entry written at this version binds every column but the hash:
sequence, entry id, type, target, delta, parent hash and `created_at`
(`src/engrava/infrastructure/sqlite/journal_writer.py:424-495`). Rewriting a timestamp fails verification. An
entry in the first hash format, which omits `created_at` and `entry_id`, is
accepted only ahead of the first entry in the second format and is counted as
legacy
(`src/engrava/infrastructure/sqlite/journal_writer.py:370-421`, `:601-709`).

Two limits remain and are pinned by tests. A removed tail leaves a verifying
prefix (`tests/test_journal_verification.py:192-212`), and
`get_entries(since=...)` compares the stored `created_at` without checking a
hash, so a window query is not a chain-backed claim (`:214-264`).
`restore --clear` empties the table (`src/engrava/cli/main.py:3659`).
Embeddings, action creation and access counts are outside the journal, and a
thought delete records no `DELETE_EDGE` for the edges it removes
(`docs/audit-trail.md:80-88`, `:113-120`).

### Deletion keeps the text

A deleted or garbage-collected thought's full row survives in the journal's
`before` image and in every prior insert and update entry. The docs say a
true erasure must purge those and re-baseline the chain
(`docs/data-lifecycle.md:305-317`). A REFLECTION built from a deleted source is
archived in the same unit as the delete, and archiving keeps its keyphrase
text, excerpts and vector (`src/engrava/infrastructure/sqlite/engrava_core.py:13552-13572`).

### Correction does not hold

A fact the caller deletes or hygiene collects can be written again with the
same content, and becomes a new live thought. Dedup looks only at rows that
exist. A fact that hygiene archived or the caller invalidated is the opposite
case: dedup finds it and returns it, confirmed once more, with its lifecycle
and interval untouched.

### Scope is the file, and a tag inside it

`EngravaManager` gives each service its own file, which isolates absolutely and
is the boundary the docs name. Inside one file the scope string is enforced on
three paths the store runs itself: the write-time grammar check, the dedup
probe and Dreaming's partitions (`src/engrava/infrastructure/sqlite/engrava_core.py:6152-6160`,
`src/engrava/extensions/dreaming.py:381-385`).

On the read path the store applies no scope of its own. `recall`,
`search_hybrid` and `list_thoughts` have no scope argument, and a caller
selects a scope by passing `filters=MetadataFilter` on `$.scope`, which then
applies inside every arm like any other filter. The docs call this *"A
convention, not enforcement"* and say *"a search without a filter ranks across
every scope"* (`docs/concepts.md:415-418`). The keyword arm's BM25 statistics
stay store-wide, so another scope's text can reorder an in-scope result
(`docs/concepts.md:407-408`).

### Concurrency

Writes are serialised by an in-process lock and `BEGIN IMMEDIATE`, dedup takes
a cross-connection write lock and retries on contention, and each update
checks a row revision. A connection whose compensating rollback fails is
quarantined, and every later call on it raises
(`src/engrava/infrastructure/sqlite/engrava_core.py:4796`, `:4955`). That defence accounts for much of the
17,236 lines of `src/engrava/infrastructure/sqlite/engrava_core.py`.

### Marks

- **`bitemporal` — earned.** `valid_from` and `valid_until` on thoughts and
  edges are separate from `created_at` and `updated_at`, start NULL, and are
  set from the caller's record, `update_thought`, `invalidate_*`,
  `supersede_thought`, MindQL mutations and Dreaming's member union. MindQL
  reads them on both tables, and `recall`, `search_hybrid`, `list_thoughts`
  and `count_thoughts` read them when the caller passes a `ValidTime`. The
  default call does not filter on them.
- **`audit_log` — earned.** `journal_entry` is appended by every thought and
  edge mutation path, including hygiene, TTL, dedup, restore, reflection
  retirement and the CLI's `gc`, inside the savepoint of the change, and
  nothing in `src` updates a row. It is off by default, per handle, and
  emptied by `restore --clear`.
- **`negative_eval` — earned.** Populated cases require an archived source,
  an expired source, an out-of-filter row and an out-of-interval row to be
  absent while a control is present, on each arm and through graph expansion,
  and a monkeypatched gate must leak.
- **`trust_state` — withheld.** Lifecycle filters retrieval, and it is a
  working-set state; nothing records doubt or rejection. Confidence,
  confirmation count and source type are stored and filter nothing.
- **`scope_enforced` — withheld.** A scope key exists in metadata and the
  store consults it for dedup and Dreaming. No user-facing read applies it
  unless the caller passes a filter, the default search ranks across every
  scope, and the module says it *"does not stop a caller from reading another
  scope"* (`src/engrava/domain/scope.py:7`). Tenant isolation is one file per
  service, a physical partition.
- **`tombstone` — withheld.** No record of a rejected value exists. A deleted
  value can be written again, and the journal's before images have no reader
  on the write path.
- **`human_review` — withheld.** No memory waits for anyone. A thought is
  served from the insert.

## 10. Tests, Evals, and Benchmarks

I ran none of the suites, and I installed, built and executed nothing. This
was a static read of the tree at the pin, and the counts come from reading.
CI runs `pytest --cov --cov-fail-under=90` on Python 3.11, 3.12, 3.13 and 3.14
and once more at the declared dependency floors. It also runs lint,
`mypy --strict`, a ranking-goldens drift check, `pip-audit --strict` and an
upgrade suite from the previous release (`.github/workflows/ci.yml:176-206`, `:213`, `:254`,
`:289-327`).

The memory tests that bear on the marks are strong, and several state in their
docstrings what a case proves:

- `tests/search_contract/test_valid_time_prerank.py` gives the excluded rows
  the strongest text and the nearest vector. Each of four arm tests first
  requires the unfiltered call to return only excluded ids, then requires
  exactly the eligible ids under the predicate (`tests/search_contract/test_valid_time_prerank.py:122-202`). The
  `recall` case stores 51 excluded rows to exhaust the default pool of 50
  (`:209-219`). The unfiltered controls are also the committed statement that
  a default call returns rows outside the interval.
- `tests/search_contract/test_valid_time_conjunction.py` crosses valid time
  with scope, both visibilities and type over 32 rows on five arms, and
  requires `valid_time=None` to return all 32 (`tests/search_contract/test_valid_time_conjunction.py:117-166`).
- `tests/test_valid_time_listing.py` requires pages to be slices of the
  filtered sequence and the count to equal its length, beside an unfiltered
  listing that holds every row (`tests/test_valid_time_listing.py:95-158`).
- `tests/search_contract/test_archived_retrieval_exclusion.py` builds a seed
  REFLECTION that matches the query and a source that does not, archives the
  source, and requires the REFLECTION present and the source absent from the
  default result, then present with `include_archived` (`tests/search_contract/test_archived_retrieval_exclusion.py:215-285`).
  `test_reverting_expansion_gate_leaks_archived_via_expansion_only`
  monkeypatches the expansion filter and requires the leak (`:317-356`), a
  negative control on the test itself. The same pair exists for expired
  sources (`:412-509`).
- `tests/test_scoped_retrieval.py` stores two rows matching the same text or
  the same vector under two project values and requires exactly the in-filter
  one. It also requires an out-of-filter expansion source absent beside an
  in-filter one that is present (`tests/test_scoped_retrieval.py:150-222`).
- `tests/test_graph_boost_edge_rules.py` requires an edge invalidated in the
  past to add no boost and to take no neighbour slot (`tests/test_graph_boost_edge_rules.py:154-258`).
- `tests/test_mindql.py` runs each temporal predicate on both tables against
  shaped rows and asserts exact id sets (`tests/test_mindql.py:911-990`).
  `tests/test_invalidate.py` checks that an invalidated thought leaves
  `valid_now` (`tests/test_invalidate.py:93-109`).
- `tests/test_journal_verification.py` requires a tampered entry detected,
  pins tail truncation as undetected, and requires a fully backdated chain to
  fail (`tests/test_journal_verification.py:178-264`).

I found no test that calls `invalidate_thought` or `supersede_thought` and
then asserts the thought is absent from `recall` under a `ValidTime`; the
valid-time fixtures write intervals at creation. No test dedups against an
archived row (recorded searches).

The in-package synthetic benchmark generates a frozen 50-conversation dataset
from a fixed seed. Its observed recall@5 values are in
`docs/benchmarks.md:124-126`, and no per-question result is committed beside
them.

The README links benchmark results reproducible from a separate repository
(`README.md:16-23`, `:267-276`). I did not read that repository for this
reading. The figures here come from four files of `sovantica/engrava-benchmark`
at
[`65e3e59689f8b62b5a66e1276901402e3c062e31`](https://github.com/sovantica/engrava-benchmark/commit/65e3e59689f8b62b5a66e1276901402e3c062e31),
read through the GitHub API on 27 November 2026 without cloning or running it.
The row `lme-s_engrava_0.7.0_2026-10-03` reports LongMemEval-S overall 0.828
and macro 0.836 over 500 questions. Both recompute exactly from its committed
`judge_labels.jsonl`: 414 judged correct, and each of the six category
accuracies matches.

That run measured Engrava 0.7.0, not the 0.8.0 pin, with OpenAI
`text-embedding-3-small`, `gpt-4o-2024-08-06` as reader and as judge, `top_k`
20 and one thought per user turn. Its adapter stores each turn's session date
as `metadata["date"]` and sets no valid time
(line 397 of `adapters/engrava_adapter.py` at that commit). Its `verification_status`
reads `verified` and its `provenance` `sovantica-run`, so the project ran and
labelled it. The `engrava.ai` site was not used as evidence.

There is no paper. The LongMemEval runner cites the LongMemEval paper
([arXiv:2410.10813](https://arxiv.org/abs/2410.10813)) as the benchmark's source.

## 11. For Your Own Build

### Steal

- **Compile the read filter once and hand the same fragment to every stage
  that can add a row.** Keyword arm, vector arm, query-less window, graph
  neighbours and expansion all take one object here, so a new predicate
  cannot be forgotten on one of them.
- **Test a pre-limit filter with the excluded rows as the best matches.** If
  the unfiltered control returns only excluded ids and the filtered call
  returns only eligible ones, the filter ran ahead of the limit.
- **Make NULL an open bound, not an unknown.** Facts nobody annotated stay
  visible to every point-in-time predicate, so valid time can be adopted one
  row at a time, and the one predicate that needs real bounds says so.
- **Supersede in one transaction.** Closing the old fact and opening the new
  one at one instant leaves no moment at which neither holds.
- **Put the write, its read-back and its journal entry in one savepoint.** A
  failed append then unwinds the change instead of leaving it unlogged.
- **Write a test for each limit you document.** Tail truncation passes
  verification here on purpose, and the test says so.

### Avoid

- **A retirement filter that every caller must remember to pass.** If recall
  is how an agent sees memory, the safe default is the current instant, with
  an explicit argument to see history.
- **One default for edges and another for rows.** A search that drops an ended
  edge and serves an ended thought has two answers to "is this in force".
- **Audit on per-handle configuration.** Store the setting in the database and
  refuse an unjournalled write to a journalled file, or every forgotten flag is
  a silent gap.
- **A dedup probe that ignores lifecycle and validity.** Restating an archived
  or invalidated fact should restore it or create a new row, not confirm a row
  the default read hides or the caller retired.
- **Two fields with one name.** A `visibility` column and a `$.visibility`
  metadata key, each with its own argument on the same call, will be confused.

### Fit

This suits a developer who wants an embedded, dependency-light store under an
agent loop they write themselves, who will decide what to store, and who needs
a schema and write path that do not lose data under concurrency or upgrade.
It is a database with memory-shaped columns, and the README's own word for it
is a database. For a single-user agent, or one file per tenant, it carries
very little operational cost for that care.

It does not suit a reader who wants memory to decide anything: there is no
extraction, no correction semantics and no belief state. The temporal filter
makes an agent stop citing an old fact only when the host passes it on every
read. A multi-tenant service on one file should walk away, as the docs
themselves say.

## 12. Open Questions

- Does `engrava-mcp` pass a `ValidTime` on its search tool, or expose
  `invalidate_thought` to a model? It is the surface a model would use, and it
  is outside this tree.
- Is a default of "no valid-time filter" on `recall` intended to stay? The
  graph signal and expansion apply the current instant to edges without being
  asked.
- What does the commercial tier add? The code reserves RBAC and cognitive-layer
  methods for it, and nothing here shows their shape.
- Is the dedup hit on an archived or invalidated row meant to count as a
  sighting that leaves the row as it is?

## Appendix: File Index

| Path | Role |
| --- | --- |
| `src/engrava/infrastructure/sqlite/schema_core.sql` | Head schema: thought, edge, embedding, action, journal, FTS5, indexes |
| `src/engrava/infrastructure/sqlite/engrava_core.py` | `SqliteEngravaCore`: the public facade, writes, dedup, updates, supersede, delete, listing, MindQL dispatch |
| `src/engrava/infrastructure/sqlite/core/retrieval.py` | Every search arm, the compiled filter, fusion, graph signal, expansion |
| `src/engrava/infrastructure/sqlite/core/lifecycle.py` | TTL cleanup, restore, invalidate, hygiene archive and GC, orphan retirement |
| `src/engrava/infrastructure/sqlite/core/migrator.py` | Schema creation and the upgrade ladder |
| `src/engrava/infrastructure/sqlite/journal_writer.py` | The hash-chained journal: two hash formats, append, verify, read |
| `src/engrava/infrastructure/opener.py` | `open_store` and `open_read_only` |
| `src/engrava/domain/models/thought.py` | `ThoughtRecord`, including the valid-time pair and its validator |
| `src/engrava/domain/models/_temporal.py` | Canonical UTC timestamps and interval ordering |
| `src/engrava/domain/models/filters.py` | `MetadataFilter`, `FieldPredicate`, `VisibilityQueryFilter`, `ValidTime` |
| `src/engrava/domain/scope.py` | The scope grammar, partition key and selector |
| `src/engrava/domain/enums.py` | Lifecycle state machine, edge types, sources, visibility |
| `src/engrava/mindql/parser.py`, `src/engrava/mindql/executor.py`, `src/engrava/mindql/mutation.py` | MindQL reads, the four temporal predicates, the ten mutations |
| `src/engrava/extensions/dreaming.py` | Per-scope promotion, dream edges, reflections, orphan sweep |
| `src/engrava/extensions/dreaming_reflection_extent.py` | A reflection's valid-time interval from its members |
| `src/engrava/infrastructure/service_manager.py` | `EngravaManager`, one file per service |
| `src/engrava/config.py` | Search weights, Dreaming, Hygiene and Journal configuration |
| `src/engrava/cli/main.py`, `src/engrava/cli/memory_commands.py` | The `engrava` CLI |
| `docs/bitemporal.md`, `docs/concepts.md`, `docs/audit-trail.md`, `docs/data-lifecycle.md`, `docs/evidence-and-conflicts.md` | The project's own statements of each mechanism's limits |
| `tests/search_contract/test_valid_time_prerank.py`, `test_valid_time_conjunction.py`, `test_valid_time_expansion.py` | The valid-time predicate on every arm, with unfiltered controls |
| `tests/test_valid_time_listing.py` | The predicate on listing and counting |
| `tests/search_contract/test_archived_retrieval_exclusion.py` | Archived and expired exclusion on every arm, with negative controls |
| `tests/test_scoped_retrieval.py` | Metadata filters per arm and through expansion |
| `tests/test_graph_boost_edge_rules.py`, `tests/test_supersession_graph.py` | Edges the graph signal leaves out; a superseded thought in default search |
| `tests/test_mindql.py`, `tests/test_invalidate.py` | Temporal predicates and invalidation |
| `tests/test_journal_verification.py` | Tamper detection and its pinned limits |

### Recorded searches

Run from the repository root at the pinned commit with `git grep`. Each
absence claim is followed by a control that shows the pattern can match.

- **No product caller constructs or passes a `ValidTime`.**
  `git grep -n -E 'ValidTime\.(at|within|between)\(' -- src examples scripts`
  returns two doctest lines at `src/engrava/domain/models/filters.py:688` and
  `:690` and two docstring lines at `src/engrava/infrastructure/sqlite/engrava_core.py:14897-14898`.
  `git grep -n -E 'valid_time=' -- src` returns forwarding lines in
  `src/engrava/infrastructure/read_only_store.py`,
  `src/engrava/infrastructure/sqlite/core/retrieval.py` and
  `src/engrava/infrastructure/sqlite/engrava_core.py` and docstring
  lines. Control: `git grep -l -E 'ValidTime\.(at|within|between)\(' -- tests`
  returns eight files.
- **The CLI has no valid-time option on recall.**
  `git grep -n 'valid_time' -- src/engrava/cli` returns nothing. Control:
  `git grep -c 'valid_time' -- src/engrava/infrastructure/sqlite/core/retrieval.py`
  returns 12.
- **The retrieval module reads a thought's interval only through the compiled
  predicate, and an edge's `valid_until` only.**
  `git grep -n -E 'valid_from|valid_until' -- src/engrava/infrastructure/sqlite/core/retrieval.py`
  returns docstrings and comments and four SQL lines, `src/engrava/infrastructure/sqlite/core/retrieval.py:1558`, `:1566`,
  `:1735` and `:1856`, each `valid_until IS NULL OR valid_until > ?` on the
  edge table. Those four lines are the control.
- **Valid-time column names in the CLI, examples, scripts and benchmark
  runners.**
  `git grep -n -E 'valid_from|invalidate_(thought|edge)|valid_until' -- src/engrava/benchmarks src/engrava/cli examples scripts`
  returns only the snapshot column lists at
  `src/engrava/cli/snapshot_records.py:445-446` and `:468-469`. The CLI's
  `query` command reaches invalidation through MindQL text, which this pattern
  does not match.
- **No test invalidates or supersedes a thought and then filters search by
  valid time.** The intersection of
  `git grep -l -E 'invalidate_thought\(|supersede_thought\(' -- tests` (19
  files) and `git grep -l -E 'valid_time|ValidTime' -- tests` (20 files) is
  `tests/docs/test_docs_examples_execute.py`, a list of documentation snippets
  to execute, and `tests/test_supersede_thought.py`, where the match is a test
  name and the reads are MindQL `valid_at`.
- **Dreaming and hygiene read valid time only to derive a REFLECTION's
  interval.**
  `git grep -n -E 'valid_until|valid_from' -- src/engrava/extensions/dreaming.py`
  returns the override arguments at `src/engrava/extensions/dreaming.py:1460-1520` and the extent derivation at
  `:1926-1952`. The same pattern in
  `src/engrava/infrastructure/sqlite/core/lifecycle.py` returns only the two
  invalidate bodies at `src/engrava/infrastructure/sqlite/core/lifecycle.py:654-690`.
  `git grep -c -E 'valid_time|ValidTime' -- src/engrava/extensions` returns
  nothing.
- **Retrieval has no scope logic of its own.**
  `git grep -n -i -w -E 'scope|scopes|SCOPE_KEY|scope_of' -- src/engrava/infrastructure/sqlite/core/retrieval.py`
  returns nothing. Control:
  `git grep -c -i -w 'scope' -- src/engrava/extensions/dreaming.py` returns 67.
- **`supersede_thought` has no MindQL or CLI form.**
  `git grep -n -i 'supersede' -- src/engrava/cli src/engrava/mindql` returns
  nothing. Control: `git grep -n -E 'def supersede_thought' -- src` returns
  three definitions.
- **No generative-model call and no queue in the library.**
  `git grep -n -i -E 'chat\.completions|chat/completions|messages\.create|anthropic|\.generate\(' -- src`
  returns two lines in the LongMemEval benchmark runner's docs and evaluator.
  `git grep -n -E 'asyncio\.Queue|queue\.Queue|celery|import rq|dramatiq' -- src`
  returns nothing. Control: `git grep -l -i embeddings -- src/engrava/embeddings`
  returns the provider modules.
- **One delete of journal rows, no update.**
  `git grep -n -E 'DELETE FROM journal_entry|UPDATE journal_entry' -- src`
  returns `src/engrava/cli/main.py:3659`.
- **The journal flag is not stored in the database.**
  `git grep -n -E 'journal_enabled' -- src` returns the constructor, the config
  path and the CLI's `gc`.
  `git grep -n -E 'INSERT (OR [A-Z]+ )?INTO _metadata' -- src` matches the
  embedding model name and dimension, two embedding generation counters, the
  revision floor and the restore epoch.
- **The dedup probe has no lifecycle or valid-time predicate.**
  `git grep -n -E 'WHERE content_hash = \?' -- src` returns
  `src/engrava/infrastructure/sqlite/engrava_core.py:6160`, the one probe, which every dedup path calls.
- **Nothing documents or tests dedup against an archived row.**
  `git grep -n -i -E 'dedup.*archiv|archiv.*dedup' -- src docs tests` returns
  one line, `tests/test_dreaming_does_not_reconsolidate_members.py:215`, about
  reflection membership. Control: `git grep -l -i 'dedup' -- docs` returns 23
  files.
- **No tombstone or rejection record.**
  `git grep -n -i -E 'tombstone|blocklist|denylist|suppress(ed|ion)_|rejected_(value|fact|content)|forbidden_content' -- src`
  returns only the keyphrase sentence-starter blocklist in Dreaming. Control:
  `git grep -l -i 'suppress' -- src` returns 14 files.
- **No review or approval surface.**
  `git grep -n -i -E 'approve|approval|pending_review|human.review|review_queue' -- src`
  returns nothing. Control: `git grep -n -i review -- src` returns 27 lines.
- **No status filter beyond lifecycle.**
  `git grep -n -E "(source_type|confidence|lifecycle_status) *(=|!=|IN|NOT IN|<|>)" -- src/engrava/infrastructure src/engrava/extensions`
  returns lifecycle predicates, keyword assignments, the Dreaming-source test
  in embedding coverage and orphan retirement, and one local variable in
  Dreaming.
- **Clarification is documentation only.**
  `git grep -n -i clarification -- src` returns nothing. Control:
  `git grep -n -i clarification -- docs/evidence-and-conflicts.md` matches.
- **No context assembly.**
  `git grep -n -i -E 'def (format_context|build_context|render_context|to_prompt|context_pack)|token_budget' -- src`
  returns nothing. Control:
  `git grep -n default_fts_weight -- src/engrava/config.py` matches.
- **`engrava-mcp` is not in the tree.** `git ls-files | grep -i mcp` returns
  two example client configs and one test of them. Control: `ls src` lists
  `engrava` alone.
- **No paper of its own.**
  `git grep -n -i -E 'arxiv|bibtex|@article|@misc|CITATION|doi\.org' -- .`
  returns the LongMemEval citation in `src/engrava/benchmarks/longmemeval/`, a
  docs test about commit citations, and one line of prose in
  `docs/evidence-and-conflicts.md`.
- **No submodules.** `git ls-files .gitmodules` returns nothing.

## History

**2026-12-18** — [`02358e76275eece9dbfeb31f57c975592d9c65d3`](https://github.com/sovantica/engrava/commit/02358e76275eece9dbfeb31f57c975592d9c65d3). Second reading, 117 commits on, at tag v0.8.0, requested by the maintainer in [neoneye/agent-memory-atlas#45](https://github.com/neoneye/agent-memory-atlas/issues/45). The headline finding is withdrawn in part: `recall` and `search_hybrid` take an optional `ValidTime`, compiled into every candidate arm ahead of its limit ([section 6](#6-retrieval-mechanics)). Without it a closed thought ranks as before, and the CLI's `recall` cannot pass it. Also corrected: an ended edge feeds neither graph signal nor expansion; the journal hash binds `created_at`; `remember` stores an OBSERVATION at P2; MindQL `INVALIDATE` reaches the CLI; a hard delete archives the REFLECTIONs it fed. A metadata scope convention is new and reads may omit it, so `scope_enforced` stays withheld. Marks unchanged. Screened first; nothing installed, built or run.

**2026-11-27** — [`f6a8b739d2f17a5ede18597bcaa1b2dfc509bfa6`](https://github.com/sovantica/engrava/commit/f6a8b739d2f17a5ede18597bcaa1b2dfc509bfa6). First reading, read only, from a blobless clone with full history at the head of `dev`, the default branch, tagged v0.7.2; `main` contains the pin. Screened first: three auto-run surfaces (`.cursorrules`, `.githooks/`, `.github/copilot-instructions.md`), nothing inside the cooldown, three build-time execution points (`Makefile`, `tests/conftest.py`, `tests/search_contract/conftest.py`), and `pyproject.toml` unpinned with no lockfile; `.cursorrules`, `AGENTS.md` and `CLAUDE.md` read as data. Nothing was installed, built or run, and the 4,508 test functions were not run. Three marks: `bitemporal`, `audit_log`, `negative_eval` ([section 9](#9-reliability-safety-and-trust)).
