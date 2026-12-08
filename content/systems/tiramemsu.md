---
title: "Tiramemsu"
eyebrow: "A bitemporal statement store whose rows are never deleted, read through one time predicate"
description: "An embedded Rust graph store on SQLite or redb where every fact has an id, two clocks, and a row that triggers forbid deleting."
root: ../..
page_kind: system
source_name: "Volland/tiramemsu"
source_url: https://github.com/Volland/tiramemsu
archive_name: "Volland--tiramemsu"
revision: bc1aa0219831477f1db83a99aaec656bbb31b131
revision_url: https://github.com/Volland/tiramemsu/commit/bc1aa0219831477f1db83a99aaec656bbb31b131
analyzed_at: 2026-12-08
licence: "MIT OR Apache-2.0, dual, in LICENSE-MIT and LICENSE-APACHE and every crate manifest; GitHub labels it Apache-2.0 alone; no rider. The vendored W3C SPARQL, openCypher TCK and eyeron N3 suites carry their own licence files"
size: "108,127 lines of Rust in 298 files outside tests, benches and examples; the memory is tm-core (18,733), tm-store (6,232), tm-redb (3,485), the tiramemsu facade (11,315) and tiramemsu-mcp (3,124)"
activity: "162 commits on main by Volodymyr Pavlyshyn from 29 September to 8 December 2026; version 0.14.0"
tests: "168 test files under crates/*/tests: 1,518 #[test] functions and 152 host_test! blocks run on both SQLite hosts, plus the W3C SPARQL and openCypher TCK suites; CI runs cargo test --workspace"
capabilities: "bitemporal, audit_log, negative_eval"
capability_evidence:
  bitemporal: "statement rows — a caller-stated valid interval beside transaction numbers resolved to clock instants | crates/tm-core/src/storage/ddl_v1.sql:24-40, crates/tm-core/src/view.rs:108-134, crates/tm-core/src/report.rs:23-37, crates/tiramemsu-mcp/src/tools.rs:187-211, bindings/json/src/tx.rs:127-133 | `v_from` and `v_to` come only from the caller and default to unbounded, never to the clock, while `t_add` and `t_ret` are transaction numbers whose instant the engine takes from the clock; every read writes its time predicates through `scan_predicates`, which crosses now, as-of a transaction or an instant, and history with an optional valid-at instant, and MCP's assert, supersede and every read tool carry both clocks | crates/tm-core/tests/temporal_views.rs:141-171. Limits: the default now view applies no valid-time filter (`crates/tm-core/src/view.rs:26-34`), so a fact whose interval has closed stays in an MCP read unless `validAt` is passed"
  audit_log: "the `event` view over the append-only `triple` table | crates/tm-core/src/storage/ddl_v1.sql:72-108, crates/tm-core/src/storage/ddl_date_guards.sql:4-19, crates/tm-core/src/read.rs:130-150 | every change to the graph is an inserted row or one retraction stamp with its kind (explicit, cascade, supersede, cardinality) under the transaction that made it; triggers in the file refuse DELETE, REPLACE, a second stamp, any change to a row's content and a date other than the active transaction, and `tx` rows are immutable; `events_since` reads the view and saved answers consume it | crates/tm-core/tests/never_forget.rs:37-90, crates/tm-core/tests/temporal_views.rs:204-244. Limits: who and why are optional statements a caller writes with `Tx::meta`, which the MCP server never calls; the `volatile` side table is upserted and deleted with no event; the redb engine holds the same rules in code rather than triggers"
  negative_eval: "vector recall on the now view — a retracted statement whose vector is nearest the query | crates/tiramemsu/tests/vector_recall.rs:198-246 | paris is stored at [1, 0] with a valid interval, lisbon at [0.6, 0.8]; paris is retracted, and the now search for [1, 0] must return exactly [lisbon] while as-of and history return paris, and valid-at 5,000 under history must return only lisbon | crates/tiramemsu/tests/vector_recall.rs:198-246, crates/tiramemsu/tests/text_retrieval.rs:191-236 (an exact hit list leaving out a same-text note in another graph, one outside the valid instant and one in no graph). Limits: the text-recall retraction case asserts an empty now result and relies on its as-of assertion for a control"
