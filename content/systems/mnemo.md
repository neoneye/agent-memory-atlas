---
title: "Mnemo"
eyebrow: "Hybrid SQLite memory with two surfaces"
description: "A SQLite MCP memory server with FTS5 and sqlite-vec fused by RRF, supersede-on-update rows, and a subject-scoped CLI core over the same store."
root: ../..
page_kind: system
source_name: "n24q02m/mnemo"
source_url: https://github.com/n24q02m/mnemo
archive_name: "n24q02m--mnemo"
revision: 82a0641b20c3c3e53c7cdc9180e145023047abc0
revision_url: https://github.com/n24q02m/mnemo/commit/82a0641b20c3c3e53c7cdc9180e145023047abc0
analyzed_at: 2026-12-22
licence: "Apache-2.0, with portions under MIT kept in LICENSE-MIT per NOTICE"
size: "13,850 lines of Python under src/; the MCP server package is 12,275 of them and the CLI core 1,575"
activity: "1,410 commits on main by 9 contributor identities, most of them release and dependency automation, 12 February 2026 – 22 December 2026"
tests: "1,274 pytest functions in 23,450 lines, plus nine offline eval runners under evals/"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "a subject-scoped recall must not return another subject's row or an unattributed row, a wrong-subject forget must leave the row in place, and the current as_of view must not return the superseded value, each after a positive control | tests/test_mn3_subject_enforcement.py:25-44; tests/test_w10_sota_upgrades.py:189-193; tests/temporal/test_queries.py:187-209 | `test_scoped_recall_returns_only_own_subject` captures alice's `us-east-1` row and carol's `eu-central-1` row, both matching `region`, asserts carol's recall contains `eu-central-1` and then that no match contains `us-east-1`; the next case does the same against a NULL-subject row. `operations.forget(db, \"u2\", m2, hard=True)` must return `NOT_FOUND` and u1's `get` must still return the row. `test_update_supersedes_old_row` asserts the current `memories_as_of` view is exactly v2 after an update. CI runs the default pytest selection, which includes all four | the scope cases exercise the CLI core, a path the MCP server never takes; no case searches after an update or delete through `search_memory` and asserts the old value absent, and the `correction_supersede` eval cases assert only that the new value is present"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A memories row of at most 5,000 characters with category, tags, source, a context_type of six kinds, an importance float, a confidence float, an optional subject, and valid_from, valid_to and superseded_by columns; an LLM-extracted entity graph beside it"
  storage: "One SQLite file in WAL mode with an FTS5 index kept by triggers and a sqlite-vec table; one file for the shared default namespace and one per user under subs/ in multi-user mode; optional AES-256-GCM encryption of content, tags, source, subject and hash columns, which empties the FTS index and the graph"
  retrieval: "FTS5 BM25 in phrase, AND, OR tiers fused with sqlite-vec cosine by RRF, weighted with recency half-life, access frequency and importance, then a cross-encoder rerank; current, unarchived rows only"
  write: "Explicit tool calls. add_memory inserts after a non-blocking duplicate warning; capture returns the existing id when word overlap with the top FTS hit reaches 0.92, and otherwise compresses the text through an LLM before inserting. The CLI core refuses four prompt-injection patterns and redacts secrets first"
  update_delete: "Update closes the row with valid_to and superseded_by and inserts a successor under a new id; delete, and the CLI's forget --hard, set valid_to and remove the vector; import with mode replace hard-deletes every row. No tombstone"
  scoping: "Physical in the MCP server: one SQLite file per authenticated namespace in multi mode, one shared file otherwise. The subject column and its predicate exist only on the CLI core, which opens the server's default file unless --db names another, and an omitted subject reads everything"
  integration: "An MCP server over Streamable HTTP or stdio with eleven granular memory tools, a deprecated composite memory tool and a config tool; a Claude Code plugin that connects to a running HTTP instance and whose SessionStart hook prints a nudge; five skills; a mnemo CLI for capture, recall, reflect, fetch, forget, timeline, graph and standing pages"
  background: "Fire-and-forget asyncio tasks per write score importance and extract entities; every hundredth capture triggers an archive sweep by age times one minus importance"
  trust: "None. Importance, context_type and archived_at rank or retire rows; the CLI core writes a confidence of 0.7 for web sources, and no read filters or ranks on it. The CLI core redacts secrets and emails on write and on read"
  strengths: "Supersession in one UPDATE ... RETURNING guarded by valid_to IS NULL, with a race test that fails if the guard is removed; one column tuple shared by export, import and the schema; an embedding-identity stamp that refuses a model change rather than mixing vector spaces"
  risks: "The memory_audit table, the extracted supersedes list, the temporal_supersession settings and the confidence column have no consumer; delete and forget --hard leave the text readable through history and export; capture can swallow a one-word correction as a duplicate; the injection screen and redaction run on the CLI surface only"
---

## 1. Executive Summary

