---
title: "CogniRepo"
eyebrow: "A coding-agent MCP server whose one memory write lands in up to four stores and whose correction reaches one"
description: "A local Python MCP server for coding agents that keeps semantic memories, an episodic log and typed learnings per repository beside a code index."
root: ../..
page_kind: system
source_name: "ashlesh-t/cognirepo"
source_url: https://github.com/ashlesh-t/cognirepo
archive_name: "ashlesh-t--cognirepo"
revision: 77b344c2e02bd9ca07d12e451a0c130f399abccf
revision_url: https://github.com/ashlesh-t/cognirepo/commit/77b344c2e02bd9ca07d12e451a0c130f399abccf
analyzed_at: 2026-12-09
licence: "MIT in LICENSE and NOTICE, agreeing with pyproject.toml; no rider"
size: "41,967 lines of Python outside tests; the memory is data/memory/ (2,417 lines), core/vector_db/ (1,201), intelligence/retrieval/hybrid.py (933) and the memory tools in interface/server/mcp_server.py (2,474); most of the rest is a code index"
activity: "450 commits from 12 March to 10 December 2026 (+0530) under six author identities, 372 of them under the owner's two; release v2.5.0 on 10 October 2026, and the pin is 11 commits after it"
tests: "1,966 test functions in 131 tests/test_*.py files (29,414 lines), run by pytest in CI; none run for this report"
capabilities: "negative_eval"
capability_evidence:
  negative_eval: "typed learnings, the store get_session_brief and cognirepo ask read | data/memory/learning_store.py:280, :338-354, :484-522 | _LearningBackend.retrieve drops rows marked deprecated; supersede_learning deprecates the old id and stores the replacement with a supersedes field. The cases assert the superseded id absent and the replacement present in the same result set, so neither passes on an empty result. Limits: the learning store only; no committed case asserts that a deprecated or deleted vector-store memory stays out of retrieve_memory | tests/test_learning_store.py:172-187 test_supersede_replaces_old_with_new, :205-224 test_composite_supersede_end_to_end"
stack_storage: "chroma, faiss, files"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Four kinds. A free-text semantic memory with an importance and a source label; an episodic event with a time and a pointer to the previous event; a typed learning (correction, prod_issue, decision) scoped project or global; and an opt-in behaviour profile of preferences, query rewrites and error patterns"
  storage: "Per repository under .cognirepo/: ChromaDB by default or a FAISS flat index with JSON metadata, memory/episodic.json with an archive file, learnings/learnings.json; global learnings and preferences under ~/.cognirepo; a shared FAISS store per org project"
  retrieval: "retrieve_memory runs a hybrid of vector hits from the configured store, AST symbol lookups and FAISS symbol search, scored by vector, graph proximity, behaviour weight and importance, cached for five minutes; episodic_search is BM25 with a vector fallback; learnings rank by substring hits and recency"
  write: "Agent tools store_memory, record_decision, log_episode, record_user_preference and record_error; after six code tools the server stores a summary of their result automatically; a store_memory or log_episode text with a signal phrase is copied into learnings"
  update_delete: "supersede_learning hard-deletes a Chroma row or deprecates a learning; FAISS rows carry deprecated and suppressed flags; cognirepo prune drops FAISS rows by importance; episodic events are rotated to an archive and flagged stale when their file is deleted, never removed"
  scoping: "One directory per repository, chosen per process and per call through a ContextVar; learnings split by directory into project and global; org and project searches read sibling repositories' stores by design; no scope key on any memory record"
  integration: "A stdio MCP server with 36 tools, a CLI, a Claude Code PostToolUse hook that copies Claude's memory files, and a session bootstrap tool"
  background: "A file watcher keeps the code index fresh and flags episodic events stale; a prune and cleanup scheduler exists with no caller"
  trust: "None: no memory carries a status, a source the agent cannot set, or a validity time; conflicts are word-overlap hints returned to the agent"
  strengths: "Storage that refuses to overwrite what it could not read and quarantines a file only when it stays unreadable; every read-modify-write under a cross-process lock; supersede tests that assert the old value out and the new one in"
  risks: "One write fans out to four copies and the correction reaches one; the automatic writer always opens the FAISS file while the default read path is Chroma, and its novelty gate raises a TypeError it swallows; an episodic cache keyed on a path nothing writes"
