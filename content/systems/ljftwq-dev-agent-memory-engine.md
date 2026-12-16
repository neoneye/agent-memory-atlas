---
title: "Agent Memory Engine (ljftwq-dev)"
eyebrow: "A decay-gated episodic store with an immutable mailbox beside it"
description: "A local SQLite memory server for coding agents that fuses vector and BM25 recall, fades memories by Ebbinghaus decay, and keeps append-only letters."
root: ../..
page_kind: system
source_name: "ljftwq-dev/agent-memory-engine"
source_url: https://github.com/ljftwq-dev/agent-memory-engine
archive_name: "ljftwq-dev--agent-memory-engine"
revision: 9da8c30c9ded85dae3a8f40eaf316d4c170af91d
revision_url: https://github.com/ljftwq-dev/agent-memory-engine/commit/9da8c30c9ded85dae3a8f40eaf316d4c170af91d
analyzed_at: 2026-12-15
licence: "MIT in LICENSE, agreeing with pyproject.toml; no rider. The default embedding and reranker models are downloaded at first run under their own terms"
size: "4,095 lines of Python in 17 modules under engine/, plus a 327-line opencode plugin example in TypeScript"
activity: "47 commits by one author, ljftwq-dev, from 25 July to 27 October 2026; version 0.5.1"
tests: "115 pytest functions in 17 files on a hash-fallback embedder; CI installs only the dev extra, so the MCP and jieba cases skip there"
capabilities: ""
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "An episodic row: topic, summary of at most 500 characters, raw text capped at 8,192, a kind of episode, fact, strategy, capability or error, Ebbinghaus strength and tau, and an optional session_id. Beside it a concept directory row, an append-only letter, a fan card and a mood singleton"
  storage: "One SQLite file with sqlite-vec vec0 tables for episodes and concepts, an FTS5 external-content index kept by triggers, and online backups every six hours, five kept"
  retrieval: "KNN pool of 15 gated at L2 distance 0.9, BM25 pool of 15 over an OR of query tokens that bypasses the gate, reciprocal rank fusion at k 60 normalised to 0..1, optional cross-encoder replacing that relevance, then score = 0.5 strength + 0.5 relevance with rows under strength 0.05 dropped"
  write: "POST /remember or the MCP remember tool, synchronous under one process-wide write lock; a nearest neighbour within L2 0.45 is overwritten in place instead of a new row; optional LLM one-sentence summary before embedding"
  update_delete: "No per-memory edit or delete. A dedup merge replaces topic, summary and session_id of the old row. A decay pass deletes unprotected rows under a strength threshold only when purge is asked for; error and capability rows are never deleted. Concepts are rewritten, never deleted; letters cannot be updated or deleted"
  scoping: "One database per server. session_id is stored on each episode and returned with it, and no read path filters on it; fan cards are keyed by platform and uid"
  integration: "Stdlib HTTP server on 127.0.0.1:8765 with opt-in bearer token, a stdio MCP proxy with fifteen tools, CLI modules, a web dashboard, and an opencode plugin example that injects recall into the system prompt every turn and stores every finished turn"
  background: "Backup thread inside the server. Decay with purge and nightly consolidation are CLI modules the operator schedules; nothing in the tree schedules them"
  trust: "None as state. kind sets decay and purge protection, concept confidence is a float used to order the directory, and a fan card's blocked relation is a manual tier"
  strengths: "Small and readable; hybrid retrieval with a gate the lexical arm can rescue; per-kind decay with lessons that are never purged; immutability enforced by SQLite triggers on the letters table; size caps that refuse to grow raw text without bound"
  risks: "Recall reinforces whatever it returns by default, so injection keeps its own picks alive; the dedup merge overwrites one memory with another, and across sessions; forgetting reaches episodes only, never concepts or letters; session_id is stored and never filters; the MCP fan tool unblocks a blocked fan on every call"
---

## 1. Executive Summary

