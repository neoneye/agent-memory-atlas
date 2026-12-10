---
title: "MemVault"
eyebrow: "One memory for every MCP agent, behind a review gate the agents hold the key to"
description: "A Rust MCP server and CLI that injects one shared SQLite memory into many coding agents, holding AI-extracted memories out of injection until approved."
root: ../..
page_kind: system
source_name: "dreamor/MemVault"
source_url: https://github.com/dreamor/MemVault
archive_name: "dreamor--MemVault"
revision: 087a18aecfb80eab3bb6b6fbc9e685010e0e423c
revision_url: https://github.com/dreamor/MemVault/commit/087a18aecfb80eab3bb6b6fbc9e685010e0e423c
analyzed_at: 2026-12-10
licence: "MIT in LICENSE, copyright MemVault Contributors, agreeing with Cargo.toml and the dashboard's package.json; no rider"
size: "133,172 lines of Rust in 107 files across four crates: memvault-core 86,750, memvault-mcp 23,799, memvault-cli 15,625, memvault-proxy 6,998; plus a React dashboard, an Obsidian plugin and host plugins for Claude Code, Codex, Qwen and others"
activity: "925 commits on master from 7 August to 10 December 2026, 783 by Scott, 110 by dependabot[bot], six authored as Codex; version 0.8.0 tagged 9 December 2026"
tests: "2,313 Rust test functions, most inline beside the code, plus five integration files under crates/memvault-core/tests and a CLI smoke test; Vitest for the dashboard; a Python experiments directory with dated historical results"
capabilities: "trust_state, bitemporal, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "the memories table's review pair, human_reviewed and ai_generated, read as one trusted-or-not state at every injection channel | crates/memvault-core/src/models.rs:60-61, crates/memvault-core/src/router/format.rs:143-176, :193-208, :222-243, crates/memvault-core/src/router.rs:1241, crates/memvault-core/src/sync.rs:273-277 | an AI-extracted memory nobody approved is untrusted, and with MEMVAULT_INJECT_REQUIRE_REVIEW on, the default, apply_unreviewed_gate drops it from session_start, the proxy channel and the generated instruction files with the skip reason UnreviewedGated. Limits: two booleans rather than an enum, with no rejected value because reject deletes the row; the gate is one environment variable; search_memory returns unreviewed rows with the flag beside them; and the approve verb that sets the state sits on the agent's own MCP surface (section 9) | crates/memvault-core/src/router.rs:2773-2826 test_session_start_review_gate_excludes_unreviewed_all_priorities"
  bitemporal: "every memory row: event time occurred_at and the valid-time bound expires_at beside record time created_at and memory_history.changed_at | crates/memvault-core/src/models.rs:65-71, :119-138, crates/memvault-core/src/storage/sqlite.rs:87-128, :1409-1490, crates/memvault-mcp/src/server.rs:108-116 | occurred_at is supplied by the caller through MCP save_memory and extract_memories, the CLI and imports, never defaulted to the write clock, and search filters it with occurred_from and occurred_to; as_of reconstructs each hit from the pre-image snapshots memory_history keeps, through a second FTS5 index over old text. Limits: the code calls the as_of axis valid time while it selects by record time, and was_in_effect_at starts validity at created_at, so a back-dated fact is not in effect at an as_of before it was saved | crates/memvault-core/src/storage/sqlite.rs:5934 test_event_time_and_valid_time_axes_stay_independent, :7498 test_search_as_of_recalls_a_memory_by_the_text_it_had_then"
  scope_enforced: "session injection: a namespace resolved from the session's project, applied as an exact SQL predicate on the keyword and vector legs | crates/memvault-core/src/router.rs:172-184, :871-881, :911-925, crates/memvault-core/src/storage/sqlite.rs:48-56 | resolved_injection_namespace takes project:NAME from the hook's working directory or the agent profile's first namespace_filter, and every store.search and vector_search in select_session carries it. Limits: memories marked visibility shared join every session from any namespace, global memories are added to a project session, and the agent's own search_memory takes namespace as an optional argument and searches every namespace without it | crates/memvault-core/src/router.rs:5506-5565 test_shared_memory_injected_across_namespaces"
  negative_eval: "retrieval and injection exclusion, asserted with a control present in the same result | crates/memvault-core/src/router.rs:5506-5565, crates/memvault-core/src/proposal.rs:628-656, crates/memvault-core/src/storage/sqlite.rs:5639-5662 | a project-beta memory is asserted absent from a project-alpha session that does contain the shared memory; a pending edit proposal is asserted absent from search results that do contain its target; an expired memory is asserted absent from keyword search, vector search and the shared pool. The expiry case asserts an empty result with nothing else seeded, so it alone could pass on a search that returned nothing | crates/memvault-core/src/router.rs:5506 test_shared_memory_injected_across_namespaces, crates/memvault-core/src/proposal.rs:628 test_pending_proposal_is_excluded_from_retrieval_but_visible_to_review"
