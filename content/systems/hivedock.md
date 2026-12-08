---
title: "HiveDock"
eyebrow: "A desktop dock that gives eleven coding agents one SQLite memory and asks a person before it merges what it extracted"
description: "A Tauri desktop app that captures eleven coding agents' sessions into one local SQLite memory, distils facts and a profile, and injects them back."
root: ../..
page_kind: system
source_name: "Zafer-Liu/hivedock"
source_url: https://github.com/Zafer-Liu/hivedock
archive_name: "Zafer-Liu--hivedock"
revision: 37b576b0278b5fc6d38bd81c3fb751d8c3c9ed83
revision_url: https://github.com/Zafer-Liu/hivedock/commit/37b576b0278b5fc6d38bd81c3fb751d8c3c9ed83
analyzed_at: 2026-12-08
licence: "Apache-2.0 in LICENSE, unmodified and with no rider; no package.json or Cargo.toml declares a licence"
size: "76,223 lines of Rust under src-tauri/src, 35,465 of them non-test code in the memory_*, telemetry_store and cloud_sync modules; 35,284 lines of TypeScript under frontend/src; a 616-line Rust sync server under vault/"
activity: "134 commits from 5 June to 8 December 2026, 130 by Zafer_Liu and four release commits by github-actions[bot]; version 2.1.2; renamed from Agent Manager to Vibe Assistant and then to HiveDock"
tests: "821 Rust test functions, 529 of them in the memory, telemetry-store and cloud-sync modules, run by cargo test in CI; one frontend test file; none run here"
capabilities: "human_review, negative_eval"
capability_evidence:
  human_review: "L1 refinement — a model's merge, rewrite, archive or conflict proposal waits as a pending action until a person applies it in the desktop UI | src-tauri/src/memory_refinement.rs:1, :1303-1311, src-tauri/src/telemetry_store/refinement.rs:723-800, src-tauri/src/lib.rs:273, frontend/src/components/MemoryRefinementPanel.tsx:541 | the refinement model's output is stored as actions with status pending and changes nothing. `refinement_apply`, reachable only as a Tauri command from the webview, re-checks each original's signature, marks the action stale if a source changed or was pinned, and for a conflict refuses to apply without a person-chosen source and person-confirmed text. The six MCP tools are reads, and the loopback HTTP routes are reads, capture and telemetry; none names an apply, publish or resolve verb. Limits: L1 memories themselves are admitted with no review, and the L3 profile's draft-then-publish gate is bypassed by the default scheduler | src-tauri/src/telemetry_store/refinement_tests.rs:219-247 (a generated conflict draft leaves both originals in place until refinement_apply runs)"
  negative_eval: "L1 candidate selection — committed fixture cases naming memories that must not be returned, beside ones that must | src-tauri/src/memory_retrieval/evaluation.rs:34-63, src-tauri/src/memory_retrieval/fixtures.json:53-65, :91-101, src-tauri/src/memory_retrieval/benchmark/metrics.rs:18-46 | each case nominates candidates, runs `select_candidates`, and asserts both recall 1.0 on `expected` and a forbidden rate of 0.0. `scope_before_truncation` nominates two equal-text memories in domains a and b, scopes to b with limit 1, and forbids the a one; `deleted_vectors_and_duplicate_votes` has the vector arm nominate an id absent from the ledger and forbids it while expecting the live one. The metric has its own control (`evaluation.rs:66-74` asserts a forbidden rate of one third). Limits: the semantic nominations are fixed inputs, so the case tests fusion and filtering, not an end-to-end recall | src-tauri/src/memory_domain.rs:1521-1550 also asserts a domain-scoped keyword search over two matching rows returns only the in-domain one"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Three layers of text. L1 is one to three typed records per captured session (summary, fact, decision, constraint, preference_candidate, open_item) with a durability of session, short_term or long_term; L2 is one working-memory document; L3 is one long-term profile document. Person-written and Hive Plaza entries sit in L1 as user-defined rows"
  storage: "One SQLite file in the app's config directory holding the L0 event ledger, L1 rows, domain links, L2/L3 documents with their L1 sources, refinement runs and cloud-sync state; embeddings are cached in a separate disposable SQLite database"
  retrieval: "recall_memory routes the query to up to two topic domains with a decision model, runs SQL LIKE keyword search and an OpenAI-compatible embedding search inside them, and fuses with RRF, MMR and expansion; low-confidence routing or domain_mode off searches everything. L2 is injected at session start and L3 on every prompt"
  write: "Client hooks curl session events to a loopback server, transcript scanners read client files, and an idle flusher sends each finished session to an extraction model whose records land live at once; L2 and L3 are rebuilt on demand or by a 30-minute scheduler"
  update_delete: "A person edits or deletes an L1 row in the UI; deletion writes a tombstone on the row id, which is a hash of the session key and the record's position, and syncs it to other devices. Refinement merges and rewrites are applied by a person and can be undone. L2 is overwritten in place; L3 versions are archived on publish"
  scoping: "One store per user account with a single owner; topic domains (work, study, job search, life, project and custom) filter recall when the router or the caller chooses them, and the caller can turn them off. Nothing filters by project path or by client"
  integration: "Hooks for Claude Code, Codex, Qoder, WorkBuddy, Gemini CLI and Antigravity; an MCP server with six read tools, which the README lists for twelve clients; a DeepSeek Harness bridge plugin; a loopback HTTP API on port 9420"
  background: "Idle-session extraction, an L2/L3 refresh every 30 minutes that rebuilds L2 after seven days of new evidence and rebuilds and publishes L3 after 30, incremental embedding builds, optional cloud sync, and opt-in history archival"
  trust: "Refinement proposals are withheld until a person applies them; injection reads only published L2 and L3, but the default scheduler publishes each L3 draft as it writes it, L2 is born published, and extracted L1 rows are trusted on arrival with no status"
  strengths: "A refinement queue whose model output is a proposal and whose conflicts need a person to pick the source and write the result; provenance from L3 and L2 back to the L1 rows they used; a context token that lets an agent read only the source excerpts of memories it was just given; fixture tests with forbidden ids"
  risks: "The loopback API has no authentication and answers any origin, so a web page can read the profile and plant user messages; the cloud vault key is one unsalted SHA-256 of the password; the L3 human gate is bypassed by a scheduler that is on by default; the deletion tombstone is keyed on a position, so a re-extracted value can return"
