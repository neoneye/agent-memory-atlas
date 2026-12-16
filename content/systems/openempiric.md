---
title: "OpenEmpiric"
eyebrow: "A coding-agent event ledger whose concepts are promoted by counting and whose skill proposals remember a rejection"
description: "A local-first Python MCP server and CLI that records coding-session events to a JSONL ledger and promotes them into concepts and skills by counted evidence."
root: ../..
page_kind: system
source_name: "xpajonx/openempiric"
source_url: https://github.com/xpajonx/openempiric
archive_name: "xpajonx--openempiric"
revision: f204a75c5ed81b6d221d41a94f2ee6c35bd7b108
revision_url: https://github.com/xpajonx/openempiric/commit/f204a75c5ed81b6d221d41a94f2ee6c35bd7b108
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, no rider; neither pyproject.toml declares a licence and the package directory holds no copy"
size: "38,552 lines of Python in 119 modules under packages/oem-knowledge/src, plus a 695-line TypeScript OpenCode plugin; the memory core is services/state.py (1,751 lines), services/materialization.py (838), services/search.py (1,451), services/reflection.py (1,738), services/skill_promotion.py (405) and engine.py (3,005)"
activity: "334 commits from 2 June to 15 September 2026, 254 by xpajonx and 60 by openhands; oem-knowledge version 1.1.0"
tests: "126 test files under packages/oem-knowledge/tests, 39,381 lines and 1,534 functions named test*; a session-wide fixture replaces fastembed with a hashing mock; CI runs pytest on every push"
capabilities: "tombstone, trust_state, audit_log, negative_eval"
capability_evidence:
  tombstone: "skill-candidate generator, not the fact ledger | packages/oem-knowledge/src/oem_knowledge/services/skill_promotion.py:100-121, :214-222, :339-341, services/skills.py:469-574, cli/commands/skills.py:69-72 | a rejection appends a SkillPromotionEvent with new_status rejected to .oem/skill_promotions.jsonl and keeps the candidate file; oem skills suggest collects every rejected slug from that log and a normalised trigger-plus-behaviour fingerprint from each rejected candidate, and refuses to propose a candidate matching either, on the strict and the relaxed path. Limits: the rejected candidate stays in the search index, since index_all reads skill_candidates/ and nothing reads its status; a deprecated concept has no equivalent | packages/oem-knowledge/tests/test_skills.py:811-878, which the duplicate check at skill_promotion.py:273 would also pass"
  trust_state: "concept registry | packages/oem-knowledge/src/oem_knowledge/models.py:17-19, services/state.py:833-941, services/materialization.py:507-519, runtime/context.py:50, engine.py:2535-2563 | each concept carries status candidate, emerging, validated, canonical or needs_review in concept_registry.json, moved by evaluate_concept_status at every session_end and by the dream pass; only validated, canonical and needs_review get a wiki file, the search index reads only wiki files, and the session-start context lists only validated and canonical concepts. Limits: promotion is a count (two evidence-bearing events validate), needs_review stays searchable at half weight, a deprecation deletes the concept rather than holding it, and raw decision and failure events reach the session-start context with no status check | none"
  audit_log: "concept wiki, dream pass and skill candidates | packages/oem-knowledge/src/oem_knowledge/services/materialization.py:107-154, :177-194, services/evolution.py:109-124, engine.py:2513-2595, services/skills.py:546-574 | every concept-file write through _safe_write_concept_file appends the old-to-new unified diff and the full new content to wiki/.history.jsonl; the dream pass appends each decay, promotion, archive and merge to state/dream_log.jsonl; every skill-candidate status change appends previous and new status to skill_promotions.jsonl. Limits: a deprecation's unlink and a merge's deletion reach only the Markdown wiki/log.md, rebuild_registry unlinks every concept file unlogged, and consolidate writes merged files with write_text around the revision log | packages/oem-knowledge/tests/test_skills.py:213-237"
  negative_eval: "search scope filter and session-start context | packages/oem-knowledge/tests/test_search_filters.py:19-51, tests/integration/test_release_isolation.py:22-95 | a store seeded with one project-scope and one user-scope chunk is searched with scope project and must return exactly the project id; three projects each seeded with a canonical secret concept must each see their own in active_concepts and not the other two | none"