stack_storage: "sqlite, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A typed memory row: preference, fact, episode, entity or skill, with content, an optional instruction line that injection renders, a priority of MUST, REFERENCE or BACKGROUND, a layer L0 to L3, a namespace and two review booleans; optional explicit fact assertions, episode outcomes and relation triples"
  storage: "One SQLite file by default, ~/.memvault/data.db in WAL mode, with FTS5 indexes over live and historical text and embeddings as int8 BLOBs on the row; an optional Markdown vault with one file per memory and a disposable SQLite cache"
  retrieval: "FTS5 BM25 and a brute-force cosine scan over stored vectors, fused by RRF and reranked on recency, priority and access; superseded, pending, expired and out-of-namespace rows dropped in SQL; as_of reconstruction from history; event-time window filters"
  write: "MCP save_memory and extract_memories, CLI save and extract, REST, a Stop hook that extracts from the transcript when enabled, and transcript trace ingestion; a delta-write merges a near-duplicate into the existing row instead of inserting"
  update_delete: "Updates and deletes snapshot the pre-image into memory_history and are restorable; supersession and expiry hide a row without deleting it; agent edits to another memory are separate pending proposals; forget purges the row, its history and approval snapshots and leaves a content-hash row in forgotten_log"
  scoping: "A namespace string per memory, global or project:NAME from the working directory; session injection filters on it exactly, adds global and the shared pool; search_memory filters only when the caller passes one; per-agent API keys gate calls once any key is configured"
  integration: "An rmcp MCP server over stdio, SSE or HTTP with 23 tools, a REST API with an embedded dashboard, a CLI, Claude Code and Codex plugins with SessionStart, Stop and SessionEnd hooks, generated CLAUDE.md and AGENTS.md files, and an MCP proxy"
  background: "No timer for decay, dedup or promotion, which run when a CLI, MCP or REST call asks; a REST-server worker judges queued SessionEnd compliance jobs with an LLM; embedding backfill after writes"
  trust: "AI-extracted memories are untrusted until approved and the default gate keeps them out of every injection channel; approval runs through review_memory, which any registered agent with its key, or any caller on a keyless install, may call"
  strengths: "A review gate that is default-on and shared by every injection channel; agent corrections queued as separate proposals that leave the target injecting; three time axes kept apart, with as_of recall over historical text; erasure that purges history and leaves a hash receipt; a large inline test suite with exclusion cases that keep a control present"
  risks: "The approve verb sits in the same MCP registry as the write and the shipped review skill tells the agent to call it; the erasure receipt is keyed on the id, so a forgotten or rejected text extracted again is a new draft; forget deletes the history rows that make the record auditable; search_memory spans every namespace by default"
---

## 1. Executive Summary

MemVault is a self-hosted memory server for coding agents, written in Rust. One
SQLite file is shared by every MCP client a user runs, and a session-start hook
injects the relevant memories into each new session as priority-tagged lines.
The notable part is the injection gate: an AI-extracted memory is held out of
every injection channel until it is approved, and an agent's correction to an
existing memory is a separate pending row that leaves the original injecting.
The weak part is who approves. `review_memory` with `action=approve` is one of
the agent's own MCP tools, "admin" means any registered agent holding its key,
and the shipped review skill tells the agent to approve the drafts itself.

