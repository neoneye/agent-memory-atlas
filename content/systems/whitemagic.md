---
title: "WhiteMagic"
eyebrow: "A Rust MCP memory server whose temporal ledger keeps two clocks beside a recall path that keeps one"
description: "A Rust MCP memory server over LMDB: lexical recall with galaxy views, a revision log, and a hash-chained ledger answering as-of questions on two clocks."
root: ../..
page_kind: system
source_name: "lbailey94/whitemagic"
source_url: https://github.com/lbailey94/whitemagic
archive_name: "lbailey94--whitemagic"
revision: 1cb2313744d3e584043daedcc56238eb4b65c542
revision_url: https://github.com/lbailey94/whitemagic/commit/1cb2313744d3e584043daedcc56238eb4b65c542
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, agreeing with Cargo.toml, CITATION.cff and the npm wrapper; no rider. TERMS_OF_SERVICE.md says use is acceptance of terms the authors may update. Vendored candle-core is MIT OR Apache-2.0"
size: "169,833 lines of Rust in 170 files under crates/, vendored candle-core excluded; the memory path is wm-gen3-core's ops.rs (14,553 lines), store.rs (4,388) and temporal.rs (914), and the MCP bridge.rs (14,632)"
activity: "1,018 commits from 6 September to 9 December 2026, 954 of them by the WhiteMagic AI account and 42 by lucas!; version 11.3.0, open alpha"
tests: "936 Rust test attributes in 139 files under crates/, run by ci.yml; the README's 256-query temporal suite has no committed generator or result"
capabilities: "bitemporal, scope_enforced, audit_log, negative_eval"
capability_evidence:
  bitemporal: "the temporal assertion ledger beside the record store | crates/wm-gen3-core/src/temporal.rs:99, :222-243, crates/wm-gen3-core/src/ops.rs:1177-1409, :1431-1668, crates/wm-gen3-harness/src/bridge.rs:1952-1972 | memory.temporal_assert (MCP full profile and the wm temporal-assert CLI) appends an assertion carrying the caller's valid_from and valid_until, each an instant, unbounded or unknown, and a store-assigned recorded_at, to a SHA-256-chained JSONL ledger; temporal_query in as_of mode takes valid_at and an optional known_at, drops assertions recorded after known_at, ends a superseded assertion at its correction's valid_from only when the correction was recorded by known_at, and returns resolved, conflict, time_unknown or no_evidence. Limit: memory.search never reads the ledger, so recall itself has one clock | crates/wm-gen3-core/src/ops.rs:9612-9753"
  scope_enforced: "lexical recall over the LMDB record store | crates/wm-gen3-core/src/ops.rs:975-983, :3242-3249, :3369-3375, crates/wm-gen3-harness/src/bridge.rs:3021-3030, :3123, :919-931 | memory.create writes the galaxy into the record's source as corpus:galaxy:tags, and a recall with scope set retains only candidates whose source parses to exactly that label, before scoring. Limits: the filter applies only when the caller passes scope, which the cyberbrain memory_recall tool advertises and the full profile's memory.search does not (it advertises galaxy, which the handler never reads); session turns are stored under session:id, carry no label and are excluded from every scoped recall | crates/wm-gen3-core/src/ops.rs:10527-10541"
  audit_log: "store-root JSONL sidecars written by the update and erase paths | crates/wm-gen3-core/src/ops.rs:7028-7051, :7867-7943, :8465-8535, crates/wm-gen3-harness/src/bridge.rs:3736-3935 | append_store_sidecar opens with append(true), writes one line and fsyncs; memory.update appends a RevisionEntry to revisions.jsonl with revision number, prior and new record ids, both content SHA-256s, timestamp, reason and tags, and memory.revisions verify recomputes the hashes; erase_record_certified appends record id, content SHA-256, reason and residue digest to erasures.jsonl, and intake batches go to journal.jsonl. No production path rewrites these files; creates are recorded as a hash of the id list, not per record | crates/wm-gen3-core/src/ops.rs:12513-12554"
  negative_eval: "scope views on lexical recall | crates/wm-gen3-core/src/ops.rs:10527-10559 | scope_view_selects_only_label_records stores five records sharing the query terms under L1, L2, no label, an empty label and a malformed source, asserts a scoped recall for L1 returns exactly one hit with source corpus:L1:t, and asserts the unscoped recall returns all five; scope_view_cannot_crowd_out asserts three higher-ranked out-of-view records do not displace the in-view one at candidate_limit 1 | crates/wm-gen3-core/src/ops.rs:10527-10559"
