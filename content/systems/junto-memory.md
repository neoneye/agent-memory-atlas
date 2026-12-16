---
title: "Junto Memory"
eyebrow: "A shared MCP memory server for coding-agent fleets, with a reviewer-set verification state kept apart from lifecycle status"
description: "An MCP memory and coordination server for fleets of coding agents, with a reviewer-set verification state that drops rejected learnings from search and recall."
root: ../..
page_kind: system
source_name: "tlemmons/junto-memory"
source_url: https://github.com/tlemmons/junto-memory
archive_name: "tlemmons--junto-memory"
revision: 27add105b19f1c33cc4b1c0f39f342f9d42bd709
revision_url: https://github.com/tlemmons/junto-memory/commit/27add105b19f1c33cc4b1c0f39f342f9d42bd709
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; five file headers name a 'Personal Ownership Clause' the LICENSE does not contain"
size: "32,681 lines of Python in 79 modules under src/shared_memory, plus 6,831 in contrib; the memory core is tools/storage.py (698 lines), tools/query.py (966), tools/lifecycle.py (763), op_log.py (437) and the /recall route in __main__.py (1,008)"
activity: "515 commits from 11 March to 10 December 2026, all authored by Tom Lemmons; CHANGELOG at 1.47.0, dated 9 December 2026, while pyproject.toml says 1.0.0"
tests: "114 test modules, 1,045 test functions and 21,837 lines under tests/, run by a GitHub Actions workflow; most use fakes of Chroma and Mongo, and 14 modules needing a real Mongo skip there"
capabilities: "trust_state, scope_enforced, negative_eval"
capability_evidence:
  trust_state: "learnings and stored docs in Chroma | src/shared_memory/tools/lifecycle.py:335-430, src/shared_memory/tools/query.py:398-406, src/shared_memory/__main__.py:191-204 | memory_verify writes verification as verified, rejected or unreviewed with a reason required to reject and an event row in verification_events; memory_query drops rejected rows unless include_inactive, and /recall excludes them. Limits: the gate admits a user, admin or owner key or any session whose self-chosen claude_instance is 'librarian'; session-start learnings and memory_search_global do not read the field | tests/test_verification.py:176-188, :199-201"
  scope_enforced: "role- and tech-scoped learnings in the shared_scoped collection, and Mongo guidelines | src/shared_memory/tools/query.py:202-208, :337-340, src/shared_memory/tools/sessions.py:845-853, src/shared_memory/tools/search.py:59-66, src/shared_memory/tools/guidelines.py:57-104 | every scoped record carries scope_key and each read appends scope_key in the session's role:x and tech:y keys; guidelines are read by scope field for global, the session's project and its roles. Limits: the session declares its own roles and tech at memory_start_session, so the key is an audience filter the reader can widen; project memory is one Chroma collection per project, a partition whose caller-supplied project argument is checked only for scoped API keys | tests/test_agent_roles.py:251-263"
  negative_eval: "memory_query and /recall over Chroma rows, and tenant isolation by project | tests/test_verification.py:176-201, tests/test_project_scope.py:214-218, :251-254 | a populated fixture with an unreviewed, a rejected and a verified row asserts the result is exactly the verified and unreviewed ids; a scoped key's get_by_id on another project's doc returns found False while its own returns True, and global search omits proj_beta while returning proj_alpha | tests/test_verification.py:176"