stack_storage: "files, sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A knowledge event (decision, failure, observation, validation, deprecation and others) with summary, evidence and a 1 to 5 confidence, grouped into concepts that carry a status and a Markdown wiki page; skill candidates with trigger and behaviour; user-scope events in a separate ledger"
  storage: "Per project .oem/: events.jsonl, concept_registry.json, wiki/concept_N.md, sessions/*.md reports, skill_candidates/ and skills/, and .local_vector_db/vectors.db, a SQLite table holding chunk text, metadata and embeddings as JSON; user events in ~/.config/openempiric/users/{sha256 of identity}/events.jsonl"
  retrieval: "knowledge_search scores every chunk in Python: 0.45 cosine, 0.30 BM25, 0.15 recency, 0.10 importance in hybrid mode, 0.75 BM25 otherwise, then multiplies by concept status and confidence; optional scope, memory_type and since or until filters. Session start injects validated and canonical concepts, the last five decisions and failures, and up to 10 task-matched results under 6,000 characters"
  write: "Session end appends structured, marker or regex-extracted events and writes a session report; materialize_concepts folds the report into concepts; knowledge_add_memory appends up to 20 concept-less events per session bucket; the API-key branch named LLM extraction runs the same regex extractor"
  update_delete: "Events are never deleted; oem review rewrites events.jsonl to assign a concept. A deprecation event unlinks the concept file and deletes its registry entry, and the next mention recreates it. Dream decays confidence, promotes, archives to needs_review and merges"
  scoping: "One .oem directory per project, a separate per-identity user ledger, and a scope field of project, user or session on each event; knowledge_search filters on scope only when the caller passes it, and the shared project index holds every owner's user chunks with no owner predicate on the search path"
  integration: "FastMCP server with 34 tools, an oem CLI and oem run wrapper that writes a context file for the agent, an OpenCode TypeScript plugin and adapters for Codex app, Grok and Antigravity"
  background: "Indexing runs isolated with a 10-second budget at session end; the dream cycle (knowledge_dream or auto-dream) decays, promotes, archives and merges concepts; a crash-recovery intent log rolls back partial appends"
  trust: "Concept status is a ladder of evidence counts, session counts and outcome-correlated fitness, filtered at session start and in wiki materialisation; skill candidates wait in proposed, but the approve verb is on the agent's MCP surface"
  strengths: "A rejected skill proposal is refused again by slug and by content fingerprint; every concept-file write leaves a diff in an append-only history; status decides which concepts reach the session-start context; owner-hashed user ledgers refuse foreign user_ids on write and import"
  risks: "A deprecated concept is deleted and returns at the next mention; validation is two mentions; recent decisions reach the context with no status check; the agent can approve its own skill candidates and rejected ones stay searchable; inline memories carry no concept and are never indexed for search; the extractor named LLM is regex"
---

## 1. Executive Summary

OpenEmpiric (OEM) is a local-first Python MCP server and CLI that keeps
long-term memory for coding agents in a project's `.oem/` directory. Events
are appended to `events.jsonl` at session end, folded into concepts whose
status climbs from `candidate` to `canonical` by counting evidence, and served
through a BM25 or hybrid index and a session-start context file. The notable
parts are a skill-proposal generator that remembers a rejection by slug and by
content, and an append-only diff log behind every concept page. The weak part
is the fact side of the same ledger. A deprecated concept is deleted rather
than held, and the next event naming it rebuilds it.

Three gaps sit between the README and the code. The README says every
`session_end` rebuilds the registry from scratch through `rebuild_registry()`.
At the pin `session_end` calls `materialize_concepts`, an incremental fold
(`engine.py:2053`), and `rebuild_registry`'s only callers are CLI commands
(`cli/commands/knowledge.py:271`, `:361`, `:391`). The extraction path named
"dense LLM" runs a regex extractor when an API key is present
(`services/reflection.py:207-239`, `:1262`); no model client is imported
anywhere in the tree. And the skill approval surfaced as a `[User]` CLI command
(`cli/parser.py:581`) is also an MCP tool the agent holds
(`tools/skills.py:136-183`).

**Licence.** MIT in a 21-line `LICENSE` at the repository root, with no rider.
Neither `pyproject.toml` declares a licence, and `packages/oem-knowledge/`,
the directory that builds the wheel, holds no copy of the file. A package
built from it ships without the grant in its metadata.

## 2. Mental Model

A memory is a **knowledge event**: an append-only JSON line with a type
(`decision`, `failure`, `observation`, `validation`, `deprecation` and
others), a summary, evidence text, a 1 to 5 confidence and a scope
(`models.py:37-69`). Events arrive at session end, either as structured
dicts the agent passes, as `Decision:` and `Observation:` markers in the
transcript, or as lines a regex recognises as "Fixed", "Added" or
"Removed" (`services/reflection.py:620-644`). The inline tool
`knowledge_add_memory` writes events between session ends.