Mnemo is a Python memory server for coding agents: one SQLite file per
namespace, hybrid FTS5 and sqlite-vec retrieval fused by reciprocal rank
fusion, LLM importance scoring and entity extraction in the background, and
an update that supersedes the row instead of overwriting it. The same package
ships a second surface, the `mnemo` CLI over a `mnemo_core` domain layer,
with a `subject` key on rows, secret redaction, a prompt-injection screen,
contradiction hints, a bounded cited reflect, and a `forget` verb.

What is notable is the care in the storage layer. Supersession is one
guarded statement with a race test written to fail if the guard is removed,
a changed embedding model is refused at open rather than silently mixed into
the vector space, and an opt-in at-rest encryption binds every encrypted
value to its row and column.

What is weak is the distance between the documented design and the wired one.
The `memory_audit` table the README advertises has no writer. The extractor's
`supersedes` list is validated and dropped. A deleted memory stays readable
through `history` and `export`, and the CLI's `forget --hard` is the same soft
close under a name that says otherwise. The subject scope, the injection
screen and the redaction all live on the CLI core, and every MCP read and
write skips them.

The MCP server is the primary agent surface: the Claude Code plugin, the
skills and the hooks all address its tools. The CLI core opens the server's
own default store unless `--db` names another, so subject-scoped rows and
unscoped server reads share one file.

One mark: `negative_eval`, on a scoped recall that must not return another
subject's row, a wrong-subject forget that must leave the row in place, and a
current view that must not return a superseded value. Section 9 names the six
withheld.

## 2. Mental Model

A memory is a row of text. It becomes a belief the moment a tool call
inserts it: there is no candidate state, and the model's own `add_memory` or
`capture` is the only gate. It stops being one in four ways.

**Update supersedes.** `update` closes the old row with `valid_to = now` and
`superseded_by` set to the new id, copies every column into a new row, and
carries the vector forward (`src/mnemo/db.py:2053-2185`). Every read path
except `history`, `export`, `archived_memories` and a past `as_of` filters
`valid_to IS NULL`, so the old value leaves search, list and get at once. The
id changes, so an agent holding the old id gets "not found" on its next call.

**Delete soft-closes.** `delete` sets `valid_to` with no forward pointer and
removes the vector (`db.py:2187-2224`). The text stays in the row.
`history_for_entity` deliberately returns closed rows
(`src/mnemo/temporal/queries.py:181-200`), and `export_jsonl` selects every row
with no filter (`db.py:2376-2406`). A memory the agent was asked to forget is
therefore still returned by `memory(action="history")` and by
`export_memories`. The CLI's `mnemo forget --hard` calls the same `delete` and
reports `mode: "hard"`; plain `forget` sets `archived_at` instead
(`src/mnemo_core/operations.py:355-394`).

**Archive retires by arithmetic.** `archive_by_score` sets `archived_at` when
`(days since updated_at / 90) * (1 - importance) > 1` (`db.py:2597-2663`). With
no scoring model configured, importance stays 0.5, so every memory not updated
for 180 days archives at the next sweep, however often it is read. `restore`
clears the flag.

**Capture can decline to write.** The duplicate probe searches the first ten
words with FTS only, then compares word sets of the top hit
(`db.py:2777-2811`). At the 0.92 capture threshold the existing id is returned
and nothing is stored (`src/mnemo/capture.py:129-149`). A correction that
changes one word in a sentence of thirteen or more distinct words clears that
threshold, so it is reported as `deduplicated` and the old text stays live.
This was read, not reproduced.

The CLI core has no update. Its corrections are new captures, and both
versions stay retrievable; `capture` returns the live rows that
`detect_contradictions` matched by negation cues and keyword overlap
(`db.py:2261-2343`), writes the new row anyway, and changes nothing about the
old ones.

```mermaid
%% caption: how a mnemo memory is admitted, the four ways it leaves the live set, and which reads still see it afterwards
flowchart TD
    A["add_memory<br/>(MCP, no subject)"] --> LIVE
    C["memory capture"] --> DUP{"word overlap with top<br/>FTS hit at least 0.92?"}
    DUP -- "yes" --> SAME["existing id returned,<br/>nothing written"]
    DUP -- "no" --> CMP["LLM compression<br/>when a chat cell is set"] --> LIVE
    K["mnemo capture --subject s<br/>(CLI core)"] --> INJ{"injection<br/>pattern?"}
    INJ -- "yes" --> REF["refused,<br/>nothing written"]
    INJ -- "no" --> RED["redact, list<br/>contradictions"] --> LIVE
    LIVE["live row<br/>valid_to NULL, archived_at NULL"]
    LIVE -- "update" --> SUP["closed row<br/>superseded_by = new id"]
    SUP --> NEW["successor row<br/>under a new id"]
    LIVE -- "delete,<br/>forget --hard" --> DEL["closed row<br/>text kept, vector removed"]
    LIVE -- "every 100th capture:<br/>age/90 x (1 - importance) > 1;<br/>forget" --> ARC["archived_at set"]
    ARC -- "restore" --> LIVE
    LIVE --> R1["search, list, get,<br/>as_of now, entity_search"]
    SUP --> R2["history, past as_of,<br/>export"]
    DEL --> R2
    ARC --> R3["archived_memories,<br/>search include_archived"]
```

