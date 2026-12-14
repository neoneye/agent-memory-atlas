---
title: "Pseudolife-MCP"
eyebrow: "An MCP memory daemon whose facts park contenders by provenance tier, and whose dream cannot revive an edge someone removed"
description: "A Rust MCP memory daemon on PostgreSQL that keeps notes, slot-keyed facts with provenance tiers, a dreamed knowledge graph and lessons for coding agents."
root: ../..
page_kind: system
source_name: "Pseudogiant-xr/Pseudolife-MCP"
source_url: https://github.com/Pseudogiant-xr/Pseudolife-MCP
archive_name: "Pseudogiant-xr--Pseudolife-MCP"
revision: 1971bc727c95c57f806e6a16b355d6ee4ebef599
revision_url: https://github.com/Pseudogiant-xr/Pseudolife-MCP/commit/1971bc727c95c57f806e6a16b355d6ee4ebef599
analyzed_at: 2026-12-14
licence: "Apache-2.0 in LICENSE, agreeing with NOTICE and CITATION.cff; no rider. The default extractor image downloads Gemma-derived weights under the Gemma Terms of Use"
size: "174,608 lines of Rust in 248 files under rust/daemon/src (145,572 outside test modules), 707 Rust files across the workspace; a 1,031-line schema at version 62; 38 MCP tools"
activity: "9,408 commits from 27 May to 14 December 2026, all but about 30 under the maintainer's account; 5,265 over 6,586 non-merge commits carry a Claude or Codex co-author trailer; 2,822 merges, most integrating agent-made branches in dated batches; version 0.30.0"
tests: "4,723 Rust test functions and about 6,700 Python test functions in parity harnesses and CI scripts, many driven by named mutants compiled into the daemon; benchmark run artifacts in evals/results"
capabilities: "tombstone, trust_state, negative_eval"
capability_evidence:
  tombstone: "graph edges — a removed edge's row, keyed on (src_id, relation, dst_id), refuses the dream's re-assertion; entity merge and junk rejections keyed on the normalised names | rust/daemon/src/storage/schema.sql:79-90, :146-163, rust/daemon/src/storage/graph.rs:227-275, :304-318, rust/daemon/src/dream/relations.rs:450-461, rust/daemon/src/graph_review_actions.rs:1665-1712, rust/daemon/src/dream/candidates.rs:610-620 | memory_graph_unrelate sets superseded_at on the row and keeps it; the dream's link writer calls upsert_edge with revive false, whose ON CONFLICT clause keeps superseded_at, so the same triple stays hidden. The design document calls these rows load-bearing tombstones and excludes them from compaction. A rejected merge or junk proposal writes a dismissed_pairs row the duplicate analyzer and the curation judge read. No model decides the refusal: the extractor proposes a triple and the Rust upsert keeps the row hidden. Limits: an explicit relate and a review accept revive; the automatic link judge revives on an accept at confidence 0.8 or more when link_judge_mode is auto, and its shipped mode is shadow, which records the verdict and writes nothing (dream/queue_judges.rs:1701-1713, config.rs:329, :367); an entity delete cascades the row away. Personal facts have no tombstone: a contender rejected through memory_fact_resolve becomes retired, and write_fact never reads retired rows | rust/daemon/harness/graph_store.py:124-125 replays supersede then a non-reviving upsert against a golden, with a graph-revive mutant"
  trust_state: "personal facts — status contested parks a value that lost on provenance tier, confidence or quarantine, and every cortex read serves current only | rust/daemon/src/stores/cortex_write.rs:810-907, :720-805, rust/daemon/src/stores/cortex.rs:544-569, rust/daemon/src/read/cortex_search.rs:292-303, :433 | write_fact parks a conflicting value as a contested row instead of superseding when a dream claim meets a user- or action-backed value, an assistant-origin claim meets any other, the writer's tier ranks below the current value's, or the opt-in quarantine is on. CortexStore.search and the BM25 fusion skip non-current rows, and a hit carries contested true with the contender's value. Limits: the tier is the caller's own origin argument, and memory_fact_resolve, the verb that promotes a contender with user support, is on the agent's core tool tier | rust/daemon/src/stores/cortex.rs reindex_collects_members_and_heals_duplicate_scalars keeps a contested rival out of the current index"
  negative_eval: "entry search — a stronger-scoring entry outside the filter must not be returned | rust/daemon/src/search.rs:1795-1846, :1884-1906 | filters_apply_before_dense_slot_and_lexical_caps gives the excluded entry a cosine of 1.0 against 0.5, runs the dense, slot and lexical channels under a band, a source and a tag filter at k 1, and asserts the result is exactly the included entry. slot_pool_keeps_history_and_skips_superseded_digests asserts a superseded digest is absent while a superseded note with the same slot is returned. The filters are the caller's, so this is a content assertion, not a scope boundary | cargo nextest under rust/"