A belief is a **concept**. Each event with exactly one concept candidate is
folded into the concept whose name or alias matches it, by exact match and then
by a `difflib` ratio of 0.85 (`services/state.py:779-831`). The concept's
status then moves on a ladder in `evaluate_concept_status`
(`services/state.py:833-941`):

```text
candidate ──1 session, 1 evidence──▶ emerging ──evidence_count ≥ 2──▶ validated
validated ──5 sessions, confidence ≥ 4──▶ canonical
any ──fitness < 0.60 over ≥ 3 failed sessions (5 if well-evidenced)──▶ needs_review
needs_review ──fitness ≥ 0.80, 2 successes, 2 evidence──▶ validated
any ──a deprecation event──▶ deprecated ──materialize──▶ file unlinked, registry entry deleted
```

Status decides presence. Only `validated`, `canonical` and `needs_review`
concepts get a wiki page (`services/materialization.py:519`), and the search
index reads wiki pages, not the registry. Only `validated` and `canonical`
concepts are listed in the session-start context (`runtime/context.py:50`).
A `candidate` is on record and not acted on, which is the shape the
`trust_state` mark asks for. The ladder is arithmetic, though: a second
evidence-bearing event about the same name validates it.

A concept stops being believed in one way, and it is not a state. A
`deprecation` event sends it to `deprecated`, and `materialize_concepts` then
unlinks the page and deletes the registry entry (`:630-641`). The events stay
in the ledger, and nothing records that the name was retired. The next event
naming it goes through `_resolve_concept`, finds no match and allocates a fresh
`candidate`.

A **skill candidate** is the third unit: a trigger and a recommended behaviour
proposed by `oem skills suggest` from a concept's events and session outcomes
(`services/skill_promotion.py:82-405`). It waits in `proposed` until approved,
rejected or deferred. A rejection is remembered by slug and by content, which
is the one place the system refuses to re-derive what was turned down.

```mermaid
%% caption: Events fold into concepts by counting; status decides which concepts reach the index and the session-start context, a deprecation deletes rather than holds, and only a rejected skill proposal is remembered against re-proposal
flowchart TD
  sess["Session end:<br/>structured events,<br/>markers, regex lines"]
  inline["knowledge_add_memory<br/>no concept, 20 per bucket"]
  sess --> ledger["events.jsonl<br/>append-only"]
  inline --> ledger
  sess --> report["sessions/date.md<br/>knowledge_events block"]
  report --> mat["materialize_concepts<br/>one concept per event"]
  mat --> ladder{"evaluate_concept_status<br/>counts and fitness"}
  ladder -->|"every status"| reg["concept_registry.json"]
  ladder -->|"validated, canonical,<br/>needs_review"| wiki["wiki/concept_N.md<br/>diff to .history.jsonl"]
  ladder -->|"deprecation"| del["page unlinked,<br/>entry deleted"]
  del -.->|"next mention:<br/>new candidate"| ladder
  wiki --> idx["vectors.db<br/>BM25 and cosine"]
  reg -->|"validated, canonical"| ctx["Session-start context"]
  ledger -->|"last 5 decisions,<br/>5 failures, no status"| ctx
  idx -->|"task-matched, 6,000 chars"| ctx
  ctx ~~~ sug
  sug["oem skills suggest"] --> cand["skill_candidates/<br/>proposed"]
  cand --> idx
  cand -->|"reject"| rej["skill_promotions.jsonl<br/>slug; file fingerprint"]
  rej -->|"refused before<br/>next proposal"| sug
```

## 3. Architecture

One Python package, `oem-knowledge`, provides the `oem` CLI, an MCP server
(`server.py:18-32`) and the `KnowledgeEngine` the two share. The README
describes three layers, storage, computation and API. The storage and
computation classes are thin wrappers that delegate to the service objects
(`storage/event_store.py`, `computation/snapshot.py`), and the services and
`engine.py` hold the logic.

Everything for a project lives under its `.oem/`: `events.jsonl`,
`concept_registry.json`, `wiki/` with `index.md`, `log.md` and
`.history.jsonl`, `sessions/` reports, `skill_candidates/`, `skills/`,
`skill_promotions.jsonl`, `state/` (metrics, outcomes, `dream_log.jsonl`) and
`.local_vector_db/vectors.db` (`project_layout.py`). Three SQLite databases
exist: the chunk store (`vector_store.py:39-55`), a source-code corpus
(`services/source_corpus.py:594`) and an instruction ledger
(`instructions/ledger.py:13`). Writes take `FileLock`s, and a commit pipeline
records an intent with byte offsets and checksums so a crashed append can be
rolled back (`runtime/commit_pipeline.py`).