Around that gate sits a large amount of machinery: a delta-write that merges
near-duplicates on save, decay and three-layer promotion, episodic outcomes
with LLM-reflected lessons, procedural skills with success counts, evidence
relations, an LLM judge that scores whether a session followed the injected
MUST rules, and an `as_of` search that recalls a memory by the words it had
then. No paper accompanies the repository. The design document
`docs/DESIGN.md` and a dated experiments directory carry the project's own
hypotheses and results. The project is unrelated to the Python package once
published as `memvault`, which is [mnemostack](../mnemostack/).

**Licence.** MIT, with no rider, and the tree ships a build artifact whose
third-party notices it does not carry. The dashboard's compiled bundle,
`crates/memvault-mcp/assets/web/assets/index-CONjEZa0.js` (335 KB, minified),
is embedded into the server binary at compile time
(`crates/memvault-mcp/src/rest_api.rs:3710-3716`). `deny.toml` checks the
licences of the Rust dependency tree; nothing in the tree lists the licences of
the npm packages inside that bundle.

## 2. Mental Model

A memory is a typed row whose `content` is what search matches and whose
optional `instruction` is the line injection renders
(`crates/memvault-core/src/models.rs:47-169`). Priority decides how it is
presented: a MUST is a standing directive, a REFERENCE is context, a
BACKGROUND is filler. Nothing in the row is a belief about the world beyond
the text. What the system tracks is whether a person has vouched for it.

**Trusted or not.** Two booleans decide it: `ai_generated` and
`human_reviewed` (`models.rs:60-61`). `is_trusted` passes a memory a person
wrote or a person approved, and, behind a flag that is off by default, a MUST
corroborated by enough distinct key-verified agents
(`crates/memvault-core/src/router/format.rs:143-176`). Every agent write enters
untrusted: `Memory::new` sets `ai_generated=true, human_reviewed=false`
(`models.rs:240-279`). `memvault-cli save` enters trusted, as an
explicit human write, and an agent with a shell reaches it too
(`crates/memvault-cli/src/lib.rs:2225-2231`).

**Untrusted means not injected.** `MEMVAULT_INJECT_REQUIRE_REVIEW` defaults to
on (`format.rs:193-208`), and `apply_unreviewed_gate` removes every untrusted
memory from a session before quotas and budgets run, recording
`UnreviewedGated` as the skip reason (`format.rs:222-243`,
`crates/memvault-core/src/router.rs:1241`). The generated instruction files
use the same function (`crates/memvault-core/src/sync.rs:273-277`). An
untrusted memory is still returned by `search_memory`, with
`human_reviewed: false` in the result (`crates/memvault-mcp/src/server.rs:1688`).

**A correction is a proposal.** `propose_memory_edit` saves a new untrusted
memory carrying `proposes_supersede_of`, and leaves the target unchanged and
injecting (`crates/memvault-core/src/proposal.rs:1-30`). Retrieval excludes
pending proposals (`crates/memvault-core/src/storage/sqlite.rs:79-85`).
Approving one supersedes the target in one transaction; a reviewer can revert
the approval from a frozen snapshot in `memory_approvals`
(`proposal.rs:395-480`, `sqlite.rs:862-878`).

**How a memory stops being acted on.** It is superseded (`superseded_by`
set, row kept), its `expires_at` passes, it decays into an `archived:`
namespace, it is deleted (row removed, pre-image kept in `memory_history` and
restorable), or it is forgotten (row and history purged, a content-hash row
left in `forgotten_log`). Reject on a pending draft is a delete
(`crates/memvault-mcp/src/server.rs:2051-2075`).

