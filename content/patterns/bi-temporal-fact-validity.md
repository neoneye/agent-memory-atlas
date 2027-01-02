---
title: Bi-Temporal Fact Validity
eyebrow: Pattern · Time
description: Track when a fact was true separately from when the memory system learned, changed, or expired it.
root: ../..
page_kind: pattern
stance: reporting
---

## Intent

Represent changing facts and backfilled history without overwriting the past or confusing event time with ingestion time.

## The problem

A memory system usually has at least two clocks:

- the time an event happened or a fact was true;
- the time the system received, stored, corrected, or deleted that information.

Collapsing them into one timestamp breaks questions such as “Where did Alice work last year?” A backfilled event appears new, and a corrected fact may erase the state that was valid earlier.

## The pattern

Give facts an application-time interval and a system-time lifecycle:

```text
fact
  valid_at    ───────────── invalid_at
  created_at  ───────────── expired_at
```

When a new fact supersedes an old one:

1. Keep the source event for both facts.
2. Set the new fact's real-world `valid_at`.
3. Close the old fact's `invalid_at` at the appropriate event boundary.
4. Record when the system made that change through `created_at`/`expired_at`.
5. Query against the clock appropriate to the question.

Do not silently hard-delete the older edge merely because it is no longer current.

```mermaid
%% caption: a superseding fact closes the predecessor's validity at the event boundary instead of deleting it, so an as-of query resolves to a different row than a query about now
flowchart TD
    Ev["source event"] --> F1["fact: lives<br/>in Berlin"]
    Ev2["later<br/>source<br/>event"] --> F2["fact: lives<br/>in Lisbon"]
    F2 --> C["close F1.invalid_at<br/>at the event boundary"]
    C --> F1
    Q1["as of<br/>last March"] --> F1
    Q2["as<br/>of<br/>now"] --> F2
    F1 -. "retained, not deleted" .- H["history"]
```

Two clocks, two questions. *What was true then* reads application time;
*what did we believe then* reads system time.

## Why it works

The graph can answer current-state and historical questions from the same records. Backfilled information stays ordered by event time even though it was ingested later. Corrections become inspectable state transitions rather than destructive rewrites.

## Tradeoffs

- Date extraction may be uncertain or absent.
- Overlapping intervals need explicit policy.
- Entity resolution mistakes can invalidate the wrong fact.
- Queries and indexes become more complex.
- “Unknown end date” must remain different from “still true”.
- System-time retention may conflict with privacy deletion requirements.

Temporal precision is not truth. Store the evidence and confidence behind inferred dates.

## Cost to adopt

**Build:** two time dimensions on the record, interval-closing instead of
overwriting, and an as-of parameter on the read path.

**Forces elsewhere:** every query must now say *when*, and defaults become
load-bearing. Extraction has to produce validity times, which usually means
asking a model for a date and inheriting its mistakes.

**Ongoing:** interval arithmetic accumulates edge cases — open intervals,
overlapping updates, corrections to the validity time itself.

**Skip it if** your facts do not change on a timeline anyone will ask about.
Most personal preferences do not need as-of queries.

## Seen in the atlas

### Read these first

- [Graphiti](../../systems/graphiti/) — both clocks on graph edges, a fact ended by closing its interval, and the engine several other entries wrap.
- [Gini](../../systems/gini-agent/) — the smallest version that works: three columns on an SQLite row and a recall channel that joins only when the query names a time.
- [CtxVault](../../systems/ctxvault/) — separates the two ways a statement stops, closing the valid window for an invalidation and the transaction window for a revision.
- [Remembra](../../systems/remembra/) — the instructive failure: its memory rows carry the mark's columns and the as-of recall is a record-time query under a valid-time name.

### Every instance