stack_storage: "postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Four stores in one bank: notes (entries) with an embedding, source tag, tags and episode; slot-keyed facts, one current value per entity and attribute or a member set, with provenance tier and status; world facts with a cited quote and URL; lessons keyed on task and aspect. Beside them a typed entity graph and dated chronicle events"
  storage: "PostgreSQL with pgvector, one bank per daemon; the fact cortex is held in process and saved per slot; a local ONNX embedder and cross-encoder; the default extractor is a local Gemma-derived model in a sidecar"
  retrieval: "memory_search fuses dense, slot and BM25 hits over notes, puts current facts first, adds chronicle events on a temporal cue and document chunks; memory_recall walks the graph; memory_fact_get reads one slot; lessons by similarity"
  write: "memory_store appends a note behind a surprise gate that admits everything by default; memory_fact_set writes a slot; a background dream extracts facts, edges, events and lessons from pending notes with an LLM"
  update_delete: "A fact correction supersedes and keeps history; a lower-tier conflict parks as contested; notes are superseded or hard-deleted, with dependent dream facts and edges retired; edges are marked superseded and stay; lesson and world forgets retire with an audit row and can be restored"
  scoping: "One bank per daemon, shared by every client and project of the user. Source, band, episode and tag filters are optional search arguments that narrow note hits and not facts; the session briefing ranks a project's own lessons first"
  integration: "Streamable HTTP MCP behind a stdio shim, 38 tools in three tiers the agent can expand, a Claude Code plugin whose hooks inject a briefing and per-turn change notes, a Codex hook set, the Cortex Console web UI, and an agent coordination board"
  background: "The dream consolidates pending notes into facts, edges, chronicle events and lessons; a deep dream analyses the graph and files review proposals; queue judges that apply only in auto mode; compaction of superseded rows"
  trust: "Provenance tiers user, action, agent, assistant set by the caller's origin argument; contested parking; an opt-in two-witness quarantine for dream claims; a literal-faithfulness gate on dream claims; review verbs on the agent's tool surface"
  strengths: "A removed edge stays removed against the dream because the row keeps its key; contested values never reach the cortex read; forgetting a note retires the facts and edges it alone supported and names the ones it cannot attribute; a threat model that states what the tiers do not prove"
  risks: "Personal facts have no tombstone, so a rejected contender can return; provenance is self-declared and the human resolve is an agent tool; the fact audit is a 200-row ring; one shared bank with no read-side scope; the published benchmarks ran on an engine no longer in the tree"
---

## 1. Executive Summary

Pseudolife-MCP is a memory server for coding agents: a Rust daemon on
PostgreSQL that keeps notes, one current value per entity-attribute slot, a
knowledge graph, cited world facts and procedural lessons, and fills the last
three with a background LLM pass it calls the dream. Two mechanisms stand
out. A fact write that loses on provenance tier parks as `contested`, and
no cortex read serves it. And an edge someone removed keeps its row, so the
dream's re-assertion of the same triple cannot bring it back. The weakness is
who decides: the provenance tier is the caller's own `origin` argument, and the
"human" resolve and every review verb are tools the agent holds.

The repository describes itself candidly. `SECURITY.md` states that the tier
*"is declared by the caller, not verified"* and that the quarantine raises the
bar to *"two independent-looking writes or one human act"* rather than
authenticating anyone (`SECURITY.md:154-160`, `:194-198`). The Python engine
that produced the README's LongMemEval and BEAM tables is deleted from this
tree (`README.md:45`, `pyproject.toml:1-4`), so what runs is a port those
numbers were not measured on.

**Licence.** Apache-2.0 in full, with no rider, and the shipped extractor is
not under it alone: `ops/Dockerfile.extractor:25` downloads a GGUF fine-tune
of Gemma by default, and `NOTICE` states that Gemma is *"subject to the Gemma
Terms of Use"*, which carry their own use restrictions. The default dream runs
on weights under those terms as well as Apache-2.0.

## 2. Mental Model