---

## 1. Executive Summary

HiveDock is a Tauri desktop app that gives the coding agents on one machine a
shared memory, skill library and MCP configuration. It captures every session
of eleven clients into one SQLite ledger, extracts one to three typed records
per session, and consolidates them into a working memory and a profile that
are injected back into every client. The notable part is the refinement queue:
a model proposes merges and rewrites, nothing changes until a person applies
them, and a conflict needs a person to choose the source and confirm the text.
The weak part is the perimeter. The loopback API answers any web origin with no
credential, and a scheduler that is on by default bypasses the profile's
advertised human gate.

It has its own store. It does not copy other clients' memory files: it reads
their transcripts and hook events and keeps what it extracts in its own
SQLite file, under one owner, `agent-manager`
(`src-tauri/src/memory_ingest.rs:39`). The skill and MCP halves of the app do
write into other clients' configuration and skill directories, and are outside
this report.

**Licence.** Apache-2.0, and the code points at a specification the tree has
never contained. Four design documents are cited from seven source files as
the contract a module implements — `docs/16-cloud-memory-vault-design.md` for
the sync engine (`src-tauri/src/cloud_sync.rs:2`),
`docs/30-dsh-bridge-plugin-plan.md` for the unauthenticated loopback routes
(`src-tauri/src/agent_http.rs:383`), and two more for history archival and
Hive Plaza. No `docs/` directory exists at any of the 134 commits. The
Baidu Netdisk sync target downloads an OpenList release from GitHub and runs
it as a local gateway (`src-tauri/src/openlist_runtime.rs:367`), and the tree
does not state that program's terms.

## 2. Mental Model

A memory is an extracted sentence about the user's work, and it is trusted the
moment it is written. The layers above it are summaries with a lifecycle.

**L0 is what happened.** Every hook event and every scanned transcript becomes
a row in `agent_events`, one row per session for native transcripts, with the
conversation text and an extraction state of pending, stored or failed
(`src-tauri/src/telemetry_store.rs:327-333`, `:566-580`). It is evidence, never
injected whole.