## 3. Architecture

Two entry points share one storage class. `n24q02m-mnemo`, with `mnemo-mcp`
kept as an alias, runs `mnemo.cli:main`: bare, it serves Streamable HTTP under
uvicorn behind hull's authentication middleware, and `n24q02m-mnemo mcp`
serves stdio (`src/mnemo/server.py:2376-2441`; `src/mnemo/cli.py:131-136`).
`mnemo` and `mnemo-pilot` run `mnemo_cli.__main__:main`, a one-shot CLI that
opens a `MemoryDB` with `embedding_dims=0`, so the CLI path is FTS-only. Its
`--db` is optional and defaults to `Settings().get_db_path()`, the same
`~/.n24q02m/mnemo/memories.db` the server opens for the default namespace
(`src/mnemo_cli/__main__.py:188-195`; `src/mnemo/config.py:135-139`;
`pyproject.toml:75-79`).

**Storage.** `MemoryDB` (`src/mnemo/db.py`) opens SQLite in WAL mode, creates
`memories`, an external-content FTS5 index kept by three triggers, a
`memories_vec` sqlite-vec table, the entity graph (`memory_entities`,
`memory_edges`, `memory_entity_links`), a legacy `archived_memories` table and
`store_meta`, then runs Alembic to head after copying the file aside
(`db.py:844-869`, `:2830-2908`). Setup is serialised across processes by a
lock file beside the store (`db.py:52`). One tuple, `MEMORY_COLUMNS`, drives
export and import, and its comment names the defect it replaced: three
hand-written column lists that let an export–import round trip drop ten
columns and report success (`db.py:63-101`).

**Encryption at rest.** Off by default. With a key set, `content`, `tags`,
`source`, `text_raw`, `subject` and `commit_sha` hold `enc:v1:` AES-256-GCM
values bound to the row id and column, so a value moved to another row fails
to decrypt; other columns stay plaintext for SQL filtering (`db.py:247-261`).
The FTS index and the three graph tables stay empty in an encrypted store, so
keyword search becomes a scan of decrypted candidates
(`src/mnemo/keyword_scan.py`) and the entity tools return nothing. Guard
triggers refuse a plaintext write into an encrypted store. `n24q02m-mnemo
encrypt` and `decrypt` rewrite a store offline, and the module docstring lists
the plaintext copies an operator must delete afterwards
(`src/mnemo/store_encryption.py:1-28`).

**Namespaces.** The server opens `~/.n24q02m/mnemo/memories.db` for the
`default` namespace and, in `multi` auth mode, a separate
`~/.n24q02m/mnemo/subs/<namespace>/memories.db` per user, cached per process
(`server.py:384-432`; `src/mnemo/runtime.py:137-147`). Which namespace a
request gets is `current_sub()` from the `n24q02m-hull` 0.15.3 dependency,
which was not read here; the server's own docstring gives the root store to
the shared default namespace and per-user stores to `multi` mode only
(`server.py:266-269`). A multi-user caller's `memory_stats` omits the host
path (`server.py:1041-1057`).

**Background work.** Each `add` and each new `capture` spawns an unawaited
asyncio task that scores importance and extracts entities through the
configured chat cell (`server.py:638`, `:643-713`). A task in flight when the
process stops is lost. Every hundredth capture in a process schedules an
archive sweep on the caller's store (`server.py:1206-1218`).

**Models.** Embedding, rerank, chat and importance each resolve to a provider
cell in `~/.n24q02m/mnemo/config.toml`, with keys rotated through hull key
pools (`src/mnemo/keys.py`); an empty embedding or rerank chain selects local
Qwen3 models through the `fastretrieval` dependency. `MemoryDB` stamps the
embedding model and dimension into `store_meta` and raises
`EmbeddingModelMismatch` when they change, unless `REINDEX_ON_MODEL_CHANGE`
drops the vectors for a rebuild (`db.py:907-996`).

### Deployment and ergonomics

One Python process and one SQLite file. No API key is needed to store or
search; the first local-embedding run downloads a model of roughly 570 MB.
Compression, importance scoring, entity extraction and consolidation need a
chat cell and degrade to verbatim storage, 0.5 importance and no graph without
one. The store is readable with the `sqlite3` shell or `export_memories`,
unless it is encrypted.

The Claude Code plugin manifest starts nothing: it connects to the
Streamable HTTP URL and bearer token the user configures
(`.claude-plugin/plugin.json`), and `server.json` registers the same
`n24q02m-mnemo` package over HTTP. A no-auth server refuses a non-loopback
bind (`server.py:2399-2404`).

The passport sync to S3 and Google Drive and the Cloudflare D1 backend are
marked removed in `docs/ARCHITECTURE.md`, and no Python under `src/`
implements either. What remains is a `sync_state` table from migration
`mem_002` and a `getattr(conn, "sub", None)` branch in the graph helpers that
targets a `sub` column the SQLite schema does not have (`src/mnemo/graph.py:263`).