stack_storage: "sqlite, kv"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A statement occurrence (eid, s, p, o) with a transaction lifetime and a caller-stated valid interval. Confidence, source, graph membership and derivation support are further statements whose subject is a statement id. Embeddings the caller computes are stored per statement"
  storage: "One SQLite file with WAL and STRICT tables (term, tx, triple, embedding, saved answers, lineage), or experimentally one redb file holding the same ids and clocks; forks are separate files linked by lineage"
  retrieval: "SPARQL 1.1 and openCypher over one IR, FTS5 text recall, exact vector search over stored embeddings, reciprocal-rank fusion of the two with layer expansion, and path search; every read selects rows through one function crossing now, as-of and history with an optional valid-at instant"
  write: "Explicit and synchronous, one ACID transaction per call: assert returns a live overlapping match instead of a duplicate, create adds a parallel edge, supersede corrects by cascade and replay, derive records its support. Nothing extracts and no model runs in the store"
  update_delete: "Retraction stamps t_ret and ret_kind once and cascades to every statement built on the retracted one, derived conclusions included; supersede retracts and inserts copies linked by sys:supersedes; revert, merge and undo add rows. Triggers refuse DELETE and no erasure exists; only expired MCP fork files are removed"
  scoping: "None on the read path: one file per memory, forks as separate files, and named graphs as optional filters the caller chooses"
  integration: "Rust facade, Node and Python bindings over a JSON bridge, WebAssembly in a Web Worker, the tm CLI, and a stdio MCP server of 32 memory tools in the default build and ten branch tools, with read-only, budget, revert and merge switches set by the operator"
  background: "None in the store: planner statistics refresh with commits, the text index updates inside the writing transaction, redb flushes on a timer, and the MCP server prunes expired fork files after a grace period"
  trust: "Confidence and source are optional layer statements shown with hits and used to break ranking ties; retraction withholds a statement from the now view; conflicts are listed with their evidence and never resolved; saved answers carry fresh, recheck or stale; a statement has no candidate or verified state"
  strengths: "Rows that triggers inside the file forbid deleting or rewriting; one function writes every time predicate, so every read path takes both clocks; retraction cascades to layers and to conclusions derived from the retracted fact; a vector test pins the now view against a retracted nearest neighbour"
  risks: "No erasure, so a secret or a person's data written once stays in the file and its embedding; the now view ignores valid time unless asked; supersede copies the old confidence and source onto the corrected value; nothing records who changed what unless the caller writes it; no scope key"
---

## 1. Executive Summary

Tiramemsu is an embedded graph database for agent memory, in Rust over SQLite
or redb, with SPARQL, openCypher, text and vector recall and an MCP server.
Every fact is a row with its own id, a transaction lifetime and a valid
interval the caller states. Rows are never deleted: triggers inside the file
refuse it. One function writes the time predicates for every read, so each
query can ask what was true and what was believed at any point. The weak
points follow from the same design. Nothing can be erased, the default view
ignores valid time, and a correction carries the old fact's confidence and
source over to the new value.

The project describes itself as new: designed and built in September and
October 2026 (`README.md:12`). The README's "What agents are saying" quotes
are invented, and the README says so (`README.md:51`). A formal paper on the
calculus, *Layered Bitemporal Graphs*, is in `paper/` with a finite-model
checker; section 10 says which of its numbers recompute from what is
committed.

## 2. Mental Model

A memory is a **statement occurrence**, not a fact. `(alice worksAt acme)`
asserted twice with disjoint valid intervals is two rows with two ids. Assert
is idempotent only against a live row with the same subject, predicate and
object whose interval overlaps (`crates/tm-core/src/engine/ops.rs:456-478`).
Anything said about a statement is another statement whose subject is that
id: confidence, source, graph membership, a confirmation, the support of a
derived conclusion. Those are **layers**.

A statement has two states, live and retracted, and moves once.

- **Live** rows have `t_ret IS NULL`. They are what the now view returns.
- **Retracted** rows carry the transaction that retracted them and a kind:
  explicit, cascade, supersede or cardinality
  (`crates/tm-core/src/storage/ddl_v1.sql:30-40`). They stay readable in
  as-of and history views.

