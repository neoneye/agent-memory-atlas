---
title: "post-graph-rag"
eyebrow: "A Graph RAG library on one PostgreSQL database that keeps world validity and belief time on every relation, with an MCP server for coding agents"
description: "A Python Graph RAG library and MCP server on PostgreSQL that stamps every extracted relation with world validity and belief time, and queries either."
root: ../..
page_kind: system
source_name: "crajah/post-graph-rag"
source_url: https://github.com/crajah/post-graph-rag
archive_name: "crajah--post-graph-rag"
revision: 27cc51ebffb858719bd37efdf1c961f6b218fca2
revision_url: https://github.com/crajah/post-graph-rag/commit/27cc51ebffb858719bd37efdf1c961f6b218fca2
analyzed_at: 2026-12-14
licence: "Apache-2.0 in LICENSE (copyright 2026 Chandan Rajah), agreeing with pyproject.toml; no rider. The storage engine, crajah/post-graph, is a separate Apache-2.0 repository named only by a version floor"
size: "21,948 lines of Python in 20 modules under post_graph_rag, of which graph_store.py (7,643) and engine.py (5,735) carry the memory; 4,381 lines in the MCP server package; the engine post-graph v1.24.0 is a further 6,443-line asyncpg client among others"
activity: "195 commits from 25 July to 11 December 2026, 193 by Chandan Rajah; library 1.31.0, MCP server 0.5.0"
tests: "726 test functions in 51 files under tests/ and 35 in 13 files under post-graph-rag-mcp/tests; the database-backed ones skip without PostgreSQL, and CI runs tests/ against pgvector images for PostgreSQL 16 and 18"
capabilities: "bitemporal, scope_enforced, negative_eval"
capability_evidence:
  bitemporal: "relation edges in the library's own store | post_graph_rag/graph_store.py:1510-1655, :1847-1910, :2143-2179, post_graph_rag/engine.py:113-146, :3333-3375, post-graph-rag-mcp/src/post_graph_rag_mcp/server.py:640-714 | each relation payload carries valid_from and valid_to, taken only from the text by the extractor or from the caller's triple and left absent otherwise, beside t_created and t_expired; supersession sets superseded_by and t_expired to the write clock and never touches validity; _filter_temporal applies as_of through _valid_at and as_believed_at through _known_at on every relation channel, and the MCP tool recall_as_of takes either or both. Limits: t_created comes from a document's metadata or a file's frontmatter when one is given, so the belief axis can be back-dated at insert; community summaries are built from superseded relations and are not filtered by either axis | post-graph-rag-mcp/tests/test_bitemporal_audit.py:11-145"
  scope_enforced: "every retrieval channel of query_data | post_graph_rag/engine.py:2136, :2178-2262, post_graph_rag/graph_store.py:1760-1811, :2776-2810, :2871-2952 | the realm is a predicate or a schema on every table, and the space key is passed to entity and document vector search, the neighbourhood walk and the lexical SQL as space = $2. Limits: the caller names the space, and space __all__ is accepted as a query-time filter that drops the predicate on the vector and traversal channels, which the MCP recall tool passes through; remember's supersedes_edge_ids retracts relations by id with no space predicate; realm is derived from the repository's directory name | tests/test_engine.py:187-198"
  negative_eval: "the relation read path of query_data and the MCP recall tools | tests/test_temporal.py:310-320, :372-385, post-graph-rag-mcp/tests/test_bitemporal_audit.py:85-145, tests/test_engine.py:187-198 | after friend_of is superseded by enemy_of, a default read must contain enemy_of and must not contain friend_of; an as_of outside a stated period must return only the undated relation; recall must return only Nair as CFO while recall_as_of at the earlier watermark must return only Voss; a query in the sandbox space must return only sand.pdf while prod.pdf exists in production | tests/test_temporal.py"