**L1 is what was said, and it is live at once.** When a session goes idle, the
extraction prompt asks for at most three records, the first a session summary,
each typed and tagged with a durability, with `long_term` reserved for
preferences the user stated explicitly (`src-tauri/src/memory_ingest.rs:512-518`).
The records are inserted with no status and are searchable by `recall_memory`
on the next call. A transcript revision deletes the session's unedited rows and
extracts again (`src-tauri/src/telemetry_store.rs:566-572`).

**An L1 row stops being acted on in three ways.** A person deletes it, which
writes a tombstone on its id (`src-tauri/src/telemetry_store/l1_sync.rs:21-36`).
A person edits it, which marks it protected from re-extraction and refinement
(`src-tauri/src/telemetry_store/memory_store.rs:1104-1119`). Or a person applies
a refinement action that replaces it with a merged copy, which can be undone.
Nothing expires an L1 row, and nothing marks one doubted.

**L2 and L3 are documents with states.** L2, the working memory, is a map-reduce
of recent L1 and is written `published` (`src-tauri/src/memory_ingest/layers.rs:425-433`).
L3, the profile, is written `draft` from published L2 plus long-term L1
decisions, constraints and preference candidates
(`src-tauri/src/memory_ingest/layers.rs:69-86`, `:543-550`). Publishing archives
the previous version. Only `published` documents are injected.

```mermaid
%% caption: Extracted L1 records are live on arrival; a refinement proposal waits for a person; the L3 profile's draft can be published by a person or by the default scheduler
flowchart TD
  cap["Client hooks, bridge,<br/>transcript scans"]
  cap --> l0["L0 agent_events<br/>one row per session"]
  l0 --> ext["Extraction model<br/>1 to 3 typed records"]
  ext --> tomb{"Row id = hash of<br/>session key, position<br/>Tombstoned?"}
  tomb -->|"yes: that position<br/>is skipped"| skip["Not written"]
  tomb -->|"no"| l1["L1 row, live<br/>no status"]
  l1 --> recall["recall_memory<br/>/memory/recall"]
  l1 --> refine["Refinement model<br/>merge, rewrite, conflict"]
  refine --> pending["Action pending<br/>originals unchanged"]
  pending -->|"person applies<br/>in desktop UI"| l1
  l1 --> l2["L2 map-reduce<br/>saved published"]
  l2 --> draft["L3 profile<br/>saved draft"]
  draft -->|"person publishes"| pub["L3 published<br/>old one archived"]
  draft -->|"scheduler, on by<br/>default, same call"| pub
  pub --> inject["Injected every prompt<br/>and get_user_profile"]
```

## 3. Architecture

A Rust backend under `src-tauri/` and a React frontend under `frontend/`,
packaged by Tauri 2 for Windows, macOS and Linux. Everything memory-related
lives in one SQLite file, `telemetry.sqlite3`, in the app's data directory per
the README; the schema is at version 11
(`src-tauri/src/telemetry_store/schema.rs:538`). Embedding vectors live in a
separate cache database that the code calls disposable
(`src-tauri/src/memory_backend/local_semantic.rs:1-3`).

The running app owns four services: a loopback HTTP server on
`127.0.0.1:9420` for hooks, injection and the bridge plugin
(`src-tauri/src/agent_http.rs:23-24`); a standalone MCP server binary that
clients launch over stdio; the background schedulers started at setup
(`src-tauri/src/lib.rs:200-220`); and, when enabled, cloud sync. Extraction,
consolidation, refinement and domain routing need an OpenAI-compatible chat
model, local through Ollama or remote; semantic recall needs an embedding
endpoint and falls back to keyword search without one.

The optional sync server, `vault/`, is a 616-line Axum service over SQLite that
stores encrypted objects with compare-and-swap revisions behind a bearer token.
The other targets are WebDAV, S3 and Baidu Netdisk, each holding the whole vault
as one encrypted envelope file.

### Deployment and ergonomics