Retraction cascades. Retracting a statement retracts every layer built on it
and every conclusion derived from it, in the same transaction
(`crates/tm-core/src/engine/cascade.rs:14-58`, `:85-101`). Correction is `supersede`:
retract the statement and its cascade, insert fresh copies with the patched
object or interval, and link new to old with `sys:supersedes`
(`crates/tm-core/src/engine/supersede.rs:143-300`). Foreign graph
memberships and derived conclusions are dropped from the copy; every other
layer, confidence and source included, is copied onto the corrected value
(`:182-218`).

Nothing here is a belief state in the epistemic sense. A live row is believed
by the store until someone retracts it. Confidence is a number someone wrote.
Conflicts are reported, not resolved. The store never forgets: re-asserting a
retracted fact creates a new live row, because the idempotency check reads
only live rows.

```mermaid
%% caption: a statement row is inserted once and stamped retracted at most once; triggers in the file refuse everything else, and every read chooses rows through one function that crosses the two clocks
flowchart TD
  caller["Caller states valid time<br/>or leaves it unbounded"]
  caller --> w["assert, create, derive,<br/>import_bundle"]
  w --> idem{"Live row, same s p o,<br/>overlapping interval?"}
  idem -->|"yes"| same["Existing eid returned"]
  idem -->|"no"| row["New triple row<br/>t_add, v_from, v_to"]
  row --> corr["retract, supersede,<br/>cascade, cardinality one"]
  corr --> stamp["t_ret and ret_kind<br/>stamped once"]
  stamp --> trig["Triggers refuse DELETE,<br/>a second stamp, a backdate"]
  trig --> ev["event view:<br/>assert and retract by t"]
  ev --> saved["Saved answers marked<br/>stale or recheck"]
  saved ~~~ scan
  scan["scan_predicates:<br/>now, as-of, history,<br/>optional valid-at"]
  scan --> reads["SPARQL, Cypher, text,<br/>vector, recall, conflicts"]
  stamp -.->|"same fact asserted<br/>again: new live row"| w
  vol["volatile table:<br/>upsert and delete,<br/>no event"]
  reads ~~~ vol
  vol -->|"now view only"| reads
```

## 3. Architecture

A Cargo workspace. `tm-core` holds the term dictionary, the format-1 schema
and its triggers, the transaction engine and the views, behind an `Executor`
trait with no SQLite dependency. `tm-rusqlite` is the native SQLite host.
`tm-ir`, `tm-exec`, `tm-sparql` and `tm-cypher` share one logical IR and
planner. `tm-store` and `tm-redb` run the same engine over a redb key-value
file. `tiramemsu` is the facade (`Db`, `View`, `Tx`). Reasoning sits in
optional crates: N3 through eyeron, Datalog in `tm-datalog`, and λProlog
through lean-elpi's native library.

The store is one file. On SQLite: `term`, `tx` and `triple`, the `event`
view, an `embedding` table, saved-answer tables, lineage and merge maps, and
an FTS5 index when enabled (`crates/tm-core/src/storage/`). Forks are
separate files with an identity and lineage. There is no network server.

### Deployment and ergonomics

Nothing has to run besides the process. No key is needed to store anything,
and no model is called: embeddings are vectors the caller computes and passes
to `set_embedding`. It runs fully offline, on native SQLite, on SQLite
compiled to WebAssembly in a browser worker, or on redb. Install is a crate,
a PyPI wheel, an npm package or `tiramemsu-mcp --db ./memory.db`. The file is
inspectable with any SQLite client, but not repairable by hand: the triggers
refuse a delete or an edit, which is the point. ELPI needs a native library
from a separate release and is off in every package (`README.md:38`).

## 4. Essential Implementation Paths

- **Capture.** `Tx::write` (`crates/tm-core/src/engine/ops.rs:341-391`) runs
  one pipeline for assert, create, confirm and metadata: position and
  reserved-namespace checks, the interval check, value and subject types,
  schema-change validation, the idempotency lookup, unique and cardinality
  one, then `insert_row`. The transaction's number and instant are taken at
  `begin`, the instant from the clock and kept strictly increasing
  (`crates/tm-core/src/engine/mod.rs:638-644`).
