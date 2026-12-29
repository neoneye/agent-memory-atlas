---
title: "memv"
eyebrow: "Store only what you failed to predict"
description: "A Python library asks a model what it failed to predict about a conversation and stores the answers as bitemporal statements."
root: ../..
page_kind: system
source_name: "vstorm-co/memv"
source_url: https://github.com/vstorm-co/memv
archive_name: "vstorm-co--memv"
revision: 21891376f0bf58c8523895c1bebe29df49125677
revision_url: https://github.com/vstorm-co/memv/commit/21891376f0bf58c8523895c1bebe29df49125677
analyzed_at: 2026-12-29
licence: "MIT"
size: "11,950 lines of Python in 84 files: 6,008 under src/memv, 3,759 in tests, 1,040 in the LongMemEval harness and 1,143 in examples; package memvee 0.1.2"
activity: "62 commits on main by five author names, 6 January – 1 September 2026; the last change under src/ merged on 21 July 2026, and the pinned commit edits three documentation files"
tests: "244 test functions in 15 files. CI requests SQLite and Postgres on Python 3.10 to 3.13. The retriever fixture skips without sqlite-vec. End-to-end tests use SQLite. I did not run them."
capabilities: "bitemporal, negative_eval, scope_enforced"
capability_evidence:
  bitemporal: "knowledge retrieval — event time and transaction time stored in separate columns and filtered separately | src/memv/retrieval/retriever.py:118 and :125-140 `_passes_temporal_filter`, src/memv/storage/sqlite/_knowledge.py:16-35, src/memv/memory/_pipeline.py:168-176 and :201-209 | `semantic_knowledge` stores `valid_at` and `invalid_at` for when a statement is true, written by the extraction pipeline from the model's output or parsed from its `temporal_info`, and `created_at` and `expired_at` for when the store recorded and stopped believing it, written by supersession and `invalidate_knowledge`. `retrieve(..., at_time=…, include_expired=…)` threads both to the retriever, which drops a candidate unless it `is_current()` — skipped under `include_expired` — and, when `at_time` is given, `is_valid_at(at_time)`. The filter runs in Python after the `top_k * 3` candidate cut, so an as-of query over mostly-invalid material can return fewer than `top_k`; the SQL as-of methods `get_valid_at` and `get_current` have no caller outside `tests/`, and no parameter queries the transaction axis as of a date | tests/test_retriever.py:108-158, tests/test_memory_e2e.py:405-435 and :524-543"
  negative_eval: "knowledge retrieval — each user gets their own statement and excludes the other | tests/test_memory_e2e.py:111-146, tests/test_text_index.py:33-41 | `test_user_isolation_e2e` processes cats for user1 and dogs for user2 through Memory, then requires each statement in its own result and forbids the other. An empty retriever fails both positive controls. The text-index fixture gives both users the same search terms and checks both ids in one result | tests/test_memory_e2e.py:111-146, tests/test_text_index.py:33-41"
  scope_enforced: "hybrid retrieval — the user id is a required argument applied inside both index searches | src/memv/retrieval/retriever.py:96-101, src/memv/storage/sqlite/_vector_index.py:79-92, src/memv/storage/sqlite/_text_index.py:70-81, src/memv/storage/postgres/_vector_index.py:30-35 | `retrieve` takes `user_id: str` with no default and passes it to `vector_index.search(…, user_id=user_id)` and `text_index.search(…, user_id=user_id)` before fusion; SQLite FTS5 and both Postgres arms apply the predicate before the `LIMIT`, and the SQLite vector arm applies it on the joined mapping table over a `top_k * 10` nearest-neighbour scan, which costs recall rather than isolation. The knowledge store's `get_current()` and `get_valid_at()` carry no `user_id` predicate and have no caller outside `tests/`; on the MCP surface the key is a tool argument the model may override | tests/test_retriever.py:84-96, tests/test_memory_e2e.py:111-146, tests/test_vector_index.py:47-55"
