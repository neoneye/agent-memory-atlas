---
title: "memory-mini"
eyebrow: "A namespaced SQLite key-value store for agents, with soft-delete, expiry and a retention purge"
description: "A small Python library storing agent memory as namespaced key-value rows in SQLite, with upsert, soft-delete, TTL expiry, FTS5 search and optional cosine vectors."
root: ../..
page_kind: system
source_name: "JustinJLeopard/memory-mini"
source_url: https://github.com/JustinJLeopard/memory-mini
archive_name: "JustinJLeopard--memory-mini"
revision: 5be3c42879daeea0ca3b7b409e2ecc4f6b110355
revision_url: https://github.com/JustinJLeopard/memory-mini/commit/5be3c42879daeea0ca3b7b409e2ecc4f6b110355
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider"
size: "671 lines of Python in eight modules under src/memory_mini, 412 of them in store.py; version 0.1.0, no runtime dependency, numpy optional"
activity: "8 commits by one author from 1 May to 4 October 2026; src and tests last changed in the 1 May 2026 release commit, later commits are docs, typing and CI"
tests: "68 test functions in tests/test_memory_mini.py, run in CI on Python 3.11 and 3.12 with and without numpy behind a 95% coverage gate; not run for this report"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "the SQLite entries table, every read method | src/memory_mini/store.py:199-201, :236-238, :293-295, :357-359 | get always binds namespace = ?, falling back to the store's default namespace; list, the FTS query and vector_search append namespace = ? when a namespace is passed. Limits: list, all three search modes and vector_search read every namespace when the namespace argument is None, which is the CLI default for list and search | tests/test_memory_mini.py:60-70, :157-160"
  negative_eval: "FTS search and list, namespace boundary over a populated store | tests/test_memory_mini.py:157-160, :60-63 | test_fts_search_namespace_filter stores the identical text under namespaces a and b and requires the search in b to return exactly beta; test_list_with_namespace_filter requires list of project/a to return exactly a beside a project/b row. The soft-delete cases at :134-137 and :163-166 assert an empty result over a one-row store and could pass on a retriever that returns nothing | tests/test_memory_mini.py:test_fts_search_namespace_filter"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One text value under a namespaced key, with a JSON metadata object, an optional expiry and an optional caller-supplied embedding"
  storage: "One SQLite file: an entries table unique on namespace and key, and an FTS5 virtual table holding a copy of key, namespace and content when the SQLite build has FTS5"
  retrieval: "get by key; list; search by key prefix, Python regex over key and value, or FTS5 MATCH ordered by rank; vector_search as an exact cosine scan in Python over rows whose vector has the query's dimension"
  write: "store upserts on namespace and key by default, replacing value, metadata, expiry and embedding and setting status active; embed_and_store calls a caller-supplied embedder first. No extraction and no model"
  update_delete: "Upsert overwrites in place with no prior value kept; soft_delete sets a status; get marks a past-expiry row expired; cleanup hard-deletes soft-deleted rows past a retention window, leaves expired rows, and leaves the FTS copy of what it deleted"
  scoping: "A path-like namespace normalised and stored on every row. get always filters on it; list, search and vector_search filter only when a namespace is passed and otherwise read every namespace"
  integration: "A Python Store class and an argparse CLI; no MCP server, no hooks and no framework adapter. The CLI exposes neither expiry nor embeddings"
  background: "None; cleanup runs when the caller calls it"
  trust: "None. Status is a lifecycle field with active, soft-deleted and expired; nothing records a source, a writer or a confidence"
  strengths: "A small, dependency-free store whose schema and lifecycle can be read in one sitting; the namespace boundary is a SQL predicate on every arm; soft-delete and hard purge are separate operations with a retention window"
  risks: "An omitted namespace reads every namespace; re-storing a key revives a soft-deleted or expired row; FTS and vector search return past-expiry rows the docs say are hidden; cleanup leaves the deleted content in the FTS table; a plain store drops an entry's embedding"
---

## 1. Executive Summary

