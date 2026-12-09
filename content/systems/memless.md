---
title: "Memless"
eyebrow: "A Rust graph store under a Python SDK, MCP and REST server, with valid-time supersession and forkable branches"
description: "A Rust in-memory graph of facts behind a Python SDK, MCP and REST server, persisted as one JSON-lines log, with valid-time supersession and branches."
root: ../..
page_kind: system
source_name: "loayabdalslam/memless"
source_url: https://github.com/loayabdalslam/memless
archive_name: "loayabdalslam--memless"
revision: 80160f74bdb8f00905a2d44470a7562070c41fcd
revision_url: https://github.com/loayabdalslam/memless/commit/80160f74bdb8f00905a2d44470a7562070c41fcd
analyzed_at: 2026-12-10
licence: "MIT in LICENSE (\"Memless Contributors\"), agreeing with pyproject.toml; Cargo.toml declares no licence; no rider"
size: "4,408 lines of Rust in nine files under src/, of which engine.rs (1,078) and lib.rs (757) carry the memory store; 3,093 lines of Python in memless/"
activity: "18 commits by one author between 9 and 10 December 2026, the first four sharing one timestamp; version 0.4.2"
tests: "16 test functions in eight files; the 11 that exercise MemlessDB all open it on :memory:, so none reads the log back"
capabilities: "bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  bitemporal: "graph edges in the Rust engine | src/engine.rs:63-67, :399-413, :603-664, memless/ingest/pipeline.py:44, :102-103, memless/core/db.py:153-154 | each edge carries valid_from and valid_to beside recorded_at and invalidated_at; valid_from is the caller's (SDK and REST remember), recorded_at is stamped from the clock by the Python write paths, and supersession sets the old edge's valid_to to the new edge's valid_from and its invalidated_at to now. Limits: as_of reads valid time only, the record axis is never queried at an instant, MCP remember takes no valid_from so validity there is the write clock, and an out-of-order write closes an interval before it opens | tests/test_storage_and_temporal.py:6-39"
  scope_enforced: "every read in the Rust engine | src/engine.rs:379-397, :415-424 | matches_scope admits a node or edge when it is global and include_global is set, team and in one of the context's namespaces, or private, in those namespaces and owned by the context's agent_id; node_visible and edge_visible apply it with the branch-lineage predicate in get_node, find_node_by_name, list_nodes, get_edges, both FTS searches, vector search, expand_subgraph and shortest_path. Limits: agent_id and namespaces are arguments the caller supplies on MCP and REST, neither surface authenticates, and the SDK's get_node without a context skips the predicate | tests/test_branching_and_scopes.py:42-65"
  audit_log: "the write-ahead log that is the store | src/engine.rs:71-85, :196-208, :119-178 | every mutation is applied through apply_op with persist=true, which appends one JSON line tagged with the operation (CreateBranch, MergeBranch, DiscardBranch, UpsertNode, AddEdge, InvalidateEdge) to a file opened for append; nothing in the engine truncates or rewrites it, and open replays it in order. Limits: no actor on invalidation, merge or discard; lines sit in a 64 KiB buffer flushed only at close or drop and never fsynced; replay skips an unparseable line without a word; nothing reads the log except replay; a purged branch stays in the file | none"
  negative_eval: "branch lineage and scope predicates on populated reads | tests/test_branching_and_scopes.py:13-16, :55-64 | a fork's Redis fact must not appear in main's answer while main's Postgres fact must; agent_b's node list must not contain agent_a's private SecretKey while SharedAPI and CompanyPolicy must, and team_beta's must not contain team_alpha's SharedAPI while the global CompanyPolicy must. tests/test_storage_and_temporal.py:21-33 holds a superseded employer out of the present read by count and identity | tests/test_branching_and_scopes.py"