One installer per platform, no server to run, and no model needed to capture:
sessions queue in the ledger until a model is configured. Hook installation is
one click per client and writes `curl` commands into each client's
configuration (`src-tauri/src/memory_ingest/hooks.rs:55-62`). The store is
readable SQLite, and Settings offers export and import. The cost is the model
bill: one extraction call per session, a map call per 50 L1 records and a
reduce call for each L2 rebuild, one profile call for L3, and the refinement
model's calls when a person runs it.

## 4. Essential Implementation Paths

- **Capture.** `IngestStore::handle_hook` writes the payload to `agent_events`
  and buffers user and assistant messages by session
  (`src-tauri/src/memory_ingest.rs:214-260`); the idle flusher hands finished
  sessions to extraction workers (`:1538-1597`).
- **Extraction.** `l1_extraction_messages` (`src-tauri/src/memory_ingest.rs:512-518`)
  and `store_typed_l1_memories`, which derives each row id from the session key
  and the record's position and skips tombstoned and edited ids
  (`src-tauri/src/telemetry_store/memory_store.rs:6-108`).
- **Recall.** `recall_memory` → `memory_retrieval::recall_with_budget`: domain
  routing, keyword and semantic candidates, `select_candidates` against the
  ledger, RRF and MMR (`src-tauri/src/memory_retrieval.rs:84-120`).
- **Injection.** `load_shared_context_documents` reads published L2 and L3 and
  user-defined L3 entries (`src-tauri/src/memory_mcp.rs:1102-1131`); per-turn
  injection is skipped when the content fingerprint is unchanged.
- **Consolidation.** `consolidate_l2`, `draft_l3` and the scheduler
  `start_l2_l3_refresh_scheduler` (`src-tauri/src/memory_ingest/layers.rs:374-444`,
  `:449-560`, `:679-734`).
- **Correction.** `delete_local_l1_memory`, `update_local_l1_memory`
  (`src-tauri/src/telemetry_store/memory_store.rs:1104-1150`) and the
  refinement commands (`src-tauri/src/memory_refinement.rs:1151-1402`,
  `src-tauri/src/telemetry_store/refinement.rs`).
- **Sync.** `cloud_sync::run_sync`, `server_sync.rs` for the REST server and
  `envelope.rs` for the single-file targets; conflicts are resolved by
  `cloud_vault_resolve_conflict` (`src-tauri/src/cloud_sync.rs:597-727`).

## 5. Memory Data Model

```text
agent_events            event_key UNIQUE, source, session_id, project_path, event_type,
                        payload_json, conversation_text, conversation_state, l1_state
local_memory_items      id, source_event_key, ordinal, memory, memory_type, durability,
                        source, session_id, user_defined, origin_device, event_time,
                        created_at, updated_at, UNIQUE(source_event_key, ordinal)
local_memory_domains    memory_id, domain_id, weight 0..1, source auto|manual|backfill
memory_layer_documents  id, layer l2|l3, scope 'global', content,
                        state draft|published|archived|failed, window_start, window_end,
                        created_at, published_at
memory_layer_sources    document_id, source_layer l1|l2, source_id
l1_deletion_tombstones  memory_id, deleted_at
memory_refinement_*     runs (JSON payload), inputs, reviews, edits, provenance
cloud_sync_conflicts    object_key, base_content, local_content, remote_content, ...
```

(`src-tauri/src/telemetry_store/schema.rs:619-878`,
`src-tauri/src/telemetry_store/refinement.rs:13-36`.) `event_time` is the
source event's timestamp, not a validity time. `scope` on a layer document is
always written `'global'`
(`src-tauri/src/telemetry_store/memory_store.rs:767-770`). The provenance
from an L2 or L3 document to the L1 ids it used is a real join table, and
refinement carries it to the merged copy.

## 6. Retrieval Mechanics

`recall_memory` takes a query, a limit up to 12, optional domain ids and a
`domain_mode` of auto, manual or off (`src-tauri/src/memory_mcp.rs:932-939`).
In auto mode a decision model picks up to two domains, and the tool's own
description says low-confidence routing falls back to global recall. Keyword
candidates are SQL `LIKE` substrings, chosen so CJK text matches exactly
(`src-tauri/src/telemetry_store/memory_store.rs:1033-1060`). Semantic
candidates come from the embedding cache. `select_candidates` drops any
nomination whose id is not in the ledger or whose text no longer matches it,
applies the domain filter before truncation, and fuses with RRF (k 60) and MMR
(0.85) (`src-tauri/src/memory_retrieval.rs:15-26`).