User-scope events live outside the project, in
`~/.config/openempiric/users/{sha256 of identity}/events.jsonl`
(`services/state.py:263-271`). The identity is `OEM_USER_ID`, then a request
identity, then `git config user.email` (`:188-244`).

### Deployment and ergonomics

Nothing has to run but the process. Storing needs no key and no model. Hybrid
retrieval needs the optional `fastembed` extra and a downloaded embedding
model; without it, `auto` mode resolves to BM25 (`services/search.py:154-164`).
Install is `uv tool install` from the Git URL. The store is JSONL, JSON and
Markdown, readable and editable by hand. `SecureFileSystem.write_text` refuses
a rewrite that would shrink a file by more than half unless told otherwise
(`fs.py:226-243`), which makes a careless hand repair fail loudly. The
`oem run <agent>` wrapper starts the agent as a subprocess, compiles the
context first and passes its path in `OEM_RUNTIME_CONTEXT_PATH`
(`runtime/runner.py:619`, `:802`).

## 4. Essential Implementation Paths

- **Capture at session end.** `KnowledgeEngine.session_end`
  (`engine.py:1322-1377`) takes the commit lock and calls
  `ReflectionService.extract_session_events`, which normalises events
  (`services/reflection.py:241-385`), drops noise
  (`services/state.py:41-121`), deduplicates and writes a session report with a
  JSON `knowledge_events` block (`services/reflection.py:1640-1659`). The
  engine appends project events to `events.jsonl` and user events to the user
  ledger (`engine.py:1894-1933`).
- **Inline capture.** `knowledge_add_memory` (`tools/lifecycle.py:241-300`)
  calls `add_inline_memory` (`services/reflection.py:387-618`): type and scope
  validation, a command-log filter, at least 20 characters of evidence when
  confidence is 3 or more, a durable quota of 20 per project-session-scope
  bucket (`:586-596`), then an append. The event is written with
  `concept_candidates: []` (`:524`).
- **Consolidation.** `materialize_concepts`
  (`services/materialization.py:217-698`) reads every session report whose
  name is not in any concept's `sessions` list (`:288-301`), skips non-project
  scope and OEM-generated sources, resolves one concept per event, runs the
  status ladder, and writes, deletes or leaves the page
  (`:519-641`).
- **Retrieval.** `SearchService.search` (`services/search.py:1108-1255`)
  collects candidates over every chunk, ranks them, and applies the optional
  scope, type and time filters. `index_all` indexes `wiki/`, `skills/`,
  `skill_candidates/` and top-level Markdown (`:313-330`).
- **Context assembly.** `_compile_oem_context` (`runtime/context.py:12-153`)
  lists active concepts, recent decisions and failures, open goals from the
  handoff, and task-relevant search results.
- **Correction.** `knowledge_merge_concepts` (`tools/concepts.py:116-156`,
  `services/state.py:1243-1296`), a `deprecation` event, the dream pass
  (`engine.py:2415-2630`), and `oem review` for unassigned events
  (`cli/commands/review.py`).
- **Skills.** `oem skills suggest` (`cli/commands/skills.py:69-72`) runs
  `evaluate_skill_candidates`; status changes go through
  `update_skill_candidate_status` (`services/skills.py:469-558`), reached from
  both the CLI and five MCP tools (`tools/skills.py`).

## 5. Memory Data Model

```text
KnowledgeEvent  event_id, timestamp, project, session_id, event_type,
                concept_candidates[], summary, evidence, confidence 1-5,
                source, source_type, ingestion_eligible, scope, user_id,
                project_id, created_by, tokens, cost, duration_s
ConceptData     concept_id, canonical_name, aliases[], status, confidence,
                evidence_count, sessions[], source_event_ids[], skills[],
                scope, created_by, last_accessed_at, access_count,
                promotion_history[] (added by the ladder)
SkillCandidate  slug, title, status proposed|approved|rejected|deferred|superseded,
                trigger, recommended_behavior, evidence[], source_event_ids[]
SkillPromotionEvent  timestamp, candidate_id, slug, event_type,
                previous_status, new_status, notes
```

(`models.py:13-69`, `:167-195`.) Time is one `timestamp` per event, the
record time. The `since` and `until` filters compare it, so there is no
validity interval. `promotion_history` records each status move with its
reason (`services/state.py:928-937`), but it lives inside the registry entry
and goes when a deprecation deletes the entry.

The scope field takes `project`, `user` or `session`. Project and session
events share `events.jsonl`. User events are normalised by `UserStore`, which
stamps `user_id` with the owner hash, strips raw identity fields and refuses an
event carrying another owner's id (`storage/user_store.py:66-81`). That check
also makes an import of another person's export fail whole
(`engine.py:383-392`).