---

## 1. Executive Summary

CogniRepo is a local Python MCP server and CLI for coding agents. Most of it
indexes code. The memory beside the index is four stores per repository:
free-text memories in a vector store, an append-only episodic event log, typed
learnings in JSON, and an opt-in behaviour profile. The notable part is the
storage engineering. Every read-modify-write runs under a cross-process lock, and
a file that fails to load is never overwritten; it is set aside only once it stays
unreadable and unchanged.

The weak part is what a memory is. One `store_memory` call writes up to four
copies, and the one correction verb, `supersede_learning`, reaches one of them.
The automatic writer that stores a summary after six code tools always opens the
FAISS file. The default backend, and so `retrieve_memory`, is Chroma, so on a
default install what it stores is not retrieved. Its novelty and suppression gates
call `search_with_scores(vec, k=1)` against a signature that takes `top_k`, and
swallow the `TypeError`.

Nothing is extracted by a model. A memory is what the agent passed, a tool result
the server chose to keep, or a phrase-matched copy of either. No memory carries a
status, a validity time or a source the agent cannot set.

## 2. Mental Model

**A semantic memory is a row of text with an importance number.** The agent's
`store_memory` embeds the text and appends a row with `text`, `importance`,
`source` and `behaviour_score` (`core/vector_db/local_vector_db.py:286-303`,
`core/vector_db/chroma_adapter.py:157-176`). Importance is the text length over 100, capped at 1, plus
0.2 for each of *bug*, *fix*, *error* and *important* present, capped at 1
(`data/memory/semantic_memory.py:34-48`). An exact duplicate among the top five
hits is not stored again (`interface/tools/store_memory.py:45-56`). The row has no
timestamp.

**The same call writes three other copies.** It logs an episodic event holding the
first 50 characters (`interface/tools/store_memory.py:98-101`). If the repository
belongs to an org project it mirrors the text into that project's shared FAISS
store (`:104-117`). And the MCP wrapper passes the text to `intercept_after_store`,
which copies it into the learning store when `auto_tag` finds a signal phrase such
as *we decided*, *root cause* or *fix:* (`interface/server/mcp_server.py:562-563`,
`interface/server/learning_middleware.py:31-62`,
`data/memory/learning_store.py:48-113`).

**A learning is typed and scoped by directory.** `correction`, `prod_issue` or
`decision`, stored under `.cognirepo/learnings/` or, when the text names a model or
a preference, `~/.cognirepo/learnings/` (`data/memory/learning_store.py:100-111`,
`:307-412`). It is the only store with a supersession link: the replacement
carries `supersedes` and the old row gets `deprecated` and `deprecated_at`
(`:207-223`, `:338-354`).

**An episodic event is a log entry, and the log is memory content.** `log_event`
appends `{id, event, metadata, time, prev}` under the lock
(`data/memory/episodic_memory.py:258-281`). `record_decision` and `log_episode`
are agent tools that write it directly (`interface/server/mcp_server.py:656-681`,
`:1558-1573`). At 10,000 events the oldest fifth moves to an archive file, and
only after the archive write succeeds (`data/memory/episodic_memory.py:55-75`).

How a memory stops being retrieved depends on the store:

```text
vector row, Chroma  live --supersede_learning(id)--> deleted (row gone)
vector row, FAISS   live --deprecate_row--> deprecated   (filtered in search)
                    live --suppress_row--> suppressed     (no live caller)
                    live --cognirepo prune--> dropped     (importance only)
learning            live --supersede / deprecate--> deprecated (filtered)
episodic event      live --file deleted--> stale=True     (nothing reads it)
                    live --cap reached--> archived        (searchable on request)
```

Nothing re-derives a memory, so a deleted value returns only when an agent or a
tool result stores it again, and nothing stops that.