Memory starts as a **note**, an `entries` row the agent stores with
`memory_store`. A note is evidence, not a belief: it can be superseded by a
newer note, which keeps it searchable with a pointer to its replacement, or
deleted outright. The dream later reads pending notes and turns them into
**facts**, **edges**, **chronicle events** and **lessons**, each linked back to
the note that fed it.

A fact is the belief. Each `(entity, attribute)` slot holds one `current`
value, or a set of current members. A new value either confirms the current
one, supersedes it, or parks beside it as `contested`. Which happens is decided
by provenance tier (`user` > `action` > `agent` > `assistant`) and a confidence
margin (`rust/daemon/src/stores/cortex_write.rs:810-907`). A dream claim never
replaces a user- or action-backed value; it parks. An agent write over a
user-origin value parks too. The contender stays on record and out of every
cortex read until `memory_fact_resolve` accepts it, which promotes it with
`user` support, or rejects it, which marks it `retired`
(`rust/daemon/src/stores/cortex_resolve.rs:104-153`).

A fact stops being believed by supersession, by resolution, by deletion
(`memory_forget(scope="fact")`, no audit), or when every note that supplied it
is forgotten and no direct write backs it. That last path is deliberate: a
fact whose sources are not fully known is kept and named rather than retired
(`SECURITY.md:167-192`).

An edge is a typed relation between entities. Removing one marks it
superseded and keeps the row. Because the row is keyed on the triple, the
dream's later extraction of the same relation lands on it and leaves it hidden.

```mermaid
%% caption: How a value becomes current, gets parked, or comes back; the fact store keeps no record of a rejected value, the edge store does
flowchart TD
  w["memory_fact_set,<br/>dream claim"]
  w --> cmp{"Slot has a<br/>current value?"}
  cmp -->|"no"| cur["current"]
  cmp -->|"same value"| conf["confirm"]
  cmp -->|"different"| tier{"Tier and confidence<br/>beat the current?"}
  tier -->|"yes"| sup["old row superseded,<br/>new row current"]
  tier -->|"no, or dream vs<br/>user value"| park["contested:<br/>not served by search"]
  park --> res{"memory_fact_resolve<br/>agent's core tool"}
  res -->|"accept"| cur2["current, with<br/>user support"]
  res -->|"reject"| ret["retired row"]
  ret -->|"same value written<br/>again: not checked"| w
  ret ~~~ un
  un["memory_graph_unrelate"]
  un --> edge["edge row kept,<br/>superseded_at set"]
  edge --> dr["Dream re-asserts<br/>the same triple"]
  dr -->|"revive false"| hid["stays hidden"]
  edge --> rel["explicit relate or<br/>link judge in auto"]
  rel -->|"revive true"| back["edge live again"]
```

## 3. Architecture

The product is a Rust workspace (`rust/README.md`): `pseudolife-daemon`, an
HTTP service that owns one bank and serves MCP, the Cortex Console and hook
routes; `pseudolife-stdio`, a stdio bridge and native CLI; and Python harnesses
that replay the daemon against committed goldens recorded from the retired
Python engine. Storage is PostgreSQL with pgvector, schema version 62
(`rust/daemon/src/storage/schema.sql:1`). The fact cortex is hydrated into
process memory at startup and saved slot by slot (`rust/daemon/src/stores/cortex.rs:1-13`).

Embeddings are 1024-dimensional from a local ONNX model, with an optional
cross-encoder rerank. The dream calls an extractor: a bundled local model in a
sidecar by default, or any OpenAI-compatible endpoint, including a Claude or
Codex CLI shim. The daemon also runs a coordination board for several agent
sessions, with leases, mail and wakes, which is not memory and is not read here
beyond its hooks.

### Deployment and ergonomics

A Docker compose stack runs the daemon, PostgreSQL and the extractor sidecar,
published to `127.0.0.1` only. A host-run daemon refuses a non-loopback bind
without a token. Storing a note needs no API key; the dream needs the extractor.
Everything runs offline with the local extractor. The store is a PostgreSQL
database, inspectable with SQL and the Console, not repairable by editing
files.

## 4. Essential Implementation Paths

- **Note write.** `memory_store` → `store_body` → `cms_store`
  (`rust/daemon/src/store.rs:644-727`): embed outside the write lock, then the
  surprise gate at `:362`, whose default threshold is `0.0`
  (`rust/daemon/src/config.rs:937`), then insert with `dream_state='pending'`.
- **Fact write.** `memory_fact_set` → `fact_set::cortex_write` →
  `CortexStore::write_fact` (`rust/daemon/src/stores/cortex_write.rs:810-907`),
  with `contend` at `:720-805` and `supersede` at `:911-939`.
