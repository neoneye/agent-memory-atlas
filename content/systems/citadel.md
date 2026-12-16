---
title: "Citadel"
eyebrow: "An encrypted embedded database whose memory engine forgets by destroying keys"
description: "An encrypted embedded Rust database whose memory engine stores raw atoms, recalls by fused vector and BM25 ranking, and forgets by destroying per-atom keys."
root: ../..
page_kind: system
source_name: "yp3y5akh0v/citadel"
source_url: https://github.com/yp3y5akh0v/citadel
archive_name: "yp3y5akh0v--citadel"
revision: 606a4de7d6e7fd8916679d2b690d2dadef0e7833
revision_url: https://github.com/yp3y5akh0v/citadel/commit/606a4de7d6e7fd8916679d2b690d2dadef0e7833
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE-APACHE, agreeing with Cargo.toml, every adapter's pyproject.toml and the plugin manifest; no rider. The vendored sql-json-path fork keeps RisingWave's Apache-2.0 LICENSE and a NOTICE"
size: "434,366 lines of Rust in 771 files and 14,235 lines of Python; the memory is crates/citadel-mem (45,063 lines with tests, engine.rs alone 14,315) and crates/citadel-mcp (14,347), over a SQL engine of about 201,000 lines"
activity: "683 commits from 11 March to 3 December 2026, all by Yuriy Peysakhov; the pin is the v3.2.0 tag"
tests: "8,519 Rust test attributes across the workspace, 669 of them in citadel-mem and 193 in citadel-mcp, and 657 Python test functions across the bindings and nine framework adapters"
capabilities: "scope_enforced, negative_eval"
capability_evidence:
  scope_enforced: "citadel-mem recall over a region, and the ADK adapter's app and user scope inside one region | crates/citadel-mem/src/engine.rs:6996, :7005-7009, :10409-10414, :9071-9075; packaging/citadeldb-google-adk/src/citadeldb_google_adk/memory.py:114-115, :278-288 | every recall query starts from region_id = $2 on an atoms table that regions of one width share, the sealed scan reads WHERE region_id = $1, and each encrypted region has its own key; the ADK adapter writes app and user into every payload and recalls with that object as a JSONB containment filter, applied after decryption on the sealed path. Limits: the MCP server serves one region per process and its payload_filter is the agent's to set or omit; graph expansion follows edges | crates/citadel-mem/tests/it/remember_recall.rs:67-85 regions_are_isolated; packaging/citadeldb-google-adk/tests/test_memory.py:85-90 test_users_do_not_see_each_other, :93-96 test_apps_do_not_see_each_other"
  negative_eval: "citadel-mem recall, superseded atoms and the ADK user boundary | crates/citadel-mem/tests/it/supersession.rs:43-66, :68-90, :92-114, :116-134; packaging/citadeldb-google-adk/tests/test_memory.py:85-90 | an old and a new fact share the query terms and are linked supersedes; recall must return the new id and must not return the old one, on plaintext and sealed regions and through recall_many, and include_superseded restores the old one in the same test. The ADK case stores one text per user and asserts Alice's search returns hers and not Bob's. regions_are_isolated asserts an empty result from an empty region, which cannot fail on its own | the cases cited"