stack_storage: "kv, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "An evidence record: text, a source string that carries the galaxy and tags, a domain (reported, system or simulated from MCP), a class, a status that is always persistent, and a logical creation id. Beside it, session turns, checkpoints, temporal assertions, revision entries and belief claims in JSONL sidecars"
  storage: "One LMDB environment with records, postings, embeddings, embed cache, relations, intake receipts and nullifiers; JSONL sidecars at the store root for revisions, erasures, pins, beliefs, the temporal ledger, the session log and the run journal"
  retrieval: "BM25 over LMDB postings by default; a dense projection when the server starts with --projection or WM_GEN3_PROJECTION=1; optional scope view by galaxy label before scoring; superseded records demoted to a third stratum and still returned; a separate as-of query over the temporal ledger"
  write: "The agent calls memory.create, session.record, session.checkpoint or memory.ingest; each write is one synchronous LMDB commit with an intake receipt, refused for noise classes and exact duplicates of live records. No model extracts anything"
  update_delete: "memory.update writes a new record and a revision entry, and a Supersedes relation demotes the old one in recall; memory.erase_certified purges the record, its postings, vector, relations and cache entry and logs the content hash, which nothing reads, so the same text can be stored again"
  scoping: "Galaxy label inside the source string, applied by recall when the caller passes scope; session turns carry no label; one store per --store path for a trusted single user"
  integration: "A wm binary serving MCP over stdio or HTTP with cyberbrain, codemode and full profiles, a wm meta-tool that routes by name or by natural language, and a CLI for remember, recall, temporal-assert, temporal-query, backup, restore and dream"
  background: "None inside the server; dreaming, sweep and compaction run when invoked from the CLI or a route"
  trust: "A record's domain and the caller's source string are provenance labels, not filters; a temporal query reports resolved, conflict, time unknown or no evidence; a separate belief ledger carries falsified, stale and expired states that only the unadvertised belief.list route filters"
  strengths: "A temporal ledger that keeps valid time and record time apart, answers as-of with a knowledge cutoff, hash-chains every row and rereads it before acknowledging; scope applied before scoring with a crowd-out test; fsynced append-only sidecars; explicit refusals for encrypted stores and erased records"
  risks: "Search returns superseded records, and a query containing was, old or previous lifts their penalty; the full profile advertises search filters the handler never reads; erasure certifies zero residue while the session log and temporal ledger keep the text; an erased value can be stored again"
---

## 1. Executive Summary

WhiteMagic is a local MCP memory server written in Rust. One `wm` binary
keeps an agent's notes, session turns and checkpoints in an LMDB store and
recalls them by BM25, with an optional dense projection. The notable part
sits beside recall: a temporal ledger that records when a fact held apart
from when the store learned it, and answers as-of questions with a knowledge
cutoff. The weakness is that `memory.search` never consults that ledger, and
returns superseded records, demoted but present.

The rest of the tree is much larger than the memory path. It holds a
"sovereign cognitive kernel" vocabulary of galaxies, sutras, mandalas, dream
cycles, a belief ledger, a P2P mesh and a hosted Memory Crystal client. This
report reads the record store, the recall path, the update and erase paths,
the temporal ledger and the MCP bridge. Most commits are by an account
named *WhiteMagic AI*, and the code comments cite papers and internal
specification ids for nearly every mechanism.

**Licence.** MIT, with a `TERMS_OF_SERVICE.md` that says *"By using the
software, you agree to these terms"* and that the terms *"may be updated as
the project evolves"* (§2, §6). The added terms are lawful-use clauses. The
README's scorecard rests on hosted services (`mcp.whitemagic.dev`,
`api.whitemagic.dev`) whose server code is not in this tree.

## 2. Mental Model

A memory is an evidence record. Its content and source are fixed when it is
written, and nothing edits it in place. The source string carries the galaxy:
`memory.create` turns `galaxy` and `tags` into `corpus:<galaxy>:<tags>`
(`crates/wm-gen3-harness/src/bridge.rs:3021-3030`). A record also carries a
domain (`reported` unless the caller says `system` or `simulated`), a class
and a `RecordStatus`. The status has four values and every writer sets
`Persistent` (`crates/wm-gen3-core/src/evidence.rs:39-46`).