- **Resolve.** `memory_fact_resolve` passes `support="user"`
  (`rust/daemon/src/fact_resolve.rs:18-19`) to `CortexStore::resolve`
  (`rust/daemon/src/stores/cortex_resolve.rs:29-153`).
- **Dream.** `dream/run.rs` pulls pending notes, makes one batched extractor
  call, writes claims through the same cortex functions with `dream=true`, adds
  chronicle events (`:1202-1252`), and runs post-commit graph work in
  `dream/relations.rs`, whose link writer passes `revive: false` (`:450-461`).
- **Edges.** `upsert_edge_body` (`rust/daemon/src/storage/graph.rs:227-275`):
  `ON CONFLICT(src_id,relation,dst_id) DO UPDATE ... superseded_at=CASE WHEN $7
  THEN NULL ELSE edges.superseded_at END`. `supersede_edge_body` (`:304-318`).
  `load_graph` reads only `superseded_at IS NULL` (`:451-452`).
- **Search.** `read/search_route.rs:331` calls `search::rank`
  (`rust/daemon/src/search.rs:213-229` for the filters); the cortex block is
  `read/cortex_search.rs:872-947` over `CortexStore::search`
  (`rust/daemon/src/stores/cortex.rs:544-569`).
- **Forget.** `forget_tools.rs` retires lessons and world slots with a
  `store_decisions` row (`:1062`, `:1279`) and cascades a note forget to facts
  and edges it alone supported.
- **Tool surface.** `rust/daemon/src/mcp/tools.jsonl` (38 tools) and
  `mcp/tiers.json` (minimal, core, full; `memory_toolset` expands).

## 5. Memory Data Model

```text
entries        id, text, embedding vector(1024), source, tags, episode_id,
               superseded_at, superseded_by_text, authority, distortion_tolerance,
               dream_state
facts          entity, attribute, *_norm, value, kind scalar|member, status
               current|contested|superseded|retired, confidence, origin, support[],
               provenance[], asserted_at, last_confirmed, supersedes_value,
               superseded_by_value, freshness_class, stance,
               tx_time, valid_time, hlc_phys, hlc_logical, writer_id, version
world_facts    same slot shape + source_url, source_quote, retrieved_at
lessons        slot (task, aspect) + outcome, polarity, about
edges          src_id, relation, dst_id UNIQUE, confidence, origin, superseded_at
dismissed_pairs a_norm, b_norm               rejected merges, "junk:<name>" keeps
chronicle_events occurred_at, occurred_phrase, recorded_at, actor, description,
               src_entry_id, invalidated_at
store_decisions store, slot, action, decided_by, reason, record, decided_at
```

The `tx_time`/`valid_time` pair on facts, world facts, lessons and edges
(`rust/daemon/src/storage/schema.sql:334-356`) is declared bitemporal, and on
facts and world facts it is not: `new_record` stamps both with the write clock
(`rust/daemon/src/stores/cortex_write.rs:575-576`). Lessons the dream
synthesises take the earliest contributing outcome signal's time
(`rust/daemon/src/dream/lessons.rs:322-328`). Chronicle events carry a second
axis: `occurred_at` is the date the extractor read from the note, set only when
the batch text contains one and otherwise left null, never the write clock
(`rust/daemon/src/dream/run.rs:1649-1662`, `:2489`). No read queries by it. The
chronicle search filters on full text and `invalidated_at IS NULL`, and uses
`occurred_at` and `recorded_at` only to order and date the rows
(`rust/daemon/src/read/chronicle.rs:56-64`); `invalidated_at` has no writer.

There is no tenant or project key on any memory row. `writer_id` and
`session_id` record who wrote a version. `entity_sources` attributes entities
to source tags for the Console and the dream's cross-project check.

## 6. Retrieval Mechanics

`memory_search` ranks notes by dense similarity, slot matches and optional
BM25, applies a recency boost and source weights, can rerank with a
cross-encoder, and puts matching current facts first. Superseded notes are
returned by default with `replaced_by`, scored down; `hide_superseded` is off
(`rust/daemon/src/config.rs:924`). A query with a temporal, date or
aggregation cue adds chronicle events by full-text match, ordered by
`occurred_at` (`rust/daemon/src/read/chronicle.rs:56-64`). `memory_recall`
seeds a graph walk from search hits and caps each hop.