```mermaid
%% caption: Every agent write enters untrusted and the default gate keeps it out of injection; the gate opens through review_memory, a verb on the same MCP surface, and a rejected or forgotten text extracted again starts over as a new draft
flowchart TD
  w["MCP save_memory,<br/>extract_memories,<br/>Stop-hook extract"]
  w --> pend["human_reviewed false<br/>ai_generated true"]
  p["propose_memory_edit"]
  p -->|"target untouched,<br/>still injecting"| pend
  human["memvault-cli save,<br/>a person's own write"]
  human --> trusted
  pend --> inbox["list_inbox<br/>review queue"]
  inbox --> rev{"review_memory<br/>MCP tool"}
  rev -->|"approve: any keyed<br/>agent, or anyone<br/>when keyless"| trusted["human_reviewed true<br/>target superseded"]
  rev -->|"reject"| del["row deleted,<br/>pre-image kept"]
  del -.->|"same text<br/>extracted again"| pend
  pend -->|"default gate on"| skip["UnreviewedGated<br/>never injected"]
  trusted --> sel["session_start:<br/>project namespace,<br/>drop superseded,<br/>pending, expired"]
  sel --> inj["MUST / REF lines<br/>under the reviewed<br/>header"]
  trusted ~~~ fg
  fg["forget: purge row,<br/>history, approvals"]
  fg --> fl["forgotten_log:<br/>id and content hash,<br/>refusal keyed on id"]
  fl -.->|"new id, same text"| pend
```

## 3. Architecture

A Cargo workspace of four crates. `memvault-core` holds the model, both
storage backends, the router that selects and formats injections, extraction,
decay, promotion, dedup, forget, compliance and the evidence relations.
`memvault-mcp` is an rmcp server over stdio, SSE or HTTP with 23 tools, and the
same crate serves a REST API and the embedded React dashboard on
`127.0.0.1:3777`. `memvault-cli` is the CLI the hooks call. `memvault-proxy`
is an MCP proxy in front of upstream MCP servers, with its own injection and
extraction modules on the same router.

The default store is one SQLite file in WAL mode
(`crates/memvault-core/src/storage/backend.rs:37-44`). It holds `memories`,
`memory_history`, `forgotten_log`, `memory_approvals`, `episodes`,
`skill_stats`, `memory_relations`, `trace_watermark`, two FTS5 tables and 36
numbered migrations with stored checksums (`sqlite.rs:307-380`, `:640-878`).
Embeddings live on the row as int8 BLOBs, and vector search is a scan over
every row with an embedding (`sqlite.rs:3134`). Embeddings come from a bundled
fastembed ONNX model, Ollama or OpenAI. The Markdown backend writes one file
per memory into a vault directory and keeps a disposable SQLite cache for
search; its forget record is a JSON file in the vault so it survives the cache
(`crates/memvault-core/src/storage/markdown.rs:866-874`).

### Deployment and ergonomics

Nothing besides the binaries has to run for keyword memory; no API key is
needed to store or recall. Semantic search needs an embedding provider, and LLM
extraction, reflection and the compliance judge need a model, Ollama by
default. Install is a script that verifies SHA-256, Homebrew, crates.io or a
Docker image. The README's first instruction is a prompt that has the agent
fetch `docs/AGENT-INSTALL.md` from `master` and follow it. The SQLite store is
inspectable with any SQLite client; the Markdown backend is editable by hand
and reindexed.

## 4. Essential Implementation Paths

- **Capture.** MCP `save_memory` (`crates/memvault-mcp/src/server.rs:1001`)
  authenticates under `MEMVAULT_AUTH_SCOPE` and calls `WriteService::save`
  (`crates/memvault-mcp/src/write_service.rs:278`), which runs `MemoryWriter`.
  The writer refuses credential-shaped text and blank content, then either
  inserts, skips a near-exact duplicate, or merges the residual into an
  existing row above a similarity threshold of 0.7
  (`crates/memvault-core/src/writer.rs:1-17`, `:141-240`). A merge that pulls
  unreviewed text into a reviewed row revokes its review (`writer.rs:456-470`).
- **Extraction.** `extract_memories` and `memvault-cli extract` run a rule
  extractor and, when configured, an LLM extractor; every candidate is saved
  untrusted. The Stop hook `session-extract.sh` hands the transcript to the CLI
  and is off unless `MEMVAULT_HOOK_EXTRACT=1`
  (`plugins/memvault/hooks/session-extract.sh:6-7`, `:25`). Trace ingestion
  stores each signalling transcript turn as an L0 evidence row and links each
  distilled candidate to it (`crates/memvault-core/src/trace.rs:5-18`).
