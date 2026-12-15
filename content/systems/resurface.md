---
title: "Resurface"
eyebrow: "A leaderboard Add/Search service that keeps every turn verbatim per user and hands back evidence, never an answer"
description: "A FastAPI service for the Agent Memory Leaderboard's Add/Search contract: verbatim turns per user in SQLite, ranked by BM25 fused with dense vectors."
root: ../..
page_kind: system
source_name: "lilysttail/Resurface"
source_url: https://github.com/lilysttail/Resurface
archive_name: "lilysttail--Resurface"
revision: 2e56bdbc9908b3798b08fde87f03a17ef9e4bc7a
revision_url: https://github.com/lilysttail/Resurface/commit/2e56bdbc9908b3798b08fde87f03a17ef9e4bc7a
analyzed_at: 2026-12-15
licence: "MIT in LICENSE; the committed LoCoMo-Refined judge prompt, and the judge code adapted from it, are CC BY-NC 4.0 by THIRD_PARTY_NOTICES.md"
size: "2,694 lines of Python in core/ and 948 in app/, tests excluded; 5,790 in eval/, 853 in scripts/ and 1,028 in tools/"
activity: "9 commits from 26 October to 19 November 2026 under two author names; core/ and app/ are unchanged since the commit tagged submission-1, dated 29 October 2026"
tests: "744 test functions in 67 files under tests/ and core/tests/, network-free with fake embedders apart from one opt-in smoke file; the one CI workflow runs a publication gate, not the suite; none run for this reading"
capabilities: "negative_eval, scope_enforced"
capability_evidence:
  scope_enforced: "per-user record store, read path behind /search | core/store.py:375-415, :431-458, :465-493, :507-545, core/dense_index.py:271-298, app/main.py:306, :323 | space_id, taken from the request's user_id, is a predicate in keyword_search's FTS join, in get_rows, in neighbors, and in iter_records, which builds each user's in-memory dense index; vectors are pooled across users by content hash, record ids are not. Limits: one shared API key, and user_id is whatever the caller sends | eval/local_load/test_concurrent_isolation.py, tests/test_contract.py"
  negative_eval: "per-user record store, boundary and removal tests | eval/local_load/test_concurrent_isolation.py:15-52, core/tests/test_core_neighbors.py:32-66 | test_concurrent_isolation writes one shared marker under two users and passes only when sixteen concurrent searches return no row of the other user and each user's own search is non-empty; T8 and T12 assert that a row marked invalid or dropped by a snapshot is neither found nor a neighbour, with the neighbour list asserted exactly. Limits: the isolation script drives a Docker container under WSL and is not a pytest case, and tests/test_contract.py:90-101 asserts an empty result for another user with no positive control | eval/local_load/test_concurrent_isolation.py, core/tests/test_core_neighbors.py"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "One message as a structured row: speaker, event time when the source gave one, session, turn index and the text verbatim; nothing is extracted or summarised"
  storage: "One SQLite file in WAL mode: core_records with an FTS5 table beside it, core_vectors keyed by model and text hash, batch, session-cursor, snapshot, write-settings, pending-vector and change-counter tables"
  retrieval: "FTS5 BM25 over an OR of the query's content words and a dense exact scan over one user's vectors, fused by RRF at k 60, cut to top_k and grouped by session in time order; same-session neighbours fill only the slots the hits leave"
  write: "Synchronous Add: one transaction per batch, idempotent on user and request id, a turn number per session from a cursor, then an embedding call that fails open into a pending table"
  update_delete: "No update or delete over the API. The core's soft-delete flag and whole-space snapshot replacement have no caller in the service; scripts/wipe.py clears every user's data at once"
  scoping: "user_id becomes space_id, the first column of the primary key and a predicate on every read; one shared API key, so the caller names the user"
  integration: "Three HTTP endpoints for the leaderboard platform: Add, Search and an unauthenticated Health that reports the running configuration and a build digest"
  background: "None; vectors missed at write time are backfilled during searches, up to eight at a time, or by an operator script"
  trust: "Every stored turn is evidence of equal standing, returned verbatim to the platform's answer model; nothing is marked doubtful, superseded or reviewed"
  strengths: "A retrieval core with a test that it imports nothing from the shell and reads no environment variable; a database that records its tokenizer and write format and refuses to start under others; change counters that let an in-memory index stay current; a once-only locked decision rule for turning the dense path on"
  risks: "Nothing can be corrected or forgotten per user; the core's soft-delete and snapshot paths are unwired; any key holder reads any user; with the dense path on and a user holding top_k or more vectors, the neighbour switch adds nothing; the evaluation package carries a non-commercial judge"