stack_storage: "mongo, chroma"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A Chroma document: a learning, gotcha, handoff, architecture note, spec, interface contract, function reference or code snippet, with title, type, status, verification, tags, author instance and timestamps in metadata; plus Mongo guidelines and skills"
  storage: "ChromaDB, one collection per project plus shared_patterns, shared_context and shared_scoped; MongoDB for sessions, op_log, verification_events, guidelines, skills, facets, claims and coordination state; MiniLM ONNX embeddings computed client-side"
  retrieval: "memory_query embeds once, scans the project collection then up to two hits from each shared collection, keeps status active and drops verification rejected, adds up to two exact-identifier hits, sorts by relevance band then verified-first then recency; /recall serves header-only snippets per turn above a 0.6 floor"
  write: "memory_store and memory_record_learning, called by the agent over MCP, after envelope-leak repair and secret redaction; an advisory similar-prior lookup and optional LLM contradiction classifier, then a fire-and-forget facet extraction; an opt-in nightly transcript extractor writes as instance extractor"
  update_delete: "memory_change_status sets active, deprecated, superseded, archived and four other statuses in place with superseded_by and a reason; archive and restore by tag; memory_verify sets verified, rejected or unreviewed; no tool deletes a learning; expiry is a read-time check on expires_at"
  scoping: "Project memory is a collection per project; any session names the project unless its API key carries a project list, which a call wrapper then enforces; role and tech records carry scope_key filtered against roles the session declares itself; guidelines are filtered by a scope field"
  integration: "A FastMCP server over streamable HTTP or stdio with 67 tools, a /recall HTTP route for per-turn hooks, an /admin web UI, a librarian daemon that enriches function references through the Claude API, and contrib launchers, hooks and runners"
  background: "Fire-and-forget facet and claim extraction per learning when enabled; an opt-in nightly transcript extractor and librarian run from cron outside the server; peer sync by op-log pull and push"
  trust: "A verification field set by a user, admin or owner key or a session named librarian, never by a non-human author on its own doc; rejected leaves memory_query and /recall; verified leads its relevance band; unreviewed extractor rows rank last in band; draft skills wait for a confirm their owner may give"
  strengths: "Verification kept on a separate axis from lifecycle status and filtered on the two main read paths; secret redaction before any copy is derived; a write-time near-prior surfacing with an optional contradiction classifier; an insert-only op-log carrying full payloads; scan failures reported instead of read as misses"
  risks: "The verifier gate accepts a self-chosen name; session-start learnings and global search ignore verification and session-start ignores status; supersede and verify never reach the op-log, so peers replay neither; no tool deletes a learning; tests run against fakes that ignore Chroma where clauses"
---

## 1. Executive Summary

Junto Memory is an MCP server, MongoDB plus ChromaDB in Docker Compose, that
gives a fleet of coding agents a shared knowledge base. Around it sit messaging,
file locks, a backlog, specs, skills and local-model delegation. The memory is
learnings and documents an agent records through a tool, searched by vector
similarity and injected per turn by a `/recall` hook. The notable part is a
verification state on its own axis from lifecycle status. A user, admin or
owner key sets `verified`, `rejected` or `unreviewed`, and `rejected` leaves
both main read paths. The weak part is that the gate also admits any session
that names itself `librarian`. The session-start context and global search do
not read the field.

The write path is defensive. Every
free-text write is scanned for credentials before any hash, id or log row is
derived. A malformed tool call that serialised its own envelope into the body
is repaired and reported. A new learning is compared against near priors and,
when a local judge model is configured, classified as contradicting them, with
the response telling the author to supersede one. Nothing blocks or resolves:
both records stay until an agent acts.

**Licence.** MIT in `LICENSE`, agreeing with `pyproject.toml:10`. Five files,
`librarian.py:5` among them, say they are *"Licensed under MIT License with
Personal Ownership Clause - see LICENSE file"*, and the 21-line `LICENSE`
contains no such clause. A reader of those files is pointed at terms that are
not in the tree.

## 2. Mental Model

A memory is a Chroma document an agent chose to write. `memory_record_learning`
is the quick path for a gotcha or a decision; `memory_store` takes one of 16
`MEMORY_TYPES` from API specs to handoffs (`src/shared_memory/config.py:127-136`).
Nothing is extracted from conversation unless an operator opts in to the
nightly transcript extractor, which writes under the instance name `extractor`.
The store treats a memory as candidate knowledge with an author and an age, not
as ground truth: every query result carries `age`, `authored_by`, `status`,
`verification` and a staleness warning.