## 4. Essential Implementation Paths

**Add.** `add_memory` → `_handle_add` (`server.py:567-641`): `check_duplicate`
at `DEDUP_THRESHOLD` 0.9 attaches a warning and never blocks, `_embed` with a
45-second deadline that degrades to FTS on a transient error and raises on a
permanent one (`:504-566`), `MemoryDB.add` (`db.py:1251-1307`), then the
enrichment task.

**Capture.** `memory(action="capture")` → `_handle_capture`
(`server.py:1119-1237`) → `capture.capture` (`capture.py:81-187`): validate the
six `context_type` values, run the 0.92 duplicate probe, `compression.compress`
(an awaited LLM call targeting a third of the tokens, original kept in
`text_raw`; `src/mnemo/compression.py:97-171`), then `add_with_context_type`
(`db.py:1309-1443`).

**Search.** `search_memory` → `_handle_search` (`server.py:714-866`) →
`MemoryDB.search` (`db.py:1445-1619`). FTS5 runs the phrase, AND and OR tiers
in order and stops at the first that returns rows (`db.py:193-216`,
`:1667-1759`); sqlite-vec runs over the same filter set; `_compute_hybrid_scores`
fuses by RRF with k = 60 and weights (`db.py:1875-1951`). With a reranker
active the server asks for a pool of at least 50 and reranks to `limit`
(`server.py:761-775`).

**Graph boost.** After ranking, `find_related_memory_ids` walks two hops from
the top hit and sets `graph_related: true` on results that share an entity
(`server.py:812-828`). It changes no score or order.

**List, get, as_of, entity_search, history.** `list_memories`
(`db.py:1969-2025`), `get` (`:2027-2051`), and `entity_search`,
`memories_as_of` and `history_for_entity` (`temporal/queries.py:18-238`). The
last three are reachable from the MCP server only through the deprecated
composite `memory` tool (`server.py:1689-1901`).

**Update and delete.** Section 2. `update_memory` re-embeds new content before
the supersede and re-runs enrichment on the new id (`server.py:898-967`).

**Import.** `import_memories` → `import_jsonl` (`db.py:2526-2555`). Mode
`replace` runs `DELETE FROM memories` before parsing (`:2431-2437`), the one
hard delete in the tree, on a tool annotated `destructive_hint=False`
(`server.py:1591-1610`).

**CLI core.** `operations.capture` refuses text matching one of four
injection patterns, redacts, collects contradictions, calls `store.add` with
the subject, and writes `confidence` 0.7 when the source is a URL or `web`
(`src/mnemo_core/operations.py:30-85`; `src/mnemo_core/defense.py:96-167`).
`recall`, `fetch`, `reflect`, `forget` and `timeline` pass `subject` to the
store and redact again on the way out (`operations.py:88-437`). `recall` first
rewrites the query: pronouns resolved from caller-supplied context, an
English–Vietnamese alternative, and a time window parsed from phrases such as
"last 7 days" (`src/mnemo_core/rewrite.py`). Standing pages store a reflect
answer with the source ids and content hashes it cited, and a read reports
`fresh`, `stale:content_changed` or `stale:source_missing` without recomputing
(`src/mnemo_core/standing.py:113-230`).

## 5. Memory Data Model

| Column | Writer | Notes |
| --- | --- | --- |
| `id` | `uuid4().hex` | changes on every update |
| `content`, `text_raw` | add, capture, compress | `text_raw` holds the uncompressed original |
| `category`, `tags`, `source` | caller | free text; tags a JSON array |
| `context_type` | capture | one of six; `add` leaves the default `conversation` |
| `importance` | background scorer, caller | 0.5 when no scorer is configured |
| `confidence` | CLI core capture | 1.0 by default, 0.7 for a web source; migration `mem_007` |
| `access_count`, `last_accessed` | every search | see section 6 |
| `archived_at` | archive sweep, CLI forget | cleared by restore |
| `valid_from`, `valid_to`, `superseded_by` | update, delete | the store clock at the moment of the write |
| `commit_sha` | migration backfill only | sha256 of content for pre-migration rows; reset to NULL on update |
| `subject` | CLI core capture only | NULL for every MCP write |

**Scope is the file.** The MCP server never writes or reads `subject`; its
boundary is which SQLite file `_resolve_state` opens. Outside `multi` mode
that is one file for every caller.

**Time is one axis.** `valid_from` and `valid_to` are both stamped from the
store's clock at the moment of the write (`db.py:814-820`); the clock is
injectable for evals, and no caller can say when a fact became true.
`memories_as_of` therefore answers what the store held at a time, not what
was true then. `memory_edges` carries its own `valid_from` and `valid_to`, and
nothing in `src/` writes `valid_to` there.

**Declared and unwired.**