```mermaid
%% caption: One store_memory fans out to four copies; the correction verb reaches one; the automatic writer always opens the FAISS file while the default read path is Chroma
flowchart TD
  sm["store_memory text<br/>agent tool"]
  sm --> vec["Configured store<br/>Chroma by default,<br/>FAISS if set"]
  sm --> copies["Same call also writes:<br/>episodic event,<br/>learning if signal phrase,<br/>project shared FAISS"]
  vec --> rm["retrieve_memory<br/>hybrid_retrieve"]
  copies ~~~ tools
  tools["context_pack, who_calls,<br/>subgraph and three more"]
  tools --> auto["AutoStore.store_if_novel<br/>opens LocalVectorDB"]
  auto --> gate{"search_with_scores<br/>vec, k=1"}
  gate -->|"TypeError caught:<br/>treated as novel"| faiss["semantic.index<br/>rows with no timestamp"]
  faiss -->|"read only when<br/>backend is faiss"| rm
  faiss ~~~ sup
  sup["supersede_learning<br/>old_id"]
  sup -->|"Chroma id"| del["Row deleted;<br/>episodic, learning and<br/>project copies remain"]
  sup -->|"FAISS hit has no id,<br/>or a learning id"| ls["Learning deprecated;<br/>vector row remains"]
```

## 3. Architecture

A pip-installable package (`cognirepo` 2.5.0, Python 3.11+) with three entry
points: `cognirepo serve`, a stdio MCP server with 36 tools
(`interface/server/mcp_server.py`); the `cognirepo` CLI
(`interface/cli/main.py`, 5,103 lines); and a Claude Code PostToolUse hook that
copies Claude's own memory files into the store
(`interface/tools/sync_claude_memory.py:7-20`). The code index (AST reverse index,
FAISS symbol index, NetworkX graph) is the larger subsystem and is not memory in
this report's sense.

Storage resolves per call through `get_cognirepo_dir`: a ContextVar set by a tool's
`repo_path`, then a process override from `--project-dir`, then `COGNIREPO_DIR`,
then `./.cognirepo`, then `~/.cognirepo/storage/<name>_<hash>`
(`core/config/paths.py:80-116`). The vector backend is read from `config.json` and
defaults to Chroma (`core/vector_db/factory.py:276-283`). Every JSON store is
written with an atomic replace under `store_lock`, a re-entrant file lock on
`.cognirepo/cognirepo.lock` (`core/config/lock.py:176-193`).

The corruption handling the CHANGELOG describes is in the code. A reader that
cannot parse a store raises `StoreUnreadableError` rather than returning `[]`
(`data/memory/episodic_memory.py:116-153`). A writer moves the file to
`<path>.corrupt-<ts>` only if it is unreadable twice, 0.15 s apart, with an
unchanged stat (`core/config/safe_read.py:96-120`). Intact ciphertext that cannot
be decrypted is `locked` and never moved (`data/memory/episodic_memory.py:109-112`).
A Chroma store that crashed its opener is probed in a subprocess before it is
renamed (`core/vector_db/factory.py:180-193`).

### Deployment and ergonomics

Nothing runs beside the process: embeddings are fastembed on CPU, and no API key
is needed to store or retrieve. `pipx install cognirepo` then `cognirepo setup`
initialises, indexes and writes the MCP configuration for Claude, Cursor and VS
Code, per the README. Learnings, episodic events and FAISS metadata are JSON a person can open and
edit; the Chroma store is not. `storage.encrypt` encrypts the episodic log, the
graph, the behaviour file and FAISS metadata with Fernet, and leaves Chroma,
learnings and project memory in plain text, as `SECURITY.md` states.

## 4. Essential Implementation Paths

- **Capture, agent.** `store_memory` (`interface/server/mcp_server.py:547-575`) →
  `interface/tools/store_memory.py:19-125`: conflict scan over the top five hits,
  exact-duplicate return, `SemanticMemory.store`, cache invalidation, episodic
  event, project mirror; then `intercept_after_store`. `record_decision` and
  `log_episode` write the episodic log (`:656-681`, `:1558-1573`).