Two independent axes decide whether a memory is served.

**Lifecycle status** says whether it is current: `active`, `deprecated`,
`superseded`, `archived`, `conflicted`, `review_pending` or `expired`
(`src/shared_memory/config.py:139`). Any agent session with the `lifecycle`
permission moves it with `memory_change_status`, which records
`status_changed_by`, `superseded_by` and a reason on the row
(`src/shared_memory/tools/lifecycle.py:291-306`). `memory_query` and `/recall`
serve only `active` by default.

**Verification** says whether anyone checked it: `unreviewed` by default,
`verified` or `rejected` through `memory_verify`
(`src/shared_memory/tools/lifecycle.py:335-430`). `rejected` needs a reason,
writes a row to `verification_events`, and removes the memory from
`memory_query` and `/recall`. `verified` sorts first within a relevance band and
exempts a durable learning from shelf-life decay
(`src/shared_memory/decay.py:41-47`).

A memory dies by status change, by `expires_at` passing on a type with a
default expiry, or never. No tool deletes a learning. `memory_record_learning`
sets no `expires_at` at all, so a learning recorded that way is kept until
someone changes its status (`src/shared_memory/tools/storage.py:554-569`).

```mermaid
%% caption: A learning is served until a status change or a rejection removes it; the verifier gate accepts a reserved name any session can claim, and two read paths skip the field
flowchart TD
  agent["Agent over MCP"]
  agent --> lint["Envelope repair<br/>secret redaction"]
  lint --> write["memory_record_learning<br/>or memory_store"]
  write --> row["Chroma row<br/>status active<br/>verification unreviewed"]
  write --> oplog["op_log row<br/>store.created or<br/>learning.recorded"]
  write --> prior["Near priors at 0.6<br/>optional CONTRADICTS<br/>advisory only"]
  row --> cs["memory_change_status<br/>any agent session"]
  cs -->|"no op_log row"| status["deprecated, superseded,<br/>archived ..."]
  row --> gate{"memory_verify<br/>user, admin, owner key<br/>or name librarian"}
  gate --> ver["verified or rejected<br/>verification_events row"]
  ver --> mq["memory_query and /recall<br/>drop rejected<br/>and non-active"]
  status --> mq
  mq ~~~ ss
  ss["Session-start titles<br/>and search_global"]
  ver -->|"field not read"| ss
  status -->|"start ignores status"| ss
```

## 3. Architecture

Three containers from `docker-compose.yml`: `chromadb` (pinned
`chromadb/chroma:1.5.9` by digest), `mongodb` (`mongo:7.0`) and `mcp-server`,
a FastMCP application on port 8080 (`src/shared_memory/app.py`,
`src/shared_memory/__main__.py:518`). Chroma holds the memory documents, one
collection per project named `proj_<project>` plus `shared_patterns`,
`shared_context`, `shared_scoped` and `shared_work`
(`src/shared_memory/helpers.py:82-89`). Mongo holds everything else:
sessions, `op_log`, `verification_events`, `guidelines`, `skills`,
`learning_facets`, `learning_claims`, messages, locks, backlog metadata and
query telemetry. Embeddings are Chroma's default ONNX MiniLM, computed in the
server process once per request (`src/shared_memory/helpers.py:97-141`).

Optional parts are off by default and configured per project through
`query_config`: a chunked second embedding lane, a cross-encoder reranker
service, shelf-life decay, and the LLM claim gate and facets, which call an
OpenAI-compatible endpoint, by default a local Ollama
(`src/shared_memory/claim_gate.py:34-40`). The `librarian.py` daemon runs on the
host, not in Docker, and calls the Claude API to enrich registered function
references (`librarian.py:35-37`).

### Deployment and ergonomics