- `memory_audit`, with `memory_id`, `prev_state_hash`, `new_state_hash`,
  `operation`, `commit_sha` and `occurred_at`, is created by migration `mem_003`
  (`src/mnemo/alembic/versions/mem_003_temporal.py:227-251`). No statement in
  `src/` inserts into it. The README's comparison table lists *"Audit trail
  with state hashes"* as present, `SECURITY.md` says nothing writes to it yet,
  and the `knowledge-audit` skill's gap query would return every memory in the
  store.
- `temporal.extract` asks the model for a `supersedes` list of old fact ids
  with confidences, validates it and returns it
  (`src/mnemo/temporal/extract.py:56-66`, `:122-136`, `:184`). The prompt
  supplies no existing ids, and `store_kg_with_memory_id` ignores the key.
- `temporal_supersession_enabled` and `temporal_supersession_threshold`
  (`src/mnemo/config.py:130-131`) are read only by tests.
- `resolve_entity`, the embedding-KNN entity merge the README describes, is
  called only from tests; production writes use `graph.upsert_entities`.
- `confidence` is written by the CLI core and returned in compact search
  results (`server.py:840`). No search, filter or ranking reads it.

## 6. Retrieval Mechanics

Retrieval is tool-mediated. Nothing is injected automatically: the
SessionStart hook prints a paragraph telling the agent to invoke the
`recall-context` skill or call `memory(action="search")`, and queries nothing
(`hooks/session-start.py:21-28`).

**Ranking.** With vectors, each candidate's RRF score over the FTS and vector
orders is normalised, weighted 0.7 against recency 0.2 (half-life 7 days on
`updated_at`) and access frequency 0.1, then multiplied by `1 + importance`.
Without vectors, normalised BM25 takes 0.6 and recency 0.3. A configured
reranker then reorders the pool and its order is final.

**Access counts are inflated by the rerank pool.** `MemoryDB.search` updates
`access_count` and `last_accessed` for every row it returns, and when the server
passes `candidate_pool` it returns the whole pool, at least 50 rows, before
the reranker cuts it to `limit` (`db.py:1602-1609`). The comment beside that
code says the opposite. Frequency carries 0.1 of the base score, so borderline
matches gain rank from having been candidates. The CLI core's contradiction
probe runs `search` too, so every capture counts as an access for up to ten
rows.

**Filters.** `category`, `tags`, `context_type`, `since`, `until`,
`min_importance` and `include_archived` reach `search` through the composite
tool; the granular `search_memory` exposes only `category`, `tags`, `limit` and
`compact` (`server.py:1494-1502`). Results are capped at 100 and contents are
returned in full, up to 5,000 characters each, unless `compact` cuts them to a
120-character snippet.

**Tiered FTS widens within the filter.** If the phrase and AND tiers return
nothing, the OR tier matches any one word. Each tier carries the same filter
fragment, so widening never crosses archive, supersession or subject
(`db.py:1621-1664`).

## 7. Write Mechanics

Writes are explicit. The tool descriptions and the server instructions tell the
model to save preferences, decisions and corrections proactively, and to search
before adding.

**Deduplication is lexical in both paths.** The README and the `capture`
docstring call it embedding-based. `check_duplicate` calls `search` with no
embedding, so the probe is FTS over the first ten words, scored by word-set
overlap divided by the larger set (`db.py:2777-2811`). `add` warns at 0.7 and
0.9 and inserts anyway; `capture` returns the existing id at 0.92.

**Model-generated text is stored as written on the MCP path.** The extraction
and importance prompts wrap content in `<untrusted_memory_content>` and tell
the model not to follow instructions inside it (`src/mnemo/graph.py:45-206`).
Nothing screens what the agent itself saves through `add_memory`, `capture` or
`update_memory`; the 5,000-character cap is the only content limit there. The
CLI core re-declares the cap as 20,000 under a comment saying it mirrors
`db.py`, so the storage layer's check is the one that fires.

**Screening and redaction exist on one surface.** `evaluate_poison_risk`
refuses a capture that matches an instruction-override, system-prompt,
exfiltration or hidden-comment pattern in English or Vietnamese, and
`redact` replaces AWS, GitHub, Anthropic, Slack and bearer tokens, emails and
Vietnamese phone numbers with a `[REDACTED:kind]` marker on capture and again
on every read the core serves (`src/mnemo_core/defense.py:18-167`). No module
under `src/mnemo/` calls either, so MCP writes, searches and exports carry
both kinds of text verbatim.

### Operational cost

- `add` blocks on the duplicate probe and one embedding call bounded at 45
  seconds; importance and extraction run after the reply.
- `capture` also blocks on the compression call when a chat cell is configured.
- A new memory is searchable by FTS on commit, by vector when its embedding
  was computed before the insert, and in the graph after the background task.
- The archive sweep is one `UPDATE` over the whole table every hundredth
  capture; no pass re-reads content.
- In an encrypted store every keyword search decrypts the filtered candidate
  rows, so its cost grows with the store.
- Nothing is injected per turn; a search returns at most `limit` full rows.

## 8. Agent Integration