**A record stops being current in one way: a later record supersedes it.**
`memory.update` writes the new content as a new record, appends a revision
entry, and writes a `Supersedes` relation from new to old
(`crates/wm-gen3-core/src/ops.rs:7867-7943`). Recall then marks the old record
with its successor and ranks it below current ones. It does not drop it. A
committed test asserts that a superseded record comes back from a default
recall, marked (`crates/wm-gen3-core/src/ops.rs:12526-12542`).

**A record dies in one way: certified erasure.** `memory.erase_certified`
purges the record and every LMDB index that names it
(`crates/wm-gen3-core/src/ops.rs:8465-8535`). Nothing remembers the value as
rejected. The erasure log holds its hash and no code reads it, so storing the
same text again makes a new live record.

**Time of truth lives in a second store.** A temporal assertion attaches a
namespace, subject, predicate, value and a valid interval to an existing
record. The store stamps `recorded_at`. A correction names the assertion it
supersedes and must point at a record that the revision log already connects
to the old one. The query answers "what held at T, as known at K" with one of
four statuses, and the module states that the result is evidence, not
verified fact (`crates/wm-gen3-core/src/temporal.rs:1-4`).

```mermaid
%% caption: WhiteMagic's recall path keeps one clock and demotes a superseded record; the temporal ledger beside it keeps two and is not read by recall
flowchart TD
  subgraph writers [Writers]
    direction TB
    create["memory.create<br/>source corpus:galaxy:tags"]
    turn["session.record<br/>source session:id"]
    create ~~~ turn
  end
  writers --> lmdb["LMDB record,<br/>BM25 postings,<br/>intake receipt"]
  lmdb --> update["memory.update<br/>writes a new record"]
  update --> revs["revisions.jsonl<br/>both hashes, reason"]
  update --> rel["Supersedes relation"]
  rel --> recall{"memory.search<br/>scope passed?"}
  recall -->|"yes"| view["Label match only;<br/>session turns never match"]
  recall -->|"no"| all["Whole store"]
  view --> rank["Superseded: stratum 2,<br/>key x 0.4, still returned"]
  all --> rank
  rank --> hist["'was', 'old', 'previous'<br/>in the query:<br/>penalty lifted"]
  hist ~~~ assert
  assert["memory.temporal_assert<br/>valid_from, valid_until"]
  assert --> ledger["temporal-assertions-v1.jsonl<br/>recorded_at, hash chain"]
  ledger --> asof["temporal_query as_of<br/>valid_at, known_at"]
  asof --> status["resolved, conflict,<br/>time_unknown,<br/>no_evidence"]
  status ~~~ erase
  erase["memory.erase_certified"]
  erase --> purge["LMDB rows purged,<br/>zero residue certified"]
  purge --> eras["erasures.jsonl hash,<br/>read by nothing"]
  eras --> again["Same text accepted<br/>by memory.create"]
```

## 3. Architecture

A Cargo workspace of seven crates. `wm-gen3-core` holds the store
(`store.rs`), the `Substrate` that owns recall, intake, revisions, erasure,
beliefs and the temporal ledger (`ops.rs`), and dozens of modules outside the
memory path. `wm-gen3-harness` holds the `wm` CLI (`src/bin/wm.rs`), the MCP
server (`src/mcp_server.rs`) and the bridge that maps tool names to substrate
calls (`src/bridge.rs`). `wm-gen3-vault`, `wm-gen3-shm` and `wm-sandbox` are
cold storage, shared memory and Landlock confinement.

Everything durable sits under the `--store` directory. LMDB holds records,
postings, embeddings, an embedding cache, relations, intake receipts and
capability nullifiers (`crates/wm-gen3-core/src/store.rs:43-49`). JSONL
sidecars beside it hold `revisions.jsonl`, `erasures.jsonl`, `pins.jsonl`,
`beliefs.jsonl`, `revision_intents.jsonl`, `compensations.jsonl`,
`session_log.jsonl`, `journal.jsonl` and `temporal-assertions-v1.jsonl`.

