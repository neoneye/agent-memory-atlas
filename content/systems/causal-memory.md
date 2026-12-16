---
title: "causal-memory"
eyebrow: "Decision-outcome graph with inhibitory edges"
description: "A Rust MCP memory server that stores decision-to-outcome edges in SQLite and recalls them by spreading activation, with inhibitory prevented edges."
root: ../..
page_kind: system
source_name: "JingxuanC/causal-memory"
source_url: https://github.com/JingxuanC/causal-memory
archive_name: "JingxuanC--causal-memory"
revision: 9d1319f1e6c2846ecf4caed92b5bd280fca1b3f1
revision_url: https://github.com/JingxuanC/causal-memory/commit/9d1319f1e6c2846ecf4caed92b5bd280fca1b3f1
analyzed_at: 2026-12-15
licence: "Apache-2.0 in LICENSE, agreeing with Cargo.toml, both pyproject.toml files and dsh-plugin/package.json; no rider"
size: "52,658 lines of Rust under crates/, in-module tests included: the core library 34,745, the CLI and MCP server 13,393; a 559-line Hermes provider in Python and a 425-line DeepSeek Harness plugin in JavaScript"
activity: "369 commits from 26 July to 6 December 2026, 342 of them under the author names jingxuanC and hejingxuan; version 0.10.0, marked alpha"
tests: "482 Rust test attributes, 42 Python test functions and 14 JavaScript cases committed; none run for this report"
capabilities: "bitemporal, negative_eval"
capability_evidence:
  bitemporal: "causal edges written by the CLI ingest paths | crates/causal-memory/src/store/mod.rs:56-60, :65-75, crates/causal-memory/src/store/write.rs:388-405, :129-144, crates/causal-memory/src/extractor.rs:200-229, crates/causal-memory-cli/src/commands/distill.rs:88-194, crates/causal-memory/src/memory/unified.rs:100-103 | event_time is when the decision or outcome happened, discovered_at when the row was written and valid_to when the system invalidated it; `causal-memory distill` stamps event_time from the session file's date and `causal-memory extract` from the transcript's tool-result timestamp, and a time anchor parsed from a query ranks by event_time. Limits: the MCP record_decision and remember tools, the Python bindings and the Hermes provider always pass now, so the two clocks are equal there; the raw-turn writer stores the turn timestamp in both columns; facts carry no event time | none"
  negative_eval: "causal-edge invalidation, fact retirement and tenant isolation | crates/causal-memory/tests/memsec.rs:186-235, crates/causal-memory/src/memory/tests.rs:1115-1150, crates/causal-memory-cli/src/tenant.rs:870-994, crates/causal-memory/src/store/tests.rs:236-248 | the invalidated `caused` edge for an injected payload must not surface in spreading activation while the re-recorded `prevented` edge must; a fact retired by replace_same_key must not surface in search_memory_entries while its replacement must; bob's MCP search_facts and search_causal must not return alice's values while his own do; an invalidated edge must not appear in a forward chain | crates/causal-memory/tests/memsec.rs retagging_caused_attack_as_prevented_neutralizes_it"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed edge between two text chunks: decision to outcome with relation caused, enabled, prevented or no_effect, plus distilled lessons and events as self-edges; a flat fact keyed on key, value and a scope label; mined cross-task meta edges; Hebbian co-occurrence links"
  storage: "One SQLite file, causal.db, schema version 19: chunks, causal_edges, agent_facts, meta_causal_edges, session_logs, embeddings per layer, a persistent BM25 postings table, cooccurrence_edges, recall_audit, decision_forks and pending_predictions. Multi-tenant HTTP opens one file per tenant"
  retrieval: "BM25 and optional embedding cosine pick up to 16 seeds; spreading activation runs over an in-memory CSR graph whose edge types carry fixed coefficients, prevented at minus 0.3; a dual-pool RRF path is the fallback; a date phrase in the query re-ranks by event time"
  write: "Agent tools record_decision and record_fact write directly; remember runs an LLM distiller synchronously; CLI extract and distill ingest transcripts and dated session files; the Hermes provider calls remember on a daemon thread each turn"
  update_delete: "Soft only: valid_to on edges and facts, superseded_by on edges. A later positive outcome for the same decision text invalidates an earlier negative one at write time; an LLM judge retires falsified lessons; sleep decays confidence and soft-invalidates weak, dormant edges; re-recording a retired fact revives it; no path hard-deletes a memory row, and git-style checkout replaces the whole file with a snapshot"
  scoping: "One store per process. Facts carry user, session or agent as a class label that reads can filter on, with no identity behind it; task_tag filters causal reads. Isolation between people is a separate SQLite file per tenant or per AMC user_id"
  integration: "Rust MCP server over stdio and Streamable HTTP with 17 tools, PyO3 bindings, a Hermes MemoryProvider, a DeepSeek Harness plugin, Claude Code and Codex installers, an Agent Memory Challenge HTTP frontend, and a CLI"
  background: "None runs by itself. causal-memory sleep is a manual, non-idempotent pass that decays every valid edge, mines patterns, runs the LLM supersession judge and stamps bias flags; graph rebuilds every 512 writes or 900 seconds flush Hebbian co-activations"
  trust: "No status field gates a read. A row is valid or not by valid_to; confidence is a float set by a caller-chosen source label, and user_feedback pins an edge against garbage collection; bias_flag is an annotation nothing reads"
  strengths: "Inhibitory edges that turn a recorded failure into a negative signal on a later intervention query; a write-time contradiction pass that needs no model; a deterministic causal benchmark whose headline recomputes from a committed results file; negative tests with a present control"
  risks: "One lucky success silently invalidates a recorded failure for the same decision; a retired fact comes back when the extractor sees it again; the agent can stamp user_feedback and pin its own lessons forever; the benchmarked soft-supersession action is set only in the harness while the shipped default retires"