stack_storage: "postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A relation edge between two canonical entity vertices, with a description, polarity, confidence, source chunk ids, a stated validity interval and a belief interval; the chunk it came from, entity vertices with snapshot history, community reports, and optional concept, signal, value and belief layers"
  storage: "One PostgreSQL database with pgvector through the post-graph engine: vertex and edge tables with JSONB payloads per realm, a shadow audit table and an append-only data table per table; the MCP server can run a bundled PostgreSQL 16 through pgserver"
  retrieval: "Entity and chunk vector search seed a multi-hop walk; relation vector search and a GIN full-text channel run beside it; RRF fusion, then supersession, validity and belief-time filtering on every relation channel; optional community reports in global and hybrid modes, and an agentic plan, retrieve and critique loop"
  write: "index_document chunks text, extracts entities and triples with an OpenAI-compatible model or takes them from the caller, validates them, upserts entities by name and alias, and writes relations synchronously; the MCP remember tool takes the agent's own triples with no model call"
  update_delete: "A newer relation supersedes an older one on a polarity flip, a declared exclusive group, a functional predicate, an opt-in LLM contradiction judge or an explicit edge id; deleting or tombstoning a document withdraws its chunks from relation sources and marks orphaned relations and entities dormant; nothing deletes a relation or an entity"
  scoping: "Realm per database schema or column, derived by the MCP server from the repository's directory name; space per tenant inside a realm, applied on every retrieval channel, chosen by the caller, and widened to every space by the reserved name __all__"
  integration: "Python async library; an MCP server of 31 tools, 6 resources and 3 prompts over stdio or Streamable HTTP, whose instructions tell the agent to recall before changes and remember with triples; a Docker compose file for a shared HTTP server"
  background: "None scheduled. Community building, concept building, ontology audit, retention scoring and belief solving are explicit calls; signal decay is computed at read time"
  trust: "Supersession and dormancy withhold a relation from default reads; signals, value predictions and factor-graph posteriors are floats that rank or threshold; no state marks a relation unverified or disputed, and no person is in the write path"
  strengths: "Two independent clocks on every relation with a belief-time read the MCP surface exposes; validity left absent rather than defaulted; supersession that never deletes and a re-observation that keeps the first belief time; provenance on every relation so deleting a document retires what only it asserted"
  risks: "space is called the tenant boundary and the MCP recall tool accepts the name that removes it; retraction by edge id ignores space; community summaries describe superseded facts as current; belief time can be back-dated from file frontmatter; the README sets a panel-graded 94.0% beside a GPT-4o-graded 71.2% while a committed like-for-like regrade gives 71.3%"
---

## 1. Executive Summary

post-graph-rag is a Python Graph RAG library that keeps chunks, an entity
graph and community reports in one PostgreSQL database, and an MCP server that
gives a coding agent that graph as project memory. Every relation carries
when it held in the world and when the store believed it, and the MCP surface
can query either axis. The weakness is the boundary around it. The library
calls its space key the tenant boundary, and the MCP recall tool accepts the
reserved name that removes it.