- **Retrieval.** `SqliteStore::search` runs FTS5 BM25 over pre-tokenised
  text, CJK unigrams and bigrams included (`sqlite.rs:1585-1586`).
  `push_filters` adds the namespace, type and priority predicates and drops
  superseded, pending and expired rows (`sqlite.rs:44-128`). `HybridMerger`
  fuses keyword and vector lists by RRF with k=60
  (`crates/memvault-core/src/hybrid.rs:79-81`).
- **Context assembly.** `select_session` resolves the namespace, takes a
  recency pool and a context-keyword pool, adds vector hits, reranks, applies
  type and intent penalties, pulls in matching lessons and skills, adds up to
  20 shared memories, unions every MUST, then applies the review gate, quotas
  and the token budget (`crates/memvault-core/src/router.rs:841-1411`). The
  defaults are 8 memories and 1,500 tokens per agent profile
  (`crates/memvault-core/src/models.rs:521-531`).
- **Correction.** `propose_memory_edit`, `withdraw_memory_edit`,
  `review_memory` and `revert_approval` (`server.rs:1855-2136`) over
  `proposal.rs`. `ApproveSupersede` commits the approval and the supersede in
  one IMMEDIATE transaction on SQLite and through a journal on Markdown
  (`proposal.rs:414-470`).
- **Forget.** `ForgetManager::erase_one` writes the `forgotten_log` row, then
  calls `purge`, which deletes the memory's history, its history FTS rows, its
  approval snapshots and the row (`crates/memvault-core/src/forget.rs:348-380`,
  `sqlite.rs:2789-2845`).
- **Background.** None on a timer for memory content: `run_decay`,
  `run_dedup` and `run_promote` run when the CLI, MCP or REST asks. The REST
  server runs a worker that judges queued SessionEnd compliance jobs with an
  LLM (`crates/memvault-mcp/src/compliance_worker.rs:1-7`).
- **Tests.** Inline in each module; integration files in
  `crates/memvault-core/tests/`; `scripts/e2e-release-check.sh` against built
  binaries.

## 5. Memory Data Model

```text
memories: id, memory_type, content, instruction, priority, layer,
  source_agent_id/type/session_id, namespace, visibility (scoped|shared),
  confidence, tags, decay_score, access_count, last_read_at,
  ai_generated, human_reviewed, identity_verified, corroborating_agents,
  created_at, updated_at, occurred_at, expires_at, archived_at,
  superseded_by, proposes_supersede_of, source_trace_ids, friction_evidence,
  fact_assertion, fact_management, fact_key ..., embedding
memory_history: history_id, memory_id, operation (update|delete), snapshot, changed_at
memory_approvals: replacement_id, target_id, target_snapshot, approved_revision, approved_at, reverted_at
forgotten_log: memory_id, content_hash, namespace, priority, visibility, scope, reason, requested_by, must_override, erased_at
episodes, skill_stats, memory_relations (supports | contradicts | sourced_from | ...), trace_watermark
```

Three time axes are kept apart on purpose, and the struct says why
(`models.rs:119-138`). `occurred_at` is when the event happened, supplied by
the caller and `None` otherwise (`models.rs:65-71`); `created_at` is
ingestion; `expires_at` is when the memory stops being true. A fourth clock is
`memory_history.changed_at`, which is what `as_of` selects by.

Scope is a namespace string, canonicalised for project names on both write and
read (`sqlite.rs:48-56`). `visibility = shared` puts a memory into every
session regardless of namespace. Provenance is the source agent, whether its
key was checked, the L0 evidence rows a memory was distilled from, and
`supports`, `contradicts` and `sourced_from` relations; an active
contradiction accelerates decay.

Explicit facts are a second, narrower model: a caller-keyed assertion with a
source order and a cardinality, which a producer holding a registered key may
resolve against earlier values of the same key (`crates/memvault-core/src/facts.rs:1-7`).

## 6. Retrieval Mechanics

Retrieval is automatic at session start and tool-mediated after it. The hook
calls `memvault-cli session-start --format hook-json`, which runs the selection
in section 4 and prints the formatted block as the session's additional
context (`plugins/memvault/hooks/session-start.sh:45-48`). Trusted memories
appear under a header marking them as human-confirmed, ordered MUST, REF, BG;
with the gate off, untrusted ones appear in a separate block that tells the
model to treat them as data (`format.rs:18-19`, `:299-330`). Overflow beyond the budget
is summarised as one-line pointers in the default layered disclosure.