The harness depends on the core with the `operator` feature on
(`crates/wm-gen3-harness/Cargo.toml:40`). The core's manifest describes that
feature as operator-side construction *"Never enabled by the adaptive layer"*
(`crates/wm-gen3-core/Cargo.toml:17-19`). In the shipped binary, every MCP
write mints the `RatifiedChannel` it is then checked against. `memory.create`
mints `wm-hybrid-bridge` (`crates/wm-gen3-harness/src/bridge.rs:3038`).
`memory.temporal_assert` installs one channel and passes a second of the same
name, and a name comparison is all `assert_temporal`'s authority check does
(`crates/wm-gen3-harness/src/bridge.rs:1958-1959`,
`crates/wm-gen3-core/src/ops.rs:1185-1194`). The capability is a type-level
marker, not a boundary between the agent and the operator.

### Deployment and ergonomics

Nothing else has to run. The store is LMDB plus JSONL, local, and needs no
API key to store or recall. Lexical recall is the default. The dense
projection loads a local model only when `serve` gets `--projection` or
`WM_GEN3_PROJECTION=1` with an embedding cache directory
(`crates/wm-gen3-harness/src/bin/wm.rs:4369-4380`). Install is a release
binary from a `curl | sh` script or `cargo build --release`; the 11.x line
ships for Linux and Apple Silicon only. The sidecars are readable by hand;
LMDB needs `wm` or the `mdb_*` tools. `wm backup` and `wm restore` copy the
store with a SHA-256 manifest. A temporal ledger is refused on an encrypted
store, with the reason in the error
(`crates/wm-gen3-core/src/ops.rs:1145-1155`).

## 4. Essential Implementation Paths

**Capture.** `handle_memory_create` builds the source, mints the intake
channel and calls `remember_batch`
(`crates/wm-gen3-harness/src/bridge.rs:2972-3099`). `remember_batch` wraps
each item in an `IntakeRequest` (`crates/wm-gen3-core/src/ops.rs:2823-2910`).
`remember_authorized` refuses noise classes and exact duplicates of live
records, then `commit_intake` writes the record, its postings and a receipt
in one LMDB transaction (`:2917-3070`,
`crates/wm-gen3-core/src/store.rs:1126`). `session.record` appends the turn to
`session_log.jsonl` and, when novel, copies it into the store under
`session:<id>` (`crates/wm-gen3-harness/src/bridge.rs:5081-5135`).

**Recall.** `handle_memory_search` reads `query`, `limit`, `historical`,
`scope`, `resonance`, `branch` and `commit` into a `RecallQuery` and calls
`Substrate::recall` (`crates/wm-gen3-harness/src/bridge.rs:3101-3233`).
Recall tokenises, scores BM25 from postings, applies the scope view, adds the
dense arm when enabled, demotes superseded records, sorts by stratum then
score, and builds hits (`crates/wm-gen3-core/src/ops.rs:3264-5713`; the
filter at `:3369-3375`, demotion at `:4522-4547`, sort at `:5286-5298`).

**Update.** `handle_memory_update` checks the prior is not already superseded,
writes an intent line, ingests the new content under
`<prior source>:revision:<uuid>`, and calls `record_revision_with_tags`
(`crates/wm-gen3-harness/src/bridge.rs:3736-3935`). A failure after ingest
removes the candidate and logs it in `compensations.jsonl`
(`crates/wm-gen3-core/src/ops.rs:7829-7865`).

**Erase.** `erase_record_certified` removes the record, postings, vector,
incident relations and the cache entry if no other record shares the text.
It then cascades belief invalidation, audits residue and appends to
`erasures.jsonl` (`crates/wm-gen3-core/src/ops.rs:8465-8535`, `:8545-8622`).

**Temporal.** `assert_temporal` validates bounds and takes a file lock. It
rebinds every retained assertion to live record content, validates a
correction against the revision graph, appends, then rereads and verifies the
new row (`crates/wm-gen3-core/src/ops.rs:1177-1409`). `query_temporal_unix`
resolves (`:1431-1668`).

**Continuity.** `handle_session_continuity` assembles recent turns, the newest
checkpoint, its next queue, related crystals and a byte-capped `agent_context`
block (`crates/wm-gen3-harness/src/bridge.rs:5323-5576`).

## 5. Memory Data Model

`EvidenceRecord` has private fields: `id`, `domain`, `class`, `content`,
`source`, `confidence`, `status`, `created_at`
(`crates/wm-gen3-core/src/evidence.rs:57-66`). `created_at` is the monotonic
id, not a clock (`:104-108`). Records are keyed by `u64`; the bridge keeps a
UUID mapping for clients.