A recall returns an `evidence_access.context_token`. `read_memory_evidence`
reads bounded source excerpts only for ids that recall just returned, for ten
minutes and 8,000 characters (`src-tauri/src/memory_mcp.rs:940-948`). The agent
reaches the conversation text behind a memory without a general transcript
read.

L2 and L3 are not retrieved; they are injected, within a 10,000-token budget
(`src-tauri/src/memory_mcp.rs:964`). A SessionStart hook gets the profile plus
the 30-day working memory once, each UserPromptSubmit gets the profile and the
user-defined profile entries when their fingerprint changed, and the MCP
server's initialisation instructions carry both (`:994-1001`, `:1139-1141`).

## 7. Write Mechanics

Capture never blocks the agent: a hook is a `curl` with a five-second timeout
that fails silently when the app is closed
(`src-tauri/src/memory_ingest/hooks.rs:55-62`, `:85`). Extraction runs after the
session goes idle, so an L1 record is retrievable some minutes after the
session ends, plus the model call. Semantic recall of it waits for the
background embedding build; keyword recall does not.

L2 and L3 rebuild the whole document. The scheduler wakes every 30 minutes,
ten minutes after start; it rebuilds L2 when new L1 evidence exists and seven
days have passed, and rebuilds and publishes L3 when L2 is newer and 30 days
have passed (`src-tauri/src/memory_ingest/layers.rs:574-586`, `:679-790`). One
atomic flag serialises manual and scheduled runs. Nothing rewrites L1 in the
background: refinement runs only when a person starts it.

## 8. Agent Integration

Six MCP tools, all reads: `recall_memory`, `read_memory_evidence`,
`list_memory_domains`, `get_user_profile`, `list_shared_skills` and
`read_shared_skill` (`src-tauri/src/memory_mcp.rs:930-962`, `:1332-1368`). An
agent cannot write, correct or delete a memory through them. It writes by
talking: its sessions are captured and extracted. The L3 profile carries a
fixed section telling every agent these tools exist, appended in code so a
regenerated profile keeps it (`src-tauri/src/memory_mcp.rs:966-975`).

The same reads are served over the loopback HTTP API for the DeepSeek Harness
bridge, whose plugin also falls back to a snapshot file of the last injected
context when the app is down (`src-tauri/src/dsh_injection.rs:16`, `:290-295`).

## 9. Reliability, Safety, and Trust

**The loopback API answers any origin and asks for nothing.** Every response
carries `Access-Control-Allow-Origin: *` (`src-tauri/src/agent_http.rs:107`),
and the routes read their body as JSON whatever its content type. The code
cites its contract as `POST、CORS *、仅本机、无鉴权`: POST, any origin,
loopback only, no authentication (`:383-384`). `GET /memory/context` returns the injected
context, `POST /memory/profile` the published L3, and `POST /memory/recall` a
recall (`:96-101`, `:386-418`). `POST /memory/hook` writes the body to the
ledger and, with a session id and a prompt, buffers it as a user message for
extraction (`src-tauri/src/memory_ingest.rs:214-252`). A web page open in the
user's browser can therefore send simple requests to all of these. Whether a
browser lets a public page reach a loopback port is the browser's decision, and
the app adds no defence of its own. Any local process can do the same.

[Sno Station](../sno-station/), a comparable multi-client sidecar, checks a
random token from a discovery file before any route. HiveDock's hooks are
`curl` commands with no header to carry one.

**The profile's human gate is a default-off property.** The README promises *"a
human-gated long-term Profile"* (`README.md:42`). `draft_l3`'s docstring says
*"Build, but never automatically publish"*
(`src-tauri/src/memory_ingest/layers.rs:446`), and `publish_memory_layer_document`
says publishing is the only operation that may replace the profile
(`src-tauri/src/telemetry_store/memory_store.rs:795-796`). The scheduler calls
`draft_l3` and then `publish_memory_layer_document` on the result
(`src-tauri/src/memory_ingest/layers.rs:785-788`), and `AutoRefreshConfig`
defaults to enabled (`:584`). The README's own scheduler section says it
auto-publishes (`README.md:154`). With the default settings, the model writes
the profile every agent receives on every prompt, at most once every 30 days.