Contested facts are excluded at the source: `CortexStore::search` skips any
row whose status is not `current`, as does BM25 fusion
(`rust/daemon/src/read/cortex_search.rs:433`), and a served fact carries
`contested: true` with the contender's value and origin (`:292-303`). The tool
description tells the agent that a contested hit *"needs a human-checked
memory_fact_resolve"*.

The `sources`, `episodes` and `tags` arguments narrow note hits only; the tool
description says they do not narrow cortex facts, documents or neighbours.

## 7. Write Mechanics

`memory_store` is synchronous and cheap: one embedding, the surprise scan and
an insert. A note is searchable at once. A fact write is synchronous on the
in-process cortex and persisted per dirty slot. The dream runs in the
background on pending notes, so a fact derived from a note appears one dream
later; the lag depends on the sweep interval and the extractor's speed. The
dream re-reads only the pending window, not the store. A deep dream analyses
the whole graph and files proposals; compaction trims superseded fact rows to
the newest three per slot after 30 days and deliberately leaves edges alone.

Several writes are filtered before they land: meta statements about the
memory system, dream claims that fail a literal-faithfulness check against the
note when `literal_gate` is `enforce`, and junk entity names. The threat model calls none of these a defense: the
surprise gate prefers novel text, which favours an injected claim, and the
faithfulness gate checks fidelity to the note, not the note's source
(`SECURITY.md:118-137`).

Correction keeps history for facts and edges and deletes for notes. Forgetting
a note retires, in the same transaction, the dream edges and facts it was the
last known source of, and lists facts it cannot attribute as leads
(`SECURITY.md:167-192`).

## 8. Agent Integration

The agent reaches 38 MCP tools through the stdio shim. The minimal tier
exposes store and search; `memory_toolset` lets the agent expand itself to
`core` and `full`, where `memory_fact_resolve` (core), `memory_forget`,
`memory_reinstate` and `memory_graph_review` (full) live
(`rust/daemon/src/mcp/tiers.json:16`, `:28`, `:31`, `:33`).

The Claude Code plugin's hooks inject a session-start briefing (lessons,
world facts, recent status notes, the review queue), a per-turn note of
memory changes made by other sessions, and an end-of-session close
(`plugin/hooks/hooks.json`). The briefing ranks the current project's own
lessons first and admits others above a cosine floor
(`rust/daemon/src/briefing.rs:102-116`). Codex gets an equivalent hook set.

## 9. Reliability, Safety, and Trust

**The removed edge is a tombstone keyed on the value.** `memory_graph_unrelate`
sets `superseded_at` and keeps the row
(`rust/daemon/src/graph_write_tools.rs:383-419`). The edge's unique key is the
triple, so the dream's re-extraction of the same relation hits that row, and
`revive: false` keeps it hidden. The project names the dependency:
superseded edges are *"load-bearing tombstones"*, excluded from compaction
because purging them *"would silently re-enable dream re-creation of
human-removed edges"*
(`docs/superpowers/specs/2026-07-14-superseded-row-compaction-design.md:83-90`).

Three paths revive: an explicit `memory_graph_relate`, a person's or agent's
`accept_link`, and the link judge's accept, which upserts with `revive: true`
(`rust/daemon/src/dream/queue_judges.rs:1171-1200`). The judge writes only
when `link_judge_mode` is `auto`: a single accept at `link_accept_min_confidence`
(0.8) or more applies, and with `link_judge_two_vote` also `auto` two agreeing
votes do (`:1701-1713`, `:1250-1253`). Under the shipped `shadow` mode it
records the verdict and returns before writing (`:1701-1702`,
`rust/daemon/src/config.rs:329`, `:367`). The refusal itself involves no
model: the extractor proposes the triple and the Rust upsert decides. Deleting
an entity cascades its edges, tombstones included.

Entity curation has a second value-keyed record. A rejected merge writes the
sorted canonical pair to `dismissed_pairs`, a rejected junk proposal a
`junk:<name>` self-pair, because the proposal row cascades away with its
entity (`rust/daemon/src/storage/schema.sql:146-163`,
`rust/daemon/src/graph_review_actions.rs:1665-1712`). The duplicate analyzer
and the curation judge read it (`rust/daemon/src/dream/candidates.rs:610-620`,
`rust/daemon/src/dream/curation_judge.rs:1258-1259`).

**The fact store has no such record.** A rejected contender becomes a
`retired` row, and `write_fact` and `contend` compare only with the current
value and the active contender
(`rust/daemon/src/stores/cortex_write.rs:720-805`, `:810-907`). The next dream
that extracts the rejected value parks it again as a new contender, or makes it
current when the current value is agent-backed and the claim clears the margin.