## 6. Retrieval Mechanics

Every query reads every chunk. `_collect_raw_candidates` loads all chunks,
computes BM25 over all of them, and, in hybrid mode, cosine against each stored
embedding (`services/search.py:923-1020`). The score is `0.45 dense + 0.30
sparse + 0.15 recency + 0.10 importance`, or `0.75 sparse + 0.15 + 0.10` in
BM25 mode (`:989-994`, `:1010`). `rank_search_result` then applies type and
phrase boosts and multiplies by a status factor (`canonical` 1.3 down to
`needs_review` 0.5) and a confidence factor (`memory_ranking.py:76-82`,
`:779-832`). The cost is linear in the store per query, which suits a project
and not an organisation.

The `scope` filter is a value of `project`, `user` or `session` that the caller
chooses and may omit (`services/search.py:1154-1161`). Owners are kept apart
when user events are indexed: `index_user_events` loads only the current
owner's events and deletes only that owner's stale chunks (`:806-875`). The
search path itself carries no owner predicate. The project index keeps every
owner's user chunks side by side, as the scope contract states and
`test_user_event_indexes_are_isolated_between_owners` asserts
(`tests/test_user_events_indexing.py:91-116`). A `scope="user"` search in a
project used under two identities returns both identities' user memories.

The session-start context is bounded. Concepts are sorted by a health score
with a boost for the handoff's recommended files. Decisions and failures are
the last five of each by evidence text, labelled `[User memory]` or
`[Session memory]`. Task memories come from up to 10 search results trimmed to
6,000 characters of JSON (`runtime/context.py:179-297`).

## 7. Write Mechanics

Writes block the session end and not the turn. `session_end` holds the commit
lock through extraction, appending, materialisation and a search re-index
bounded to 10 seconds in an isolated process (`engine.py:1322-1330`), and a
partial index is reported rather than failed. A concept is searchable after the
next index, which is that session end or an `oem index`. An inline memory
reaches the session-start context at once if it is among the last five
decisions or failures, and is never searchable. It has no concept, so
`materialize_concepts` skips it as unassigned, and no indexer reads
`events.jsonl` on the session-end path.

No model is called on the write path. The "dense LLM" branch requires
`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` or a local provider
variable (`services/reflection.py:15-27`). It then runs `_fallback_extract`,
the regex over "Fixed", "Added", "Removed" and "Implemented" lines, at
confidence 1 (`:207-239`, `:620-644`). The `flagged` field `add_inline_memory`
returns for confidence below 3 is not stored (`:610-616`), so a flagged memory
and an accepted one are the same line in the ledger.

`events.jsonl` is append-only on every agent path. `oem review` is the
exception: assigning an unassigned event to a concept rewrites the whole file
with the event changed in place, outside the events lock
(`cli/commands/review.py:94-118`).

Nothing rewrites the whole store on a schedule. The dream cycle reads the
registry and applies decay, promotion, archive and merge
(`engine.py:2415-2630`), either on `knowledge_dream` or when auto-dream is
enabled (`engine.py:2317`, `:2813`).

## 8. Agent Integration

The MCP server registers 34 tools across eight modules
(`server.py:24-32`), pinned by `tests/test_mcp_tool_snapshot.py`. The agent
holds the whole lifecycle: `knowledge_session_start`, `knowledge_reflect`,
`knowledge_add_memory`, `knowledge_search`, `knowledge_merge_concepts`,
`knowledge_dream`, `knowledge_session_end`, and the five skill-candidate verbs
including approve, reject and defer. The shipped instructions tell it to call
`knowledge_read` for orientation, conventions and approved skills
(`runtime/instructions.py:14`).

Context arrives two ways: the file `oem run` writes before the agent starts,
and the tools. Adapters for OpenCode (a TypeScript plugin with hooks), Codex
app, Grok and Antigravity read each harness's own session files into transcript
text (`adapters/`).

`session_end` also carries product-specific logic. If the transcript mentions
"wsl" together with "bridge", "split" or "oem", it files a fixed AGENTS.md
patch about the OpenCode WSL bridge as an instruction-update candidate in every
project (`engine.py:1601-1637`).

## 9. Reliability, Safety, and Trust

**Concept status filters, and the decisions underneath it do not.** The
`trust_state` mark rests on the registry status: a `candidate` or `emerging`
concept has no page, so search never returns it, and the session-start context
lists only `validated` and `canonical` (`runtime/context.py:50`). The decision
and failure events that built a concept reach the same context with no status
check (`:90-125`). A deprecated concept's decisions keep appearing among the
last five. The `needs_review` state is withheld from the active-concept list
and kept in search at half weight (`memory_ranking.py:81`), which is a ranking
and not a hold.