- **Valid time.** `Valid` is a half-open interval whose `ALWAYS` default is
  unbounded at both ends (`crates/tm-core/src/report.rs:23-37`). The JSON
  bridge reads `validFrom` and `validTo` from the op
  (`bindings/json/src/tx.rs:127-133`) and MCP's `assert` passes them through
  (`crates/tiramemsu-mcp/src/tools.rs:187-211`, `:1068-1076`).
- **Correction.** `Tx::supersede`
  (`crates/tm-core/src/engine/supersede.rs:143-300`); `retract_root`
  (`crates/tm-core/src/engine/cascade.rs:85-101`); cardinality-one
  replacement in `unique_and_cardinality` (`ops.rs:397-453`).
- **Reads.** `scan_predicates` (`crates/tm-core/src/view.rs:108-134`) is the
  only code that writes time predicates; `read::triples`, text search, vector
  search, recall, bundles and conflicts all call it
  (`crates/tm-core/src/read.rs:82`, `crates/tm-core/src/text.rs:470`,
  `crates/tm-core/src/recall.rs:236`, `crates/tm-core/src/conflict.rs:214`).
- **Event log.** The `event` view (`crates/tm-core/src/storage/ddl_v1.sql:72-75`)
  and `events_since` (`crates/tm-core/src/read.rs:130-150`), exposed through
  the JSON bridge (`bindings/json/src/read.rs:775`).
- **Integrity.** `crates/tm-core/src/storage/ddl_v1.sql:77-108` and
  `ddl_date_guards.sql:4-19` on SQLite; `retract_returning_p` on redb, which
  refuses a retracted row in code and records the retraction in a
  `LOG_RET` table (`crates/tm-redb/src/store.rs:1651-1691`).
- **MCP.** `tools.rs` and `branches.rs` in `crates/tiramemsu-mcp/src/`; the
  read-only refusal comes before argument parsing (`tools.rs:1046-1053`).
- **Tests.** `crates/tm-core/tests/never_forget.rs`, `temporal_views.rs`,
  `supersede.rs`, `retraction_cascade.rs`;
  `crates/tiramemsu/tests/vector_recall.rs`, `text_retrieval.rs`;
  `crates/tiramemsu-mcp/tests/server.rs`.

## 5. Memory Data Model

```text
tx      (t PK, instant)                              immutable by trigger
triple  (eid PK, s, p, o, t_add, t_ret, v_from, v_to, ret_kind)
          t_ret NULL = live; ret_kind 0 explicit, 1 cascade, 2 supersede, 3 cardinality
          v_from / v_to NULL = unbounded
term    (id, tag, lex, dt, lang, num)                immutable by trigger
event   VIEW: (t_add, eid, 'assert') UNION (t_ret, eid, 'retract', ret_kind)
volatile(s, key, value, updated_at)                  upserted, no history
embedding (statement, model, vector)                 append-only by trigger
saved_answer (..., status 0 fresh | 1 recheck | 2 stale, cause_*)
```

Indexes split the two clocks: partial `live_*` covering indexes for
`t_ret IS NULL`, full `hist_*` indexes ordered by `t_add DESC` for time
travel, and `valid_p` over current beliefs
(`crates/tm-core/src/storage/ddl_v1.sql:42-54`). Provenance is ordinary
statements: `sys:author`, `sys:source` and `sys:reason` about a transaction,
`sys:confirmedBy` and `sys:supersedes` written by the engine
(`crates/tm-core/src/vocab.rs:62-71`). There is no user, agent or tenant
column on any table.

## 6. Retrieval Mechanics

Every read takes a view: now (`t_ret IS NULL`), as-of a transaction or an
instant (`t_add <= t AND (t_ret IS NULL OR t_ret > t)`, an instant resolving
to the last transaction at or before it), or history; any of the three may add
a valid-at instant (`crates/tm-core/src/view.rs:108-134`). Because one
function emits the predicates, a new read path inherits both clocks without
writing them again.

