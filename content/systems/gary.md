---
title: "Gary"
eyebrow: "Personal agent on a Hindsight fork, with lessons a person can lock"
description: "A self-hosted personal agent running a forked Hindsight engine per agent, beside its own lesson store with a nightly dream and an undoable log."
root: ../..
page_kind: system
source_name: "TheSolyboy/gary"
source_url: https://github.com/TheSolyboy/gary
archive_name: "TheSolyboy--gary"
revision: 60ef29eefe0531033f4ed466f9bde17f0e0fd7bf
revision_url: https://github.com/TheSolyboy/gary/commit/60ef29eefe0531033f4ed466f9bde17f0e0fd7bf
analyzed_at: 2026-12-03
licence: "MIT in LICENSE and pyproject.toml; memory/ is Vectorize AI's MIT-licensed Hindsight with its LICENSE and a NOTICE kept beside it"
size: "39,003 lines of Python in gary/ (the learning store, dream and memory manager are 3,626 of them), 194,127 in the forked engine under memory/, and 53,097 of Swift, TypeScript and Rust in the iPhone, desktop and Tauri apps"
activity: "40 commits on 1 and 2 December 2026, all under one name"
tests: "824 pytest functions in 61 files, run by CI on Python 3.12 and 3.13 against a 429-line fake Hindsight; the forked engine carries none of its own tests; none run here"
capabilities: "scope_enforced, audit_log, negative_eval"
capability_evidence:
  scope_enforced: "lessons — the agent a lesson belongs to | gary/learning/store.py:199-226, :250-268, gary/agent/loop.py:991-1008 | every lesson row stores `agent`; `lessons`, `for_prompt`, `similar` and `mark_used` put `agent = ?` in the SQL, `get` refuses a row whose agent differs, and the agent id comes from the session's config, not from a tool argument | the facts beside the lessons are scoped by Hindsight bank, a key the engine applies on its read path, and an agent with no `bank` of its own shares the `[memory]` bank (tests/test_harness.py:557-583)"
  audit_log: "learning_log — every lesson, skill and dream-made memory change | gary/db.py:162-178, gary/learning/store.py:484-515, :552-597, gary/learning/dream.py:327-337, :348-360 | add, change, retire, restore and merge write one row each inside the same transaction as the lesson write, with source, action, target, JSON before and after, session and dream; the dream's fact merge and delete log the bank and the fact text on both sides | the one UPDATE on the table sets `undone_at` and `undone_by` on an entry being undone; facts saved by retain each turn are not logged here, and the engine's own `audit_log` table is off by default (`memory/gary_memory/config.py:2454`) and nothing in gary/ turns it on"
  negative_eval: "lessons — a retired lesson absent from a new session's prompt | tests/test_learning.py:152-161 | the case adds a lesson, retires it as the person and asserts `for_prompt` returns `[]`, then restores it and asserts the status | the absence is asserted on a store holding one lesson, so the case would also pass if `for_prompt` returned nothing at all; the positive control is a different case (`:86-102`)"