---

## 1. Executive Summary

Resurface is a FastAPI service for the Agent Memory Leaderboard's Add/Search
contract. It stores each conversation turn verbatim under the caller's
`user_id` and returns ranked turns as evidence for the platform's own answer
model. What is notable is the engineering around a deliberately plain memory: a
retrieval core with a test that it reads no environment variable, a database
that refuses to start under a tokenizer it was not written with, and a
pre-registered, once-only rule for switching the dense path on. What is weak is
everything after the write. Nothing can be corrected or forgotten per user, the
core's soft-delete flag has no producer, and any holder of the one key reads any
user.

The service code at the pin, `core/` and `app/`, is byte-identical to the commit
tagged `submission-1`,
[`89fcdbb85f7cb28df5a8a956f70c617a0797e1bb`](https://github.com/lilysttail/Resurface/commit/89fcdbb85f7cb28df5a8a956f70c617a0797e1bb).
The four files changed since are the README, a badge image, one deploy script
and the publication gate's configuration. There is no paper.

**Licence.** The MIT grant in `LICENSE` covers a tree that also commits a
non-commercial file: `eval/ruler/refined_judge_prompt.txt` is the LoCoMo-Refined
judge prompt *"byte for byte"*, and `eval/ruler/judge.py` adapts that
project's judge code, both CC BY-NC 4.0 by the project's own notice
(`THIRD_PARTY_NOTICES.md:122-126`). The README's licence section states only
that *"the service code is MIT"* (`README.md:114-118`), so a reader taking the
repository under MIT does not get the evaluation package on those terms. The
HTTP shell also follows an MIT entry whose licence file the authors say they
could not read (`THIRD_PARTY_NOTICES.md:28-32`).

## 2. Mental Model

A memory is one message. The core's only data structure is `Record`: who said
it, the event time if the source gave one, the session, the turn index, and the
text exactly as written (`core/models.py:11-39`). Nothing is extracted,
summarised, merged or scored for importance. The engine's docstring puts the
boundary in one sentence: conflict resolution, *"newest wins"*, is *"the
answering side's business"* (`core/engine.py:10-13`).

So a stored turn is candidate evidence, never a belief. The service ranks turns
and the platform's answer model decides what they mean. The `options` of a
multiple-choice question are accepted and never passed to the core
(`app/main.py:323-325`), which the README justifies as not fitting the test.

The state machine has one live state. An Add writes rows with `valid = 1`, the
`Record` default, and they are searchable when the 200 returns. They leave only
when an operator runs `scripts/wipe.py`, which clears every user's rows at once
(`core/db.py:174-226`). The core declares two more ways out. `valid = 0` is a
soft delete that every read path honours (`core/models.py:21-22`,
`core/store.py:399`, `:528`), and `replace_space_snapshot` rebuilds one user's
rows atomically (`core/store.py:252-295`). Neither has a caller in the service.

```mermaid
%% caption: Every Add lands verbatim in one user's rows; Search ranks only those rows, and the two core paths that would remove a row have no caller in the service
flowchart TD
  add["POST /add<br/>request_id, user_id,<br/>session_id, messages"]
  add --> batch{"core_batches:<br/>user and batch key<br/>seen before?"}
  batch -->|"yes"| replay["200, nothing written"]
  batch -->|"no"| rows["core_records + core_fts<br/>text verbatim,<br/>valid = 1 always"]
  rows --> vec["Embed at write time,<br/>fail-open to a<br/>pending row"]
  vec ~~~ search
  search["POST /search<br/>query, user_id, top_k"]
  search --> arms["BM25 and dense scan,<br/>each on space_id"]
  arms --> rrf["RRF k = 60,<br/>cut to top_k"]
  rrf --> full{"Fewer hits<br/>than top_k?"}
  full -->|"yes"| nb["Same-session<br/>neighbours fill<br/>the gap, score 0"]
  full -->|"no"| out["Hits only,<br/>grouped by session"]
  nb --> out
  out ~~~ dead
  dead["valid = 0 and<br/>replace_space_snapshot:<br/>no caller in app/"]
  dead -.->|"would remove from"| arms
  dead ~~~ wipe
  wipe["scripts/wipe.py:<br/>every table,<br/>every user"]
```

## 3. Architecture

The repository has two layers and an evaluation package. `core/` is the
retrieval core, written to be lifted out for a second consumer; `app/` is the
shell that holds the HTTP contract, the API key, the field mapping, the
rendering and the embedding provider. Three tests enforce the boundary: the
core names no contest-specific word, imports nothing from `app`, and reads no
environment variable (`tests/test_core_is_clean.py:47-89`). The core's comments
are in Chinese, the shell's in English.

The runtime is one uvicorn worker over one SQLite file in WAL mode
(`Dockerfile:30`, `core/db.py:164`). Writers are serialised by one in-process
lock with a bounded wait, readers open their own connections, and a lock wait
past its budget answers 503 (`core/db.py:116-122`, `:140-158`). The dense path
calls DashScope `text-embedding-v4` over HTTP, or a local bge-small model for
development (`app/main.py:139-152`).

Dense search runs against an in-memory index per user, held in a byte budget
and kept current by change counters. Every writer bumps `space:<id>`,
`vectors:<model>` or `epoch` in `core_generations` in the same transaction as
its change, and each search reads the three counters in one statement before
it trusts the copy (`core/db.py:62-86`, `core/dense_index.py:1-45`).

### Deployment and ergonomics

A local run is keyword-only and needs no embedding key; `API_KEY` defaults to a
development placeholder (`app/config.py:192`). The image fixes the submitted
configuration in `ENV` lines: keyword plus dense, DashScope, no rerank, no
stemming, neighbours on, and `REQUIRE_REAL_API_KEY=1`, which refuses to start
without a real key (`Dockerfile:21`, `:28`, `app/config.py:177-183`). `/health`
reports the running configuration and a 12-character digest of the built tree,
so a deployment can be checked against a tag (`app/main.py:204-239`).

The store is a plain SQLite file and readable by hand. The embedding key is the
one external dependency, and a provider outage degrades a search to keywords
rather than failing it (`core/engine.py:377-383`).

## 4. Essential Implementation Paths

**Write.** `add` in `app/main.py:273-312` normalises each message, skips one
with no text rather than refusing the batch, and builds `Record`s with
`record_id = "<batch key>#<position>"`. An empty `request_id` is replaced by a
hash of the batch's own content, and an empty `session_id` by the batch key
(`app/main.py:98-105`, `:286-289`). `Core.write` calls `Store.write`, which
claims `(space_id, batch_id)` in `core_batches` and inserts rows and FTS
entries in one `BEGIN IMMEDIATE` transaction (`core/engine.py:185-201`,
`core/store.py:203-250`, `:312-340`).

**Embedding.** After the commit, `_compute_vectors_for` embeds the new texts
once per content hash. A provider error or a full gate writes a
`core_pending_vectors` row and leaves the write a success; any other exception
propagates (`core/engine.py:203-297`).

**Retrieval.** `search` in `app/main.py:314-360` calls `Core.search`, which
asks each recall path for `max(top_k * 5, 50)` candidates, fuses them by RRF,
optionally reranks, cuts to `top_k`, attaches neighbours and groups by session
(`core/engine.py:355-450`). The paths are `KeywordRecall` and `DenseRecall`
(`core/recall.py:34-125`).

**Context assembly.** The shell renders each hit as `[YYYY-MM-DD HH:MM] role:
text`, or `[role] text` with no time, and appends neighbours as candidates of
their own with score 0 (`app/main.py:262-271`, `:338-359`).

**Update and delete.** None over HTTP: the app registers one GET and two POST
routes. `replace_space_snapshot` and `rebuild_fts_index` are core APIs with no
caller in `app/`, `scripts/` or `eval/` (`core/engine.py:42-84`, `:315-317`).
`scripts/wipe.py` calls `Database.wipe` (`scripts/wipe.py:60`).

**Schema.** `TABLES` in `core/db.py:18-69`, with three indexes on
`core_records` (`core/db.py:88-98`).

**Tests and evals.** `tests/` for the service, `core/tests/` for the core,
`eval/local_load/` for scripts against a container, `eval/ruler/` for the
evidence-recall ruler.

## 5. Memory Data Model

`core_records` is keyed `(space_id, record_id)`, so two users may reuse a
record id. Each row carries `session_id`, `turn_index`, `speaker`, `direction`,
`line`, `ts`, `created_at`, `text`, `sec_flag`, `valid`, `state`, `meta` and
`batch_id` (`core/db.py:21-27`). The service fills five of them; `direction`,
`line`, `sec_flag`, `state` and `meta` are for the absent second consumer
(`core/README.md`, the *Record* table).

Two time columns exist and they are not two axes. `ts` is the event time from
the message's timestamp. `created_at` is the ingestion time only when the
message had no timestamp; otherwise the shell writes the event time into both,
and `Record.to_row` defaults `created_at` to `ts` as well
(`app/main.py:295-302`, `core/models.py:51`). That is the near-miss for
`bitemporal`: record time is kept only for rows that lack an event time.

`core_vectors` is keyed `(model, content_hash)` with no user column
(`core/db.py:31-33`). The same text written by two users shares one vector,
and the per-user index decides which record ids may use it.

`core_batches` holds every `(space_id, batch_id)` ever claimed, including
batches with no records (`core/store.py:216-217`, `:238-243`). It is an
idempotency key, not a log: it names no content and no time.

`core_write_settings` records the tokenizer id, the write-format version and
the stemming switch, and a start against a database holding data under other
settings raises `WriteSettingsMismatch` (`core/write_settings.py:19-49`). A
wipe deliberately keeps this table and `core_generations`
(`core/db.py:45-51`, `:62-68`).

## 6. Retrieval Mechanics

The lexical arm tokenizes with `\w+` under Unicode, lower-cased, minus English
function words, deduplicated and capped at 128 terms. Month names are never
stop words (`core/store.py:26-78`). Each row's event time adds three index
terms, the ISO date, `8 may 2023` and `may 2023`, to the FTS body only
(`core/store.py:111-125`, `:175-195`). The query is an OR of quoted terms, and
BM25 is mapped to `-bm25 / (1 - bm25)` so higher is better
(`core/store.py:128-157`, `:375-429`). A run of CJK characters is one token, so
a CJK substring does not match without a tokenizer plug.

The dense arm is an exact numpy scan over every vector in the user's index,
under a 3-second deadline for the query vector, plus a backfill of up to eight
rows still lacking a vector inside a 2-second budget (`core/recall.py:84-125`).
Both arms feed `merge_rrf` at k 60 (`core/rerank.py:19-32`). The cosine rerank
exists and is off in the image (`Dockerfile:21`).

The ranked list is then regrouped: within a session, hits are sorted by event
time; sessions are ordered by their best hit (`core/engine.py:432-450`). The
response is therefore not strictly score-descending.

**The neighbour switch can only fill a short list.** The shell adds neighbours
after the hits and stops at `top_k` (`app/main.py:344-347`). The dense arm
returns up to `max(top_k * 5, 50)` of a user's vectors whatever the query
(`core/engine.py:364`, `core/recall.py:124`). So with the dense path up and a
user holding at least `top_k` vectors, the hits already fill `top_k` and no
neighbour is handed over. This is read from the code, not run. The 3.98-point
neighbour gain the README cites was measured keyword-only
(`METHODS.md:71-90`).

## 7. Write Mechanics

Writes happen on the hot path of the platform's Add, synchronously. The 200
returns after the rows are committed and after the embedding call has finished
or failed, so a new turn is keyword-searchable at once and dense-searchable at
once unless the provider failed (`core/engine.py:185-201`). A failed vector is
recovered by the next searches of that user, eight at a time, or by
`scripts/backfill_vectors.py`. No background pass reads or rewrites the store.

The write is append-only by construction. `INSERT OR IGNORE` on the primary key
means a repeated record id is silently kept as first written, and a repeated
batch key writes nothing and still answers 200 (`core/store.py:239-243`,
`:324-334`). A platform that reused a `request_id` with new content would lose
the second batch without an error.

Messages in a batch are written in event-time order, untimed ones after in
arrival order, and the session cursor in `core_sessions` hands out turn
numbers in the same transaction (`core/store.py:297-371`). That is what keeps
neighbours in time order across batches of one session.

The input check was loosened on 29 October 2026 to the contract's minimum: a
missing required field is a 422 logged by field name and type only, and
anything else is coerced message by message (`app/models.py:13-25`,
`app/main.py:192-202`). Nothing filters content. A turn is stored and later
rendered verbatim, instructions included.

On the read side the service returns at most `top_k` items and has no
character budget; the platform chooses `top_k` and places the result.

## 8. Agent Integration

There is no agent-facing surface. The platform calls `POST /add` per chunk and
`POST /search` per question, and does the answering and scoring itself
(`README.md:10-22`). There is no MCP server, no tool and no prompt. Adapting it
to an agent means writing a shell over `core/`, which is what the core's
README invites, with `write`, `search` and `replace_space_snapshot` as the
interface.

## 9. Reliability, Safety, and Trust

**Authentication does not bind the user.** One `API_KEY` guards Add and Search,
and the space is whatever `user_id` the body names, the empty string included
(`app/auth.py:16-28`, `app/models.py:38`). Any key holder reads and writes any
user. That is the contract's shape and fits a single platform client; it is
not a multi-tenant boundary. The key is compared with `==` rather than a
constant-time comparison (`app/auth.py:21`, `:25`).

**The deployment guard misses its own example.** `REQUIRE_REAL_API_KEY` refuses
the placeholders `dev-key-change-me` and `change-me` (`app/config.py:31`,
`:177-180`). `.env.example` ships `change-me-before-deploy`, which is not in
that set (`.env.example:1`), so a copied example passes the guard.

**Deletion is all or nothing.** No route deletes, and `scripts/wipe.py` clears
every evaluation table for every user (`core/db.py:174-226`). The METHODS
promise to delete evaluation data within 30 days rests on an operator running
it (`METHODS.md:64-66`). The core's whole-space `replace_snapshot` would delete
a user's rows, FTS entries, sessions and pending notes, and leaves
`core_vectors`, so the removed texts' embeddings and hashes stay
(`core/store.py:274-278`).

**Write-time settings are enforced at start.** Changing the tokenizer or the
stemming switch on a populated database stops the service with a message
naming each difference (`core/write_settings.py:33-49`). This closes the
silent-recall-loss failure that an index built under one tokenizer and queried
under another produces.

**Concurrency is bounded.** Writes serialise behind one lock with a timeout,
and the dense index's heavy work runs under a semaphore that turns an overrun
into a 503 rather than a hung search (`core/dense_index.py:148-157`). Logging
avoids content: refusals log field names and kinds, and skipped messages are
logged as a count (`app/main.py:192-202`, `:303-304`).

Nothing represents uncertainty. A stored turn is shown as written, and the
answering side is left to notice contradictions.

## 10. Tests, Evals, and Benchmarks

The suite is 744 test functions in 67 files, network-free with fake embedders.
`tests/test_dashscope_smoke.py` is the opt-in exception, skipped without
`RUN_DASHSCOPE_SMOKE=1` and a key (`tests/test_dashscope_smoke.py:19-21`). The
one workflow, `.github/workflows/public-gate.yml`, runs the project's
publication gate over history and does not run pytest.

**The boundary eval is the strong case.**
`eval/local_load/test_concurrent_isolation.py` writes one row for each of two
users carrying the same marker, runs sixteen concurrent searches for the
marker, and passes only if no result belongs to the other user and each user's
own search is non-empty (`eval/local_load/test_concurrent_isolation.py:15-52`).
The shared marker makes a missing filter visible, and the non-empty check rules
out the empty-result pass. It drives a Docker container under WSL and is a
script, not a pytest case (`eval/local_load/common.py:1-22`).

**The core's removal cases.** T8 writes a row with `valid=False` between two
valid ones and asserts the next valid row, not it, is the neighbour; T12
replaces a snapshot without one row and asserts it is gone from search and from
the neighbour list (`core/tests/test_core_neighbors.py:32-66`). Both assert an
exact neighbour list on a populated result. Both exercise core paths the
service never calls.

**Three isolation tests are weaker than they look.**
`tests/test_contract.py:90-101` asserts that another user's search is empty and
never asserts the owner's is not, so a search that returned nothing would pass.
`T6` and `T11` use texts whose single CJK tokens cannot match across users, so
they would pass with the space predicate removed from `keyword_search`
(`core/tests/test_core_store.py:45-51`, `:100-111`).

**The ruler and the dense decision.** `eval/ruler/` measures evidence recall on
LoCoMo-Refined through the real `/add` and `/search`, by turn id. It holds out
five conversations behind an `O_EXCL` ledger that allows each declared version
one run, with the switch-on gates fixed in code as constants
(`eval/ruler/split.py:92-101`, `:119-169`, `:188`, `:217-233`). The data is
never committed and no result file is, so every figure in `METHODS.md` and
`eval/ruler/README.md`, including the locked comparison, is a documentation
claim at this pin. The answering models and judge there are stand-ins, as
`METHODS.md:114-116` says.

Before trusting it as a memory, I would want a test that a reused
`request_id` with different content is reported, a test of neighbours with the
dense path on, and a positive control in the contract isolation test.

## 11. For Your Own Build

### Steal

- **Record the index's write-time settings in the database and refuse to start
  on a mismatch.** A tokenizer change otherwise loses recall silently.
- **Bump a change counter in the same transaction as each write** and have any
  in-memory index read the counters before use. A wipe bumps an epoch that
  never goes back.
- **Fix the decision rule and its thresholds in code before opening the
  held-out set,** and make the claim an exclusive file create so it cannot be
  rerun quietly.
- **Index the event time's spellings beside the text** so "in May 2023" finds a
  turn whose text never says it.
- **Write an isolation eval with a shared marker and a non-empty control.**

### Avoid

- **A soft-delete flag every reader honours and no writer sets.** It reads as a
  correction path and is not one.
- **A neighbour expansion that runs after the cut.** Expand inside the
  candidate budget, or it disappears exactly when the list is full.
- **An idempotency key that drops a changed payload with a 200.** Store a
  content hash beside the key and refuse a mismatch.

### Fit

This is a contest entry built to one contract, and at that size it is careful
work: one SQLite file, one worker, one provider key. It suits someone
implementing the same Add/Search contract, or wanting a transplantable
verbatim-turn retriever with sound operational guards. It is the wrong base for
any memory a user must be able to correct or delete, for more than one client
sharing a deployment, or for anything an agent writes on its own behalf. None
of that is in scope for the design, and it would have to be built rather than
configured.

## 12. Open Questions

- Was the neighbour switch meant to contribute under the submitted dense
  configuration, given that it can only fill slots the hits leave?
- Does the second consumer the core is written for, a conversation-log library,
  set `valid` and call `replace_space_snapshot`, and will it ship here?
- Should a reused `request_id` with different content be refused rather than
  acknowledged?
- Will the ruler's locked-run outputs be committed in an id-only form, so the
  `METHODS.md` figures can be recomputed?

## Appendix: File Index

- **Storage and schema:** `core/db.py` (`TABLES`, `Database`, `wipe`,
  `bump_generation`), `core/models.py` (`Record`, `SearchHit`),
  `core/write_settings.py`.
- **Write path:** `app/main.py` (`add`, `normalize_message`,
  `content_batch_key`), `core/engine.py` (`Core.write`,
  `_compute_vectors_for`), `core/store.py` (`write`, `_insert`,
  `_next_turn_index`).
- **Retrieval path:** `core/store.py` (`keyword_search`, `fts_query`,
  `neighbors`), `core/recall.py`, `core/rerank.py`, `core/dense_index.py`,
  `core/engine.py` (`search`, `enrich`, `_group_by_session`).
- **Context assembly:** `app/main.py` (`search`, `_render`).
- **API and configuration:** `app/main.py`, `app/auth.py`, `app/config.py`,
  `app/models.py`, `Dockerfile`, `.env.example`.
- **Operations:** `scripts/wipe.py`, `scripts/backfill_vectors.py`,
  `scripts/verify_deploy.py`.
- **Tests and evals:** `tests/test_contract.py`, `tests/test_core_is_clean.py`,
  `core/tests/test_core_neighbors.py`, `core/tests/test_core_store.py`,
  `eval/local_load/test_concurrent_isolation.py`, `eval/ruler/split.py`,
  `eval/ruler/README.md`, `METHODS.md`.

### Recorded searches

Checked against the checkout at the pinned revision, from the tree root. Each
pattern was first run against a term it ought to match.

- `git ls-files | grep -i -c -E '(^|/)security'` — 0; control `git ls-files | grep -i -c -E '(^|/)licen'` — 1.
- `git grep -n -E '@app\.(delete|put|patch)'` — no match; control `git grep -c -E '@app\.(get|post)' -- app` — 3 in `app/main.py`.
- `git grep -n -E 'valid=False' -- ':!core/tests' ':!tests'` — no match; the two hits are `core/tests/test_core_neighbors.py:36` and `core/tests/test_write_time_embedding.py:738`.
- `git grep -n -E 'replace_space_snapshot\(|replace_snapshot\(' -- app scripts eval` — no match; control `git grep -c -E 'core\.write\(|\.write\(records' -- app` — 1.
- `git grep -n -E 'core_vectors' -- core/store.py` — no match, so `replace_snapshot` deletes no vector; control `git grep -c -E 'core_vectors' -- core/db.py` — 2.
- `git grep -n -i -E 'audit|event_log|history' -- core app` — two test strings in `core/tests/test_keyword_english.py`; no table or writer.
- `git grep -n -E 'compare_digest'` — no match; control `git grep -c -E 'api_key' -- app/auth.py` — 7.
- `git grep -n -i -E 'arxiv|bibtex|@article|doi\.org|CITATION'` — one hit, the LoCoMo paper in `THIRD_PARTY_NOTICES.md:112`; no paper of this project.
- `git ls-files | grep -i -E 'result|rows_|report_.*json|\.jsonl$|picks\.json|spend\.json'` — no result file; control `git ls-files | grep -c -i -E 'ruler'` — 58.
- `grep -c -i -E 'pytest' .github/workflows/public-gate.yml` — 0; control `grep -c -i -E 'public_gate' .github/workflows/public-gate.yml` — 11.
- `git diff --stat 89fcdbb85f7cb28df5a8a956f70c617a0797e1bb HEAD` — `README.md`, one PNG under `docs/`, `scripts/verify_deploy.py`, `tools/public_gate.config.json`; nothing under `core/` or `app/`.

## History

**2026-12-15** — [`2e56bdbc9908b3798b08fde87f03a17ef9e4bc7a`](https://github.com/lilysttail/Resurface/commit/2e56bdbc9908b3798b08fde87f03a17ef9e4bc7a) — first report, at the "Update to version 6" commit dated 19 November 2026, whose service code equals the `submission-1` tag. Two marks, `scope_enforced` and `negative_eval` ([section 10](#10-tests-evals-and-benchmarks)). Screened before reading: two `conftest.py` files with build-time execution, not run, and three unpinned dependency surfaces; no SECURITY.md. Read only; nothing installed, built or run.