memory-mini is a 671-line Python library that keeps agent memory as text values
under a `(namespace, key)` pair in one SQLite file. It offers upsert,
soft-delete, per-row expiry, a retention purge, FTS5 search and an optional
cosine scan over vectors the caller supplies. The notable part is the size: the
whole lifecycle sits in one 412-line `store.py`, and the namespace is a SQL
predicate on every read arm. The weak part is that the four read arms disagree
about what is hidden, and an omitted namespace reads everything.

The README calls it a *"local reference implementation"* and disclaims
production readiness (`README.md:5-8`). It has no extraction, no model, no MCP
server and no agent integration beyond a CLI. The agent or its host decides
what to store and under which key. A reader should take it as a reference for
the storage half of a memory system, and the lifecycle half is where it is
least consistent.

Three defects follow from the lifecycle. Expiry is enforced by `get` and `list`
and not by the FTS query or `vector_search`, while `docs/LIFECYCLE.md:23` says
expired entries are hidden from normal reads. `cleanup` deletes from `entries`
and never from `entries_fts`, so a hard-removed value stays on disk in the FTS
table. And an upsert resets `status` to `active`, so storing a key again revives
a soft-deleted or expired row, which a test pins as intended.

**Licence.** MIT, in `LICENSE` and in `pyproject.toml`'s `license` field and
classifier; no rider, nothing withheld. The one install path the README gives
tracks the `main` branch of the Git repository unpinned, because *"There is
currently no PyPI release"* (`README.md:28-34`). The docs and the numpy error
message nevertheless say `pip install memory-mini[embed]`, which resolves
against PyPI (`docs/EMBEDDINGS.md:19`, `src/memory_mini/embeddings.py:39`).

## 2. Mental Model

A memory is a string value at an address. The address is a normalised
namespace path and a key, and the address is the identity: a second write to
it replaces the first (`src/memory_mini/store.py:125-156`). Nothing is
extracted, summarised, merged or ranked at write time. Nothing records where a
value came from or how sure anyone is of it. The store holds whatever the
caller last wrote, and treats it as current.

A row holds one of three statuses, `active`, `soft-deleted` and `expired`
(`src/memory_mini/types.py:9-12`). They describe whether the row is visible,
not whether its value is believed. Moves between them:

- **Any write makes a row `active`.** The upsert's `DO UPDATE` sets
  `status = excluded.status`, and the inserted status is always `active`
  (`src/memory_mini/store.py:134`, `:146`). A soft-deleted or expired key
  comes back with the new value; `test_upsert_reactivates_soft_deleted` pins
  it (`tests/test_memory_mini.py:90-94`).
- **`soft_delete` sets `soft-deleted`** and stamps `updated_at`
  (`src/memory_mini/store.py:303-310`).
- **`get` sets `expired`** on a row whose `expires_at` has passed, and only
  `get` does (`src/memory_mini/store.py:206-215`, `:407-412`). `list` hides a
  past-expiry row without marking it (`:248`).
- **`cleanup` deletes** `soft-deleted` rows whose `updated_at` is older than the
  retention window, 30 days by default, or all of them with `all_deleted`
  (`src/memory_mini/store.py:312-326`). Expired rows are never deleted.

There is no rejected state and no record of a rejected value. A soft-deleted
row is keyed on its address, and the next write to that address walks past it.

```mermaid
%% caption: memory-mini's lifecycle — any write revives a row, two of four read arms ignore expiry, and the purge leaves the FTS copy behind
flowchart TD
  w["store key, value, ns<br/>upsert by default"]
  w --> act["status active<br/>FTS copy rewritten"]
  act -->|"soft_delete"| sd["soft-deleted<br/>row kept"]
  act -->|"get after expires_at"| exp["expired<br/>row kept forever"]
  sd -->|"store same key"| act
  exp -->|"store same key"| act
  sd -->|"cleanup past<br/>retention window"| gone["entries row deleted"]
  gone --> fts["entries_fts row<br/>keeps key and content"]
  act --> reads["Reads, status active"]
  reads --> r1["get, list, prefix, regex<br/>also check expires_at"]
  reads --> r2["FTS search,<br/>vector_search"]
  r2 --> leak["past-expiry row returned<br/>until a get marks it"]
```