stack_storage: "files"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed edge between two entity nodes carrying a fact sentence, a confidence and two time pairs; an episode node holding each remembered text; run, step, tool-call and decision nodes for execution provenance"
  storage: "One in-process Rust graph held whole in memory, persisted as a JSON-lines write-ahead log (memless.wal from the CLI) replayed in full at open; each line carries the node or edge with its embedding"
  retrieval: "A keyword router picks hybrid, DSL or multi-hop. Hybrid fuses an IDF-sum token index and brute-force cosine over node embeddings by RRF, expands two hops, and ranks edges by confidence; every read applies branch lineage, scope and a valid-time or active-only edge filter"
  write: "remember stores an episode, extracts subject-relation-object facts with regexes (or an optional OpenAI-compatible model), reuses entity nodes by normalised name and inserts each edge through resolve_and_insert_edge, synchronously"
  update_delete: "An exclusive relation or a named replaced object closes older active edges from the same subject: valid_to, invalidated_at and superseded_by are set and the row stays. No delete exists; discard_branch drops a branch's rows from memory and leaves them in the log"
  scoping: "namespace, owner agent and private, team or global visibility on every record, applied by one predicate on every engine read; branches with a fork-time cutoff on parent records. The agent id and namespaces are request arguments with no authentication"
  integration: "Python SDK (MemlessDB), a five-tool MCP stdio server, a FastAPI REST server with CORS open to any origin, and a CLI"
  background: "None"
  trust: "A confidence float used only in edge ranking; no status beyond active and superseded; the default extractor is a regex set, so what is stored is what the text pattern matched"
  strengths: "Both time pairs on every edge with supersession that closes rather than overwrites; one visibility predicate shared by every engine read; branch reads bounded by the fork instant; a committed scope test with controls on both sides"
  risks: "Supersession is filtered by visibility, not by branch or owner, so a fork's write closes main's fact and any namespace can close a global one; multi-hop history questions drop as_of; the log is buffered, never fsynced and never exercised by a test; the benchmarks measure a retrieval module no memory surface calls"
---

## 1. Executive Summary

Memless is a Rust graph engine exposed to Python through PyO3, with an SDK,
an MCP server, a REST server and a CLI on top. A remembered sentence becomes
entity nodes and a fact edge, and a later fact on an exclusive relation closes
the earlier edge's validity instead of replacing it. Every engine read passes
one predicate for branch, namespace, visibility and time. The weakness is the
write side of that predicate. Supersession closes any older edge the writer
can see, so a write on a forked branch ends the fact on `main`, and the
benchmarks the README ranks measure a retrieval module the memory surfaces do
not call.

The persistence is a single JSON-lines log. Every mutation appends one tagged
operation and the engine replays the whole file at open, so memory survives a
restart when a file path is used, which the CLI does by default. The log is
buffered and never fsynced, and no committed test opens one.

**Licence.** MIT, granted by *"Memless Contributors"*, with no restriction on
use. The grant is stated once, for the Python package: `pyproject.toml` declares
MIT, while `Cargo.toml` declares no licence for the `memless_core` crate that
holds the engine. The package metadata names `racore-xyz/memless` as the
repository and issue tracker (`pyproject.toml:60-61`), which returned 404 on 10
December 2026. A reader of the installed package is pointed at a repository
other than the one the grant sits in.

## 2. Mental Model

A memory is an **edge**: a relation from a subject node to an object node,
with the source sentence as `fact_text`, a confidence and four timestamps
(`memless/models.py:72-94`). Nodes are entities, episodes holding the raw text,
or execution records: runs, steps, tool calls and decisions
(`memless/models.py:20-30`). Nodes have no lifecycle. They are created,
reused by normalised name, and removed only when a branch is discarded.

An edge has two states. **Active** means `valid_to`, `invalidated_at` and
`superseded_by` are all unset (`src/engine.rs:412`). **Closed** means a later
write set all three, or an SDK call to `invalidate_edge` set the first two
(`src/engine.rs:316-329`, `memless/core/db.py:159-160`). Nothing reopens a
closed edge.

A write closes older edges when the new one is **exclusive**. It is exclusive
when its relation is one of eleven in `EXCLUSIVE_RELATIONS` (`WORKS_AT`,
`LIVES_IN`, `USES_DATABASE` and the rest), or the extractor flags it. A sentence
naming the replaced object, *"switched from Redis to Dragonfly"*, closes only
the edge to that object (`src/engine.rs:87-99`, `:640-661`,
`memless/providers/local.py:96-105`, `:230-232`). The closed edge's `valid_to`
becomes the new edge's `valid_from`, and its `invalidated_at` is the clock
(`src/engine.rs:637`, `:655-656`). The old fact stays answerable at an instant
inside its interval.