**The tiers are labels the writer chooses.** `memory_fact_set` takes `origin`
from the call and defaults it to `agent` (`rust/daemon/src/fact_set.rs:138-148`).
A model told to write `origin="user"` gets user standing, which the threat
model says in as many words (`SECURITY.md:154-160`). The opt-in quarantine
(`quarantine_low_trust`, off by default, `rust/daemon/src/config.rs:1071`)
parks every untrusted dream claim, and the "explicit human resolve" it waits
for is `memory_fact_resolve`, a core-tier agent tool.

**Review verbs sit with the agent.** `memory_graph_review` accepts and rejects
links, merges and junk, and stamps `decided_by` with the constant `"agent"`
(`rust/daemon/src/graph_review_actions.rs:36`). `memory_reinstate` records
`reviewer_ids` from its arguments. The Console's data routes use the same
bearer token as `/mcp` (`SECURITY.md:43-45`). The maintainer's WebAuthn
passkey guards board messages, role changes and passkeys
(`SECURITY.md:51-56`), and none of those touches memory content.

**One bank for everything.** All clients and projects on the machine share a
bank. Per-principal tokens fix the writer identity, not what a reader sees.

**The audit covers two stores of four.** Lesson and world-fact retirements,
restores, lineage and curation decisions go to `store_decisions`, an
insert-only table written with the verbatim record, actor and reason
(`rust/daemon/src/forget_tools.rs:1088-1112`, `:1062`, `:1279`,
`rust/daemon/src/graph_review_slots.rs:474`,
`rust/daemon/src/dream/curation_judge.rs:1093`). Notes, personal facts and
edges have no counterpart there, and `memory_forget(scope="fact")`
hard-deletes with no audit row. Personal-fact decisions go to
`cortex_supersession_log`, a JSON array in `meta` capped at 200 and trimmed in
place (`rust/daemon/src/stores/cortex_write.rs:20-21`, `:511-531`). Dream runs
journal each slot change with its prior value in `dream_run_slots`, and
`prune_runs` keeps the newest 50 runs
(`rust/daemon/src/maintenance.rs:106-112`, `rust/daemon/src/config.rs:1050`).

### Capability marks

- **`tombstone`** — awarded on the edge and entity-curation layers, not on
  facts, for the reasons above.
- **`trust_state`** — awarded: `contested` withholds a value from every cortex
  read, with the caveat that the tier deciding it is self-declared.
- **`bitemporal`** — withheld. Chronicle events hold an extracted
  `occurred_at` beside `recorded_at`, but no read path filters on either
  axis, so neither "what happened then" nor "what was recorded then" can be
  asked. On facts `valid_time` exists and always equals `tx_time`.
- **`audit_log`** — withheld. `store_decisions` is insert-only and covers
  lesson and world-fact retirements and restores; notes, personal facts and
  edges are outside it, personal facts keep a 200-row ring trimmed in place,
  and a fact forget leaves no row.
- **`scope_enforced`** — withheld. There is no scope key on a row and no
  filter the server imposes; `sources` is an optional argument covering note
  hits only, and the briefing's project preference ranks rather than filters.
- **`human_review`** — withheld. The contested queue, the graph review queue
  and reinstatement are each cleared by a verb on the agent's tool surface.
- **`negative_eval`** — awarded on `search.rs` unit tests that assert a
  higher-scoring entry stays out under a filter and a superseded digest stays
  out of the slot pool.

## 10. Tests, Evals, and Benchmarks

The tree holds 4,723 Rust test functions and about 6,700 Python test functions.
Much of the Python is parity machinery: harnesses replay operations against the
daemon and compare whole-database state with goldens recorded from the retired
Python engine. Named mutants are compiled into the daemon
(`crate::mutants::active("graph-revive")` and many others), and harnesses such
as `rust/daemon/harness/graph_store.py:34` list the mutants a replay must
kill, so a check that cannot fail is caught by construction. I ran none of it.