## 3. Architecture

A library, `memory_mini`, and a console script, `memory-mini`, over the
standard library's `sqlite3` (`pyproject.toml:13`, `:27-28`). `Store` opens one
connection per instance, creates the schema on open, and commits after every
write (`src/memory_mini/store.py:24-36`, `:47-78`). The `[embed]` extra adds
numpy, which `vector_search` imports and then does not use: the cosine is pure
Python (`src/memory_mini/store.py:352`, `src/memory_mini/embeddings.py:21-41`).

`search.py`, `namespace_parts`, `namespace_parent`, `namespace_children` and
the `Query` and `Namespace` dataclasses are exported or tested and called by no
code in `src` (Recorded searches). `search.py`'s `filter_regex` also matches the
namespace, which `Store.search`'s regex mode does not (`src/memory_mini/search.py:12-20`,
`src/memory_mini/store.py:266-272`).

### Deployment and ergonomics

Nothing runs besides the caller's process and a SQLite file. It works offline,
needs no key, and has no runtime dependency. Install is one `pip install` from
the Git URL. The store is a plain SQLite table any SQLite client can read and
repair. The connection is created with Python's defaults: no WAL, no busy
timeout beyond the module default, and the same-thread check on
(`src/memory_mini/store.py:33`).

## 4. Essential Implementation Paths

- **Write.** `Store.store` normalises the namespace, packs an optional
  embedding to float32, and runs either `INSERT … ON CONFLICT(namespace, key) DO
  UPDATE` or a plain `INSERT` that raises on a duplicate
  (`src/memory_mini/store.py:104-179`). It then rewrites the FTS row by rowid
  and reads the entry back with `include_deleted=True` (`:180-190`, `:80-87`).
  `embed_and_store` calls the caller's embedder and delegates (`:373-390`).
- **Point read.** `get` selects by namespace and key, marks and hides a
  past-expiry row, hides a non-active one, and writes `last_accessed_at` with a
  commit before returning (`src/memory_mini/store.py:192-229`).
- **List and search.** `list` builds `namespace = ?` and `status = ?` only when
  asked, orders by namespace and key, and drops past-expiry rows in Python
  (`src/memory_mini/store.py:231-248`). Prefix and regex search filter `list`'s
  output in Python and slice it (`:259-272`). FTS search joins `entries_fts` to
  `entries`, appends the same two predicates and orders by FTS5 `rank`
  (`:277-301`). Without FTS5 it falls back to a substring scan over `list`
  (`:280-285`).
- **Vector read.** `vector_search` selects rows with an embedding, applies the
  namespace and status predicates, skips rows of another dimension and sorts by
  cosine (`src/memory_mini/store.py:344-371`).
- **Delete.** `soft_delete` and `cleanup` (`src/memory_mini/store.py:303-326`).
- **CLI.** `store`, `get`, `list`, `search`, `soft-delete`, `cleanup` and
  `stats` map one-to-one onto the methods (`src/memory_mini/cli.py:10-80`).
- **Tests.** One file, `tests/test_memory_mini.py`.

## 5. Memory Data Model

One table (`src/memory_mini/store.py:50-66`): `id`, `key`, `namespace`,
`status`, `content`, `metadata` as sorted JSON text, `created_at`,
`updated_at`, `last_accessed_at`, `expires_at`, `embedding` as a float32 blob,
`embedding_model` and `embedding_dims`, unique on `(namespace, key)`. An FTS5
table holds its own copy of `key`, `namespace` and `content` under the same
rowid (`:68-77`).