stack_storage: "kv"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "An atom: one raw text with a kind, a JSON payload, an embedding, importance, a confidence number, an event-or-ingest timestamp, an optional expiry and an immutable flag; typed edges join atoms. No model writes or rewrites one"
  storage: "Citadel's own encrypted copy-on-write B+ tree file. Atoms in a per-width SQL table shared by regions of that width; an encrypted region seals each atom under its own key slot; edges, similarity policies and idempotency keys in fixed tables"
  retrieval: "Weighted fusion of ANN distance, an in-Rust BM25 rank, a 30-day recency half-life and importance, optional cross-encoder rerank by RRF, optional graph expansion; filters on region, kind, payload containment, expiry and live supersession"
  write: "Synchronous remember or remember_batch: embed, insert, optional derived_from edges, optional idempotency key; MCP mem_remember and mem_remember_batch, and nine framework adapters writing raw turns or documents"
  update_delete: "Correction is a new atom plus a supersedes edge; mem_update replaces a payload in place; adapters replace by key and delete the old row; forget destroys the atom key, deletes the row and its edges and returns an erasure receipt"
  scoping: "Region as a record key and a query predicate, and an encryption key per encrypted region; adapters add app, user, session, namespace or scope as payload filters; the MCP server serves one region per process"
  integration: "Rust and Python libraries, a C FFI and WebAssembly, an MCP stdio server with fifteen mem tools, a Claude Code plugin with one skill, and adapters for LangGraph, CrewAI, OpenAI Agents, Google ADK, LlamaIndex, LangChain, Haystack, Microsoft Agent Framework and Strands"
  background: "None in the memory engine; the MCP server's threads relay requests between processes sharing one vault and download models"
  trust: "Integrity, not belief: per-atom HMAC verification reports authentic, tampered, key_erased, missing or plaintext_unattested. Supersession hides a value only while the superseding atom lives; confidence is stored and read only by one eviction policy"
  strengths: "Forgetting is key destruction with a receipt, at store, region and atom grain; a correction is excluded on every recall path, plaintext and sealed, with committed tests that the old value stays out and the opt-in brings it back; capture needs no model"
  risks: "A correction lasts as long as the correcting atom: forgetting it, its expiry or mem_unlink returns the old value to recall, and nothing keeps the rejected text; the agent holds every verb including forget and evict; no memory mutation is logged; benchmark results are not recomputable from the tree"
---

## 1. Executive Summary

Citadel is an encrypted embedded database in Rust with SQL, key-value and vector
storage in one file. Its memory engine, `citadeldb-mem`, keeps raw text atoms in
named regions and recalls them by a fusion of vector, BM25, recency and
importance signals. It is served to agents through an MCP server, a Claude Code
plugin and nine framework adapters. No model writes or summarises memory.

The notable part is forgetting. An encrypted region seals each atom under its
own key slot, `forget` destroys the slot before it deletes the row, and the
caller gets an erasure receipt. Correction is the weak part. A superseding edge
hides the old atom only while the newer one lives, so forgetting the correction
brings the corrected value back. Nothing records a rejected value, and the agent
holds every write and erase verb.

## 2. Mental Model

An atom is whatever a caller stored: a fact the agent chose to keep, a raw turn
an adapter copied, or a document chunk. Each carries a `kind`, a text, a JSON
payload, `importance` and `confidence` floats, and one timestamp that is the
event time when supplied and the ingest clock otherwise
(`crates/citadel-mem/src/types.rs:245-260`). The engine treats atoms as stored
data. The MCP tool description and the plugin skill both say to treat recalled
text as untrusted (`crates/citadel-mcp/src/server/memory.rs:567-577`,
`plugin/skills/encrypted-memory/SKILL.md:17`).

There is no state field. An atom is live from insert until one of four things
ends it. Its `expires_at` passes and every read skips it. A newer live atom
links to it with `supersedes`, and default recall leaves it out. `forget`,
`evict` or a region drop erases it. Or a framework adapter replaces it under the
same key, which deletes the old row in the same transaction
(`crates/citadel-mem/src/engine.rs:4262-4267`).

Supersession is a derived condition, not a status. `live_supersession_exclusion`
removes an atom only when a `supersedes` edge points at it from an atom in the
same region whose own expiry has not passed (`engine.rs:11061-11071`). The
sealed path computes the same set in `superseded_ids` (`engine.rs:12907-12945`).
Forgetting an atom deletes every edge it touches (`engine.rs:12721-12725`). So
the old value returns to recall when its correction is forgotten, expires, or
is unlinked through `mem_unlink`. A committed test pins the expiry half as
intended behaviour (`engine_tests.rs:6930-6968`).

Who moves memory: the agent, through the MCP tools, or the application, through
an adapter. The plugin skill asks the agent to show the user what it will erase
and wait for confirmation (`SKILL.md:70-78`). That is a request to the model;
`mem_forget` takes ids and erases.