**The deletion tombstone is keyed on a position.** An L1 row's id is the hash of
its session's event key and the record's ordinal in the extraction output
(`src-tauri/src/telemetry_store/memory_store.rs:70-71`). A native transcript
keeps one event key across revisions, and each revision deletes the session's
unedited rows and extracts again
(`src-tauri/src/telemetry_store.rs:327-333`, `:566-572`). The tombstone
check then skips whichever record lands at the deleted position, with the
comment *"A deleted item still consumes its stable source ordinal"*
(`src-tauri/src/telemetry_store/memory_store.rs:80-83`). If the model orders the
records differently, the deleted value returns at another position and an
unrelated record at the old one is dropped. Re-extraction of the same text is
not deterministic, so this depends only on the model's output. Edits are
protected by the same positional id.

**Deletion stops at L1.** Deleting a row tombstones it and purges conversation
text no other memory references, and leaves the published L2 and L3 that
summarised it in place until the next rebuild. Their `memory_layer_sources`
rows are not touched by either delete path (recorded search below).

**The vault key is one unsalted hash.** `vault_key` is `SHA-256(password)`, with
no salt or work factor (`src-tauri/src/cloud_sync/crypto.rs:9-16`). Every
remote object is AES-256-GCM under that key, so a copy of the vault on WebDAV,
S3 or Baidu Netdisk can be attacked offline at hash speed. The sync password is
also stored, encrypted with `derive_key`, which is `SHA-256` of a constant and
`COMPUTERNAME` or `HOSTNAME`, falling back to the constant `"agent-manager"`
(`src-tauri/src/cloud_sync.rs:432`, `src-tauri/src/llm.rs:10-21`). The README
says the keys are *"never stored"* (`README.md:192`). The derived key is not;
the password it comes from is, under a key anyone with the database and the
host name can compute. API keys use the same scheme.

**Cross-device conflicts wait for a person.** When a published L2 or L3, or a
user-defined L1 entry, changed both locally and remotely, sync records base,
local and remote text in `cloud_sync_conflicts` and marks the object
`conflict` (`src-tauri/src/cloud_sync/server_sync.rs:133-166`). A person picks
local, remote or a merged text in Settings
(`src-tauri/src/cloud_sync.rs:597-727`). The code's comment states the rule:
keep both and wait for the user, never let a device clock decide
(`src-tauri/src/cloud_sync/server_sync.rs:1341-1342`). Extracted L1 rows are not
in this path; per the README each device publishes its own as a read-only
mirror.

**What earns the marks.** `human_review` is earned on the refinement queue. A
model's proposal is stored pending; `refinement_apply`, a Tauri command with no
route from the MCP server or the loopback API, re-checks each original and, for
a conflict, refuses without a person-chosen source and confirmed text
(`src-tauri/src/telemetry_store/refinement.rs:723-800`). The L3 publish
command would qualify on its own and is not cited because of the scheduler.

**What is withheld, and why.** `trust_state` came closest. The layer documents'
`state` is CHECK-constrained to draft, published, archived and failed, and
every injection read goes through `active_memory_layer_document`, which selects
`published` only (`src-tauri/src/telemetry_store/schema.rs:816-830`,
`src-tauri/src/telemetry_store/memory_store.rs:701-713`). The shape is right
and the producer clears it: the default scheduler publishes each L3 draft in
the call that writes it (`src-tauri/src/memory_ingest/layers.rs:763-790`), L2
is written published with no draft, and `archived` marks a superseded version.
L1, the rows recall returns, carry no state.

`tombstone`: the record is keyed on a row id
derived from a position, not on the value. `scope_enforced`: domains filter the
read path, but they are model-assigned topics that the calling agent can switch
off with `domain_mode=off`, and auto routing falls back to global; nothing
separates projects or clients. `audit_log`: refinement runs record before and
after for each applied change, and `memory_refinement_forget` and
`refinement_clear` delete them
(`src-tauri/src/telemetry_store/refinement.rs:408`, `:433`); L2 edits overwrite
in place. `bitemporal`: `event_time` is when the conversation happened, and
nothing records when a fact holds.