Text recall is FTS5 over string values, ranked by BM25 then by evidence
(confidence, confirmations, authors, recency), with the view and graph
filters in the same SQL (`crates/tm-core/src/text.rs:448-500`). Vector search
is exact over the stored embeddings and filters by view, predicate and graph
before ranking (`README.md:31`). `recall` fuses the two by reciprocal rank
with `rrf_k` 60 and can expand each hit to its layers and to statements about
its subject (`crates/tm-core/src/recall.rs:1-40`).

The default view is now with no valid-time filter: an MCP read without a
`view` gets `{"kind": "now"}` (`crates/tiramemsu-mcp/src/tools.rs:1057`), and
`ValidSel::Unfiltered` is the default (`crates/tm-core/src/view.rs:26-34`).
"Now" means what the store currently believes, not what is currently true. A
fact valid until March is returned in December unless the caller passes
`validAt`.

`View::conflicts` lists subject-predicate pairs with distinct objects whose
intervals overlap, with every statement's evidence, and writes nothing
(`crates/tm-core/src/conflict.rs:1-12`).

## 7. Write Mechanics

Writes are explicit calls, one transaction each, synchronous on the caller's
thread. A committed statement is visible to the next read; the text index is
updated inside the writing transaction. No background pass rewrites the
store. The redb engine flushes to disk on a timer or every thousand commits
unless `Immediate` durability is set. Dry runs, `with` speculation and failed
transactions leave no row and no event (`crates/tm-core/tests/temporal_views.rs:234-242`).

Nothing is extracted or summarised. An agent decides what to assert, and the
MCP `assert` tool takes subject, predicate, object, optional valid bounds and
an optional graph. There is no MCP `retract`: an MCP client corrects through
`supersede`, `revert` behind `--allow-revert`, or a cardinality-one
replacement. The Rust API and the JSON bridge retract directly
(`bindings/json/src/tx.rs:317`).

## 8. Agent Integration

`tiramemsu-mcp` serves one file over stdio. The default build lists 32 memory
tools: writes (`assert`, `confirm`, `supersede`, `derive`, `import_bundle`,
`set_embedding`), reads on a view, checkpoints and diffs, saved answers, and
N3 and Datalog reasoning. Ten branch tools add forks, preview, merge requests
and rebase. The operator chooses `--read-only`, budgets, `--allow-revert` and
`--allow-merge` at start-up (`crates/tiramemsu-mcp/src/config.rs:144-162`).
Every read result names its view and whether its provenance is complete.

**Branches are the review surface, and they are optional.** An agent may fork,
write in the fork with a `branch` argument, and `request_merge_back`, which
records a request for a reviewer (`crates/tiramemsu-mcp/src/branches.rs:677-688`).
Without `--allow-merge` the server offers no merge verb, and a person applies
the request with `tm merge-back PARENT CHILD`
(`crates/tiramemsu-cli/src/fork.rs:304`). With it, `merge_back` applies a
clean merge under the server's policy and queues the rest
(`branches.rs:466-490`).

## 9. Reliability, Safety, and Trust

**The append-only claim is enforced in the file, not in the library.**
`triple_no_delete`, `triple_retract_once` and `triple_no_replace` refuse a
delete, any change to a row other than one retraction stamp, and an
`INSERT OR REPLACE` that would delete silently; `term` and `tx` refuse delete
and update (`crates/tm-core/src/storage/ddl_v1.sql:77-108`). Format 4 adds
date guards: an insert or retraction must carry the active transaction's
number, above the committed watermark (`ddl_date_guards.sql:4-19`). A raw
SQL writer with the file open meets the same refusals, and
`never_forget.rs:37-90` tests them through a raw connection. The comment
states the limit: the guards assume schema and metadata are not deliberately
tampered with (`ddl_date_guards.sql:3`).

**That makes it the `audit_log` mark, with no actor in it.** The `event` view
is the mutation record: each assertion and each retraction with its kind and
transaction. Who made a change and why are statements a caller may add with
`Tx::meta` (`crates/tm-core/src/engine/ops.rs:207-212`). The MCP server
never writes one: `git grep` finds `author` in `crates/tiramemsu-mcp/src`
only in tool descriptions. The `volatile` table is outside the record by
design, "no eid, no history" (`lat.md/storage.md:214`), and reachable only
from the Rust `Tx` API.