An operator stands up Mongo as a replica set, Chroma and the server. No API key
is needed to store anything; auth is off unless `MCP_AUTH_ENABLED` is set, and
even then a keyless local session falls back to the `agent` role unless
`REQUIRE_KEY` is set (`src/shared_memory/tools/sessions.py:351-428`). The README
says the install is meant to be run by an agent reading `AGENT_INSTALL.md`.
The store is not readable by hand: memories are Chroma rows behind an HTTP API,
and repairing one means a tool call or a Chroma client.

## 4. Essential Implementation Paths

- **Capture.** `memory_record_learning`
  (`src/shared_memory/tools/storage.py:430-698`): auth, the transcript-extract
  switch (`:488-505`), `recover_envelope_leak` and `redact_fields`
  (`:516-519`), collection choice by scope then project then
  `shared_patterns` (`:529-537`), the near-prior lookup before the add
  (`:546-552`), `collection.add`, then `emit_op_log_from_context` with op type
  `learning.recorded` (`:592-608`). `memory_store` (`:97-373`) adds a
  byte-normalised duplicate refusal and a 0.95 near-duplicate warning
  (`:211-226`, `src/shared_memory/helpers.py:184-230`).
- **Contradiction surfacing.** `_find_similar_learnings` returns active,
  unexpired learnings at similarity 0.6 or above
  (`src/shared_memory/tools/storage.py:377-427`).
  `claim_gate.classify_against_priors` extracts a claim per side and asks a
  judge model for CONTRADICTS, CONSISTENT or UNRELATED (`:657-683`,
  `src/shared_memory/claim_gate.py:300`). Its docstring calls the gate
  *"ADVISORY, NEVER BLOCKS"* (`src/shared_memory/claim_gate.py:29`).
- **Retrieval.** `memory_query` (`src/shared_memory/tools/query.py:58-569`) and
  `_recall_payload` (`src/shared_memory/__main__.py:247-515`).
- **Correction.** `memory_change_status` and `memory_verify`, both resolving
  the doc through `_locate_doc`, which tries the session's project and then the
  shared collections and refuses to reveal another project's doc to a scoped
  key (`src/shared_memory/tools/lifecycle.py:140-225`).
- **Session start.** `memory_start_session` returns guidelines, three learning
  titles from the project, two pattern titles, three role-scoped titles and
  matched skills (`src/shared_memory/tools/sessions.py:809-872`).
- **Sync.** `memory_sync_pull` and `memory_sync_push` replay `op_log` rows
  between servers through a per-op-type materialiser table
  (`src/shared_memory/tools/sync.py:1131-1152`).
- **Tests.** `tests/test_verification.py`, `tests/test_project_scope.py`,
  `tests/test_agent_roles.py`, `tests/test_op_log*.py`,
  `tests/test_write_time_gate.py`, `tests/test_redact.py`.

## 5. Memory Data Model

```text
Chroma proj_<p> | shared_patterns | shared_context | shared_scoped
  id: learning_<16 hex> | <16 hex> | interface_<name>
  document: "# title\n\ndetails"  or content
  metadata: title, type, status, verification, verified_by, verified_at,
            verification_reason, superseded_by, status_change_reason,
            status_changed_by, tags (JSON), files_related, session_id,
            claude_instance, project, created, updated, expires_at,
            content_hash, access_count, last_accessed, context_tokens,
            scope_key, origin_project, origin_agent, authoring_model
Mongo op_log
  _id, seq, ts, origin, intent_id, actor{agent, project, session_id},
  op_type, ref{collection, doc_id}, payload, schema_version
Mongo verification_events
  doc_id, collection, project, from, to, by, by_role, reason, at
```

`claude_instance` is stamped at creation and no update path rewrites it; it is
the `authored_by` every read returns. The only time fields are `created`,
`updated` and `expires_at`. A `valid-until:<event>` tag is turned into a
`valid_until` label on read and filters nothing
(`src/shared_memory/versioning.py:1-55`).