Nothing is verified. The default extractor is a list of English and Arabic
regular expressions, and the optional model extractor is trusted as returned
(`memless/providers/local.py:207-254`, `memless/providers/openai_compat.py:89-116`).
Confidence is a float that only ranks (`memless/query/semantic.py:74-76`).
Memory is agent-controlled through `memless_remember` and caller-controlled
through the SDK; there is no background pass.

**Branches** are a second axis. A fork records its parent and a fork instant. A
read on the fork sees its own rows and the parent's rows stamped at or before
that instant (`src/engine.rs:338-377`). Merge relabels the branch's rows to the
target; discard drops them from memory (`src/engine.rs:213-262`). Neither
resolves a conflict, and neither undoes what a branch write did to a parent
row, which section 9 shows is the failure.

```mermaid
%% caption: A write closes every older edge the writer can see, including main's from a fork; every read then filters by branch, scope and time, except multi-hop history, which drops as_of
flowchart TD
  rem["remember text<br/>branch, namespace, agent"]
  rem --> ext["Regex or model<br/>extracts subject,<br/>relation, object"]
  ext --> seen["get_edges: active edges<br/>from the subject<br/>visible to the writer"]
  seen --> excl{"Exclusive relation<br/>or named old object?"}
  excl -->|"no"| add["Append AddEdge<br/>to the log"]
  excl -->|"yes"| close["Close each older edge:<br/>valid_to = new valid_from<br/>invalidated_at = now"]
  close --> leak["No branch or owner check:<br/>main's edge closed<br/>from a fork"]
  leak --> add
  add ~~~ ask
  ask["ask question<br/>as_of, branch, scope"]
  ask --> pred["edge_visible on every read:<br/>lineage, scope,<br/>valid time or active"]
  pred --> route{"Keyword router"}
  route -->|"hybrid, dsl"| ans["Answer lists<br/>up to 10 edges"]
  route -->|"why, changed,<br/>history"| hist["expand_history:<br/>as_of set to None"]
  hist --> ans
```

## 3. Architecture

**One process holds the whole graph.** `GraphEngine` keeps nodes and edges in
vectors, with hash maps for ids, normalised names, adjacency and two token
indexes (`src/engine.rs:101-116`). `RustGraphEngine` wraps it for Python, and
`RustGraphStore` passes Pydantic models across as JSON strings
(`src/lib.rs:46-296`, `memless/storage/rust_store.py:33-226`). `MemlessDB`
composes the store with an ingestion pipeline, a provenance tracker and three
query strategies (`memless/core/db.py:35-61`).

**Persistence is the log.** `GraphEngine::open` replays every line of the file
into memory, then reopens it for append through a 64 KiB `BufWriter`
(`src/engine.rs:153-178`). Every mutation goes through `apply_op(op, true)`,
which writes one JSON line before changing memory (`src/engine.rs:196-208`).
`:memory:` skips the file. The CLI defaults to `memless.wal` and
`create_app` to `memless.db` (`memless/cli.py:72`, `memless/server/api.py:67`).

**The other Rust engines are not memory.** `src/lib.rs` also exports a
sharded engine, a compressed CSR segment, a 1-bit vector index, a TCP cluster
and `RustMemoryPalace` (`src/lib.rs:744-756`). No module under `memless/`
imports any of them; benchmarks, examples and tests do (recorded searches).
The README's architecture diagram routes queries through `RustMemoryPalace`
(`README.md:135`), and the router in the code has no such branch
(`memless/query/router.py:67-78`).

### Deployment and ergonomics

Installing is one wheel; the engine needs no server, no database and no API
key. Fully offline is the default: hashed n-gram embeddings computed in Rust
and the regex extractor (`memless/providers/local.py:46-60`). Passing
`--openai-model` or `--embed-model` swaps in an OpenAI-compatible endpoint for
extraction, query compilation, planning and embeddings (`memless/cli.py:21-28`).

The store is a text file a person can read and edit. It is also the only
copy, it grows without bound because nothing compacts it, and each node and edge
line carries its full embedding as a JSON array
(`memless/storage/rust_store.py:91-93`, `:121-123`). Opening a large store
means replaying all of it. Two processes on one file both append and neither
sees the other's writes until restart; `engine.rs`, `lib.rs` and `memless/` take
no lock (recorded searches).

