---
title: "Goolux"
eyebrow: "Local coding assistant"
description: "A coding harness checks for a successful save before answering and mixes relevant facts with recent ones across four scopes."
root: ../..
page_kind: system
source_name: "Xnett-Dev/goolux"
source_url: https://github.com/Xnett-Dev/goolux
archive_name: "Xnett-Dev--goolux"
revision: ba8bb80920237a06f21dfaf0f2f4bb1f6fd4d863
revision_url: https://github.com/Xnett-Dev/goolux/commit/ba8bb80920237a06f21dfaf0f2f4bb1f6fd4d863
analyzed_at: 2026-12-30
licence: "Apache-2.0"
size: "495 tracked files. The 74 Python files under src/ total 14,143 lines."
activity: "28 commits under 2 author names from 23 to 30 December 2026."
tests: "393 Python test functions under tests/. I read the memory cases without running them."
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "saved facts | src/xnloom/server/runtime.py:943-956, src/xnloom/memory/engine.py:52-59 and :100-140 | Harness._prepare binds the assistant, workspace and session. Memory._where admits user facts plus matching scope pairs on lexical, vector and recency reads and during indexing | tests/test_knowledge.py:24-32 and tests/test_release_guards.py:15-42"
  audit_log: "saved facts | src/xnloom/tools/knowledge.py:106-112, src/xnloom/server/runtime.py:124-158 and :529-530 and :962, src/xnloom/sessions/store.py:305-318 | After an assistant save, memory_saved appends the fact id, key and scope to the numbered task events. Session removal cascades to events. Direct API mutations are outside this log | tests/test_knowledge.py:43-52"
  negative_eval: "saved facts | tests/test_knowledge.py:24-32 | test_memory_stays_in_its_scope requires exactly the PostgreSQL result for w1 and excludes SQLite from the populated prompt while requiring two used ids | tests/test_knowledge.py:24-32"
stack_storage: "sqlite"
stack_retrieval: "lexical, vector"
stack_source: "reviewed"
matrix:
  memory_unit: "Short keyed fact with one scope and a source"
  storage: "SQLite memory rows, external-content FTS5 and optional float vectors"
  retrieval: "Prefix BM25 and cosine fused by rank, then recent facts fill spare prompt space"
  write: "Synchronous remember tool, manual add or JSON import"
  update_delete: "Replace by scoped key or identical content, edit or delete by id, clean up by session or workspace"
  scoping: "All user facts plus matching assistant, workspace and session. Omitted scope means user"
  integration: "Harness system prompt, search_memory and remember, HTTP, CLI and Memory page"
  background: "Search embeds up to 200 eligible facts on demand"
  trust: "Source and optional task id. Assistant saves append an event tied to the task"
  strengths: "One retry when a requested save was skipped, then a visible warning if unsuccessful"
  risks: "A successful write to the wrong scope satisfies the check. Recent unrelated facts can enter the prompt"
---

## 1. Executive Summary

Goolux is a local coding assistant that carries short facts between sessions. When a user asks it to remember something, the harness can catch a model that answers without saving and give it another turn. Any successful `remember` call satisfies that check, even one that saved the wrong preference or made a project rule apply everywhere.