The scope model has three layers. A project's memory is its own collection.
A `role:<name>` or `tech:<name>` record goes to `shared_scoped` with
`scope_key` and its origin project and agent
(`src/shared_memory/tools/storage.py:39-75`). Guidelines in Mongo carry a
`scope` of `global`, a project name or `role:<name>`, and writing a global one
is refused because global rules are seeded from code.

## 6. Retrieval Mechanics

`memory_query` builds one Chroma `where`: `status = active` unless
`include_inactive`, `type in memory_types` when given, wrapped in `$and`
because Chroma refuses two top-level keys (`src/shared_memory/tools/query.py:156-169`).
It embeds the query once, scans the named project at a 0.3 similarity floor,
then at most two hits each from `shared_patterns` and `shared_context` at 0.4,
and `shared_scoped` when the session declared roles (`:211-397`). An
identifier-shaped token in the query adds up to two `$contains` hits kept below
the floor and flagged `match="exact"` (`src/shared_memory/lexical.py:1-15`).
Rejected rows are then dropped in Python (`:398-406`).

The sort is a relevance band first (above 0.7, above 0.5, the rest), then
verified before others and unreviewed extractor rows last, then rows past a
half-life last, then newest (`:466-485`). Verification never moves a row across
a band, and a test holds that (`tests/test_verification.py:191-195`). A scan
that raises is reported as `scan_errors`, and an empty result with errors says
it is not a miss (`:423-441`).

`/recall` is the per-turn path a client hook calls. It requires a project,
filters `status = active` and the type set for the requested scope, excludes
rejected rows, state specs, handoffs older than 14 days, other agents' session
digests and the caller's own docs from the last 48 hours, and returns headers
of about 120 characters, not bodies (`src/shared_memory/__main__.py:125-245`).
It searches the project and the two shared collections. It does not search
`shared_scoped`, so role-scoped learnings never arrive by `/recall`
(`:450-456`).

## 7. Write Mechanics

Writes are synchronous tool calls. The agent blocks on the Chroma add, the
embedding read-back for the op-log, the near-prior query and, when the claim
gate is enabled, one extraction and up to a capped number of judge calls to the
configured model. A write is retrievable by the next query. Facet extraction is
scheduled after the response and nothing waits on it
(`src/shared_memory/tools/storage.py:688-695`).

No background pass rewrites the store. The nightly jobs are outside the server:
the librarian enriches function references, and the transcript extractor reads
Claude Code transcripts and records learnings through the same tool, refused
server-side unless an operator enables `transcript_extract`
(`src/shared_memory/tools/storage.py:488-505`). Per turn, `/recall` returns at
most 15 header lines.

Updates are in place on Chroma metadata. Only `interface` documents with a
name are upserted; everything else is added with a fresh id that hashes the
current time (`src/shared_memory/helpers.py:171-174`), so re-recording a lesson
creates a second row and relies on the near-prior note to prompt a supersede.

## 8. Agent Integration

The agent holds 67 MCP tools, the memory ones being `memory_start_session`,
`memory_store`, `memory_record_learning`, `memory_query`, `memory_get_by_id`,
`memory_search_global`, `memory_change_status`, `memory_verify`, the tag
archive tools and the skill tools. A `/mcp/discussion` route serves a
13-tool subset to clients that pay for every schema
(`src/shared_memory/tool_profiles.py:26-40`). Memory is agent-controlled:
nothing is written unless a tool is called, and the start-session response and
guidelines tell the agent when to record and when to supersede.

Automatic injection is the `/recall` route, called by the hooks under
`contrib/hooks` on each user turn with header-only results. Every write and
read takes a `session_id` from `memory_start_session`; the session's
`claude_instance`, project, roles and tech are what the agent passed there.

## 9. Reliability, Safety, and Trust