The negative assertions are unit-level. `filters_apply_before_dense_slot_and_lexical_caps`
(`rust/daemon/src/search.rs:1795-1846`) gives the entry to exclude the higher
cosine, runs all three ranking channels under each filter kind and asserts the
result is exactly the included entry, so an empty result fails.
`slot_pool_keeps_history_and_skips_superseded_digests` (`:1884-1906`) asserts a
superseded digest is skipped while a superseded note on the same slot is kept.
The contested case is covered by golden replay rather than by a named
assertion: `rust/daemon/harness/w2d_seed.py:180` and `:269-271` park a
competing OS value beside a current one, and `w2d_search.py:479` replays a
search over that slot against a recorded answer. The edge tombstone is
replayed at the storage layer (`graph_store.py:124-125`); I found no case that
runs a dream over a removed edge.

`evals/` holds 1,315 result files, LongMemEval and BEAM drivers, judges and
ablation scripts. The README's headline is 0.690 accuracy against naive RAG's
0.688 on the 500-question LongMemEval oracle at about 73% of the context, with
a retired knowledge-update figure struck through. Those runs used the Python
engine. I did not recompute them. The Rust drivers carry their own warning,
*"No number from the Rust drivers is comparable with a published Python
number"* (`evals/RUST-DRIVERS.md:3`), and the Rust regression gate keeps a
baseline on a pinned knowledge-update slice
(`evals/results/rust-quality/regression_gate.baseline.json`). There is no
paper; `CITATION.cff` cites the software.

## 11. For Your Own Build

### Steal

- **Make the removal a row the re-extraction collides with.** Key the edge on
  its triple, keep the removed row, and give the background writer a
  non-reviving upsert. Then forbid compaction from touching those rows, and
  write down why.
- **Decide parking by provenance before confidence.** A background claim never
  replaces a value a person or an action wrote; it waits beside it, visible as
  a contender, invisible to retrieval.
- **Retire derived beliefs by their sources, and name what you could not
  attribute.** A forget that lists the facts of unknown origin it left alone is
  more honest than one that silently keeps or silently deletes them.
- **Compile mutants into the binary under test** and make each harness list
  the ones it must kill.

### Avoid

- **A rejection that is a status on the rejected row.** The next extraction
  creates a new row. Key the refusal on the normalised value.
- **An origin argument that grants authority.** If `origin="user"` is a
  parameter, the tier is a hint; stamp it from the channel instead.
- **A "human resolve" registered as a model tool.** Say in the tool text what
  the code cannot enforce, or move the verb off the agent's surface.
- **An audit capped in place.** A 200-row ring answers "what changed lately",
  not "why do we believe this".

### Fit

This suits one developer, or one machine's agents, who want a memory that
consolidates itself and are willing to run PostgreSQL, an extractor model and a
daemon. Its correction story is strong for the graph and weaker for facts, and
its trust story is honest about being a mitigation. Anyone who needs separate
projects or users kept apart, or a gate a person must clear, should not
adopt it. The maintenance budget is a fast-moving codebase written largely by
agents, at version 0.30.0.

## 12. Open Questions

- Will personal facts get a value-keyed record when `memory_fact_resolve`
  rejects a contender, as edges and entity merges already have?
- Is `invalidated_at` on chronicle events meant to be written by forget or by
  rollback, which at this commit deletes the row?
- Should `valid_time` on facts take the note's own date, as chronicle events
  and lessons do, or be dropped?
- Will a full-oracle LongMemEval run of the Rust daemon be committed with the
  same artifacts the Python runs carry?
- What happens to an edge tombstone when the deep dream merges its endpoint
  entity into another?

## Appendix: File Index

- **Storage and schema:** `rust/daemon/src/storage/schema.sql`,
  `rust/daemon/src/storage/schema_plan.json`, `rust/daemon/src/storage/graph.rs`.
- **Write path:** `rust/daemon/src/store.rs`, `rust/daemon/src/fact_set.rs`,
  `rust/daemon/src/stores/cortex_write.rs`, `rust/daemon/src/stores/cortex_resolve.rs`,
  `rust/daemon/src/graph_write_tools.rs`, `rust/daemon/src/forget_tools.rs`.
- **Retrieval:** `rust/daemon/src/search.rs`, `rust/daemon/src/read/search_route.rs`,
  `rust/daemon/src/read/cortex_search.rs`, `rust/daemon/src/stores/cortex.rs`,
  `rust/daemon/src/read/chronicle.rs`, `rust/daemon/src/recall.rs`.
- **Background:** `rust/daemon/src/dream/run.rs`, `dream/relations.rs`,
  `dream/candidates.rs`, `dream/queue_judges.rs`, `dream/curation_judge.rs`,
  `dream/lessons.rs`, `rust/daemon/src/maintenance.rs`.
- **Review:** `rust/daemon/src/graph_review_actions.rs`,
  `rust/daemon/src/graph_review_slots.rs`.