- **Capture, automatic.** `_auto_store_hook` runs after `who_calls`, `subgraph`,
  `semantic_search_code`, `dependency_graph`, `explain_change` and `context_pack`
  (`interface/server/mcp_server.py:392-405`, `:1257-1825`), extracting text from
  the result (`:337-389`) and calling `AutoStore.store_if_novel`
  (`data/memory/auto_store.py:84-126`), which opens `LocalVectorDB` directly
  (`:111`).
- **Retrieval.** `retrieve_memory` → `hybrid_retrieve`
  (`intelligence/retrieval/hybrid.py:719-797`) → `HybridRetriever.retrieve`
  (`:216-283`): vector candidates at six times `top_k`, AST exact and FAISS symbol
  candidates, merge, score, top-k.
- **Context assembly.** `context_pack` budget-packs hybrid hits and five episodic
  BM25 hits into `max_tokens`, default 2,000 (`interface/tools/context_pack.py:255-553`).
  `get_agent_bootstrap` returns profile, error patterns, a timeline digest and
  consolidation candidates (`interface/server/mcp_server.py:1852-2052`);
  `get_session_brief` returns learnings through `prime_session`
  (`:2093-2112`, `interface/tools/prime_session.py:210-224`).
- **Correction.** `supersede_learning` (`interface/server/mcp_server.py:578-625`):
  `get_vector_adapter().remove([int(old_id)])`, store the replacement, and fall back
  to `CompositeLearningStore.supersede_learning` only if the remove raised.
- **Forgetting.** `cognirepo prune` → `ops/cron/prune_memory.py:185-256` over the
  FAISS metadata only. `cleanup_suppressed` (`:259-342`) and the scheduler that
  would run both (`ops/cron/scheduler.py:182-218`) have no caller outside tests.
- **Tests.** `tests/test_learning_store.py`, `tests/test_storage_adapter.py`,
  `tests/test_locked_rmw.py`, `tests/test_episodic_search.py`,
  `tests/test_hybrid_retrieval.py`.

## 5. Memory Data Model

```text
vector row (Chroma metadata / FAISS semantic_metadata.json)
  text, importance, source, behaviour_score
  FAISS only: deprecated, suppressed, suppress_reason, suppressed_at
episodic event (memory/episodic.json, memory/episodic_archive.json)
  id e_N, event, metadata{type, ...}, time, prev, [stale, stale_reason]
learning (learnings/learnings.json, project or ~/.cognirepo)
  id uuid4 hex, type, scope, text, timestamp, source, source_model,
  session_id, [supersedes], [deprecated, deprecated_at]
behaviour (graph/behaviour.json, opt-in)
  symbol_weights, query_history, interaction_style, preferences,
  query_rewrites, error_patterns
```

The only time on a vector row is none. `cognirepo prune` scores
`importance * exp(-0.1 * days)` and reads the age from `timestamp`, `created_at` or
`time`, returning zero days when all are absent
(`ops/cron/prune_memory.py:83-106`). No vector writer sets any of the three
(`core/vector_db/local_vector_db.py:293-298`), so the decay factor is always 1 and
prune drops a row only when its importance is under 0.15.

The `source` field is a type label (`memory`, `symbol`, `auto_discovery`,
`interaction_style`, `init_doc`), and the search filter on it
(`core/vector_db/local_vector_db.py:419`) separates kinds of content, not owners.
`learning_type="documentation"` is written by the CLI's release-notes prompt
(`interface/cli/main.py:1745-1751`) though `auto_tag` never returns it.

## 6. Retrieval Mechanics

`HybridRetriever` widens the vector net to `top_k * 6`
(`intelligence/retrieval/hybrid.py:236-240`) and scores each candidate. With no
graph or behaviour signal the score is `0.7 * vector + 0.3 * importance`;
otherwise the configured weights, 0.5 / 0.3 / 0.2 by default, are scaled to 0.85
and importance adds 0.15 (`:52`, `:463-472`). Results are cached for 300 s under a
key that includes the active directory (`:701`, `:731-734`). `store_memory`
clears the cache.