```mermaid
%% caption: Citadel stores raw atoms under a region key, hides a superseded atom only while its successor lives, and forgets by destroying the atom's key
flowchart TD
  w["mem_remember or an adapter<br/>raw text, no model"]
  w --> atom["Atom row: region_id,<br/>kind, sealed blob,<br/>own key slot"]
  atom --> rec{"recall in<br/>one region"}
  rec -->|"region, expiry,<br/>kind, payload"| fuse["Vector + BM25 +<br/>recency + importance,<br/>optional rerank"]
  fuse --> hits["Hits to the agent"]
  hits ~~~ fix
  fix["Correction: new atom<br/>plus mem_link supersedes"]
  fix --> hide["Old atom left out<br/>while the new one lives"]
  hide -->|"forget or expire<br/>the new atom,<br/>or mem_unlink"| back["Edge gone:<br/>old value ranks again"]
  back ~~~ fg
  fg["mem_forget on<br/>the old atom"]
  fg --> erase["Key slot destroyed,<br/>row and edges deleted,<br/>receipt returned"]
  erase -->|"same text<br/>remembered again"| atom
```

## 3. Architecture

The workspace is one Rust database with a memory engine on top. Storage is
`citadel` with copy-on-write B+ trees, shadow paging, AES-256-CTR with
HMAC-SHA256 per page, and a three-tier key hierarchy. `citadel-sql` provides
SQL, `citadel-vector` the `VECTOR(N)` type and an ANN index from the
`prism-ann` crate (`Cargo.toml:97`). Memory is `crates/citadel-mem`, and
`crates/citadel-mcp` serves it. `crates/citadel-ai` is an agent runtime that
uses the engine for its own state. Python, C and WebAssembly bindings wrap the
same engine, and `packaging/` holds the nine framework adapters.

The memory schema is six fixed tables plus one atoms table per embedding width
and metric (`engine.rs:1069-1110`, `:11926-11933`). An encrypted atoms table
has no plaintext column: text, payload and vector live in one `sealed` blob
beside a `key_slot` and `key_gen` (`engine.rs:11994-12007`). A plaintext table
carries a `VECTOR` column with an ANN index filtered on `region_id,kind`, and a
GIN index on the payload (`engine.rs:12017-12043`).

Embeddings come from a caller-supplied `Embedder`, or from `KodamaEmbedder` and
`CrossEncoder` behind the `kodama-embed` feature, which run local models on the
processor or a GPU through the `kodamaembed` crate
(`crates/citadel-mem/Cargo.toml:33-34`). The ANN engine and the embedding
runtime are dependencies from crates.io and were not read.

### Deployment and ergonomics