## 4. Essential Implementation Paths

**Capture.** `MemlessDB.remember` builds an `AgentContext` and calls
`IngestionPipeline.remember` (`memless/core/db.py:195-215`). That stores an
episode node whose `created_at` is the caller's `valid_from` or now, extracts
facts, gets or creates subject and object nodes by name within the writer's
scope, and inserts each edge (`memless/ingest/pipeline.py:44-116`,
`:141-168`). It also adds an episode-to-subject `MENTIONS` edge
(`:119-132`).

**Conflict.** `resolve_and_insert_edge` reads the subject's active edges of the
same relation with `as_of` and `include_superseded` cleared, returns an
existing edge when target, branch and text all match, appends the new edge,
and closes the older ones that qualify (`src/engine.rs:603-664`).

**Retrieval.** `QueryRouter.choose_strategy` picks DSL for counting and path
words, multi-hop for *why*, *what changed* and *history*, and hybrid otherwise
(`memless/query/router.py:13-65`). Hybrid is
`HybridSemanticRetriever.query` (`memless/query/semantic.py:29-121`). DSL
compiles the question to a `GraphQueryPlan` and runs `GraphDSLExecutor`
(`memless/query/compiler.py:23-53`, `memless/query/dsl.py:60-137`). Multi-hop
loops up to four planner steps (`memless/query/multihop.py:34-108`).

**Visibility.** `node_visible` and `edge_visible` are called by every public
read in the engine (`src/engine.rs:415-424`).

**Provenance.** `start_run`, `record_step`, `record_tool_call` and
`record_decision` write typed nodes and edges, and `trace_provenance` expands
around them with superseded edges included (`memless/core/provenance.py:26-234`).
These are SDK calls; REST exposes `start_run` alone and MCP none
(`memless/server/api.py:192-196`).

**Integration.** `MemlessMCPServer` registers `memless_remember`, `memless_ask`,
`memless_fork_branch`, `memless_merge_branch` and `memless_stats`
(`memless/mcp/server.py:12-76`). `create_app` adds node and edge listing, DSL,
discard and runs (`memless/server/api.py:84-196`).

**Tests.** Eight files under `tests/`, covered in section 10.

## 5. Memory Data Model

```text
Edge  id, source_id, target_id, relation, fact_text, properties, confidence,
      embedding, namespace, owner_agent_id, visibility, branch_id,
      valid_from, valid_to, recorded_at, invalidated_at,
      superseded_by, source_episode_id
Node  id, node_type, name, summary, properties, embedding, namespace,
      owner_agent_id, visibility, branch_id, created_at, updated_at
Branch id, parent_branch_id, fork_timestamp, status, description, created_by
```

(`memless/models.py:57-104`, mirrored in `src/engine.rs:20-69`.)

**Both clocks are on the edge.** `valid_from` comes from the caller through the
SDK and `POST /remember` (`memless/server/api.py:23`, `:107-113`); MCP
`memless_remember` takes no such argument, so validity there is the write
clock (`memless/mcp/server.py:138-148`). `recorded_at` is stamped from the
clock by both Python write paths (`memless/core/db.py:154`,
`memless/ingest/pipeline.py:103`). The engine accepts whatever the JSON holds,
so the clock is the SDK's, not the store's (`src/lib.rs:153-158`).

**Timestamps are compared as strings.** `matches_temporal` and
`matches_branch` compare ISO text (`src/engine.rs:372`, `:402-405`).
`_iso` converts `as_of` and the invalidation instants to UTC
(`memless/storage/rust_store.py:12-17`), while node and edge bodies cross as
`model_dump_json()` with whatever offset the caller gave
(`memless/storage/rust_store.py:92`, `:122`, `:143-144`). A `valid_from`
supplied with a non-UTC offset is ordered by its text, not its instant.

**Scope is three fields.** `namespace`, `owner_agent_id` and `visibility` are
written from the context on every node and edge, and the context's namespace
list, agent id and `include_global` flag select them
(`memless/models.py:46-54`, `src/engine.rs:379-397`).