**Deprecation is a delete, and it does not stick.** The ladder sends a
`deprecation` event to `deprecated` (`services/state.py:878-880`), and
`materialize_concepts` unlinks the page and deletes the registry entry
(`services/materialization.py:630-641`). The ledger keeps the events, and no
record keyed on the concept name says it was retired. The next mention
allocates a new `candidate`, and a second validates it. Deleting the entry also
drops the session ids it held. A report whose only concept was deprecated is no
longer in `processed_sessions` (`:288-301`), so it is read again at the next
materialisation. `rebuild_registry` keeps a deprecated entry, and the ladder has no branch for
`deprecated` as the current status, so the next evidence-bearing event about it
re-validates it (`services/state.py:900-918`).

**The skill review is advisory.** Candidates wait in `proposed`, the generator
never approves (`tests/test_skills.py:607`), and the CLI help labels the verbs
`[User]`. The same `update_skill_candidate_status` is registered as
`knowledge_skill_candidate_approve`, `_reject` and `_defer` on the agent's MCP
surface, with a `force` flag that approves a rejected candidate
(`tools/skills.py:136-183`, `services/skills.py:479-482`). The agent that
proposed can approve. `human_review` is withheld. Proposed and rejected
candidates are also indexed for search, because `index_all` reads
`skill_candidates/` and nothing reads the status in a chunk's metadata
(`services/search.py:326`, `:276`).

**The skill tombstone is real and narrow.** A rejection appends to
`skill_promotions.jsonl` and keeps the candidate file. `oem skills suggest`
reads both before proposing: rejected slugs from the log, normalised
trigger-plus-behaviour fingerprints from rejected files
(`services/skill_promotion.py:100-121`). It refuses a match on the strict path
(`:214-222`) and the relaxed path (`:339-341`). Because the slug derives from
the concept name, one rejection retires proposals for that concept until a
person forces an approval. That earns `tombstone` for the skill layer. The fact
layer has nothing like it.

**Owner isolation holds at the store and not in the index.** The user ledger
is keyed by an owner hash, `UserStore.load_events` drops rows of another owner
(`storage/user_store.py:46-64`), and a foreign `user_id` is refused on append.
`knowledge_search` reads the shared project index with no owner predicate
(section 6). The boundary that holds is the per-owner file, a partition.
`scope_enforced` is withheld: the store-side predicate never excludes a row in
normal operation, and the read path where owners meet does not apply it.

**The mutation logs are real and leave gaps.** `.history.jsonl` takes a diff
and the full content on every page write through `_safe_write_concept_file`
(`services/materialization.py:107-194`). `dream_log.jsonl` takes every dream
action (`services/evolution.py:109-124`, `engine.py:2513-2595`).
`skill_promotions.jsonl` takes every candidate status change
(`services/skills.py:546-574`). A deprecation's unlink and a merge's deletion
are logged only as a line in `wiki/log.md`. `rebuild_registry` unlinks every
concept page with no entry (`services/state.py:1093-1108`), and `consolidate`
writes merged pages with `write_text` around the revision log (`:1067`).

**Production code branches on whether it is under test.** `append_events`
falls back to per-event appends when `_append_event` looks like a `Mock`
(`services/state.py:704-712`). `session_end` calls a different method when
`reflect_session` looks patched (`engine.py:1446-1481`). The runner uses
blocking `subprocess.run` when `pytest` is imported (`runtime/runner.py:837-844`).
A test of those paths exercises the branch production does not take.

No SECURITY.md is in the tree. The owner-predicate gap above is the one
data-exposure finding, and it needs two identities on one project directory.

## 10. Tests, Evals, and Benchmarks

The suite is large: 126 test files, 1,534 functions named `test*`, 39,381
lines, run by CI on every push (`.github/workflows/ci.yml`). I read the
memory-relevant ones and ran none of them. A session-wide fixture replaces
`fastembed` with a hashing embedder and a four-word synonym map
(`tests/conftest.py:7-40`), so every hybrid-mode test runs on that mock.

Two committed cases assert that material must not be retrieved, both against a
populated result. `test_scope_project_excludes_user_records` seeds one project
and one user chunk and asserts each scoped search returns exactly its own id
(`tests/test_search_filters.py:19-51`). `test_release_multi_project_isolation`
seeds a canonical secret concept in three projects and asserts each project's
context lists its own and neither other
(`tests/integration/test_release_isolation.py:22-95`). That earns
`negative_eval`. The second rests on the physical partition, not on a
predicate.