---

## 1. Executive Summary

causal-memory is a Rust memory server for coding agents, reached over MCP,
Python bindings and a Hermes provider. It records what an agent did and what
followed as a typed edge, `decision → outcome`, in one SQLite file, and
recalls by spreading activation over those edges. The notable part is the
inhibitory edge: a `prevented` relation spreads activation at −0.3, so a
recorded failure surfaces as a warning when the agent proposes the same action
again (`crates/causal-memory/src/hippocampus/types.rs:31-43`). The weak part is
correction. A single later success for the same decision text silently
invalidates the earlier failure, a retired fact revives when the extractor
states it again, and the agent can label its own lesson `user_feedback` and so
exempt it from forgetting.

The repository is unusually well instrumented for its size: a committed
deterministic benchmark built from typed graphs, results files beside it,
migration tests per schema version, and a recall audit row per query. Its
README describes several mechanisms in stronger terms than the shipped paths
carry them, and section 10 lists which.

A paper draft is committed under `docs/paper/`. The tree cites no arXiv id for
it; the arXiv ids it cites are for prior work such as MemRL
([arXiv:2601.03192](https://arxiv.org/abs/2601.03192)) and HeLa-Mem
([arXiv:2604.16839](https://arxiv.org/abs/2604.16839)).

## 2. Mental Model

A memory is a claim that doing X led to Y. It enters as text from the agent
(`record_decision`), from an LLM distiller run over conversation text
(`remember`, `causal-memory distill`), or from a rule-based extractor over
agent transcripts (`causal-memory extract`). Flat facts sit beside it in
`agent_facts`, keyed on `(key, value, scope)`. The store treats every valid row
as usable evidence; there is no candidate state and nothing waits.

A row has two observable conditions, derived from two columns. `valid_to IS
NULL` means it is retrievable. `superseded_by` set with `valid_to` still null
means it is retrievable and annotated as corrected. The search and trace paths
filter on `valid_to` (`crates/causal-memory/src/store/retrieve/bm25.rs:20`,
`crates/causal-memory/src/store/retrieve/semantic.rs:22`,
`crates/causal-memory/src/store/retrieve/trace.rs:17`).

An edge stops being believed in five ways, none of which deletes it:

- **Write-time contradiction.** Before inserting a new edge, the writer looks
  for valid edges with exactly the same decision text. If the old outcome reads
  negative and the new one positive, the old edge is invalidated
  (`crates/causal-memory/src/store/write.rs:118`, `:316-348`). A paraphrase at
  cosine 0.85 or above gets the same treatment when an embedder is configured
  (`crates/causal-memory/src/store/write.rs:626-673`). The rule is one-way: a
  later failure never invalidates an earlier success.
- **LLM supersession.** `resolve_updates` (agent tool) and stage 1.7 of
  `sleep` pair valid edges that share a decision chunk but differ in outcome,
  and ask a model whether the newer falsifies the older
  (`crates/causal-memory/src/store/write.rs:276-300`,
  `crates/causal-memory/src/consolidate/mod.rs:221-273`).
- **Agent invalidation.** `invalidate_decision` and `invalidate_pattern` are
  ordinary agent tools. The `reason` argument is echoed and *"not persisted"*
  (`crates/causal-memory-cli/src/server/tools.rs:176-181`).
- **Forgetting.** `sleep` decays confidence by age and soft-invalidates edges
  that are weak, dormant and untouched, except those whose source is
  `user_feedback` (`crates/causal-memory/src/consolidate/stages.rs:234-246`).
- **Distilled supersession.** A distilled item that names what it replaces, or
  whose own text reads as a retraction, invalidates the matching older items
  and writes a new valid event whose text begins `Cancelled/superseded:`
  followed by the old text (`crates/causal-memory/src/store/write.rs:446-476`).

Return is possible. `causal-memory restore` clears both columns on an edge
(`crates/causal-memory/src/store/write.rs:849-858`). For facts, return is
automatic: re-recording an invalidated `(key, value, scope)` sets `valid_to`
and `superseded_by` back to null, and the docstring says so — *"the fact is
true again"* (`crates/causal-memory/src/store/facts.rs:9-33`).

```mermaid
%% caption: How a causal lesson enters, stops being retrievable and comes back; the one-way contradiction rule and the fact revival are where a correction does not hold
flowchart TD
  src["Agent tool, LLM distill,<br/>transcript extract"]
  src --> chk{"Same decision text<br/>already valid?"}
  chk -->|"old negative,<br/>new positive"| inv["Old edge:<br/>valid_to = now"]
  chk -->|"otherwise"| live["Edge valid,<br/>retrievable"]
  inv --> live
  live --> judge{"LLM judge in<br/>sleep or resolve_updates"}
  judge -->|"Retire, the default"| gone["valid_to set,<br/>off every read"]
  judge -->|"Annotate,<br/>set by the benchmark"| ann["superseded_by set,<br/>still retrievable"]
  live --> gc{"sleep: weak, dormant,<br/>untouched?"}
  gc -->|"source is not<br/>user_feedback"| gone
  live --> agent["Agent calls<br/>invalidate_decision"]
  agent --> gone
  gone --> rest["CLI restore<br/>clears valid_to"]
  rest --> live
  gone ~~~ fact
  fact["Retired fact"]
  fact -->|"same key, value, scope<br/>recorded again"| back["valid_to = NULL,<br/>fact live again"]
```

## 3. Architecture

A Cargo workspace. `crates/causal-memory` is the library: the SQLite store
and migrations, the distiller, the hippocampus graph engine, consolidation, the
pattern miner and a `Memory` facade that every frontend calls.
`crates/causal-memory-cli` is one binary that is an MCP stdio server when run
bare, an MCP Streamable HTTP server with `http`, and a CLI for extraction,
distillation, sleep, restore, export and a git-style snapshot sync
(`crates/causal-memory-cli/src/lib.rs:108-167`,
`crates/causal-memory-cli/src/commands/git.rs:1-22`).
`crates/causal-memory-py` wraps the same facade with PyO3. `hermes-plugin/`
and `dsh-plugin/` adapt it to two agent hosts.

Everything lives in one SQLite file at schema version 19
(`crates/causal-memory/src/migrate.rs:43`). The hippocampus graph is an
in-memory CSR copy of chunks and edges, patched on each write and rebuilt
after 512 writes or 900 seconds (`crates/causal-memory/src/memory/mod.rs:32-33`).
Multi-tenant HTTP maps bearer tokens to tenants and opens one SQLite file per
tenant (`crates/causal-memory-cli/src/tenant.rs:270-276`); the Agent Memory
Challenge server does the same per `user_id`
(`crates/causal-memory-cli/src/amc.rs:85`).

### Deployment and ergonomics

Nothing besides the process has to run. Storing a decision needs no key.
`remember` and the LLM supersession judge need an OpenAI-compatible endpoint;
without one, `remember` stores the raw text as a low-confidence edge
(`crates/causal-memory/src/memory/ops.rs:263-282`) and the judge is skipped.
Semantic search needs an HTTP embedding endpoint or a build with the
`local-embed` feature, which downloads a BGE model once. Install is
`cargo build --release`, `pip install causal-memory`, or an `install.sh` that
registers the MCP server with several clients. The store is a SQLite file a
person can query and repair; `export` writes JSONL.

## 4. Essential Implementation Paths

- **Agent write.** MCP `record_decision`
  (`crates/causal-memory-cli/src/server/tools.rs:281-297`) →
  `Memory::record_decision` maps `confidence_source` to a number, judges outcome
  polarity, and calls `record_decision_full` with `event_time = now`
  (`crates/causal-memory/src/memory/ops.rs:92-125`). The store reuses chunks by
  exact text, runs the contradiction pass, inserts the edge and links
  same-context forks (`crates/causal-memory/src/store/write.rs:86-161`). The
  facade then patches the live graph, resolves pending predictions and embeds
  the edge (`crates/causal-memory/src/memory/ops.rs:128-170`).
- **Extraction.** `remember` splits text into turns, runs
  `Distiller::distill_session` synchronously and writes causal items as edges
  and everything else as facts, all stamped now
  (`crates/causal-memory/src/memory/ops.rs:233-375`). The CLI `distill` path
  writes lessons and events through `record_distilled`, which honours the
  item's date and its `supersedes` hint
  (`crates/causal-memory-cli/src/commands/distill.rs:150-200`).
- **Retrieval.** `search_memory` → `ranked_hits` → `unified_spread_hits`
  (`crates/causal-memory/src/memory/ops.rs:1011-1058`,
  `crates/causal-memory/src/memory/unified.rs:59-122`), falling back to a
  dual-pool RRF path. `intervention_query` and `counterfactual_query` sit on
  the same graph (`crates/causal-memory/src/memory/ops.rs:1790`, `:1971`).
- **Correction.** `invalidate_edge`, `invalidate_meta_edge`, `restore_edge`,
  `annotate_superseded` (`crates/causal-memory/src/store/write.rs:678-701`,
  `:849-902`); fact retirement in `crates/causal-memory/src/store/facts.rs:46-179`.
- **Background.** `consolidate::consolidate`
  (`crates/causal-memory/src/consolidate/mod.rs:56-188`), called only from the
  `sleep` CLI (`crates/causal-memory-cli/src/commands/maintenance.rs:340-445`).
- **Schema.** `CAUSAL_SCHEMA_SQL` (`crates/causal-memory/src/store/mod.rs:21-275`)
  and per-version migrations in `crates/causal-memory/src/migrate.rs`.
- **Tests.** In-module suites in `crates/causal-memory/src/store/tests.rs`,
  `crates/causal-memory/src/memory/tests.rs` and
  `crates/causal-memory/src/hippocampus/tests.rs`; integration suites under
  `crates/causal-memory/tests/`; MCP end to end in
  `crates/causal-memory-cli/tests/mcp_e2e.rs` and the tenant test in
  `crates/causal-memory-cli/src/tenant.rs`.

## 5. Memory Data Model

`causal_edges` holds `from_id` and `to_id` (chunk ids), `relation` checked
against five values, `confidence`, `discovered_by`, three times, access
counters, `outcome_polarity`, `superseded_by`, a context fingerprint and its
text, `bias_flag` and an `influenced_by` JSON array of edge ids
(`crates/causal-memory/src/store/mod.rs:65-103`). The schema comment defines
the clocks: *"event_time = when the decision/outcome actually happened"*,
`discovered_at` when the edge was written, `valid_to` when it was invalidated
(`crates/causal-memory/src/store/mod.rs:56-60`).

`agent_facts` holds `key`, `value`, a `scope` checked to `user`, `session`,
`agent` or any colon-namespaced string, `source`, `confidence`, `created_at`,
`updated_at`, `valid_to` and `superseded_by`, unique on `(key, value, scope)`
(`crates/causal-memory/src/store/mod.rs:162-175`). The scope says whom a fact
is about. It carries no user, session or agent id, so `session` scope does not
bind a fact to a session.

`session_logs` keeps raw turns and is not searched
(`crates/causal-memory/src/store/mod.rs:41-54`). `decision_forks` pairs edges
made under the same context fingerprint, and `pending_predictions` records each
counterfactual verdict and resolves it when one option is later recorded
(`crates/causal-memory/src/store/mod.rs:239-274`). `recall_audit` stores one
row per recall and is swept to 30 days and 10,000 rows
(`crates/causal-memory/src/store/audit.rs:44-48`, `:84-96`).

## 6. Retrieval Mechanics

A query is tokenised for BM25 over a persistent postings table and, when an
embedder is live, embedded with an instruction prefix. The two supply up to
16 seeds (`crates/causal-memory/src/memory/unified.rs:15`). Spreading
activation runs from those seeds over the typed graph: `caused` 1.0, `fact`
0.8, `meta` 0.6, `enabled` 0.5, co-occurrence at its learned weight,
`prevented` −0.3, `no_effect` 0
(`crates/causal-memory/src/hippocampus/types.rs:31-43`). Results sort by
absolute activation, so a strongly negative node ranks with a strongly
positive one (`crates/causal-memory/src/hippocampus/mod.rs:671-675`).

Each spread strengthens the links between co-activated nodes
(`crates/causal-memory/src/hippocampus/mod.rs:679-685`). The pairs are
buffered and flushed into `cooccurrence_edges` at the next rebuild, capped at
1.0 (`crates/causal-memory/src/memory/mod.rs:221-224`,
`crates/causal-memory/src/store/mod.rs:501-512`). Retrieval therefore changes
what retrieval returns next time.

A query that names a time ("last March") yields a window, and hits inside it
rank first by `event_time` (`crates/causal-memory/src/retrieval.rs:440-445`,
`crates/causal-memory/src/memory/unified.rs:100-103`). Output size is set by
`detail_level` and `max_tokens`; with `max_tokens` at its default of 0 there
is no cap. Retrieval is tool-mediated over MCP. The Hermes provider injects a
20-entry directory into the system prompt and a budgeted `search_memory` as
prefetch (`hermes-plugin/src/hermes_causal_memory/provider.py:346-356`).

The fact `scope` argument filters on the label when given, and the MCP
`search_facts` and `search_memory` refuse any value other than the three
canonical ones (`crates/causal-memory/src/memory/ops.rs:709-713`, `:1021-1025`).

## 7. Write Mechanics

Writes are hot-path and synchronous. `record_decision` blocks on an embedding
call when an embedder is configured and on the semantic contradiction scan
that follows (`crates/causal-memory/src/memory/ops.rs:152-172`). `remember`
blocks on a full LLM distillation (`crates/causal-memory/src/memory/ops.rs:286`).
The Hermes provider moves `remember` onto a daemon thread so the turn does not
wait (`hermes-plugin/src/hermes_causal_memory/provider.py:358-373`). A new
edge is visible to the next query, because the facade patches the in-memory
graph before returning (`crates/causal-memory/src/memory/ops.rs:128-136`).

The two extraction paths disagree. MCP `remember` stamps every item now,
ignores the date it was given for anything but the prompt, ignores the
distiller's `supersedes` hint, and writes lessons and events as facts
(`crates/causal-memory/src/memory/ops.rs:319-366`). CLI `distill` stamps the
session date, writes lessons and events as distilled edges, and retires what
`supersedes` names (`crates/causal-memory-cli/src/commands/distill.rs:163-194`).
An agent using the MCP tool gets none of the distilled-supersession machinery.

Dedup is by exact text. Identical decision or outcome text reuses a chunk,
identical distilled text returns the existing item, and identical facts upsert
(`crates/causal-memory/src/store/write.rs:105-113`, `:406-421`,
`crates/causal-memory/src/store/facts.rs:24-33`). Because the fact upsert
clears `valid_to`, an extractor that restates a retired value revives it.

### Operational cost

`sleep` re-reads every valid edge and rewrites the confidence of each one at
least a day old (`crates/causal-memory/src/consolidate/stages.rs:186-296`),
mines patterns over the store, and makes one LLM call per candidate pair up to
20. Its own header says it is *"NOT idempotent: running it twice in one day
decays twice"* (`crates/causal-memory/src/consolidate/mod.rs:23-24`). Nothing
in the tree schedules it. A cap of a fifth of the population per cycle limits
how much one run can collect (`crates/causal-memory/src/consolidate/stages.rs:255-276`).
On the read path, injection is unbounded unless the caller sets `max_tokens`.

## 8. Agent Integration

The MCP server registers 17 tools (`crates/causal-memory-cli/src/server/tools.rs:279-516`).
The agent holds every write and correction verb: `record_decision`,
`record_fact`, `remember`, `invalidate_decision`, `invalidate_pattern` and
`resolve_updates` with `apply=true`. `confidence_source` is a free argument,
and `user_feedback` sets confidence 0.95 and exempts the edge from collection
(`crates/causal-memory/src/memory/ops.rs:102-108`,
`crates/causal-memory/src/consolidate/stages.rs:246`).

Activation is by instruction: a skill and a `CLAUDE.md` paste tell the agent
when to call `intervention_query` and when to record. The Claude Code plugin
registers the MCP server and ships no hooks. The Hermes provider is the only
integration with automatic capture: `sync_turn` remembers every turn and
`on_memory_write` mirrors Hermes's own memory writes into facts with
`replace_same_key=True`, without reading `action`
(`hermes-plugin/src/hermes_causal_memory/provider.py:422-437`). If Hermes
reports a removal through that hook, the removed content becomes the current
fact. `on_pre_compress` is a no-op.

## 9. Reliability, Safety, and Trust

**One success erases a warning.** The write-time rule invalidates a valid
negative edge as soon as the same decision text is recorded with a positive
outcome (`crates/causal-memory/src/store/write.rs:337-345`). The README's
demo lesson, `git push --no-verify` followed by a forty-minute production
login failure, would be retired by one later record of the same decision text
with a positive outcome. There is no count, no review and no record of
why beyond the timestamp. The reverse never fires, so the rule biases the store
toward optimism.

**The agent sets its own trust.** `confidence_source: "user_feedback"` is an
argument on an agent tool, and the collector exempts that label forever
(`crates/causal-memory-cli/src/server/tools.rs:26-31`,
`crates/causal-memory/src/consolidate/stages.rs:246`). A model following an
injected instruction can pin a lesson beyond decay. `memsec.rs` documents the
adjacent limit in its own header: a payload recorded as `caused` spreads
positively, and the defence depends on the write being tagged `prevented`
(`crates/causal-memory/tests/memsec.rs:11-15`).

**A correction does not survive re-extraction.** Retired facts revive on
upsert, and no value-keyed record of a rejection exists. The nearest thing is
the distilled path's exact-text dedup, which returns an existing chunk even
when its edge is invalid; the `[date]` prefix in that text makes the match
fail on any other date (`crates/causal-memory/src/store/write.rs:399-421`).

**Invalidation leaves no account.** `valid_to` records when, not who or why;
the `reason` argument is dropped. `recall_audit` logs reads, not mutations, and
expires them. The git-style `commit` and `pull` keep content-addressed
snapshots of the whole store with parent pointers, which can show that a row
changed between two snapshots a person chose to take
(`crates/causal-memory-cli/src/commands/git.rs:1-22`).

**Bias flags go nowhere.** Stage 5 of `sleep` stamps `bias_flag` on edges in
skewed or zero-variance patterns *"for human review"*, and retrieval, decay and
collection ignore it by design (`crates/causal-memory/src/consolidate/stages.rs:578-580`,
`crates/causal-memory/src/store/bias_audit.rs:22-24`). Nothing clears a flag
and no surface resolves one.

**Isolation is physical.** The tenant and AMC servers give each identity its
own file, which is a stronger boundary than a predicate. In the default HTTP
mode `/mcp` and the observability routes are open until a tokens file or
`CAUSAL_MEMORY_HTTP_AUTH_TOKEN` is set, which the README states.

The SQLite store has a connection pool and a single-flight graph rebuild. No
code path hard-deletes a memory row; the git-style `checkout` replaces the
whole file with a snapshot after backing up the current one
(`crates/causal-memory-cli/src/commands/git.rs:9`). No SECURITY.md is committed.

**Marks withheld.**

- `trust_state`: valid and superseded are two nullable columns, a derived
  condition rather than a discrete status, and no state holds a memory
  without treating it as true.
- `scope_enforced`: the fact scope is a class label with no identity behind
  it. Isolation between people is a separate file, a physical partition.
- `audit_log`: `recall_audit` is a read log with retention, and the
  consolidation `delta_log` lives in memory and is never persisted.
- `human_review`: every correction verb is on the agent's tool surface, and
  the bias-flag queue has no drain.
- `tombstone`: the fact upsert is the opposite mechanism.

## 10. Tests, Evals, and Benchmarks

The suite is broad. Migration tests replay older schemas up to v19; the
store, memory and hippocampus suites run over two thousand lines each; `memsec.rs` tests the
injection case; `tenant.rs` runs an MCP isolation test end to end over HTTP.
Several negative assertions have a present control: the retired-fact test
requires the replacement to surface
(`crates/causal-memory/src/memory/tests.rs:1137-1150`), and the retag test
requires the `prevented` edge to spread negatively beside the invalidated
`caused` edge's absence (`crates/causal-memory/tests/memsec.rs:216-234`).

CausalEval generates typed DAGs, narrates them into conversations and derives
gold answers from structure (`benches/causal_eval/main.rs`). The README's v13
column, 78% overall with C7 update at 100%, recomputes exactly from
`benches/causal_eval/results_full140_20260818.jsonl`: 109 correct answers in
140 rows, category 17 correct in all 20. A later file,
`results_full140_20260819.jsonl`, scores 117 correct; neither file records the
arm or commit that produced it.

The README attributes C7 to soft supersession, the `Annotate` action. That
action is set only in the benchmark harness
(`benches/causal_eval/main.rs:1065-1066`). The shipped default is `Retire`,
*"until the 140q A/B ... says otherwise"*
(`crates/causal-memory/src/consolidate/types.rs:87-93`, `:149`), and the MCP
`resolve_updates` tool description says the superseded lesson *"is annotated
with its correction"* while running with that default
(`crates/causal-memory-cli/src/server/tools.rs:414-418`,
`crates/causal-memory/src/memory/ops.rs:1528-1539`).

The README describes sleep as *"Immutable SWR 2.0: produces a delta + clone
... with full audit log"*, and says it *"Triggers automatically when novelty entropy exceeds threshold"* (`README.md:446-448`).
`swr_consolidate_immutable` and its `delta_log` are called from one test
(`crates/causal-memory/tests/longitudinal_dynamics.rs:271`). The shipped
`sleep --immutable` copies the database file and consolidates the copy, and
plain `sleep` writes in place; nothing triggers either
(`crates/causal-memory-cli/src/commands/maintenance.rs:395-440`).

LoCoMo, LongMemEval and Memora harnesses and results are committed under
`benches/`; the README states that mem0 scores higher on fact recall. I did not
recompute those.

Tests I would want before trusting it:

- A later positive outcome does not silently retire a failure lesson without
  a count or a person.
- A retired fact stays retired when the distiller restates it.
- The agent cannot pin an edge by passing `user_feedback`.

## 11. For Your Own Build

### Steal

- **Give a negative lesson negative weight in recall.** A `prevented` relation
  that spreads below zero lets a warning outrank a neutral match instead of
  merely appearing among the hits.
- **Make the causal benchmark's answer key the graph.** Generate the DAG,
  narrate it, derive gold from structure; no annotation to argue with.
- **Record each counterfactual verdict as a prediction and resolve it when an
  option is later recorded.** A calibration ledger falls out of normal use.
- **Pair a negative assertion with a control in the same fixture,** as the
  retired-fact and retag tests do.

### Avoid

- **A contradiction rule that fires on one observation in one direction.**
  Require repetition, record the reason, or leave both and let the reader see
  the disagreement.
- **An upsert that revives on match.** A retired value restated by a model is
  the case a correction exists for; key a refusal on the value.
- **A trust label the producer supplies.** If a source string exempts a row
  from forgetting, derive it from the channel, not from the argument.
- **A benchmarked behaviour that is not the default.** Ship the setting the
  number was measured with, or publish the number for the default.

### Fit

This suits one developer who wants an agent to stop repeating a specific
mistake, runs a single process, and is willing to read the store when it
misbehaves. The graph engine and benchmark are a serious piece of work for a
project begun on 26 July 2026. It does not suit memory that must hold a correction, be
explained after the fact, or be governed by anyone other than the agent:
every correction verb belongs to the agent, and the rules that retire and
revive rows act without a record. Multi-user deployments get real isolation
from the per-tenant files.

## 12. Open Questions

- Is the one-way contradiction rule intended to let a single success retire a
  failure lesson, or is it meant to wait for the LLM judge?
- Will `Annotate` become the default once the A/B the config comment names is
  run, and which committed results file is that A/B?
- Is fact revival on upsert intended for the distiller path as well as for an
  agent re-asserting a value?
- Does Hermes call `on_memory_write` for removals, and with which `target`
  values?

## Appendix: File Index

- **Storage/schema:** `crates/causal-memory/src/store/mod.rs`,
  `crates/causal-memory/src/migrate.rs`, `crates/causal-memory/src/store/facts.rs`,
  `crates/causal-memory/src/store/audit.rs`.
- **Write path:** `crates/causal-memory/src/store/write.rs`,
  `crates/causal-memory/src/memory/ops.rs`, `crates/causal-memory/src/distill.rs`,
  `crates/causal-memory/src/extractor.rs`,
  `crates/causal-memory-cli/src/commands/distill.rs`.
- **Retrieval:** `crates/causal-memory/src/memory/unified.rs`,
  `crates/causal-memory/src/hippocampus/mod.rs`,
  `crates/causal-memory/src/hippocampus/types.rs`,
  `crates/causal-memory/src/store/retrieve/`, `crates/causal-memory/src/retrieval.rs`.
- **Background:** `crates/causal-memory/src/consolidate/mod.rs`,
  `crates/causal-memory/src/consolidate/stages.rs`,
  `crates/causal-memory/src/consolidate/types.rs`,
  `crates/causal-memory/src/store/bias_audit.rs`.
- **MCP/API/SDK:** `crates/causal-memory-cli/src/server/tools.rs`,
  `crates/causal-memory-cli/src/tenant.rs`, `crates/causal-memory-cli/src/amc.rs`,
  `crates/causal-memory-py/src/lib.rs`,
  `hermes-plugin/src/hermes_causal_memory/provider.py`.
- **Tests/evals:** `crates/causal-memory/tests/memsec.rs`,
  `crates/causal-memory/src/memory/tests.rs`,
  `crates/causal-memory/src/store/tests.rs`, `benches/causal_eval/`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
checked against a term it ought to match.

- `git grep -n -E 'DELETE FROM' -- crates | grep -v -E 'tests?\.rs|/tests/|migrate.rs'` — `crates/causal-memory/src/store/audit.rs:88`, `:92` only; no memory row is hard-deleted.
- `git grep -n -E 'swr_consolidate_immutable|delta_log' -- crates` — the definition in `hippocampus/mod.rs`, its type in `hippocampus/types.rs`, and `tests/longitudinal_dynamics.rs:271`, `:282`; nothing persists the log.
- `git grep -n -E 'SupersessionAction::Annotate|supersession_action *[:=]' -- crates benches` — `benches/causal_eval/main.rs:1066`, the match arms, and the default `Retire` at `consolidate/types.rs:149`.
- `git grep -n -i -E 'sleep --auto|auto_sleep|spawn.*consolidat|run_sleep|novelty_trigger' -- crates hermes-plugin dsh-plugin scripts integrations Makefile 'Dockerfile*'` — the CLI dispatcher and `run_sleep` only; nothing schedules sleep.
- `git grep -n -E 'SET bias_flag|bias_flag *= *NULL' -- crates` — `store/bias_audit.rs:269`, the setter; nothing clears a flag.
- `git grep -n -E 'restore_edge\(' -- crates hermes-plugin dsh-plugin` — the definition and `causal-memory-cli/src/commands/maintenance.rs:36`; no MCP tool restores.
- `git grep -n -E 'record_fact(_replacing)?\(' -- crates hermes-plugin dsh-plugin` — product writers pass `"user"` or a scope the MCP handler limits to `user`, `session`, `agent`; colon-namespaced scopes are written only in `benches/longmemeval/main.rs:567`, `:1709`.
- `git grep -n -i 'arxiv' -- docs/paper | grep -v -E '2601\.03192|2604\.27895|2607\.06401|2504\.19413|2604\.16839'` — no match; control `git grep -c -i 'arxiv' -- docs/paper` matches.
- `git ls-files plugins/claude-code` — `plugin.json`, `.mcp.json`, a README, two commands and one skill; no hooks file. Control: `git ls-files .claude-plugin` lists `marketplace.json`.
- `git ls-files | grep -i -c security` — 0; control `git ls-files | grep -i -c readme` — 20.

## History

**2026-12-15** — [`9d1319f1e6c2846ecf4caed92b5bd280fca1b3f1`](https://github.com/JingxuanC/causal-memory/commit/9d1319f1e6c2846ecf4caed92b5bd280fca1b3f1) — first report, at `9d1319f` (a fix to the Hebbian recurrence in the hippocampus engine, pull request 37, dated 6 December 2026). Two marks, `bitemporal` and `negative_eval`; the withheld marks are in [section 9](#9-reliability-safety-and-trust). Screened before reading: three auto-run surfaces (a Claude Code marketplace, a plugin manifest and an `.mcp.json` registering the stdio server), three build-time execution points (a Makefile, an eight-line `build.rs` linking CoreML on macOS, a pytest conftest), and two pyproject manifests without a lockfile beside a committed Cargo.lock. Read with `git grep`, `sed` and `jq`; nothing installed, built or run.