**Provenance is graph structure.** An edge points at its episode through
`source_episode_id`, and decisions link to what influenced them with
`INFLUENCED_BY` (`memless/core/provenance.py:188-200`). Nothing records who
closed an edge beyond `superseded_by`.

## 6. Retrieval Mechanics

**Hybrid.** Node token search, node vector search and edge token search are
fused by reciprocal rank, episodes excluded unless nothing else matched. The
top five seeds are expanded two hops, `MENTIONS` edges dropped, and up to 25
edges kept (`memless/query/semantic.py:39-79`).

**The edge ranking is constant in practice.** `edge_score` is
`(cosine + 0.2) * confidence` with `0.1` in place of the cosine when an edge has
no embedding (`memless/query/semantic.py:74-76`). The binding strips every
edge embedding before `expand_subgraph` returns (`src/lib.rs:266-269`), so
edges are ordered by confidence alone. The regex extractor gives every fact
0.9 (`memless/providers/local.py:244`).

**The token index is not BM25.** The engine comment says BM25
(`src/engine.rs:743`). The score is a sum of IDF over matched query tokens,
with no term frequency and no length normalisation (`src/engine.rs:755-762`).
Vector search is a linear scan over all nodes (`src/engine.rs:818-851`).

**Time travel reads valid time.** With `as_of` set, an edge is visible when
`valid_from <= as_of < valid_to`; `recorded_at` and `invalidated_at` are not
consulted (`src/engine.rs:400-408`). Without it, only active edges pass unless
`include_superseded` is set (`:409-412`). Nodes carry no validity and pass
under any `as_of` (`:415-418`).

**Multi-hop drops the instant.** A question containing *changed*, *before*,
*history*, *previously* or *why* makes the local planner choose
`expand_history`, which copies the context with `as_of` set to `None` and
superseded edges included (`memless/providers/local.py:387-405`,
`memless/query/multihop.py:69-78`). A *"what changed for X"* question asked
`as_of` a past date receives edges recorded after it. The DSL compiler's
keyword list sets `include_superseded` the same way, but keeps `as_of`
(`memless/providers/local.py:262-279`, `memless/query/dsl.py:65-67`).

**Context.** The local synthesiser lists up to ten edges as
`subject --[RELATION]--> object`, marking closed ones historical
(`memless/providers/local.py:413-450`). MCP returns that answer with the trace
and provenance refs (`memless/mcp/server.py:171-178`). Retrieval is
tool-mediated; nothing injects memory automatically.

## 7. Write Mechanics

Writes are synchronous. `remember` extracts, embeds and inserts in the caller's
thread; with the default providers there is no network call, and with a model
extractor the agent waits on one chat completion per text
(`memless/ingest/pipeline.py:63`, `memless/providers/openai_compat.py:89-97`).
A write is readable in the same process at once. It reaches the file when the
64 KiB buffer fills, at `close`, or when the engine is dropped
(`src/engine.rs:177`, `:183-194`). No background pass exists.

**Deduplication is exact.** An active edge with the same subject, relation,
target, branch and text is returned instead of a new one
(`src/engine.rs:627-634`). The same fact in different words is a second edge.

**Entity resolution is a name match.** `find_node_by_name` normalises the name
and returns the newest visible node (`src/engine.rs:529-554`). Two entities
sharing a name are one node; one entity under two names is two.

**Closing is ordered by write, not by validity.** The cutoff is always the
new edge's `valid_from`, with no comparison to the old edge's
(`src/engine.rs:637`, `:654-656`). Writing *"Alice works at Y"* valid from
January after *"Alice works at X"* valid from March closes X at January, before
it began. X then answers no `as_of` read, and Y answers every one after
January.

**No delete.** No method deletes or forgets a node or an edge (recorded
searches). `discard_branch(purge_data=True)` sets the branch's rows to `None`
in memory and appends one `DiscardBranch` line. The rows it purged are still in
the file and are rebuilt, then dropped, at every open (`src/engine.rs:237-262`).

### Operational cost

The agent blocks on extraction only when a model extractor is configured.
Retrieval is in-process and bounded: 15 hits per index, two hops, at most 40
nodes and 25 edges, ten edges in the answer (`memless/query/semantic.py:40-79`).
The cost that scales is open: replay reads every line ever written, embeddings
included.