The design is in two papers by the author.
*post-graph-rag: A PostgreSQL-Native Bi-Temporal Graph RAG Engine with
Temporal Grounding at Synthesis*
([arXiv:2608.24921](https://arxiv.org/abs/2608.24921), v1 14 August 2026,
v4 8 December 2026) covers extraction, the bi-temporal layer and the
benchmarks. *Living, Governed Agent Memory in PostgreSQL*
([arXiv:2612.14093](https://arxiv.org/abs/2612.14093), 8 December 2026)
covers decaying signals, hub-safe retraction, concept overlays and
update-only tombstoning. A third paper is described in `docs/index.md` as
pending, with no identifier.

The headline benchmark needs its denominator. The README's 94.0% on
LongMemEval is a Gemini 3.6 Flash reader graded by a three-model panel, set
beside Zep's 71.2% graded by GPT-4o. A committed regrade of a GPT-4o reader
under the official GPT-4o grader scores 71.3%
([section 10](#10-tests-evals-and-benchmarks)).

**Licence.** Apache-2.0, standard text, no rider. What it covers is not the
whole mechanism: the audit trigger, the space predicate on vector search and
the graph walk live in `crajah/post-graph`, a separate Apache-2.0 repository
that `pyproject.toml` names as `post-graph>=1.24.0` and `requirements.txt` as
`>=1.18.1`, with no lockfile. The code a reader runs is therefore whatever
version of the engine resolves on the day of install. This report reads the
engine at its v1.24.0 tag, `9a01a3156d65c8525cd4166cc5a7dfa2c763f466`,
dated 10 December 2026, the newest tag at the pin.

## 2. Mental Model

A memory is a relation: subject, predicate, object, a description, a polarity
and the chunk ids that asserted it. Entities are canonical vertices merged by
name and alias; chunks are kept as passages and searched beside the graph.
Nothing is a belief in the epistemic sense. A relation is current until
something closes it, and closing it is the only state change.

Each relation carries two intervals. `valid_from` and `valid_to` are when the
fact held, filled only when the text states a time or the caller supplies one;
absent validity means valid at every date (`post_graph_rag/engine.py:132-146`).
`t_created` and `t_expired` are when the store came to believe and stopped
believing it (`post_graph_rag/graph_store.py:1631-1643`). Re-observing a
relation adds its new chunk to `sources` and keeps the first `t_created`
(`:1576-1594`).

A relation leaves default reads in two ways.

- **Superseded.** A newer relation closes it when polarity flips, when both
  predicates sit in a declared exclusive group, when the predicate is
  functional and the object differs, when an opt-in LLM judge says they
  contradict, or when the caller names its id. The old row gets
  `superseded_by` and `t_expired` set to the clock, and stays
  (`post_graph_rag/graph_store.py:1847-1910`, `:2143-2179`,
  `post_graph_rag/engine.py:1135-1236`).
- **Dormant.** Deleting or tombstoning a document withdraws its chunk ids from
  every relation's `sources`. A relation left with none is marked
  `dormant_since`, and an entity with no live mention goes dormant too
  (`post_graph_rag/graph_store.py:954-1005`). A later document asserting the
  relation revives it (`:1596-1611`).

Nothing is ever disbelieved, disputed or held pending. Signals, value
predictions and factor-graph posteriors are numbers that rank or threshold.
Memory is agent-controlled on the MCP path: the agent writes the triples,
declares which predicates are functional, and names the edges to retract.

```mermaid
%% caption: post-graph-rag writes two clocks on every relation and filters both on every relation channel; the community summaries are built from superseded relations and skip both filters
flowchart TD
  src["remember triples,<br/>ingest_documents,<br/>or LLM extraction"]
  src --> val["valid_from, valid_to:<br/>from text or caller,<br/>else absent"]
  src --> bt["t_created: write clock,<br/>or metadata t_created<br/>from frontmatter"]
  val --> rel["relations row,<br/>JSONB payload,<br/>sources = chunk ids"]
  bt --> rel
  rel --> trig["relations_audit:<br/>trigger row per<br/>INSERT, UPDATE, DELETE"]
  trig ~~~ sup
  sup{"Polarity flip,<br/>exclusive group,<br/>functional predicate,<br/>LLM judge, or<br/>supersedes_edge_ids"}
  rel --> sup
  sup -->|"older edge"| closed["superseded_by set,<br/>t_expired = now,<br/>row kept"]
  rel --> doc{"Last source chunk<br/>deleted or<br/>tombstoned?"}
  doc -->|"yes"| dormant["dormant_since set"]
  closed --> filt{"_filter_temporal<br/>on every channel"}
  dormant --> filt
  filt -->|"default"| cur["current only"]
  filt -->|"as_of"| vt["valid at that date"]
  filt -->|"as_believed_at"| tt["known at that instant"]
  closed --> comm["build_communities:<br/>superseded edges<br/>summarised as current"]
```

## 3. Architecture

Three layers. `post_graph_rag` is the library: `GraphRAG` in `engine.py`
orchestrates, `GraphStore` in `graph_store.py` owns every table and query, and
`extractor.py`, `communities.py`, `concepts.py`, `signals.py`, `value.py` and
`pgm.py` are its parts. `post-graph-rag-mcp` wraps one `GraphRAG` per realm in a
FastMCP server. Under both is `post-graph`, the author's property-graph client
for PostgreSQL, which creates the tables, the audit triggers, the vector and
payload indexes, the signal columns and the factor-graph tables.

Each vertex or edge table is one PostgreSQL table with a JSONB `payload`, an
optional pgvector column, `realm` and `space` columns, a `<table>_data`
append-only history table and a `<table>_audit` shadow table
(`post-graph v1.24.0 client_asyncpg.py:1481-1721`). The library declares fourteen
tables at startup and turns history off for the derived edge tables
(`post_graph_rag/graph_store.py:278-405`). With `schema_per_realm` each realm
is its own schema.

### Deployment and ergonomics

The library needs PostgreSQL with pgvector and an OpenAI-compatible endpoint
for extraction, embeddings and synthesis. The MCP server's first tier needs
neither: `uvx` installs a bundled PostgreSQL 16 through `pgserver` and embeds
locally with `fastembed`, and the agent supplies triples, so no API key is
needed to store anything. A second tier points at a hosted PostgreSQL, and a
Docker compose file runs a shared Streamable HTTP server on `0.0.0.0:8080`
with realm `team_memory` (`post-graph-rag-mcp/docker-compose.yml:27-37`). The
store is SQL and JSONB, readable and repairable with `psql`.

## 4. Essential Implementation Paths

- **Write.** `GraphRAG.index_document` chunks the text, skips a document whose
  chunk hashes are unchanged, and deletes the old chunks before re-indexing a
  changed one (`post_graph_rag/engine.py:783-800`). `_prepare_document`
  extracts or validates the caller's extraction and embeds it
  (`:940-1047`). `_write_document` writes the chunk, upserts entities, writes
  each relation through `GraphStore.add_relation` and runs the supersession
  passes (`:1049-1346`).
- **Supersession.** `supersede_opposite_polarity`, `supersede_conflicting`,
  `supersede_functional` and, with `contradiction_detection`, the extractor's
  `detect_contradictions` followed by `mark_superseded`
  (`post_graph_rag/graph_store.py:1847-2179`).
- **Retrieval.** `GraphRAG.query_data` resolves the space, seeds entities and
  chunks by vector search, walks the neighbourhood, adds the relation-vector
  and lexical channels, and filters each through `_filter_temporal` before
  fusion (`post_graph_rag/engine.py:2125-2365`, `:3333-3375`).
- **Context assembly.** `GraphRAG.query` budgets tokens per channel and renders
  each relation with its validity when `render_relation_validity` is on
  (`post_graph_rag/engine.py:3623-3700`). The MCP server injects nothing; the
  agent calls `recall`.
- **Delete.** `delete_document_chunks` and `tombstone_document`
  (`post_graph_rag/graph_store.py:695-865`), the second exposed as an MCP tool
  (`post-graph-rag-mcp/src/post_graph_rag_mcp/server.py:972-1004`).
- **MCP.** `remember`, `recall`, `recall_as_of`, `trace_history`,
  `changes_since`, `ingest_documents`, `configure_memory_rules` and
  `tombstone_document`, then concept, ontology, signal, value, belief and
  decision tools (`post-graph-rag-mcp/src/post_graph_rag_mcp/server.py:390-1892`).
- **Tests.** `tests/test_temporal.py`, `tests/test_document_lifecycle.py`,
  `tests/test_entity_belief_time.py`, `tests/test_belief_time_documents.py`
  and the MCP suite's `test_bitemporal_audit.py` and
  `test_supersession_and_reverts.py`.

## 5. Memory Data Model

```text
relations.payload
  description, sources[chunk ids], weight = distinct sources, negated, confidence
  valid_from, valid_to                  world validity, text- or caller-stated
  t_created, t_expired                  belief interval
  superseded_by                         edge id or "manual_retract"
  dormant_since, dormant_reason, revived_at
entities.payload    name, type, description, aliases, last_believed_at, dormant_since, archived_at
entities_data       snapshot per change of name, type, description or aliases
documents.payload   text, doc_key, content_hash, source, document, space, tombstoned_at, extra keys
<table>_audit       audit_id, realm, action, changed_by, changed_at, old_row, new_row
```

`t_created` is the write clock unless the chunk's metadata carries a
`t_created` key, in which case entities and relations take that instant
(`post_graph_rag/engine.py:1078-1079`, `post_graph_rag/graph_store.py:1556-1557`).
`ingest_documents` copies every frontmatter key it does not reserve into that
metadata (`post-graph-rag-mcp/src/post_graph_rag_mcp/ingest.py:626-642`).
`t_expired` always comes from the clock.

Scope is two keys. `realm` is a schema or a column; the MCP server derives it
from the repository's directory name as `repo_<slug>`, so two checkouts with
the same basename share one
(`post-graph-rag-mcp/src/post_graph_rag_mcp/config.py:49-71`). `space` is a
column on every row, `default` unless the caller names another.

## 6. Retrieval Mechanics

Retrieval is hybrid and the filters are uniform. Entity and chunk vectors seed
a walk of up to `max_hops`; relation embeddings and a GIN full-text index over
predicate and description run beside it; channels fuse by RRF. Every relation
channel passes `_filter_temporal`, which drops superseded rows by default,
applies `as_of` to validity and `as_believed_at` to the belief interval
(`post_graph_rag/engine.py:2359-2365`, `:3333-3375`). Dormant relations are
excluded inside the walk and the SQL. Under `as_believed_at`, entities and
chunks created after the instant are also dropped, and entity descriptions are
read from the snapshot in force then (`:2174-2233`).

One asymmetry is deliberate. Under `as_of` alone, a superseded relation with a
stated period is still returned if the period covers the date; one with no
period is dropped (`:3362-3370`). That answers *"where did Alice work in
2020"* only when the corpus stated when.

The community path does not apply these filters. `graph_snapshot` reads
`superseded_by` and drops only dormant relations, and `build_communities`
passes the summariser each relation's predicate, description, weight and
polarity, not its supersession or validity
(`post_graph_rag/graph_store.py:2333-2349`,
`post_graph_rag/engine.py:1402-1412`). A superseded fact becomes a sentence in
a community report, which `global` and `hybrid` modes return
(`post_graph_rag/engine.py:98`, `:2327-2332`). The MCP tools default to
`mix`, which does not read communities.

## 7. Write Mechanics

On the MCP path a write is synchronous and model-free: `remember` builds an
`ExtractionResult` from the agent's triples, embeds it (in process with
`fastembed` on the first tier) and indexes it in the call, and the relation is readable when the call returns
(`post-graph-rag-mcp/src/post_graph_rag_mcp/server.py:390-548`). On the library
path the extraction and embeddings run concurrently per chunk, then writes are
serialised because entity resolution is a read-modify-write
(`post_graph_rag/engine.py:940-1060`). With `contradiction_detection` on, each
new triple not already resolved by a rule costs one LLM call over up to eight
same-subject candidates.

Supersession rules are configuration. The library ships no exclusive groups
and no functional predicates (`post_graph_rag/config.py:386-397`), so out of
the box only a polarity flip supersedes. The MCP server loads a preset
(`engineering` or `general_memory`), and the agent can add functional
predicates per triple or through `configure_memory_rules`
(`post-graph-rag-mcp/src/post_graph_rag_mcp/presets.py:64-158`).

No background pass rewrites the store. `build_communities` clears and rebuilds
one space's communities with one LLM summary per community, when called
(`post_graph_rag/engine.py:1350-1466`).

## 8. Agent Integration

The MCP server's instructions tell the agent to call `recall` before
architectural or dependency changes and `remember` with triples when a
convention is stated or reversed, setting `functional=True` on single-valued
choices (`post-graph-rag-mcp/src/post_graph_rag_mcp/server.py:38-47`).
`remember` returns the active relations on each subject so the agent can pass
a stale synonym's id in `supersedes_edge_ids` on the next call (`:492-506`).
`recall_as_of` requires one of the two axes and reports which it applied
(`:640-714`). Three prompts script an ADR sync and a belief-state audit
(`:2023-2107`).

The tool count drifts across the tree: 31 `@mcp.tool` registrations, a
`create_mcp_server` docstring saying 22 (`:367`), the README saying 31 and 29
in two places, and the GitHub description 28.

## 9. Reliability, Safety, and Trust

**The tenant boundary has an escape hatch on the agent's surface.**
`_require_space` states that *"Space scoping is the tenant boundary"*, and
refuses the reserved name `__all__` on per-document reads
(`post_graph_rag/graph_store.py:3061-3078`). `query_data` accepts it: the
entity and chunk vector searches pass it to post-graph, which treats it as no
predicate, and the walk passes `None` (`post_graph_rag/engine.py:2136`,
`post_graph_rag/graph_store.py:2951`, `post-graph v1.24.0 _shared.py:513-514`).
The MCP `recall` and `recall_as_of` tools take `space` as a free string
(`post-graph-rag-mcp/src/post_graph_rag_mcp/server.py:559`, `:648`). The
lexical channel compares `space = $2` literally and returns nothing under it.

**Retraction by id crosses spaces.** `remember`'s `supersedes_edge_ids` calls
`retract_relations`, which calls `mark_superseded`, whose read and update
filter on realm and id only (`post_graph_rag/graph_store.py:2161-2175`). An
agent scoped to one space can close a relation in another by guessing its
integer id.

**The shared HTTP server has no authentication.** The compose file binds
Streamable HTTP on all interfaces, and no route in the server package checks a
token. Anyone who reaches port 8080 holds all 31 tools on realm `team_memory`,
including `tombstone_document` and the cross-space read above.

**Belief time is writer-settable.** A file ingested with a `t_created`
frontmatter key sets the belief time of every entity and relation it yields
(`post-graph-rag-mcp/src/post_graph_rag_mcp/ingest.py:626-642`,
`post_graph_rag/engine.py:1078-1079`). That supports replaying a dated corpus,
which the evaluation does. It also means `as_believed_at` answers with what a
file says it was believed, not what the store recorded.

**Deletion stops at documents.** Nothing deletes a relation or an entity; the
text of a retracted fact stays in `relations.payload.description` and in every
`relations_audit` row. `delete_document_chunks(purge_audit=True)` removes a
document's chunk text from its audit tables, and no in-tree caller passes it.

**`audit_log` is weighed and withheld.** The engine's trigger writes each
INSERT, UPDATE and DELETE on every table the library creates, with `old_row`
and `new_row`, into a shadow `_audit` table
(`post-graph v1.24.0 client_asyncpg.py:1553-1590`, `:1932-1944`). The record
is not append-only on this library's own call path:
`delete_document_chunks(purge_audit=True)` calls the engine's
`purge_record_audit`, which deletes those rows and leaves only a returned count
(`post_graph_rag/graph_store.py:697-766`, `post-graph v1.24.0
client_asyncpg.py:1216-1262`). The engine also drops an audit table together
with its trigger (`client_asyncpg.py:5335-5350`). The engine is a
floor-pinned dependency, `>=1.24.0` with no lockfile, so the audited version
is not fixed by this repository. The trigger's `changed_by` reads
`app.current_user_id` (`client_asyncpg.py:1562`), which nothing in this
repository sets, and nothing in the library reads an audit table.

**Trust is not modelled as state.** The withholding fields are lifecycle:
`superseded_by` means replaced, `dormant_since` means unsourced, `archived_at`
means scored unimportant. `trust_state` is withheld for that reason, as for
[Graft](../graft/). The epistemic machinery is numeric: decaying `trust`,
`salience` and `relevance` signals with 90-, 14- and 30-day half-lives
(`post_graph_rag/signals.py:50-52`), and factor-graph posteriors with a
`min_posterior_prob` threshold. The decision layer computes act, verify or
abstain per query and stores nothing.

**`tombstone` is withheld.** `tombstone_document` marks a document's chunks
with `tombstoned_at` and withdraws them from relation sources
(`post_graph_rag/graph_store.py:793-865`). It is keyed on a document, not on a
value. A later document asserting the same triple revives the relation, and
`ingest_documents` re-indexes a tombstoned file because its lookup skips
tombstoned chunks (`post-graph-rag-mcp/src/post_graph_rag_mcp/ingest.py:605`,
`post_graph_rag/graph_store.py:668-693`).

**`human_review` is withheld.** No memory waits for anyone. The agent writes,
retracts and tombstones through the same tool surface, and `apply_ontology`
promotes items whose `approved` flag defaults to true
(`post_graph_rag/models.py:435`).

## 10. Tests, Evals, and Benchmarks

The suite is large and aimed at the mechanisms this report credits. I ran
none of it. `tests/conftest.py` runs database tests against a real PostgreSQL
with a fake LLM and a bag-of-words embedder, and skips them when none is
reachable; CI provides PostgreSQL 16 and 18 with pgvector and runs `tests/`
(`.github/workflows/ci.yml:38-81`). The MCP suite runs only in the publish
workflow (`.github/workflows/publish-mcp.yml:94`).

The negative cases carry their own controls.
`test_superseded_relation_hidden_from_retrieval` asserts `enemy_of` present
and `friend_of` absent (`tests/test_temporal.py:310-320`).
`test_as_of_filters_dated_but_keeps_undated` asserts an exact set on both
sides of a stated period (`:372-385`). The MCP restatement test asserts
`["Nair"]` now and `["Voss"]` at the earlier watermark, and `$389 million`
against `$412 million` (`post-graph-rag-mcp/tests/test_bitemporal_audit.py:85-145`).
`test_spaces_isolate_query_results` asserts exactly `sand.pdf` from a space
while `prod.pdf` exists in another (`tests/test_engine.py:187-198`). No test
queries with `__all__` through the MCP tools, and none covers community
summaries after supersession.

**LongMemEval.** The README's 94.0% recomputes from
`evaluation/longmemeval/reader_sweep_nolimit.json`: `means_judge` for
`gemini-3.6-flash` is 0.9399 over 499 questions, graded by a panel of three
other models. The README sets it beside Zep's 71.2% with a GPT-4o reader and a
GPT-4o grader. `evaluation/longmemeval/official_gpt4o_g36.json` is that
comparison: `regrade_official.py` applies LongMemEval's verbatim GPT-4o
prompts to stored answers, and its summary gives a GPT-4o reader 71.3% and the
Gemini reader 78.2%. The script's docstring says this carries *"no protocol
caveat at all"*; no README, docs page or evaluation README reports its result.
The GPT-4o answers it regraded, `reader_sweep_gpt4_full.json`, are not
committed.

**LoCoMo.** The 91.39% over 1,986 questions is a table in
`evaluation/README.md`; `evaluation/locomo/` holds the harnesses and no
per-question result. **ECT-QA** has eleven committed result files under
`evaluation/ectqa/`, which this reading did not recompute. Both papers report
these figures as the author's own runs.

## 11. For Your Own Build

### Steal

- **Keep validity absent rather than defaulting it.** An undated fact holds at
  every date, so as-of filtering cannot delete a corpus that never stated
  periods, and a stated period is never overwritten by a re-observation
  without one.
- **Keep the first belief time on re-observation** and count distinct source
  chunks as weight, so re-indexing does not look like corroboration.
- **Carry provenance on every relation and retire by withdrawal.** Deleting a
  source removes its chunk ids; a relation goes dormant only when none remain,
  and a later assertion revives it.
- **Put the temporal filter in one function every relation channel calls**,
  and filter dormancy inside the walk so a retired edge cannot carry a path.

### Avoid

- **A scope escape hatch reachable from the agent's tool arguments.** If a
  cross-tenant read must exist, put it behind configuration, not a string the
  model can type.
- **Write paths keyed on a global id without the scope predicate.** The read
  path's boundary is worth little if a write can reach past it.
- **Derived summaries built without the read path's filters.** A community
  report built from superseded edges restates them as current.
- **A belief clock a document can set.** Store the document's date as its own
  field and keep record time to the clock.

### Fit

This is a serious single-database Graph RAG engine with a temporal model worth
reading line by line, and a large test suite to read it against. It suits a
team that wants corpus memory in PostgreSQL it already runs and is willing to
own the boundary itself. The scope key is a filter the caller chooses, not an
authorisation check. Run the MCP server on stdio for one developer. Do not put
the compose deployment on a shared network without an authenticating proxy
and a fixed space.

## 12. Open Questions

- Should the MCP tools refuse `__all__`, as the per-document reads do?
- Should `mark_superseded` add the space predicate that `supersede_conflicting`
  already applies?
- Is a `t_created` from metadata meant to be the belief clock, or a document
  date that should sit on its own field?
- Will the official GPT-4o regrade be reported beside the panel figure, and
  will the GPT-4o reader's answers be committed?
- Should community reports carry supersession, or be rebuilt on supersession?

## Appendix: File Index

- **Storage and schema:** `post_graph_rag/graph_store.py` (`initialize_schema`,
  `add_relation`, `upsert_entity`, `_record_entity_snapshot`,
  `graph_snapshot`); post-graph v1.24.0 `post_graph/client_asyncpg.py`
  (`create_vertex_table`, `create_edge_table`, `audit_trigger_func`,
  `purge_record_audit`) and `post_graph/_shared.py` (`RESERVED_SPACE_ALL`,
  `_resolve_space_filter`).
- **Write path:** `post_graph_rag/engine.py` (`index_document`,
  `_prepare_document`, `_write_document`), `post_graph_rag/extractor.py`.
- **Correction and deletion:** `post_graph_rag/graph_store.py`
  (`supersede_conflicting`, `supersede_opposite_polarity`,
  `supersede_functional`, `mark_superseded`, `delete_document_chunks`,
  `tombstone_document`, `_withdraw_relation_sources`).
- **Retrieval:** `post_graph_rag/engine.py` (`query_data`, `_filter_temporal`,
  `_valid_at`, `_known_at`, `_global_relations`, `build_communities`).
- **MCP:** `post-graph-rag-mcp/src/post_graph_rag_mcp/server.py`, `config.py`,
  `ingest.py`, `presets.py`, `engine_manager.py`, `docker-compose.yml`.
- **Tests and evals:** `tests/test_temporal.py`, `tests/test_engine.py`,
  `tests/test_purge_deleted_document_audit.py`,
  `post-graph-rag-mcp/tests/test_bitemporal_audit.py`,
  `evaluation/longmemeval/reader_sweep_nolimit.json`,
  `evaluation/longmemeval/official_gpt4o_g36.json`,
  `evaluation/longmemeval/regrade_official.py`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root, and
against post-graph v1.24.0 read through the GitHub contents API. Each pattern
was first run against a term it ought to match.

- `git grep -n -i -E 'bearer|authoriz|verify_token|auth_token' -- post-graph-rag-mcp/src` — no match; control `git grep -c -i 'uses_auth' -- post-graph-rag-mcp/src` matches in `presets.py` and `server.py`.
- `git grep -n 'purge_audit=True' -- post_graph_rag post-graph-rag-mcp/src` — only the docstring at `graph_store.py:704`; control `git grep -c 'purge_audit=True' -- tests` matches four times.
- `git grep -n -E '_audit' -- post_graph_rag post-graph-rag-mcp/src` — the purge in `delete_document_chunks` and ontology-audit names; no read of an audit table.
- `git grep -n -E 'current_user_id|user_id=' -- post_graph_rag post-graph-rag-mcp/src` — no match; the trigger's source is `client_asyncpg.py:1562` in post-graph.
- `git grep -n -i 'supersed' -- post_graph_rag/communities.py post_graph_rag/reporting.py` — no match; control `git grep -c -i 'supersed' -- post_graph_rag/graph_store.py` returns 63.
- `git grep -n -i 'tombston' -- post-graph-rag-mcp/src/post_graph_rag_mcp/ingest.py` — no match; control `git grep -c -i 'tombston' -- post-graph-rag-mcp/src/post_graph_rag_mcp/server.py` returns 4.
- `git grep -n -i 'CREATE POLICY' -- .` — no match; `grep -c -i 'CREATE POLICY'` over post-graph's `client_asyncpg.py` returns 0.
- `git grep -n -i -E 'approv|pending|human|review|confirm' -- post_graph_rag post-graph-rag-mcp/src` — ontology `approved` flags, a `ReconciliationPreview` type, a critic prompt and docstrings; no memory review state.
- `git ls-files evaluation/locomo` — `fetch.sh` and three Python harnesses; no result file.
- `git grep -n -i -E 'regrade|official_gpt4o|71\.3' -- README.md evaluation/README.md evaluation/longmemeval/README.md docs` — no match for the regrade; the only `78.2` is Zep's full-context row.

## History

**2026-12-14** — [`27cc51ebffb858719bd37efdf1c961f6b218fca2`](https://github.com/crajah/post-graph-rag/commit/27cc51ebffb858719bd37efdf1c961f6b218fca2) — first report, at 27cc51e (a documentation commit after library 1.31.0 and MCP server 0.5.0, dated 11 December 2026), with [arXiv:2608.24921](https://arxiv.org/abs/2608.24921) v4 and [arXiv:2612.14093](https://arxiv.org/abs/2612.14093), and the post-graph engine at v1.24.0. Three marks: `bitemporal`, `scope_enforced`, `negative_eval`; `audit_log` weighed and withheld, with `trust_state`, `tombstone` and `human_review` ([section 9](#9-reliability-safety-and-trust)). Screened before reading: a Makefile, two `conftest.py` files, two dependency files inside the cooldown and three unpinned surfaces, no SECURITY.md. Read with `git grep` and `sed`; nothing installed, built or run.