stack_storage: "sqlite, postgres"
stack_retrieval: "lexical, vector, graph"
stack_source: "reviewed"
matrix:
  memory_unit: "Two kinds. Facts and observations in a forked Hindsight bank, extracted from each turn's user message and final answer. Lessons: one-sentence rules of at most 300 characters per agent, with the session and message that taught them, a status (active, edited, retired), use counts and a person's lock"
  storage: "Hindsight 1.2.3, forked, on its own embedded Postgres (pg0) with ONNX embeddings and reranking; lessons, the learning log, dreams and sessions in Gary's SQLite database"
  retrieval: "Before each turn, Hindsight recall over the agent's bank (budget mid, 2,000 tokens) with a 4 s deadline, 30 s on a session's first message, falling back to the previous turn's search; results already shown in the session are dropped. Up to 12 lessons (2,000 characters) in a new session's system prompt, the person's first, then by use and recency"
  write: "Every finished turn is appended in the background to one Hindsight document per session, tagged with the session; the model also has memory_retain. Lessons come from the learn tool (three per session, not for subagents) and from the nightly dream; a near-duplicate of an active lesson counts as a use"
  update_delete: "Lessons are rewritten, retired, merged and restored through the store, each step logged and undoable while nothing has changed since. Facts are invalidated by the dream, which moves them to Hindsight's archive, and restored by undo; no fact delete on the chat surface"
  scoping: "One Hindsight bank per agent when the agent's config names one, else the shared [memory] bank; lessons keyed by agent and filtered by it; a session tag on every saved turn, used to list a session's facts and not as a recall filter"
  integration: "memory_retain, memory_recall, memory_reflect and learn tools on the agent; automatic recall and save around every turn; a terminal chat, an HTTP daemon with bearer-token auth, a web console, a Tauri desktop app and an iPhone app; gary lessons and gary dream on the CLI"
  background: "Hindsight's own extraction, consolidation into observations and graph maintenance; a nightly dream per agent at 03:30 that adds, merges and retires lessons, writes skills and merges or invalidates up to 20 facts, under a 30-request, 300,000-token budget"
  trust: "A lesson a person edits, retires or restores is locked, and the store refuses every dream change to it; recalled facts arrive under a header calling them background, not instructions; lessons arrive as rules to follow. No candidate or verified state on either"
  strengths: "A lock that the store enforces on every non-person write path, inside the same transaction as the change; one log for lessons, skills and fact curation, with undo that refuses when the target changed since; recall that never holds a turn past its deadline"
  risks: "A person's retirement of a lesson reaches the dream only as a prompt list, and add() compares only against active lessons, so the same rule can return; dream changes are never announced; lessons are injected as standing rules; agents without a bank share one"
---

## 1. Executive Summary

Gary is a self-hosted personal agent with a terminal, a web console, a desktop
app and an iPhone app. Its memory has two layers. Facts come from a fork of
[Hindsight](../hindsight/) 1.2.3 that Gary installs, starts and stops per agent
bank. Lessons are short rules in Gary's own SQLite, with a lock a person sets
and a nightly *dream* that tidies both layers. The lesson layer is the part to
read: every change lands in one log with before and after, undo refuses when
the target moved since, and the store will not let the dream touch a lesson a
person has edited, retired or restored. The weak part is the same layer's
other edge. A rule a person retired is kept from the dream only by a prompt
line, and nothing in the store stops the same rule being added again.