**Bitemporal, and every read path takes it.** Valid time comes from the
caller or stays unbounded; no writer fills it from the clock (recorded
search below). `temporal_views.rs:141-171` combines an as-of transaction with
a valid-at instant and gets a different answer from now at the same instant.
The default now view not filtering valid time is the consumer-side risk
section 6 describes.

**Nothing can be erased.** Legal erasure is "planned as crypto-shredding"
and "not implemented" (`crates/tm-core/README.md:68`). Embeddings are
append-only by trigger too (`crates/tm-core/src/storage/ddl_embedding.sql:19-22`).
A password an agent asserts, or a person's address, stays in the file, in
history views and in its vector. For a single user's own notes that may be
acceptable; for memory about other people it is a compliance problem the
README names and does not solve.

**A correction keeps the old layers' word.** `supersede` copies confidence,
source and every other layer that is not a foreign membership or a derived
conclusion onto the new value (`crates/tm-core/src/engine/supersede.rs:182-218`).
A `source: chat-2026-09-29` that supported "acme" then annotates "globex".
The project's paper says copying them "would misrepresent the replacement"
and leaves exclusion to the application (`paper/layered-bitemporal-graphs.tex:1194-1197`);
`Patch` carries only the object and the bounds, so the API offers no
exclusion set (`crates/tm-core/src/report.rs:375-383`).

**Marks withheld, and why.**

- `tombstone`: no. A retraction is keyed on the row. `find_overlapping`
  reads only `t_ret IS NULL` (`ops.rs:466`), so asserting a retracted fact
  again creates a new live row. Datalog and ELPI constraints enforced at
  commit could refuse a value, but only a rule someone writes; no retraction
  produces one.
- `trust_state`: no. Live and retracted is a lifecycle of the transaction
  clock, the one deletion the store has. Confidence is a number used to break
  ranking ties. Saved answers carry fresh, recheck and stale, but they are
  cached query results, "derived records" outside the event log
  (`crates/tm-core/src/storage/ddl_saved_answers.sql:1-4`), and
  `saved_answer` returns a stale one with its status for the caller to check
  (`crates/tiramemsu/src/saved.rs:317`, `:1320`).
- `scope_enforced`: no. No table has a scope column. A memory is one file, a
  physical boundary; named graphs are optional filters the caller supplies on
  each query.
- `human_review`: no, and this is the close one. A merge request waits until
  a person runs `tm merge-back`, and without `--allow-merge` the agent has no
  verb that applies it (`branches.rs:254-262`, tested at
  `crates/tiramemsu-mcp/tests/server.rs:1733`). But the queue holds only what
  an agent chooses to stage. The same agent writes the main memory through
  `assert` with no queue, and no configuration closes that door:
  `--read-only` refuses `fork` too (`branches.rs:211-237`, tested at
  `server.rs:1599`). With `--allow-merge`, clean merges apply under a policy
  with no person.

## 10. Tests, Evals, and Benchmarks

The suite is large and specific to the invariants: raw-SQL trigger tests on
both SQLite hosts, view tests on each clock, cascade and supersede property
tests, and MCP integration tests of every gate named in section 9. CI runs
`cargo fmt`, `clippy -D warnings`, `cargo test --workspace`, the W3C SPARQL
suite, a feature matrix and the WebAssembly tests (`.github/workflows/ci.yml`).
I ran none of it.

`views_decide_which_embeddings_are_visible` carries `negative_eval`. It
stores paris at `[1, 0]` and lisbon at `[0.6, 0.8]`, retracts paris, and
requires the now search for `[1, 0]` to return exactly `[lisbon]`; as-of and
history return paris, and a valid-at instant past paris's interval returns
lisbon alone (`crates/tiramemsu/tests/vector_recall.rs:198-246`). The excluded
item is the nearest one, so an empty or unfiltered retriever fails.
`every_hit_satisfies_the_graph_and_the_valid_instant` asserts an exact hit
list that leaves out three same-text notes, by graph and by valid instant
(`crates/tiramemsu/tests/text_retrieval.rs:191-236`).