`test_rejected_candidate_is_not_immediately_recreated` cannot fail on the
tombstone alone (`tests/test_skills.py:811-878`). With the rejected-slug check
removed, the same slug would meet the duplicate check, whose rejected branch
skips it too (`services/skill_promotion.py:273-276`). A version that deletes
the rejected candidate file before the second run would isolate the log.

Untested at the pin, by name search: that a `candidate` concept stays out of
`active_concepts` (the context test seeds one `canonical` concept,
`tests/integration/test_context_injection.py:33-40`), that a deprecated concept
stays retired, that an inline memory is searchable, and that a rejected
candidate stays out of search. `tests/test_mcp_tool_snapshot.py:51` pins the
approve verb on the agent's surface.

`docs/source-retrieval-benchmark.md` reports a source-code retrieval gate
on 26 synthetic files: semantic hit@5 0.50 under BM25 and 0.70 under a
"deterministic noisy sparse hybrid proxy embedder". The document itself calls
these proxy measurements and not real-model validation. No paper is cited, and
no memory benchmark is committed.

## 11. For Your Own Build

### Steal

- **Remember a rejected proposal twice: by the slot it fills and by its
  content.** A rejected slug retires the topic; a normalised fingerprint catches
  the same text under another slug. Consult both before generating.
- **Let status decide presence, not only rank.** Writing a page only for
  validated concepts keeps candidates out of the index without a filter on
  every read.
- **Append the diff, not only the event.** A revision log holding the
  old-to-new unified diff and the full new content answers "what did this page
  say before" without replaying anything.
- **Refuse a foreign owner id at the store boundary,** on write and on import,
  so a hand-edited export cannot plant memories under another identity.
- **Refuse a rewrite that shrinks a file by half** unless the caller says so.

### Avoid

- **Retiring a belief by deleting its record.** A retired name with no
  surviving key comes back at the next mention. Keep the retirement as a row
  keyed on the name and consult it at resolution.
- **A review verb on the proposer's tool surface,** however the CLI labels it.
- **Feeding raw events into the context beside a status-filtered summary of
  them.** The filter on the summary is defeated by the events it summarises.
- **Naming a code path after a mechanism it does not run.** An "LLM" extractor
  that is a regex sets expectations the store will not meet.
- **Production branches that detect a test double.** The tested path and the
  shipped path diverge exactly where the branch sits.

### Fit

This suits one developer driving one coding agent per project, who wants a
readable `.oem/` folder and is content with memory that is mostly heuristic.
The scan-every-chunk retrieval and per-session JSON reports set its ceiling at
a project, not an organisation. Anyone who needs a retracted fact to stay
retracted, or a person between the agent and its own skills, should take the
skill tombstone and the revision log as ideas and build the rest differently.

## 12. Open Questions

- Should a deprecation leave a registry row in `deprecated` with its name and
  aliases, and should `_resolve_concept` refuse to revive it?
- Is the approve verb meant to stay on the MCP surface, given the CLI's `[User]`
  label?
- Should `knowledge_add_memory` attach a concept, or should an indexer read
  concept-less events, so an inline memory becomes searchable?
- Is the README's account of `rebuild_registry` at every session end a plan or
  a description of an earlier version?
- Should `index_all` skip rejected candidates, and should search apply the
  owner hash to user chunks?

## Appendix: File Index

- **Storage and schema:** `packages/oem-knowledge/src/oem_knowledge/models.py`,
  `services/state.py` (`append_event`, `append_events`, `_load_events`,
  `evaluate_concept_status`, `rebuild_registry`, `merge_concepts`),
  `storage/user_store.py`, `vector_store.py`, `project_layout.py`, `fs.py`.
- **Write path:** `engine.py` (`session_end`, `_session_end_unlocked`),
  `services/reflection.py` (`add_inline_memory`,
  `_validate_and_normalize_event`, `extract_session_events`,
  `_fallback_extract`), `runtime/commit_pipeline.py`.
- **Consolidation:** `services/materialization.py` (`materialize_concepts`,
  `_write_revision_log`, `_log_action`), `engine.py` (`_dream_unlocked`),
  `services/evolution.py` (`DreamLog`).
- **Retrieval and context:** `services/search.py` (`index_all`,
  `index_user_events`, `_collect_raw_candidates`, `search`),
  `memory_ranking.py`, `runtime/context.py`, `runtime/runner.py`.
- **Skills:** `services/skills.py`, `services/skill_promotion.py`,
  `tools/skills.py`, `cli/commands/skills.py`.