`RevisionEntry` holds `revision`, `record_id`, `new_record_id`,
`prior_content_hash`, `new_content_hash`, `timestamp`, `reason` and `tags`
(`crates/wm-gen3-core/src/ops.rs:7907-7919`). A prior may be superseded once;
a second supersession of the same record and any cycle are refused
(`:7867-7900`).

`LedgerEntry` holds the assertion id, an idempotency `operation_id`,
`recorded_at`, `record_id`, `namespace`, `subject`, `predicate`,
`source_id`, `value`, `valid_from`, `valid_until` and `supersedes`. It also
binds the record's content hash and source, the store realm id, and
`prev_digest` and `entry_digest` (`crates/wm-gen3-core/src/temporal.rs:222-243`).
The ledger is capped at 4,096 assertions and 8 MiB (`:99-104`).

`BeliefClaim` carries a statement, `domain_scope`, raw confidence,
falsification criteria, supporting record ids, an epoch window and a
`BeliefValidityState`: active hypothesis, verified present fact, falsified,
stale by cascade or expired (`crates/wm-gen3-core/src/belief.rs:21-75`).

Scope is the galaxy label inside `source`; no other key sits on a record. The
store belongs to one user. `session_id`, `track` and `agent_id` live on
session-log lines and in a session turn's source, which carries no galaxy
label.

## 6. Retrieval Mechanics

BM25 over LMDB postings is the default arm. A dense projection joins when
enabled at startup, and env switches change scoring (`WM_GEN3_STAGE4A`,
`WM_GEN3_HYBRID_RRF`, `WM_GEN3_ARBITRATION`)
(`crates/wm-gen3-harness/src/bin/wm.rs:4369-4410`). The full profile's
`memory.search` describes itself as *"hybrid BM25 + vector fusion"*
(`crates/wm-gen3-harness/src/bridge.rs:1118`); without the projection flag it
is BM25.

The scope view is a population filter before scoring. Candidates whose source
does not parse to exactly the requested label are dropped, and label-less
sources never enter a view (`crates/wm-gen3-core/src/ops.rs:975-983`,
`:3369-3375`). The cyberbrain `memory_recall` tool advertises `scope`
(`crates/wm-gen3-harness/src/bridge.rs:919-931`).

The full profile's `memory.search` advertises `galaxy`, `since`, `until`,
`min_score`, `min_score_ratio`, `min_trust`, `min_importance`, `time_basis`,
`include_cold` and `cold_scan_limit` (`:1116-1139`). The handler reads none of
them (`:3101-3233`). An agent passing `galaxy` gets every galaxy.

Supersession is a demotion. A record gets stratum 2 when it has a successor,
or when its text contains `superseded`, `deprecated` or `obsolete`. Its key is
also multiplied by `1 - supersede_penalty`, 0.4 at the default
(`crates/wm-gen3-core/src/ops.rs:4522-4547`, `:411`). Hits sort by stratum
first (`:5286-5298`), so a superseded record appears after the current ones
when fewer than `limit` current ones match.

The penalty and the strata switch off when `historical` is set. They also
switch off when the query holds a date or a word such as `was`, `were`,
`previous`, `prior`, `past`, `former`, `old`, `earlier`, `initial` or
`original` (`crates/wm-gen3-core/src/engram.rs:62-87`, `ops.rs:3271`). "What
was the deploy target" ranks the replaced value beside its successor.

Per-result content is capped at 1,024 bytes by default and the response at
about 7,200 bytes (`crates/wm-gen3-harness/src/bridge.rs:3124-3136`).
`session.continuity` budgets its `agent_context` block by bytes and reserves
the newest checkpoint and next queue first.

## 7. Write Mechanics

Writes are explicit tool calls. No model extracts, summarises or merges
anything on the write path. Each call is one synchronous LMDB commit, so a
memory is recallable lexically as soon as the call returns. A vector, when
the projection is on, can be pending and is repaired by
`memory.repair_vectors` (`crates/wm-gen3-core/src/ops.rs:3100-3135`).

Deduplication is exact. Content, source and kind matching a live record is
refused as `duplicate_exact` and journalled. `memory.update` with content
identical to an existing live record consolidates into it. It refuses
superseded content as a target, so restating a replaced value creates a new
active record (`crates/wm-gen3-core/src/ops.rs:7762-7792`).