What retrieval returns depends on the backend. The FAISS adapter skips rows
flagged `deprecated` or `suppressed` (`core/vector_db/local_vector_db.py:416-417`,
`:447-448`); the Chroma adapter has no such flags because its remove deletes
(`core/vector_db/chroma_adapter.py:279-285`). Neither returns an id through
`retrieve_memory`: `_vector_retrieve` keeps the text as the dedup key and drops the
id (`intelligence/retrieval/hybrid.py:314-324`). With the embedder's circuit open,
`_bm25_only_retrieve` returns AST symbol hits and no stored memory (`:285-298`).

The episodic arm of `context_pack` reads a BM25 cache keyed on the mtime of
`episodic/episodic.json` (`intelligence/retrieval/hybrid.py:849-879`).
Every writer writes `memory/episodic.json` (`data/memory/episodic_memory.py:90-91`).
The watched path never exists, its mtime reads as 0.0 on every call, and the cache
built on the first call is returned for the life of the MCP server. Events logged
after that are absent from `context_pack` and `explain_change`, while
`episodic_search`, which reads the right file, finds them.

Learnings rank by `0.7 * (query words found) + 0.3 / (1 + days old)` with
deprecated rows removed first (`data/memory/learning_store.py:279-302`).

## 7. Write Mechanics

Every write is synchronous on the tool call. `store_memory` embeds the text,
searches five neighbours, writes the vector store, the episodic log, the learning
store and the project store in sequence, each under a lock, and is retrievable on
the next call because it clears the hybrid cache. No background pass rewrites any
store; prune runs only when a person runs `cognirepo prune`.

**The automatic writer's gates do not run.** `AutoStore._is_novel` and
`_suppress_similar` call `db.search_with_scores(vec, k=1)` and `k=5`
(`data/memory/auto_store.py:158`, `:173`). `LocalVectorDB.search_with_scores`
takes `top_k` and no `**kwargs` (`core/vector_db/local_vector_db.py:427`). The
`TypeError` is caught: `_is_novel` returns True and `_suppress_similar` returns
(`data/memory/auto_store.py:159-160`, `:174-175`). Once the index holds one row,
every result over 50 characters is stored as `auto_discovery` and nothing is
suppressed. `suppress_row`'s only caller is that dead branch, so the cleanup queue
it feeds stays empty.

**The automatic writer targets the wrong store on a default install.**
`store_if_novel` constructs `LocalVectorDB` (`data/memory/auto_store.py:111`),
whatever `storage.vector_backend` says. `init` writes `chroma`
(`interface/cli/init_project.py:126`, `:143`), and `HybridRetriever` reads through
`get_vector_adapter` (`intelligence/retrieval/hybrid.py:202-204`). On Chroma the
`auto_discovery` rows go to `vector_db/semantic.index`, which only `prune` reads.
On FAISS they reach retrieval, ungated, and `context_pack` stores its own packed
output each call.

Conflict handling is detection handed to the agent. `store_memory` returns each
of the top five hits with more than 30% word overlap as a conflict, typed
`value_contradiction` when only numbers or time units differ
(`interface/tools/store_memory.py:57-74`). It stores the new text regardless. On
FAISS the conflicts carry an empty id, since FAISS rows have none, so the
supersede the docstring recommends cannot name the row.

## 8. Agent Integration

The server registers 36 tools. The memory tools are `store_memory`,
`retrieve_memory`, `supersede_learning`, `record_decision`, `log_episode`,
`episodic_search`, `get_user_profile`, `record_user_preference`,
`get_error_patterns` and `record_error`, plus the bootstrap tools that read them.
Tool docstrings carry the policy: call `get_agent_bootstrap` once at session
start, `record_decision` only for non-obvious choices, `record_user_preference`
when the user corrects an interpretation (`interface/server/mcp_server.py:1872-1873`,
`:2244-2251`). The behaviour tools return a disabled notice unless
`behaviour_tracking` is on in `config.json` (`:179-188`).

`get_agent_bootstrap` surfaces `consolidation_candidates` once there are five
episodes and no decision: groups of three or more events whose BM25 score reaches
0.7 of the query event's self-score (`data/memory/episodic_memory.py:443-526`,
`interface/server/mcp_server.py:1990-2003`). The function never writes; the agent
it returns to decides whether to call `record_decision`.