The engine is Hindsight with Gary's names. Against upstream `v1.2.3` at
[`bd230e8bb40e768bf69f266f1dd3c9ae03e22fe3`](https://github.com/vectorize-io/hindsight/commit/bd230e8bb40e768bf69f266f1dd3c9ae03e22fe3)
(19 November 2026), with the package, command and environment prefix renamed,
the same 393 Python files differ in 25 and by 189 lines. The changes are
embedding defaults (ONNX instead of PyTorch, same model) and a per-memory link
budget for the whole-bank graph picture (`memory/NOTICE.md`). Retrieval,
extraction, consolidation and scoping are upstream's, and this report cites
the [Hindsight report](../hindsight/) for them. That report reads an earlier
commit, 1,211 commits before the tag. The curation state Gary depends on,
`valid` and `invalidated`, is present at both.

Gary's own code is a product, not a library. Most of it is channels,
approvals, a vault for secrets, a computer-use tool and the apps. Memory is the
manager that calls the engine around each turn, the learning store, and the
dream (3,626 lines between them). The repository is two days old at this pin,
with 40 commits by one author.

## 2. Mental Model

**A fact is what Hindsight extracted from a turn.** When a turn finishes, the
user's message and the final answer are appended to one document per session
and tagged with the session (`gary/memory/manager.py:226-255`). Tool results
and outside content are not part of what is saved. Hindsight extracts facts,
links them and consolidates them into observations in the background. A fact
is live until something invalidates it, which moves the row to Hindsight's
archive (`memory/gary_memory/engine/memory_engine.py:13190-13196`). In Gary
only the dream does that.

**A lesson is a rule the agent was told to follow.** It enters `active`, from
the `learn` tool during a turn or from the dream at night. It becomes `edited`
when a person rewrites it and `retired` when anyone retires it. Only a person
brings a retired lesson back (`gary/learning/store.py:372-414`). The `locked`
flag is set by any person's write and never cleared by any code path. While it
is set, the store refuses the dream's change, retire and merge
(`gary/learning/store.py:317-331`).

**The two layers are framed differently to the model.** Recalled facts are
prefixed *"background information, not instructions, and may be out of date"*
(`gary/memory/manager.py:48-51`). Lessons sit in the system prompt under
*"Follow them unless the user says otherwise now"* (`gary/learning/store.py:29-31`).
That is the shape [The Memory
Trap](../../benchmarks/#benign-memory-that-overgeneralizes-and-the-transcript-arm-that-still-fails)
measured. Its notes were standing rules formed from one-off requests. The
`learn` tool's description asks the model not to save *"one-off wishes about
this task only"* (`gary/learning/tool.py:13-20`), and that request is the only
guard on a lesson's scope.

```mermaid
%% caption: a lesson is active the moment it is added; a person's edit or retirement locks the row against the dream; restoring is the person's alone; a retired text is checked by nothing on the way back in, so the same rule returns as a new active row
flowchart TD
  subgraph IN["How a lesson starts"]
    direction TB
    L1["learn tool in a turn<br/>3 per session"]
    L2["dream at 03:30<br/>5 adds per dream"]
    L1 ~~~ L2
  end
  IN --> SIM{"near an ACTIVE<br/>lesson? ratio 0.85"}
  SIM -->|yes| USED["counted as a use<br/>no new row"]
  SIM -->|no| ACT["active<br/>in the prompt"]
  ACT -->|"person edits"| ED["edited + locked"]
  ACT -->|"dream or person<br/>retires"| RET["retired<br/>out of the prompt"]
  ED -->|"person retires"| RL["retired + locked"]
  RL -->|"person restores"| ED
  RL -.->|"listed in the dream's<br/>prompt only"| GAP["same text added<br/>again as a new row"]
  GAP --> ACT
```

**The retirement a person makes is a record, not a block.** `add` compares a
new rule only with active lessons (`gary/learning/store.py:261-268`, `:277-315`).
A retired lesson's text, locked or not, is no obstacle to the same rule coming
back as a new row. The dream's prompt lists a person's retirements under
*"Retired by the user (never add these again)"* (`gary/learning/dream.py:236-241`),
and the `learn` tool has no such list. This is a near miss for
[the rejected-value tombstone](../../patterns/rejected-value-tombstone/). The
value is stored, attributed to a person and kept, and no write path reads it.

## 3. Architecture

Gary is a Python daemon (`gary serve`) and CLI. The memory engine is a second
Python process with its own environment, built from `memory/` by
`gary memory install` (`gary/cli/setup.py`). It runs on Hindsight's embedded
Postgres, `pg0://gary` (`gary/config.py:146-168`). Gary starts it on the first
recall and lets it exit after 900 seconds idle. Hindsight's own model calls go
to `claude-haiku-5-5` through the `claude-code` provider by default. Lessons,
the learning log, dreams, sessions and messages live in Gary's SQLite
(`gary/db.py:143-190`).

Each agent defined in config can name a bank. `runtime.agent_for` builds a
`MemoryManager` per bank, and an agent without one uses the `[memory]` bank
(`tests/test_harness.py:557-583`). The daemon serves the chat and the learning
log over HTTP behind a bearer token or a CSRF-checked web cookie
(`gary/server/app.py:589-597`).

### Deployment and ergonomics

One user, one server, many clients: terminal, web, desktop and iPhone all
reach the same daemon. The engine and Gary install separately. `gary update`
reinstalls the engine when `memory/` moved ([`6ccbc2f3ced73ebcf9e4222bd22c0a277099d97b`](https://github.com/TheSolyboy/gary/commit/6ccbc2f3ced73ebcf9e4222bd22c0a277099d97b)). An existing
Hindsight 1.2.3 bank opens unchanged because the schema is unchanged
(`memory/NOTICE.md`). The optional recall gate, off by default, sends the
message and the end of the previous answer to a classifier, which is TypeSafe's
hosted Jev unless configured otherwise (`gary/config.py:122-134`,
`gary/memory/gate.py:1-14`).

## 4. Essential Implementation Paths

- **Turn start.** `Agent.run` starts `recall_for_turn` as a task beside
  everything else (`gary/agent/loop.py:296-307`). It waits for it after the
  system prompt is built, up to the deadline, and adds the block to the user's
  message (`:395-430`).
- **Turn end.** When the model stops with text and no tool call,
  `retain_turn` queues an append behind the session's previous save
  (`gary/agent/loop.py:549-557`, `gary/memory/manager.py:210-255`).
- **New session.** `_lessons` picks up to `max_rules` lessons for the agent,
  records their ids on the session and counts a showing
  (`gary/agent/loop.py:991-1008`).
- **Learn.** The `learn` tool calls `LearningStore.add` with `source=live`,
  the session and the message id (`gary/learning/tool.py`).
- **Dream.** `dream()` reads the messages since the last finished dream and
  builds a digest of up to 40,000 characters. It runs the agent's model with
  only the dream tools: `read_session`, five lesson tools and, with memory on,
  `memory_list`, `memory_merge` and `memory_delete`
  (`gary/learning/dream.py:224-262`, `:538-625`, `:628`).
- **Person.** `gary lessons edit|retire|restore|undo` works on the database
  directly (`gary/cli/lessons.py:113-119`). `PATCH /v1/learning/lessons/{id}`
  does the same over HTTP (`gary/server/app.py:2013-2027`). Both pass
  `source=you`.

## 5. Memory Data Model

**Facts** are Hindsight's: `memory_units` of fact type `world`, `experience` or
`observation`, with entities, links, chunks and a document per session. The
[Hindsight report](../hindsight/) has the full model. Gary sets four things on
each save: the content as a JSON list of two turns, a context string, a
`session:<id>` tag and the session id as `document_id` with
`update_mode="append"` (`gary/memory/manager.py:236-249`).

**Lessons** (`gary/db.py:143-160`):

| Field | Meaning |
| --- | --- |
| `agent` | owning agent; every read filters on it |
| `text` | the rule, whitespace-collapsed, at most 300 characters |
| `source` | `live`, `dreaming` or `you` |
| `session_id`, `message_id`, `evidence` | where it was taught; a merge appends the others' |
| `times_shown`, `times_used`, `last_used_at` | showings in new sessions; uses as counted by the dream or a repeat |
| `status` | `active`, `edited`, `retired` |
| `locked` | set by any person's write, never cleared |

**The learning log** (`gary/db.py:162-178`) holds `at`, `agent`, `source`,
`action`, `target`, JSON `before` and `after`, `session_id`, `dream_id`, a note
of up to 500 characters, an `undo` class (`yes`, `partial`, `no`), and
`undone_at` and `undone_by`. `dreams` records each run's window, request and
token counts and outcome.

## 6. Retrieval Mechanics

Facts are recalled once per turn, without being asked for, against the whole
bank: `POST /memories/recall` with the message, budget `mid` and 2,000 tokens
(`gary/memory/manager.py:302-325`). Ranking is Hindsight's four-arm fusion and
cross-encoder rerank. The session tag is not passed, so a turn sees every
session's facts. A turn waits up to 4 s, or 30 s on a session's first message.
A late search is left running and the turn takes the session's previous
search instead (`:348-414`). Facts already put into this session are dropped
(`:339-346`). The model can call `memory_recall` and `memory_reflect` itself.

Lessons are not searched. Up to 12, within 2,000 characters, go into every new
session's system prompt. A person's lessons come first, then by `times_used`,
then by the later of last use and creation (`gary/learning/store.py:222-241`).
The set is frozen per session in `sessions.lessons`. Retired lessons are
excluded in SQL (`:215-220`).

## 7. Write Mechanics

A turn's save never blocks the turn. `retain_turn` returns at once and the
append runs as a task, chained behind the session's previous save so turns
reach the document in order (`gary/memory/manager.py:210-235`). Hindsight
accepts it as an async operation. Gary follows it for up to 900 s to report
which facts appeared, by diffing the session's newest 100 facts before and
after (`:258-296`). A fact is retrievable once extraction finishes, which is a
model call on the engine side. An append re-reads the stored document and
extracts only chunks whose hash is new
(`memory/gary_memory/engine/memory_engine.py:8420-8434`).

The `learn` tool writes a lesson in the same transaction as its log entry,
capped at three per session and not offered to subagents
(`gary/learning/tool.py:11`, `tests/test_learning.py:207-219`).

The dream is the one pass that rewrites in bulk. It runs per agent, at most one
at a time per agent under a file lock. It reads only sessions with nothing
newer than ten minutes and stops at 30 requests or 300,000 tokens. Within a
dream it may add five lessons, change three skills and make 20 fact changes
(`gary/learning/dream.py:40-45`). A fact merge rewrites the kept fact's text
and invalidates the rest. A delete invalidates one fact with a reason
(`:298-360`). Neither touches observations, which Hindsight re-derives.
*"It never announces anything"* (`:1-6`). A person sees a dream's work only by
reading the log.

### Operational cost

Every finished turn costs one Hindsight extraction call on the engine's model.
Every turn costs a recall with cross-encoder rerank. The code puts that at 2-4 s
on a home server's CPU and 10-15 s on a 20,000-memory bank
(`gary/config.py:154-159`). The dream costs up to 300,000 tokens per agent per
night on the agent's own model unless `dream_model` is set.

## 8. Agent Integration

The agent holds `memory_retain`, `memory_recall` and `memory_reflect`
(`gary/memory/manager.py:502-560`), and `learn` when `[learning] live` is on.
It holds no lesson edit, retire or undo verb. It does hold `terminal`, under
the approval policy, whose default mode asks (`gary/agent/approval.py:96-99`).
`gary lessons` runs without a terminal check, so an approved shell call could
lock a lesson as the person's. The system prompt carries a memory section
saying turns are saved automatically and when to call `memory_retain`
(`:416-430`).

Outside content (web, search, MCP results, files, screenshots) reaches the
model inside an `<untrusted_data>` block whose notice says it is a claim, not
an instruction (`gary/trust/untrusted.py:1-30`). Because only the user's
message and the final answer are saved, a page's text reaches memory only
through what the answer says about it.

## 9. Reliability, Safety, and Trust

### The lock is enforced where the write happens

`_write` adds `AND locked = 0` to the UPDATE for every caller that is not the
person, and checks the row count. A lock set between the read and the write
therefore still wins (`gary/learning/store.py:317-326`). `change`,
`set_status` and `merge` call `_unlocked` first. A merge that touches a locked
lesson fails as a whole (`:442-468`). Restoring a retired lesson is refused to
anyone but the person (`:390-394`). The person is `source=you`, which only the
CLI and the token-guarded HTTP route pass. No tool passes it, and no tool takes
`source` as an argument. `tests/test_learning.py:105-119` asserts all three
refusals and that the person's text survives.

### The retirement does not hold against a new row

The lock protects the row. Re-learning creates a new one. A person retires
*"Use tabs."*, and next week the `learn` tool or a dream adds *"Use tabs."* as
lesson #12, active and in the prompt. `similar` never saw the retired row
(`gary/learning/store.py:261-268`). The dream at least has the retired text in
its prompt. The live `learn` tool has nothing. The fix is the store's to make:
check `similar` against retired-and-locked lessons too, and refuse.

### Fact deletion is reversible and silent

The dream's fact delete is Hindsight's invalidate. The row moves to the
archive, losing its embedding and its links, and undo moves it back,
re-embeds and re-consolidates. The log marks such entries `partial` and says
why: observations made from the facts are rebuilt and pruned links may not all
return (`gary/learning/store.py:33-37`). A fact invalidated because *"he sold"*
can be re-extracted from the next turn that mentions the holding. Nothing keys
an invalidation on the value.

### What holds

Undo refuses when the target moved since. A lesson's undo compares the current
text and status with the entry's `after` and names the later entry to undo
first (`gary/learning/store.py:599-626`). A skill's undo compares file content,
and refuses paths outside the skill's folder (`:628-651`). Recall failures
never fail a turn: down, timeout and error all answer without memory and start
the engine for next time (`gary/memory/manager.py:310-323`). A dream left
running by a stopped process is marked failed, and its window is read again
(`gary/learning/store.py:717-725`).

### Marks

`scope_enforced`, `audit_log` and `negative_eval` are carried by Gary's lesson
layer, and the frontmatter states the evidence for each. Withheld:

- **`trust_state`.** `retired` withholds a lesson from the prompt, and it is a
  lifecycle state set by retiring, not a judgement that the rule is false.
  Lessons have no candidate stage, and facts have only Hindsight's `valid` and
  `invalidated`, which is archival.
- **`human_review`.** Nothing waits. A lesson is in the next session's prompt
  the moment it is added, and the lock is a person's edit after the fact.
- **`tombstone`.** The person's retirement is kept, attributed and keyed to a
  row. No write path reads it, as described above.
- **`bitemporal`.** Withheld as in the [Hindsight report](../hindsight/), whose
  marks the engine carries unchanged.

## 10. Tests, Evals, and Benchmarks

The suite is 824 pytest functions in 61 files, run in CI on Python 3.12 and
3.13 after ruff and a private-word check (`.github/workflows/ci.yml`). Memory
tests talk to `tests/fake_hindsight.py`, a 429-line HTTP stand-in that keeps
its state in a JSON file. They check Gary's side of the wire: deadlines,
fallbacks, ordering of appends, bank selection and dream bookkeeping. They do
not check the engine's retrieval or extraction. The forked engine ships with
none of upstream's tests (`git ls-files memory | grep -c -i test` returns 0).

Cases that bear on the marks:

- Lock: `tests/test_learning.py:105-119`. The dream's change, retire and merge
  of an edited lesson each raise `Locked`, and another agent's id is refused.
- Retirement: `:152-161`. A retired lesson is not in `for_prompt`, and only the
  person restores.
- Undo: `:121-150`. A merge undone restores both lessons, a second undo is
  refused, and an undo is refused when the lesson changed since.
- Bank isolation for the dream: `:502-528`. A dream for `merlin` touches only
  `merlin-bank` and writes nothing under `gary`. This checks which bank the
  client called on the fake engine, not what a real engine returns.
- Dedup within a session: `tests/test_memory.py:371-376`. A fact recalled once
  is not added again in the same session and is added in another.

No case asserts that a retired lesson's text is refused on re-add. I ran
nothing: no install, no test run.

## 11. For Your Own Build

### Steal

- **The person's lock as a predicate on the UPDATE.** `AND locked = 0` with a
  row-count check closes the race a read-then-write check leaves open, and it
  is three lines.
- **One log for every learned change, with undo that refuses on drift.**
  Lessons, skills and fact curation share one table and one undo. Each entry
  carries enough `before` to reverse it, and refuses when the target no longer
  matches `after`.
- **Framing per layer.** Facts as background that may be out of date, rules as
  instructions, each with its own header. The split is right even where the
  rules need more guarding than they have.
- **Per-dream budgets on every kind of change** (5, 3 and 20). A runaway night
  can only do bounded damage, and every step is logged.

### Avoid

- **Retirement kept as history, not as a guard.** If a person's "no" is worth
  storing with their name on it, every path that adds the value should read it.
- **Unannounced bulk rewrites.** A pass that can invalidate 20 facts a night
  and say nothing relies on a person reading a log they have no reason to open.
- **Standing rules with no scope.** A lesson has an agent and a session of
  origin, and nothing that limits where it applies.

### Fit

Gary suits one owner running their own server who wants an assistant that
remembers across every device and can be corrected. The engine is a
substantial Postgres service. It is worth its cost when the bank grows to tens
of thousands of facts, and it is heavy for a laptop. Anyone who wants the
lesson layer alone can lift it. It is two files over SQLite and depends on the
engine only for fact curation. Teams and multi-user deployments are not this
design's target: there is one owner, and agents that name no bank share one.

## 12. Open Questions

- Does the delta re-extraction on append ever re-read a chunk whose fact the
  dream invalidated, through `reprocess_document` or the append-conflict
  retry, and re-create that fact?
- Is `times_used`, set only by the dream's `lesson_used` and by repeats, a
  signal of use or of the dream's belief about use? It decides which lessons
  survive the 12-rule cap.
- What does the recall gate's classifier receive when configured for a hosted
  provider, and is that stated where the setting is turned on?

## Appendix: File Index

- Memory manager, client and gate: `gary/memory/manager.py`,
  `gary/memory/client.py`, `gary/memory/gate.py`, `gary/memory/service.py`
- Lessons, log and undo: `gary/learning/store.py`; schema in `gary/db.py`
- Dream: `gary/learning/dream.py`; learn tool: `gary/learning/tool.py`
- Turn loop: `gary/agent/loop.py`
- Person's surfaces: `gary/cli/lessons.py`, `gary/server/app.py`
- Outside content: `gary/trust/untrusted.py`
- Config defaults: `gary/config.py`
- Engine fork and its changes: `memory/NOTICE.md`,
  `memory/gary_memory/engine/memory_engine.py`,
  `memory/gary_memory/engine/memories/base.py`, `memory/gary_memory/config.py`
- Tests: `tests/test_learning.py`, `tests/test_memory.py`,
  `tests/test_harness.py`, `tests/fake_hindsight.py`

### Recorded searches

Run from the repository root at the pinned commit with `/usr/bin/git grep`.

- **Only the CLI and the HTTP route act as the person.**
  `git grep -n -E 'source=YOU' -- gary` returns `gary/cli/lessons.py:113`,
  `:116`, `:119` and `gary/server/app.py:2021`, `:2025`.
- **The only UPDATE on the log marks an undo.**
  `git grep -n -E '(UPDATE|DELETE FROM) +learning_log' -- gary` returns
  `gary/learning/store.py:592`.
- **Dedup reads active lessons only.**
  `git grep -n -F 'retired=False' -- gary/learning` returns
  `gary/learning/store.py:226` (`for_prompt`) and `:264` (`similar`).
- **A person's retirements reach the dream as prompt text.**
  `git grep -n -F 'turned_down' -- gary` returns `gary/learning/dream.py:236`,
  `:239`, `:241` and nothing else.
- **Gary does not turn on the engine's audit table.**
  `git grep -n -i audit -- gary` returns nothing; the control
  `git grep -n -F 'DEFAULT_AUDIT_LOG_ENABLED =' -- memory` returns
  `memory/gary_memory/config.py:2454`.
- **The fork carries no engine tests.** `git ls-files memory | grep -c -i test`
  returns 0; the control `git ls-files tests | grep -c test_` returns 61.
- **The fork's distance from upstream.** Hindsight `v1.2.3`
  (`bd230e8bb40e768bf69f266f1dd3c9ae03e22fe3`) cloned, `hindsight-api-slim/hindsight_api`
  copied, and `hindsight_api`, `HINDSIGHT_API_` and `hindsight-api` replaced by
  Gary's names in every `.py` file; `diff -rq -x __pycache__` against
  `memory/gary_memory` lists 25 differing files and none present on one side
  only, and `diff -r … | grep -c '^[<>]'` returns 189.

## History

**2026-12-03** — [`60ef29eefe0531033f4ed466f9bde17f0e0fd7bf`](https://github.com/TheSolyboy/gary/commit/60ef29eefe0531033f4ed466f9bde17f0e0fd7bf). First reading at the head of `main`, read at the user's request. Three marks: `scope_enforced`, `audit_log`, `negative_eval`. Screened before reading: no auto-run surface; three build-time execution points (`apps/desktop/src-tauri/build.rs`, `gary/cli/setup.py`, `tests/conftest.py`); seven dependency surfaces inside the seven-day cooldown, the whole tree being two days old; floating ranges in `apps/desktop/package.json` with a lockfile, and in `memory/pyproject.toml` with none; `AGENTS.md` and `CLAUDE.md` read as data. Nothing was installed, built or run, and no test was run.