**The verifier gate trusts a name.** `memory_verify` admits a session whose
role is `user`, `admin` or `owner`, which comes from a validated API key, or
whose `claude_instance` is `librarian` (`src/shared_memory/tools/lifecycle.py:376-382`).
`claude_instance` is an argument of `memory_start_session`, and the only name
refused at start is a retired one (`src/shared_memory/tools/sessions.py:526-539`).
So any agent that starts a session as `librarian` can reject another agent's
learning out of search, or verify its own doc written under a different name.
The self-verify guard compares that same name (`lifecycle.py:392`). On a
keyless server every session is `agent` (`sessions.py:355`), so the librarian
name is the only path to a verdict at all.

**Two read paths skip the verification field.** Session start queries three
project learnings with a type filter and no status or verification filter, and
two shared patterns with no filter (`src/shared_memory/tools/sessions.py:813-834`).
A superseded, archived or rejected learning's title therefore reaches the
session's opening context. `memory_search_global` filters `status = active` and
not verification (`src/shared_memory/tools/search.py:47`). The role-scoped
block at session start does filter status (`sessions.py:852`).

**The status docstrings and the filter disagree.** `memory_change_status`
documents deprecated as *"still searchable with warning"* and tells the caller
non-archived docs *"will show warnings when retrieved"*
(`src/shared_memory/tools/lifecycle.py:260`, `:330`). The default `memory_query`
filter is `status = active` (`src/shared_memory/tools/query.py:158-159`), so
deprecated and superseded rows are excluded unless `include_inactive` is passed.

**Corrections do not replicate.** `memory_change_status` and `memory_verify`
write Chroma and Mongo and emit no op-log row; the lifecycle module emits only
`store.tagged` from the tag tools (`src/shared_memory/tools/lifecycle.py:521`,
`:639`, `:739`). The sync materialiser registers `_apply_learning_superseded`
(`src/shared_memory/tools/sync.py:1143`) for an op type nothing emits. A peer
pulling from a server keeps a superseded or rejected learning `active` and
unreviewed.

**`audit_log` is withheld on the same gap.** `op_log` is insert-only and has
live writers on create, record-learning and the tag tools, and verification
writes its own `verification_events` row (`src/shared_memory/tools/lifecycle.py:413`).
Supersede, deprecate and archive go through `memory_change_status` and write
to neither. The record that would answer why a learning is no longer served
does not hold the change that stopped serving it.

**Tenant isolation exists for scoped keys only.** With auth on and a key
carrying a project list, a wrapper refuses any `project` or `projects`
argument outside it on every tool except four named exemptions
(`src/shared_memory/project_scope.py:35-84`), and doc-id tools check the
collection. Without auth, or with an unscoped key, any session reads any
project by naming it.

**Provenance and poisoning.** Each row keeps its author instance and session,
and the op-log keeps the full payload. Secret redaction runs before dedup, id
and op-log so no copy of a credential is derived (`src/shared_memory/redact.py:1-23`).
Nothing screens a learning for injected instructions. The `scope_warnings`
text promises *"The librarian reviews scoped records nightly"*
(`src/shared_memory/tools/storage.py:91`); the tree holds a read-only listing
script for that pass (`scripts/scoped_review.py:1-13`) and not the prompt or
job that acts on it.

**Deletion.** No tool deletes a learning, so "forget" is a status change and
the text stays in Chroma and in every op-log payload. The op-log has no TTL;
the separate security `audit_log` keeps 90 days (`src/shared_memory/clients.py:364`).

## 10. Tests, Evals, and Benchmarks

The suite runs in CI (`.github/workflows/ci.yml`), and many modules name
the backlog item they guard. I ran none of it. Most tests replace Chroma and
Mongo with in-file fakes, and the query fakes in the two files cited here
ignore the `where` argument (`tests/test_verification.py:137-146`,
`tests/test_project_scope.py:125-128`). So the Python-side filters are
exercised, the verification drop among them, and the Chroma `where` filters,
status among them, are asserted by shape at most.