## 8. Agent Integration

MCP exposes five tools over a hand-written JSON-RPC loop on stdio
(`memless/mcp/server.py:12-76`, `:197-209`). The agent may write, ask, fork and
merge. It may not discard, invalidate, or set validity, and it names its own
`agent_id` and `namespaces` on every call (`:139-165`). REST adds discard, DSL
and listing, with `CORSMiddleware` allowing any origin and no authentication
(`memless/server/api.py:76-82`; recorded searches). It binds 127.0.0.1 by
default (`memless/cli.py:102`).

Branches are offered to the agent as a planning sandbox: the tool text calls a
fork *"isolated"* (`memless/mcp/server.py:47`). Section 9 shows when it is not.
There are no hooks, no session lifecycle and no prompt guidance beyond the tool
descriptions. Adapting it to another agent means pointing an MCP client at
`memless mcp --db <file>`.

## 9. Reliability, Safety, and Trust

**A fork's write ends main's fact.** `resolve_and_insert_edge` collects
competitors with the writer's branch lineage, which on a fork includes the
parent's rows from before the fork (`src/engine.rs:614-625`, `:338-360`). The
closing loop checks the target and the exclusive flag and nothing else, then
mutates the parent's edge in place (`src/engine.rs:640-661`, `:316-329`).
`remember("Alice works at Y", branch_id="exp")` therefore leaves `main` with no
current employer for Alice. Discarding `exp` removes Y and leaves X closed with
`superseded_by` naming a purged edge. The branch test uses `USES`, which is not
exclusive, so it never meets this (`tests/test_branching_and_scopes.py:4-29`).

**Visibility, not ownership, decides what a write may close.** The same loop
closes any competitor the writer can read. With `include_global` on by default,
an agent in one namespace closes another namespace's global edge on the same
subject (`memless/models.py:54`, `src/engine.rs:386-388`). A private edge of
another agent is out of reach, because the read that gathers competitors
applies the scope predicate.

**Scope holds on reads and is asserted by the caller.** Every engine read
applies `matches_scope` (`src/engine.rs:379-397`). The identity it checks is
an argument: MCP's `memless_ask` takes `agent_id` and a `namespaces` list, and
REST's `/dsl` takes a whole `AgentContext` (`memless/mcp/server.py:159-165`,
`memless/server/api.py:37-39`). Any caller reads any namespace by naming it.
The SDK's `get_node` with no context returns any node by id
(`memless/core/db.py:162-163`, `src/engine.rs:517-527`).

**Durability rests on a clean exit.** The log is never fsynced, and nothing in
`memless/` calls `RustGraphStore.flush` (recorded searches). A process killed
with up to 64 KiB of writes in the buffer loses them. Replay skips any line
that fails to parse, so a torn last line, or two writers' interleaved bytes,
disappear without an error (`src/engine.rs:167-169`).

**Branch cutoffs read the caller's clock.** A parent node is visible to a fork
when its `created_at` is at or before the fork instant
(`src/engine.rs:416`). For entities and episodes `created_at` is the caller's
`valid_from` (`memless/ingest/pipeline.py:58`, `:164`), so a backdated node
written to `main` after the fork appears in it.

**Audit log, earned with limits.** The log is an append-only record of named
mutations in the store itself: `CreateBranch`, `MergeBranch`, `DiscardBranch`,
`UpsertNode`, `AddEdge` and `InvalidateEdge` (`src/engine.rs:71-85`). Nothing
truncates or rewrites it, and an overwritten node's earlier body stays on an
earlier line. It records no actor for invalidation, merge or discard; only
replay reads it.

**Withheld.** `tombstone`: closing is keyed on the edge, and re-remembering a
rejected value inserts a fresh active edge that closes its replacement.
`trust_state`: confidence is a float that ranks; active and closed say whether a
fact is current, not whether it is believed. `human_review`: no state holds a
memory pending, and the agent's tools write directly.

## 10. Tests, Evals, and Benchmarks

I ran nothing. The suite has 16 test functions; CI runs them on three
operating systems and three Python versions (`.github/workflows/ci.yml:10-28`).
Eleven exercise `MemlessDB`, every one on `":memory:"`, so the log, replay and
reopen have no committed test (recorded searches).