Each tool takes an optional `repo_path`, which `_repo_ctx` turns into the
ContextVar for that call (`interface/server/mcp_server.py:298-325`).

## 9. Reliability, Safety, and Trust

**A correction reaches one copy.** On Chroma, `supersede_learning` deletes the
vector row and stores the replacement. The episodic event, the learning copy made
by `intercept_after_store`, and the project-store mirror of the old text are
untouched (`interface/server/mcp_server.py:600-624`). On FAISS, or for a learning
id, `int(old_id)` raises and only the learning is deprecated; the vector copy
stays retrievable. `found_old` is set once `remove` returns, and
`ChromaDBAdapter.remove` catches and logs every exception
(`core/vector_db/chroma_adapter.py:279-285`), so the flag reports an attempt.

**No value-level tombstone, and the learning dedup reopens the door.**
`_LearningBackend.store` returns an existing id for identical text only among rows
that are not deprecated (`data/memory/learning_store.py:184-192`). A superseded
learning's text, stored again by any `store_memory` or `log_episode` carrying a
signal phrase, becomes a new live row. The vector stores keep no record of a
deleted text at all. This is the near-miss for `tombstone`: the deprecation is
keyed on a record id, and re-extraction writes a new record.

**No trust state.** The episodic `stale` flag is written by the file watcher when a
file is deleted (`intelligence/indexer/file_watcher.py:244-245`,
`data/memory/episodic_memory.py:545-568`), and no reader filters or labels on it.
`deprecated` and `suppressed` are deletion markers, not epistemic states.

**Provenance is the caller's word.** `source` on a vector row and
`source_model` and `session_id` on a learning are whatever the call passed; the MCP
wrapper passes neither of the last two (`interface/server/mcp_server.py:563`). No
input filter separates a planted instruction from a memory.

**Declared and unwired.** `start_auto_prune_scheduler` and so
`cleanup_suppressed` have no caller outside tests, though the scheduler's docstring
says it is invoked on startup (`ops/cron/scheduler.py:1-11`, `:182`).
`SemanticMemory.deprecate` has no caller, and on Chroma it would raise, since the
adapter has no `metadata` list (`data/memory/semantic_memory.py:73-83`).
`BehaviourTracker.record_feedback` writes a behaviour score back to the vector
store only for `faiss_rows`, which both callers pass as `None`
(`data/graph/behaviour_tracker.py:520-527`, `intelligence/retrieval/hybrid.py:277`).

**Concurrency is handled with care in the vector and JSON stores.** `LocalVectorDB`
samples the on-disk stamp before reading and, on save, reloads and re-applies only
its own pending adds if another process wrote in between
(`core/vector_db/local_vector_db.py:62-66`, `:137-159`). Chroma ids come from a
counter file advanced under a lock, after count-based ids kept 20 adds when six
workers made 15 each (`core/vector_db/chroma_adapter.py:130-153`). Two
places miss it: `cleanup_suppressed` rewrites the metadata with no lock
(`ops/cron/prune_memory.py:301-316`), and `ProjectMemory` locks the
repository-local `cognirepo.lock` for a store shared by every repository in the
project (`data/memory/project_memory.py:116-129`), where the learning store's own
comment explains why a repo-local lock does not serialise a shared store
(`data/memory/learning_store.py:128-134`).

## 10. Tests, Evals, and Benchmarks

The suite is large: 1,966 test functions in 131 files, run by `pytest` in
`.github/workflows/ci.yml`. I ran none of it. The memory cases that matter:

- **Supersession, asserted both ways.**
  `test_supersede_replaces_old_with_new` and `test_composite_supersede_end_to_end`
  store a decision, supersede it, and assert the old id absent and the replacement
  present in one result (`tests/test_learning_store.py:172-187`, `:205-224`). The
  second runs on `CompositeLearningStore`, the class `get_learning_store` returns.
  This earns `negative_eval`, scoped to the learning store.
- **Deprecation, asserted with a control.** `test_deprecate_hides_from_retrieve`
  asserts the learning visible before and absent after (`:115-123`). After the
  deprecation the result is empty, so a retriever returning nothing would also
  pass the second assertion.