Fourteen modules use a real Mongo and skip themselves unless
`JUNTO_TEST_MONGO_URL` is set (`tests/test_apron_settings.py:26`), and the CI
workflow sets no such variable and starts no database. A green CI run has
therefore asserted nothing in those modules. `tests/test_lexical.py:39-41`
runs an in-process Chroma, so the lexical lane's `$contains` filter is
evaluated by Chroma itself.

Three cases carry `negative_eval`. `test_query_drops_rejected_and_tags_every_row`
gives `memory_query` an unreviewed, a rejected and a verified row and asserts
the result is exactly `["c", "a"]` (`tests/test_verification.py:176-181`), so
an empty result fails it. `test_get_by_id_other_project_reads_not_found`
asserts a scoped key gets `found: False` for another project's doc and `True`
for its own (`tests/test_project_scope.py:214-218`), and
`test_search_global_scoped` asserts `proj_beta` is absent while `proj_alpha` is
present (`:251-254`). One test comment is stale: *"Keyless deployments resolve
every session to owner"* (`tests/test_verification.py:108`) while the code
resolves them to `agent`.

No benchmark result, paper or retrieval eval is committed. `memory_query` logs
query events for a *"maintainer retrieval-eval harness, not shipped"*
(`src/shared_memory/tools/query.py:497`). A facets ablation is quoted in a
comment, F1 0.770 against 0.732 (`src/shared_memory/__main__.py:224-228`), with
no artifact in the tree. Tests I would want: a session-start case with a
rejected and a superseded learning in the project; a sync case that supersedes
on the source and asserts the peer stops serving it; and a verify call from a
session named `librarian` with an agent key, asserting refusal.

## 11. For Your Own Build

### Steal

- **Keep "is it current" and "did anyone check it" on separate fields.** A
  supersede and a rejection mean different things and need different actors.
- **Require a reason to reject, and write the transition to its own
  append-only table** with from, to, actor, role and time.
- **Redact credentials before deriving anything from the text**: hash, id,
  embedding, log payload. Report the count back so the writer learns.
- **Report a failed scan as a failure.** An empty result that might be an
  outage should say so in the payload.
- **Surface near priors at write time with the IDs and ask for a disposition**,
  even when only a similarity threshold is available.

### Avoid

- **A role check that accepts a reserved name.** Bind a privileged identity to
  a credential, not to a string the caller supplies at session start.
- **A read filter that lives in each read path.** Put status and verification
  in one predicate and call it from the context builder too.
- **An op-log that replicates creates but not corrections.** A peer then
  serves exactly what the source retired.

### Fit

This suits one operator running several coding agents on a LAN who wants a
shared notebook with authorship, age and a person able to strike entries out.
It assumes Docker, Mongo as a replica set and Chroma, and a maintainer willing
to track a fast-moving tool surface. A team that needs agents kept apart by
credential should run it with auth, scoped keys and `REQUIRE_KEY`, and should
not rely on verification until the librarian name is bound to a key. A
single agent wanting a small memory pays for three services and 67 tools to
use five of them.

## 12. Open Questions

- Is the nightly librarian that "reviews scoped records" a Claude session
  driven by an uncommitted prompt, and does it call `memory_verify` under the
  name `librarian`?
- Is `learning.superseded` meant to be emitted by `memory_change_status`, and
  should verification join the op-log catalogue?
- Should session start apply the same status and verification predicate as
  `memory_query`?
- Where is the §4.7 reconciliation pass the op-log docstrings rely on?

## Appendix: File Index

- **Storage and schema:** `src/shared_memory/config.py`,
  `src/shared_memory/helpers.py`, `src/shared_memory/clients.py`,
  `src/shared_memory/op_log.py`, `src/shared_memory/versioning.py`.
- **Write path:** `src/shared_memory/tools/storage.py`,
  `src/shared_memory/write_lint.py`, `src/shared_memory/redact.py`,
  `src/shared_memory/claim_gate.py`, `src/shared_memory/facets.py`.