`memory.ingest` harvests inline items or a JSONL or text file, dry-run by
default, scrubbing credential-shaped tokens unless told not to. The caller
chooses `source` and `kind`. A caller may declare its content `system`, the
domain the code reserves for *"The system's own logs and state"*
(`crates/wm-gen3-core/src/evidence.rs:20`,
`crates/wm-gen3-harness/src/bridge.rs:2993-3001`).

### Operational cost

The agent blocks on one LMDB write and an fsync per sidecar line. Nothing
rewrites the store in the background; dreaming, sweep and compaction run only
when invoked. Recall reads postings per query term and, with the projection
on, embeds the query locally. Injection is only what the agent asks for, and
`session.continuity` caps its compact block at `token_budget × 4` bytes.

## 8. Agent Integration

`wm serve` speaks MCP over stdio, and over HTTP with a connection cap. The
default profile, `cyberbrain`, advertises `memory_recall`, `memory_remember`,
`memory_get`, `memory_stats`, the session tools, `mesh_sync`, the `wm`
meta-tool and two galaxy tools
(`crates/wm-gen3-harness/src/bridge.rs:910-1071`). `full` adds
`memory.update`, `memory.revisions`, the temporal pair, ingest, receipts and
more. The `wm` meta-tool dispatches by explicit `route`, by a Hanzi route
code, by an `action` name, or by a route predicted from a natural-language
`thought` (`:2283-2435`).

The agent writes everything and is told to. `skill.md` maps "remember",
"correct an earlier belief" and "finish the session" to routes. It tells the
agent to pass `galaxy` to `memory.update` for non-default galaxies
(`skill.md:99`); the handler ignores it and says so in `deprecated_args`
(`crates/wm-gen3-harness/src/bridge.rs:3782-3786`). Nothing is injected
automatically; continuity is a tool the next session calls.

## 9. Reliability, Safety, and Trust

**Crash safety is the most careful part.** Sidecar appends are one
`write_all` and an fsync, with a directory fsync on first creation
(`crates/wm-gen3-core/src/ops.rs:7028-7051`). Updates write an intent before
ingest and a resolution after, and recovery reconciles them at open
(`:7315-7420`). The temporal append rereads and verifies its own row before
acknowledging (`:1386-1396`). The session log is the exception: its append
discards the write error (`crates/wm-gen3-harness/src/bridge.rs:5110-5116`).

**Provenance is a label the caller writes.** `source` and `kind` come from the
tool arguments, and every MCP intake mints its own ratified channel. The
domain distinction therefore cannot separate what the agent was told from
what it decided.

**Erasure certifies less than it removes.** The residue audit checks LMDB
records, vectors, postings, relations, the embedding cache and the
process-local identity map (`crates/wm-gen3-core/src/ops.rs:8545-8603`). It
does not read `session_log.jsonl`, which keeps a session turn's text verbatim.
Nor does it read the temporal ledger, which keeps an assertion's value, or
`beliefs.jsonl`. A turn recorded through `session.record` and then erased is
reported `zero_residue_certified` while `session.continuity` can still return
it.

**Erasing a temporally asserted record ends temporal writes for the store.**
`assert_temporal` rebinds every retained assertion to live content before any
append, and refuses when one is erased
(`crates/wm-gen3-core/src/ops.rs:1210-1232`). Queries check only the
assertions they select, so reads continue and appends do not.

**Uncertainty is representable in the temporal ledger and the belief ledger,
and nowhere in recall.** The four temporal statuses are computed at query
time. The belief ledger's falsified, stale and expired states are filtered by
`active_beliefs` (`crates/wm-gen3-core/src/ops.rs:8248-8259`). The routes that
reach it, `belief.register`, `belief.resolve` and `belief.list`, are
dispatched (`crates/wm-gen3-harness/src/bridge.rs:2183-2185`). They appear in
no tools list and in no document outside the source.

**Marks withheld.** `trust_state` came closest. The belief ledger has a
discrete state with three withholding values and a reader that filters on
them, but only an unadvertised route reaches it, and the records that recall
returns carry no such state: `RecordStatus` is written `Persistent` by every
writer. The session `qualifier` (`verified`, `hypothesis`, `speculative`,
`conditional`) is stored on the log line and read by no continuity filter.
`tombstone` fails because `erasures.jsonl` is keyed on the value's hash and
has no reader. `human_review` has nothing to attach to: the quarantine review
command prints a log, and `QuarantineManager` is constructed only inside its
own module.