The MCP server registers eleven granular memory tools — `add_memory`,
`search_memory`, `list_memories`, `update_memory`, `delete_memory`,
`export_memories`, `import_memories`, `memory_stats`, `restore_memory`,
`archived_memories`, `consolidate_memories` — plus the deprecated composite
`memory` tool and `config` (`server.py:1457-1975`). Seven actions — `capture`,
`archive_now`, `as_of`, `compress`, `entity_search`, `entity_graph`,
`history` — exist only on the composite tool, which attaches a deprecation
notice to every response.

The plugin adds a SessionStart nudge, an opt-in PostToolUse hint when a
decision-like file is edited (`hooks/post-tool-use.py`), and five skills:
`recall-context`, `memory-commit`, `session-handoff`, `temporal-query` and
`knowledge-audit`, whose SHA-256 digests are pinned in
`skills/skills.digest.json`.

The agent holds every verb, including bulk replace. `consolidate_memories`
returns an LLM summary and a note to *"Review the summary and use add/delete to
apply changes"* (`server.py:1444`); the agent that receives it holds both
verbs.

## 9. Reliability, Safety, and Trust

**The supersede path is the strongest code here.** Closing the predecessor and
reading it back is one `UPDATE … WHERE valid_to IS NULL RETURNING *`, every exit
path rolls back, and a zero-row match rolls back explicitly because pysqlite
opens a write transaction even then (`db.py:2096-2182`). In an encrypted store
the predecessor is decrypted and the successor re-encrypted under its own id.
The tests reproduce each failure the comments name (section 10).

**Forgetting is incomplete.** A deleted row keeps its text, and two agent
tools return it. `forget --hard` on the CLI does the same thing. Archived rows
remain in `export`. The only path that removes text is `import_memories` in
`replace` mode, which removes everything.

**Multi-user isolation is a file boundary.** Two `multi` users read different
SQLite files. In the other modes every caller shares one file and one
namespace.

**No provenance on the MCP path.** `source` is a free string the agent may
omit, `subject` is never set, and nothing records which session or model wrote
a row.

Capability marks:

- `negative_eval` — awarded; evidence in section 10.
- `tombstone` — delete closes a row by id. `standing_invalidate` writes a page
  it calls a tombstone, keyed on a standing-question key, which hides a cached
  answer until the next refresh (`standing.py:150-171`). Nothing keyed on a
  rejected value prevents it being captured again.
- `trust_state` — no epistemic status. `archived_at` filters reads, but it is
  set by age, importance or `forget` and says nothing about whether a memory
  is believed; `importance` and `context_type` rank and label; `confidence` is
  a score that no read consults; a contradiction is reported to the caller and
  recorded nowhere.
- `bitemporal` — one time axis, stamped at write; section 5.
- `scope_enforced` — withheld. The CLI core applies `subject = ?` on search,
  get, delete and archive (`db.py:1657-1662`, `:2041-2049`, `:2199-2201`), and
  passing no subject reads every row, which is what the README's examples do.
  Every MCP read over the same store passes no subject, and `list_memories`,
  `memories_as_of`, `entity_search` and `history_for_entity` take no subject
  parameter. The server's isolation is a physical file per namespace.
- `audit_log` — `memory_audit` has no writer; the `[AUDIT]` lines go to the
  loguru process log, not the store.
- `human_review` — no queue. Consolidation hands its proposal to the agent that
  holds add and delete.

## 10. Tests, Evals, and Benchmarks

Nothing was built or run for this report; everything below is from reading the
tests and committed eval output at the pin. CI runs the default selection
under coverage (`.github/workflows/ci.yml:153-157`), with a 95 per cent floor
(`pyproject.toml:197`); `addopts` deselects the `integration`, `live`, `full`
and `e2e` markers (`pyproject.toml:139`).

**The negative cases.** `test_scoped_recall_returns_only_own_subject` stores two
rows that both match `region`, asserts carol's recall contains her row, then
asserts alice's is absent (`tests/test_mn3_subject_enforcement.py:25-33`).
`test_legacy_null_subject_rows_invisible_to_scoped_probe` does the same against
an unattributed row (`:36-44`), and a scoped fetch of another subject's id must
return `NOT_FOUND` (`:80-90`). A `forget --hard` by subject `u2` of u1's row
must return `NOT_FOUND`, and u1's `get` must still return it
(`tests/test_w10_sota_upgrades.py:189-193`). `test_update_supersedes_old_row`
asserts the current `as_of` view is exactly v2 and a view before the update
exactly v1 (`tests/temporal/test_queries.py:187-209`).
`test_search_excludes_archived_default` asserts an archived row is absent and a
kept one present (`tests/test_archive.py:169-180`). Every one asserts the
included case, so an empty result fails.

**What they do not cover.** The scope cases run on the CLI core. No case found
searches through `search_memory` or `get` after an update or delete and asserts
the old value absent. The hard-forget case asserts only that `get` returns
nothing afterwards, which the soft close satisfies with the text still in the
row. The eval corpus's two `correction_supersede` cases assert only that the
new value appears, which the CLI core satisfies with both versions returned.