**The negative cases are populated.** The scope test writes a private, a team
and a global fact as agent_a. It requires agent_b's listing to contain the team
and global ones and not the private one, and team_beta's to contain only the
global one (`tests/test_branching_and_scopes.py:42-64`). The branch test
requires `main`'s answer to name Postgres and not the fork's Redis (`:13-16`).
The temporal test requires one active `WORKS_AT` edge, to NovaAI, and one at
February 2026, to AcmeCorp (`tests/test_storage_and_temporal.py:21-33`). No
test combines a fork with an exclusive relation, or `as_of` with a multi-hop
question.

**The benchmarks measure another component.** All three LongMemEval and
HotpotQA scripts build a `RustMemoryPalace` per question; none calls
`MemlessDB` (`benchmarks/hf_antigravity_e2e_benchmark.py:25`, `:104`,
`benchmarks/hf_longmemeval_benchmark.py:17`,
`benchmarks/hf_hotpotqa_rag_benchmark.py:17`). The FB15k-237 script measures
the CSR, sharded, vector and cluster engines
(`benchmarks/hf_fb15k237_benchmark.py:30-37`). No number in the README
describes the store behind `remember` and `ask`.

**The end-to-end result recomputes and cannot be audited.** The committed JSON's
per-category counts sum to 479 and its accuracies to 441 correct, which is the
headline to one decimal (`benchmarks/hf_antigravity_longmemeval_results.json`).
The haystack is LongMemEval's oracle file, which holds only evidence sessions,
and the 479 are the questions with an answer-bearing turn
(`benchmarks/hf_antigravity_e2e_benchmark.py:27`, `:92-94`). The reader and the
judge are the same model, the judge sees 48 items per call, and the cache of
predictions is deleted before the result is written (`:205-218`, `:227`). No
per-question prediction or verdict is committed.

**A defect in the measured component.** `RustMemoryPalace` drops English
stopwords with `binary_search` over a list that is not sorted
(`src/palace.rs:22-34`, `:43`), so a stopword is dropped only when the search happens to land on it.

There is no paper; the README and docs carry no citation (recorded searches).

Tests to want first: fork, write an exclusive fact, assert `main` unchanged;
write two exclusive facts out of validity order and read `as_of` inside each;
ask a *what changed* question `as_of` a past date; write to a file, drop the
process without `close`, reopen.

## 11. For Your Own Build

### Steal

- **Close the interval at the successor's validity start, and stamp the
  closing with the clock separately.** Two pairs on one edge let one store
  answer both "what was true then" and "when did we learn otherwise".
- **One visibility function for every read.** Branch, scope and time in one
  place means a new read path inherits all three by calling it.
- **A fork as a lineage with a cutoff instant.** Reads on the fork see the
  parent as of the fork without copying a row.
- **A scope test with a control on each side.** Assert what must appear in the
  same listing that must exclude the private row.

### Avoid

- **Gathering a write's competitors with the read predicate.** Reading and
  mutating need different boundaries. Restrict what a write may close to its own
  branch and owner, and let a merge decide the rest.
- **Closing intervals in write order.** Compare the new `valid_from` with the
  old one before choosing which interval to cut.
- **Letting a planner action widen the read.** A history expansion should keep
  the instant the caller asked about.
- **A log as the only copy, buffered and unsynced, with silent skips on
  replay.** Count and report unparseable lines, and fsync on the write path that
  acknowledges.
- **Publishing benchmarks of a module the product does not call.**

### Fit

Memless suits one developer who wants an embedded graph of service and team
facts with valid-time history, offline and without a database, and who calls
it from one process. It does not suit multiple agents sharing a store, because
identity is an argument and writes cross scopes through supersession. It does
not suit anyone relying on branches to sandbox an agent's plans, until
supersession respects the branch. The whole history falls on 9 and 10
December 2026; read it as a design, and run the tests listed in section 10
before trusting it.

## 12. Open Questions

- Is closing a parent branch's edge from a fork intended, as a way to stage a
  change, or should merge apply it?
- Should `as_of` also bound `recorded_at`, so a read can ask what the store
  believed at an instant?