## 10. Tests, Evals, and Benchmarks

The crates carry 936 test attributes in 139 files, and `ci.yml` runs them; I
read them and ran none. The memory path is well covered. There are scope-view
tests (`crates/wm-gen3-core/src/ops.rs:10511-10610`), revision chain, fork,
cycle and crash-recovery tests (`:12513-13009`), and eight temporal tests
(`:9612-10337`). The temporal ones cover announcement before effect,
known-time cutoffs, conflicts and unknown bounds, A-B-A corrections, torn
appends, lock timeouts and file modes.

`temporal_announcement_is_not_effective_until_valid_from_and_known_cutoff_is_honored`
is the one to read. It records Boston, then on 16 June a correction to
Portland effective 1 July. It asserts as-of 20 June reads Boston at both
known times, as-of 2 July reads Portland, and an expired correction does not
revive Boston (`crates/wm-gen3-core/src/ops.rs:9612-9753`).

`scope_view_selects_only_label_records` is a populated negative case: five
records match, a scoped recall must return the one in view, and the unscoped
control must return all five (`:10527-10541`).

The suite also pins a behaviour the tool description contradicts. The
description says `historical` will *"Include superseded or archived records
(default: false)"* (`crates/wm-gen3-harness/src/bridge.rs:1125`). The test
asserts the superseded record is returned with `historical` false
(`crates/wm-gen3-core/src/ops.rs:12526-12542`).

The README's Temporal As-Of suite reports all 256 queries correct, against 192 for a
latest-write control. `git grep -n -i -E 'Temporal As-Of|project stream|32 project'`
finds the README row and a label string in `zodiac_arcana.rs:238`, and no
generator, fixture or result for the suite.
The AGMI rows concern the hosted Memory Crystal client, outside this report.
No paper describes WhiteMagic; comments cite external arXiv ids per
mechanism, which I did not read.

Missing tests I would want: a past-tense query that must not return a
superseded record, an erase followed by `session.continuity`, an erase
followed by `memory.create` of the same text, and `memory.search` with
`galaxy`.

## 11. For Your Own Build

### Steal

- **A temporal ledger keyed on namespace, subject and predicate, separate
  from the text store.** Caller-supplied valid bounds that can be `unknown`,
  a store-assigned `recorded_at`, and a query that takes both `valid_at` and
  `known_at`.
- **A correction that ends its predecessor at its own `valid_from`, only once
  known.** Announcements before their effective date then read correctly.
- **Bind each derived row to the content hash of the record it rests on**, and
  refuse to answer when the binding breaks rather than answer from orphaned
  metadata.
- **Apply scope before scoring**, and test that out-of-view records cannot
  crowd an in-view one out of a small candidate pool.
- **Write an intent line before a two-step mutation** and a resolution after,
  so recovery never guesses by content.

### Avoid

- **A search schema the handler does not read.** Test that every advertised
  argument is consumed; this repository does it for its listed tools and not
  for `memory.search`.
- **A historical-query heuristic over ordinary words.** "Was" and "old" are
  everywhere; an explicit flag is enough.
- **Demoting instead of excluding superseded values on the default read.** If
  the replaced value must stay reachable, put it behind the flag.
- **An erasure certificate scoped narrower than the copies the system made.**
  Enumerate every sidecar that holds content before calling residue zero.
- **A capability token the serving process mints for every caller.** It
  documents intent and constrains nothing.

### Fit

The temporal ledger and the revision log are a sound core for a single user
who records decisions explicitly and wants "what did we believe on date X".
Adopting the whole binary means adopting a very large surface of unrelated
subsystems. It also means an MCP schema that promises more than the search
handler does, and a recall path that has not absorbed the temporal model. A
builder who wants as-of answers should take the ledger design and put it on
the read path.

## 12. Open Questions

- Is the temporal ledger meant to feed `memory.search`, or to stay a separate
  query surface?
- Should erasure scrub or tombstone the session log and temporal ledger, and
  should `erasures.jsonl` block re-creation of the same text?
- Is the belief ledger meant to be on an advertised tool surface?
- What does `wm dream --crystallize` write into the store, and under which
  domain and source? I did not trace it.
- Where is the 256-query temporal suite, and which commit produced its
  result?

## Appendix: File Index