**Tests built to fail.** `tests/test_db_update_atomicity.py` reproduces a failed
successor insert, an update of an unknown id that would hold the write lock,
and a competing writer that closes the row first; the third asserts one live
row and an intact chain, and its docstring says deleting `AND valid_to IS NULL`
must make it fail (`:167-238`).

**Evals.** `evals/` holds nine deterministic runners with committed output,
each asserted by a test or a baseline: MN-1 recall over thirteen cases in
English and Vietnamese with two leak probes, MN-2 redaction and injection,
MN-4 reflect with and without a paid provider, MN-5 standing pages, MN-6
multilingual recall, a 500-turn compression and compact-disclosure run, and
retrieval over LoCoMo and LongMemEval. All run through the CLI core with
`embedding_dims=0`, so none measures vector search, reranking or the MCP
path.

**Committed benchmark output.** The LoCoMo report gives Recall@5 0.545 over 1,536 questions
with the adversarial category excluded
(`evals/locomo_retrieval_report.json`). The LongMemEval report gives Recall@5
0.870 on the `oracle` variant, which supplies only each question's evidence
sessions, with every question under its own subject
(`evals/longmemeval_retrieval_report.json`;
`evals/run_longmemeval_retrieval.py:131`). The compression run's committed
ratio is 1.000, measured with compression off. The MN-1 runner's comment says
leakage is *"expected and recorded, not scored"*, while its report computes
`subject_scoping_enforced` and the test asserts it true
(`evals/run_mn1.py:64-67`, `:138`; `tests/test_mn1_eval.py:44`). No paper or
citation block is in the tree.

## 11. For Your Own Build

### Steal

- **Supersede in one guarded statement.** An `UPDATE` that sets `valid_to` and
  `superseded_by` only `WHERE valid_to IS NULL`, with `RETURNING *`, makes the
  check and the close atomic, and the loser of a race falls into not-found.
- **Write the race test so removing the guard fails it.** Fire a competing
  writer from inside the first writer's connection and assert one live row.
- **Stamp the embedding identity and refuse a mismatch.** A model or dimension
  change that silently mixes vector spaces corrupts every similarity score;
  refusing at open, with an explicit reindex switch, costs one table.
- **Keep one column list for every serializer.** Export and import share
  `MEMORY_COLUMNS`, so a migration that adds a column is carried by both or by
  neither.
- **Bind each encrypted value to its row and column.** Using the id and column
  name as associated data makes a value copied into another row fail to
  decrypt instead of reading as that row's content.
- **Cache a derived answer with the hashes of its sources.** Standing pages make
  staleness a deterministic read rather than a recompute.

### Avoid

- **Soft delete that a read tool still returns.** If `delete` keeps the text for
  history, every read that includes closed rows becomes a way to recall what the
  user asked to forget. Decide which reads may see it, and test that the others
  cannot.
- **A verb named hard that is soft.** `forget --hard` reports `mode: "hard"`
  over a row whose text is still exported.
- **Lexical overlap as a gate that discards writes.** A word-set ratio cannot
  tell a paraphrase from a one-word correction; a threshold that returns the old
  id silently drops exactly the edits that matter most.
- **A schema advertised as a feature before it has a writer.** An audit table
  with no inserts reads, from outside, as an audit trail; a confidence column
  nothing reads is a score that changes no answer.
- **Defences on one surface of a shared store.** A subject key, an injection
  screen and a redactor that one entry point applies and the other ignores
  protect nothing once both open the same file.

### Fit

This suits a single developer who wants a local MCP memory with good hybrid
recall, careful SQLite handling, optional encryption at rest and no services
to run, and who treats delete as hide rather than erase. It does not suit
anyone who needs to show that a memory was forgotten, who changed it, or that
one agent cannot read another's rows in a shared-token deployment.

## 12. Open Questions

- Will the MCP server's reads take a subject, given that the CLI core writes
  subject-scoped rows into the server's default file?
- Is the injection screen meant to reach `add_memory` and `capture` on the MCP
  path?
- Does any deployment still write `sync_state`?
- How often does `capture` return `deduplicated` for an edit in practice? The
  probe was read, not exercised.
- Is `memory_audit` meant to be written by a future migration, or dropped?

## Appendix: File Index

- **Storage and schema:** `src/mnemo/db.py`, `src/mnemo/alembic/versions/`
  (`mem_001` to `mem_008`), `src/mnemo/crypto.py`, `src/mnemo/store_encryption.py`,
  `src/mnemo/keyword_scan.py`, `src/mnemo/graph.py`, `src/mnemo/temporal/store.py`.
- **Write path:** `src/mnemo/server.py:567-713`, `:898-1237`;
  `src/mnemo/capture.py`; `src/mnemo/compression.py`;
  `src/mnemo/temporal/extract.py`; `src/mnemo/temporal/resolve.py`.
- **Retrieval:** `src/mnemo/db.py:1445-2051`; `src/mnemo/server.py:714-866`;
  `src/mnemo/temporal/queries.py`; `src/mnemo/reranker.py`.