Nothing has to run besides the process. One encrypted file holds everything, and
a passphrase is required to open it. No API key is needed to store or recall;
the recommended setup downloads `e5-large` and `ms-marco-minilm` once with
`citadeldb-mcp pull`. The plugin's `.mcp.json` starts `uvx citadeldb-mcp==3.2.0
managed`, which downloads the two models on first start and serves a vault in
the folder the user chose (`plugin/.mcp.json`). Several MCP processes can share
one vault: the first holds it, later ones relay over an encrypted loopback
channel (`crates/citadel-mcp/src/relay.rs`, `holder.rs`). The store is not
human-readable. Citadel Studio, a desktop client, and the `citadel` CLI open it
with the passphrase.

## 4. Essential Implementation Paths

- **Capture.** MCP `mem_remember` validates sources and an optional idempotency
  key, then calls `remember_if_absent_keyed`, `remember` or `remember_derived`
  (`crates/citadel-mcp/src/server/memory.rs:1375-1404`). `remember` is
  `remember_derived` with no sources (`engine.rs:3914-3916`). The insert stamps
  `created_at` from the caller's event time or the wall clock
  (`engine.rs:5096`). `mem_remember_batch` requires a distinct key per entry and
  rejects the whole batch on a changed reuse (`memory.rs:1512-1545`).
- **Adapter capture.** The Microsoft Agent Framework context provider stores
  every user, assistant and system message of a turn verbatim in `after_run`
  and recalls before each run (`packaging/citadeldb-ms-agent-framework/src/citadeldb_ms_agent_framework/memory.py:128-162`).
  The ADK service writes session events with keys built from app, user,
  session and event id (`packaging/citadeldb-google-adk/src/citadeldb_google_adk/memory.py:127-187`).
- **Retrieval.** `recall` runs `recall_impl` (`engine.rs:6584-6588`,
  `:6858`). The plaintext path builds `region_id = $2`, kinds, payload
  containment, expiry and the supersession exclusion into one SQL query,
  over-fetches by ANN distance, ranks keyword terms with `assign_bm25_ranks`, and
  fuses (`engine.rs:6996-7034`). The sealed path takes ANN or scan candidates,
  drops superseded ids before any decrypt, rebinds each to its live key slot,
  and filters the payload after decryption (`engine.rs:9005-9035`,
  `:9066-9075`).
- **Correction.** No dedicated verb. The plugin skill tells the agent to store
  the corrected fact and call `mem_link` with `kind: supersedes`
  (`plugin/skills/encrypted-memory/SKILL.md:56-66`). `Supersedes` and
  `DependsOn` refuse cycles (`types.rs:369-413`).
- **Forget.** `forget_atoms` skips immutable atoms unless `force`, destroys
  each key slot, deletes rows and edges, and returns an `ErasureReceipt`
  (`engine.rs:7927-8003`). `forget_atoms_with_dependents` extends that over the
  reverse `derived_from` closure, capped at 10,000 atoms (`engine.rs:8005-8124`).
  MCP does not expose `delete_atoms`, and `force` needs a server started with
  `--allow-protected-memory-erasure` (`memory.rs:1-5`,
  `crates/citadel-mcp/src/serve.rs:22-24`, `:515`).
- **Eviction.** `evict` takes `Stale`, `Lru`, `Expired`, `LowImportance`,
  `PurgeRegion` or `PredicateMatch`, and crypto-erases what it removes
  (`types.rs:711-729`, `engine.rs:7702-7709`). `mem_evict` puts this on the
  agent's tool surface.
- **Integrity.** `verify_atoms` reads sealed bytes from disk, recomputes the
  id-bound HMAC and reports a verdict per id (`engine.rs:8136-8160`); MCP
  `mem_verify` and `mem_recall`'s `attest` flag return it.

## 5. Memory Data Model

Atoms carry `id`, `region_id`, `kind`, the sealed blob or the plaintext
`embedding`, `payload` and `text_content`, then `score`, `confidence`,
`access_count`, `immutable`, `created_at`, `accessed_at` and `expires_at`
(`engine.rs:11994-12031`). Regions record the embedder's model id, dimension,
metric, whether they are encrypted, and the region key slot
(`engine.rs:1071-1081`). Edges are `(src_id, dst_id, kind)` with a weight and a
JSONB `evidence_ref` (`engine.rs:1082-1088`). Edge kinds are `causes`,
`contradicts`, `refines`, `precedes`, `supersedes`, `derived_from`,
`depends_on` and `similar_to` (`types.rs:371-383`).

**Scope.** A region is the boundary. Regions of the same width and metric share
one atoms table, so the boundary is a column and a predicate, not a separate
file (`crates/citadel-mem/tests/it/remember_recall.rs:72`). An encrypted region
also has its own key. Inside a region, adapters keep their host's scope in the
payload: ADK writes `{"app", "user"}`, the Microsoft adapter `{"scope"}`, and
LangGraph an encoded namespace with its ancestors
(`citadeldb_google_adk/memory.py:114-115`,
`citadeldb_ms_agent_framework/memory.py:46-51`,
`packaging/citadeldb-langgraph/src/citadeldb_langgraph/store.py:98-128`).

**Time.** One clock per atom. `created_at` is the event time when the caller
supplies it and the ingest time when not; the other is not kept
(`types.rs:251-254`, `engine.rs:5096`). `RecallQuery::as_of_micros` moves the
recency anchor and filters nothing (`types.rs:500-503`).

**Provenance.** `remember_derived` writes `derived_from` edges in the same
transaction as the atom (`engine.rs:3918-3920`). `audit_provenance` checks that
each derived atom's closure reaches a non-derived atom within eight hops
(`crates/citadel-mem/src/graph/audit.rs:1-35`).

## 6. Retrieval Mechanics

Fusion weights default to semantic 0.45, keyword 0.2, recency 0.2 and
importance 0.15 (`types.rs:325-334`), with a 30-day recency half-life
(`crates/citadel-mem/src/fusion.rs:14`). BM25 runs in Rust over the candidate
pool rather than through SQL full-text search, so the plaintext and sealed
paths rank keywords the same way (`engine.rs:6994-6995`). A cross-encoder
reranks at most 256 candidates and fuses by reciprocal rank with `k = 20`
(`fusion.rs:17`, `types.rs:360-367`). `confidence` is carried on each candidate
and does not enter the score (`fusion.rs:28`, `:42`).

MCP `mem_recall` defaults differ from the library. Recency is weighted zero and
only `evidence`, `fact` and `reflection` kinds are searched unless `kinds`
replaces the guard (`memory.rs:567-577`,
`crates/citadel-mem/src/profile.rs:12`). The tool's own description says graph
expansion can return superseded atoms through edges.

Retrieval is tool-mediated over MCP: the skill asks the agent to call
`mem_recall` before work that may depend on an earlier session
(`SKILL.md:20-33`). The Microsoft adapter injects automatically, a
`## Memories` user message with up to five distinct texts
(`citadeldb_ms_agent_framework/memory.py:128-145`). The bound on injected
text is `k`, in atoms rather than tokens.