- **MCP and integration:** `rust/daemon/src/mcp/tools.jsonl`,
  `rust/daemon/src/mcp/tiers.json`, `rust/daemon/src/briefing.rs`,
  `plugin/hooks/hooks.json`.
- **Tests and evals:** `rust/daemon/src/search.rs` (tests module),
  `rust/daemon/harness/graph_store.py`, `rust/daemon/harness/w2e.py`, `evals/`.
- **Design:** `SECURITY.md`,
  `docs/superpowers/specs/2026-07-14-superseded-row-compaction-design.md`.

### Recorded searches

Run from the clone's root at the pinned revision. Each pattern was first run
against a term it ought to match.

- `git ls-files -- '*.py' | grep -v -E '^(rust|evals|tests|ops|plugin|examples|docs|frontend|\.github|\.claude)/'` — no match among 659 tracked Python files, so the engine is not in the tree; `pyproject.toml:1-4` says its package is deleted.
- `grep -n -i 'benchmark' README.md` — 9 lines; `README.md:45` says the LongMemEval and BEAM numbers were measured on the Python engine.
- `git grep -n -E 'UPDATE chronicle_events|invalidated_at = ' -- rust/daemon/src` — no match; control `git grep -c 'INSERT INTO chronicle_events' -- rust/daemon/src` — 1 in `dream/run.rs`.
- `git grep -n -E '"retired"|retired' -- rust/daemon/src/stores/cortex_write.rs` — only `retire_records` and `log_retired` (`:984-1051`); neither `write_fact` nor `contend` reads a retired row.
- `git grep -n 'occurred_at' -- rust/daemon/src` — the insert and duplicate check in `dream/run.rs:1204-1241` and the `SELECT`/`ORDER BY` in `read/chronicle.rs:58-63`; no `WHERE` on `occurred_at` or `recorded_at`.
- `git grep -n -E '(DELETE FROM|UPDATE|TRUNCATE) store_decisions' -- rust ops` — no match; control `git grep -c 'INSERT INTO store_decisions' -- rust/daemon/src` — 1 in `forget_tools.rs`.
- `git grep -n 'valid_time: Some' -- rust/daemon/src` — `cortex_members.rs:195`, `cortex_write.rs:576`, `world.rs:369`, each the write clock, and `lessons.rs:338`, the dream's earliest-signal time; every other `LessonWrite` passes `valid_time: None`.
- `git grep -n 'revive' -- rust/daemon/src` — `revive: false` at `dream/relations.rs:459` only; `revive: true` at `graph_write_tools.rs:362`, `graph_review_actions.rs:1506`, `lesson_write.rs:155`, `dream/queue_judges.rs:1195`.
- `git grep -n 'DECIDED_BY' -- rust/daemon/src/graph_review_actions.rs` — the constant `"agent"` at `:36`, used for every MCP review call.
- `git grep -n -i -E 'tenant|project TEXT|user_id' -- rust/daemon/src/storage/schema.sql rust/daemon/src/storage/schema_plan.json` — `client_sessions.project` (`:471`) and three coordination-board tables (`:480`, `:501`, `:539`); no memory table.
- `git grep -n -E 'revive|supersede_edge|graph_unrelate' -- 'rust/daemon/harness/*dream*.py' 'rust/daemon/harness/w2e*.py' 'rust/daemon/src/dream/*tests*.rs'` — `w2e.py:2224`, `:2289`, `:2440` (unrelate, then an explicit re-assertion that revives) and `judge_merge_queue_tests.rs:199`; no dream run over a removed edge.
- `git grep -n -i -E 'agent-memory-atlas|neoneye'` — no match; the repository's `docs/atlas/` is its own codebase map.

## History

**2026-12-14** — [`1971bc727c95c57f806e6a16b355d6ee4ebef599`](https://github.com/Pseudogiant-xr/Pseudolife-MCP/commit/1971bc727c95c57f806e6a16b355d6ee4ebef599) — first report, at the merge of the 0.30.0 release batch, dated 14 December 2026. Three marks: `tombstone` on graph edges, `trust_state` on facts, `negative_eval` on entry search; `bitemporal` and `audit_log` withheld as near-misses ([section 9](#capability-marks)). Screened before reading: a Claude Code plugin with hooks, `conftest.py` files and a fixture `build.rs`, read as data; `SECURITY.md` asks for private reports. Read with `git grep` and `sed`; nothing installed, built or run.