stack_storage: "sqlite, postgres"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "A semantic knowledge statement with valid_at, invalid_at and expired_at"
  storage: "SQLite or Postgres behind one storage layer, with vector and full-text indexes"
  retrieval: "Reciprocal rank fusion of vector and text results (FTS5 rank or Postgres ts_rank), then time filters"
  write: "Predict what the episode should contain, then extract only the prediction's gaps"
  update_delete: "Supersession sets expired_at and, when the model names the old entry, superseded_by; delete is a hard DELETE"
  scoping: "user_id is a predicate inside both index searches; the MCP tools take it as an optional argument"
  integration: "A Python library with an MCP server, a terminal dashboard, and pluggable LLM and embedding adapters"
  background: "Extraction on process or flush, or as a background task at a message threshold; a LongMemEval harness with checkpointing and ablation presets"
  trust: "No status field; validity and expiry carry the epistemic weight instead"
  strengths: "Calibration against the transcript, with separate validity and expiry checks"
  risks: "Episode time advances before extraction succeeds. Expired vectors can suppress learning the same fact again"
---

## 1. Executive Summary

memv is a Python memory library that asks a model to predict an episode from
prior knowledge and extract what the prediction missed. Comparing the guess
with the transcript gives the model a reference point. A failed extraction
can leave a saved episode that the next processing pass skips.