## 10. Tests, Evals, and Benchmarks

The tree holds 821 Rust test functions, 529 in the memory, telemetry-store and
cloud-sync modules, and CI runs `cargo test` on `src-tauri` with a locked
lockfile (`.github/workflows/ci.yml`). The refinement suite has 55 cases, the
telemetry store 46, cloud sync 45. I ran none of them and installed, built and
ran nothing.

The ranking fixture is the most useful for a reader. Nine cases in
`memory_retrieval/fixtures.json` each name expected and, where it matters,
forbidden ids, and one test asserts recall 1.0 and a forbidden rate of zero for
each (`src-tauri/src/memory_retrieval/evaluation.rs:34-63`). The forbidden ids
include an out-of-domain duplicate, a vector nomination whose row was deleted,
and a memory that must not answer an unrelated query. The semantic nominations
are fixed inputs, which the file header says, so it pins fusion and filtering
rather than embedding quality. A benchmark runner with a dataset format,
`forbidden_ids` and a Markdown report exists in `memory_retrieval/benchmark/`.
Its committed `example.json` is a synthetic 40-question pilot whose own
description says it holds no measured results, and no result is committed.

No test exercises the scheduler's publish of an L3 draft, the positional
tombstone under reordered extraction output, or the loopback routes from a
foreign origin. No paper is cited in the README or the tree.

## 11. For Your Own Build

### Steal

- **Make the model's cleanup a proposal.** Store merge and rewrite output as
  pending actions with a signature of each original, mark them stale when an
  original changes, and let a person apply or skip them in batches, with undo.
- **Require the person to write the result of a conflict.** A conflict action
  that cannot be applied from the model's suggestion alone keeps the human
  decision from being one click on the model's text.
- **Gate source reads on the recall that returned the ids.** A short-lived token
  that admits excerpts only for memories the agent was just given bounds what a
  memory tool exposes of the transcripts behind it.
- **Keep L1 provenance on every summary.** `memory_layer_sources` makes each
  profile line traceable to the rows it came from, and survives a merge.

### Avoid

- **An unauthenticated loopback API with `Access-Control-Allow-Origin: *`.**
  Issue a random token at startup, write it where the hooks read it, and reject
  requests without it or with a browser `Origin`.
- **A human gate a default setting turns off.** If the scheduler must publish,
  say so where the gate is advertised, or make the scheduler produce drafts.
- **Row ids from position.** Key a deletion on the normalised value, or a
  tombstone on an ordinal will drop the wrong record when the model reorders
  its output.
- **A bare hash as a key-derivation function.** Use Argon2 or scrypt with a
  stored salt for anything synced to a third party.

### Fit

HiveDock suits one developer running several coding agents on one or a few
machines, who wants them to share preferences and recent decisions without
configuring each. It is a capture-everything design: what the agents discuss
becomes memory unless a person deletes it, and the profile updates itself.
Someone who wants memory a person approves before it acts should turn the
refresh scheduler off and treat L1 as unreviewed. Anyone running untrusted web
content on the same machine, or syncing the vault to a shared service, should
wait for the loopback API and the key derivation to change.

## 12. Open Questions

- Is the L3 auto-publish meant to stay on by default, given the docstrings on
  `draft_l3` and `publish_memory_layer_document`?
- Will the loopback API take a token, and does the DeepSeek Harness bridge
  contract allow one?
- Should a deletion tombstone also record the deleted text, so re-extraction at
  another position is caught?
- Will the four cited design documents be published?

## Appendix: File Index

- **Storage/schema:** `src-tauri/src/telemetry_store/schema.rs`,
  `src-tauri/src/telemetry_store/memory_store.rs`,
  `src-tauri/src/telemetry_store/l1_sync.rs`,
  `src-tauri/src/telemetry_store/refinement.rs`.
- **Write path:** `src-tauri/src/agent_http.rs`, `src-tauri/src/memory_ingest.rs`,
  `src-tauri/src/memory_ingest/hooks.rs`, `src-tauri/src/telemetry_store.rs`.