- **CLI core:** `src/mnemo_core/operations.py`, `standing.py`, `defense.py`,
  `rewrite.py`, `ports.py`; `src/mnemo_cli/__main__.py`; `src/mnemo/pilot_tools.py`.
- **Runtime and auth:** `src/mnemo/runtime.py`, `src/mnemo/config.py`,
  `src/mnemo/cli.py`, `src/mnemo/keys.py`; the `n24q02m-hull` dependency for
  `current_sub()`.
- **Agent integration:** `.claude-plugin/plugin.json`, `hooks/`, `skills/`,
  `server.json`.
- **Tests and evals:** `tests/test_mn3_subject_enforcement.py`,
  `tests/test_w10_sota_upgrades.py`, `tests/temporal/test_queries.py`,
  `tests/test_archive.py`, `tests/test_db_update_atomicity.py`,
  `tests/test_mn1_eval.py`, `evals/run_mn1.py`, `evals/mn1_corpus.json`,
  `evals/run_locomo_retrieval.py`, `evals/run_longmemeval_retrieval.py`.

### Recorded searches

Checked against the checkout at the pinned revision.

- `rg -n 'memory_audit' . --glob '!CHANGELOG.md'` — the migration, its test, the README, `SECURITY.md`, `docs/ARCHITECTURE.md` and the `knowledge-audit` skill; no insert.
- `rg -n 'subject' src/mnemo/server.py src/mnemo/temporal/queries.py` — two unrelated docstring words in `server.py`; in `queries.py` only `build_timeline`, which the CLI core calls.
- `rg -n 'redact|evaluate_poison|scan_prompt' src/mnemo --glob '*.py'` — key-pool redaction in `keys.py` and `exceptions.py` only; no call into `mnemo_core.defense`.
- `rg -n '"supersedes"|get\("supersedes' src` — `temporal/extract.py` only.
- `rg -n 'temporal_supersession' . --glob '!CHANGELOG.md'` — `config.py` and two tests.
- `rg -n 'resolve_entity|find_similar_entity' --glob '!src/mnemo/temporal/resolve.py' --glob '!tests/**' .` — the changelog and `docs/ARCHITECTURE.md`.
- `rg -n 'confidence' src/mnemo/db.py src/mnemo/server.py` — the column list, its default, the encryption comment, `set_confidence` and the compact-result field; no filter or ordering.
- `rg -n -i 'passport|gdrive|google|boto|vectorize' src --glob '*.py'` — the `mem_002` docstring; no implementation.
- `rg -n 'pilot_tools|pilot_capture|pilot_recall' --glob '!tests/**' --glob '!CHANGELOG.md' .` — `src/mnemo/pilot_tools.py` and the layout trees in `CONTRIBUTING.md`, `CLAUDE.md` and `AGENTS.md`; no tool registration.
- `rg -l '\.(update|delete)\(|forget\(' tests | xargs rg -l 'search\(|recall\('` — twelve files; none asserts an updated or deleted value absent from `search`.
- `grep -rliE 'arxiv|bibtex|@article|@misc|doi\.org' . --exclude-dir=.git` — no match, and no `CITATION.cff`.

## History

**2026-12-22** — [`82a0641b20c3c3e53c7cdc9180e145023047abc0`](https://github.com/n24q02m/mnemo/commit/82a0641b20c3c3e53c7cdc9180e145023047abc0) — re-read 232 commits on; marks unchanged. The distribution was renamed `n24q02m-mnemo` on 31 October and the store moved to `~/.n24q02m/mnemo/`. Stale claims corrected: the plugin manifest connects to a configured HTTP instance and a stdio server exists again ([section 3](#3-architecture)); the passport-bootstrap skill is gone. New and described: opt-in at-rest encryption, a CLI injection screen, contradiction hints, a `confidence` column no read consults, `forget` whose `--hard` mode is the same soft close, the CLI defaulting to the server's own store, and committed LoCoMo and LongMemEval retrieval results ([section 10](#10-tests-evals-and-benchmarks)). The negative-eval evidence gains a wrong-subject forget case. Screened first: five auto-run surfaces, three dependency files inside the cooldown, one unlocked legacy shim manifest. Nothing installed, built or run.

**2026-10-03** — [`3086abf90a96578ecff431ea1735ed5d1187ce34`](https://github.com/n24q02m/mnemo/commit/3086abf90a96578ecff431ea1735ed5d1187ce34) — first reading, at the head of `main`, a commit dated 3 October 2026; the repository was `n24q02m/mnemo-mcp` until 13 September 2026. One mark, `negative_eval`. Screened before reading: five auto-run surfaces (`.claude-plugin/`, `hooks/` and its `hooks.json`, whose two scripts only print text, and `server.json` and `smithery.yaml` launching through `uvx`), one build-time execution point (`tests/conftest.py`, a network guard), and four dependency files inside the cooldown. Every file in a depth-1 clone dates to the tip; there is no unpinned surface, and `AGENTS.md` and `CLAUDE.md` were recorded as data. hull-core's auth modules were read at its pinned revision through the GitHub API. Nothing installed, built or run.