- **Concurrency.** `tests/test_locked_rmw.py` runs subprocess writers against the
  FAISS store and asserts a `deprecate_row` survives concurrent adds (`:224-239`).

Three tests that read as coverage cannot fail on the behaviour they name.
`test_auto_store_store_if_novel_duplicate` stores a text twice and, under the
comment *"Second store of same text should be False"*, asserts
`isinstance(result2, bool)` (`tests/test_misc_coverage_extended.py:27-35`); that is
the dead novelty gate's test. `test_auto_store_basic` patches `_is_novel` and
`_suppress_similar` out (`tests/test_coverage_extended.py:68-88`).
`test_remove_is_soft_delete` removes a row and asserts nothing
(`tests/test_storage_adapter.py:94-100`). No committed case asserts that a
deprecated FAISS row or a deleted Chroma row stays out of `retrieve_memory`.

The README's benchmark is token reduction and lookup latency for the code index
on Flask, FastAPI, Celery and Ansible, with its method in `docs/METRICS.md`. It
does not measure memory. No paper is cited in the README or `docs/`.

The pinned head commit changes `CONTRIBUTING.md` only: an issue claim is a place in
line, a draft PR is the strongest claim, and a maintainer may unassign an idle
issue after 7 days. Its message says the claim bot is unchanged; the bot's own hold
window is `CLAIM_HOLD_DAYS = 14` (`scripts/community_triage.py:46`), and nothing in
it unassigns. It touches no memory code.

## 11. For Your Own Build

### Steal

- **Never return empty for unreadable.** A reader raises; a writer quarantines
  only a file that stays unreadable and unchanged across two reads, and keeps the
  bytes. Ciphertext you cannot decrypt is locked, not corrupt.
- **Sample the on-disk stamp before reading, and merge on save.** Re-applying only
  your own pending adds on top of newer disk state removes the lost update without
  a long-held lock.
- **Allocate ids from a counter advanced under the lock before the add.** A crash
  leaves a gap, never a duplicate.
- **Assert the superseded value out and its replacement in, in the same result.**
  The pair cannot pass on an empty retriever.

### Avoid

- **Fanning one write out to several stores without a shared identity.** A delete
  that has to find four copies by four different keys will find one.
- **Choosing the backend in a factory and then constructing one adapter directly.**
  One `LocalVectorDB()` in the writer split the store from its reader.
- **A `try/except Exception` around a call whose failure means "allow".** A wrong
  keyword became "novel" on every call, and a test asserting `isinstance(..., bool)`
  kept it green.
- **A cache invalidated by a path composed apart from the writer's.** Derive both
  from one function.
- **An age-based prune over rows that carry no age.**

### Fit

This suits one developer who wants a coding agent to keep a few decisions and
preferences per repository next to a fast code index, on a laptop, with no
service and no key. The memory half is the thinner half: correction is a
best-effort delete on one copy, and the automatic capture is broken in both
configurations. Anyone who needs to retract a fact or show where a memory came
from should take the storage layer's habits and not the memory model.

## 12. Open Questions

- Should `AutoStore` construct its store through `get_vector_adapter`, and are the
  `k=` calls meant to be `top_k=`?
- Should `supersede_learning` reach the episodic, learning and project copies of a
  text, or should `store_memory` stop making them?
- Is the prune scheduler meant to start in `run_server`, as its docstring says?
- Where does the Claude Code hook's copy land? `sync_claude_memory.py` changes the
  working directory to the package root before resolving the store
  (`interface/tools/sync_claude_memory.py:31-34`).

## Appendix: File Index

- **Storage and schema:** `core/vector_db/factory.py`, `core/vector_db/chroma_adapter.py`,
  `core/vector_db/local_vector_db.py`, `core/config/paths.py`, `core/config/lock.py`,
  `core/config/safe_read.py`, `data/memory/episodic_schema.py`.