[NornicDB](../../systems/nornicdb/#6-retrieval-mechanics) shows why a migration test should delete a fact. The deprecated interval form of `db.temporal.asOf` can recover it at a saved commit while holding the validity date fixed. The query form checks that the same identity survives today. Even recreating the ID leaves the old traversal empty.

[AgenticOS](../../systems/agenticos/#6-retrieval-mechanics) tests both clocks by holding the event date fixed. A correction empties the old interval and writes a replacement over its former extent. Searching with an earlier `known_at` selects the revision preserving the old end and status. The headcount fixture requires 20 before the correction, 22 after it and an empty answer in the gap before the next observation. An undated start qualifies for present recall but fails the dated predicate.

The `bitemporal` mark asks only that validity time be tracked separately from
record time; this pattern also asks that a read path query it, so a carrier of
the mark is not necessarily an instance of the pattern.

[Graphiti](../../systems/graphiti/) puts both axes on graph edges — each edge carries
transaction time and real-world validity, and a fact is invalidated by
closing an interval rather than erasing history.

**You do not need a graph database for this.**

[Gini](../../systems/gini-agent/) gets most of the value from three columns on an
ordinary SQLite row:

```sql
occurred_start TEXT, occurred_end TEXT,   -- when it was true
mentioned_at   TEXT NOT NULL             -- when it was said
```

Its temporal recall channel parses a query for an absolute or relative range and
matches units whose occurred window overlaps it — and only participates when the
query actually contains a temporal expression, so it does not dilute fusion
elsewhere. A memory recorded on Friday about Tuesday's deploy answers a question
about Tuesday.

[GENOME](../../systems/genome/) writes the interval arithmetic down in the
docstring, which is the part that is easy to leave implicit and get wrong
once. `facts_valid_at(entity, T)` returns facts where
`valid_from <= T < valid_until`, and the docstring names the convention — SQL:2011
application-time periods, `valid_from` inclusive, `valid_until` exclusive — then
states the consequence a caller would otherwise have to discover: *"Querying at
exactly valid_until returns the SUCCESSOR fact, not this one."* Supersession
closes the predecessor's interval rather than overwriting the row, so the period
during which the wrong value was in force stays answerable. It also stores facts
as ordinary memory records tagged by operator rather than in a dedicated table,
and says what that buys: scope isolation, cascade delete, embedding and search,
and parent-filtered retrieval, all inherited rather than re-implemented beside a
second schema. A `believed_by` field on each fact makes two agents'
contradictory beliefs about one entity representable instead of a
last-writer-wins collision — the axis this page does not otherwise cover.

[Atomic Agent](../../systems/atomic-agent/) is the near miss, and it is a useful
one because the columns are all present. `profile_facts` carries `valid_from`,
`created_at` and `updated_at` beside a `supersedes`/`superseded_by` chain under a
partial unique index, and the legacy retrofit is documented
(`valid_from = legacy.updated_at`). All three are written with the same `now` on
every insert, and the code says so — `updatedAt` is *"identical to `validFrom`
because every write creates a fresh row"*, and `created_at` is *"copied from
`valid_from` on a fresh row"*, kept so a later phase can stamp vote timestamps
without another migration. No read in `src/` takes a time argument. That is version history on one
clock: it answers *what did this key hold before*, and not *what did this store
believe on a given date*, which is what makes the pair of columns a plan rather
than a second axis.

[MagiCore](../../systems/magicore/) puts the instant form in a .NET library: `reference_time`
in a memory's metadata beside `CreatedAt` and `UpdatedAt`, a range filter applied before
ranking, a dedup key that includes the instant so one sentence at two dates is two rows,
and a deterministic interpreter that turns an ISO date, a year or *last month* into a
range with a confidence and gives up below a threshold —
`TemporalSearchFailsOpenWhenInterpretationConfidenceIsLow` asserts a vague question
returns both memories rather than the wrong one. Its record axis is queryable too:
`GetAllAtAsync` replays the history to a timestamp. What it lacks is the end of the
interval, so the period a fact held is recoverable only from the record-time history of
its supersession — Gini's `occurred_end` and GENOME's `valid_until` are the missing
column.

[Hindsight](../../systems/hindsight/) extracts temporal spans alongside facts.
[MetaClaw](../../systems/metaclaw/) and
[Redis Agent Memory Server](../../systems/redis-agent-memory-server/) carry
`expires_at` and TTL, which is validity's poorer relative: an expiry says when to
stop believing something but not when it was true.

[Helm](../../systems/helm/) is the near-miss worth checking your own schema
against. It has `valid_from` and `expired_at` on the fact row, a `history <key>`
verb that orders by `valid_from DESC`, and correction that stamps the old row
rather than erasing it — every structural piece of this pattern. And it is not
bi-temporal, because `valid_from` is only ever written as the insert timestamp or
backfilled to `created`. No writer anywhere in the repository can set it to
anything else, so validity time is record time under a second name, and the
history the verb returns is a list of *when the system changed its mind*, never
of when anything was true.

The diagnostic generalizes past this one repository, because the columns are the
easy part and are usually the part that gets built: ask whether any caller can
land a fact whose validity **precedes its own row**. If a backfill cannot express
"this was true from March, and I am only learning it now", the second time
dimension is decorative no matter what the column is called.

[witness](../../systems/witness/) fails that diagnostic in its most instructive form: it computes the evidence time and never writes it. Every facet version carries `valid_from`, `valid_to` and `recorded_at`, and all six writers set the first and the last from the same `nowStr` (`internal/distill/reviewer.go:326`, `internal/distill/compact.go:928`); the struct's comment says *"review time, not content ts"* (`internal/store/types.go:108`). The source dates sit one layer down on the observations a version cites. The HTML view derives an arrival from them, and `witness merge` takes their latest as `evidenceTime` (`internal/store/merge.go:1316-1330`), but neither result reaches the version. A corpus spanning two years ingested in one evening therefore opens every facet that evening, and `valid_to` is the review that noticed the change.

[Midas](../../systems/midas/) implements the smallest version that still answers
the question. A retired belief keeps `superseded_at` in its metadata, `created_at`
is caller-supplied so importers set it from the source turn, and `recall(as_of=)`
walks the supersession chain to the version whose window contains the timestamp.
`tests/test_bitemporal.py` pins it with three sequential launch dates and asserts
that each `as_of` returns the belief that was current then. Two lines of state and
a chain walk, with no graph database.

[ClawMem](../../systems/clawmem/) carries the axis on its triple store rather than
its documents: `entity_triples` holds `valid_from`, `valid_to` and `created_at`, a
new assertion closes the old interval with `UPDATE ... SET valid_to` rather than
overwriting, and the read path filters on the pair — surfaced as an MCP tool whose
description is "what was true about X on date Y?". The uneven coverage is the
sentence worth carrying: validity is tracked for the triples extracted from
documents and not for the documents themselves.

[memory-lancedb-pro](../../systems/memory-lancedb-pro/) separates two things that are
easy to merge — `invalidated_at`, set when another fact supersedes this one, and
`valid_until`, an expiry the fact carried from the start — with
`isMemoryExpired` documented as "separate from `isMemoryActiveAt` (which checks
`invalidated_at` from superseding)". It also refuses to store an incoherent
interval: an `invalidated_at` earlier than `valid_from` is dropped rather than
written.

[MemBukkit](../../systems/membukkit/) is the counterexample worth keeping beside
those, because it has everything this pattern needs except the second axis and
reads as though it has both. A fact carries `timestamp` for when it was true and
`valid_to` for when it stopped being true; `is_active_as_of` filters the evidence
pool by them; `ask(as_of=...)` is a first-class argument on every surface. And
`link_supersessions` sets `valid_to` to **the replacement fact's own timestamp**,
so both ends of the interval sit on the validity axis and no fact row records
when the store learned anything. The store can answer *what was true in May* and
cannot answer *what I believed in May* — which is the question you have when an
agent said something wrong and you are trying to find out whether the memory was
wrong then or the retrieval was. The single-axis version is genuinely useful and
much cheaper; the distinction is worth drawing explicitly, because a reader
comparing feature lists will see `as_of` and `valid_to` and assume the pair.

[Uteke](../../systems/uteke/) puts caller-supplied `valid_from` and `valid_until` in columns on every surface, and its point-in-time read returns rows retired after the instant. The read applies both axes at that one instant — created before it, not deprecated before it, and valid at it (`crates/uteke-core/src/operations/time_travel.rs:164-188`, `crates/uteke-core/src/memory/crud.rs:972-975`) — so "what was true then" and "what did we believe then" are one query, and a fact back-dated before its write cannot be returned for any earlier instant. When the caller sets no end, a deprecation writes its own time into `valid_until`, and a committed test asserts that equality. The project's design note names the valid-time-only query as a follow-up.

[Janus-Graph](../../systems/janus-graph/) is Graphiti seen from a caller, and both of its temporal defects live in the wrapper rather than the engine. It dates every episode by the sweep that processed it — the worker's `reference_time` falls back to now because it reads a `created_at` the queue's claim never sets — so relative dates in a delayed or dead-letter-replayed episode resolve against the wrong day, and no caller can supply the time. And its recall filter is `invalid_at IS NULL`, which keeps closed facts out but also hides a fact whose extracted end date lies in the future; comparing against the query instant is the correct predicate. It still earns the mark, because the engine's edges carry a model-extracted validity that can precede their row, and the wrapper reads that axis on every `search_memory` call.

[Utopia](../../systems/utopia/) puts its discipline on the read side. `valid_from`/`valid_to` carry a precision column *per endpoint*, replacing a single default that made a fact with no date at all look measured to the day, and the end precision admits `unknown`, so *"former CEO"* — an ending stated without a date — is distinguishable from *still holding*. Every read predicate for both axes is assembled in two modules, `world_axis.rs` and `record_axis.rs`, on the stated argument that a defence spread across fifty read sites fails silently when one is missed; both take an instant, and the record axis is reversed for chunks, documents and entity merges as well, so a replay at a past date sees the graph as it stood, merges undone and deleted documents back. The textbook indeterminate-instant trick is explicitly refused: filling `valid_to` with the document's date would put a confident-looking timestamp in a column every reader would have to check the precision of first.

[Spector](../../systems/spector/) carries the mark and shows how the pattern fails at the unit boundary. Its fact rows hold `validFrom`, `validTo` and a millisecond `txTime`, and supersession appends a retraction row rather than overwriting. Every production writer documents or defaults to epoch seconds for valid time, while `TemporalFact.validAtInstant` compares milliseconds, so the lower bound never binds and any finite upper bound excludes the fact at every present-day instant; the display code guesses the unit and the filter does not. Name the unit in the field and test the read with the writer's own values.

[mempalace-code](../../systems/mempalace-code/) is the same schema as
[MemPalace](../../systems/mempalace/) taken down the other branch. Both carry
`valid_from`, `valid_to` and `extracted_at` on a triple; upstream later made the
window half-open and added a `supersede` that closes and opens at one instant,
while the fork, diverged on 7 April 2026, keeps a closed window with a date-only
`valid_to` read as 23:59:59, so an invalidate-and-add on one date leaves both
facts visible on that date. Its miner also closes every triple from a changed
file and re-adds each relation with `valid_from` NULL, so an unchanged fact
gains a closed copy and an open copy that both claim validity from the start.

[engram (NickCirv)](../../systems/engram-nickcirv/) has the column and not the clock. Migration 8 adds `valid_until` and `invalidated_by_commit` to its node table, the Read-path provider and the pre-edit guard both drop a mistake whose `valid_until` has passed, and the changelog describes invalidation when the referenced code is refactored away — but no production path assigns the field, and the tests that exercise the filter set it by hand. Its revert miner's `foundFalseAt` is the same timestamp as `lastVerified`, so the one temporal fact it does record is stored twice rather than on two axes. A validity filter is only as good as its writer; grep for the assignment before trusting the read.

[emem (Vortx AI)](../../systems/vortx-emem/) shows why a transaction-time bound has to read history rather than the current index. Its canonical index holds one fact per address, so the only candidate it offers is the newest, whose record time is later than any past bound, and an as-of query returned nothing at every bound until `resolve_as_of_transaction_time` began resolving each address over the multi-attester history the store already kept. The code comment dates the measurement to 11 August 2026; the fix routes three call sites through one helper so the rule cannot drift between copies.

[Smriti](../../systems/smriti/) shows both halves of the pattern split across a core and an add-on. The core row carries the world interval, and `consolidate` rebuilds the whole chain for a key by event time on every write, so a late report of an earlier fact becomes history instead of the current value (`smriti/consolidation.py:119-146`). The core never reads its own `ingested_at`, though, and its retrieval only sorts superseded facts below current ones; the knowledge axis and the as-of reader live in the enterprise package, whose `fact_validity_history` appends each relink with the time the store learned it, and `facts_asof(world=, known=)` answers "on K, what did we believe about W" in SQL (`enterprise/smriti_enterprise/temporal.py:36-100`).

[local-memory-mcp](../../systems/local-memory-mcp/) carries the three ClawMem columns on its graph observations and answers a narrower question than it advertises. `memory_entity_open({asOf})` filters on `[valid_from, valid_to)` and the server instructions call that *"What did I know at this date?"*. But the moment `memory_observation_supersede` closed an interval is not recorded, so a retroactive `validTo` changes what an earlier as-of call returned, and `valid_from` has no interactive writer — only `memory_import` sets it, and the boundary tests set it by raw SQL. It passes Helm's diagnostic on the end of the interval and on restore, and the whitepaper lists `expired_at` as roadmap.

[Remembra](../../systems/remembra/) has both clocks on its graph edges and one clock on its memories. The entity prompt asks for the dates a relationship started and ended, `_process_entities_for_memory` stores them beside `created_at`, and the relationship-search route and the `relationships_at` MCP tool filter with `is_valid_at(as_of)` (`src/remembra/services/memory.py:1782-1799`, `src/remembra/storage/database.py:3128-3203`). A memory row's `valid_from` is set to the store's clock on both write paths, and `valid_to` to the moment a newer memory superseded it, so its as-of recall is a record-time query under a valid-time name. The helpers that would close a contradicted `WORKS_AT` edge have no caller, and the edge filter never reads `created_at`.

[obsidian-wiki](../../systems/obsidian-wiki/) is the pattern on a Markdown vault with one read path short. `valid_from` and `valid_until` are frontmatter a person or agent writes beside the stamped `created` and `updated`, and `graphrag.query` keeps only pages current at `as_of`, returning a historical hit's `superseded_by` so the model can follow it (`obsidian_wiki/graphrag.py:232-241`, `:626-631`). The structural intents see the whole graph on purpose, since deleting a page breaks the historical pages linking to it. The context pack loads pages without the predicate (`obsidian_wiki/context_pack.py:197-207`), so the same superseded claim drops out of search and arrives in a packed prompt. No skill writes either field, while the ingest skill's own supersession move, `lifecycle: archived`, filters nothing.

[aigent-OS](../../systems/aigent-os/) has the reader and not the writer, and no record axis. `search-vault.js` parses a body line `Valid from X to Y` as whole UTC days and stable-sorts every chunk of an ended note below every current one, refusing to act on an unparseable or impossible date (`daemons/semantic-search/search-vault.js:123`, `:146-176`). The format is stated only in that file's comment, its tests and the eval fixtures. The README's link for the feature leads to a JSON facts ledger no script reads, and the `/supersede` skill corrects by strikethrough, which search ranks as before. The project's harness shows what the reader buys: its eight temporal cases all fail before the demotion landed and all pass after.

[Apache Maka](../../systems/maka/) has the writer and not the reader. The extraction model supplies `eventStartedAt` and `eventEndedAt` with a temporal type, checked by a `CHECK` constraint and stored beside `created_at` and `observed_at` (`packages/storage/src/sqlite-long-term-memory-schema.ts:38-87`). No read path filters, ranks or returns them; the Recall fact projection carries content, kind and `observedAt` only (`packages/runtime-host/src/server/execution-composition.ts:890-894`).

[Particles](../../systems/particles/) gates a world-time start differently from an end. The extractor keeps a `valid_from` only with a parseable date, an `EVENT` or `STATE` kind and a confidence at the floor, and drops the future-date condition its `valid_until` gate applies, so a 2019 start lands on a row asserted today (core `particles/extraction/general.py:3173-3281`). A window query reads it across statuses and closes a retired state at the earliest of its own end, its successor's start and its retirement (`particles/operations/query/window.py:266-321`). It passes the diagnostic on the start and not on the end, since extraction drops a past `valid_until`, and the start is rewritten in place with no history.

[MGI-Mind](../../systems/mgi-mind/) closes a world-time interval only when the successor is dated. `valid_from` is written only when a caller passes it to `mind_fact add`, HTTP `/fact/add` or `mgimind fact add --valid-from`. A flip to a dated winner writes the winner's `valid_from` into the loser's `world_until`, and `query_fact_as_of` with `world_time` tests `[valid_from or created_at, world_until or valid_until)`, falling back per fact (`src/knowledge.rs:855-862`, `:1147-1168`). The committed case asserts the 2020 value absent at 2024, inside the overlap a record-time end would leave. An undated successor and the `migrate-v14 redo-duels` retire pass close on record time, and both dates are stored as given and compared as strings.

[ai-knot](../../systems/ai-knot/) closes a superseded slot value at its successor's event time. `valid_from` takes the event time a caller passes to MCP or HTTP `add`, `add_resolved` or `learn`, and `_supersede_close` writes the successor's event time into the old fact's `valid_until`, falling back to ingest time when the successor is undated or the interval would invert; `created_at` keeps record time (`src/ai_knot/learning.py:39-54`, `:314-317`, `src/ai_knot/knowledge.py:69-89`). Point-in-time recall filters on the interval, and a committed pair asserts Paris without Berlin at 2021 and Berlin without Paris at 2024 (`tests/test_temporal_validity.py:100-127`). One `valid_until` column holds either clock, `add` never supersedes, and a pool publish restamps both ends with the publish time (`src/ai_knot/pool.py:525`, `:562`).

[KYB](../../systems/kyb/) has one clock and reads it correctly. `as_of` resolves each key's newest version committed at or before T, drops a key whose dated retraction marker is newer, and only then lets that version match the words and filters, so a superseded value that still says the word cannot answer (`src/index.rs:659-670`, `:685-745`). The markers are published with the index documents as one generation. The world-time fields beside it, an incident's `started_at` to `resolved_at` and its `affected` windows, are stored and returned, and no query reads them.

[Willder](../../systems/willder/) inherits edge validity from
[Graphiti](../../systems/graphiti/) and adds a stated event time on its own
rows, then keeps the two apart on purpose. Connector items pass the source's
timestamp as the graph's reference time, and the edge search filters to edges
whose `invalid_at` is null or ahead (`memory-service/app/graph/search.py:86-98`).
An agent's `occurredAt` is clamped to the store time and written to the chunk
only; `withoutOccurredAt` strips it before the graph write so that a stated
date *"never decides which of two contradicting edges the graph retires"*
(`lib/inngest/memory-ingest.ts:509-518`).

[CtxVault](../../systems/ctxvault/) separates two ways a statement stops: `invalidate` and `supersede` close the valid window, `revise` closes only the transaction window, and `known_at` counts an end only if recorded by then (`src/ctxvault/storage/sqlite_store.py:739-764`). Timestamps are caller strings compared as text, and `revise` moves the dispute rows (`:561-562`), so an earlier belief state loses the dispute.

[Spookling Memory](../../systems/spookling-memory/) puts the interval rules in the schema and rebuilds the table from a log. `CHECK` constraints hold both intervals, a partial unique index allows one open value per key, and triggers refuse every update but a single close of `superseded_at` (`server/spookling_memory/core/facts.py:15-32`). `Facts.at` and `Facts.in_force` read valid time among rows current in record time, and recall shows the rows in force on the date it resolves from the question (`:116-124`). Record time is the turn's log timestamp, stamped on arrival by the hooks and taken from the caller by `memory_ingest`; the time the server judged the tag is kept on the decision and read by no fact query. The table is a fold of the judgement log, so a rebuild reproduces both axes.

[TypeGraph](../../systems/typegraph/) is the library form of both clocks. Every node and edge write takes a caller-stated `validFrom` and `validTo` and stamps the write instant only when no lower bound is given (`packages/typegraph/src/utils/date.ts:545-555`); `history: true` copies each committed row into recorded relations at a per-graph revision that stays distinct when commits share a millisecond, and `store.asOf(T).asOfRecorded(anchor)` composes the two reads (`tests/backends/integration/recorded-time.ts:2575-2596`). Recorded views answer point reads and traversal and refuse `find`, search and vector predicates, because those indexes hold only the present. A hard delete closes the recorded interval without removing earlier rows, so erasure does not reach history short of clearing the graph.

[Aura (chetto1983)](../../systems/aura-chetto1983/) keeps both clocks on a graph edge and writes them in the same statement: a correction sets the old `FACT` edge's `valid_to` to the new fact's caller-stated `valid_from` and its `expired_at` to the clock, and nulls its `fact_key` so the closed edge can no longer be targeted. Every fact read filters on the valid window at `as_of`, default now, and a live test shows a superseded residence answering for an instant three years back. Record time is written and never queried: `expired_at` appears only as an `IS NULL` guard on writes, so "what did the agent believe on a date" has no read path. There is also no way to say a fact was never true while keeping it; that case is a hard delete.

[Percolate](../../systems/percolate/) dates a fact from its source rather than its extraction. A conversation's facts hold from the message's `created_at` and a registered memory's from its `said_at`, while `aiq.edges.created_at` and `close_edge`'s recorded instant keep the record clock; `aiq.edges_as_of(valid_at, known_at)` composes the two, and a withdrawal is a record-time end that drops the period from every later as-of read (`specs/world-model-ingestion/graph.sql:1425-1451`, `specs/ai-query-layer/schema.sql:605-654`). The failure is on re-assertion. Edge identity is the triple, and the upsert's conflict branch sets `valid_to = null` for any later source (`graph.sql:1201-1261`); `edge_retractions` records the hole, but the fact is current again, and dream's supersession, which selects by `created_at` or `valid_from` after its watermark, never sees it. An upload carries no `said_at`, so a file's facts hold from the extraction. A test worth requiring of any instance: close a fact, re-run the extraction that first asserted it, and assert it stays closed.

[IronRAG](../../systems/ironrag/) derives event time from content rather than taking it from a writer. Rendering a JSONL record picks the earliest value-shaped timestamp under any key and writes it into a chunk header, and chunk preparation parses those headers into `occurred_at` and `occurred_until` beside the revision's `created_at` (`apps/api/src/shared/extraction/record_jsonl/rendering.rs:263-270`, `apps/api/src/services/content/service/revision/preparation.rs:319-331`). `grounded_answer` binds the compiled question's date range to that range on every chunk lane and again on the assembled bundle. The record clock is the one nothing queries: no read asks what the store held at a past record time, and the raw `search_documents` tool passes no bounds at all.

[Recall (Polign)](../../systems/recall-polign/) has one clock and calls it belief time. Each event carries `observed_at`, which a writer may set to any past instant, and the fold that answers `as_of`, `history` and `diff` orders by it (`internal/engine/store.go:186-205`, `internal/engine/event.go:177-214`). No acceptance time is stored. Its own test pins the consequence: a write accepted second with an earlier clock is what an as-of read at that clock returns (`internal/engine/concurrency_test.go:11-32`). An import written in November and dated 1 April therefore changes what an as-of read for 2 April returns, which is the answer a record clock exists to keep fixed. Forget alone is stamped after every existing event, so a retraction cannot be backdated.

[Mebular](../../systems/mebular/) closes a fact's validity window on correction and keeps the record clock beside it. `validFrom` and `validTo` come from the writer — its model extraction schemas ask for both — while `createdAt` and `updatedAt` are stamped; a superseding fact sets the old one's `validTo` to its own `validFrom` and records `supersededAt` from the clock, and the runtime will not let a fact dated before the current value supersede it (`src/memory/MemoryService.ts:1622-1663`, `packages/memory-runtime/src/sidecar/ingest.ts:1506-1508`). Every read filters on the window at now and none asks about a past instant, `deleteNode` writes the deletion time into `validTo`, and an exact revert to a superseded value is absorbed as a duplicate by the content-hash dedupe, so the current value stays.

[OneSelf](../../systems/oneself/) has a validity end and no reader for it. A fact in a page's `## Facts` fence may carry `valid_until` as a calendar date; the parser checks the format, the projection stores it in `facts.valid_until`, and `recall` returns it beside the statement without comparing it with the date (`packages/domain/src/fences.ts:168-176`, `apps/server/src/app/runtime.ts:940-990`). There is no start, and the only record clocks are the page's `updated_at` and a version's `written_at`. The portrait page `self/recent` makes `valid_until` mandatory for every judgment cited as current, in free Markdown the server does not parse, and expiry happens when the agent reads the date and edits the page. A field the read path ignores is a note to the reader, not a validity interval.

[Palace (palace-rs)](../../systems/palace-rs/) is a third copy of the [MemPalace](../../systems/mempalace/) triple, ported to Rust before upstream's half-open window and `supersede`. `palace_kg_add` takes `valid_from` from the model and `palace_kg_invalidate` takes `ended`, defaulting to the local date, beside `extracted_at`; an `as_of` read keeps rows with `valid_from <= as_of` and `valid_to >= as_of`, compared as date strings (`src/knowledge_graph.rs:365-385`, `:406-410`). So an invalidate-and-add on one date leaves both values true on that date, the moment of invalidation is not stored, a fact added without `valid_from` holds from the beginning of time, and no test passes `as_of`. The installed rule asks the agent to invalidate before every replacement, which makes the boundary case the common one.

[Connapse](../../systems/connapse/) separates two kinds of correction on a window the agent states. `memory_remember` takes `validFrom` and `validTo` from the agent and leaves them null when it gives none, while `recorded_at` and `superseded_at` come from the clock (`src/Connapse.Web/Mcp/McpTools.Memory.cs:146-147`). A `changed` correction requires a `validFrom` after the old start and ends the old fact there; a `wrong` correction stamps `superseded_at`, gives the new version the old dates, and refuses to move a date where another version of the chain starts or ends, so any date finds exactly one held version (`src/Connapse.Storage/Memory/PostgresMemoryStore.cs:43-72`, `:128-140`). `asOf` recall filters on the window and on `superseded_at IS NULL`, and a randomized integration test requires one version per started chain on every third day across six months (`tests/Connapse.Integration.Tests/Memory/MemoryLeakTests.cs:223-231`). No read asks what memory held at a past record time, and a fact saved without `validFrom` is true at every date.

[BrainLayer](../../systems/brainlayer/) has the columns and the history table and no production writer for either. `chunks` carries `valid_from`, `invalid_at` and `sys_period_start`/`_end`; `valid_from` defaults to the insert time and no caller passes another (`src/brainlayer/chunk_write.py:309-314`), and `invalid_at` has one setter. `bitemporal.py` defines triggers that copy a full row image into `_chunks_history` on every update and delete, stamped from a monotonic clock table, and the migration that installs them has no caller outside tests (`src/brainlayer/bitemporal.py:104-161`). The read paths filter `invalid_at IS NULL`, which every row passes, and correction goes through `superseded_by`, a pointer with no time on it.

[mnemostack](../../systems/mnemostack/) keeps a retraction stamp beside the window and lets the next write delete it. A point's `valid_from` and `valid_until` come from the writer's metadata or the invalidate call, `invalidated_at` from the clock unless the caller sends one, and `as_of` on HTTP and MCP keeps points inside the window while ignoring the stamp (`src/mnemostack/recall/validity.py:1-14`, `:318-330`, `src/mnemostack/vector/qdrant.py:1356-1421`). Storing the same tenant, source, offset and text again deletes `invalidated_at` and keeps `valid_until`, so the store no longer knows the memory was withdrawn, and the MCP `remember` tool is one of the callers (`src/mnemostack/ingest.py:1331-1397`). Graph triples carry the world-time pair alone. A system-time stamp that a request can set and a repeat write can delete records no more than the last request.

[NodeDB Lite](../../systems/nodedb-lite/) keys each version of a bitemporal document on a strictly monotonic system time and carries the valid interval in the value, so two writes in one millisecond keep two rows and the caller sets `valid_from` and `valid_until` through `document_put_with_valid_time` (`nodedb-lite/src/engine/document/history/ops/write.rs:21-52`, `nodedb-lite/src/nodedb/trait_impl/document.rs:232-295`). `document_get_as_of` takes the last version at or before the system time and returns it only when it is live and `valid_from <= v < valid_until` (`nodedb-lite/src/engine/document/history/ops/read.rs:80-122`). The interval is one per version, so a rewrite with a new interval hides the old one at the current system time. The history is complete only for the trait's writers: SQL `INSERT` and `DELETE` reach the CRDT row and not the history that `SELECT` reads, and no code deletes a history row, so a deleted document's body is never erased.

[RoMem](../../systems/romem/) stores no validity interval and learns one into an embedding instead. Each fact carries a `happen_time`, a point read from the text, and an `observed_time` that is the caller's timestamp whenever one is given, so the ingestion clock is then kept nowhere (`romem/RoMem.py:381-384`, `:447-459`). A temporal knowledge-graph embedding rotates each triple by an angle proportional to the query time and a learned per-relation speed, and the older of two contradicting facts is meant to fall out of phase and rank lower (`romem/kge/model/romem_chronor.py:91-135`). Nothing filters on either clock: the observed-time bounds in `rerank_facts` have no caller (`romem/RoMem.py:2469-2539`). The cost is that "what was true then" becomes a ranking, and a repeated event keeps only its first date, because the embedding's graph holds one time per distinct triple (`romem/kge/knowledge_graph.py:90-94`).

[Engrava](../../systems/engrava/) keeps the interval and the record clock apart, and makes the read on the recall path opt-in. `valid_from` and `valid_until` on thoughts and edges start NULL as open bounds, come from the caller's record, `invalidate_thought`, `supersede_thought`, a MindQL mutation or Dreaming's union of member intervals, and are refused when inverted (`src/engrava/infrastructure/sqlite/schema_core.sql:77-81`, `src/engrava/infrastructure/sqlite/core/lifecycle.py:651-671`, `src/engrava/infrastructure/sqlite/engrava_core.py:10675-10699`, `src/engrava/extensions/dreaming.py:1920-1936`). MindQL's `valid_now`, `valid_at`, `valid_within` and `valid_between` compile to SQL on both tables (`src/engrava/mindql/executor.py:1186-1246`). `recall` and `search_hybrid` take a `ValidTime` that is compiled once and applied inside the keyword arm, the vector scan, the query-less window, the graph-neighbour query and the expansion, each ahead of its limit (`src/engrava/infrastructure/sqlite/core/retrieval.py:377-469`, `:2567-2590`). The argument defaults to `None` and has no current-instant form, so a call without it ranks a closed thought like an open one, while the same search drops an ended edge unasked (`src/engrava/infrastructure/sqlite/core/retrieval.py:1558`, `:2879`). The one-call `remember` cannot set an interval (`src/engrava/infrastructure/sqlite/engrava_core.py:9488-9558`).

[Kairn](../../systems/kairn/) built the as-of read, measured it and left it uncalled. Experiences carry `valid_from` and `valid_to` beside `created_at`, and `search_bitemporal` drops any row whose `valid_from` falls on a day after `as_of`, comparing day prefixes normalised across two date formats (`src/kairn/core/experience.py:555-689`). Nothing in the package calls it: a 50-question pilot recorded in `BENCHMARKS.md` fell from 0.54 to 0.38 with it, so the shipped recall is plain BM25 and decay. The only product writers of `valid_from` are the git and Claude Code importers, which copy the record time into it (`src/kairn/importers/git.py:175`, `:198`), and no tool accepts either field, so wherever both clocks are set they hold one value.

[WaveMind](../../systems/wavemind/) clips instead of overwriting. A Brain claim carries `valid_from`, `valid_until` and `event_time` from the proposer and `recorded_at` from the clock. An approved correction must share the claim's kind and key and state when it takes effect; `_reconcile` then sets the predecessor's `effective_valid_until` to that start and marks it `superseded`, and a correction with no start stays `proposed` as `needs_effective_time` (`wavemind/brain/reconcile.py:499-575`). `build_context` evaluates every claim at a caller-chosen moment, half-open, and a packet expires at the next validity boundary it touched (`wavemind/brain/context.py:397-421`). `recorded_at` is stored and read by no context path, so there is no as-of-record-time query.

[MemoryOS (memengine)](../../systems/memengine-memory-api/) takes validity only from the writer and does not close it on supersession. A registered service sends `effective_from` and `effective_until` in its source scope, the resolver copies them onto the memory and its claim revision, current reads drop rows outside the interval, and `as_of` selects by it (`api/services/temporal_validity.py:7-20`, `api/services/retriever.py:1166-1254`). `_archive_memory` sets `is_archived` and leaves `effective_until` empty, and the as-of query admits an archived row only when it has a bound, so a value replaced before anyone sent an interval is missing from every historical read, including those dated while it held (`api/services/conflict_resolver.py:3107-3140`, `api/services/retriever.py:1185`). The as-of path also returns before the current read's holds and claim gate run (`api/services/retriever.py:222`).

[Squish](../../systems/squish-memory/) closes the interval correctly and then cannot read it. `valid_from` comes from the caller's `occurredAt` or `observedAt`, `recorded_at` from the clock, and a supersession ends the predecessor's `valid_to` at the replacement's start and refuses an empty interval (`core/memory/memory-write.ts:581`, `core/memory/contradiction-resolver.ts:698-724`). Both SQL legs filter `valid_from <= T < valid_to` at the request's `referenceDate`, and also require `is_active = 1`, which supersession clears (`core/memory/keyword-search.ts:164-175`). A recall at a date inside the predecessor's interval therefore never sees it, and supersession rewrites the predecessor's `recorded_at`, so the record-time axis is overwritten too. **An as-of read must not share a predicate with the lifecycle flag that correction sets.**

[Post-Cortex](../../systems/post-cortex/) stores only the start and derives the end on every read. A record carries the writer's `valid_from` beside its timestamp and a list of the records it supersedes; one function walks a session's records and ends each interval where a superseding, contradicting or restating record begins, or where `forget` retired it, naming the reason (`crates/post-cortex-core/src/graph/temporal.rs:138-248`). Assembly and the graph views read only open intervals. `holds_at` exists and only a test calls it, so the past is not queryable, and restatement on title-word overlap ends a fact the writer did not mean to end.

[Mem++](../../systems/mem-plus-plus/) closes the interval in event time and no read consults it. `valid_from` copies the caller's `occurred_at`, `created_at` is the server's clock, and automatic conflict consolidation picks the winner by `valid_from` and sets each loser's `valid_to` to the winner's start, so a document ingested late about an old decision does not win (`memory/consolidation.py:274-296`). The as-of bound every read applies is `occurred_at <= θ` (`memory/store.py:58-66`), and no read path filters on `valid_to`, so a superseded row is returned inside its interval and past it alike; the loser keeps `is_active` true by design, and a manual retire writes wall-clock time into `valid_to` (`memory/mutate.py:118-120`).

[eimemory](../../systems/eimemory/) takes the interval from the user's own characters and appends every change. A dated chat statement becomes a journal row only when the extraction model's subject, attribute, value and date are literal spans of the user's message; the row carries `valid_from` and `valid_until` from those literals and `recorded_at` and a commit order from the server, and the store refuses to insert it twice or rewrite it (`eimemory/knowledge/chat_temporal.py:288-378`, `eimemory/storage/runtime_store.py:346-370`, `eimemory/storage/sqlite_store.py:3746-3776`). A correction or retraction must name a closing date and masks its targets only over its interval, and a retraction adds no value, so retracting a later value does not bring back its predecessor (`eimemory/contracts/temporal_facts.py:239-266`). Default recall resolves each family at the current second or at the one date the question names; `known_at` raises, so the record clock is stored and never queried.

[memhub](../../systems/memhub/) uses event time to limit what a write may do rather than to answer as-of questions. Every node carries the source's `memory_at` beside the clock's `gmt_created`, and when a claim's source is older than the current head the decision model chose, the action set shrinks to historical, conflict or skip: the claim is stored as a past version linked behind the head, which stays current (`memhub/agent/reconciler.py:53-61`, `:524-543`, `memhub/storage/vector_store.py:1445-1459`). Its separate validity window comes only from an explicitly limited exception, and the Hub's recall never passes the `as_of` that would filter it. The accompanying paper replays three values of one field in all six arrival orders and reports the latest value kept in all six with the guard and in two without.

[Brain4Agent](../../systems/brain4agent/) closes the two axes at two instants and reopens both with a NULL. Each turn carries `valid_from` and `known_from`, opened at the write instant or at a past instant the agent passes to `b4a_remember`; `supersede` closes the old row's validity at the replacement's `valid_from` and its belief at the replacement's `known_from`, refusing an inversion on either axis (`src/brain4agent/store.py:617-626`, `:1614-1645`). Recall takes `as_of`, `known_as_of` or both, half-open, and a committed timeline answers the same July date differently on each axis (`tests/test_bitemporal.py:604-611`). A recall without a date checks neither window, and `unsupersede` sets both closures to NULL, so the span in which the store believed the correction instead is lost (`src/brain4agent/store.py:1461-1476`, `:1747-1752`).

[Tiramemsu](../../systems/tiramemsu/) makes it impossible for a read path to forget a clock by writing every time predicate in one function. A statement row carries `t_add` and `t_ret`, transaction numbers mapped to clock instants, beside `v_from` and `v_to`, which only the caller sets and which default to unbounded rather than to the write time (`crates/tm-core/src/storage/ddl_v1.sql:24-40`, `crates/tm-core/src/report.rs:23-37`). `scan_predicates` crosses now, as-of a transaction or an instant, and history with an optional valid-at instant, and pattern scans, FTS5 recall, exact vector search, fused recall, conflicts and bundles all call it (`crates/tm-core/src/view.rs:108-134`); a committed test combines an as-of transaction with a valid-at date and gets a different answer from now at the same date (`crates/tm-core/tests/temporal_views.rs:141-171`). The default is the half this page warns about: the now view applies no valid-time filter, so an MCP read without `validAt` returns a fact whose interval has already closed.

[Memless](../../systems/memless/) keeps both clocks on every edge and cuts intervals in write order. `valid_from` is the caller's through the SDK and REST, `recorded_at` comes from the clock on the Python side, and an exclusive write sets the older edge's `valid_to` to the new `valid_from` and its `invalidated_at` to now (`memless/ingest/pipeline.py:44`, `:102-103`, `src/engine.rs:637`, `:654-656`). The cut never compares the two starts, so a fact written late with an earlier date closes its successor before that successor began, and the successor then answers no `as_of` read. `as_of` checks the valid window alone, and the multi-hop planner's history step resets it to `None` for any question containing *changed* or *why* (`src/engine.rs:400-408`, `memless/query/multihop.py:69-78`).

[MemVault](../../systems/dreamor-memvault/) keeps three clocks on the row and selects its as-of read by a fourth. `occurred_at` is the caller's event time, `expires_at` bounds validity and `created_at` is ingestion; search filters event time with an inclusive window that never matches an undated memory (`crates/memvault-core/src/models.rs:65-71`, `:119-138`, `crates/memvault-core/src/storage/sqlite.rs:100-128`). `as_of` returns the snapshot `memory_history` held at T and searches a second FTS5 index over snapshot text, so a memory reworded since is found by its old words (`sqlite.rs:1409-1490`, `:813-833`). The code names that axis valid time while it selects by record time, and validity starts at `created_at`, so a back-dated fact is absent from an as-of read before its save.

[WhiteMagic](../../systems/whitemagic/) keeps both clocks in a separate ledger and gets the as-of semantics right there. An assertion carries the caller's `valid_from` and `valid_until`, each an instant, unbounded or unknown, and a store-assigned `recorded_at`; `temporal_query` drops rows recorded after `known_at` and ends a superseded assertion at its correction's `valid_from` only when the correction was recorded by `known_at` (`crates/wm-gen3-core/src/temporal.rs:222-243`, `crates/wm-gen3-core/src/ops.rs:1520-1526`, `:1431-1668`). The ledger is not on the recall path: `memory.search` never reads it, and returns a superseded record demoted rather than excluded.

[COORD-Harness](../../systems/coord-harness/) puts the start of validity on a ruling and derives the end from the chain. A decision event carries the agent's optional `valid_from` beside the `ts` its insert stamps, and a later decision names the one it replaces (`src/coordharness/coord/coord_db.py:11381-11470`, `:6926-6931`). Head resolution at `as_of` walks back from each chain's newest version to the first one already valid, so a successor whose `valid_from` is later than its insert leaves its parent in force until then (`:11532-11660`). `as_of` never consults `ts`, so the store answers what is valid by the log as it stands and not what was believed then. The `stale_if` fences that would end a ruling early are stored and passed by no caller.

[Epicode](../../systems/epicode/) declares both axes and the shadow band between them, and fills them from one value. Its payload carries `valid_from`, `valid_to`, `expired_at` for when a fact ceased and `invalidated_at` for when the system learned it, and its 4D index ranks a memory between the last two at half weight as believed but stale (`backend/src/domain/tetra.rs:89-101`, `backend/src/domain/space4.rs:119-127`). A write sets `timestamp` and `valid_from` to the caller's story time when given, so a back-dated memory keeps no record time; supersession stamps `valid_to` and `invalidated_at` with the new memory's time, and the contradiction branch stamps `expired_at` and `valid_to` with it (`backend/src/engine/gateway.rs:253-257`, `:348-350`, `:372-375`). Only tests open the band. `as_of` is applied, then every search mode drops any row with `valid_to`, so a past date never returns what was later superseded (`backend/src/engine/scheduler/api.rs:489`, `:661-664`).

[post-graph-rag](../../systems/post-graph-rag/) leaves validity absent when nothing states it and filters both clocks on every relation channel. A relation's `valid_from` and `valid_to` come from the extractor only when the text gives a time, or from the agent's triple, and an undated relation is valid at every date; `t_created` keeps the first observation when a relation is asserted again, and supersession sets `t_expired` and never touches validity (`post_graph_rag/graph_store.py:1576-1643`, `:1895-1902`, `post_graph_rag/engine.py:132-146`). `_filter_temporal` applies `as_of` and `as_believed_at` to the walk, relation-vector and lexical channels, and the MCP tool `recall_as_of` takes either (`post_graph_rag/engine.py:3333-3375`). Two paths escape it: a chunk's metadata `t_created`, copied by `ingest_documents` from a file's frontmatter, replaces the record clock on insert, and community reports are summarised from superseded relations with neither interval attached (`post_graph_rag/engine.py:1078-1079`, `:1402-1412`).

[tsubasa](../../systems/tsubasa/) has one clock and spends its care on what that clock is allowed to say. An event carries a single `ts`, and `--as-of` replays the events whose own `ts` falls on or before the date (`src/tsubasa/graph/assemble.py:133-143`). The ADR adapter will not let that date lie about a status: a KEP-style tracker holds only its current `status`, so the adapter splits it into a second event dated by `last-updated`, else by the commit that last changed the status line, else by the ingest date, and never earlier than the decision (`src/tsubasa/adapters/adr.py:13-20`, `:206-242`). Everywhere else the writer sets the clock, through `event add --ts`, a doc's ingest date or the date `study`'s model returns, and no record time is kept, so a fact recorded in December with a 2025 date answers an as-of-2025 question the docstring calls *"the graph as the Captain would have known it then"*.

[VERA (KKloudTarus)](../../systems/kkloudtarus-vera/) puts the system clock where the application cannot reach it. Every insert, and every update that changes a fact's state, authority, confidence or validity, fires a `SECURITY DEFINER` trigger that closes the open row in `fact_revisions` and opens a new one, and the runtime roles hold `SELECT` on that table only (`migrations/versions/5a7b8c9d0e1f_harden_fact_revision_history.py:58-93`). Search picks the revision current at `known_as_of`, then applies `as_of` to its valid window. The valid clock is weaker: `valid_from` is the source record's own timestamp, or the ingest time when the source gives none, and a rejection or retraction closes `valid_to` at the moment it happens (`src/vera/adapters/persistence/repositories/fabric.py:364-384`). A rejected proposal therefore reads as valid for every `as_of` before its rejection.

[ContextMemory](../../systems/contextmemory/) keeps every revision under one window and writes its own actions into it. New content marks the active revision `superseded` and sets its `ValidTo` to the new `ValidFrom`, which the writer may backdate, and a delete sets `ValidTo` to now (`src/ContextMemory.Infrastructure/Persistence/Postgres/PostgresGlobalWikiStore.cs:183-214`, `:231-254`). Search, grep and the MCP tools select `ValidFrom <= t < ValidTo`. `UpdatedAt` is overwritten at supersession and `CreatedAt` is the document's first insert, so no revision keeps its record time and no read asks what the store held on a date. On the default File store the as-of search prefilters on a token index built from current revisions, so a document deleted since is absent at every past instant (`src/ContextMemory.Infrastructure/Wiki/FileGlobalWikiStore.cs:298-342`, `:451-465`). The project's comparison page calls these *"bi-temporal markdown revisions"*.

[Second Brain (stancsz)](../../systems/stancsz-second-brain/) leaves validity absent when the caller gives none and then reads it on one path only. `valid_from` and `valid_to` sit in a `validity` table beside `created_at`, come only from `brain add` and `brain update`, and are refused when malformed or inverted (`scripts/brain.py:287-321`, `:614-658`). `recall --as-of` honours them and treats a Concept with no row as valid at every date, which the test pins and the schema comment contradicts (`scripts/brain.py:767-772`, `scripts/second_brain_data/schema.sql:170`). `supersede()` closes the old window and links the replacement, and has no caller outside tests (`scripts/brain.py:715-733`). Record time is not kept: `update` rewrites the row and upserts the window in place, with no revision table (`scripts/brain.py:939-943`, `:660-677`). `search`, the MCP `brain_search` and the prompt-time recall hook never join the table, so a fact whose window closed is injected beside its replacement (`scripts/brain.py:1016-1039`).

[mwe-mcp](../../systems/mwe-mcp/) dates the closure well and loses it on the read. `mark_superseded` stamps `superseded_at` from the wall clock and sets the predecessor's `valid_to` to the successor's `valid_from`, falling back to the instant the caller passes (`crates/mwe-core/src/fact_index.rs:674-730`); the dashboard chat's supersede passes `Utc::now()` and copies the old `valid_from` onto the successor (`crates/mwe-dashboard/src/agentic.rs:1534`, `:1634`). The MCP `wiki_search` takes `scope.valid_at` for "what was true on" a date, but the filter it reaches keeps `superseded_at IS NULL AND deleted_at IS NULL`, so a fact superseded after that date is missing from the answer (`crates/mwe-core/src/fact_index.rs:2850-2852`, `:2887-2895`). No read is as-of on record time.

[kgai](../../systems/kgai/) keeps one clock and lets an import overwrite it. `recorded_at` is stamped at append, and a decision's `date`, offered for importing past decisions, replaces it; the Lamport number keeps ingest order but no time (`src/internal/store/store.go:929-931`, `src/internal/engine/engine.go:174-183`). `kg as-of` replays events whose `recorded_at` falls on or before the date (`src/internal/engine/reads.go:695-699`), so an ADR imported in December with a March date appears in an as-of-March graph, and no read can say what the store held in March.

[reminisce](../../systems/reminisce-elixir/) stores both clocks and reads them at one instant. A memory carries `valid_from` and `valid_to` beside `recorded_at` and a `status_changed_at`, and `as_of: t` keeps what was recorded by `t`, valid at `t` and not yet retired at `t` (`lib/reminisce/read.ex:215-222`), which its docstring calls the bitemporal read. The MCP `memory_remember` takes no `valid_from`, so the agent's memories are valid from their write instant, and `supersede` closes the old `valid_to` at the same wall clock unless it ended earlier (`lib/reminisce/write.ex:423-455`, `:854-855`). The default recall tests no validity at all (`lib/reminisce/read.ex:223-225`). It is [Uteke](../../systems/uteke/)'s single-instant read in a TypeDB schema.

[SpAIder](../../systems/spaider/) keeps both clocks on two record types and loses the world clock between them. An episode's `occurred_at` comes from the REST body or an edge device's offline clock, `recorded_at` from the server, and recall applies `since`/`until` to the first and `as_of` to the second (`backend/app/services/recall_service.py:31-38`). Edges carry `valid_from`/`valid_to` beside `recorded_at`/`expired_at`, read together by one `edge_visible` predicate (`backend/app/core/temporal.py:28-47`). Nothing fills the edge's world clock from the episode's: the extractor's `temporal` property is never mapped, and the entity resolver rebuilds each edge without `valid_from`, so a caller's value survives only in an edges-only payload (`backend/app/services/entity_resolver.py:307-323`). Supersession closes `valid_to` and `expired_at` at one instant.

[SophiaGraph](../../systems/sophiagraph/) keeps both clocks on one table and one on the table its default paths serve, the split [Remembra](../../systems/remembra/) shows between edges and memories. A fact carries `valid_from` and `valid_to` from the caller beside `observed_at` and `invalidated_at`; `list_facts` filters `valid_at` and `learned_at` as separate predicates, and the `temporal_fact` context mode passes both (`src/sophiagraph/storage/sqlite/typed_graph.py:274-331`, `src/sophiagraph/query/context_assembly.py:327-339`). A contradiction decided as `supersedes` or `invalidates_target` sets the target's `invalidated_at` to the decision time and leaves its validity alone (`typed_graph.py:333-393`). Records, which every MCP tool, HTTP route and search reads, run validity from `event_time` and belief from `created_at` and end both at one `valid_to` (`src/sophiagraph/query/temporal.py:42-61`). Supersession sets that end to the replacement's `created_at`, and an invalidation dated in the past removes the record from `believed_at` reads for the months the store held it (`src/sophiagraph/storage/record_lifecycle.py:70-83`).

[Loomem](../../systems/loomem/) queries both axes and lets one writer fill the validity end from the other. `memory_search` takes `time_filter` on the record date and `valid_at` on `valid_from`/`valid_until`, and the tool description keeps them apart (`loomem-server/src/handlers/search/event_date.rs:83-97`). `memory_ingest` dates a fact by its extracted event date, and the dream pass closes a contradicted fact's `valid_until` at the wall clock when it retires it (`loomem-server/src/mcp/dispatcher/ingest.rs:356`, `loomem-core/src/dream_security.rs:26-38`). The five-minute consolidation sets a summary's `valid_until` to its newest source's write time (`loomem-core/src/consolidation.rs:688-689`), so a `valid_at` after that instant drops a summary that may still be true. A supersede through `memory_store` closes no window at all.

[Mnemo (sattyamjjain)](../../systems/sattyamjjain-mnemo/) ships both clocks in a crate its memory never uses. `mnemo-graph` stores edges with `valid_from`, `valid_to` and `recorded_at` and walks them at an `as_of` instant (`crates/mnemo-graph/src/lib.rs:1-35`), and no file outside that crate constructs an edge. A memory row carries `created_at` and `deleted_at` alone, and its `as_of` recall reads those two (`crates/mnemo-core/src/query/recall.rs:1222-1241`).

[Nyx](../../systems/nyx/) records whether a start time was said or assumed. `record_fact` stores `valid_from` as `stated` when the rule extractor parsed a start from the sentence, and as `assumed`, equal to `recorded_at`, otherwise; a new value closes the open interval in place with `closed_at`, and only a correction to a closed interval retracts a version (`nexsandglass/engram/loops/temporal_fact.py:267-444`). Every read goes through one subquery that rewrites `valid_until` to what was known at `known_at`, so the agent's `nyx_belief` answers both what was true and what Nyx believed then (`:490-500`, `nexsandglass/core/memory_provider.py:1213-1249`). A replayed old conversation is filed as history and does not displace a value learned later (`:348-369`).

[Memwyre](../../systems/memwyre/) takes the start of validity from the text and the end from the clock. The extractor is given the capture's date and told to use a date the text states, resolve a relative one against it, or fall back to it, and the fact row keeps its own `created_at` (`backend/app/services/llm_service_v2.py:338-364`, `backend/app/models/fact.py:27-41`). A model gatekeeper's `SUPERSEDE` sets the old fact's `valid_until` to now (`backend/app/services/fact_service.py:62-71`), and two other paths set `is_superseded` with no end at all. The v1 state search keeps `valid_until IS NULL`; v2 has both predicates commented out and serves the superseded fact beside its replacement (`backend/app/services/retrieval_service_v2.py:377-383`). No read asks an as-of question on either clock.

[MIRSAD](../../systems/mersad/) carries both clocks' columns and fills validity from the write. A fact has `valid_from`, `valid_to`, `recorded_at` and `expired_at`, and the MCP `fact_at` tool reads the valid window, but `valid_from` defaults to the write instant and neither the MCP tool nor the CLI accepts one (`mirsad/core.py:598`, `mirsad/mcp_server.py:155-189`). The clocks part only when the owner rules for a challenger: the standing value's `valid_to` is backdated to the proposal while `expired_at` is the ruling (`mirsad/core.py:1108-1114`). A challenger the owner rejects keeps its proposal-time `valid_from`, so `fact_at` returns it as true until the ruling (`:1137-1147`, `:734-741`).


[Agent Memory (agent-memory-lab)](../../systems/agent-memory-lab/) keeps the two clocks in different places and reads them in two steps. An atom's `valid_from` and `valid_to` sit in its admission payload and each saved version of the record carries `recorded_at`; a read picks the newest version recorded by `known_at`, then evaluates validity at `valid_at` (`src/agent_memory/retrieval/atom_state.py:55-85`, `:87-150`). A replacement whose interval has ended yields no value rather than reviving its predecessor. Legacy claims get the same axes from `claim_versions`, with `system_from` and `system_to` beside the validity columns (`src/agent_memory/retrieval/temporal_history.py:145-151`). Forgetting a source deletes the versions of every record in the affected slot, so the knowledge-time history of values the source never touched goes with it (`src/agent_memory/sqlite.py:2728-2763`).

## A third clock

Two clocks answer *what was true* and *what did we believe*. The temporal
database literature names a third, decision time: when an assertion was made in
the world, apart from when it held and when it was recorded. In agent memory the
useful form is *when the source said it*. A Friday conversation about Tuesday's
deploy, ingested by Sunday's batch, has three answers to "when", and the middle
one is what you need when two sources disagree and the question is which spoke
later.

The third clocks in the atlas do not mean the same thing, which is the first
thing to settle when a system claims one:

- **Said.** [Gini](../../systems/gini-agent/) has all three columns —
  `occurred_start`/`occurred_end`, `mentioned_at` (*"when it was said"*) and
  `created_at` — and its temporal recall channel filters on the occurred window.
- **Last seen.** [Veracium](../../systems/veracium/) keeps `observed_at` beside a
  `valid_from` that is *"first-known and immutable"*; `confirm_edge` advances the
  one and never the other, and ingest starts both at the caller's event date. [ELAI](../../systems/elai/)'s `last_observed_at`
  starts equal to `ingested_at` and `valid_from`, is bumped by `update_trust`
  during recall, and recall sorts by it. That is recency, not assertion.
- **Three columns, two axes.** [memv](../../systems/memv/) carries `valid_at`,
  `invalid_at` and `expired_at`: an interval on one clock and an end on the other.
- **A timestamp in the application schema.** [NornicDB](../../systems/nornicdb/)
  declares `asserted_at` as a required timestamp in its example ledger.
  The application decides how to query it. The interval procedure selects
  by validity and commit version.
- **Said, but not queryable.** [Utopia](../../systems/utopia/) carries
  `attested_from` and `attested_to`: the date of the *document* that attested the
  fact, set at insert, moved only earlier when the same assertion is observed
  again, with separate anchors at each end so a bare open fact closed by a later
  *"no longer serving"* takes its start from the first evidence and its end from
  the document that said so. Helm's diagnostic half-passes: a writer sets it
  independently of both other clocks, and a read path does query it —
  `facts_holds_from` reads a fact's lower bound as `COALESCE(valid_from,
  attested_from)`. But it is consumed as a *bound on the world axis*, never as an
  axis of its own: there is no as-said parameter anywhere. A third column doing
  real work, and still two clocks.
- **Said, and it is the query axis.** [Severian](../../systems/severian/) keeps
  `created_at`, a message time read from the source's own `timestamp` key, and
  `occurred_at`/`occurred_until` found by rules over the text. Its `as_of`
  search keeps a memory only if its source message was written by then, and a
  truth-resolution close is dated by the *newer message's* time, so a closure
  after `as_of` counts as not yet made (`src/severian/application/retrieval.py:353-363`,
  `src/severian/application/service.py:656-697`). The event period only boosts
  ranking. Both switches are off by default. Here the said-clock passes Helm's
  diagnostic and the world-clock is the one nothing filters on.

The diagnostic is Helm's, applied once more: **can a writer set the third time
independently of the other two, and does any read path query it?** A third clock
always stamped with the insert time, or one nothing filters on, is metadata. That
does not make it wrong to keep — a said-at column costs one field and makes a
later disagreement tractable — but it does not make the store tritemporal.

## Tests to require

- Backfilled old events ingested today.
- A current fact replacing a formerly true fact.
- Overlapping, missing, and timezone-naive intervals.
- Contradictions whose source events arrive out of order.
- Historical queries versus current-state queries.
- Entity deduplication followed by temporal correction.
- Exact deletion of source evidence and all unsupported derived facts.

Run these as a matrix rather than a checklist — see [the contradiction test](../../benchmarks/#contradiction-test) for the case shapes and the four outcomes worth scoring separately.

## Related patterns

- [Evidence before belief](../evidence-before-belief/)
- [Append-only memory audit](../append-only-memory-audit/)
- [Trust-state machine](../trust-state-machine/)
- [Hybrid retrieval fusion](../hybrid-retrieval-fusion/)