`search_memory` exposes keyword, semantic and hybrid modes, `min_score`,
`expand_relations` for one-hop relation context, `as_of`, and an event-time
window. `as_of` walks a memory's snapshots and returns the first whose
`changed_at` postdates T, else the live row, provided it was in effect
(`sqlite.rs:1409-1490`); a second FTS5 index over snapshot text lets a memory
be found by wording it no longer has (`sqlite.rs:813-833`).

The likely failure is over-recall on the agent's own search: without a
`namespace` argument it spans every project. The vector leg is a full scan,
which bounds the practical store size more than any index would.

## 7. Write Mechanics

Writes are synchronous on the calling tool. A save returns `saved`, `merged`
or `skipped` with the row id, and the row is keyword-searchable at once. The
embedding is computed inline when the provider is ready and otherwise
backfilled, with `vector_pending` in the response. A trusted write is
injectable at the next session start. An untrusted one, which is every
agent or hook write, is injectable only after someone approves it, so the lag
is the review queue's.

The delta-write replaces an append-only log with in-place merging: a save
similar to an existing memory in the same namespace appends only its
non-overlapping residual to that row (`writer.rs:9-17`). Each merge snapshots
the pre-image into `memory_history`, so the merge is reversible from a
checkpoint. Credential-shaped text is refused at the writer and again at the
store.

No pass rewrites the whole store on a schedule. `decay` lowers
`decay_score` and archives below a threshold, faster for memories with an
active contradiction or a harmful verdict from the compliance judge.
`promote` consolidates groups of L1 memories into L2 and L2 into L3; its
products are untrusted until reviewed. Auto-forget of long-archived memories
is off by default (`forget.rs:53-60`).

## 8. Agent Integration

The MCP surface carries 23 tools: save, search, session start, extract,
evidence, outcomes, inference, dedup, decay, promote, forget, compliance
reports and the review set, `list_inbox`, `review_memory`,
`propose_memory_edit`, `withdraw_memory_edit` and `revert_approval`
(`server.rs:985-3053`). The Claude Code plugin registers four hooks: SessionStart
for recall and starting the server, Stop for extraction and outcome inference,
both off by default, and SessionEnd for queueing a compliance job, on by
default (`plugins/memvault/hooks/hooks.json`,
`plugins/memvault/hooks/session-outcome.sh:7-8`,
`plugins/memvault/hooks/session-compliance-end.sh:24`). The Qwen plugin
registers the same scripts. `memvault-cli sync` writes reviewed memories into
CLAUDE.md, AGENTS.md and other hosts' instruction files.

The agent's agency is wide. It can save, merge, propose, forget by id or by
criteria with `dry_run=false`, approve and revert approvals. The skills and
slash commands shipped for Claude Code, Codex, Qwen and opencode tell it how:
`memvault-review` lists the inbox and has the agent approve, edit or reject
each draft (`plugins/memvault/skills/memvault-review/SKILL.md:8-19`); its premise is that *"the human (aided by you) decides"* (`:9`).

## 9. Reliability, Safety, and Trust

**The review gate does not survive the actor test.** `review_memory` is
registered on the same MCP server as `save_memory`. Its handler calls
`authenticate_admin_tool` (`server.rs:2023`), and the comment above it says
the review workflow is *"a human's tool"* (`server.rs:2016-2022`).
`authenticate_admin` accepts any registered agent that presents its own key,
and anyone at all on an install with no keys (`router.rs:723-744`). The auth
module defines no admin identity apart from the agents. A stdio server
launched for an agent resolves that agent's key from its environment for every
tool, approval included (`server.rs:173-200`). The shipped review skill then
instructs the agent to approve accurate drafts
(`SKILL.md:17`). So the agent that wrote a memory can clear its review, and
the shipped workflow has it do so. `human_review` is withheld on that.