**The paper.** *Layered Bitemporal Graphs: Statement Identity, Two Clocks, and
Metagraphs as Tags*, revision 4, dated 3 October 2026, single author. The
arXiv package in `paper/arxiv/revision-4/` is marked "Prepared locally; not
submitted to arXiv"; the paper's README gives a Zenodo DOI. It is a calculus
of reference integrity, and it says it measures no "throughput, latency,
storage overhead, or agent-memory quality" (`paper/layered-bitemporal-graphs.tex:1222-1224`).

**Its checker's counts recompute from the committed code, and its output is
not committed.** The paper reports 2,470 reference graphs, 38,946 row
subsets, 618,820 intersection cases, 19,053 minimal cascades, 1,730
admissible corrections, 200 metagraph roundtrips, 8,400 snapshots and 1,000
journeys (`:1217-1221`). The results file it cites is `paper/review-v4/`,
which is not in the tree; the README says review material is kept outside
the repository. I recounted the exhaustive part with a standalone script
written from the loop bounds in `paper/artifact/check_model.py:21-42`, and
got 2,470, 38,946, 618,820 and 19,053. The 200, 8,400 and 1,000 follow from
the loop constants (`:94-107`, `:110-130`). The 1,730 corrections depend on
the seeded random generator and were not recomputed. The checker's docstring
still says "for paper revision 2" (`:1`).

The companion paper `statement-as-one-record/` commits its results:
`validation-counts.tex` matches `validation-results.json`, whose 217,625
candidate stores are the sum of its four by-size rows.

`bench/backends/` compares SQLite, redb and Oxigraph on a WatDiv-style graph,
with committed result files. The README's figures match them where I checked:
at 10⁵ statements, bulk load 7.10 s against 2.85 s, the Cypher 2-hop 1.94
ms against 0.32 ms and F1 13.9 ms against 6.7 ms; at 10⁶, F1 23.2 ms against
20.2 ms (`bench/backends/results-100000.json`, `results-1000000.json`). These are
database timings run on tiramemsu 0.8.0 on 27 October 2026, not memory
quality.

## 11. For Your Own Build

### Steal

- **Put the immutability in the file.** `BEFORE DELETE` and `BEFORE UPDATE`
  triggers with a single permitted transition make "never forget" hold for
  any writer that opens the database, not only for your library.
- **Write the time predicates in one function.** Every read path then gets
  as-of and valid-at for free, and a new path cannot forget them.
- **Make the event log a view over the fact table.** Assertions and
  retraction stamps already are the log; a second table can drift from the
  rows it describes.
- **Cascade retraction to everything built on a fact.** Layers and derived
  conclusions fall in the same transaction, and `dependents` shows the set
  before you commit.
- **Test the negative against the nearest neighbour.** Retract the item that
  would rank first and assert the exact list.

### Avoid

- **Append-only with no erasure path.** Decide how a secret or a person's
  data leaves before the first write; adding it later means a format change.
- **A default view that ignores valid time.** Expose "currently true" as the
  agent's default, and make "currently believed" the explicit choice.
- **Correction that copies evidence by default.** Make the caller say which
  layers carry over, or drop source and confidence unless asked.

### Fit

This suits one agent or one person who wants an auditable fact store with
time travel and can live with keeping everything forever. The engineering
is strong where a database's should be: integrity in the file, one time
model, typed errors, budgets, and tests of each invariant. It is a store, not
a memory policy. Nothing decides what to remember, extracts, reconciles a
contradiction or scopes a reader. Multi-tenant products, memory about third
parties, and anything subject to erasure requests should not adopt it before
the crypto-shredding the README plans exists.

## 12. Open Questions

- Will crypto-shredding cover embeddings and the FTS index as well as
  statement values, and how does it meet the triggers?
- Should the MCP server stamp `sys:author` with something the operator
  configures, so the event log names a writer?
- Would `supersede` take an exclusion set, as the paper's correction workflow
  describes?
- Is there a configuration intended where an agent writes only to forks, so
  that merge requests become a gate rather than an option?