- **MCP and CLI:** `server.py`, `tools/*.py`, `cli/parser.py`,
  `cli/commands/review.py`.
- **Tests:** `tests/test_search_filters.py`, `tests/test_skills.py`,
  `tests/test_user_events_indexing.py`,
  `tests/integration/test_release_isolation.py`,
  `tests/integration/test_context_injection.py`, `tests/conftest.py`.

Not read in depth: `services/source_corpus.py` (source-code retrieval),
`runtime/recovery.py`, `runtime/active_work.py`, `runtime/working_set.py`,
`preflight/`, `instructions/`, `clean.py`, `health.py`, the four adapters and
the TypeScript plugin.

### Recorded searches

Checked against the checkout at the pinned revision, paths relative to the
repository root. Each pattern was first run against a term it ought to match.

- `git grep -n -i -E 'import (openai|anthropic)|from (openai|anthropic)|generativeai|litellm|chat\.completions|messages\.create' -- packages/oem-knowledge/src` — no match; control `git grep -c 'ANTHROPIC_API_KEY' -- packages/oem-knowledge/src` — one hit in `services/reflection.py`.
- `git grep -n -E 'rebuild_registry\(' -- packages/oem-knowledge/src` — the definition, `computation/snapshot.py:24`, and `cli/commands/knowledge.py:271`, `:361`, `:391`; `git grep -n -E '\.snapshot\.' -- packages/oem-knowledge/src` — no match, control `git grep -c -E 'self\.snapshot' -- packages/oem-knowledge/src` — one hit, the assignment at `engine.py:225`.
- `git grep -n -i -E 'def knowledge_(forget|delete|remove)|def (forget|delete_event|remove_event)' -- packages/oem-knowledge/src` — no match; control `git grep -c -E 'def knowledge_(search|merge)' -- packages/oem-knowledge/src` — matches in `tools/concepts.py` and `adapters/base.py`.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|invalidated_at|valid_at' -- packages/oem-knowledge/src` — no match; control `git grep -c -i 'timestamp' -- packages/oem-knowledge/src/oem_knowledge/models.py` — 6.
- `git grep -n 'concept_status' -- packages/oem-knowledge/src` — written at `services/search.py:276` and `:508`; every other hit is the unrelated `evaluate_concept_status` or a local variable in `skill_promotion.py`. No read path consults the chunk field.
- `git grep -n -E 'rejected' -- packages/oem-knowledge/src/oem_knowledge/services/search.py packages/oem-knowledge/src/oem_knowledge/memory_ranking.py` — only the malformed-user-event counter in `index_user_events`; control `git grep -c 'rejected' -- packages/oem-knowledge/src/oem_knowledge/services/skill_promotion.py` — 12.
- `awk 'NR>=1108 && NR<=1335 && /user_id|owner/' packages/oem-knowledge/src/oem_knowledge/services/search.py` — no line in `search` or `_search_registry_fallback`; control, the same over lines 757 to 921 — `owner_key` at 781, 783 and 814.
- `git grep -n -E 'index_user_events|index_all_events|index_concept_events' -- packages/oem-knowledge/src` — `index_concept_events` is reached only from `index_all_events`, whose one caller is `cli/commands/knowledge.py:285`.
- `git grep -n -E 'evaluate_skill_candidates' -- packages/oem-knowledge/src` — one caller, `cli/commands/skills.py:72`.
- `git grep -n -E 'history\.jsonl|skill_promotions|dream_log' -- packages/oem-knowledge/src` — writers at `services/materialization.py:112`, `services/skills.py:567` and `engine.py:2513`; no truncating writer.
- `git grep -n '_compile_oem_context' -- packages/oem-knowledge/src` — `runtime/runner.py:619`, `runtime/readiness.py:167`, `adapters/antigravity/adapter.py:85`.
- `git ls-files | grep -i -E 'security'` — no match; control `git ls-files | grep -i -E 'licen'` — `LICENSE`.

## History

**2026-12-15** — [`f204a75c5ed81b6d221d41a94f2ee6c35bd7b108`](https://github.com/xpajonx/openempiric/commit/f204a75c5ed81b6d221d41a94f2ee6c35bd7b108) — first report, at "fix: harden isolated indexing deadlines and result handoff", dated 15 September 2026. Four marks: `tombstone` on the skill-candidate layer, `trust_state`, `audit_log` and `negative_eval`; `scope_enforced` and `human_review` withheld ([section 9](#9-reliability-safety-and-trust)). Screened before reading: no auto-run surface, one build-time execution surface (a test `conftest.py`), two unpinned manifests. Read only, with `git grep` and `sed`; nothing installed, built or run.