The proposal module states the threat it exists for: write access is
injection authority, and an edit that landed at once *"would let one
compromised or spoofed agent rewrite a binding MUST"* (`proposal.rs:11-16`).
The same agent can approve its own proposal. The design is right about which
door to guard and puts the key on the agent's side of it. Moving `approve`,
`edit` and `revert_approval` off the MCP surface to the dashboard or an
interactive CLI would close it without changing the data model.

**The erasure receipt is keyed on the id.** Forget writes a SHA-256 of the
content to `forgotten_log` and never reads it back: no write path compares a
new memory's content with the stored hashes. The Markdown backend's refusal,
`is_forgotten_id`, keeps a forgotten id from being recreated
(`markdown.rs:948-956`). Extraction mints a new id for every candidate, so
the same text, forgotten and then extracted again, is a new pending draft. A rejected draft leaves no record either. `tombstone` is withheld; the
hash is already computed and stored, and a lookup in `MemoryWriter::save`
would make it one.

**The history is append-only until a forget.** Updates and deletes snapshot
the pre-image into `memory_history` (`sqlite.rs:1068-1090`), and only `purge`
deletes from it (`sqlite.rs:2804`). Purge removes every snapshot of the
erased memory and its approval records, deliberately, so nothing restorable
remains; the receipt keeps id, hash, scope, reason and `requested_by`. Rows
carry no actor for the update itself, and creation is not an event. Whole
history rows dropped on erasure is why `audit_log` is withheld.

**The scope boundary holds on injection and not on the agent's search.**
Session start filters on the resolved project namespace in SQL. The shared
pool and global memories join every session by design. `search_memory`
filters only when the caller passes a namespace (`server.rs:407-408`), so an
agent in project A searching without one reads project B.

**Writes are serialised by SQLite.** Approvals use IMMEDIATE transactions and
refuse a second approval for an already-superseded target. Crash recovery on
the Markdown backend replays a frozen approval intent rather than inferring
one from links.

## 10. Tests, Evals, and Benchmarks

I ran nothing. I counted 2,313 `#[test]` and `#[tokio::test]` attributes in
the Rust tree. The README claims about 2,300 and a CI coverage gate of 92% of
lines. Many tests carry a comment naming the defect they guard, by audit
number.

The exclusion cases are the strongest part. The cross-project case seeds a
shared memory and a project-beta memory, starts a project-alpha session, and
asserts the shared memory is present and the beta memory absent
(`router.rs:5506-5565`). The proposal case asserts the target is present and
the pending proposal absent from one search (`proposal.rs:628-656`). Both keep
a control in the same result, so neither passes on an empty retriever. The
expiry cases seed only the expired row and assert an empty result
(`sqlite.rs:5639-5662`); they alone would pass on a search that returned
nothing. The review-gate case asserts exactly one injected memory, the
reviewed one, and both unreviewed ids in the skip list (`router.rs:2773-2826`).

No test asserts that an agent cannot approve its own draft; the auth tests
cover invented agent ids, not the producer's own key.

`docs/experiments/` holds dated, self-labelled results: hypotheses H1 to H7
run with local models, a BEAM adherence harness with historical scores, and a
MemoryAgentBench run whose multi-hop keyword result the README there marks as
negative. The directory's own status table says which numbers are historical
and which are not claimed. I did not rerun any of them.

## 11. For Your Own Build

### Steal

- **Queue an agent's correction as its own row.** A proposal saved beside its
  target, excluded from retrieval, keeps the old value live until a decision,
  and approval and supersede commit together.
- **Gate every injection channel through one function.** Session start, the
  proxy and generated instruction files all call `apply_unreviewed_gate`, so a
  new channel cannot forget the review state.
- **Recall by the words a memory had.** Index snapshot text in a second FTS
  table and let an as-of search find a memory reworded since.
- **Revoke review on absorption.** A merge that pulls unreviewed text into a
  reviewed memory drops it back to the inbox.

### Avoid

- **An approve verb in the producer's tool registry.** Authentication that
  checks a key the producer holds is not a second actor.
- **An erasure record nobody reads on write.** A content hash written and never
  consulted proves an erasure happened and does not stop it recurring.
- **Optional scope on the agent's search.** If injection is project-scoped and
  search is not, the boundary is a default the model can step past.

### Fit