- Will `paper/review-v4/` be committed, so the 1,730 corrections and the four
  engine probes can be checked from the tree?

## Appendix: File Index

- **Schema and integrity:** `crates/tm-core/src/storage/ddl_v1.sql`,
  `ddl_date_guards.sql`, `ddl_embedding.sql`, `ddl_saved_answers.sql`.
- **Engine:** `crates/tm-core/src/engine/ops.rs` (`write`, `retract`,
  `find_overlapping`, `meta`), `supersede.rs`, `cascade.rs`, `volatile.rs`,
  `mod.rs` (`begin`).
- **Views and reads:** `crates/tm-core/src/view.rs` (`scan_predicates`),
  `read.rs`, `text.rs`, `recall.rs`, `conflict.rs`.
- **redb:** `crates/tm-redb/src/store.rs` (`retract_returning_p`).
- **MCP:** `crates/tiramemsu-mcp/src/tools.rs`, `branches.rs`, `config.rs`.
- **Bridge:** `bindings/json/src/tx.rs`, `bindings/json/src/read.rs`.
- **Tests:** `crates/tm-core/tests/never_forget.rs`, `temporal_views.rs`;
  `crates/tiramemsu/tests/vector_recall.rs`, `text_retrieval.rs`;
  `crates/tiramemsu-mcp/tests/server.rs`.
- **Paper:** `paper/layered-bitemporal-graphs.tex`,
  `paper/artifact/check_model.py`, `paper/statement-as-one-record/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'Valid::from\([^)]*now|from: *Some\([^)]*now' -- crates bindings` (tests excluded) — no match; control `git grep -n -E 'Valid::from\(' -- crates` matches the README and benches.
- `git grep -n -i -E 'tenant|user_id|agent_id|namespace_id|owner_id' -- 'crates/*.rs' 'bindings/*'` (tests excluded) — no match; control `git grep -c -i -E 'tenant|user_id|agent_id' -- crates` matches `crates/tiramemsu/README.md`.
- `git grep -n -i -E 'author' -- crates/tiramemsu-mcp/src` — three tool descriptions (`tools.rs:324`, `:411`, `:478`); no write of `sys:author`.
- `git grep -n -i -E 'setVolatile|set_volatile|"volatile"' -- bindings crates/tiramemsu/src crates/tiramemsu-cli` — a coverage-reason name in `saved.rs` and a type in `bindings/node/lib/index.ts`; no bridge or CLI writer.
- `grep -n -E '^        name: "' crates/tiramemsu-mcp/src/tools.rs` — 37 tools, none named `retract`; the five ELPI tools are behind a non-default feature.
- `git grep -n -i -E 'fn supersede[a-z_]*|exclude' -- crates/tm-core/src/engine crates/tiramemsu/src/db.rs crates/tiramemsu/src/view.rs bindings/json/src` — `supersede` once, and `excluded` in the volatile upsert; no exclusion option.
- `git grep -n -i -E 'tombstone'` — design documents and proposals only; no code.
- `git ls-files paper | grep review` — one hit, `paper/arxiv/revision-4/layered-bitemporal-graphs-arxiv-preview-v4.pdf`; no `paper/review-v4/`.

## History

**2026-12-08** — [`bc1aa0219831477f1db83a99aaec656bbb31b131`](https://github.com/Volland/tiramemsu/commit/bc1aa0219831477f1db83a99aaec656bbb31b131) — first report, at a site commit after the 0.14.0 release, dated 8 December 2026. Three marks: `bitemporal`, `audit_log` and `negative_eval`; `human_review` withheld because main-memory writes bypass the merge queue ([section 9](#9-reliability-safety-and-trust)). Screened before reading from a full clone: `Cargo.toml`, `Cargo.lock`, the Node binding's package files and two crate manifests inside the 7-day cooldown; build-time execution at `bindings/node/build.rs`, `bindings/python/build.rs` and `bindings/python/tests/conftest.py`; `bindings/python/pyproject.toml` without a lockfile; a `CLAUDE.md` addressed to agents, read as data. Read with `git grep` and `sed`; nothing from the repository was installed, built or run. I recounted the paper's enumerated checks with a standalone script of my own.