- **Storage and schema:** `crates/wm-gen3-core/src/store.rs`
  (`Store`, `commit_intake`, `remove_record_and_indexes`),
  `crates/wm-gen3-core/src/evidence.rs` (`EvidenceRecord`, `RecordStatus`,
  `RatifiedChannel`), `crates/wm-gen3-core/src/temporal.rs`
  (`LedgerEntry`, `load_ledger`), `crates/wm-gen3-core/src/belief.rs`.
- **Write path:** `crates/wm-gen3-core/src/ops.rs` (`remember_batch`,
  `remember_authorized`, `record_revision_with_tags`,
  `begin_revision_intent`, `erase_record_certified`, `assert_temporal`).
- **Retrieval:** `crates/wm-gen3-core/src/ops.rs` (`recall`,
  `record_in_view`, `source_label`, `query_temporal_unix`),
  `crates/wm-gen3-core/src/engram.rs` (`is_historical_query`).
- **MCP and CLI:** `crates/wm-gen3-harness/src/bridge.rs`
  (`get_cyberbrain_tools_list`, `get_full_curated_tools_list`,
  `execute_hybrid_tool_call`, `handle_memory_*`, `handle_session_*`),
  `crates/wm-gen3-harness/src/mcp_server.rs`,
  `crates/wm-gen3-harness/src/bin/wm.rs`.
- **Tests:** `crates/wm-gen3-core/src/ops.rs` test modules,
  `crates/wm-gen3-harness/tests/temporal_cli.rs`,
  `crates/wm-gen3-core/tests/gen3_v10_6_research_synthesis_battery.rs`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n 'erasures' -- crates` — one hit, the writer at `crates/wm-gen3-core/src/ops.rs:8527`; control `git grep -c 'revisions.jsonl' -- crates/wm-gen3-core/src/ops.rs` — 11.
- `git grep -n -E 'RecordStatus::(Candidate|Transient|Cold)' -- crates` — only the encode and decode arms in `store.rs:293-304`; control `RecordStatus::Persistent` matches in `evidence.rs` and `ops.rs`.
- `git grep -n -i -E 'belief\.(register|resolve|list)|erase_certified' -- README.md skill.md llms.txt docs CHANGELOG.md SECURITY.md` — no match; control `git grep -c 'memory.update' -- skill.md` — 1.
- `git grep -n -i -E 'Temporal As-Of|project stream|32 project'` — `README.md:43`, `crates/wm-gen3-core/src/zodiac_arcana.rs:238`, plus prose in `ops.rs`, `bridge.rs` and `docs/ANSWER_CONTRACT.md`; no test, generator or result file; control `git ls-files | grep -i temporal` — `temporal.rs` and the 23-line `tests/temporal_cli.rs`.
- `git grep -n 'QuarantineManager::new' -- crates` outside `src/quarantine.rs` — no match; inside it, 2.
- `sed -n 3101,3242p crates/wm-gen3-harness/src/bridge.rs | grep -c 'get("galaxy")'` — 0, and 0 for `since`, `until`, `min_trust` and `include_cold`; control `get("scope")` — 1.
- `sed -n 5323,5794p crates/wm-gen3-harness/src/bridge.rs | grep -c qualifier` — 0; control `checkpoint` — 21.
- `git grep -n -E 'fs::write\(.*revisions' -- crates` — five hits at `ops.rs:12772-13000`, all inside the test module that opens at `ops.rs:9531`.
- `git grep -l -E '256/256|192/256'` — `README.md` only.
- `sed -n 8545,8622p crates/wm-gen3-core/src/ops.rs | grep -c -E 'session_log|LEDGER_NAME|temporal|beliefs'` — 0; control `postings` — 6.
- `git grep -n 'active_beliefs(' -- crates` — the `belief.list` handler at `bridge.rs:9184` and three test lines; no context or recall caller.

## History

**2026-12-10** — [`1cb2313744d3e584043daedcc56238eb4b65c542`](https://github.com/lbailey94/whitemagic/commit/1cb2313744d3e584043daedcc56238eb4b65c542) — first report, at the README badge commit dated 9 December 2026, version 11.3.0. Four marks: `bitemporal`, `scope_enforced`, `audit_log`, `negative_eval`; `trust_state`, `tombstone` and `human_review` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: one auto-run surface (`.mcp.json`), one build-time execution and four dependency files inside the cooldown, read as data. Read with `git grep` and `sed`; nothing installed, built or run.