Agent Memory Engine (ljftwq-dev) is a local memory server for coding agents:
one SQLite file, a stdlib HTTP API and a thin MCP proxy. An agent's turn
becomes an episodic row that is recalled by fused vector and BM25 search and
fades by Ebbinghaus decay unless recall refreshes it. The notable parts are
small and concrete: a lexical arm allowed to rescue what the distance gate
drops, a memory type that decides whether a row may ever be purged, and a
letters table that SQLite triggers make physically append-only. The weak part
is correction: no path edits or deletes one memory, a near-duplicate write
overwrites the old row, and the concept directory and letters sit outside
every forgetting path.

The design cites the MemRL paper, *MemRL: Self-Evolving Agents via Runtime
Reinforcement Learning on Episodic Memory*
([arXiv:2601.03192](https://arxiv.org/abs/2601.03192), v1 6 January 2026), and
keeps its two-phase retrieval while replacing the learned Q-value with recall
frequency (`docs/design.md`). This is a different project from the
[Agent Memory Engine](../agent-memory-engine/) by uudam42, which shares the
name.

**Licence.** MIT, in `LICENSE` and in `pyproject.toml`, with no rider. The
README's benchmark table cannot be checked against the tree: `benchmark/`
holds the dataset, the metrics and the runner, and no result file, so the
nDCG and recall figures are a transcription of a run on 26 or 28 July 2026
(the README and `benchmark/README.md` disagree on the date). The BGE-m3
embedder and the bge-reranker-v2-m3 cross-encoder are fetched at first run
under their own terms.

## 2. Mental Model

A memory is a short summary of one agent turn, embedded and stored. It is
treated as context, not as a claim: nothing marks it checked, doubted or
superseded. What a memory *is* decides how it forgets. The `kind` column holds
`episode`, `fact`, `strategy`, `capability` or `error`, each with a starting
time constant of 7, 30, 90, 180 or 365 days (`engine/remember.py:101-108`).

**An episode's life is a strength curve.** Strength at read time is
`exp(-days since last recall / tau)` (`engine/recall.py:43-63`). Every recall
that asks for an update resets the clock and multiplies tau by 1.5
(`engine/recall.py:233-242`). Below strength 0.05 a row drops out of recall
(`engine/recall.py:175-176`); for an episode that is about 21 days without a
recall. The row is still in the table, still listed by `/recent` and
`/search`, and still a target for a merge.

**A row dies only on request.** `decay_all(purge=True)` deletes unprotected
rows under its threshold, and `error` and `capability` rows are never deleted
(`engine/forget.py:31`, `:88-95`). A kind only moves up: a merge keeps the
stronger kind and consolidation applies upgrades and refuses demotions
(`engine/remember.py:189-190`, `engine/consolidate.py:203-225`).

**A near-duplicate write replaces the memory it lands on.** When the new
summary's nearest neighbour is within L2 0.45, the old row takes the new
topic, summary and session_id, its strength returns to 1.0, and its vector is
replaced (`engine/remember.py:183-212`). The old summary survives only if it
was in `raw`. That is the only correction path, and it is chosen by embedding
distance, not by the writer.

Three other stores sit beside the episodes, each with its own rule.

- **Concepts** (`engram`) are living one-line summaries over member rowids,
  rewritten by any upsert under the same name, with a confidence float that
  orders the directory and that consolidation may raise and never lower
  (`engine/engram.py:124-134`, `:201-219`).
- **Letters** are first-person notes to the next session that triggers forbid
  updating or deleting (`engine/letters.py:60-75`).
- **Fan cards and mood** are persona state for an audience-facing agent:
  favor 0 to 100, a relation tier with manual `master` and `blocked`, and a
  mood singleton with an event history (`engine/social.py:22-36`, `:184-201`).

```mermaid
%% caption: An episode lives on a strength curve that every recall resets, a near-duplicate write overwrites it, and purging reaches episodes only
flowchart TD
  turn["Agent turn or<br/>MCP remember"]
  turn --> sum["Optional LLM<br/>one-sentence summary"]
  sum --> nn{"Nearest neighbour<br/>within L2 0.45?"}
  nn -->|"yes"| merge["Overwrite topic, summary,<br/>session_id; strength 1.0;<br/>kind rank-up only"]
  nn -->|"no"| row["New episodic row<br/>tau from kind"]
  merge --> live
  row --> live["Recallable while<br/>exp(-dt/tau) at least 0.05"]
  live --> recall["Recall: KNN gate 0.9,<br/>BM25 bypass, RRF,<br/>strength-weighted score"]
  recall -->|"update=true default"| boost["Returned rows:<br/>clock reset, tau x 1.5"]
  boost --> live
  live -->|"no recall for<br/>about 21 days, episode"| hidden["Out of recall,<br/>still in /recent,<br/>still a merge target"]
  hidden -->|"POST /forget purge,<br/>kind not error<br/>or capability"| gone["Row and vector<br/>deleted"]
  gone ~~~ cons
  cons["Consolidation CLI:<br/>clusters, concept upsert,<br/>letter draft"]
  cons --> engram["Concept rows:<br/>rewritten, never deleted,<br/>stale member ids kept"]
  cons --> draft["Letter draft"]
  draft -->|"agent calls<br/>letter_write"| letters["Letters: triggers<br/>refuse UPDATE, DELETE"]
```

## 3. Architecture

Everything is one Python package, `engine/`, over one SQLite database at
`~/.agent-memory/memory.db` by default (`engine/config.py:10-12`). `db.py`
creates `episodic`, a `vec0` table `episodic_vec`, an FTS5 external-content
index kept in step by insert, update and delete triggers, and the `session`
registry (`engine/db.py:74-110`, `:185-230`). The letters, concept, fan-card
and mood tables are created lazily by their modules on first use.

The server is `ThreadingHTTPServer` from the standard library, bound to
`127.0.0.1:8765` (`engine/server.py:651-665`). One process-wide
`threading.Lock` serialises every write; its comment records a production
database lost to concurrent `vec0` writes (`engine/db.py:24-31`). Connections
use WAL and a five-second busy timeout (`engine/db.py:48-50`). A daemon thread
takes an online backup at start and every six hours and keeps five
(`engine/server.py:637-648`, `engine/db.py:376-421`).

The MCP server is a stdio proxy that forwards each tool call to that HTTP
server and loads no model itself (`engine/mcp_server.py:1-11`, `:51-66`).
Embeddings come from BGE-m3 through sentence-transformers, pinned to CUDA when
present, with a deterministic SHA-256 pseudo-embedding when the model cannot
load (`engine/embed.py:53-116`, `:128-140`). The reranker and the LLM summary
are optional.

### Deployment and ergonomics

Nothing besides the server process has to run. Storing needs no API key; LLM
summarisation and consolidation naming need an OpenAI-compatible endpoint and
degrade to no-ops without one. Install is `pip install agent-memory-engine-ljf`,
a one-line installer for Unix or PowerShell, or a Dockerfile. The first start
downloads about 2.3 GB of model. Without the embedding extra the engine runs
on hash vectors with no semantics, and the server prints a banner saying so
(`engine/server.py:696-704`). The store is a SQLite file, readable with any
client; vectors are not.

## 4. Essential Implementation Paths

- **Capture.** `POST /remember` validates `kind` and calls `remember()` with
  `summarize` defaulting to true on HTTP and false from the MCP tool
  (`engine/server.py:481-507`, `engine/mcp_server.py:143-144`). `remember()`
  summarises outside the lock, caps the summary at 500 characters and `raw`
  at 8,192 keeping the newest tail, then embeds and writes under
  `db.WRITE_LOCK` (`engine/remember.py:155-170`, `:115-126`).
- **Dedup merge.** A `k = 1` KNN against `episodic_vec` and, within the
  threshold, an `UPDATE` of the old row plus a delete-and-insert of its vector
  (`engine/remember.py:172-212`). The insert path sets `created_ts` to the
  caller's `ts` (`engine/remember.py:216-221`).
- **Retrieval.** `recall()` runs the vector KNN and the BM25 branch, fetches
  BM25-only rows, gates, scores, optionally reranks, sorts and slices
  (`engine/recall.py:74-243`). BM25 uses FTS5 when present and a pure-Python
  scan of every row otherwise (`engine/recall.py:66-71`, `engine/bm25.py:18-73`).
- **Context assembly.** `bootstrap.build_pack` concatenates the last stored
  memory, three letters, six concepts, two concept probes keyed on the last
  memory's topic, three `error` rows and three active sessions into
  `key|value` lines under a character budget (`engine/bootstrap.py:58-121`).
  The opencode example pushes recall results and sibling sessions into the
  system prompt on every model call (`examples/opencode/memory.ts:309-322`).
- **Forgetting.** `decay_all` recomputes strength for every row and deletes
  when asked (`engine/forget.py:43-101`); `POST /forget` is its only caller
  outside the CLI (`engine/server.py:541-547`).
- **Consolidation.** `consolidate.run` loads seven days of episodes, clusters
  them by average linkage at L2 0.8, keeps clusters of three or more up to 30,
  asks the LLM for a concept name, a state line and kinds, upserts the
  concept at confidence 0.4 with the floor on, and drafts a letter
  (`engine/consolidate.py:272-307`). It is reachable from the CLI only.
- **Integration.** Fifteen MCP tools (`engine/mcp_server.py:106-471`) and the
  HTTP routes listed in the server docstring (`engine/server.py:9-32`).
- **Tests.** `tests/`, run against a temporary database and the hash embedder
  (`tests/conftest.py:18-28`).

## 5. Memory Data Model

`episodic` holds `ts`, `topic`, `summary`, `raw`, `strength`, `tau`,
`last_recall_ts`, `created_ts`, `session_id` and, by migration, `kind`
(`engine/db.py:74-87`, `:126-129`). Vectors live in `episodic_vec` under the
same rowid. `ts` and `created_ts` are both the write time or the caller's
`ts`; a merge moves `ts` and leaves `created_ts`. Nothing records when a
memory's content was true.

`engram` is keyed by the concept text, with `state_summary`, a JSON list of
member rowids, `confidence`, `hits` and timestamps; only the concept name is
embedded, because embedding the state line pushed real queries past the gate
(`engine/engram.py:54-69`, `:99-103`). `letters` holds `day`, `written_ts` and
`body`; `day` may be back-filled and `written_ts` is always the real write
time (`engine/letters.py:82-108`). `social_card` is keyed by `(platform,
uid)`; `mood_state` is a single row and `mood_event` an insert-only history of
it (`engine/social.py:46-79`). `session` holds a task, progress and
`active` or `finished` (`engine/db.py:96-104`).

Scoping is one database per server. `session_id` arrived on 25 July 2026 in a
commit titled "tag memories with session_id to prevent cross-talk in
multi-agent setups". It is stored and returned with every result; no query on
`episodic` filters on it (recorded search below). A merge also reassigns the
merged row to the newer writer's session (`engine/remember.py:198-204`).

## 6. Retrieval Mechanics

Stage A takes 15 vector candidates and, in hybrid mode, 15 BM25 candidates
from an FTS5 `MATCH` over the query tokens joined by `OR`
(`engine/recall.py:108-149`, `engine/db.py:233-256`). The gate drops a vector
candidate beyond L2 0.9 unless BM25 also found it
(`engine/recall.py:164-168`). RRF at k 60 is divided by its maximum, `2/61`,
to land in 0..1 (`engine/recall.py:153-191`). With the reranker on, the
cross-encoder score replaces that relevance for every gated candidate by
default; the comment explains why reranking a subset sank borderline rows
under min-max scaling (`engine/recall.py:194-221`). The final score is
`alpha * strength + (1 - alpha) * relevance` at alpha 0.5.

The gate therefore filters the vector arm only. Because BM25 ORs every token,
a row sharing one ordinary word with the query is admitted, and half its final
score is strength rather than relevance. Results drop `raw` unless asked
(`engine/recall.py:229-231`). The concept lookup is a separate vector search
gated at L2 1.05, a threshold whose comment gives the measured distances it
came from (`engine/engram.py:37-42`, `:150-198`).

Retrieval reinforces by default. `/recall` treats a missing `update` as true
(`engine/server.py:335`), the MCP tool sends `update=true`
(`engine/mcp_server.py:117`), and the dashboard's recall box sends no
parameter (`engine/server.py:128`). Every row returned to the agent, or shown
to a person testing a query, has its clock reset and its tau multiplied by
1.5. Ten such recalls take an episode's tau from 7 days to about 404, so the
rows the injector picks become the rows that last.

## 7. Write Mechanics

Writes are explicit or hook-driven. The MCP tools ask the model to call
`remember` when a turn yields something worth keeping. The opencode example
stores every finished turn whose assistant text is at least 20 characters, as
`user: … assistant: …` truncated to 500 and 800 characters
(`examples/opencode/memory.ts:199-238`). No extraction prompt exists beyond
the one-sentence summary (`engine/remember.py:45-81`).

Deduplication is the merge in section 2. `kind` errors loudly on an unknown
value rather than defaulting to `episode`, because a lesson under the wrong
type loses purge protection (`engine/remember.py:143-149`). No path edits a
stored memory's text or deletes one by id; the only removals are the strength
purge and a dedup overwrite. Concepts are never deleted (recorded search
below), so `member_rowids` keeps ids a purge removed and `member_count`
counts them. Letters cannot be deleted at all.

Nothing filters input. Recall results are injected under a heading that tells
the model not to mention the memory system to the user
(`examples/opencode/memory.ts:95-100`).

### Operational cost

- **Write latency.** Synchronous. The embedding runs inside the process-wide
  write lock, so concurrent writers queue behind model inference
  (`engine/remember.py:165-170`). With an LLM configured, HTTP writes also wait
  for a summary call of up to 15 seconds, outside the lock.
- **Lag.** None: a row is recallable once the write commits.
- **Background passes.** Decay reads and rewrites every row. Consolidation
  builds an `n × n × dim` float32 difference array for pairwise distance
  (`engine/consolidate.py:92-94`); at the 606 memories its own comment cites
  and 1,024 dimensions that is about 1.5 GB for one run. It then makes one LLM
  call per cluster, at most 30.
- **Read path.** The opencode example injects up to four results of up to
  600 characters plus sibling sessions into the system prompt every turn
  (`examples/opencode/memory.ts:116`, `:106`). The block changes with the
  latest user message, so it invalidates a provider's prefix cache from that
  point on. `bootstrap` is capped at 3,000 characters by default.

## 8. Agent Integration

The MCP proxy exposes `recall`, `remember`, `recent`, `letter_write`,
`letter_read`, `engram_upsert`, `engram_lookup`, `bootstrap`, four session
tools and three social tools (`engine/mcp_server.py:20-35`). The agent has
full write reach over memories, concepts, letters and fan cards, and no delete
verb. `examples/claude-code` and `examples/cursor` are model-driven configs;
the opencode plugin is hook-driven and does capture and injection itself.

Two integration defects are visible from the code. The MCP proxy sends no
`Authorization` header (`engine/mcp_server.py:51-66`), so setting
`AME_API_TOKEN` makes every MCP tool return the "server not reachable"
message. And `social_update_fan` always posts `blacklist`, defaulting to
`False` (`engine/mcp_server.py:400`, `:431`); the store unblocks a card when
it receives `False` (`engine/social.py:127-134`). Every MCP update to a
blocked fan, a favor nudge included, therefore unblocks it, while the tool's
docstring says omitting the flag leaves it as it is (`engine/mcp_server.py:416`).

## 9. Reliability, Safety, and Trust

**Provenance** is a `session_id` string the caller supplies, plus `raw`. No
record says which tool, hook or person wrote a row, and a merge overwrites
the field.

**Trust** has no state. `kind` governs decay, and `confidence` on a concept
orders `list_top` and is shown to the model, never filtering anything
(`engine/engram.py:208-211`). The consolidation design treats manual
registration as more trustworthy than automated: an automated upsert starts
at 0.4 and cannot lower a manual value (`engine/engram.py:124-130`,
`engine/consolidate.py:297-298`). That ordering is the only trust policy in
the tree.

**Correction and deletion** are the weak area. A user cannot retract one
memory through any shipped surface. A memory recalled often enough is not
purged in practice, because purge acts on strength and recall resets it. A
fact distilled into a concept line or a letter outlives the purge of its
episode. A letter cannot be removed short of `DROP TABLE`, which the test
fixture uses for exactly that reason (`tests/conftest.py:34-41`).

**Concurrency** is handled with care inside one process: the write lock, WAL,
a busy timeout, and a concurrency test that eight identical writes end as one
row (`tests/test_safety.py:13-43`). Cross-process safety rests on running one
server.

**Auth** is a bearer token, off by default, checked in constant time, with
`/health` and `/metrics` exempt (`engine/server.py:73-90`). The default bind
is loopback.

**Marks withheld that came close.**

- `audit_log`: the letters table is append-only by trigger, but a letter is
  memory content, not a record of a change to other memory. `mood_event`
  logs every change of the mood singleton (`engine/social.py:196-199`); mood
  cannot turn out false, and the merge overwrite, the purge and concept
  rewrites, the mutations that matter, leave no record.
- `scope_enforced`: `session_id` is stored, migrated and returned, and no
  read filters on it.
- `human_review`: consolidation's letter draft waits to be sealed, but the
  sealing verb is the agent's own `letter_write` tool
  (`engine/consolidate.py:301-306`, `engine/mcp_server.py:156-173`), and the
  dashboard only displays.
- `bitemporal`: a letter's `day` may differ from its `written_ts`, which is
  the right shape. A letter is a note about a day, not a fact with a period
  of validity, and nothing on `episodic` separates the two times.
- `trust_state`: fan-card `blocked` is discrete and manual, and it describes
  a person the persona talks to, not whether a memory may be believed.

## 10. Tests, Evals, and Benchmarks

The suite covers creation, exact recall, gating, merge, decay arithmetic,
reinforcement, purge and its kind protection, hybrid rescue, RRF bounds,
reranker fallback with a mocked promote, size caps, raw stripping, migration
of a pre-`session_id` database, letters immutability, concept refresh and
confidence floor, consolidation clustering and rank-up-only retyping, bearer
auth on a live server, and concurrency. Letters' immutability is tested
against the trigger itself, issuing a raw `UPDATE` and `DELETE`
(`tests/test_letters.py:25-46`).

No case establishes that particular material stays out of a populated result
set, so `negative_eval` is withheld. The nearest are
`test_gate_filters_noise`, which stores one memory and asserts an unrelated
query returns nothing (`tests/test_recall.py:32-38`), and
`test_lookup_miss_gated_by_distance` (`tests/test_engram.py:58-60`). Both pass
against a retriever that returns nothing; adding a recall of the stored text
that must succeed in the same test would close it.
`test_hybrid_bm25_rescues_keyword_match` pairs an empty vector-only result
with a populated hybrid one (`tests/test_recall.py:136-153`), but what it
keeps out is a relevant row below a strict threshold, not material that must
not be served.

Three cases assert less than their names. `test_migration_adds_kind_column`
skips whenever `kind` exists, and the autouse fixture's `init_db` always adds
it (`tests/test_kind.py:87-94`, `engine/db.py:88`).
`test_proactive_probe_uses_last_memory` asserts `stats["probes"] >= 0`
(`tests/test_bootstrap.py:40-48`). `test_social_update_fan_omits_defaults`
checks that `favor` and `nickname` are not sent and says nothing of
`blacklist`, which is (`tests/test_mcp_server.py:84-96`).

The benchmark is 40 memories and 24 graded queries with decay neutralised,
measuring rerank quality only (`benchmark/README.md`). No result artifact is
committed. Nothing exercises session isolation, correction or deletion
reaching concepts.

## 11. For Your Own Build

### Steal

- **Let the memory's type decide whether it may be deleted.** A lesson about
  a pitfall should decay in rank and never be purged; a chat episode should
  be.
- **Make an append-only table append-only in the database.** A `BEFORE
  UPDATE` and `BEFORE DELETE` trigger with `RAISE(ABORT)` holds against every
  code path, and a test can prove it with raw SQL.
- **Rerank the whole gated pool, not its top slice,** when the reranker's
  scores are rescaled, or the slice boundary decides ranks.
- **Cap merged text at write time, newest tail kept, with a visible marker.**
- **Refuse an oversized note instead of truncating it,** so the writer
  distills.

### Avoid

- **Reinforcing on retrieval by default.** Recall that resets decay for what
  it returns lets the injector choose what survives, and makes a dashboard
  query a write.
- **Merging by embedding distance into the old row's text.** Two different
  facts close in vector space become one, and the old one is gone.
- **A provenance field that the merge overwrites,** and a scope field that no
  read consults.
- **Derived summaries outside the delete path.** If an episode can be purged,
  the concept line and the letter distilled from it need a path too.
- **A boolean tool parameter with a default that means something.** Omitted
  has to be distinguishable from false.

### Fit

This suits one developer running several agent windows on one machine who
wants context to carry between sessions with no service to operate, and who
accepts memory that fades rather than memory that is corrected. It does not
suit anyone who must retract a specific fact, separate projects or users in
one store, or explain why the agent believes something. The persona layer,
fan cards and mood, is a second product in the same database.

## 12. Open Questions

- Is `session_id` meant to filter recall, or only to label results for the
  model? The commit title and the README's "session isolation" suggest the
  first.
- Should `recall` reinforce only rows the agent used, rather than every row
  returned?
- Is a delete or retract verb for one memory planned, and would it reach
  `engram.member_rowids` and concept state lines?
- How is consolidation scheduled in the author's own deployment, and at what
  window size does the pairwise distance array stop fitting?
- Were the README benchmark figures produced at a commit in this history?

## Appendix: File Index

- **Storage/schema:** `engine/db.py`, `engine/engram.py` (`_ensure_ready`),
  `engine/letters.py` (`_ensure_ready`), `engine/social.py` (`init_social`).
- **Write path:** `engine/remember.py` (`remember`, `_llm_summarize`,
  `_cap_raw`), `engine/server.py` (`do_POST`).
- **Retrieval path:** `engine/recall.py`, `engine/bm25.py`,
  `engine/reranker.py`, `engine/tokenize.py`, `engine/embed.py`.
- **Context assembly:** `engine/bootstrap.py`, `examples/opencode/memory.ts`.
- **Background:** `engine/forget.py`, `engine/consolidate.py`,
  `engine/server.py` (`_backup_loop`).
- **MCP/API:** `engine/mcp_server.py`, `engine/server.py`.
- **Tests/evals:** `tests/`, `benchmark/`.

### Recorded searches

Run with `git grep` at the pinned revision from the tree root. Each pattern
was first run against a term it ought to match.

- `git grep -n -E 'session_id' -- engine | grep -i -E 'where|filter'` — five hits, all on the `session` table in `engine/db.py:303-335`; none on `episodic`. Control: `git grep -n 'session_id' -- engine/recall.py` matches the two `SELECT` lists.
- `git grep -n -i -E 'DELETE FROM'` — `engine/engram.py:141` (`engram_vec` only), `engine/forget.py:89-90`, `engine/remember.py:206` (`episodic_vec`), and a test; no delete of `engram`, `letters` or one episode by id.
- `git grep -n -E 'consolidate|decay_all' -- ':!tests'` outside `engine/consolidate.py` — `engine/server.py:53`, `:544` and the CHANGELOG; consolidation has no HTTP or MCP caller.
- `git grep -n -E 'Authorization|API_TOKEN' -- engine/mcp_server.py examples` — no match. Control: `git grep -n 'Authorization' -- engine/server.py` matches.
- `git grep -n 'mood_event'` — written only at `engine/social.py:197`; no update or delete of it.
- `git grep -n -E 'cron|schtasks|crontab|systemd'` — docstring and README mentions only; no scheduler in the tree.
- `git ls-files benchmark` — four files, no result file.

## History

**2026-12-15** — [`9da8c30c9ded85dae3a8f40eaf316d4c170af91d`](https://github.com/ljftwq-dev/agent-memory-engine/commit/9da8c30c9ded85dae3a8f40eaf316d4c170af91d) — first report, at the v0.5.1 commit adding the cold-start boot pack, dated 27 October 2026. No mark; `negative_eval` withheld on vacuous gate cases and `audit_log` on a letters table that is content, not a mutation record ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: no auto-run surface, one build-time execution (`tests/conftest.py`) and one unpinned surface (`pyproject.toml`). Read with `git grep` and `sed`; nothing installed, built or run.