**Scope.** The namespace is a path such as `sessions/project`, stripped of
surrounding slashes and empty segments (`src/memory_mini/namespace.py:6-13`).
It is part of the row's identity, so the same key in two namespaces is two rows
(`tests/test_memory_mini.py:66-76`). There is no hierarchy on reads: `list` of
`project` does not return `project/a`, and the child helpers are unwired.

**Time.** `created_at` survives an upsert; `updated_at` moves on every write,
soft-delete and expiry. `expires_at` is a retention deadline set by the caller,
not a validity interval. A plain `store` without `expires_at` clears an
existing one, since the upsert copies `excluded.expires_at`
(`src/memory_mini/store.py:138`). `last_accessed_at` is written by `get` and
read by nothing.

**Embeddings.** The upsert also copies `excluded.embedding`, so storing a key
without a vector drops the vector it had (`src/memory_mini/store.py:139-141`).
The CLI's `store` never passes one (`src/memory_mini/cli.py:52-58`).
`embedding_model` is stored and never compared: `vector_search` checks only
the dimension, so two models of equal width are scored against each other
(`src/memory_mini/store.py:366-369`).

## 6. Retrieval Mechanics

Retrieval is application-driven. Nothing assembles context or injects it.

**Four arms, two rules about expiry.** `get` and `list` exclude past-expiry
rows, and prefix and regex search inherit that through `list`
(`src/memory_mini/store.py:206`, `:248`). The FTS query and `vector_search`
filter `status = 'active'` and never read `expires_at`
(`src/memory_mini/store.py:288-301`, `:356-371`). A past-expiry row is still
`active` until a `get` marks it, so those two arms return it. Only
`get`-based expiry is tested (`tests/test_memory_mini.py:174-182`).

**Scope.** Every arm applies `namespace = ?` when given a namespace. When the
argument is `None`, `get` resolves it to the store's default namespace and
every other arm drops the predicate (`src/memory_mini/store.py:199`, `:236`,
`:286`, `:354`). The CLI's `list` and `search` default `--namespace` to `None`
(`src/memory_mini/cli.py:28`, `:33`), so the documented
`memory-mini --db memory.db search session --mode prefix` searches every
namespace (`docs/USAGE.md:21`).

**Ranking.** FTS5 orders by its built-in `rank`. Prefix and regex results come
in namespace-then-key order and are cut at `limit`, which defaults to 20. The
vector arm is an exact scan in Python with `k` defaulting to 5. FTS input is
passed to `MATCH` unescaped, so FTS5 query syntax applies and a malformed query
raises. `embed_and_search` has no `include_deleted` parameter
(`src/memory_mini/store.py:392-400`).

## 7. Write Mechanics

Writes are synchronous, one transaction per call, and retrievable on return.
There is no extraction, deduplication across keys, consolidation or conflict
handling. The README argues for upsert as the default because a
delete-then-store workflow leaves keys reserved and *"audit history becomes
ambiguous"* (`README.md:52-56`). With upsert there is no history at all: the
prior value is overwritten in place.

`--no-upsert` raises `IntegrityError` on any existing row, including a
soft-deleted one (`tests/test_memory_mini.py:50-53`, `:443-446`). The CLI
parses `--metadata` with `json.loads` and stores whatever object results.

### Operational cost

No model call on either path. Each `get` commits a write for
`last_accessed_at`, so every point read is a write transaction. Prefix and
regex search load the whole namespace, or the whole store when no namespace is
given, into Python on each call. `vector_search` reads every embedded row in
scope. Nothing runs in the background; `cleanup` deletes in one statement when
called.

## 8. Agent Integration

None in the tree. The README's example and `examples/agent_session.py` store a
session summary under a dated key and list the namespace
(`examples/agent_session.py:8-22`). An agent would reach the store through its
host's code or by shelling out to the CLI, which exposes neither expiry nor
embeddings. Adapting it to an MCP server is a thin wrapper; the namespace
default would have to be decided there.

## 9. Reliability, Safety, and Trust

- **No provenance or trust.** A row carries no writer, source or confidence,
  and `metadata` is free JSON nothing reads.