## 7. Write Mechanics

Writes are synchronous and model-free. The caller blocks on the embedder and
one transaction; a remembered atom is recallable when the call returns.
Deduplication is opt-in through idempotency keys. `memory_idempotency` stores a
MAC of the key and of the request, and a changed request under a used key is
refused, or, through `remember_replacing_keyed`, replaces the earlier atom and
deletes it (`engine.rs:1103-1110`, `:4262-4267`, `:4390-4396`). Seven adapters
write through the replacing form; the Microsoft Agent Framework and OpenAI
Agents adapters do not.

`mem_update` replaces a live mutable atom's payload in place and keeps its id,
edges and embedding (`engine.rs:6415-6416`). Text cannot be edited. `mem_evolve`
recomputes an atom's similarity edges and importance. No background pass
rewrites the store; the engine starts no threads of its own.

Agent-generated facts are stored as given: `mem_remember` checks the shape,
the source ids and the key, then writes the text (`memory.rs:1375-1404`). The
defence against injected instructions is the advice to treat recalled text as
data.

### Operational cost

Each write costs one embedding call and one fsynced commit;
`remember_batch` batches both. Recall on an encrypted region decrypts its
candidates, which is why the sealed path drops superseded ids first. The LoCoMo
results file reports p95 recall latency of 0.7 to 1.7 s under load and 447 to
516 ms idle for a top-50 with reranking (`crates/citadel-membench/RESULTS.md:35`,
`:43-44`). Injection over MCP is whatever the agent asks for, `k` defaulting
to 5.

## 8. Agent Integration

The MCP server registers fifteen tools: seven reads (`mem_recall`, `mem_fetch`,
`mem_get`, `mem_edges`, `mem_profile`, `mem_summarize`, `mem_verify`) and eight
writes (`mem_remember`, `mem_remember_batch`, `mem_update`, `mem_link`,
`mem_unlink`, `mem_evolve`, `mem_evict`, `mem_forget`)
(`memory.rs:22-40`). The agent holds all of them. One server process serves one
region, `default` unless `--region` names another (`serve.rs:469`, `:502`).