- **Retrieval:** `src/shared_memory/tools/query.py`,
  `src/shared_memory/tools/search.py`, `src/shared_memory/lexical.py`,
  `src/shared_memory/decay.py`, `src/shared_memory/__main__.py` (`/recall`).
- **Correction and trust:** `src/shared_memory/tools/lifecycle.py`,
  `src/shared_memory/auth.py`, `src/shared_memory/project_scope.py`,
  `src/shared_memory/roles.py`, `src/shared_memory/tools/skills.py`,
  `src/shared_memory/tools/guidelines.py`.
- **Context assembly:** `src/shared_memory/tools/sessions.py`.
- **Sync:** `src/shared_memory/tools/sync.py` (read in part).
- **Tests:** `tests/test_verification.py`, `tests/test_project_scope.py`,
  `tests/test_agent_roles.py`, `tests/test_op_log.py`.
- **Not read:** messaging, push control, delegation, idle park, backlog,
  locking, scheduler, rename and project-admin modules, `contrib/orchestrator`,
  `contrib/runner`, `contrib/ui`, and most of `docs/`. These are coordination,
  not memory.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git grep -n -E 'op_type="learning\.superseded"' -- .` — no match; control `git grep -n -E 'op_type="store\.created"' -- . ':!tests'` — one, `src/shared_memory/tools/storage.py:307`.
- `git grep -n -E 'emit_op_log' -- src/shared_memory/tools/lifecycle.py` — the import and three calls at `:521`, `:639`, `:739`, all `store.tagged`; none in `memory_change_status` or `memory_verify`.
- `git grep -n -i -E 'def [a-z_]*reconcil' -- .` — no match; control `git grep -n -i -E 'reconcil' -- src/shared_memory/app.py` — one comment.
- `git grep -n -E 'op_log\.(delete|update|remove|drop)|\[OPLOG_COLLECTION\]\.(delete|update|remove|drop)' -- .` — no match; control `git grep -n -E '\[OPLOG_COLLECTION\]\.insert_one' -- .` — three.
- `git grep -n -E 'verification' -- src/shared_memory/tools/sessions.py src/shared_memory/tools/search.py` — no match; control on `src/shared_memory/tools/query.py` — 14 lines.
- `git grep -n -E 'memory_verify' -- librarian.py contrib scripts` — no match; control `git grep -n -E 'memory_enrich_function' -- librarian.py` — matches at `:535`.
- `git grep -n -i -E 'valid_from|valid_at|invalid_at|event_time|occurred_at' -- src` — no match; control `git grep -n -E 'valid_until' -- src` — eight lines, all in `versioning.py` and a docstring.
- `git grep -n -i -E 'scoped' -- librarian.py` — no match; control `git grep -n -i -E 'shared_scoped' -- scripts` — `scripts/scoped_review.py`.
- `git grep -n -E '\.delete\(' -- src librarian.py contrib scripts` — backlog, rename, chunk index and sync move only; no learning delete tool.
- `git grep -n -i -E 'arxiv|bibtex|doi\.org|CITATION' -- README.md docs` — no match; control `git grep -n -i -E 'eval' -- docs` — matches.
- `git grep -l 'JUNTO_TEST_MONGO_URL' -- tests | wc -l` — 14; `grep -n -E 'JUNTO_TEST|services:|mongo' .github/workflows/ci.yml` — no match; control `grep -n -E 'pytest' .github/workflows/ci.yml` — matches.

## History

**2026-12-15** — [`27add105b19f1c33cc4b1c0f39f342f9d42bd709`](https://github.com/tlemmons/junto-memory/commit/27add105b19f1c33cc4b1c0f39f342f9d42bd709) — first report, at the merge of pull request 61, dated 10 December 2026. Three marks: `trust_state`, `scope_enforced` and `negative_eval`; `human_review` and `audit_log` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, no build-time execution, nothing inside the cooldown, and `requirements.txt` unpinned beside `uv.lock`. Read with `git grep` and `sed`; nothing installed, built or run.