- **Deletion leaves a copy.** `cleanup` runs `DELETE FROM entries` and nothing
  else (`src/memory_mini/store.py:318-326`). The FTS table keeps key, namespace
  and content of every purged row until an insert happens to reuse the rowid,
  when `_sync_fts` deletes it first (`:80-87`). The README calls `cleanup` the
  *"explicit hard-removal step"* (`README.md:56`). The joined FTS query does not
  return the orphan, so this is residue on disk, not a retrieval leak.
- **Expiry is advisory on two arms** (section 6), and expired rows are never
  purged, since `cleanup` selects only `soft-deleted`
  (`src/memory_mini/store.py:319`).
- **Revival by write.** A row a person soft-deleted comes back the next time
  any caller stores the same key, with the soft-delete leaving no trace.
- **Concurrency.** Single connection, default SQLite locking, no retry. Two
  processes writing at once rely on SQLite's file lock.
- **Uncertainty.** The store cannot represent it.

## 10. Tests, Evals, and Benchmarks

68 test functions in one file cover upsert, duplicate refusal, namespace
isolation on `get` and `list`, soft-delete visibility, cleanup windows, the
three search modes, `get`-based expiry, metadata, persistence, the vector
helpers and the CLI through both `main` and a subprocess. CI runs ruff, strict
mypy and pytest with `--cov-fail-under=95` on two Python versions, with and
without numpy (`.github/workflows/ci.yml:13-33`). I ran none of it.

The negative cases are mixed. `test_fts_search_namespace_filter` writes the
same text into namespaces `a` and `b` and requires the search in `b` to return
exactly `beta`, so the other namespace's matching row must be absent from a
populated result (`tests/test_memory_mini.py:157-160`).
`test_list_with_namespace_filter` has the same shape on `list` (`:60-63`). The
soft-delete cases assert `== []` over a store holding only the deleted row, so
an arm that returns nothing passes them (`:134-137`, `:163-166`).

`vector_search` and `embed_and_search` carry `# pragma: no cover`, so the 95%
gate does not count them (`src/memory_mini/store.py:344`, `:392`). Their tests
skip when numpy is absent, though the code under test needs numpy only for the
import check (`tests/test_memory_mini.py:315-342`).

Missing, given the code: expiry through FTS and vector search, cleanup and the
FTS table, `list` and `search` without a namespace, an upsert over an embedded
row, and a soft-delete case with a live control in the same result. There is no
paper, no benchmark and no retrieval-quality evaluation in the tree.

## 11. For Your Own Build

### Steal

- **Make scope part of the uniqueness constraint,** not a column beside it.
  `UNIQUE(namespace, key)` turns cross-namespace collisions into two rows by
  construction.
- **Separate logical delete from physical purge,** with the purge keyed on a
  retention window over the soft-delete time.
- **Test a scope filter with identical content on both sides of the boundary**
  and an exact-equality assertion, as `test_fts_search_namespace_filter` does.

### Avoid

- **Letting a missing scope argument mean "all".** Resolve it to a default at
  the API boundary, as `get` already does here, and require an explicit word
  for a global read.
- **Applying a visibility rule per read method.** Put status and expiry in one
  predicate every arm calls, or the arms drift, as they did here.
- **A purge that forgets the derived indexes.** Every copy of the content, FTS
  table and vector column included, belongs in the same delete.
- **An upsert that resets lifecycle state.** If a delete was a decision, the
  next write to that key should have to say it is overriding it.

### Fit

Fit for a single-user tool that needs a durable scratchpad with addresses, and
whose owner will read 400 lines before trusting it. It is a starting schema,
not a memory system: there is no recall policy, provenance or correction
history to inherit. Anyone storing memories for more than one person, or
relying on deletion or expiry for privacy, should first close the default
scope, the expiry arms, the FTS residue and revival on write, or start
elsewhere.

## 12. Open Questions

- Is revival on upsert intended for soft-deleted rows a person removed, or only
  for the session-summary use the README shows?