- Is `RustMemoryPalace` meant to back `ask`, as the README diagram shows?
- Which repository is canonical: this one or `racore-xyz/memless`, named in
  `pyproject.toml`?
- What does the reader of LongMemEval score on the full `longmemeval_s`
  haystack, with per-question verdicts committed?

## Appendix: File Index

- **Storage and schema:** `src/engine.rs` (`GraphEngine`, `WalOp`,
  `apply_op`, `matches_scope`, `matches_temporal`, `matches_branch`),
  `src/lib.rs` (`RustGraphEngine`), `memless/storage/rust_store.py`,
  `memless/models.py`.
- **Write path:** `memless/core/db.py` (`remember`, `add_edge`,
  `invalidate_edge`), `memless/ingest/pipeline.py`, `memless/core/temporal.py`,
  `memless/providers/local.py` (`extract_facts`),
  `memless/providers/openai_compat.py`.
- **Retrieval:** `memless/query/router.py`, `memless/query/semantic.py`,
  `memless/query/dsl.py`, `memless/query/compiler.py`,
  `memless/query/multihop.py`.
- **Provenance:** `memless/core/provenance.py`.
- **MCP, API, CLI:** `memless/mcp/server.py`, `memless/server/api.py`,
  `memless/cli.py`.
- **Not on the memory path:** `src/palace.rs`, `src/sharded.rs`,
  `src/compressed_csr.rs`, `src/csr.rs`, `src/cluster.rs`, `src/quant_vec.rs`.
- **Tests and benchmarks:** `tests/`, `benchmarks/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'RustMemoryPalace|RustShardedEngine|RustCompressedEngine|RustCluster' -- memless` — no match; control `git grep -n 'RustGraphEngine' -- memless` matches `memless/storage/rust_store.py:8`, `:38`.
- `git grep -n -E '\.flush\(\)' -- memless` — `memless/storage/rust_store.py:41`, the method's own body, and `memless/mcp/server.py:209`, stdout; no caller of `RustGraphStore.flush`.
- `git grep -n -E 'fsync|sync_all|sync_data' -- src memless ':!memless/_core.pdb'` — no match; control `git grep -c 'BufWriter' -- src/engine.rs` returns 3.
- `git grep -n -i -E 'flock|fcntl|Mutex|RwLock' -- src/engine.rs src/lib.rs memless ':!memless/_core.pdb'` — no match; control on `src/cluster.rs` matches `RwLock` at `:17`.
- `git grep -n -i -E 'def (delete|forget|remove|purge)|fn (delete|forget|remove|purge)' -- memless src` — no match; control `git grep -n -E 'def (remember|ask)' -- memless` matches `memless/core/db.py:195`, `:221`.
- `git grep -n -E 'recorded_at|invalidated_at' -- src/engine.rs` — the struct and `WalOp` fields, the `InvalidateEdge` setter, the active-only check at `:412`, the branch cutoff at `:421` and a sort at `:738`; no comparison with `as_of`.
- `git grep -n -i -E 'auth|api_key|token' -- memless/server/api.py memless/mcp/server.py` — no match; control `git grep -c -i 'api_key' -- memless/providers/openai_compat.py` returns 8.
- `git grep -n 'MemlessDB(' -- tests` — every call passes `":memory:"`.
- `git grep -n -i -E 'arxiv|bibtex|@article|citation' -- ':!landing' ':!memless/_core.pdb'` — no match; control `git grep -c -i 'longmemeval' -- README.md` returns 4.

## History

**2026-12-10** — [`80160f74bdb8f00905a2d44470a7562070c41fcd`](https://github.com/loayabdalslam/memless/commit/80160f74bdb8f00905a2d44470a7562070c41fcd) — first report, at the v0.4.2 release commit dated 10 December 2026 (22:21 UTC on 9 December). Four marks: `bitemporal`, `scope_enforced`, `audit_log` on the log that is the store, and `negative_eval` on the populated scope and branch cases; the finding is that supersession crosses branches and namespaces ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run or build-time execution surface, `Cargo.toml`, `Cargo.lock`, `pyproject.toml` and `uv.lock` inside the cooldown, lockfiles present. Read with `git grep` and `sed`; nothing installed, built or run.