The Claude Code plugin adds no hook. It is a manifest, an `.mcp.json` and one
skill telling the agent when to recall, store, correct and forget. Memory is
agent-controlled over MCP and application-controlled through the adapters,
which implement each host's own interface: LangGraph `BaseStore`, CrewAI
`StorageBackend`, OpenAI Agents `Session`, ADK `BaseMemoryService`, LlamaIndex
and LangChain vector stores, Haystack `DocumentStore`, Microsoft
`HistoryProvider` and `ContextProvider`, and Strands `SessionRepository`.

`crates/citadel-ai` uses the engine as its own state store: goals, tasks,
hypotheses, evidence, reflections, a superseded self-model chain, and an
immutable hash-chained `audit` atom per co-instantiation check
(`crates/citadel-ai/src/graph.rs:1066-1124`). It is not on the MCP or plugin
path.

## 9. Reliability, Safety, and Trust

**Erasure is what the design guarantees.** Key destruction precedes row deletion,
and cleanup after it runs uncancelled so a completed erasure returns its
receipt (`engine.rs:7932-7934`, `:8098-8101`). Per-atom erasure needs
`enable_region_keys(true)` and an encrypted region; on a plaintext region
forget is a logical delete and the receipt says so. The README states the
limit: backups taken before erasure, copied keys and exported plaintext are
outside it.

**Correction is not durable.** Supersession is an edge from a live atom. The
three ways it lapses are all on the agent's tool surface: `mem_forget` on the
newer atom deletes the edge (`engine.rs:12721-12725`), an `expires_at` on it
ends the exclusion (`engine.rs:11068`), and `mem_unlink` removes it
(`memory.rs:1631-1679`). Forgetting the old atom works, but the same text
remembered again is a new atom with nothing standing against it. The forget
path also deletes the atom's idempotency row (`engine.rs:12704-12707`).

**No mutation record.** The database keeps an HMAC-chained audit log, enabled by
default, whose closed event vocabulary is database lifecycle: created, opened,
closed, passphrase changed, key backup exported, backup created, compaction and
integrity check (`citadel/src/audit.rs:31-58`). No memory write, update, link or
forget produces an entry. The erasure receipt is returned to the caller and not
stored.

**Trust is integrity.** `mem_verify` distinguishes `authentic`, `tampered`,
`key_erased`, `missing` and `plaintext_unattested`. That establishes the bytes
are the ones written, not that the claim is true. `confidence` is read by the
`LowImportance` eviction policy and by nothing that filters recall
(`types.rs:720-724`).

**Agent reach.** `force` and `PurgeRegion` need an operator flag at server
start (`serve.rs:22-24`). Ordinary `mem_forget` and `mem_evict` with `Lru`,
`Stale` or `LowImportance` erase without one, and erasure cannot be undone.

## 10. Tests, Evals, and Benchmarks

`crates/citadel-mem` carries 669 test attributes. The ones bearing on memory
semantics are concrete. `tests/it/supersession.rs` stores an old and a new fact
sharing the query terms, links them, and asserts the new id is returned and
the old one is not, on plaintext and sealed regions, through `recall_many`, and
down a three-atom chain; `include_superseded` restores the old one in the same
test (`supersession.rs:43-134`). That is a negative retrieval assertion about a
corrected value, with a positive control in each case.

`foreign_or_expired_superseders_do_not_hide_a_live_local_atom` pins that an
expired or foreign superseder does not hide its target
(`crates/citadel-mem/src/engine_tests.rs:6930-6968`). The suite has no case that
forgets a superseding atom and asserts what recall then returns. Region
isolation is tested by `regions_are_isolated`, which asserts an empty result
from a region holding nothing (`remember_recall.rs:67-85`). That case cannot
fail on its own; the ADK adapter's `test_users_do_not_see_each_other` can,
because Alice's own text must come back beside Bob's absence
(`packaging/citadeldb-google-adk/tests/test_memory.py:85-90`).