- Should `cleanup` also purge expired rows and the FTS table?
- Is the `[embed]` extra meant to move the cosine into numpy later?
- Is `search.py` a planned replacement for the inline filters in `Store.search`,
  or residue?

## Appendix: File Index

- **Storage and schema:** `src/memory_mini/store.py` (`_init_schema`,
  `_sync_fts`), `src/memory_mini/types.py`, `src/memory_mini/lifecycle.py`.
- **Write path:** `src/memory_mini/store.py` (`store`, `embed_and_store`),
  `src/memory_mini/embeddings.py`.
- **Retrieval:** `src/memory_mini/store.py` (`get`, `list`, `search`,
  `_search_fts`, `vector_search`), `src/memory_mini/namespace.py`.
- **Lifecycle:** `src/memory_mini/store.py` (`soft_delete`, `cleanup`,
  `_is_expired`, `_mark_expired`), `docs/LIFECYCLE.md`.
- **CLI:** `src/memory_mini/cli.py`.
- **Unwired:** `src/memory_mini/search.py`, `namespace_parent`,
  `namespace_children`, `Query`, `Namespace`.
- **Tests and CI:** `tests/test_memory_mini.py`, `.github/workflows/ci.yml`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each empty search
was paired with a control that matches.

- `git grep -n -E 'entries_fts'` — `store.py:71`, `:83`, `:85`, `:289-291`; the only `DELETE` on it is in `_sync_fts`.
- `git grep -n 'DELETE FROM'` — `store.py:83` (FTS, per rowid on write) and `store.py:319` (`cleanup`, `entries` only).
- `git grep -n -E 'filter_prefix|filter_regex|visible_statuses'` — `search.py` and `tests/test_memory_mini.py` only.
- `git grep -n -E 'namespace_parent|namespace_children|namespace_parts'` — `namespace.py` and tests only.
- `git grep -n -E 'Query|Namespace\(' -- src` — the definition and the `__init__.py` export only.
- `git grep -n -i -E 'audit|history|event' -- src` — no match; control `git grep -c -i -E 'status' -- src` matches in five files.
- `git grep -n -i -E 'tombstone|reject|blocklist|suppress'` — one hit, the CI workflow's *"Acceptance rejected"*.
- `git grep -n -i -E 'approve|review|pending|confirm' -- src` — no match.
- `git grep -n -i -E 'valid_from|valid_at|valid_to|invalid'` — no match.
- `git grep -n -E 'EXPIRED'` — `search.py:25`, `store.py:410`, `types.py:12` and one test; `cleanup` does not select it.
- `git grep -n -i -E 'mcp|langchain|tool' -- src examples` — no match; control `git grep -c -i 'sqlite' -- src` matches in three files.
- `git grep -n -i -E 'openai|anthropic|llm|extract'` — no match.
- `git grep -n -i -E 'arxiv|bibtex|doi|citation'` — no match.
- `git grep -n -i -E 'check_same_thread|journal_mode|WAL|Lock|thread'` — one hit in `docs/exact-head-acceptance.md`, unrelated.
- `git grep -n -E 'last_accessed_at' -- src` — the schema, `_entry_from_row` and the `get` update; no reader.
- `git ls-files | grep -i -E 'security|contributing|notice|citation'` — no match.
- `git ls-files | grep -i -E 'bench|eval'` — no match, over the tree's 21 tracked files.

## History

**2026-12-15** — [`5be3c42879daeea0ca3b7b409e2ecc4f6b110355`](https://github.com/JustinJLeopard/memory-mini/commit/5be3c42879daeea0ca3b7b409e2ecc4f6b110355) — first report, at 5be3c42 (a CI commit adding an exact-head acceptance workflow, dated 4 October 2026; source and tests unchanged since the 1 May 2026 release). Two marks, `scope_enforced` and `negative_eval`, both on the namespace predicate ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: no auto-run surface, no build-time execution, nothing inside the cooldown, and `pyproject.toml` an unpinned dependency surface. Read with `git grep` and `sed`; nothing installed, built or run.