- **Write path:** `interface/tools/store_memory.py`, `data/memory/semantic_memory.py`,
  `data/memory/auto_store.py`, `data/memory/learning_store.py`,
  `interface/server/learning_middleware.py`, `data/memory/project_memory.py`,
  `data/memory/episodic_memory.py`.
- **Retrieval and context:** `intelligence/retrieval/hybrid.py`,
  `interface/tools/retrieve_memory.py`, `interface/tools/context_pack.py`,
  `interface/tools/prime_session.py`, `intelligence/retrieval/cross_repo.py`.
- **Forgetting and background:** `ops/cron/prune_memory.py`, `ops/cron/scheduler.py`,
  `data/memory/cleanup_queue.py`, `intelligence/indexer/file_watcher.py`.
- **MCP and CLI:** `interface/server/mcp_server.py`, `interface/cli/main.py`,
  `interface/tools/sync_claude_memory.py`, `data/graph/behaviour_tracker.py`.
- **Tests:** `tests/test_learning_store.py`, `tests/test_storage_adapter.py`,
  `tests/test_locked_rmw.py`, `tests/test_misc_coverage_extended.py`,
  `tests/test_coverage_extended.py`.

### Recorded searches

Run with `git grep` from the tree root at the pinned revision. Each pattern was
first run against a term it ought to match.

- `git grep -n -i -E 'tombstone|rejected_value|blocklist|denylist' -- '*.py'` — no match; control `git grep -c -i 'supersede' -- '*.py'` matches in `core/vector_db/local_vector_db.py`, `data/memory/auto_store.py` and others.
- `git grep -n -i -E 'valid_from|valid_to|valid_until|valid_at|effective_' -- '*.py'` — only `_effective_*` helpers in `intelligence/indexer/ast_indexer.py`; no validity field.
- `git grep -n -i -E 'approve|approval|isatty|pending_review' -- '*.py'` outside `tests/` — terminal checks in the setup wizard, init and `main.py:1737`, `:1804`, none gating a memory.
- `git grep -n -E '"(timestamp|created_at|time)"' -- core/vector_db data/memory/semantic_memory.py data/memory/auto_store.py data/memory/project_memory.py` — no match; control on `data/memory/learning_store.py` and `ops/cron/prune_memory.py` matches.
- `git grep -n -E 'start_auto_prune_scheduler'` — the definition at `ops/cron/scheduler.py:182` and one test; no other caller.
- `git grep -n -E 'SemanticMemory\(\)\.deprecate|\.deprecate\(' -- '*.py'` — four calls, all `self._backend.deprecate` in `data/memory/learning_store.py`; none of `SemanticMemory.deprecate`.
- `git grep -n -E 'faiss_rows=' -- '*.py'` — `intelligence/retrieval/hybrid.py:277` and `interface/tools/behaviour_hook.py:67`, both `None`.
- `git grep -n -E 'episodic/episodic' -- '*.py'` — only `intelligence/retrieval/hybrid.py:852`; every writer uses `memory/episodic.json`.
- `git grep -n -E 'search_with_scores\(' -- '*.py'` outside `tests/` — `auto_store.py:158`, `:173` pass `k=`; `docs_search.py:136` and `hybrid.py:307` pass `top_k` or a positional.
- `git grep -n -E 'deprecate_row|suppress_row|"deprecated"' -- tests` — `test_locked_rmw.py` and `test_storage_adapter.py`; no case retrieves after a deprecation.

## History

**2026-12-09** — [`77b344c2e02bd9ca07d12e451a0c130f399abccf`](https://github.com/ashlesh-t/cognirepo/commit/77b344c2e02bd9ca07d12e451a0c130f399abccf) — first report, at `77b344c` (the merge of PR 414, a `CONTRIBUTING.md` claim-policy change, dated 10 December 2026 +0530, 9 December UTC; 11 commits after v2.5.0). One mark, `negative_eval`, on the learning store ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading from a full clone: auto-run surfaces in `.github/copilot-instructions.md`, `.vscode/settings.json` and `server.json`; build-time execution in `Makefile` and `tests/conftest.py`; `pyproject.toml` and `requirements.txt` inside the cooldown, with no lockfile. Read only, with `git grep` and `sed`; nothing installed, built or run.