- **Consolidation:** `src-tauri/src/memory_ingest/layers.rs`,
  `src-tauri/src/memory_refinement.rs`.
- **Retrieval and context:** `src-tauri/src/memory_retrieval.rs`,
  `src-tauri/src/memory_domain.rs`, `src-tauri/src/memory_backend.rs`,
  `src-tauri/src/memory_evidence.rs`, `src-tauri/src/memory_mcp.rs`.
- **Sync:** `src-tauri/src/cloud_sync.rs`, `src-tauri/src/cloud_sync/`,
  `src-tauri/src/telemetry_store/cloud_sync_store.rs`, `vault/src/`.
- **Tests/evals:** `src-tauri/src/memory_retrieval/evaluation.rs`,
  `src-tauri/src/memory_retrieval/fixtures.json`,
  `src-tauri/src/telemetry_store/refinement_tests.rs`,
  `src-tauri/src/memory_domain.rs` (tests module).

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'memory_refinement_apply|memory_long_term_profile_publish|publish_memory_layer_document' -- src-tauri/src/memory_mcp.rs src-tauri/src/agent_http.rs src-tauri/src/dsh_mcp.rs src-tauri/src/dsh_bridge.rs src-tauri/src/memory_mcp_runtime.rs` — no match; control `git grep -c 'recall_memory' -- src-tauri/src/memory_mcp.rs` — 13.
- `git grep -n -E 'refinement_apply\(' -- src-tauri/src` — the Tauri command and its definition, plus tests; no scheduler or background caller.
- `git grep -n -i -E 'authorization|bearer' -- src-tauri/src/agent_http.rs` — only the `Access-Control-Allow-Headers` line; no check.
- `git grep -n 'memory_layer_sources' -- src-tauri/src` — writers in `memory_store.rs`, `refinement.rs` and `cloud_sync_store.rs`; none in `l1_sync.rs` or `delete_local_l1_memory`.
- `git grep -n -i -E 'argon|pbkdf|scrypt|hkdf|bcrypt' -- 'src-tauri/src/*.rs' 'vault/src/*.rs' src-tauri/Cargo.toml` — no match; control `git grep -c -E 'Sha256::new' -- src-tauri/src/cloud_sync/crypto.rs` — 2.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|valid_at|validity' -- src-tauri/src` — one comment about cache validity; control `git grep -c -i 'event_time' -- src-tauri/src/telemetry_store/schema.rs` — 1.
- `git grep -n -E 'CREATE TRIGGER' -- 'src-tauri/src/*.rs'` on `local_memory_items` — revision counters in `memory_queries.rs:19-31` and a test trigger; no event table.
- `git grep -n -i -E 'expire|ttl|retention|prune' -- 'src-tauri/src/telemetry_store/*.rs' 'src-tauri/src/memory_*.rs'` — leases and token expiry in the embedding cache, evidence reads and the MCP runtime; `prune_deleted_rows` and mirror pruning, which remove rows already tombstoned or deleted on their origin device; and the opt-in history archive, which moves old `PostToolUse` payloads and never touches `local_memory_items`. Nothing ages out an L1 row.
- `git log --format=%h -- docs` — empty: no `docs/` directory at any commit; `git grep -l -E 'docs/[0-9]+' -- src-tauri frontend vault` — seven files.

## History

**2026-12-08** — [`37b576b0278b5fc6d38bd81c3fb751d8c3c9ed83`](https://github.com/Zafer-Liu/hivedock/commit/37b576b0278b5fc6d38bd81c3fb751d8c3c9ed83) — first report, at the head of `main` (a sponsor-link commit after the v2.1.2 release, dated 8 December 2026). Two marks: `human_review` and `negative_eval`; `trust_state` withheld as a near-miss ([section 9](#9-reliability-safety-and-trust)). Screened before reading from a full clone: no auto-run surface; build-time execution in `src-tauri/build.rs`; every `package.json`, `package-lock.json`, `Cargo.toml` and `Cargo.lock` changed on 8 December 2026, inside the cooldown; floating ranges with lockfiles present. Read with `git grep` and `sed`; nothing installed, built or run.