The [product site](https://goolux.ai/) gives the example of remembering a project's test runner. In standalone mode the learning mechanism is explicit storage and recall. The monitor reports the learning worker as off (`src/xnloom/server/activity.py:93-94,159`). A [connected harness](https://goolux.ai/docs/memory/) manages its own memory.

## 2. Mental Model

Suppose you use pytest by default but run tox in one project. Saving both under `test runner` works because each scope owns its key. Both facts qualify inside the project. The automatic prompt drops the scope labels, so the model can see two different answers with the same heading.

A successful save makes a fact immediately eligible. A correction in the same scope replaces the text. Deleting the project fact leaves the general preference eligible again. The same rule applies to facts written by the assistant and by a person.

```mermaid
%% caption: A project preference can coexist with a general one. The automatic prompt loses the distinction that the search tool preserves.
flowchart TD
    A["Save test runner"] --> B{"Chosen scope"}
    B -->|User or omitted| C["All projects<br/>pytest"]
    B -->|Workspace| D["Project A<br/>tox"]
    C --> E["Ask in project A"]
    D --> E
    E --> F["Both facts eligible"]
    F --> G["Automatic prompt<br/>if both fit"]
    F --> H["Explicit search<br/>if both match"]
    G --> I["Two test runner lines<br/>without scope"]
    H --> J["Each result keeps<br/>scope and source"]
```

## 3. Architecture

The Linux packages put a Python harness behind terminal, desktop and browser clients. Install the distribution package, run `goolux setup` and select a model for chat. A local model server suffices for offline use. The standalone fact store and word search need SQLite with FTS5 and require no provider key.

`Harness` opens `xnloom.db` under the data directory. One connection uses WAL, autocommit and a reentrant lock. The store backs up an existing version before migrating it. Operators can inspect the rows with SQLite or export facts as JSON (`src/xnloom/server/runtime.py:260`, `src/xnloom/sessions/store.py:71-103`).

## 4. Essential Implementation Paths

Paths in this table start at `src/xnloom/`.

| Operation | Follow the call |
| --- | --- |
| Save from chat | `server/runtime.py` → `_Host.call_tool` → `tools/registry.py` → `tools/knowledge.py` → `remember` → `memory/engine.py` → `Memory.save` |
| Check the answer | `harness/loop.py:561-565,674-682` records tool outcomes and acts on `_Host.before_answer` in `server/runtime.py:233-248` |
| Prepare a turn | `Harness._prepare` binds scope and calls `Memory.for_prompt`. The system prompt receives text and the task's context event receives ids (`server/runtime.py:943-1003`) |
| Search on demand | `tools/knowledge.py:101-103` calls `Memory.search` with the run's scope. `Memory.index` and `providers/embeddings.py` supply optional vectors |
| Change a fact | `server/app.py:1197-1204` maps HTTP requests to `save`, `load`, `edit` and `delete`. Triggers in `sessions/store.py:30-37` maintain the word index |

## 5. Memory Data Model

Each `memory` row has a UUID and a unique `(scope, scope_id, key)`. User scope uses an empty id and spans the local store. The other ids come from the assistant name, workspace id or session id. These are alternative ways to qualify for recall. An assistant fact follows that assistant across workspaces.

`source` distinguishes user, assistant and import. A manual edit sets it to `user` but retains the prior `task_id`, so that task can explain the original write without explaining the displayed text. `created_at` and `updated_at` date the row. The schema has no separate validity interval or state that withholds an unverified assertion.

## 6. Retrieval Mechanics

`Memory._where` builds one SQL disjunction for word search, indexing, vector scoring and newest-first reads. The management view uses `all()` across scopes. The scope mark covers what the assistant retrieves (`src/xnloom/memory/engine.py:52-59,100-156`).

1. `_words` takes up to 24 lowercased words of at least 2 characters. FTS5 matches any prefix and weights key and content 3 to 1. An empty token list goes straight to recency.
2. With `embedding_model` configured, search first embeds up to 200 eligible rows with missing or mismatched vectors. It compares the first 2,000 query characters against matching-model vectors in Python. Cosine must exceed 0.45. A `ProviderError` leaves word search available.
3. Each ranked list contributes up to 3 times the requested limit. The sum of `1 / (30 + zero_based_rank)` per id determines the order. The tool defaults to 8 results.
4. `for_prompt` takes 12 search results followed by up to 12 recent rows, deduplicating by id. Even a query with zero matches can supply facts. A line that exceeds the remaining character budget is skipped, so a shorter, unrelated fact can take its place.

The budget is the smaller of 2,400 characters and a quarter of the harness's calculated room. A valid 4,000-character value can therefore be searchable yet never fit automatically. The harness counts selected lines toward `uses` before the model answers. Changes to this block also change the prompt prefix before the conversation.

## 7. Write Mechanics

`Memory.save` collapses key whitespace, clips the key to 120 characters, checks length and rejects common credential shapes. Within the selected scope it looks up a matching key **or** identical content. Saving the same text under a new key can rename the existing row. Both update paths clear its vector (`src/xnloom/memory/engine.py:61-95`).

The tool waits for the database write. The FTS triggers make the text searchable at commit. Search pays the embedding cost before returning, including any backlog it takes from that 200-row batch. I found no periodic pass rewriting the store. Even a prompt read writes the use counter, and the general `AFTER UPDATE` trigger reindexes the text on that change.

The lookup and write are separate operations. Two clients can both observe a missing key before either inserts. The unique constraint prevents duplicate keys but a competing insert can fail. The store's `atomic` helper would cover both steps if used here.

## 8. Agent Integration

For a top-level request matching English or Norwegian save phrases, `_Host.before_answer` examines `run.used`. With the tool available and no attempt, it discards the proposed answer and asks the model once to save. A failed call counts as an attempt. If no call executed successfully, the harness appends a warning to the answer, which can retain the model's own claim of success.

This check runs after any outstanding test reminder. It compares tool name and execution status. It never compares the requested content or destination with the stored row (`src/xnloom/memory/engine.py:29-36`, `src/xnloom/server/runtime.py:233-248`). Setting session `memory` to false removes both tools and skips automatic recall.

The Memory page groups facts by scope, but its add form sends just key and content. So does `goolux memory add`. Both land in user scope. The assistant can specify `workspace` through `remember`, and the HTTP endpoint accepts an explicit scope and id (`ui/src/pages/Memory.tsx`, `src/xnloom/cli/main.py:528-546`, `src/xnloom/server/app.py:1201`).

## 9. Reliability, Safety, and Trust

**The save event belongs to the task.** After a successful assistant write, `remember` emits `memory_saved` with id, key and scope. `Harness.event` calls `Store.add_event` to append a numbered, timestamped row. That earns the mutation audit mark for assistant saves. The event follows the write in a separate transaction and direct HTTP edits and deletes bypass it.

Deleting the originating session cascades through tasks to events. A workspace fact can outlive that evidence. Conversely, deleting a fact leaves the conversation and prior backups separate. Session and workspace deletion remove their own scoped facts explicitly (`src/xnloom/sessions/store.py:21-37,305-318`, `src/xnloom/server/app.py:527-533,908-911`).

**Forgetting removes a row.** Import can restore the deleted text under a fresh id. The delete path keeps no rejected value to block it. The editor operates after admission and `Policy.decide` allows memory tools before consulting the workspace mode. The prompt describes facts as information, but a person need not approve them (`src/xnloom/permissions/policy.py:46-54`).

**Embedding can send saved text to a provider.** A search can send eligible keys and values for indexing as well as the query. `Harness._embed` checks the global or assistant local-only constraint before making the request. The test substitutes a recording embedder and checks its inputs (`tests/test_release_guards.py:15-42`).

## 10. Tests, Evals, and Benchmarks

I read the tests and recomputed counts from committed trial data. I did not run Goolux, its tests or its benchmarks.

- `tests/test_knowledge.py:24-32` saves two database choices and a general language preference. Searching workspace 1 must return exactly PostgreSQL. The prompt must contain PostgreSQL, exclude SQLite and use 2 ids. Returning nothing fails.
- Lines 43–72 script a premature confirmation, a successful retry, a refusal and a disabled session. The successful case inspects the next session's actual system message. Lines 75–99 check replacement, deletion, reimport and lexical fallback during an embedding outage.
- [The development comparison](https://github.com/Xnett-Dev/goolux/blob/ba8bb80920237a06f21dfaf0f2f4bb1f6fd4d863/docs/harness-comparison.md) reports 3/3 for xnloom on `memory-across-sessions`. In `evals/run.py:165-166,457-458,556-563` a new session must answer with a string containing `kestrel`. A recent fact alone can pass. The judge cannot distinguish a ranking win from recency.
- I counted 18/18 and 22/24 Goolux passes in the [published comparisons](https://goolux.ai/benchmarks/) from `docs/benchmarks/{a8,extended}/trials.json`. Neither case list includes the cross-session task. The extended suite's `conversation` checks a follow-up within one session. I found no accompanying memory paper cited in the tree.

A more discriminating case would bury the requested fact under 12 newer distractors, then ask from a fresh session. Check the selected ids before grading the answer.

## 11. For Your Own Build

### Steal

Check claimed saves against tool outcomes before releasing the answer. Give the model one chance to correct an omission. Test the next prompt as well as the immediate reply.

### Avoid

For a project-specific request, require the returned scope and id to match the intended destination. Carry those labels into automatic context and define which value wins when the same key appears twice.

### Fit

This fits one developer with a modest set of preferences and a local model. A team needing durable change attribution across staff departures would have to maintain a history independent of chat retention. A large collection would also put a full scoped vector scan on the interactive path.

## 12. Open Questions

- How often does a model choose the right test runner when both scopes supply a value and neither line identifies its scope?
- What is the first-turn delay after switching embedding models with more than 200 eligible facts?

## Appendix: File Index

| Concern | Files |
| --- | --- |
| Store and recovery | `src/xnloom/sessions/store.py`, `src/xnloom/care.py`, `tests/test_care.py` |
| Facts and embeddings | `src/xnloom/memory/engine.py`, `src/xnloom/providers/embeddings.py` |
| Answer and tool checks | `src/xnloom/harness/loop.py`, `src/xnloom/server/runtime.py`, `src/xnloom/tools/knowledge.py`, `src/xnloom/permissions/policy.py` |
| Management and monitor | `src/xnloom/server/app.py`, `src/xnloom/server/activity.py`, `src/xnloom/cli/main.py`, `ui/src/pages/Memory.tsx` |
| Evaluation | `tests/test_knowledge.py`, `tests/test_release_guards.py`, `evals/run.py`, `bench/run.py`, `bench/adapters/goolux.py` |

### Recorded Searches

```sh
git grep -inE 'tombstone|valid_(from|to)|supersed|memory_(audit|event|history|review|pending|reject)|reject(ed)?_value|trust_state|learning.worker|memory_saved|DELETE FROM memory|Memory[(]'
git grep -inE 'INSERT INTO events|DELETE FROM events|UPDATE events|memory[._](save|edit|delete|load|index)|remember[(]'
git grep -inE 'audit|tombstone|validity|valid_until|expires_at|pending|approv' | grep -iE 'memor(y|ies)|fact|knowledge'
git grep -inE 'memory-across-sessions|kestrel'
git grep -liE 'arxiv|bibtex|@article|@misc|citation|doi[.:/]'
```

## History

**2026-12-30** — [`ba8bb80920237a06f21dfaf0f2f4bb1f6fd4d863`](https://github.com/Xnett-Dev/goolux/commit/ba8bb80920237a06f21dfaf0f2f4bb1f6fd4d863) — Initial reading. [Scoped retrieval](#6-retrieval-mechanics), [assistant save events](#9-reliability-safety-and-trust) and a [populated exclusion test](#10-tests-evals-and-benchmarks) earn marks. I screened the checkout before reading it and found 0 auto-run surfaces, 2 build-time execution points, 2 unpinned dependency surfaces and 7 files inside the cooldown. I installed and ran nothing from Goolux.