The extractor credits Nemori ([arXiv:2508.03341](https://arxiv.org/abs/2508.03341),
submitted 5 August 2025). The ablations in [table 5](https://arxiv.org/pdf/2508.03341#page=8)
evaluate Nemori. The memv benchmark records a baseline for its own implementation
([section 10](#10-tests-evals-and-benchmarks)).

Both extraction prompts include original messages. The generated narrative
helps retrieve prior knowledge and select episodes to merge. A generated
title also reaches the cold-start prompt directly and shapes the prediction
on subsequent calls. The model can therefore act on a mistaken summary
even though the transcript is available (`src/memv/memory/_pipeline.py:156-160`,
`src/memv/processing/extraction.py:67-73`, `:117-134`).

The store is bitemporal: `valid_at` and `invalid_at` for when a statement was
true, `expired_at` for when the store stopped believing it, filtered separately
at retrieval. The filter runs in Python after fusion rather than in SQL, so an
as-of query can return fewer results than it asked for (section 6).

## 2. Mental Model

Exchanges become episodes. The episode's title is used to predict its content
from the user's existing knowledge, and the gap against the original messages
becomes knowledge statements. A statement stops being believed when a later
extraction supersedes it or a caller invalidates it, which stamps `expired_at`
and, when the model named the entry it replaces, `superseded_by`. It stops being
true in the world at `invalid_at`, which only an as-of query consults. No field
records why belief ended.

```mermaid
%% caption: saving the episode advances the next processing pass past these messages before extraction and indexing complete
flowchart TD
    A["add_exchange<br/>save both messages"] --> B["process selects messages<br/>after the latest episode"]
    B --> C["Save episode and end time"]
    C --> D["Find prior statements<br/>by title and narrative"]
    D -->|matches| E["Predict from title<br/>and prior statements"]
    D -->|empty| F["Cold start<br/>title and transcript"]
    E --> G["Compare prediction<br/>with transcript"]
    F --> H{"Confidence at least 0.7?"}
    G --> H
    H -->|yes| I{"Near duplicate?<br/>Includes expired vectors"}
    H -->|no| J["Skip statement"]
    I -->|yes| J
    I -->|no| K["For updates, expire<br/>the matched predecessor"]
    K --> L["Save statement, then<br/>vector and text entries"]
    L --> M["Search each index by user<br/>and fuse by rank"]
    M --> N["Filter expiry and optional<br/>event time, then take top k"]
```

## 3. Architecture

`src/memv/` splits into `processing` (segmentation, episodes, extraction,
prompts, temporal parsing), `memory` (the public API, the pipeline, task
management), `storage` (SQLite and Postgres), `retrieval`, `embeddings`, `llm`,
`mcp`, `dashboard`, `cache`, `models`, `protocols` and `config`.

`protocols.py` defines `LLMClient` and the embedding interface, and the adapters
are separate — `OpenAIEmbedAdapter`, Voyage, Cohere and fastembed embedders, and
`PydanticAIAdapter("openai:gpt-4o-mini")` — so the model choices are constructor
arguments rather than configuration sprawl. The README's quick start constructs
both adapters explicitly.

SQLite runs on `sqlite-vec` and FTS5; Postgres on pgvector and `tsvector`. Both
keep the knowledge rows, a vector index and a text index as separate tables with
their own `user_id` columns. `notes/` holds the project's plan and progress log,
including the one benchmark result (section 10).

## 4. Essential Implementation Paths

**Extract** — `src/memv/processing/extraction.py` (the Nemori credit `:1-6`,
`PredictCalibrateExtractor` and its flow `:34-47`, `extract` `:52-75`,
`_predict` `:77-95`, `_extract_gaps` `:97-137`), `src/memv/processing/prompts.py`
(`prediction_prompt`, `extraction_prompt_with_prediction`,
`cold_start_extraction_prompt`).

**Store and supersede** — `src/memv/memory/_pipeline.py` (`_process_episode`
`:135-219`, `_handle_supersedes` `:229-253`, the vector fallback `:255-265`),
`src/memv/storage/sqlite/_knowledge.py` (`invalidate` `:130-138`,
`invalidate_with_successor` `:140-148`).

**Retrieve** — `src/memv/retrieval/retriever.py` (`_search_knowledge`
`:86-123`, `_passes_temporal_filter` `:125-140`), the user predicates in
`src/memv/storage/sqlite/_vector_index.py:79-92` and
`src/memv/storage/sqlite/_text_index.py:70-81`.

**Guard the interval** — `src/memv/models.py` (`KnowledgeInput.check_temporal_range`
`:123-127`, the validity checks `:64`, `:100`).

## 5. Memory Data Model

`semantic_knowledge` carries a `statement`, a `user_id`, a `source_episode_id`
that is null for injected knowledge, an `importance_score` holding the
extractor's confidence, and five time and lineage columns:

- `valid_at` / `invalid_at` — when the statement was true in the world, from
  the model's ISO output or parsed from its `temporal_info` by
  `backfill_temporal_fields`.
- `created_at` / `expired_at` — when the store recorded it and when it stopped
  believing it.
- `superseded_by` — the successor's id, written only when the extractor names the
  superseded entry by its index.

That separation is what the `bitemporal` mark certifies: "what was true on this
date" and "what does the store believe" are different questions. The transaction
axis is a switch rather than a query: `include_expired` admits everything ever
recorded, and no parameter asks what the store believed on a given date.

The knowledge store carries the as-of predicate in SQL
(`src/memv/storage/sqlite/_knowledge.py:75-93`, the Postgres twin at
`src/memv/storage/postgres/_knowledge.py:64-86`). Its `get_valid_at` and
`get_current` have no caller outside `tests/` and no `user_id` predicate. The
read that runs is the Python filter in section 6.

`KnowledgeInput.check_temporal_range` rejects `invalid_at <= valid_at`
(`src/memv/models.py:123-127`), and `KnowledgeInput` is the direct-injection
model. The extraction path builds `SemanticKnowledge` from `ExtractedKnowledge`,
and neither carries the check, so an inverted interval from the model or from the
backfill parser is stored (`src/memv/memory/_pipeline.py:168-176`, `:201-209`).

There is no status enum and no tombstone. The extractor types each statement
`new`, `update` or `contradiction` (`src/memv/models.py:147-156`); the pipeline
uses the type to trigger supersession and does not store it. So a row records
when belief ended and, on one of the two supersession paths, what replaced it,
but not whether it was superseded or refuted.

## 6. Retrieval Mechanics

The two indexes apply `user_id` before returning matches. SQLite orders FTS5
hits by `rank`. Postgres uses English `plainto_tsquery` and orders by `ts_rank`
(`src/memv/storage/sqlite/_text_index.py:64-81`,
`src/memv/storage/postgres/_text_index.py:25-38`). The retriever combines
the lists by reciprocal rank with `k = 60` and default vector weight 0.5
(`src/memv/retrieval/retriever.py:96-104`, `:142-170`).

SQLite's vector search asks sqlite-vec for 10 times the requested arm size
and filters on the joined user mapping. Other users' nearer vectors can crowd
out a user's own statements before that filter. Postgres puts the user predicate
in the nearest-neighbour query (`src/memv/storage/sqlite/_vector_index.py:79-92`,
`src/memv/storage/postgres/_vector_index.py:30-35`).

Time is filtered after ranking, in Python. Each fused candidate from the
`top_k * 3` per arm is fetched by id and dropped unless it is current — skipped
under `include_expired` — and, when `at_time` is given, valid at that moment
(`src/memv/retrieval/retriever.py:106-140`). So an as-of query over a history of
mostly superseded statements returns fewer than `top_k`, and returns nothing when
the valid statements sit below the candidate cut.

Without `at_time`, the event-time check is skipped: a statement whose
`invalid_at` has passed is returned as long as nothing expired it. The MCP
`search_memory` tool passes neither `at_time` nor `include_expired`
(`src/memv/mcp/server.py:31-35`), so as-of retrieval is a library feature.

`result.to_prompt()` returns a block formatted for injection rather than a row
list, which stops every caller inventing a serialisation
(`src/memv/models.py:135-144`).

## 7. Write Mechanics

`add_exchange` waits for 2 message writes. Knowledge becomes searchable after
`process` or `flush` runs extraction and writes the indexes. Automatic processing
defaults off. When enabled it schedules work at 10 buffered messages by default
(`src/memv/memory/_api.py:31-73`, `src/memv/config.py:27-32`).

**The episode doubles as a completion marker.** Each pass loads the user's
messages and episodes and selects `sent_at > max(end_time)`. SQLite commits
the episode before retrieval, extraction or indexing. If extraction raises,
both a retry and startup buffer recovery skip the saved episode's messages.
The transcript survives. A caller with the messages can submit them explicitly
through `Memory.process_messages` (`src/memv/memory/_pipeline.py:45-53`, `:152-166`,
`src/memv/storage/sqlite/_episodes.py:16-30`,
`src/memv/memory/_task_manager.py:24-37`, `src/memv/memory/memory.py:263-276`).

Up to 10 episodes run concurrently. Each retrieves independently, so 2 can
read the same knowledge before either writes. With merging enabled by default,
candidate selection embeds the existing episodes for each incoming episode
(`src/memv/memory/_pipeline.py:61-70`, `:143-159`,
`src/memv/processing/episode_merger.py:75-86`).

With no existing knowledge the prediction is empty, and a separate prompt
extracts from the episode title and the original messages
(`src/memv/processing/extraction.py:87-90`, `:117-124`). The empty case is
handled by name rather than by comparing against an empty prediction.

After deduplication, an `update` or `contradiction` attempts to expire a row before
the new one is stored. When the model names the superseded entry by its index in
the numbered list it was shown, `invalidate_with_successor` sets `expired_at` and
`superseded_by`. Otherwise the user's nearest vector at similarity 0.7 or above is
expired with no successor recorded (`src/memv/memory/_pipeline.py:229-265`). The
index retains expired rows. When one is nearest, the `AND expired_at IS NULL`
guard turns the update into a no-op and the current row stays current.

The near-duplicate check runs before supersession, against the same index, and
`invalidate` never removes a vector. With dedup on, which is the default, a
statement matching an expired one at 0.8 is skipped. This can suppress a true
return to an old value.
Direct injection checks the same index (`src/memv/memory/_api.py:206-210`).
Both backends use `1 / (1 + L2 distance)`, so the default cutoff includes
distances through 0.25 (`src/memv/storage/postgres/_vector_index.py:47-72`,
`src/memv/storage/sqlite/_vector_index.py:110-158`). The pipeline checks this
before it reads even an explicit `supersedes` index
(`src/memv/config.py:43-44`, `src/memv/memory/_pipeline.py:193-199`).
`delete_knowledge` removes both index entries and lifts that
(`src/memv/memory/_api.py:178-186`). The dashboard's knowledge delete removes
only the row, so its vector goes on suppressing re-extraction
(`src/memv/dashboard/app.py:394-396`). The 5 end-to-end supersession cases run with dedup off
(`tests/test_memory_e2e.py:644-887`).

## 8. Agent Integration

A Python library first — `uv add memvee` — with `async with memory:` as the
lifecycle and `await memory.process(...)` as the explicit extraction trigger, so
by default the cost is visible in the calling code.

The MCP server registers five tools — `search_memory`, `add_memory`,
`add_conversation`, `list_memories` and `delete_memory` — and each takes an
optional `user_id` that overrides the server's default
(`src/memv/mcp/server.py:146-215`). The scope key is an argument the model fills,
so on this surface isolation holds against a model that does not name another
user and not against one that does; `delete_memory` checks ownership against the
same argument. `add_conversation` runs extraction inline, which its docstring
warns can take 10 to 30 seconds or more.

`python -m memv.dashboard <db_path>` opens a Textual terminal browser over a
SQLite file with delete actions, reading every user's knowledge through
`get_all()`. The library's `get_knowledge` and `invalidate_knowledge` take an id
and no user (`src/memv/memory/_api.py:166-175`).

## 9. Reliability, Safety, and Trust

**Three marks: bitemporal, scope enforced and negative eval.**

**Negative eval.** Both results must be populated in `test_user_isolation_e2e`.
The cats user must get cats and exclude dogs, and the dogs user must get dogs
and exclude cats. The text-index case searches the same words for both users'
documents and requires the intended id while excluding the other
(`tests/test_memory_e2e.py:111-146`, `tests/test_text_index.py:33-41`).
The invalidation and Tokyo cases pair an empty read with a successful one
under a different time filter (`tests/test_memory_e2e.py:405-435`, `:524-543`).

**Trust state — withheld.** `expired_at` withholds a statement from the default
read, and it is a timestamp rather than a status. The `update` and
`contradiction` types trigger supersession and are then dropped, so nothing
distinguishes "expired because superseded" from "expired because refuted", which
is the distinction [cortex-engine](../cortex-engine/) makes the case for.

**Tombstone — withheld.** Supersession and invalidation are keyed on a row. The
value-keyed suppression that exists is a side effect of dedup reading an index
that expiry never prunes (section 7): it blocks re-extraction of an expired
statement with no record that anything was rejected, and it blocks a fact that
became true again as readily as one that was refuted.

**Audit log — withheld.** The README promises *Full audit trail preserved* for
contradiction handling. What exists is the retained expired row and, on the
index path, `superseded_by`. `delete_knowledge`, `clear_by_episodes` and
`clear_user` issue `DELETE`, episode merging deletes the merged episode, and the
vector fallback records no successor, so no mutation is recorded.

**Human review — withheld.** The dashboard displays and deletes after the write;
nothing waits for approval.

**Prediction error is a prompt instruction.** The pipeline checks the returned
confidence and vector distance. It accepts a high-confidence, distinct statement
without checking whether the predictor guessed it or the user said it
(`src/memv/processing/extraction.py:127-137`, `src/memv/memory/_pipeline.py:178-217`).

The notes record fact counts across two changes: rescoping the prompts to
user-specific facts took one run from 2035 statements to 441, and a segmentation
fix cut facts by 54% (`notes/PROGRESS.md:123`, `notes/PLAN.md:114`). Neither is a
count against the prediction; the extractor logs how many items each episode
yields (`src/memv/processing/extraction.py:134`), and no discard rate is recorded.
[AgentWorkingMemory](../agent-working-memory/)'s `discardRegret` — counting the
near-discards that were later accessed — is the shape that measurement would take.

## 10. Tests, Evals, and Benchmarks

**A LongMemEval harness with ablation presets and one committed result.**
`benchmarks/longmemeval/` holds `run.py`, `add.py`, `search.py`, `evaluate.py`,
`dataset.py`, `config.py` and `_checkpoint.py`. `config.py` names five presets,
among them `no_predict_calibrate`, which sets `max_statements_for_prediction=0`
to request an empty prior set. This passes zero through to both index
queries before the cold-start branch. The confidence and duplicate checks
remain enabled (`benchmarks/longmemeval/config.py:7-19`).
`benchmarks/results/` holds only `.gitkeep`.

The result is a table in `notes/PLAN.md:119-129`: a balanced 30-question run,
five per question type, on `gpt-4o-mini`, dated 7 April 2026, task-averaged
36.7%, with a failure analysis per type. Single-session preferences score 0 of 5,
and knowledge updates 3 of 5, with an off-by-one in the supersede index blamed
for falling back to vector search. The 6 rows sum to 11 correct out of 30. No
run of `no_predict_calibrate` is recorded and the raw outputs are not committed.

CI requests both SQLite and Postgres (`.github/workflows/ci.yml:45`, `:73`). The negative cases are in
section 9. The supersession tests run with dedup off, so the interaction in
section 7 is unasserted.

I inspected the fixtures and workflow. I did not run memv or LongMemEval.

## 11. For Your Own Build

### Steal

- **Decide what to store by what you failed to predict.** Ask the model what the
  episode should contain given what you already know, compare against the actual,
  keep the gap. An importance score has no reference point; a prediction error
  does.
- **Keep the transcript alongside the narrative.** Check extracted statements
  against their message spans, especially when generated titles enter a prompt.
- **Record completion after indexing.** Test a crash after the episode commit
  and check that replay restores both search arms without duplicating a statement.
- **Special-case the cold start.** With no prior knowledge there is nothing to
  predict against; name the case and give it its own prompt.
- **Separate valid time from belief time as two columns, and query both.**
  `valid_at`/`invalid_at` for when it was true, `expired_at` for when you stopped
  believing it, with an `include_expired` switch. "What was true then" and "what
  do we believe" are different questions.
- **Pair each must-not-return case with its positive control.** memv's isolation
  test asserts user A sees the statement and user B does not, and its expiry test
  is paired with the `include_expired` read that returns it.
- **Split capture from extraction.** `add_exchange` then `process` means the
  expensive pass is deferrable and its cost is visible at the call site.
- **Return something formatted for injection.** `result.to_prompt()` stops every
  caller inventing a serialisation.
- **Name the source in the module.** The Nemori credit sits in the docstring
  above the class that implements it.

### Avoid

- **Do not leave the criterion unmeasured.** Record what each predictor
  causes the extractor to omit and whether a later query needs it.
- **Do not stop at the baseline when the ablation preset exists.** The harness
  names `no_predict_calibrate`; compare its output against the baseline.
- **Do not filter by time after the candidate cut.** memv fetches `top_k * 3` per
  arm and then drops expired and out-of-interval rows, so an as-of query can
  return fewer than `top_k`, or nothing.
- **Do not let dedup read expired rows.** A superseded statement left in the
  vector index blocks the same fact from being learned again.
- **Do not validate the interval on one write path only.** `check_temporal_range`
  guards injection; the extraction path stores whatever the model and the date
  parser produce.
- **Do not discard the reason belief ended.** The extractor says `update` or
  `contradiction`; the row keeps a timestamp.
- **Do not let the model fill the scope key.** Every MCP tool takes `user_id` as
  an optional argument.

### Fit

The right choice if you are building on a Python stack, want an extraction
criterion with an argument behind it, and will measure it yourself. The
bitemporal columns are sound, and the read path's post-fusion filter and the
dedup interaction need fixing before as-of queries or corrections carry weight.
For a multi-user deployment behind MCP, the scope key has to come from the
server, not the tool call.

`processing/extraction.py` is 151 lines and reframes the storage decision; read
it whatever you build.

## 12. Open Questions

- **What fraction of exchanges survive extraction?** The rate is the design's
  central parameter and is unmeasured.
- **How does the extraction rate move with the prediction model?** Compare retained
  facts at fixed confidence and deduplication thresholds.
- **What does `no_predict_calibrate` score on the same 30 questions?** The preset
  exists; no run is recorded.
- **Is re-assertion after supersession meant to be blocked?** Dedup skips a
  statement matching an expired one, and the 5 end-to-end cases disable deduplication.

## Appendix: File Index

**Extraction** — `src/memv/processing/extraction.py` (the Nemori credit and
framing `:1-6`, `ExtractionResponse` `:28-32`, `PredictCalibrateExtractor` with
the three-stage flow and the retrieval-versus-ground-truth note `:34-47`,
`extract` `:52-75`, `_predict` `:77-95`, `_extract_gaps` `:97-137`),
`src/memv/processing/prompts.py`, `src/memv/processing/temporal.py`
(`backfill_temporal_fields`)

**Pipeline** — `src/memv/memory/_pipeline.py` (concurrent episodes `:61-70`,
`_process_episode` `:135-219`, the confidence filter `:221-227`,
`_handle_supersedes` `:229-253`, the vector fallback `:255-265`),
`src/memv/memory/_api.py` (`add_exchange` `:31-73`, `delete_knowledge`
`:178-186`), `src/memv/config.py` (dedup defaults `:43-44`)

**Bitemporal storage** — `src/memv/storage/sqlite/_knowledge.py` (`add`
`:16-35`, the as-of store methods with test-only callers `:57-96`, the
user-scoped list and count `:98-128`, `invalidate` and
`invalidate_with_successor` `:130-148`), `src/memv/storage/postgres/_knowledge.py`,
`src/memv/models.py` (the validity checks `:64`, `:100`, `check_temporal_range`
`:123-127`, `ExtractedKnowledge` `:147-156`)

**Retrieval** — `src/memv/retrieval/retriever.py` (`_search_knowledge`
`:86-123`, `_passes_temporal_filter` `:125-140`, `_rrf_fusion` `:142-170`),
`src/memv/storage/sqlite/_vector_index.py` (`search` `:75-108`),
`src/memv/storage/sqlite/_text_index.py` (`search` `:64-95`),
`src/memv/embeddings/`, `src/memv/cache.py`

**Interfaces** — `src/memv/protocols.py`, `src/memv/llm/`,
`src/memv/mcp/server.py` (the tools `:151-215`), `src/memv/dashboard/app.py`

**Tests** — `tests/test_retriever.py` (isolation `:84-96`, time `:108-158`),
`tests/test_memory_e2e.py` (isolation `:111-146`, invalidation `:405-435`,
injected interval `:524-543`, supersession `:644-887`)

**Benchmark** — `benchmarks/longmemeval/{run,add,search,evaluate,dataset,config,_checkpoint}.py`,
`benchmarks/results/` (only `.gitkeep`), `benchmarks/data/`, the baseline table
in `notes/PLAN.md:119-129`

## Appendix: Recorded Searches

Run in a full clone at the pinned revision, from the repository root.

| Claim | Check | Result at this pin |
| --- | --- | --- |
| One committed benchmark result, a table in a planning note; no raw output and no ablation run | `git ls-tree -r --name-only HEAD \| rg '^bench(mark)?s?/'`, then `rg -n -i 'task-averaged\|no_predict' notes/ benchmarks/` | The harness plus `benchmarks/results/.gitkeep` and `benchmarks/data/.gitkeep`. Among the second search's hits, `notes/PLAN.md:129` and `:434` carry the 36.7% baseline, and `no_predict_calibrate` appears only in `benchmarks/longmemeval/config.py`. |
| The SQL as-of methods have no production caller | `rg -n 'get_valid_at\|get_current\(' --type py . \| rg -v 'def '` | Seven hits, all in `tests/test_knowledge_store.py`. |
| The interval check guards injection only | `rg -n 'invalid_at <=' src/` | `src/memv/models.py:125`, inside `KnowledgeInput`. |
| Expiry never removes a vector | `rg -n 'vector_index\.delete' src/` | `src/memv/memory/_api.py:184`, in `delete_knowledge` only. |
| `superseded_by` is written on one path | `rg -n 'invalidate_with_successor\(\|\.invalidate\(' src/memv/memory` | `_pipeline.py:243` with a successor; `_pipeline.py:265` and `_api.py:175` without. |
| No extraction rate or discard count is computed | `rg -n -i 'discard\|extraction.rate\|surviv\|false.negative' src/ benchmarks/ notes/ tests/` | Three hits, all in `tests/test_memory_e2e.py` and none a rate: a docstring on the confidence filter and two comments on deletion. |
| No review state on knowledge | `rg -n -i 'pending\|approv\|review' src/` | `ProcessStatus.PENDING` on processing tasks, pending-message wording in the MCP server, and the dashboard's delete preview; nothing on `semantic_knowledge`. |
| No mutation log | `rg -n 'CREATE TABLE' src/` | `messages`, `episodes`, `semantic_knowledge` and the vector and text index tables in each backend. |
| Supersession tests run with dedup off | `rg -n 'enable_knowledge_dedup' tests/test_memory_e2e.py` | `False` at `:675`, `:725`, `:774`, `:820`, `:873`. |
| Processing resumes from episode time | `git grep -nE 'latest_end\|episodes.add\|recover_buffer_state\|process_messages\(\|transaction\(' -- '*.py'` | Pipeline and startup both use the maximum episode end. Explicit message submission bypasses that comparison. |
| Research and ablations | `git grep -inE 'arxiv\|bibtex\|@article\|@misc\|citation\|doi.org\|no_predict'` | README and concepts cite Nemori. The preset name occurs in the benchmark configuration. |
| Rejection and audit | `git grep -inE 'tombstone\|audit.log\|rejected.value\|rejection\|replay\|retry\|reprocess' -- '*.py'` | The prompts treat user rejections as preferences. I found no value veto or mutation journal. |

## History

**2026-12-29** — [`21891376f0bf58c8523895c1bebe29df49125677`](https://github.com/vstorm-co/memv/commit/21891376f0bf58c8523895c1bebe29df49125677) — Same upstream commit. All 3 marks hold. The report overstated the isolation of extraction from generated summaries, called both text rankers BM25 and assumed a shared pre-batch snapshot. [Section 7](#7-write-mechanics) traces a missed recovery case through the SQLite episode commit and the restart filter. Screened 2 Claude configuration files, 2 build-time entries and 0 floating manifests. I installed and ran nothing from memv.

**2026-09-30** — [`21891376f0bf58c8523895c1bebe29df49125677`](https://github.com/vstorm-co/memv/commit/21891376f0bf58c8523895c1bebe29df49125677) — audit at the same commit; upstream had not moved. `negative_eval` is added: `tests/test_retriever.py` and `tests/test_memory_e2e.py` assert that another user's statement, an expired one and one outside its interval are not retrieved; marks go from two to three, and the scope record's "no cross-user test" clause and its anchor are corrected. Five published claims were wrong: the licence is MIT, not Apache; the as-of SQL drawn as the read path has no caller outside tests, and retrieval filters time after fusion; the interval validator covers injection only; a 30-question LongMemEval baseline is committed in `notes/PLAN.md`; `extraction.py` is 151 lines. Added in [section 7](#7-write-mechanics): dedup reads expired vectors, so a superseded fact cannot be re-learned. Screen: two auto-run `.claude/` files, two build-time execution points; nothing installed, built or run.

**2026-09-15** — [`21891376f0bf58c8523895c1bebe29df49125677`](https://github.com/vstorm-co/memv/commit/21891376f0bf58c8523895c1bebe29df49125677) — second reading. One commit since the previous pin, a documentation change raising the stated Python requirement to 3.10 across three files; no source changed. Screened again: two auto-run findings, both contributor tooling in `.claude/` — a hook running `ruff` on edited files and a macOS notification sound, and a committed `settings.local.json` that is a personal permission allowlist rather than configuration anyone else needs; nothing fetches remote code, and nothing was installed or run. Both marks were re-tested at the producer and hold, and each now carries the evidence record it had been asserted without. The one check that could have gone the other way: the knowledge store's `get_valid_at` and `get_current` apply the temporal predicates with no user filter, and a search for their callers finds only the store's own tests. The retrieval path the library exposes filters by user inside both indexes and applies the temporal check afterwards.

**2026-08-09** — [`fd314bac28247df1149edfbf0d1f7881690ef448`](https://github.com/vstorm-co/memv/commit/fd314bac28247df1149edfbf0d1f7881690ef448) — first reading. Screened before reading; the tree was read, never installed, and the LongMemEval harness was not run.