`RESULTS.md` reports LoCoMo at 87.2% as the mean of three runs measured
2026-08-18 with `gpt-4o-mini` as reader and judge, and LongMemEval_S
([arXiv:2410.10813](https://arxiv.org/abs/2410.10813)) at 86.2% in one run with a
`gpt-4o` reader (`RESULTS.md:22-35`, `:95-111`). It compares the first figure
with full-context and other systems' numbers from the Mem0 paper,
[arXiv:2504.19413](https://arxiv.org/abs/2504.19413), and says the paper's results
were not reproduced. The file says neither benchmark was rerun for Citadel 2.3
(`RESULTS.md:5`); the pin is 3.2.0. The harness is committed
(`crates/citadel-membench`), and its `.gitignore` excludes `runs/` and every
`*-report.json` and `*-audit.json`, so no headline recomputes from the tree.
The LoCoMo memory is built by the harness with photo captions and date
prefixes, not through the MCP path. No paper describes Citadel itself.

Missing before trusting the correction path: a test that forgets or unlinks a
superseding atom and asserts the old value stays out, and one that re-remembers
a forgotten text.

## 11. For Your Own Build

### Steal

- **Make forgetting key destruction, and return a receipt.** One key slot per
  atom, destroyed before the row is deleted, with the count of slots erased and
  the ids an immutability flag protected.
- **Apply the correction filter before decrypting.** Dropping superseded ids
  ahead of any cache read or decrypt keeps the sealed path's cost and its
  answer the same as the plaintext path's.
- **Test the correction both ways in one case.** Assert the old value is gone
  by default and present with the opt-in, so a filter that drops everything
  fails.
- **Rank keywords in your own code when two storage paths must agree.** A BM25
  pass over the candidate pool gives plaintext and encrypted regions one
  ranking.

### Avoid

- **A correction that lives on the corrector.** If the record of a correction
  is an edge that dies with either endpoint, any delete of the newer fact is an
  undo. Keep the rejected value keyed on its text, or refuse to delete a
  superseding atom without resolving its target.
- **Erase verbs on the producer's tool surface, gated only by skill prose.** A
  skill asking the model to confirm first does not constrain the call.
- **An audit log that records the database and not the memory.** Lifecycle
  events do not answer why a fact changed.

### Fit

Citadel suits a developer who wants memory in one encrypted local file, needs
forgetting that survives a stolen disk, and is content to let the agent or the
application decide what to keep. Its adapters make it a drop-in store for nine
frameworks. It is a storage engine with careful erasure, not a belief system:
anyone who needs corrections to hold against a re-extraction, a review step, or
a record of who changed what must build those above it.

## 12. Open Questions

- Should forgetting an atom that supersedes another require the caller to
  forget or keep the target explicitly?
- Will the LoCoMo and LongMemEval runs be repeated at a 3.x release, with the
  per-question reports committed?
- Is `confidence` meant to filter recall, or only to choose eviction victims?
- Does the shared-vault relay record which client session made each write?

## Appendix: File Index

- **Storage and schema:** `crates/citadel-mem/src/engine.rs` (`BOOTSTRAP_SQL`,
  `ensure_atoms_table`, `delete_atoms_statements`),
  `crates/citadel-mem/src/types.rs` (`AtomInput`, `EdgeKind`, `RecallQuery`,
  `EvictionPolicy`).
- **Write path:** `engine.rs` (`remember`, `remember_derived`,
  `remember_if_absent_keyed`, `remember_replacing_keyed_batch`,
  `update_atom_payload`, `link_in_region`).
- **Retrieval:** `engine.rs` (`recall_impl`, `live_supersession_exclusion`,
  `superseded_ids`, `decrypt_scan`, `assign_bm25_ranks`),
  `crates/citadel-mem/src/fusion.rs`, `crates/citadel-mem/src/profile.rs`.
- **Forget and erase:** `engine.rs` (`forget_atoms`,
  `forget_atoms_with_dependents`, `evict`, `erase_and_delete`).
- **MCP and plugin:** `crates/citadel-mcp/src/server/memory.rs`,
  `crates/citadel-mcp/src/serve.rs`, `plugin/skills/encrypted-memory/SKILL.md`,
  `plugin/.mcp.json`.
- **Adapters:** `packaging/citadeldb-google-adk/src/citadeldb_google_adk/memory.py`,
  `packaging/citadeldb-ms-agent-framework/src/citadeldb_ms_agent_framework/memory.py`,
  `packaging/citadeldb-langgraph/src/citadeldb_langgraph/store.py`.
- **Database audit log:** `citadel/src/audit.rs`.
- **Tests and evals:** `crates/citadel-mem/tests/it/supersession.rs`,
  `tests/it/remember_recall.rs`, `src/engine_tests.rs`,
  `packaging/citadeldb-google-adk/tests/test_memory.py`,
  `crates/citadel-membench/RESULTS.md`.

Not read: `citadel-sql`, `citadel-txn`, `citadel-buffer`, `citadel-crypto`
beyond the key-file audit flags, `citadel-sync`, `citadel-studio`, the FFI and
WebAssembly bindings, the membench harness code, `citadel-ai` beyond its use of
the engine, and six of the nine adapters beyond their write calls.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'AuditEventType::[A-Za-z]+' -- '*.rs'` — only the eight
  lifecycle variants and `from`; no memory event. Control: the same pattern
  returns 44 `DatabaseOpened` uses.
- `git grep -n -i -E 'mutation_log|memory_audit|memory_events|audit_log' -- crates/citadel-mem crates/citadel-mcp`
  — no match. Control: `git grep -c -i supersed -- crates/citadel-mcp/src`
  matches.
- `git grep -n -i -E 'tombstone|rejected' -- crates/citadel-mem/src crates/citadel-mcp/src`
  — `tombstone` names destroyed key slots (`types.rs:736`, `engine.rs:2017`);
  `rejected` names refused frames, keys and caches. No value-keyed record.
- `git grep -n -i -E 'approve|approval|pending_review|needs_review' -- crates/citadel-mem/src crates/citadel-mcp/src packaging plugin`
  — no match. Control: `git grep -c -i confirm -- plugin` matches the skill.
- `grep -n confidence crates/citadel-mem/src/fusion.rs` — the field and three
  test constructors; no use in a score.
- `git grep -n -E 'remember_replacing_keyed' -- ':!crates/citadel-mem/src/engine.rs' ':!*tests*'`
  — the Python binding and seven adapters (CrewAI, ADK, Haystack, LangChain,
  LangGraph, LlamaIndex, Strands).
- `git grep -n -i -E 'supersed' -- crates/citadel-mem/src/engine_tests.rs crates/citadel-mem/tests crates/citadel-mcp | grep -i -E 'expir|forget|erase|ttl'`
  — the expired-superseder test and three re-embed cases; none forgets a
  superseding atom and recalls.
- `git ls-files crates/citadel-membench | grep -c -E 'json|jsonl'` — 0.
- `git ls-files plugin` — manifest, icon, `.mcp.json`, README and one skill; no
  hooks file.
- `git grep -n -E 'thread::spawn|tokio::spawn' -- crates/citadel-mem/src` — no
  match outside tests. Control: the same pattern matches
  `crates/citadel-mcp/src/holder.rs:118`.

## History

**2026-12-15** — [`606a4de7d6e7fd8916679d2b690d2dadef0e7833`](https://github.com/yp3y5akh0v/citadel/commit/606a4de7d6e7fd8916679d2b690d2dadef0e7833) — first report, at the v3.2.0 tag (a documentation commit dated 3 December 2026), taken from the triage ranked pool. Two marks, `scope_enforced` and `negative_eval`; the near-misses are in [section 9](#9-reliability-safety-and-trust). Screened before reading: four auto-run surfaces (the Claude Code marketplace and plugin manifests, the plugin's `.mcp.json` and the MCP registry `server.json`), three build-time execution points (two `build.rs` and a pytest `conftest.py`), and seven adapter `pyproject.toml` files with floating dependencies. Read with `git grep` and `sed`; nothing installed, built or run.