MemVault suits one developer running several agents on one machine who wants a
single memory with an inbox to curate, and who will review the inbox personally
rather than delegate it to an agent. It is a large codebase for one maintainer,
written fast, with a habit of documenting each fixed defect beside the fix.
A team that needs a gate an agent cannot open should move the approval verbs
off the MCP surface before relying on the inbox.

## 12. Open Questions

- How large a store the full-scan vector leg stays usable at.
- Whether the compliance judge's verdicts track real adherence on a held-out
  set; `JUDGE-PROMPT-V5.md` describes the calibration but nothing was rerun.
- Whether hosts other than Claude Code and Codex pass the working directory the
  namespace resolution depends on.

## Appendix: File Index

- **Model and storage:** `crates/memvault-core/src/models.rs`,
  `src/storage/sqlite.rs`, `src/storage/markdown.rs`,
  `src/storage/approval_journal.rs`, `src/storage/backend.rs`, `src/facts.rs`.
- **Write path:** `src/writer.rs`, `src/dedup.rs`, `src/extractor.rs`,
  `src/llm_extractor.rs`, `src/trace.rs`,
  `crates/memvault-mcp/src/write_service.rs`.
- **Selection and injection:** `src/router.rs`, `src/router/format.rs`,
  `src/hybrid.rs`, `src/rerank.rs`, `src/sync.rs`.
- **Correction and erasure:** `src/proposal.rs`, `src/forget.rs`,
  `src/decay.rs`, `src/promote.rs`.
- **Auth:** `src/auth.rs`, `router.rs` (`authenticate_*`),
  `crates/memvault-mcp/src/server.rs` (`resolve_agent_api_key`).
- **MCP, REST, CLI, hooks:** `crates/memvault-mcp/src/server.rs`,
  `rest_api.rs`, `compliance_worker.rs`, `crates/memvault-cli/src/lib.rs`,
  `plugins/memvault/hooks/`, `plugins/memvault/skills/`.
- **Tests:** inline modules, `crates/memvault-core/tests/`,
  `crates/memvault-cli/tests/smoke.rs`, `docs/experiments/`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -i 'admin' -- crates/memvault-core/src/auth.rs` — no match; control `git grep -c -i 'api_key' -- crates/memvault-core/src/auth.rs` — 19.
- `git grep -n 'content_hash' -- crates` — writers, row parsing, the Markdown forgotten-log merge and CLI display; no comparison against a new memory's content.
- `git grep -n 'DELETE FROM memory_history ' -- crates` — `sqlite.rs:2804`, inside `purge`, only.
- `git grep -n -E 'run_decay|run_promote|run_dedup|DecayManager' -- crates/memvault-mcp/src/main.rs crates/memvault-mcp/src/lib.rs crates/memvault-cli/src/server.rs scripts` — no match; control `git grep -c -E 'run_decay' -- crates/memvault-cli/src/lib.rs` — 1.
- `sed -n 40,130p crates/memvault-mcp/src/server.rs | grep -c -E 'human_reviewed|ai_generated'` — 0, so MCP `save_memory` takes no review flag; control `grep -c 'human_reviewed' crates/memvault-mcp/src/rest_api.rs` — 35.
- `git grep -n -i -E 'arxiv|bibtex|CITATION|doi\.org' -- README.md docs` — only the BEAM citation in `docs/experiments/`; no paper for MemVault itself.

## History

**2026-12-10** — [`087a18aecfb80eab3bb6b6fbc9e685010e0e423c`](https://github.com/dreamor/MemVault/commit/087a18aecfb80eab3bb6b6fbc9e685010e0e423c) — first report, at the merge of pull request 270 dated 10 December 2026, 18 commits after the 0.8.0 tag. Four marks: `trust_state`, `bitemporal`, `scope_enforced`, `negative_eval`; `human_review`, `tombstone` and `audit_log` withheld with the reasons in [section 9](#9-reliability-safety-and-trust). Screened before reading: eight auto-run surfaces, all host-plugin hook registrations (SessionStart, Stop, SessionEnd) that run only if the plugin is installed, 15 dependency files inside the cooldown window and three unpinned surfaces. The hook scripts were read as data. Read with `git grep` and `sed`; nothing installed, built or run.
